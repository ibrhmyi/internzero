#!/usr/bin/env python3
"""Open your internzero queue in your browser: python3 scripts/app.py [--port 8765] [--no-open]

The view runs on this computer only (127.0.0.1), reads and writes ~/.internzero/, and never
sends anything. Copy a note or open it in your mail app, send it yourself, then click
"I sent it" so internzero can schedule follow-ups. It updates by itself while your agent works.
"""
import argparse
import contextlib
import datetime as dt
import hashlib
import html
import http.server
import io
import json
import secrets
import sys
import urllib.parse
import webbrowser

if __package__:
    from . import build, ledger, lint
else:
    import build
    import ledger
    import lint

DEFAULT_PORT = 8765
ACTIONS = {
    "SENT": "I sent it", "SKIP": "Skip", "REWRITE": "Needs changes", "FOLLOWUP": "I sent the follow-up",
    "REPLIED": "They replied", "AUTO_REPLIED": "Auto-reply", "BOUNCED": "Bounced", "CLOSE": "Close",
    "CALL": "Had a call", "INTERVIEW": "Interview", "OA": "Online assessment", "OFFER": "Offer", "UNDO": "Undo",
}
LABELS = {"verified": "verified", "likely": "likely", "guess": "guess", "invalid": "invalid", "unknown": "no address"}


def plural(count, word):
    return f"{count} {word}" + ("" if count == 1 else "s")


def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def link(url, text=None):
    if not url or not lint.public_url(url):
        return esc(text or url or "")
    return f'<a href="{esc(url)}" target="_blank" rel="noreferrer noopener">{esc(text or url)}</a>'


def mailto(address, subject, body):
    query = urllib.parse.urlencode({"subject": subject, "body": body.replace("\r\n", "\n").replace("\n", "\r\n")},
                                    quote_via=urllib.parse.quote)
    return f"mailto:{urllib.parse.quote(address, safe='@')}?{query}"


def fingerprint():
    """Changes whenever a workspace file changes, so an open page can reload itself."""
    root = build.workspace_path(".")
    parts = []
    if root.exists():
        for path in sorted(root.rglob("*")):
            if path.is_file() and ".cache" not in path.parts:
                stat = path.stat()
                parts.append(f"{path.relative_to(root)}:{stat.st_mtime_ns}:{stat.st_size}")
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]


def draft_problems(c, companies):
    if not (c.get("email") or {}).get("body"):
        return ["no draft yet"]
    candidate = c if c.get("status") == "ready" else lint.ready_candidate(c)
    with contextlib.redirect_stdout(io.StringIO()):
        return build.problems(candidate, companies=companies, check_review=c.get("status") == "ready")


def sort_groups(companies):
    history = [dict(c) for c in companies]
    groups = {key: [] for key in ("ready", "due", "withheld", "waiting", "replied", "drafts", "done")}
    for c in sorted(companies, key=build.queue_order):
        status = c.get("status", "research")
        if status == "ready":
            problems = draft_problems(c, history)
            groups["drafts" if problems else "ready"].append((c, problems))
        elif status == "sent":
            followup = build.followup_due(c)
            if followup and build.invalid_primary(c):
                groups["withheld"].append((c, []))
            elif followup:
                groups["due"].append((c, followup))
            else:
                groups["waiting"].append((c, []))
        elif status == "replied":
            groups["replied"].append((c, []))
        elif status in ("research", "rewrite"):
            groups["drafts"].append((c, draft_problems(c, history)))
        else:
            groups["done"].append((c, []))
    return groups


class Page:
    def __init__(self, token, nonce, flash):
        self.token, self.nonce, self.flash = token, nonce, flash
        self.copy_id = 0

    def form(self, path, fields, label, *, style="", confirm=None, extra=""):
        hidden = "".join(f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">' for k, v in fields.items())
        attr = f' data-confirm="{esc(confirm)}"' if confirm else ""
        return (f'<form method="post" action="{path}" class="inline"{attr}>'
                f'<input type="hidden" name="token" value="{esc(self.token)}">{hidden}{extra}'
                f'<button class="{style}">{esc(label)}</button></form>')

    def act(self, slug, kind, *, style="", label=None, note=False):
        extra = '<input name="note" placeholder="reason (optional)" class="note">' if note else ""
        return self.form("/act", {"slug": slug, "kind": kind}, label or ACTIONS[kind], style=style, extra=extra)

    def copy(self, text, label="Copy"):
        self.copy_id += 1
        return (f'<textarea id="copy{self.copy_id}" class="hidden" readonly>{esc(text)}</textarea>'
                f'<button type="button" class="secondary" data-copy="copy{self.copy_id}">{esc(label)}</button>')

    def contact(self, c):
        p = (c.get("contacts") or [{}])[0]
        level = p.get("deliverability", "unchecked")
        source = p.get("deliverability_source") or p.get("email_source") or ""
        return (f'<div class="meta"><strong>{esc(p.get("name") or "No contact yet")}</strong>'
                + (f', {esc(p["title"])}' if p.get("title") else "")
                + (f' · <code>{esc(p["email"])}</code>' if p.get("email") else "")
                + f' <span class="badge {esc(level)}">{esc(LABELS.get(level, level))}</span>'
                + (f' · {link(source, "address source")}' if source else "") + "</div>")

    def signal(self, c):
        sg = c.get("signal") or {}
        if not sg:
            return ""
        title = sg.get("title") or sg.get("type", "")
        posted = f' ({esc(sg["posted"])})' if sg.get("posted") else ""
        return f'<div class="meta">Why now: {link(sg.get("url"), title)}{posted}</div>'

    def head(self, c):
        return (f'<h3>{link(c.get("website"), c.get("company") or c.get("slug"))}</h3>'
                + (f'<p class="muted">{esc(c["one_liner"])}</p>' if c.get("one_liner") else ""))

    def ready(self, c, today):
        email = c["email"]
        p = c["contacts"][0]
        text = f"Subject: {email['subject']}\n\n{email['body']}"
        rung = email.get("proof_rung", 1)
        return (f'<article class="card{" today" if today else ""}">{self.head(c)}{self.contact(c)}{self.signal(c)}'
                f'<div class="meta">Proof: rung {esc(rung)}' + (f' · {link(email.get("artifact_url"))}' if email.get("artifact_url") else "")
                + f'</div><div class="subject">{esc(email["subject"])}</div><pre>{esc(email["body"])}</pre>'
                f'<div class="row"><a class="button" href="{esc(mailto(p["email"], email["subject"], email["body"]))}">Open in mail app</a>'
                f'{self.copy(text, "Copy note")}{self.act(c["slug"], "SENT", style="primary")}</div>'
                f'<details><summary>Not this one</summary><div class="row">{self.act(c["slug"], "REWRITE", note=True)}'
                f'{self.act(c["slug"], "SKIP", note=True)}</div></details></article>')

    def due(self, c, followup):
        number, due_on = followup
        texts = c.get("followups", [])
        text = texts[number] if len(texts) > number else ""
        body = (f'<pre>{esc(text)}</pre><div class="row">{self.copy(text, "Copy follow-up")}' if text else
                '<p class="muted">No follow-up drafted yet. Ask your agent to draft one that adds something new.</p><div class="row">')
        return (f'<article class="card">{self.head(c)}{self.contact(c)}'
                f'<div class="meta">Follow-up {number + 1} of 2, due {esc(due_on.isoformat())}. Reply in the same thread.</div>'
                f'{body}{self.act(c["slug"], "FOLLOWUP", style="primary") if text else ""}'
                f'{self.act(c["slug"], "REPLIED")}{self.act(c["slug"], "BOUNCED")}{self.act(c["slug"], "CLOSE")}</div></article>')

    def waiting(self, c):
        return (f'<article class="card compact">{self.head(c)}{self.contact(c)}'
                f'<div class="meta">Sent {esc(c.get("sent_on"))}.</div><div class="row">'
                f'{self.act(c["slug"], "REPLIED", style="primary")}{self.act(c["slug"], "AUTO_REPLIED")}'
                f'{self.act(c["slug"], "BOUNCED")}{self.opt_out(c)}{self.act(c["slug"], "CLOSE")}</div></article>')

    def withheld(self, c):
        person = build.next_contact(c)
        hint = f"Next person to try: {build.contact_label(person)}." if person else "Ask your agent to find another person."
        return (f'<article class="card compact">{self.head(c)}{self.contact(c)}'
                f'<div class="meta">This address bounced, so the follow-up is on hold. {esc(hint)}</div></article>')

    def replied(self, c):
        return (f'<article class="card compact">{self.head(c)}{self.contact(c)}'
                f'<div class="meta">Replied {esc(c.get("replied_on") or "")}. Ask your agent to draft the next step.</div>'
                f'<div class="row">{"".join(self.act(c["slug"], k) for k in ("CALL", "INTERVIEW", "OA", "OFFER"))}'
                f'{self.opt_out(c)}{self.act(c["slug"], "CLOSE")}</div></article>')

    def opt_out(self, c):
        address = build.primary_address(c)
        if not address:
            return ""
        return self.form("/optout", {"slug": c["slug"]}, "Asked not to be contacted",
                         confirm=f"Add {address} to your do-not-contact list for good and close this?")

    def draft(self, c, problems):
        items = "".join(f"<li>{esc(p)}</li>" for p in problems)
        return (f'<article class="card compact">{self.head(c)}{self.contact(c)}'
                f'<div class="meta">Status: {esc(c.get("status", "research"))}</div>'
                + (f'<ul class="problems">{items}</ul>' if items else "")
                + f'<p class="muted">Ask your agent: "finish the {esc(c.get("company") or c["slug"])} note".</p></article>')

    def render(self, companies):
        groups = sort_groups(companies)
        limit = max(0, min(10, int(build.config().get("daily_limit", 5))))
        today = dt.date.today().isoformat()
        sent_today = sum(c.get("sent_on") == today for c in companies)
        slots = max(0, limit - sent_today)
        summary = ledger.summarize(companies)["funnel"]
        out = [f'<header><h1>internzero</h1><p class="muted">{dt.date.today():%A %d %B %Y} · '
               f'{len(groups["ready"])} ready · {plural(len(groups["due"]), "follow-up")} due · {len(groups["waiting"])} waiting · '
               f'{sent_today} of {limit} sent today</p></header>']
        if self.flash:
            lines, slug = self.flash
            undo = self.act(slug, "UNDO", style="secondary") if slug else ""
            out.append(f'<div class="flash">{"<br>".join(esc(line) for line in lines)} {undo}</div>')
        if not companies:
            out.append('<section><p>Nothing here yet. In your agent, say: <em>Here\'s my resume, find me 5 startups to email.</em> '
                       'This page fills in as it works.</p></section>')
        if groups["due"]:
            out.append("<section><h2>Follow-ups due</h2>" + "".join(self.due(c, f) for c, f in groups["due"]) + "</section>")
        if groups["ready"]:
            now, later = groups["ready"][:slots], groups["ready"][slots:]
            out.append("<section><h2>Ready to send</h2>"
                       + ("".join(self.ready(c, True) for c, _ in now) if now else
                          f'<p class="muted">You reached today\'s limit of {limit}. The rest wait for tomorrow.</p>')
                       + (f'<details><summary>{len(later)} more for later</summary>'
                          + "".join(self.ready(c, False) for c, _ in later) + "</details>" if later else "")
                       + "</section>")
        if groups["withheld"]:
            out.append("<section><h2>Follow-ups on hold</h2>" + "".join(self.withheld(c) for c, _ in groups["withheld"]) + "</section>")
        if groups["waiting"]:
            out.append("<section><h2>Waiting on a reply</h2>" + "".join(self.waiting(c) for c, _ in groups["waiting"]) + "</section>")
        if groups["replied"]:
            out.append("<section><h2>Replied</h2>" + "".join(self.replied(c) for c, _ in groups["replied"]) + "</section>")
        if groups["drafts"]:
            out.append("<section><h2>Still in progress</h2>" + "".join(self.draft(c, p) for c, p in groups["drafts"]) + "</section>")
        if groups["done"]:
            rows = "".join(f'<li>{esc(c.get("company") or c["slug"])}: {esc(c.get("status"))}</li>' for c, _ in groups["done"])
            out.append(f"<section><details><summary>Closed and skipped ({len(groups['done'])})</summary><ul>{rows}</ul></details></section>")
        table = "".join(f"<tr><td>{esc(k)}</td><td class='num'>{esc(summary[k])}</td><td class='muted'>{esc(v)}</td></tr>"
                        for k, v in ledger.DEFINITIONS.items())
        out.append(f"<section><h2>Your funnel</h2><table>{table}</table>"
                   '<p class="muted">Counts come only from what you record here or tell your agent.</p></section>')
        out.append(self.data_section(companies))
        out.append('<footer>Nothing here sends email. You send from your own mail app, then record it here.</footer>')
        return self.wrap("".join(out))

    def data_section(self, companies):
        entry = ('<input name="entry" required placeholder="address, domain, company or name">')
        options = "".join(f'<option value="{esc(c["slug"])}">{esc(c.get("company") or c["slug"])}</option>' for c in companies)
        delete_one = (self.form("/delete", {}, "Delete", confirm="Delete this company's record?",
                                extra=f'<select name="slug">{options}</select>') if companies else "")
        delete_all = self.form("/delete-all", {}, "Delete everything", style="danger",
                               confirm="Delete your whole internzero workspace? Your do-not-contact list is kept.")
        return (f'<section><h2>Your data</h2><p class="muted">Stored only in {esc(build.workspace_path("."))}. '
                f'Contacts and drafts untouched for {build.retain_days()} days are removed automatically.</p>'
                f'<div class="row">{self.form("/block", {}, "Add to do-not-contact", extra=entry)}</div>'
                f'<div class="row">{delete_one}{delete_all}</div></section>')

    def wrap(self, body):
        return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>internzero</title>
<style>{CSS}</style></head><body><main>{body}</main>
<script nonce="{self.nonce}">{JS}</script></body></html>"""


CSS = """
:root{color-scheme:light dark;--bg:#fafaf9;--fg:#1c1917;--muted:#6b6761;--card:#fff;--line:#e7e5e4;--accent:#1d4ed8;
--good:#15803d;--warn:#b45309;--bad:#b91c1c}
@media (prefers-color-scheme:dark){:root{--bg:#161514;--fg:#f5f5f4;--muted:#a8a29e;--card:#1f1e1d;--line:#34312f;
--accent:#93b4ff;--good:#4ade80;--warn:#fbbf24;--bad:#f87171}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,sans-serif}
main{max-width:760px;margin:0 auto;padding:32px 20px 64px}h1{margin:0;font-size:24px}h2{font-size:17px;margin:32px 0 12px}
h3{margin:0 0 4px;font-size:16px}a{color:var(--accent)}.muted{color:var(--muted)}p{margin:6px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:12px 0}
.card.today{border-left:3px solid var(--accent)}.meta{font-size:13px;color:var(--muted);margin:4px 0}
.meta strong{color:var(--fg)}code{font-size:12px}.subject{font-weight:600;margin-top:12px}
pre{white-space:pre-wrap;font:14px/1.55 system-ui,sans-serif;background:var(--bg);border:1px solid var(--line);
border-radius:8px;padding:12px;margin:8px 0}.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
.inline{display:inline-flex;gap:6px;margin:0}button,.button{font:inherit;font-size:13px;padding:6px 12px;border-radius:7px;
border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer;text-decoration:none}
button.primary,.button{background:var(--accent);border-color:var(--accent);color:var(--bg)}
button.danger{color:var(--bad);border-color:var(--bad)}input,select{font:inherit;font-size:13px;padding:5px 8px;
border-radius:7px;border:1px solid var(--line);background:var(--bg);color:var(--fg)}input.note{width:170px}input[name=entry]{width:300px}
.badge{font-size:11px;padding:1px 7px;border-radius:99px;border:1px solid currentColor}.badge.verified{color:var(--good)}
.badge.likely{color:var(--accent)}.badge.guess,.badge.unknown,.badge.unchecked{color:var(--warn)}.badge.invalid{color:var(--bad)}
.flash{background:var(--card);border:1px solid var(--accent);border-radius:10px;padding:12px;margin:16px 0;font-size:14px}
.problems{margin:6px 0;padding-left:20px;font-size:13px;color:var(--warn)}details summary{cursor:pointer;color:var(--muted);margin-top:8px}
table{border-collapse:collapse;width:100%;font-size:13px}td{border-top:1px solid var(--line);padding:6px 8px;vertical-align:top}
td.num{text-align:right;font-weight:600}.hidden{display:none}footer{margin-top:40px;font-size:13px;color:var(--muted)}
"""

JS = """
document.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',()=>{
  const t=document.getElementById(b.dataset.copy).value;
  navigator.clipboard.writeText(t).then(()=>{const o=b.textContent;b.textContent='Copied';setTimeout(()=>b.textContent=o,1500)});
}));
document.querySelectorAll('form[data-confirm]').forEach(f=>f.addEventListener('submit',e=>{
  if(!confirm(f.dataset.confirm))e.preventDefault();
}));
let seen=null;
setInterval(()=>{
  if(document.activeElement&&['INPUT','SELECT','TEXTAREA'].includes(document.activeElement.tagName))return;
  fetch('/version').then(r=>r.text()).then(v=>{if(seen&&v!==seen)location.reload();seen=v}).catch(()=>{});
},3000);
"""


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "internzero"
    sys_version = ""

    def log_message(self, *args):
        pass

    def allowed_host(self):
        port = self.server.server_address[1]
        return self.headers.get("Host", "") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def send(self, code, body, ctype="text/html; charset=utf-8", nonce=""):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         f"default-src 'none'; style-src 'unsafe-inline'; "
                         + (f"script-src 'nonce-{nonce}'; " if nonce else "script-src 'none'; ") +
                         "connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.allowed_host():
            return self.send(403, "Forbidden", "text/plain")
        path = urllib.parse.urlsplit(self.path).path
        if path == "/version":
            return self.send(200, fingerprint(), "text/plain")
        if path != "/":
            return self.send(404, "Not found", "text/plain")
        nonce = secrets.token_urlsafe(16)
        flash, self.server.flash = self.server.flash, None
        try:
            companies = build.load()
        except (ValueError, OSError) as error:
            page = Page(self.server.token, nonce, None)
            return self.send(500, page.wrap(f"<h1>internzero</h1><p>Could not read your workspace: {esc(error)}</p>"),
                             nonce=nonce)
        self.send(200, Page(self.server.token, nonce, flash).render(companies), nonce=nonce)

    def do_POST(self):
        origin = self.headers.get("Origin")
        port = self.server.server_address[1]
        if not self.allowed_host() or (origin and origin not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}")):
            return self.send(403, "Forbidden", "text/plain")
        length = min(int(self.headers.get("Content-Length") or 0), 64 * 1024)
        form = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8")).items()}
        if not secrets.compare_digest(form.get("token", ""), self.server.token):
            return self.send(403, "This page is out of date. Reload it and try again.", "text/plain")
        path = urllib.parse.urlsplit(self.path).path
        try:
            self.server.flash = self.handle_action(path, form)
        except LookupError as error:
            self.server.flash = ([str(error)], None)
        except (ValueError, SystemExit) as error:
            self.server.flash = ([f"Could not do that: {error}"], None)
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Content-Length", "0")
        self.end_headers()

    @staticmethod
    def handle_action(path, form):
        slug = form.get("slug", "")
        if path == "/act":
            kind = form.get("kind", "").upper()
            if kind not in ACTIONS:
                raise ValueError("unknown action")
            ok, lines = build.mark(slug, kind, form.get("note", "").strip())
            return lines, (slug if ok and kind != "UNDO" else None)
        if path == "/optout":
            c = next((c for c in build.load() if c.get("slug") == slug), None)
            if not c or not build.primary_address(c):
                raise LookupError(f"no contact address for {slug}")
            build.add_do_not_contact(build.primary_address(c))
            _, lines = build.mark(slug, "CLOSE")
            return [f"{build.primary_address(c)} is on your do-not-contact list for good.", *lines], None
        if path == "/block":
            entry = form.get("entry", "").strip()
            added = build.add_do_not_contact(entry)
            return [f"{entry} {'added to' if added else 'is already on'} your do-not-contact list."], None
        if path == "/delete":
            if not build.delete_record(slug):
                raise LookupError(f"no company {slug}")
            return [f"Deleted {slug}."], None
        if path == "/delete-all":
            removed = build.delete_everything()
            return ["Deleted: " + (", ".join(removed) or "nothing") + ". Your do-not-contact list was kept."], None
        raise LookupError("unknown request")


class Server(http.server.HTTPServer):
    allow_reuse_address = True

    def __init__(self, port):
        super().__init__(("127.0.0.1", port), Handler)
        self.token = secrets.token_urlsafe(32)
        self.flash = None


def serve(port):
    for candidate in [port, *range(port + 1, port + 10), 0]:
        try:
            return Server(candidate)
        except OSError:
            continue
    raise OSError("no free local port")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="local port (default 8765)")
    parser.add_argument("--no-open", action="store_true", help="don't open a browser tab")
    args = parser.parse_args()
    build.workspace_path(".")
    server = serve(args.port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"internzero view: {url}  (Ctrl+C to stop; nothing is sent from here)", flush=True)
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    build.run(main)

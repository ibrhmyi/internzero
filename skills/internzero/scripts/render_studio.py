#!/usr/bin/env python3
"""Render ~/.internzero/studio.html. Open it locally and rerun after workspace changes."""
import argparse
import datetime as dt
import os
import re
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote, urlencode, urlsplit

if __package__:
    from . import build, ledger, lint, verify
else:
    import build
    import ledger
    import lint
    import verify


OUTPUT = "studio.html"
RUNGS = {1: "One-evening idea", 2: "Shipped artifact", 3: "Issue or PR"}


def blocked(record, person, entries):
    address = build.contact_address(person)
    domain = address.partition("@")[2]
    for value in (address, record.get("slug"), record.get("company"), person.get("name")):
        if value and re.search(r"(?<!\w)" + re.escape(value.casefold()) + r"(?!\w)", entries):
            return True
    return bool(domain and re.search(r"(?<![@\w.])" + re.escape(domain) + r"(?!\w|\.\w)", entries))


def recipient_ok(record, person):
    address = build.contact_address(person)
    source = person.get("deliverability_source", "")
    confidence = person.get("deliverability")
    if (not verify.ADDRESS.fullmatch(address) or person.get("bounced")
            or confidence not in ("verified", "likely", "guess") or not build.public_url(source)):
        return False
    if not build.is_team_address(address):
        return True
    size = record.get("team_size")
    site = record.get("website") or ""
    host = (urlsplit(site).hostname or "").lower() if build.public_url(site) else ""
    domain = address.partition("@")[2]
    return (address.startswith("founders@") and type(size) is int and 0 < size < 20
            and (host == domain or host.endswith("." + domain))
            and confidence == "verified" and person.get("email_source") == source)


def card_records(companies):
    dnc = build.workspace_path("do-not-contact.md")
    entries = dnc.read_text(encoding="utf-8").casefold() if dnc.exists() else ""
    today = dt.date.today().isoformat()
    limit = max(0, min(10, int(build.config().get("daily_limit", 5))))
    remaining = limit - sum(c.get("sent_on") == today for c in companies)
    cards = []
    for c in sorted(companies, key=build.queue_order):
        status = c.get("status")
        if status not in ("ready", "sent"):
            continue
        person = (c.get("contacts") or [{}])[0]
        if blocked(c, person, entries) or not recipient_ok(c, person):
            continue
        email = c.get("email") or {}
        subject = email.get("subject") or ""
        body = email.get("body") or ""
        rung = email.get("proof_rung", 1)
        if status == "ready":
            if remaining <= 0 or any(char in subject for char in "\r\n\x00") or build.problems(c, companies=companies):
                continue
            remaining -= 1
            cards.append(("READY", c, person, subject, body, rung, "Approved first note"))
            continue
        history = ledger.events(c)
        sends = [i for i, event in enumerate(history) if event["kind"] == "SENT"]
        if not sends or not c.get("sent_on"):
            continue
        last = sends[-1]
        original = history[last].get("address")
        if ((original and original != build.contact_address(person)) or c.get("replied_on")
                or any(event["kind"] in build.REPLIES and event.get("send_index", last) == last
                       for event in history[last + 1:])):
            continue
        index = max(len(c.get("followups_sent", [])),
                    sum(event["kind"] == "FOLLOWUP" for event in history[last + 1:]))
        if index >= len(build.FOLLOWUP_DAYS):
            label = "Follow-ups complete · no further note"
        else:
            due = dt.date.fromisoformat(c["sent_on"]) + dt.timedelta(days=build.FOLLOWUP_DAYS[index])
            drafts = c.get("followups") or []
            if due.isoformat() <= today:
                text = drafts[index] if index < len(drafts) else ""
                note = subject + "\n" + text
                proof = (c.get("followup_proof") or {}).get(str(index + 1), {})
                if (text.strip() and subject.strip() and not any(char in subject for char in "\r\n\x00")
                        and not re.match(r"^\s*re\s*:", subject, re.I)
                        and not lint.MARKUP.search(note) and len(text.split()) <= lint.MAX_WORDS
                        and not lint.proof_problems(proof, note, c.get("sources", []))
                        and not build.problems(c, companies=companies)):
                    cards.append(("FOLLOW-UP", c, person, subject, text, proof.get("proof_rung", 1),
                                  f"Follow-up {index + 1} · due {due:%b %d}", lint.note_links(note)))
                    continue
                label = "Due · no eligible follow-up draft"
            else:
                label = f"Next follow-up · {due:%b %d}"
        cards.append(("WAITING", c, person, subject, body, history[last].get("proof_rung"),
                      f"First note reported {c['sent_on']} · {label}"))
    return cards


def link(url, label, *, css=""):
    style = f' class="{css}"' if css else ""
    return f'<a{style} href="{escape(url)}" target="_blank" rel="noopener noreferrer">{label}</a>'


def draft_links(address, subject, body):
    mail = "mailto:" + quote(address, safe="@") + "?" + urlencode(
        {"subject": subject, "body": body.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")},
        quote_via=quote)
    gmail = "https://mail.google.com/mail/?" + urlencode(
        {"view": "cm", "fs": "1", "to": address, "su": subject, "body": body}, quote_via=quote)
    return mail, gmail


def draft_card(status, record, person, subject, body, rung, detail, followup_links=()):
    address = build.contact_address(person)
    source = link(person["deliverability_source"], "Address source")
    if status == "FOLLOW-UP":
        citations = " · ".join(link(url, "Checked artifact" if rung in (2, 3) else "Follow-up source")
                               for url in followup_links)
    else:
        details = (record.get("email") or {}).get("company_details", [])
        urls = dict.fromkeys(item["url"] for item in details if build.public_url(item.get("url", "")))
        citations = " · ".join(link(url, f"Company source {i}") for i, url in enumerate(urls, 1))
    citation_line = f'    <div class="citations">{citations}</div>\n' if citations else ""
    badge = f"Rung {rung} · {RUNGS[rung]}" if type(rung) is int and rung in RUNGS else "Proof not recorded"
    actions = ""
    if status != "WAITING":
        mail, gmail = draft_links(address, subject, body)
        actions = (f'<footer><button type="button" data-copy="subject">Copy subject</button>'
                   f'<button type="button" data-copy="body">Copy body</button>'
                   f'<a class="compose" href="{escape(mail)}">Open mail draft</a>'
                   f'{link(gmail, "Open Gmail compose", css="compose")}</footer>')
    return f"""<article class="draft" data-status="{status}" tabindex="-1">
  <div class="badges"><span class="status">{status}</span><span>{badge}</span></div>
  <h3>{escape(record['company'])}</h3>
  <p class="muted">{escape(detail)}</p>
  <p class="person"><strong>{escape(person.get('name') or '')}</strong> {escape(address)}
    <span class="confidence">{escape(person['deliverability'])}</span> · {source}</p>
  <section class="note" aria-label="Draft text">
    <div class="eyebrow">{"Saved first note" if status == "WAITING" else "Subject"}</div>
    <div class="subject">{escape(subject)}</div>
    <p class="body">{escape(body)}</p>
{citation_line}  </section>
{f'  {actions}' if actions else ''}</article>"""


STYLE = """
:root{color-scheme:dark;--bg:#101817;--panel:#172220;--line:#31423d;--paper:#f5f0df;--ink:#182520;--muted:#aabdb3;--mint:#bbf0b9}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:radial-gradient(ellipse at 85% 0%,#203730 0%,var(--bg) 57%) fixed;color:var(--paper);font:16px/1.5 system-ui,sans-serif}
main{width:min(1240px,100% - 64px);margin:auto;padding:30px 0 60px}
header{padding:0 0 36px;border-bottom:1px solid var(--line)}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;color:var(--mint);margin-bottom:28px}
.brand{font-weight:800;letter-spacing:-.06em;font-size:1.3rem}
.local,.eyebrow,.badges,.stat dt,kbd{font:650 .72rem/1.4 ui-monospace,monospace;letter-spacing:.07em;text-transform:uppercase}
.local{border:1px solid #526a5f;border-radius:99px;padding:5px 10px}
h1,h2,h3,p{margin:0}
h1{font:normal clamp(3.35rem,8vw,6.25rem)/.96 Georgia,serif;letter-spacing:-.075em;margin-bottom:14px}
h2{font:normal 2.25rem/1.1 Georgia,serif;letter-spacing:-.045em}
.sub,.muted,.guide,.empty,.stats-note{color:var(--muted)}
.sub{max-width:62ch}
.section-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:24px 0 12px}
.stats{margin:0;display:grid;grid-template-columns:repeat(7,1fr);gap:8px}
.stat{padding:12px 13px;background:var(--panel);border:1px solid var(--line);border-radius:10px}
.stat dd{color:var(--mint);font:normal 2.35rem/1.2 Georgia,serif;margin:0}
.stat dt{color:var(--muted);margin-top:4px}
details{font-size:.82rem;color:var(--muted);margin-top:9px}
summary{cursor:pointer;width:fit-content}
details dl{margin:.8em 0;display:grid;grid-template-columns:max-content 1fr;gap:4px 14px}
details dd{margin:0}
.queue{margin-top:30px;border-top:1px solid var(--line)}
.bar{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;margin-bottom:14px}
.filters{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
button,.compose{font:inherit;font-size:.82rem;border:1px solid #475e53;border-radius:6px;padding:6px 9px;background:transparent;color:var(--paper)}
button{cursor:pointer}
button:hover,.compose:hover{border-color:var(--mint)}
.filters button[aria-pressed=true]{background:var(--mint);color:var(--ink);border-color:var(--mint);font-weight:700}
kbd{border:1px solid #526a5f;border-radius:4px;padding:1px 4px;text-transform:none}
.guide,.stats-note{font-size:.8rem}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.draft{border:1px solid var(--line);border-radius:12px;background:var(--panel);padding:17px;scroll-margin:20px;overflow-wrap:anywhere}
.draft:focus{outline:2px solid var(--mint);outline-offset:2px}
.badges{display:flex;gap:7px;flex-wrap:wrap;margin-bottom:10px}
.badges span{border:1px solid #526a5f;border-radius:99px;padding:3px 8px;color:var(--muted)}
.badges .status{color:var(--mint);border-color:#597d65}
[data-status="FOLLOW-UP"] .status{color:#ffd69c;border-color:#947749}
[data-status="WAITING"] .status{color:#c5d5e8;border-color:#63798f}
h3{font:normal 1.75rem/1.15 Georgia,serif;letter-spacing:-.035em}
.muted,.person{font-size:.83rem;margin-top:5px}
.person a{color:inherit}
.confidence{color:var(--mint)}
.note{background:var(--paper);color:var(--ink);border-radius:8px;padding:13px;margin-top:12px;font-size:.9rem}
.eyebrow{color:#47564e}
.subject{font-weight:750;white-space:pre-wrap}
.body{margin-top:8px;white-space:pre-wrap}
.citations{margin-top:8px;font-size:.78rem}
.citations a{color:#345448}
footer{display:flex;gap:6px;flex-wrap:wrap;margin-top:12px}
a.compose{text-decoration:none}
.empty{padding:20px 0}
.feedback{position:fixed;right:16px;bottom:16px;margin:0;border-radius:7px;background:var(--mint);color:var(--ink);font-size:.85rem;box-shadow:0 3px 18px #0007}
.feedback:not(:empty){padding:8px 13px}
@media(max-width:800px){main{width:calc(100% - 32px)}.stats{grid-template-columns:repeat(4,1fr)}}
@media(max-width:580px){.grid{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}}
"""


SCRIPT = """
const cards = [...document.querySelectorAll('.draft')];
const filters = [...document.querySelectorAll('[data-filter]')];
const feedback = document.querySelector('.feedback');
let feedbackTimer;
for (const button of filters) {
  button.addEventListener('click', () => {
    for (const other of filters) other.setAttribute('aria-pressed', other === button);
    for (const card of cards) card.hidden = button.dataset.filter !== 'all' && card.dataset.status !== button.dataset.filter;
    document.querySelector('.empty').hidden = cards.some(card => !card.hidden);
  });
}
function announce(text) {
  feedback.textContent = text;
  clearTimeout(feedbackTimer);
  feedbackTimer = setTimeout(() => { feedback.textContent = ''; }, 2500);
}
async function copy(button) {
  const field = button.dataset.copy;
  const text = button.closest('.draft').querySelector('.' + field).textContent;
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const input = document.createElement('textarea');
    input.value = text;
    input.readOnly = true;
    input.style.cssText = 'position:fixed;left:-9999px';
    document.body.append(input);
    input.select();
    let copied = false;
    try { copied = document.execCommand('copy'); } catch {}
    input.remove();
    button.focus({preventScroll:true});
    if (!copied) return announce('Could not copy. Select the text to copy it.');
  }
  announce(field === 'subject' ? 'Subject copied' : 'Body copied');
}
for (const button of document.querySelectorAll('[data-copy]')) {
  button.addEventListener('click', () => copy(button));
}
document.addEventListener('keydown', event => {
  if (event.defaultPrevented || event.repeat || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
      event.target.closest('input, textarea, select, [contenteditable]')) return;
  const visible = cards.filter(card => !card.hidden);
  const current = visible.indexOf(document.activeElement.closest('.draft'));
  if (event.key === 'j' || event.key === 'k') {
    if (!visible.length) return;
    event.preventDefault();
    const next = current === -1 ? (event.key === 'j' ? 0 : visible.length - 1)
      : Math.min(visible.length - 1, Math.max(0, current + (event.key === 'j' ? 1 : -1)));
    visible[next].focus({preventScroll:true});
    visible[next].scrollIntoView({block:'nearest'});
  } else if (event.key === 'c' && current !== -1 && !window.getSelection()?.toString()) {
    const button = visible[current].querySelector('[data-copy="body"]');
    if (button) { event.preventDefault(); copy(button); }
  }
});
"""


def render(companies, *, demo=False):
    funnel = ledger.summarize(companies)["funnel"]
    cards = [draft_card(*card) for card in card_records(companies)]
    stats = "".join(f'<div class="stat"><dt>{term}</dt><dd>{funnel[term]}</dd></div>' for term in ledger.DEFINITIONS)
    defs = "".join(f"<dt>{term}</dt><dd>{definition}</dd>" for term, definition in ledger.DEFINITIONS.items())
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Draft Studio · InternZero</title>
<style>{STYLE}</style>
</head>
<body><main>
<header>
  <div class="top"><span class="brand">internzero.</span><span class="local">{"Fictional demo" if demo else "Private · Local file"}</span></div>
  <h1>Draft Studio</h1>
  <p class="sub">{"Fictional workspace and simulated outcomes. Not real outreach." if demo else "Review the queue, copy a draft and see only the outcomes you recorded."}
    Nothing sends from here.</p>
</header>
<section aria-labelledby="funnel-title">
  <div class="section-head"><h2 id="funnel-title">The funnel</h2><span class="stats-note">All retained records · Reported outcomes only</span></div>
  <dl class="stats">{stats}</dl>
  <details><summary>How these counts work</summary><dl>{defs}</dl></details>
</section>
<section class="queue" aria-labelledby="queue-title">
  <div class="section-head"><h2 id="queue-title">Draft queue</h2><span class="guide"><kbd>j</kbd> next &nbsp; <kbd>k</kbd> previous &nbsp; <kbd>c</kbd> copy body</span></div>
  <p class="muted">Compose links open your mail app or share the fields with Gmail only when you choose them. Review before you send. Rerender after any workspace changes.</p>
  <div class="bar">
    <div class="filters" role="group" aria-label="Filter drafts">
      <button type="button" data-filter="all" aria-pressed="true">All drafts</button>
      <button type="button" data-filter="READY" aria-pressed="false">Ready</button>
      <button type="button" data-filter="FOLLOW-UP" aria-pressed="false">Follow-up</button>
      <button type="button" data-filter="WAITING" aria-pressed="false">Waiting</button>
    </div>
  </div>
  <p class="empty"{' hidden' if cards else ''}>No drafts in this view.</p>
  <div class="grid">{''.join(cards)}</div>
</section>
<p class="feedback" role="status"></p>
</main><script>{SCRIPT}</script></body>
</html>
"""


def write_studio():
    root = build.workspace_path(".")
    output = root / OUTPUT
    build.workspace_path(OUTPUT)
    html = render(build.load())
    build.workspace_mkdir(".")
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=root, delete=False)
    try:
        with temp:
            temp.write(html)
        os.replace(temp.name, output)
    finally:
        Path(temp.name).unlink(missing_ok=True)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        output = write_studio()
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not render studio: {error}\n")
    print(f"Open {output.as_uri()} in your browser. Keep this file private.")


if __name__ == "__main__":
    main()

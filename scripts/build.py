#!/usr/bin/env python3
"""Build the local pipeline and record events reported by the student.

  python3 scripts/build.py --check
  python3 scripts/build.py
  python3 scripts/build.py mark <slug> <SENT|FOLLOWUP|REPLIED|AUTO_REPLIED|BOUNCED|CLOSE|SKIP|REWRITE|UNDO>
  python3 scripts/build.py stats

Data and optional config.json live in ~/.internzero/, never in the checkout.
"""
import csv, datetime as dt, json, re, sys
from copy import deepcopy
from pathlib import Path

if __package__:
    from .signals import public_url
else:
    from signals import public_url

ROOT = Path.home() / ".internzero"
REQUIRED = ("slug", "company", "website", "hq", "stage", "sources")
MAX_WORDS = 90
FOLLOWUP_DAYS = (4, 10)


def workspace_path(relative):
    root = ROOT.parent.resolve() / ROOT.name
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or any((p / ".git").exists() for p in (path, *path.parents)):
        raise ValueError("internzero data must stay in ~/.internzero outside any Git workspace")
    return path


def config():
    path = workspace_path("config.json")
    return json.loads(path.read_text()) if path.exists() else {}


def load():
    out = []
    for p in sorted(workspace_path("companies").glob("*.json")):
        p = workspace_path(p)
        c = json.loads(p.read_text())
        c["_path"] = p
        out.append(c)
    return out


def save(c):
    path = workspace_path(c["_path"])
    path.write_text(json.dumps({k: v for k, v in c.items() if k != "_path"}, indent=2, ensure_ascii=False) + "\n")


BANNED = ["hope this finds you", "i'm passionate", "i am passionate", "i came across", "pick your brain",
          "synergy", "rockstar", "ninja", "circle back", "touch base", "i'm reaching out", "i am reaching out",
          "dream company", "huge fan"]
SIGNAL_RANK = {"role": 0, "launch": 1, "funding": 2}
FUNDING_OPENER = re.compile(r"\b(?:congrats|congratulations)\b.*\b(?:round|funding|raising|raise|series|seed)\b", re.I)
PLACEHOLDER = re.compile(r"TODO|TBD|lorem|\[\[")


def signal_rank(signal):
    try:
        kind = signal.get("type")
        age = (dt.date.today() - dt.date.fromisoformat(signal.get("posted", ""))).days
        if kind in SIGNAL_RANK and public_url(signal.get("url", "")) and age >= 0 and (kind != "role" or age <= 60):
            return SIGNAL_RANK[kind], age
    except (TypeError, ValueError):
        pass
    return len(SIGNAL_RANK), 0


def queue_order(c):
    return (0 if followup_due(c) else 1, *signal_rank(c.get("signal") or {}), c.get("company", ""))


def problems(c, *, recover_note=False):
    errs = [f"missing {key}" for key in REQUIRED if not c.get(key)]
    if c.get("slug") and c["_path"].stem != c["slug"]:
        errs.append("file name must match slug")
    ignored = {"_path"}
    if recover_note or c.get("status") != "ready":
        ignored.update(("email", "followups"))
    if PLACEHOLDER.search(json.dumps({k: v for k, v in c.items() if k not in ignored})):
        errs.append("placeholder text left in")
    if c.get("status") == "sent":
        first_pending = len(c.get("followups_sent", []))
        if any(PLACEHOLDER.search(text) for text in c.get("followups", [])[first_pending:len(FOLLOWUP_DAYS)]):
            errs.append("placeholder text left in pending follow-up")
    if c.get("status") == "ready" and not recover_note:
        email = c.get("email") or {}
        subject, body = email.get("subject", "").strip(), email.get("body", "").strip()
        if not subject or not body:
            errs.append("missing note or subject")
        if len(body.split()) > MAX_WORDS:
            errs.append(f"note exceeds {MAX_WORDS} words")
        hits = sorted({phrase for t in [subject, body, *c.get("followups", [])]
                       for phrase in BANNED if phrase in t.lower()})
        if hits:
            errs.append("banned phrasing: " + ", ".join(hits))
        content = re.sub(r"^(?:hi|hello|hey) [^\n.!?]+[,!:]\s*\n+", "", body, count=1, flags=re.I)
        opener = re.split(r"[.!?\n]", content, maxsplit=1)[0]
        if FUNDING_OPENER.search(opener):
            errs.append("funding congratulation opener")
        contact = (c.get("contacts") or [{}])[0]
        if (not contact.get("email") or contact.get("deliverability") not in ("verified", "likely", "guess")
                or not public_url(contact.get("deliverability_source", ""))):
            errs.append("first contact needs an address, confidence and source")
    return errs


# ---------- recording what the person did ----------
TICK = re.compile(r"^- \[[xX]\] (SENT|FOLLOWUP|REPLIED|CLOSE) ([a-z0-9-]+)")


def apply_ticks(companies):
    f = workspace_path("today.md")
    if not f.exists():
        return []
    by_slug = {c["slug"]: c for c in companies}
    done = []
    seen = set()
    fence = 0
    for line in f.read_text().splitlines():
        line = line.strip()
        backticks = re.match(r"`{3,}", line)
        if backticks:
            length = backticks.end()
            if not fence:
                fence = length
            elif length >= fence and length == len(line):
                fence = 0
            continue
        if fence:
            continue
        m = TICK.match(line)
        if m and m.groups() not in seen and m.group(2) in by_slug and apply_action(by_slug[m.group(2)], m.group(1)):
            seen.add(m.groups())
            done.append(f"{m.group(1)} {m.group(2)}")
    return done


def followup_due(c):
    days = FOLLOWUP_DAYS
    if c.get("status") != "sent" or not c.get("sent_on"):
        return None
    n = len(c.get("followups_sent", []))
    if n >= len(days):
        return None
    due = dt.date.fromisoformat(c["sent_on"]) + dt.timedelta(days=days[n])
    return (n, due) if due <= dt.date.today() else None


def note_feedback(line):
    path = workspace_path("feedback.md")
    head = "# What I've told internzero\n\nEvery run reads this. Edit freely.\n\n"
    text = path.read_text() if path.exists() else head
    path.write_text(text + f"- {dt.date.today().isoformat()}: {line}\n")


def apply_action(c, kind, note=""):
    """Record an action the student already took; never deliver a note."""
    if kind == "UNDO":
        previous = c.get("_undo")
        if previous is not None:
            if "contacts" in previous:
                original = previous["contacts"][0]
                primary = (c.get("contacts") or [{}])[0]
                if any(primary.get(key) != original.get(key) for key in ("name", "email")):
                    return False
                for key in ("deliverability", "bounced", "deliverability_note"):
                    if key in original:
                        primary[key] = original[key]
                    else:
                        primary.pop(key, None)
            del c["_undo"]
            for field, value in previous.items():
                if field == "contacts":
                    continue
                if value is None:
                    c.pop(field, None)
                else:
                    c[field] = value
        elif c.get("status") == "replied" and c.get("sent_on"):
            c.pop("replied_on", None)
            c["status"] = "sent"
        else:
            return False
        if c.get("status") == "ready" and problems(c):
            c["status"] = "rewrite"
        save(c)
        return True

    fields = ("status", "skip_reason", "rewrite_note", "sent_on", "followups_sent", "replied_on")
    previous = {field: deepcopy(c.get(field)) for field in fields}
    today = dt.date.today().isoformat()
    note = (note or "").strip()[:500]
    if kind == "SKIP" and c.get("status") in ("ready", "research", "rewrite"):
        c["status"], c["skip_reason"] = "skipped", note
        note_feedback(f"Skipped {c['company']}" + (f": {note}" if note else ""))
    elif kind == "REWRITE" and c.get("status") in ("ready", "research"):
        c["status"], c["rewrite_note"] = "rewrite", note
        note_feedback(f"Asked to rewrite {c['company']}" + (f": {note}" if note else ""))
    elif kind == "SENT" and c.get("status") == "ready" and not problems(c):
        c["status"], c["sent_on"] = "sent", today
        c.pop("followups_sent", None)
        c.pop("replied_on", None)
    elif kind == "FOLLOWUP" and followup_due(c):
        c.setdefault("followups_sent", []).append(today)
    elif kind == "BOUNCED" and c.get("status") == "sent" and c.get("contacts"):
        previous["contacts"] = [deepcopy(c["contacts"][0])]
        c["contacts"][0].update(deliverability="invalid", bounced=True, deliverability_note="reported bounce")
        c["status"] = "research"
    elif kind == "AUTO_REPLIED" and c.get("status") == "sent":
        c["status"] = "auto_replied"
    elif kind == "REPLIED" and c.get("status") in ("sent", "auto_replied"):
        c["status"], c["replied_on"] = "replied", today
    elif kind == "CLOSE" and c.get("status") != "closed":
        c["status"] = "closed"
    else:
        return False
    c["_undo"] = {field: value for field, value in previous.items() if value != c.get(field)}
    save(c)
    return True


def next_contact(c):
    contacts = c.get("contacts") or []
    return next((p for p in contacts[1:] if not p.get("bounced")
                 and p.get("deliverability") != "invalid" and p.get("name") != contacts[0].get("name")), None)


# ---------- pipeline.csv + today.md ----------
def write_pipeline(companies):
    cols = ["slug", "company", "status", "stage", "hq", "contact", "title", "email", "deliverability",
            "address_source", "next_contact", "sent_on", "followups_sent", "replied_on", "website"]
    with workspace_path("pipeline.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for c in companies:
            p = (c.get("contacts") or [{}])[0]
            w.writerow([c["slug"], c["company"], c.get("status", "research"), c.get("stage", ""), c.get("hq", ""),
                        p.get("name", ""), p.get("title", ""), p.get("email", ""),
                        p.get("deliverability", ""),
                        p.get("deliverability_source", ""), (next_contact(c) or {}).get("name", ""), c.get("sent_on", ""),
                        len(c.get("followups_sent", [])), c.get("replied_on", ""), c.get("website", "")])


def block(text):
    text = (text or "").strip()
    fence = "`" * (1 + max((len(run) for run in re.findall(r"`{3,}", text)), default=2))
    return f"{fence}\n{text}\n{fence}"


def write_today(companies):
    ready = sorted([c for c in companies if c.get("status") == "ready" and not problems(c)], key=queue_order)
    limit = max(0, min(10, int(config().get("daily_limit", 5))))
    today = dt.date.today().isoformat()
    recorded_today = sum(c.get("sent_on") == today for c in companies)
    ready = ready[:max(0, limit - recorded_today)]
    due = [(c, *followup_due(c)) for c in sorted(companies, key=queue_order) if followup_due(c)]
    n = lambda s: sum(1 for c in companies if c.get("status", "research") == s)
    contacted = sum(bool(c.get("sent_on")) for c in companies)
    L = [f"# internzero: {dt.date.today():%A %d %B %Y}", "",
         f"**{contacted} contacted** · {n('replied')} replied · {len(ready)} ready · "
         f"{len(due)} follow-ups due", "",
         "Tick a box only after you take the action yourself.",
         "Ordered by dated signal: role, launch, funding.", ""]
    if due:
        L += ["## Follow-ups due", ""]
        for c, i, d in due:
            p = c["contacts"][0]
            text = c.get("followups", [])[i] if len(c.get("followups", [])) > i else ""
            L += [f"- [ ] FOLLOWUP {c['slug']}: {c['company']}, follow-up {i + 1} to {p['name']} ({p.get('email', '')})",
                  "", block(text or "(write a one-line follow-up with a new detail)"), ""]
    if ready:
        L += ["## Ready notes", ""]
    for c in ready:
        L += [f"### {c['company']}", "", f"{c.get('one_liner', '')}  ",
              f"Stage: {c['stage']} · HQ: {c['hq']} · [site]({c['website']})", ""]
        for p in c["contacts"]:
            L.append(f"- **{p['name']}**, {p['title']}: `{p.get('email') or 'no email found'}` "
                     f"({p.get('deliverability', 'unchecked')}"
                     f"{': ' + p['deliverability_note'] if p.get('deliverability_note') else ''})"
                     + (f" · [address source]({p['deliverability_source']})" if p.get("deliverability_source") else ""))
        if c.get("signal"):
            sg = c["signal"]
            L.append(f"- Signal: {sg.get('title', '')}" + (f" ({sg['posted']})" if sg.get("posted") else "") +
                     (f" · {sg['url']}" if sg.get("url") else ""))
        L += ["", f"**Subject:** {c['email']['subject']}", "", block(c["email"]["body"]), "",
              f"- [ ] SENT {c['slug']}", ""]
    waiting = [c for c in companies if c.get("status") == "sent" and not followup_due(c)]
    if waiting:
        L += ["## Waiting on reply", ""] + [f"- [ ] REPLIED {c['slug']}: {c['company']} (sent {c['sent_on']})" for c in waiting] + [""]
    workspace_path("today.md").write_text("\n".join(L))


def stats(companies):
    """Local counts by signal, not the launch ledger."""
    out = {}
    for c in companies:
        if not c.get("sent_on"):
            continue
        a = (c.get("signal") or {}).get("type") or "unlabeled"
        row = out.setdefault(a, {"sent": 0, "replied": 0})
        row["sent"] += 1
        row["replied"] += bool(c.get("replied_on"))
    for row in out.values():
        row["reply_rate"] = round(row["replied"] / row["sent"], 2) if row["sent"] else 0
    return out


def report_problems(companies, *, recover_slug=None, response_slug=None):
    bad = {}
    for c in companies:
        candidate = dict(c, followups=[]) if response_slug is not None and c.get("slug") == response_slug else c
        bad[c["_path"].name] = problems(candidate, recover_note=recover_slug is not None and c.get("slug") == recover_slug)
    for name, errors in bad.items():
        if errors:
            print(f"✗ {name}: " + "; ".join(errors))
    return any(bad.values())


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "mark":
        companies = load()
        slug, kind = sys.argv[2], sys.argv[3].upper()
        if kind != "UNDO" and report_problems(
            companies, recover_slug=slug if kind in ("REWRITE", "SKIP") else None,
            response_slug=slug if kind in ("AUTO_REPLIED", "REPLIED") else None,
        ):
            sys.exit(1)
        c = next((company for company in companies if company.get("slug") == slug), None)
        if not c:
            sys.exit(f"no company {sys.argv[2]}")
        defer_ticks = kind == "UNDO" and any(problems(company) for company in companies)
        recorded = [] if defer_ticks else apply_ticks(companies)
        for action in recorded:
            print("recorded", action)
        ok = f"{kind} {c['slug']}" not in recorded and apply_action(c, kind, sys.argv[4] if len(sys.argv) > 4 else "")
        if not ok:
            print(f"nothing to change ({c['company']} is {c.get('status', 'research')})")
        else:
            msg = f"recorded: {c['company']} is now {c.get('status')}"
            days = FOLLOWUP_DAYS
            n = len(c.get("followups_sent", []))
            if c.get("status") == "sent" and n < len(days):
                due = dt.date.fromisoformat(c["sent_on"]) + dt.timedelta(days=days[n])
                msg += f"; follow-up {n + 1} due {due:%a %b %d} if no reply"
            if kind == "BOUNCED":
                person = next_contact(c)
                msg += f"; next contact: {person['name']}" if person else "; research another contact"
            print(msg)
        if kind == "UNDO" and report_problems(companies):
            return
        if defer_ticks:
            for action in apply_ticks(companies):
                print("recorded", action)
        write_pipeline(companies)
        write_today(companies)
        return
    if len(sys.argv) >= 2 and sys.argv[1] == "stats":
        print(json.dumps(stats(load()), indent=1))
        return
    companies = load()
    if report_problems(companies):
        sys.exit(1)
    if "--check" in sys.argv:
        return
    for d in apply_ticks(companies):
        print("recorded", d)
    workspace_path(".").mkdir(parents=True, exist_ok=True)
    write_pipeline(companies)
    write_today(companies)
    print(f"{len(companies)} companies · today.md written")


if __name__ == "__main__":
    main()

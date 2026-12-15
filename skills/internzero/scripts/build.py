#!/usr/bin/env python3
"""Build the local pipeline and record events reported by the student.

  python3 scripts/build.py --check
  python3 scripts/build.py --recheck-ready
  python3 scripts/build.py
  python3 scripts/build.py review <slug> <yes|no|"leaning no">
  python3 scripts/build.py mark <slug> <READY|SENT|FOLLOWUP|REPLIED|AUTO_REPLIED|BOUNCED|CLOSE|SKIP|REWRITE|CALL|INTERVIEW|OA|OFFER|UNDO>
  python3 scripts/build.py stats
  python3 scripts/build.py block <address|domain|company|name>
  python3 scripts/build.py delete <slug>
  python3 scripts/build.py delete --all --yes

Data and optional config.json live in ~/.internzero/, never in the checkout.
Build and mark purge personal data untouched for retain_days (default 180, minimum 30).
Deleting all workspace data requires --yes and preserves the permanent do-not-contact list.
"""
import csv, datetime as dt, hashlib, json, os, re, shutil, sys
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from . import lint
    from .signals import public_url
else:
    import lint
    from signals import public_url

ROOT = Path.home() / ".internzero"
REQUIRED = ("slug", "company", "website", "hq", "stage", "sources")
FOLLOWUP_DAYS = (4, 10)
DNC_FILE = "do-not-contact.md"
RETAIN_DAYS = 180


def workspace_path(relative):
    root = ROOT.parent.resolve() / ROOT.name
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or any((p / ".git").exists() for p in (path, *path.parents)):
        raise ValueError("internzero data must stay in ~/.internzero outside any Git workspace")
    return path


def config():
    path = workspace_path("config.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def workspace_mkdir(relative):
    path = workspace_path(relative)
    root = workspace_path(".")
    directories = (path, *path.parents)
    for directory in reversed(directories[:directories.index(root) + 1]):
        directory.mkdir(mode=0o700, exist_ok=True)
        directory.chmod(0o700)


def workspace_open(relative, *, newline=None):
    path = workspace_path(relative)
    workspace_mkdir(path.parent)

    def private_open(name, flags):
        fd = os.open(name, flags & ~os.O_TRUNC, 0o600)
        try:
            if hasattr(os, "fchmod"):
                os.fchmod(fd, 0o600)
            else:
                os.chmod(name, 0o600)
            os.ftruncate(fd, 0)
        except BaseException:
            os.close(fd)
            raise
        return fd

    return open(path, "w", encoding="utf-8", newline=newline, opener=private_open)


def workspace_write(relative, text):
    with workspace_open(relative) as file:
        file.write(text)


def load():
    out = []
    for p in sorted(workspace_path("companies").glob("*.json")):
        p = workspace_path(p)
        c = json.loads(p.read_text(encoding="utf-8"))
        c["_path"] = p
        c["_modified"] = p.stat().st_mtime_ns
        out.append(c)
    return out


def save(c):
    workspace_write(c["_path"], json.dumps({k: v for k, v in c.items() if k not in ("_path", "_modified")},
                                           indent=2, ensure_ascii=False) + "\n")
    c["_modified"] = c["_path"].stat().st_mtime_ns


SIGNAL_RANK = {"role": 0, "launch": 1, "funding": 2}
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


def review_record(email, verdict):
    text = json.dumps([email.get("subject"), email.get("body")], ensure_ascii=False)
    return {"verdict": verdict, "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}


def has_approved_review(c):
    email = c.get("email") or {}
    review = email.get("founder_review")
    return isinstance(review, dict) and review == review_record(email, "yes")


def problems(c, *, companies=(), check_review=True):
    errs = [f"missing {key}" for key in REQUIRED if not c.get(key)]
    if c.get("slug") and c["_path"].stem != c["slug"]:
        errs.append("file name must match slug")
    if c.get("status", "research") in ("research", "rewrite", "ready") and (who := dnc_match(c)):
        errs.append(f"{who} is on the do-not-contact list; skip or delete this record")
    ignored = {"_path", "_modified", "_undo", "_undo_history", "ledger_events"}
    if c.get("status") != "ready":
        ignored.update(("email", "followups"))
    if PLACEHOLDER.search(json.dumps({k: v for k, v in c.items() if k not in ignored})):
        errs.append("placeholder text left in")
    if c.get("status") == "sent" and not invalid_primary(c):
        first_pending = len(c.get("followups_sent", []))
        pending = c.get("followups", [])[first_pending:len(FOLLOWUP_DAYS)]
        if any(PLACEHOLDER.search(text) for text in pending):
            errs.append("placeholder text left in pending follow-up")
        for number, text in enumerate(pending, first_pending + 1):
            proof = c.get("followup_proof", {}).get(str(number), {})
            errs.extend(f"follow-up {number}: {error}"
                        for error in lint.proof_problems(proof, text, c.get("sources", [])))
    if c.get("status") == "ready":
        profile = workspace_path("profile.md")
        errs.extend(lint.problems(c, profile.read_text(encoding="utf-8") if profile.exists() else "", companies))
        if check_review and not has_approved_review(c):
            errs.append("READY requires a founder review verdict of yes on the current text")
        contact = (c.get("contacts") or [{}])[0]
        if (not contact.get("email") or contact.get("deliverability") not in ("verified", "likely", "guess")
                or not public_url(contact.get("deliverability_source", ""))):
            errs.append("first contact needs an address, confidence and source")
    return errs


# ---------- recording what the person did ----------
TICK = re.compile(r"^- \[[xX]\] (SENT|FOLLOWUP|REPLIED|CLOSE) (.+?)(?=: |$)")


def apply_ticks(companies, *, deleted_slug=None):
    f = workspace_path("today.md")
    if not f.exists():
        return [], []
    by_slug = {c["slug"]: c for c in companies if c.get("slug")}
    ticks = {}
    fence = 0
    lines = f.read_text(encoding="utf-8").splitlines()
    queue_date = None
    if lines and lines[0].startswith("# internzero: "):
        try:
            queue_date = dt.datetime.strptime(lines[0], "# internzero: %A %d %B %Y").date()
        except ValueError:
            pass
    for raw_line in lines:
        line = raw_line.strip()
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
        if m and m[2] != deleted_slug:
            ticks.setdefault(m.groups(), raw_line)
    unmatched = sorted({slug for _, slug in ticks if slug not in by_slug})
    if unmatched:
        print("Warning: checked actions have no record for: " + ", ".join(unmatched))
    done = []
    pending = []
    for (kind, slug), line in ticks.items():
        if slug not in by_slug:
            pending.append(line)
        elif apply_action(by_slug[slug], kind, companies=companies, checked=True,
                          sent_date=queue_date if kind == "SENT" else None):
            done.append(f"{kind} {slug}")
    return done, pending


def followup_due(c, *, include_future=False, check_suppression=True):
    days = FOLLOWUP_DAYS
    if c.get("status") != "sent" or not c.get("sent_on"):
        return None
    if check_suppression:
        entries = do_not_contact()
        latest = next((e for e in reversed(c.get("ledger_events", [])) if e["kind"] == "SENT"), {})
        if dnc_match(c, entries=entries) or contact_blocked(
                {"name": latest.get("person"), "email": latest.get("address")}, entries):
            return None
    n = len(c.get("followups_sent", []))
    if n >= len(days):
        return None
    due = dt.date.fromisoformat(c["sent_on"]) + dt.timedelta(days=days[n])
    return (n, due) if include_future or due <= dt.date.today() else None


def note_feedback(line):
    path = workspace_path("feedback.md")
    head = "# What I've told internzero\n\nEvery run reads this. Edit freely.\n\n"
    text = path.read_text(encoding="utf-8") if path.exists() else head
    line = " ".join(line.splitlines())
    workspace_write(path, text + f"- {dt.date.today().isoformat()}: {line}\n")


def legacy_events(c):
    events = []
    if c.get("sent_on"):
        events.append({"kind": "SENT", "date": c["sent_on"]})
        events.extend({"kind": "FOLLOWUP", "date": date} for date in c.get("followups_sent", []))
        if c.get("status") == "auto_replied" or (c.get("_undo") or {}).get("status") == "auto_replied":
            events.append({"kind": "AUTO_REPLIED"})
        if c.get("replied_on"):
            events.append({"kind": "REPLIED", "date": c["replied_on"]})
    if c.get("status") == "skipped" or c.get("skip_reason") is not None:
        events.append({"kind": "SKIP"})
    return events


LEDGER_MARKS = ("SENT", "FOLLOWUP", "REPLIED", "AUTO_REPLIED", "SKIP", "CALL", "INTERVIEW", "OA", "OFFER")
MILESTONES = ("CALL", "INTERVIEW", "OA", "OFFER")
REPLIES = ("REPLIED", "AUTO_REPLIED")
TEAM_INBOXES = {"contact", "hello", "hi", "info", "team", "support", "jobs", "careers", "hiring",
                "founder", "founders", "press", "sales"}


def contact_address(person):
    return (person.get("email") or "").strip().lower()


def primary_address(c):
    return contact_address((c.get("contacts") or [{}])[0])


def invalid_primary(c):
    return (c.get("contacts") or [{}])[0].get("deliverability") == "invalid"


def is_team_address(address):
    return (address or "").split("@", 1)[0].strip().lower() in TEAM_INBOXES


def reply_event(c, kind, today, history, address):
    current = primary_address(c)
    address = address.lower() or current
    sends = [i for i, event in enumerate(history) if event["kind"] == "SENT"]
    if not sends:
        return None, False
    target = next((i for i in reversed(sends) if address and history[i].get("address") == address), sends[-1])
    active = target == sends[-1]
    preceding_send = target
    for i, event in enumerate(history[target + 1:], target + 1):
        if event["kind"] == "SENT":
            preceding_send = i
        elif (event["kind"] in (kind, "REPLIED") and event.get("send_index", preceding_send) == target):
            return None, active
    return {"kind": kind, "date": today, "address": address or None, "send_index": target}, active


def send_event(c, kind, today, history):
    primary = (c.get("contacts") or [{}])[0]
    if kind == "FOLLOWUP":
        first = next(event for event in reversed(history) if event["kind"] == "SENT")
        attribution = {key: first.get(key) for key in ("address", "person", "signal", "proof_rung")}
        number = len(c["followups_sent"])
        rung = c.get("followup_proof", {}).get(str(number), {}).get("proof_rung", attribution["proof_rung"])
        attribution["proof_rung"] = rung if type(rung) is int and rung in (1, 2, 3) else 1
    else:
        rung = (c.get("email") or {}).get("proof_rung", 1)
        address = primary_address(c)
        name = " ".join((primary.get("name") or "").casefold().split())
        attribution = {"address": address or None,
                       "person": name if name and not is_team_address(address) else None,
                       "signal": (c.get("signal") or {}).get("type"),
                       "proof_rung": rung if type(rung) is int and rung in (1, 2, 3) else 1}
    return {"kind": kind, "date": today, **attribution}


def undo_legacy_reply(c):
    history = c.get("ledger_events", [])
    latest_send = next((i for i in range(len(history) - 1, -1, -1) if history[i]["kind"] == "SENT"), None)
    status = "sent"
    if latest_send is not None:
        for index in range(len(history) - 1, latest_send, -1):
            event = history[index]
            if event.get("send_index", latest_send) != latest_send:
                continue
            if event["kind"] == "REPLIED":
                del history[index]
            elif event["kind"] == "AUTO_REPLIED":
                status = "auto_replied"
    c.pop("replied_on", None)
    c["status"] = status


def apply_action(c, kind, note="", *, companies=None, sent_date=None, checked=False):
    """Record an action the student already took; never deliver a note."""
    if c.get("purged_on"):
        return False
    if companies is None and kind in ("READY", "SENT", "UNDO"):
        companies = load()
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
            if c.get("_undo_history"):
                c["_undo"] = c["_undo_history"].pop()
                if not c["_undo_history"]:
                    del c["_undo_history"]
            for field, value in previous.items():
                if field == "contacts":
                    continue
                if field == "ledger_length":
                    if value is None:
                        c.pop("ledger_events", None)
                    else:
                        del c["ledger_events"][value:]
                    continue
                if value is None:
                    c.pop(field, None)
                else:
                    c[field] = value
        elif c.get("status") == "replied" and c.get("sent_on"):
            undo_legacy_reply(c)
        else:
            return False
        if c.get("status") == "ready" and problems(c, companies=companies):
            c["status"] = "rewrite"
        save(c)
        return True

    fields = ("status", "skip_reason", "rewrite_note", "ready_on", "ready_before", "sent_on",
              "followups_sent", "replied_on")
    previous = {field: deepcopy(c.get(field)) for field in fields}
    today = (sent_date if kind == "SENT" and sent_date is not None else dt.date.today()).isoformat()
    note = (note or "").strip()[:500]
    company = c.get("company") or c.get("slug")
    history = c["ledger_events"] if "ledger_events" in c else legacy_events(c)
    event = None
    if kind == "SKIP" and c.get("status") in ("ready", "research", "rewrite"):
        c["status"], c["skip_reason"] = "skipped", note
        note_feedback(f"Skipped {company}" + (f": {note}" if note else ""))
    elif kind == "REWRITE" and c.get("status") in ("ready", "research"):
        c["status"], c["rewrite_note"] = "rewrite", note
        note_feedback(f"Asked to rewrite {company}" + (f": {note}" if note else ""))
    elif kind == "READY" and c.get("status") in ("research", "rewrite"):
        candidate = lint.ready_candidate(c)
        errors = problems(candidate, companies=companies)
        if errors:
            print(f"✗ {c['slug']}: " + "; ".join(errors))
            return False
        c["status"], c["ready_on"] = candidate["status"], candidate["ready_on"]
    elif kind == "SENT" and (c.get("status") == "ready" or c.get("ready_before")):
        errors = problems(dict(c, status="ready"), companies=companies)
        if errors:
            print(f"Warning: recording reported send for {c['slug']} despite: " + "; ".join(errors))
        c["status"], c["sent_on"] = "sent", today
        c.pop("ready_before", None)
        c.pop("followups_sent", None)
        c.pop("replied_on", None)
    elif kind == "FOLLOWUP" and followup_due(c, check_suppression=not checked):
        c.setdefault("followups_sent", []).append(today)
    elif kind == "BOUNCED" and c.get("status") == "sent" and c.get("contacts"):
        previous["contacts"] = [deepcopy(c["contacts"][0])]
        c["contacts"][0].update(deliverability="invalid", bounced=True, deliverability_note="reported bounce")
        c["status"] = "research"
    elif kind in REPLIES:
        event, active = reply_event(c, kind, today, history, note)
        if event is None:
            return False
        if active and c.get("status") in ("sent", "auto_replied"):
            if kind == "REPLIED":
                c["status"], c["replied_on"] = "replied", today
            else:
                c["status"] = "auto_replied"
    elif kind == "CLOSE" and c.get("status") != "closed":
        c["status"] = "closed"
    elif kind in MILESTONES and any(event["kind"] == "SENT" for event in history):
        if any(event["kind"] == kind for event in history):
            return False
    else:
        return False
    if "_undo" in c:
        c.setdefault("_undo_history", []).append(c["_undo"])
    c["_undo"] = {field: value for field, value in previous.items() if value != c.get(field)}
    if kind in LEDGER_MARKS:
        c["_undo"]["ledger_length"] = len(history) if "ledger_events" in c else None
        if kind in ("SENT", "FOLLOWUP"):
            event = send_event(c, kind, today, history)
        elif event is None:
            event = {"kind": kind, "date": today}
        c.setdefault("ledger_events", history).append(event)
    elif kind == "CLOSE" and history and "ledger_events" not in c:
        c["_undo"]["ledger_length"] = None
        c["ledger_events"] = history
    save(c)
    return True


def next_contact(c):
    contacts = c.get("contacts") or []
    bounced = {contact_address(p) for p in contacts if p.get("bounced") and contact_address(p)}
    entries = do_not_contact()
    return next((p for p in contacts[1:] if not p.get("bounced") and not dnc_match(c, p, entries)
                 and p.get("deliverability") != "invalid" and p.get("name") != contacts[0].get("name")
                 and contact_address(p) not in bounced), None)


def dnc_key(text):
    return " ".join((text or "").casefold().split())


def dnc_entry(line):
    return dnc_key(re.sub(r"^\s*[-*]\s+", "", line))


def do_not_contact():
    path = workspace_path(DNC_FILE)
    if not path.exists():
        return set()
    return {entry for line in path.read_text(encoding="utf-8").splitlines()
            if (entry := dnc_entry(line)) and not entry.startswith("#")}


def add_do_not_contact(entry):
    entry = " ".join(entry.split())
    if not entry or entry.startswith("#") or dnc_entry(entry) != dnc_key(entry):
        sys.exit("usage: build.py block <address|domain|company|name>")
    path = workspace_path(DNC_FILE)
    if dnc_key(entry) in do_not_contact():
        return False
    text = path.read_text(encoding="utf-8") if path.exists() else "# Do not contact\n"
    workspace_write(path, text + ("" if text.endswith("\n") else "\n") + f"- {entry}\n")
    return True


def domain_blocked(domain, entries):
    domain = (domain or "").casefold().rstrip(".")
    return bool(domain) and any(domain == entry or domain.endswith("." + entry)
                                for entry in (e.removeprefix("@").rstrip(".") for e in entries))


def contact_blocked(person, entries):
    address = dnc_key(person.get("email"))
    return (address in entries or dnc_key(person.get("name")) in entries
            or domain_blocked(address.rpartition("@")[2], entries))


def dnc_match(c, person=None, entries=None):
    entries = do_not_contact() if entries is None else entries
    if not entries:
        return None
    website = (c.get("website") or "").strip()
    try:
        host = urlsplit(website if "://" in website else "//" + website).hostname
    except ValueError:
        host = None
    if {dnc_key(c.get("company")), dnc_key(c.get("slug"))} & entries or domain_blocked(host, entries):
        return "company"
    if person is None:
        person = (c.get("contacts") or [{}])[0]
    return "contact" if contact_blocked(person, entries) else None


def remove_feedback(companies):
    names = {c.get("company") or c.get("slug") for c in companies} - {None, ""}
    if not names:
        return
    path = workspace_path("feedback.md")
    if not path.is_file():
        return
    original = path.read_text(encoding="utf-8")
    kept = []
    removing = False
    for line in original.splitlines(keepends=True):
        match = re.match(r"^- \d{4}-\d{2}-\d{2}: (?:Skipped|Asked to rewrite) (.*)$", line)
        if match:
            removing = any(match[1] == name or match[1].startswith(name + ": ") for name in names)
        if not removing:
            kept.append(line)
    if (text := "".join(kept)) != original:
        workspace_write(path, text)


def delete_record(slug):
    if not slug or Path(slug).name != slug or "\\" in slug or slug.startswith("-") or slug in (".", ".."):
        sys.exit("usage: build.py delete <slug> | build.py delete --all --yes")
    directory = workspace_path(".") / "companies"
    path = directory / f"{slug}.json"
    if directory.is_symlink() or path.is_symlink():
        sys.exit("refusing to delete a symlinked company record")
    if not workspace_path(path).is_file():
        return False
    try:
        name = json.loads(path.read_text(encoding="utf-8")).get("company")
    except (AttributeError, ValueError):
        name = None
    remove_feedback([{"company": name, "slug": slug}])
    path.unlink()
    return True


def delete_everything():
    root = workspace_path(".")
    if not root.exists():
        return []
    if (root / DNC_FILE).is_symlink():
        sys.exit(f"refusing to delete the workspace while {DNC_FILE} is a symlink")
    items = [p for p in sorted(root.iterdir()) if p.name != DNC_FILE]
    for path, directories, files in os.walk(root, followlinks=False):
        if ".git" in directories or ".git" in files:
            sys.exit(f"refusing to delete a workspace containing a Git repository: {path}")
    for item in items:
        if not item.is_symlink() and item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()
    return [p.name for p in items]


def retain_days():
    try:
        days = int(config().get("retain_days", RETAIN_DAYS))
    except (TypeError, ValueError, OverflowError):
        return RETAIN_DAYS
    return max(30, days)


def last_activity(c):
    dates = [dt.date.fromtimestamp(c["_modified"] / 1_000_000_000)]
    values = [c.get(key) for key in ("sent_on", "replied_on", "ready_on")]
    values += list(c.get("followups_sent") or []) + [e.get("date") for e in c.get("ledger_events") or []]
    for value in values:
        try:
            dates.append(dt.date.fromisoformat(str(value)[:10]))
        except ValueError:
            pass
    return max(dates)


def purged_record(c, today):
    history = c["ledger_events"] if "ledger_events" in c else legacy_events(c)
    people = {}
    events = []
    for event in history:
        kept = {k: event[k] for k in ("kind", "date", "signal", "proof_rung", "send_index") if k in event}
        person = event.get("person")
        if person and not is_team_address(event.get("address")):
            kept["person"] = people.setdefault(person, f"person-{len(people) + 1}")
        events.append(kept)
    out = {k: c[k] for k in ("slug", "company", "website", "hq", "stage", "sent_on", "replied_on", "_path")
           if k in c}
    out.update(sources=[c["website"]] if c.get("website") else [],
               status="skipped" if c.get("status") == "skipped" else "closed",
               ledger_events=events, purged_on=today.isoformat())
    if (c.get("signal") or {}).get("type"):
        out["signal"] = {"type": c["signal"]["type"]}
    return out


def purge_old(companies, today=None):
    today = today or dt.date.today()
    days = retain_days()
    expired = []
    for index, c in enumerate(companies):
        if c.get("purged_on") or (today - last_activity(c)).days < days:
            continue
        companies[index] = purged_record(c, today)
        save(companies[index])
        expired.append(c)
    remove_feedback(expired)
    removed = [c.get("slug") or c["_path"].stem for c in expired]
    export = workspace_path("Connections.csv")
    if export.is_file() and (today - dt.date.fromtimestamp(export.stat().st_mtime)).days >= days:
        (workspace_path(".") / "Connections.csv").unlink()
        removed.append("Connections.csv")
    if removed:
        print(f"removed personal data untouched for {days} days: " + ", ".join(removed))


# ---------- pipeline.csv + today.md ----------
def spreadsheet_cell(value):
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def write_pipeline(companies):
    cols = ["slug", "company", "status", "stage", "hq", "contact", "title", "email", "deliverability",
            "address_source", "next_contact", "sent_on", "followups_sent", "replied_on", "website"]
    with workspace_open("pipeline.csv", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for c in companies:
            p = (c.get("contacts") or [{}])[0]
            row = [c["slug"], c["company"], c.get("status", "research"), c.get("stage", ""), c.get("hq", ""),
                        p.get("name", ""), p.get("title", ""), p.get("email", ""),
                        p.get("deliverability", ""),
                        p.get("deliverability_source", ""), (next_contact(c) or {}).get("name", ""), c.get("sent_on", ""),
                        len(c.get("followups_sent", [])), c.get("replied_on", ""), c.get("website", "")]
            w.writerow(map(spreadsheet_cell, row))


def block(text):
    text = (text or "").strip()
    fence = "`" * (1 + max((len(run) for run in re.findall(r"`{3,}", text)), default=2))
    return f"{fence}\n{text}\n{fence}"


def write_today(companies, *, valid=None, pending=()):
    eligible = valid if valid is not None else [c for c in companies if not problems(c, companies=companies)]
    entries = do_not_contact()
    ready = sorted([c for c in eligible if c.get("status") == "ready" and not dnc_match(c, entries=entries)],
                   key=queue_order)
    limit = max(0, min(10, int(config().get("daily_limit", 5))))
    today = dt.date.today().isoformat()
    recorded_today = sum(c.get("sent_on") == today for c in companies)
    ready = ready[:max(0, limit - recorded_today)]
    due = []
    blocked = []
    for c in sorted(eligible, key=queue_order):
        if (followup := followup_due(c)) is not None:
            if invalid_primary(c):
                blocked.append(c)
            else:
                due.append((c, *followup))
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
    if blocked:
        L += ["## Follow-ups withheld", ""]
        for c in blocked:
            person = next_contact(c)
            suggestion = f"Review next contact: {person['name']}." if person else "Research another contact."
            L += [f"- {c['company']}: the original address is invalid. {suggestion}"]
        L.append("")
    if ready:
        L += ["## Ready notes", ""]
    for c in ready:
        L += [f"### {c['company']}", "", f"{c.get('one_liner', '')}  ",
              f"Stage: {c['stage']} · HQ: {c['hq']} · [site]({c['website']})", ""]
        for p in c["contacts"]:
            if dnc_match(c, p, entries):
                continue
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
    waiting = [c for c in eligible if c.get("status") == "sent" and not followup_due(c)]
    if waiting:
        L += ["## Waiting on reply", ""] + [f"- [ ] REPLIED {c['slug']}: {c['company']} (sent {c['sent_on']})" for c in waiting] + [""]
    if pending:
        L += ["## Checked actions without a matching record", "", *pending, ""]
    workspace_write("today.md", "\n".join(L))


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


def valid_records(companies, *, recheck_ready=False, persist=True):
    history = [dict(c) for c in companies]
    valid = []
    for c in companies:
        errors = problems(c, companies=history)
        if errors and c.get("status") == "ready" and (recheck_ready or not has_approved_review(c) or dnc_match(c)):
            action = "returned to draft" if persist else "would return to draft"
            print(f"{c['_path'].name}: {action}: " + "; ".join(errors))
            if persist:
                c.update(status="rewrite", ready_before=True)
                save(c)
            else:
                c = dict(c, status="rewrite", ready_before=True)
            errors = problems(c, companies=history)
        if errors:
            print(f"✗ {c['_path'].name}: " + "; ".join(errors))
        else:
            valid.append(c)
    return valid


def write_outputs(companies, *, pending=(), recheck_ready=False):
    valid = valid_records(companies, recheck_ready=recheck_ready)
    write_pipeline(valid)
    write_today(companies, valid=valid, pending=pending)
    return len(valid)


def main():
    if any(arg in ("-h", "--help") for arg in sys.argv[1:]):
        print(__doc__.strip())
        return
    if sys.argv[1:2] == ["block"]:
        entry = " ".join(sys.argv[2:])
        added = add_do_not_contact(entry)
        print("added to do-not-contact" if added else "already on do-not-contact")
        companies = load()
        recorded, pending = apply_ticks(companies)
        for action in recorded:
            print("recorded", action)
        write_outputs(companies, pending=pending)
        return
    if sys.argv[1:2] == ["delete"]:
        args = sys.argv[2:]
        if args == ["--all", "--yes"]:
            removed = delete_everything()
            print("deleted: " + (", ".join(removed) if removed else "nothing to delete"))
            if (workspace_path(".") / DNC_FILE).is_file():
                print(f"kept {DNC_FILE} so listed contacts stay blocked")
            return
        if len(args) != 1:
            sys.exit("usage: build.py delete <slug> | build.py delete --all --yes")
        slug = args[0]
        if not delete_record(slug):
            sys.exit(f"no company {slug}")
        companies = load()
        recorded, pending = apply_ticks(companies, deleted_slug=slug)
        for action in recorded:
            print("recorded", action)
        write_outputs(companies, pending=pending)
        print(f"deleted {slug}")
        return
    if sys.argv[1:2] == ["review"]:
        if len(sys.argv) != 4 or sys.argv[3] not in ("yes", "no", "leaning no"):
            sys.exit('usage: build.py review <slug> <yes|no|"leaning no">')
        slug, verdict = sys.argv[2:]
        c = next((company for company in load() if company.get("slug") == slug), None)
        email = (c or {}).get("email") or {}
        if not email.get("subject") or not email.get("body"):
            sys.exit(f"no saved note for {slug}")
        email["founder_review"] = review_record(email, verdict)
        save(c)
        print(f"{slug}: recorded founder review: {verdict}")
        return
    if len(sys.argv) >= 4 and sys.argv[1] == "mark":
        companies = load()
        slug, kind = sys.argv[2], sys.argv[3].upper()
        c = next((company for company in companies if company.get("slug") == slug), None)
        if c is None:
            sys.exit(f"no company {slug}")
        recorded, pending = apply_ticks(companies)
        for action in recorded:
            print("recorded", action)
        action = f"{kind} {slug}"
        note = sys.argv[4] if len(sys.argv) > 4 else ""
        ok = (action not in recorded or (kind in REPLIES and note)) and apply_action(
            c, kind, note, companies=companies)
        if not ok:
            print(f"nothing to change ({c.get('company') or slug} is {c.get('status', 'research')})")
        else:
            msg = f"recorded: {c.get('company') or slug} is now {c.get('status')}"
            if (followup := followup_due(c, include_future=True)) is not None:
                n, due = followup
                msg += f"; follow-up {n + 1} due {due:%a %b %d} if no reply"
            if kind == "BOUNCED" and dnc_match(c, {}) != "company":
                person = next_contact(c)
                msg += f"; next contact: {person['name']}" if person else "; research another contact"
            print(msg)
        purge_old(companies)
        write_outputs(companies, pending=pending)
        if kind == "READY" and not ok:
            sys.exit(1)
        return
    if len(sys.argv) >= 2 and sys.argv[1] == "stats":
        print(json.dumps(stats(load()), indent=1))
        return
    companies = load()
    if "--check" in sys.argv:
        if len(valid_records(companies, persist=False)) != len(companies):
            sys.exit(1)
        return
    recorded, pending = apply_ticks(companies)
    for d in recorded:
        print("recorded", d)
    purge_old(companies)
    count = write_outputs(companies, pending=pending, recheck_ready="--recheck-ready" in sys.argv)
    print(f"{count} companies · today.md written")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Check a draft against local evidence and other notes: python3 scripts/lint.py <slug>."""
import argparse
import datetime as dt
import re
import urllib.parse

if __package__:
    from .signals import public_url
else:
    from signals import public_url


MAX_WORDS = 90
BANNED = (
    "hope this finds you", "i'm passionate", "i am passionate", "i came across", "pick your brain",
    "synergy", "rockstar", "ninja", "circle back", "touch base", "i'm reaching out", "i am reaching out",
    "dream company", "huge fan", "i'd love to connect", "deeply resonate", "at the intersection of",
    "in today's fast-paced", "game-changer",
)
FUNDING_OPENER = re.compile(r"\b(?:congrats|congratulations)\b.*\b(?:round|funding|raising|raise|series|seed)\b", re.I)
GREETING = re.compile(r"(?:hi|hello|hey) [^\n.!?,:]+[,:!]", re.I)
ASK = re.compile(r"\b(?:could|can|would|will|may) (?:you|we|i)\b|^(?:please|let me know|do you|are you)\b", re.I)
CALL_ASK = re.compile(
    r"(?:(?:could|can|would) we (?:have|do|schedule) a 15[- ]minute (?:call|chat)"
    r"|(?:could|can|would) we (?:talk|chat) for 15 minutes"
    r"|(?:do you have|would you have|are you free for) (?:a )?15[- ]minute (?:call|chat)"
    r"|(?:do you have|would you have) 15 minutes (?:to talk|for a call)) this week\?", re.I,
)
CONDITION = r"(?:if|unless|assuming|supposing|in case)"
IDEA = re.compile(rf"^(?:{CONDITION}\b[^,;]+[,;] )?(?:i could |i would |i'd |one idea is to )")
ADVERBS = r"(?:(?:also|already|currently|now|previously|still) )*"
PARTICIPLE = (r"(?:been|built|contributed|created|developed|done|graduated|had|implemented|led|made|"
              r"maintained|managed|run|shipped|studied|worked|written)")
CONDITIONAL_VERB = re.compile(rf"\b{CONDITION} i {ADVERBS}"
                              r"(?:am|build|contribute|create|develop|graduate|have|implement|lead|"
                              r"maintain|make|manage|run|ship|study|work|write)\b")
STUDENT_CLAIM = re.compile(
    rf"\b(?:i {ADVERBS}"
    r"(?:am|build|built|contribute|contributed|create|created|develop|developed|graduate|graduated|have|"
    r"implement|implemented|lead|led|made|maintain|maintained|make|manage|managed|ran|run|ship|shipped|"
    rf"study|studied|was|work|worked|write|wrote)|i'd {ADVERBS}{PARTICIPLE}|i'm|i've|"
    r"my (?:work|project|tool|graduation))\b"
)
LINK = re.compile(r"(?:(?:https?://|mailto:|www\.)[^\s<>]+|(?<![@\w./])[\w-]+(?:\.[\w-]+)*\.[a-z]{2,24}(?:/[^\s<>]*)?(?![\w.]))", re.I)
MARKUP = re.compile(r"<[/!?a-z][^>]*>|\[[^\]]+\]\([^\n]+\)|[`*_~]{2,}|(?<!\w)[*_][^\s*_][^\n]*?[*_](?!\w)"
                    r"|^[ \t]*(?:#{1,6} |[-*] |\d+\. |>)", re.I | re.M)
WORD = re.compile(r"[\w]+(?:'[\w]+)?")


def normalized(text):
    return " ".join(text.replace("’", "'").casefold().split())


def has_student_claim(text):
    return bool(STUDENT_CLAIM.search(CONDITIONAL_VERB.sub(" ", text)))


def units(body):
    lines = body.strip().splitlines()
    if lines and GREETING.fullmatch(lines[0].strip()):
        lines.pop(0)
    return [part.strip() for line in lines
            for part in re.split(r"(?<=[.!?])\s+", line.strip()) if part.strip()]


def profile_facts(profile):
    return {normalized(re.sub(r"^\s*[-*]\s+", "", line)) for line in profile.splitlines() if line.strip()}


def words(text):
    return WORD.findall(normalized(text))


def opener_pattern(text, company):
    return pattern(text, company)[:4]


def subject_pattern(text, company):
    return pattern(text, company)[:3]


def pattern(text, company):
    text, company = normalized(text), normalized(company)
    if company:
        text = re.sub(r"(?<!\w)" + re.escape(company) + r"(?!\w)", "<company>", text)
    return words(text)


def note_date(record):
    if record.get("ready_on"):
        try:
            date = dt.datetime.fromisoformat(record["ready_on"].removesuffix("Z"))
            return (date if date.tzinfo else date.replace(tzinfo=dt.timezone.utc)).timestamp()
        except ValueError:
            pass
    return (record.get("_modified") or 0) / 1_000_000_000


def unique_note(record, others):
    email = record["email"]
    opener = next(iter(units(email["body"])), "")
    company = record.get("company", "")
    subject = subject_pattern(email["subject"], company)
    first = opener_pattern(opener, company)
    tokens = words(email["body"])
    runs = {tuple(tokens[i:i + 10]) for i in range(len(tokens) - 9)}
    cutoff = note_date(record) if record.get("ready_on") or record.get("_modified") else float("inf")
    prior = [(date, c) for c in others if (date := note_date(c)) < cutoff]
    recent = sorted(prior, key=lambda item: item[0], reverse=True)[:3]
    for _, other in prior:
        note = other["email"]
        tokens = words(note.get("body") or "")
        if any(tuple(tokens[i:i + 10]) in runs for i in range(len(tokens) - 9)):
            return False
    for _, other in recent:
        note, name = other["email"], other.get("company", "")
        if subject == subject_pattern(note.get("subject") or "", name):
            return False
        other_opener = next(iter(units(note.get("body") or "")), "")
        if first == opener_pattern(other_opener, name):
            return False
    return True


def problems(record, profile, companies=()):
    email = record.get("email") or {}
    subject, body = (email.get(key, "").strip() for key in ("subject", "body"))
    if not subject or not body:
        return ["missing note or subject"]

    errors = []
    pieces = units(body)
    opener = pieces[0] if pieces else ""
    if len(body.split()) > MAX_WORDS:
        errors.append(f"note exceeds {MAX_WORDS} words")
    if re.match(r"^re\s*:", subject, re.I):
        errors.append("fake Re: subject")
    if FUNDING_OPENER.search(opener):
        errors.append("funding congratulation opener")
    hits = sorted({phrase for text in (subject, body, *record.get("followups", []))
                   for phrase in BANNED if phrase in normalized(text)})
    if hits:
        errors.append("banned phrasing: " + ", ".join(hits))
    if "\n" in subject or MARKUP.search(subject) or MARKUP.search(body):
        errors.append("note must be plain text")
    links = [match.group().rstrip(".,;!?)]") for match in LINK.finditer(subject + "\n" + body)]
    if len(links) > 1:
        errors.append("note has more than one link")
    for link in links:
        address = link if "://" in link else "https://" + link
        if not public_url(address) or any(k.lower().startswith("utm_") or k.lower() in ("gclid", "fbclid")
                                          for k, _ in urllib.parse.parse_qsl(urllib.parse.urlsplit(address).query)):
            errors.append("note link must be public and untracked")
            break

    facts = profile_facts(profile)
    company_details = {normalized(detail["text"]) for detail in email.get("company_details", [])
                       if detail.get("text") and detail.get("url") in record.get("sources", [])
                       and public_url(detail["url"]) and not has_student_claim(normalized(detail["text"]))}
    if not opener or normalized(opener) not in company_details:
        errors.append("opening needs a sourced company detail")

    asks = [piece for piece in pieces if piece.endswith("?") or ASK.search(piece)]
    if len(asks) != 1:
        errors.append("note needs exactly one ask")
    elif CALL_ASK.fullmatch(asks[0]) is None:
        errors.append("ask must be for a 15-minute call this week")

    backed = company_details | facts
    if ((has_student_claim(normalized(subject)) and normalized(subject) not in facts)
            or any(normalized(piece) not in backed and piece not in asks and not LINK.fullmatch(piece)
                   and not (IDEA.match(normalized(piece)) and not has_student_claim(normalized(piece)))
                   and normalized(piece) not in ("thanks,", "thanks.", "best,", "regards,") for piece in pieces[1:])):
        errors.append("claim without company or profile evidence")

    others = [c for c in companies if c.get("slug") != record.get("slug")
              and (c.get("email") or {}).get("body") and (c.get("email") or {}).get("subject")]
    if not unique_note(record, others):
        errors.append("note too similar to another note")
    return errors


def ready_candidate(record):
    return dict(record, status="ready", ready_on=None, _modified=None)


def main():
    if __package__:
        from . import build
    else:
        import build

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    args = parser.parse_args()
    companies = build.load()
    record = next((c for c in companies if c.get("slug") == args.slug), None)
    if record is None:
        parser.error(f"no company {args.slug}")
    candidate = record if record.get("status") == "ready" else ready_candidate(record)
    errors = build.problems(candidate, companies=companies)
    for error in errors:
        print(error)
    if errors:
        return 1
    print(f"{args.slug}: note passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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
GREETING = re.compile(r"(?:hi|hello|hey) [^\n!?,:]+[,:!](?=\s|$)", re.I)
ASK = re.compile(r"\b(?:could|can|would|will|may) (?:you|we|i)\b|^(?:please|let me know|do you|are you)\b", re.I)
CALL_ASK = re.compile(
    r"(?:(?:could|can|would) we (?:have|do|schedule) a 15[- ]minute (?:call|chat)"
    r"|(?:could|can|would) we (?:talk|chat) for 15 minutes"
    r"|(?:do you have|would you have|are you free for) (?:a )?15[- ]minute (?:call|chat)"
    r"|(?:do you have|would you have) 15 minutes (?:to talk|for a call)) this week\?", re.I,
)
CALL_WORDS = re.compile(r"\b(?:call|chat|talk|meet|meeting|zoom|coffee|phone)\b", re.I)
BIG_ASK = re.compile(r"\b(?:intern|interns|internships?|jobs?|hire|hiring|referrals?|refer me|r[eé]sum[eé]s?|cvs?"
                     r"|apply|applying|application|opportunit(?:y|ies)|openings?)\b", re.I)
MAX_ASK_WORDS = 16
SIGN_OFF = re.compile(r"(?:thanks|thank you|thanks again|best|best regards|all the best|regards|cheers)[,.!]?", re.I)
NAME_WORD = re.compile(r"[^\W\d_][^\W\d_'’.-]*")
CONDITION = r"(?:if|unless|assuming|supposing|in case)"
IDEA = re.compile(rf"^(?:{CONDITION}\b[^,;]+[,;] )?(?:i could |i would |i'd |one idea is to )")
ADVERBS = r"(?:(?:also|already|ever|just|now|once|still|then|[a-z]+ly) )*"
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
ARTIFACT_CLAIM = re.compile(rf"\b(?:i {ADVERBS}(?:(?:have|had) {ADVERBS})?|(?:i'd|i've) {ADVERBS})"
                            r"(?:built|created|developed|implemented|made|shipped|wrote|written)\b")
LINK = re.compile(r"(?:(?:https?://|mailto:|www\.)[^\s<>]+|(?<![@\w./])[\w-]+(?:\.[\w-]+)*\.[a-z]{2,24}(?:/[^\s<>]*)?(?![\w.]))", re.I)
MARKUP = re.compile(r"<[/!?a-z][^>]*>|\[[^\]]+\]\([^\n]+\)|[`*_~]{2,}|(?<!\w)[*_][^\s*_][^\n]*?[*_](?!\w)"
                    r"|^[ \t]*(?:#{1,6} |[-*] |\d+\. |>)", re.I | re.M)
WORD = re.compile(r"[\w]+(?:'[\w]+)?")
# The one line a note may end with on where the address came from (AGENTS.md rule 10), worded by the
# first contact's confidence and naming its recorded source, so it can't carry a claim.
SOURCE_LINES = {
    "verified": "I found your address on {}.",
    "likely": "I inferred your address from a colleague's address on {}.",
    "guess": "I guessed your address from your domain, {}.",
}
SOURCE_MENTION = re.compile(
    r"\b(?:found|got|saw|took|pulled|guessed|inferred|worked out|figured out) your (?:e-?mail|address)\b"
    r"|\byour (?:e-?mail(?: address)?|address) (?:is |was )?(?:published|listed|posted|public|came|comes|from|on)\b"
    r"|\baddress source\b|\bwhere i (?:found|got) your\b"
)


def normalized(text):
    return " ".join(text.replace("’", "'").casefold().split())


def has_student_claim(text):
    return bool(STUDENT_CLAIM.search(CONDITIONAL_VERB.sub(" ", text)))


SENTENCE_SPACE = re.compile(r"(?<=[.!?])\s+")
NONTERMINAL_ABBREVIATION = re.compile(r"(?<!\w)(?:st|dr|mr|ms|mrs|vs|e\.g|i\.e)\.$", re.I)
POSSIBLY_TERMINAL_ABBREVIATION = re.compile(r"(?<!\w)(?:jr|sr|u\.s|inc)\.$", re.I)
INTERNSHIP_INTENT = re.compile(r"\bintern(s|ed|ing|ship|ships)?\b")


def sentence_units(line):
    start = 0
    for boundary in SENTENCE_SPACE.finditer(line):
        following = line[boundary.end():boundary.end() + 1]
        if (NONTERMINAL_ABBREVIATION.search(line, start, boundary.start())
                or ((following.islower() or following.isdigit())
                    and POSSIBLY_TERMINAL_ABBREVIATION.search(line, start, boundary.start()))):
            continue
        yield line[start:boundary.start()]
        start = boundary.end()
    yield line[start:]


def units(body, *, skip_greeting=True):
    parts = [part.strip() for line in body.strip().splitlines() for part in sentence_units(line) if part.strip()]
    greeting = GREETING.match(parts[0]) if parts else None
    if not greeting:
        return parts
    rest = parts[0][greeting.end():].strip()
    return ([] if skip_greeting else [greeting[0]]) + ([rest] if rest else []) + parts[1:]


def profile_facts(profile):
    """Lines the student confirmed. Wording under a "Proposed" heading waits for their confirmation."""
    facts, proposed = set(), False
    for line in profile.splitlines():
        heading = re.match(r"^\s*#+\s+(.*)", line)
        if heading:
            proposed = "proposed" in heading[1].lower()
        if line.strip() and not proposed:
            facts.add(normalized(re.sub(r"^\s*[-*]\s+", "", line)))
    return facts


def name_line(line):
    parts = line.split()
    return (0 < len(parts) <= 4 and len(line) <= 40
            and all(NAME_WORD.fullmatch(part) and part[0].isupper() for part in parts))


def split_closing(body, facts=()):
    """Split off the closing after the ask: a sign-off, the student's name and at most one link
    of theirs, each on its own line. Returns the message, the name line and the link."""
    lines = body.strip().splitlines()
    filled = [index for index, line in enumerate(lines) if line.strip()]
    cut, name, link = len(lines), None, None
    if len(filled) > 2 and LINK.fullmatch(lines[filled[-1]].strip()):
        above = lines[filled[-2]].strip()
        if name_line(above) or SIGN_OFF.fullmatch(above):
            link = note_links(lines[filled[-1]].strip())[0]
            cut = filled.pop()
    if len(filled) > 1 and name_line(lines[filled[-1]].strip()):
        name = lines[filled[-1]].strip()
        cut = filled.pop()
    if len(filled) > 1 and SIGN_OFF.fullmatch(lines[filled[-1]].strip()):
        cut = filled.pop()
    return "\n".join(lines[:cut]).strip(), name, link


def is_source_line(text):
    return bool(SOURCE_MENTION.search(normalized(text))) and len(list(sentence_units(text.strip()))) == 1


def split_note(body, facts=()):
    """Split a note into its message, its address-source line (the last line, after any closing),
    and the closing's name and link. Neither the source line nor the closing counts toward the
    word limit, the similarity check or the body's one link."""
    lines = body.strip().splitlines()
    filled = [index for index, line in enumerate(lines) if line.strip()]
    source = None
    if len(filled) > 1 and is_source_line(lines[filled[-1]]):
        source = lines[filled[-1]].strip()
        lines = lines[:filled[-1]]
    message, name, link = split_closing("\n".join(lines), facts)
    return message, source, name, link


def bare_url(url):
    return re.sub(r"^https?://", "", url, flags=re.I).rstrip("/")


def address_source_line(record):
    """The exact source line for the first contact, or None without a checked, publicly sourced address."""
    contact = (record.get("contacts") or [{}])[0]
    contact = contact if isinstance(contact, dict) else {}
    template, url = SOURCE_LINES.get(contact.get("deliverability")), contact.get("deliverability_source")
    if not template or not contact.get("email") or contact.get("bounced") or not artifact_url_allowed(url, 2):
        return None
    return template.format(bare_url(url))


def source_line_problems(line, record):
    expected = address_source_line(record)
    if expected is None:
        return ["address source line needs a first contact with a checked address and a public source"]
    contact = record["contacts"][0]
    url = contact["deliverability_source"]
    accepted = {normalized(SOURCE_LINES[contact["deliverability"]].format(form)).rstrip(".")
                for form in (url, url.rstrip("/"), bare_url(url))}
    if normalized(line).rstrip(".") not in accepted:
        return [f"address source line must read: {expected}"]
    return []


def own_links(facts):
    return {link.casefold().rstrip("/") for fact in facts for link in note_links(fact)}


def closing_problems(name, link, facts):
    errors = []
    if name and not {word.casefold() for word in WORD.findall(name)} <= {word for fact in facts for word in words(fact)}:
        errors.append("sign with your name as it appears in profile.md")
    if link and (link.casefold().rstrip("/") not in own_links(facts) or not artifact_url_allowed(link, 2)):
        errors.append("signature link must be your own public, untracked link from profile.md")
    return errors


def ask_problems(ask):
    if not ask.endswith("?") or len(ask.split()) > MAX_ASK_WORDS:
        return [f"ask must be one short question of at most {MAX_ASK_WORDS} words"]
    if BIG_ASK.search(ask):
        return ["ask must stay small: no job, internship or referral request"]
    if CALL_WORDS.search(ask) and CALL_ASK.fullmatch(ask) is None:
        return ["a call ask must be for 15 minutes this week"]
    return []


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


def first_send_date(record):
    return next((event["date"] for event in record.get("ledger_events", [])
                 if event.get("kind") == "SENT" and event.get("date")), record.get("sent_on"))


def note_date(record):
    timestamp = record.get("ready_on") or first_send_date(record)
    if timestamp:
        try:
            date = dt.datetime.fromisoformat(timestamp.removesuffix("Z"))
            return (date if date.tzinfo else date.replace(tzinfo=dt.timezone.utc)).timestamp()
        except ValueError:
            pass
    return (record.get("_modified") or 0) / 1_000_000_000


def confirmed_intro(parts, facts):
    intro_index = 2 if parts and GREETING.fullmatch(parts[0]) else 1
    if len(parts) > intro_index:
        intro = normalized(parts[intro_index])
        if intro in facts and INTERNSHIP_INTENT.search(intro):
            return intro_index, intro
    return None, None


def similarity_runs(body, facts):
    tokens = []
    parts = units(body, skip_greeting=False)
    intro_index, _ = confirmed_intro(parts, facts)
    for index, unit in enumerate(parts):
        if index == intro_index:
            tokens.clear()
            continue
        for token in words(unit):
            tokens.append(token)
            if len(tokens) >= 10:
                yield tuple(tokens[-10:])


def intro_history(prior):
    if __package__:
        from . import build
    else:
        import build

    return [c for _, c in prior if first_send_date(c)
            or (c.get("status") == "ready" and build.has_approved_review(c))][:2]


def unique_note(record, others, facts=()):
    email = record["email"]
    opener = next(iter(units(email["body"])), "")
    company = record.get("company", "")
    subject = subject_pattern(email["subject"], company)
    first = opener_pattern(opener, company)
    runs = set(similarity_runs(split_note(email["body"], facts)[0], facts))
    cutoff = note_date(record) if record.get("ready_on") or first_send_date(record) or record.get("_modified") else float("inf")
    prior = sorted(((date, c) for c in others if (date := note_date(c)) < cutoff),
                   key=lambda item: item[0], reverse=True)
    recent = prior[:3]
    _, intro = confirmed_intro(units(email["body"], skip_greeting=False), facts)
    if intro and any(intro == confirmed_intro(units(c["email"].get("body") or "", skip_greeting=False), facts)[1]
                     for c in intro_history(prior)):
        return False
    for _, other in prior:
        note = other["email"]
        if any(run in runs for run in similarity_runs(split_note(note.get("body") or "", facts)[0], facts)):
            return False
    for _, other in recent:
        note, name = other["email"], other.get("company", "")
        if subject == subject_pattern(note.get("subject") or "", name):
            return False
        other_opener = next(iter(units(note.get("body") or "")), "")
        if first == opener_pattern(other_opener, name):
            return False
    return True


def note_links(text):
    links = [match.group().rstrip(".,;!?)]") for match in LINK.finditer(text)]
    return [link if "://" in link else "https://" + link for link in links]


def artifact_url_allowed(url, rung):
    if not isinstance(url, str) or not public_url(url):
        return False
    parts = urllib.parse.urlsplit(url)
    if any(k.lower().startswith("utm_") or k.lower() in ("gclid", "fbclid")
           for k, _ in urllib.parse.parse_qsl(parts.query)):
        return False
    return rung != 3 or bool(re.search(r"/(?:issues|pull|pulls|merge_requests)/[0-9]+/?$", parts.path))


def proof_problems(proof, text, sources=(), *, check_claim=True):
    links = note_links(text)
    rung = proof.get("proof_rung", 1)
    if type(rung) is not int or rung not in (1, 2, 3):
        return ["proof rung must be 1, 2 or 3"]
    if len(links) > 1:
        return ["note has more than one link"]
    if links and not artifact_url_allowed(links[0], 2):
        return ["note link must be public and untracked"]
    url = proof.get("artifact_url")
    if rung == 1 and (url or any(link not in sources for link in links)
                      or (check_claim and ARTIFACT_CLAIM.search(normalized(text)))):
        return ["artifact mentions need proof rung 2 or 3 and a checked link"]
    if rung in (2, 3):
        if not url or links != [url] or not artifact_url_allowed(url, rung):
            return ["proof needs a matching public, untracked artifact link" +
                    (" to an issue or PR" if rung == 3 else "")]
        result = proof.get("artifact_check") or {}
        if result.get("url") != url or result.get("working") is not True:
            return ["artifact link must be recorded as working"]
    return []


def problems(record, profile, companies=()):
    email = record.get("email") or {}
    subject, body = (email.get(key, "").strip() for key in ("subject", "body"))
    if not subject or not body:
        return ["missing note or subject"]

    errors = []
    facts = profile_facts(profile)
    message, source_line, name, own_link = split_note(body, facts)
    pieces = units(message)
    opener = pieces[0] if pieces else ""
    if len(message.split()) > MAX_WORDS:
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
    company_details = {normalized(detail["text"]) for detail in email.get("company_details", [])
                       if detail.get("text") and detail.get("url") in record.get("sources", [])
                       and public_url(detail["url"]) and not has_student_claim(normalized(detail["text"]))}
    if not opener or normalized(opener) not in company_details:
        errors.append("opening needs a sourced company detail")

    asks = [piece for piece in pieces if piece.endswith("?") or ASK.search(piece)]
    if len(asks) != 1:
        errors.append("note needs exactly one ask")
    else:
        errors.extend(ask_problems(asks[0]))
    errors.extend(closing_problems(name, own_link, facts))

    backed = company_details | facts
    misplaced = [piece for piece in pieces if normalized(piece) not in backed and is_source_line(piece)]
    if misplaced:
        errors.append("a note may carry one address source line, as its last line")
    if source_line:
        errors.extend(source_line_problems(source_line, record))
    unsupported_claim = ((has_student_claim(normalized(subject)) and normalized(subject) not in facts)
                         or any(normalized(piece) not in backed and piece not in asks and piece not in misplaced
                                and not LINK.fullmatch(piece)
                                and not (IDEA.match(normalized(piece)) and not has_student_claim(normalized(piece)))
                                and normalized(piece) not in ("thanks,", "thanks.", "best,", "regards,")
                                for piece in pieces[1:]))
    if unsupported_claim:
        errors.append("claim without company or profile evidence")
    for piece in misplaced:
        message = message.replace(piece, " ")
    errors.extend(proof_problems(email, subject + "\n" + message, record.get("sources", []),
                                 check_claim=not unsupported_claim))

    others = [c for c in companies if c.get("slug") != record.get("slug")
              and (c.get("email") or {}).get("body") and (c.get("email") or {}).get("subject")]
    if not unique_note(record, others, facts):
        errors.append("note too similar to another note")
    return errors


def ready_candidate(record):
    return dict(record, status="ready", ready_on=dt.datetime.now(dt.timezone.utc).isoformat())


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
    errors = build.problems(candidate, companies=companies, check_review=False)
    for error in errors:
        print(error)
    if errors:
        return 1
    print(f"{args.slug}: note passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

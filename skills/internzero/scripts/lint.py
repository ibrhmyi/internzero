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
    "hope this finds you", "hope this email finds you", "i'm passionate", "i am passionate", "i came across",
    "pick your brain", "synergy", "rockstar", "ninja", "circle back", "touch base", "i'm reaching out",
    "i am reaching out", "dream company", "huge fan", "i'd love to connect", "i would love to connect",
    "deeply resonate", "at the intersection of", "in today's fast-paced", "game-changer", "i wanted to reach out",
    "just reaching out", "reaching out because", "hope you're doing well", "hope you are doing well",
    "hope you're well", "hope all is well", "i know you're busy", "sorry to bother", "quick question",
    "hard-working", "hardworking", "hardest-working", "hard worker", "fast learner", "quick learner",
    "self-starter", "team player", "go-getter", "perfect fit", "great fit", "ideal candidate", "10x",
    "add value", "big fan", "love what you're building", "love what you are building", "excited to",
    "thrilled to", "delve", "world-class", "revolutionize",
)
CONGRATS = re.compile(r"\b(?:congrats|congratulations)\b", re.I)
MONEY = r"[$€£]\s?\d[\d.,]*\s?(?:m|mm|b|bn|million|billion)\b|\b\d[\d.,]*\s?(?:million|billion)\b"
FUNDING = re.compile(
    r"\b(?:(?:funding|investment|seed|new|latest|recent) round|funding|funded|fundraise|fundraising|fundraised|raising|valuation|pre-seed|series [a-f]|"
    r"seed (?:round|funding|stage|extension)|rais(?:e|ed|es) (?:a |an |their |your |its |new )?"
    r"(?:round|seed|series|money|capital|funding))\b|\brais(?:e|ed|es)\s+(?:over |about |nearly )?[$€£]\s?\d|" + MONEY,
    re.I,
)
FAKE_THREAD = re.compile(r"^(?:re|fwd?|fw|aw|sv|wg|tr)\s*(?:\[\d+\]|\(\d+\))?\s*:", re.I)
GREETING = re.compile(r"(?:hi|hello|hey) [^\n!?,:]+[,:!](?=\s|$)", re.I)
ASK = re.compile(r"\b(?:could|can|would|will|may) (?:you|we|i)\b|^(?:(?:also|and|so|then|or),? )?"
                 r"(?:please|let me know|do you|are you|send|share|tell me|forward|introduce me|connect me|"
                 r"reply|email me|call me|text me|feel free|happy to)\b", re.I)
CALL_ASK = re.compile(
    r"(?:(?:could|can|would) we (?:have|do|schedule) a 15[- ]minute (?:call|chat)"
    r"|(?:could|can|would) we (?:talk|chat) for 15 minutes"
    r"|(?:do you have|would you have|are you free for) (?:a )?15[- ]minute (?:call|chat)"
    r"|(?:do you have|would you have) 15 minutes (?:to talk|for a call)) this week\?", re.I,
)
CONDITION = r"(?:if|unless|assuming|supposing|in case)"
IDEA = re.compile(rf"^(?:{CONDITION}\b[^,;]+[,;] )?(?:i could |i would |i'd |one idea is to )")
# An idea proposes work. These turn it into a claim that needs evidence: self-assessment,
# figures about the company, or calling its product broken.
IDEA_SELF = re.compile(r"^(?:[^,;]+[,;] )?(?:i could|i would|i'd|one idea is to) (?:\w+ )?"
                       r"(?:be|become|bring|love|fit|thrive|excel|hit the ground)\b")
IDEA_CLAIM = re.compile(r"%|\bpercent\b|[$€£]\s?\d|\b\d+(?:\.\d+)?x\b|"
                        r"\b(?:broken|buggy|clunky|confusing|terrible|awful|outdated|poorly|sloppy|frustrating|"
                        r"annoying|janky|unusable|loses|losing)\b")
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
# GDPR covers professional outreach, so EU/EEA recipients get one line on where the address came from.
EU_COUNTRIES = (
    "eu", "eea", "european union", "austria", "österreich", "belgium", "belgië", "belgique", "bulgaria", "croatia",
    "hrvatska", "cyprus", "czechia", "czech republic", "česko", "denmark", "danmark", "estonia", "eesti", "finland",
    "suomi", "france", "germany", "deutschland", "greece", "hungary", "magyarország", "ireland", "éire", "italy",
    "italia", "latvia", "latvija", "lithuania", "lietuva", "luxembourg", "malta", "netherlands", "nederland",
    "poland", "polska", "portugal", "romania", "românia", "slovakia", "slovensko", "slovenia", "slovenija",
    "spain", "españa", "sweden", "sverige", "iceland", "ísland", "liechtenstein", "norway", "norge",
)
EU_CITIES = (
    "amsterdam", "antwerp", "antwerpen", "athens", "barcelona", "berlin", "brussels", "bruxelles", "brussel",
    "bucharest", "bucurești", "budapest", "cologne", "köln", "copenhagen", "københavn", "dublin", "eindhoven",
    "frankfurt", "gothenburg", "göteborg", "hamburg", "helsinki", "krakow", "kraków", "lisbon", "lisboa", "lyon",
    "madrid", "malmo", "malmö", "milan", "milano", "munich", "münchen", "oslo", "paris", "porto", "prague",
    "praha", "riga", "rome", "roma", "rotterdam", "sofia", "stockholm", "tallinn", "vienna", "wien", "vilnius",
    "warsaw", "warszawa", "zagreb",
)
EU_COUNTRY = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, EU_COUNTRIES)) + r")(?!\w)")
EU_COUNTRY_CODE = re.compile(r",\s*(?:AT|BE|BG|HR|CY|CZ|DK|EE|FI|FR|DE|GR|HU|IE|IT|LV|LT|LU|MT|NL|PL|PT|RO|SK|SI|ES|SE|IS|LI|NO)(?!\w)")
EU_CITY = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, EU_CITIES)) + r")(?!\w)")
NON_EU_PLACE = re.compile(
    r"(?<!\w)(?:usa|u\.s\.a?\.?|united states|canada|uk|united kingdom|australia|india|japan|singapore|"
    r"california|texas|ohio|georgia|new york|ontario)(?!\w)|"
    r",\s*(?:ca|tx|oh|ga|ny|wa|ma|il|co|fl|nc|va|pa|mi|az|or|ut|mn|tn|mo|in|wi|md|nj|ct|nv|ky|sc|al|la|ok|ia|ks|ar|"
    r"ms|ne|nm|id|hi|me|nh|ri|sd|nd|ak|vt|wy|dc)(?!\w)"
)
SOURCE_LINE = re.compile(r"^(?:i )?(?:found|saw|got|inferred|guessed) your (?:email(?: address)?|address) (?:on|in|from|via|through|at) ")


def normalized(text):
    return " ".join(text.replace("’", "'").casefold().split())


def has_student_claim(text):
    return bool(STUDENT_CLAIM.search(CONDITIONAL_VERB.sub(" ", text)))


def is_idea(text):
    """A proposal for work the student could do, with no claim hidden in it."""
    text = normalized(text)
    return bool(IDEA.match(text)) and not has_student_claim(text) and not IDEA_SELF.match(text) \
        and not IDEA_CLAIM.search(text)


def is_eu_location(value):
    text = normalized(value)
    return bool(EU_COUNTRY.search(text) or EU_COUNTRY_CODE.search(value)
                or (EU_CITY.search(text) and not NON_EU_PLACE.search(text)))


def eu_recipient(record):
    """An explicit eu_recipient flag wins; otherwise look for an EU/EEA place in the HQ or contact location."""
    flag = record.get("eu_recipient")
    if isinstance(flag, bool):
        return flag
    contact = (record.get("contacts") or [{}])[0]
    return any(is_eu_location(value) for value in (record.get("hq"), contact.get("location"))
               if isinstance(value, str))


SOURCE_CLAUSE = re.compile(r"[,;]\s*(?:and|but|so|though|while|because)\b")


def is_source_line(text):
    text = normalized(text)
    return bool(SOURCE_LINE.match(text)) and not has_student_claim(text) \
        and not IDEA_CLAIM.search(text) and not SOURCE_CLAUSE.search(text)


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
        if index == intro_index or is_source_line(unit):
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
    runs = set(similarity_runs(email["body"], facts))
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
        if any(run in runs for run in similarity_runs(note.get("body") or "", facts)):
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
    pieces = units(body)
    opener = pieces[0] if pieces else ""
    if len(body.split()) > MAX_WORDS:
        errors.append(f"note exceeds {MAX_WORDS} words")
    if FAKE_THREAD.match(subject):
        errors.append("fake reply or forward subject")
    if CONGRATS.search(opener):
        errors.append("funding congratulation opener" if FUNDING.search(opener) else "congratulation opener")
    elif FUNDING.search(opener):
        errors.append("funding opener")
    hits = sorted({phrase for text in (subject, body, *record.get("followups", []))
                   for phrase in BANNED if phrase in normalized(text)})
    if hits:
        errors.append("banned phrasing: " + ", ".join(hits))
    if "\n" in subject or MARKUP.search(subject) or MARKUP.search(body):
        errors.append("note must be plain text")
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
    unsupported_claim = ((has_student_claim(normalized(subject)) and normalized(subject) not in facts)
                         or any(normalized(piece) not in backed and piece not in asks and not LINK.fullmatch(piece)
                                and not is_idea(piece) and not is_source_line(piece)
                                and normalized(piece) not in ("thanks,", "thanks.", "best,", "regards,")
                                for piece in pieces[1:]))
    if unsupported_claim:
        errors.append("claim without company or profile evidence")
    if eu_recipient(record) and not any(is_source_line(piece) for piece in pieces[1:]):
        errors.append("EU recipient needs one line on where the address came from")
    errors.extend(proof_problems(email, subject + "\n" + body, record.get("sources", []),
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

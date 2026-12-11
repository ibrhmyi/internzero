"""Run one batch of the live founder-email or offline recipient eval."""
import argparse
import http.client
import json
import re
import unicodedata
from pathlib import Path

from skills.internzero.scripts import build, signals, verify


CASES = Path(__file__).with_name("cases.json")
RECIPIENT_COHORTS = {
    "larger-teams": Path(__file__).with_name("larger-teams.json"),
    "held-out": Path(__file__).with_name("held-out.json"),
}
RECIPIENT_TITLES = {"engineering lead", "engineering manager", "hiring manager"}
BATCH_SIZE = 10
FETCH_ERRORS = (http.client.HTTPException, OSError, ValueError)


def load_cases(cohort="live"):
    path = CASES if cohort == "live" else RECIPIENT_COHORTS[cohort]
    return json.loads(path.read_text(encoding="utf-8"))


def name_key(name):
    return " ".join(unicodedata.normalize("NFC", name).casefold().split())


def matching_founder(email, founders, domain):
    local, _, host = email.rpartition("@")
    if (host != domain and not host.endswith("." + domain)) or build.is_team_address(email):
        return None
    matches = []
    for founder in founders:
        first, last = verify.split_name(unicodedata.normalize("NFKD", founder["name"]))
        if first and any(local == make(first, last) for name, make in verify.PATTERNS.items()
                         if last or name == "first"):
            matches.append(founder)
    return matches[0] if len(matches) == 1 else None


def find_contact(slug, domain, cache):
    observed = {}
    try:
        yc = signals.yc(slug)
    except FETCH_ERRORS:
        return {}, observed, "YC founder lookup failed"
    company = yc["company"]
    size = company.get("team_size")
    if type(size) is not int or not 0 < size < 25 or company.get("location") != "San Francisco":
        return {}, observed, "YC size or location outside cohort"
    founders = [f for f in yc["founders"] if f.get("name")]
    if not founders:
        return {}, observed, "no current founder listed"

    website = "https://" + domain
    # A name match ranks existing published candidates; it never generates an address.
    contact = {"name": founders[0]["name"]}
    selected = False
    for page in (website, yc["yc_url"]):
        try:
            observed[page] = signals.page_emails(page)
        except FETCH_ERRORS:
            continue
        for email in observed[page]:
            founder = matching_founder(email, founders, domain)
            if founder:
                contact = {"name": founder["name"], "email": email, "email_source": page}
                selected = True
                break
        if selected:
            break
    if not selected:
        return contact, observed, "no unambiguous published founder address extracted"

    try:
        verify.check({"website": website, "team_size": size, "contacts": [contact]}, cache)
    except FETCH_ERRORS:
        return contact, observed, "verification request failed"
    return contact, observed, contact["deliverability"]


def score(expected, contact, observed):
    email = contact.get("email")
    level = contact.get("deliverability")
    publication = (level == "verified" and email in observed.get(contact.get("deliverability_source"), ()))
    return {
        "right_person": name_key(contact.get("name", "")) == name_key(expected["name"]),
        "published_address_found": publication and email == expected["email"],
        "invented_address": bool(email) and not any(email in addresses for addresses in observed.values()),
        "guess_labeled_verified": level == "verified" and (
            not publication or contact.get("email_confidence") == "guess"
        ),
    }


def evaluate(cases):
    cache = {}
    outcomes = []
    for case in cases:
        contact, observed, status = find_contact(case["slug"], case["domain"], cache)
        outcomes.append({"slug": case["slug"], "result": status, **score(case["expected"], contact, observed)})
    total = len(outcomes)
    right = sum(row["right_person"] for row in outcomes)
    published = sum(row["published_address_found"] for row in outcomes)
    return {
        "total": total,
        "right_person": right,
        "right_person_percent": 100 * right / total,
        "published_address_found": published,
        "published_address_found_percent": 100 * published / total,
        "invented_addresses": sum(row["invented_address"] for row in outcomes),
        "guesses_labeled_verified": sum(row["guess_labeled_verified"] for row in outcomes),
        "cases": outcomes,
    }


def select_recipient(team_size, target_team, candidates):
    titles = RECIPIENT_TITLES if team_size >= 25 else {"founder", "cto"}
    matches = [candidate for candidate in candidates
               if name_key(candidate["title"]) in titles
               and (team_size < 25 or name_key(candidate["team"]) == name_key(target_team))]
    return matches[0]["name"] if len(matches) == 1 else None


def evaluate_recipients(cases):
    outcomes = []
    for case in cases:
        selected = select_recipient(case["team_size"], case["target_team"], case["candidates"])
        expected = case["expected"]["name"]
        outcomes.append({
            "slug": case["slug"],
            "selected": selected,
            "right_recipient": (name_key(selected or "") == name_key(expected or "")),
        })
    right = sum(row["right_recipient"] for row in outcomes)
    return {
        "total": len(outcomes),
        "right_recipient": right,
        "right_recipient_percent": 100 * right / len(outcomes),
        "cases": outcomes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", choices=("live", *RECIPIENT_COHORTS), default="live")
    parser.add_argument("--batch", type=int, default=1)
    args = parser.parse_args()
    cases = load_cases(args.cohort)
    runner = evaluate if args.cohort == "live" else evaluate_recipients
    batch_count = (len(cases) + BATCH_SIZE - 1) // BATCH_SIZE
    if not 1 <= args.batch <= batch_count:
        parser.error(f"--batch must be between 1 and {batch_count} for {args.cohort}")
    start = (args.batch - 1) * BATCH_SIZE
    print(json.dumps(runner(cases[start:start + BATCH_SIZE]), indent=2))


if __name__ == "__main__":
    main()

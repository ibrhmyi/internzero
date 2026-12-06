"""Run one batch of the sourced founder-email eval, using public HTTP and domain MX only."""
import argparse
import http.client
import json
import re
import unicodedata
from pathlib import Path

from skills.internzero.scripts import build, signals, verify


CASES = Path(__file__).with_name("cases.json")
BATCH_SIZE = 10
FETCH_ERRORS = (http.client.HTTPException, OSError, ValueError)


def load_cases():
    return json.loads(CASES.read_text(encoding="utf-8"))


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


def main():
    cases = load_cases()
    parser = argparse.ArgumentParser(description=__doc__)
    batch_count = (len(cases) + BATCH_SIZE - 1) // BATCH_SIZE
    parser.add_argument("--batch", type=int, choices=range(1, batch_count + 1), default=1)
    start = (parser.parse_args().batch - 1) * BATCH_SIZE
    print(json.dumps(evaluate(cases[start:start + BATCH_SIZE]), indent=2))


if __name__ == "__main__":
    main()

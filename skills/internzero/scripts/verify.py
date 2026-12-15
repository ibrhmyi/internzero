#!/usr/bin/env python3
"""Check contacts in ~/.internzero/companies with publication evidence and MX only.

Run `python3 scripts/verify.py [company-slug ...]`. When a company publishes no usable address, a
named contact without one gets a labeled address on the company's own domain (MX required): the
published pattern of a colleague (`likely`), or first name at a team of ten or fewer (`guess`).
Never probes a mail server or sends a message.
"""
import datetime as dt
import json
import re
import shlex
import sys
import unicodedata
import urllib.parse

if __package__:
    from . import build, signals
else:
    import build
    import signals

GUESS_MAX_TEAM = 10
ADDRESS = re.compile(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@([a-z0-9-]+(?:\.[a-z0-9-]+)+)", re.I)


def has_mx(domain, cache):
    today = dt.date.today().isoformat()
    hit = cache.get(domain)
    if isinstance(hit, dict) and hit.get("day") == today:
        return hit["ok"]
    query = urllib.parse.urlencode({"name": domain, "type": "MX"})
    try:
        # DNS-over-HTTPS is a DNS lookup only. It sends the domain, never the address.
        data = json.loads(signals.get("https://dns.google/resolve?" + query, timeout=8))
        if data.get("Status") not in (0, 3):
            return None
        ok = any(a.get("type") == 15 and a.get("data", "").split()[-1:] not in ([], ["."])
                 for a in data.get("Answer", []))
    except (OSError, ValueError):
        return None
    cache[domain] = {"ok": ok, "day": today}
    return ok


def split_name(name):
    name = "".join(ch for ch in unicodedata.normalize("NFKD", name) if not unicodedata.combining(ch))
    parts = [re.sub(r"[^a-z]", "", p.lower()) for p in name.split()]
    parts = [p for p in parts if p]
    return (parts[0], parts[-1]) if len(parts) >= 2 else ((parts[0], "") if parts else ("", ""))


PATTERNS = {
    "first": lambda f, l: f,
    "first.last": lambda f, l: f"{f}.{l}",
    "firstlast": lambda f, l: f"{f}{l}",
    "flast": lambda f, l: f"{f[:1]}{l}",
    "f.last": lambda f, l: f"{f[:1]}.{l}",
    "first_last": lambda f, l: f"{f}_{l}",
    "firstl": lambda f, l: f"{f}{l[:1]}",
    "last": lambda f, l: l,
}


def short_names(first):
    """The first name and its short forms (Benjamin -> ben, benj, ...), since people write ben@ not benjamin@."""
    return [first] + [first[:k] for k in range(3, len(first))]


def learn_patterns(known):
    """known: [{"email": "...", "name": "..."}] published at this company -> set of pattern names."""
    found = set()
    for k in known or []:
        if not isinstance(k, dict) or "@" not in k.get("email", "") or not k.get("name"):
            continue
        if build.is_team_address(k["email"]):
            continue  # shared inboxes say nothing about how people's addresses look
        local = k["email"].split("@", 1)[0].lower()
        f, l = split_name(k["name"])
        for name, make in PATTERNS.items():
            if f and (l or name == "first") and any(make(n, l) == local for n in short_names(f)):
                found.add(name)
    return found


def check(company, cache):
    pages = {}

    def published(email, source):
        if not signals.public_url(source):
            return False
        if source not in pages:
            try:
                pages[source] = set(signals.page_emails(source))
            except (OSError, ValueError):
                pages[source] = set()
        return email in pages[source]

    contacts = company.get("contacts", [])
    site = company.get("website") or ""
    site_domain = (urllib.parse.urlsplit(site).hostname or "").lower() if signals.public_url(site) else ""
    known = [k for k in company.get("known_emails", []) if isinstance(k, dict)]
    changed = False
    for person in contacts:
        email = (person.get("email") or "").strip().lower()
        match = ADDRESS.fullmatch(email)
        domain = match[1] if match else ""
        same_site = bool(site_domain and (site_domain == domain or site_domain.endswith("." + domain)))
        local = email.split("@", 1)[0]
        source = person.get("email_source") or ""
        level, note, evidence = "invalid", "no usable address source", ""
        if person.get("bounced"):
            note, evidence = "reported bounce", person.get("deliverability_source", "")
        elif match and build.is_team_address(email) and not (
            local == "founders" and same_site and isinstance(company.get("team_size"), int)
            and 0 < company["team_size"] < 20 and published(email, source)
        ):
            note = "shared inbox is not eligible"
        elif match and published(email, source):
            mx = has_mx(domain, cache)
            level, note, evidence = ("invalid", "no MX records", source) if mx is False else (
                "verified", "published address", source
            )
        elif match and same_site and person.get("email_confidence") in ("guess", "likely"):
            mx = has_mx(domain, cache)
            if mx is True:
                level, note, evidence = "guess", "same domain has MX; address not published", site
                if person.get("email_origin") == "pattern":
                    note = f"first-name guess for a team of {company.get('team_size')}; not published"
                first, last = split_name(person.get("name") or "")
                for k in known:
                    address, page = (k.get("email") or "").lower(), k.get("email_source") or ""
                    if address == email or address.rpartition("@")[2] != domain:
                        continue
                    patterns = learn_patterns([k])
                    if first and any(PATTERNS[name](v, last) == local
                                     for name in patterns for v in short_names(first)) and published(address, page):
                        level, note, evidence = "likely", "matches published address pattern", page
                        break
            elif mx is False:
                note, evidence = "no MX records", site
            else:
                note, evidence = "could not confirm MX records", site
        fields = dict(deliverability=level, deliverability_note=note, deliverability_source=evidence)
        if any(person.get(key) != value for key, value in fields.items()):
            person.update(fields)
            changed = True
    return changed


def site_domain(company):
    site = company.get("website") or ""
    host = (urllib.parse.urlsplit(site).hostname or "").lower() if signals.public_url(site) else ""
    return host.removeprefix("www.")


def suggest(company, cache):
    """Give named contacts without an address a labeled one, only when nothing usable is published."""
    contacts = company.get("contacts", [])
    if any(p.get("deliverability") == "verified" and not p.get("bounced") for p in contacts):
        return False
    domain = site_domain(company)
    if not domain:
        return False
    size = company.get("team_size")
    small = isinstance(size, int) and 0 < size <= GUESS_MAX_TEAM
    known = [k for k in company.get("known_emails", []) if isinstance(k, dict)
             and (k.get("email") or "").lower().endswith("@" + domain)]
    patterns = [name for name in PATTERNS if name in learn_patterns(known)]
    used = {(p.get("email") or "").lower() for p in contacts if p.get("email")}
    changed = False
    for person in contacts:
        first, last = split_name(person.get("name") or "")
        if person.get("email") or person.get("bounced") or not first:
            continue
        usable = [name for name in patterns if last or name == "first"]
        if usable:
            local, confidence = PATTERNS[usable[0]](first, last), "likely"
        elif small:
            local, confidence = first, "guess"
        else:
            continue
        address = f"{local}@{domain}"
        if address in used or has_mx(domain, cache) is not True:
            continue
        person.update(email=address, email_confidence=confidence, email_origin="pattern")
        used.add(address)
        changed = True
    return changed


def main():
    args = sys.argv[1:]
    if any(arg in ("-h", "--help") for arg in args):
        print(__doc__.strip())
        return
    path = build.workspace_path(".cache/mx.json")
    try:
        cache = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    counts = {}
    eligible = [c for c in build.load() if not args or c["slug"] in args]
    if len(eligible) > 10:
        skipped = [c["slug"] for c in eligible[10:]]
        print("Skipped (each run checks at most 10): " + ", ".join(skipped))
        print("To check the next batch: python3 scripts/verify.py " + shlex.join(skipped[:10]))
        eligible = eligible[:10]
    for company in eligible:
        changed = check(company, cache)
        if suggest(company, cache):
            check(company, cache)
            changed = True
        first = (company.get("contacts") or [{}])[0]
        if company.get("status") == "ready" and first.get("deliverability") == "invalid":
            company["status"] = "research"
            changed = True
        if changed:
            build.save(company)
        for person in company.get("contacts", []):
            status = person["deliverability"]
            counts[status] = counts.get(status, 0) + 1
    build.workspace_write(path, json.dumps(cache, indent=1))
    print("contacts: " + (", ".join(f"{v} {k}" for k, v in sorted(counts.items())) or "none"))


if __name__ == "__main__":
    main()

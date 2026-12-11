#!/usr/bin/env python3
"""Shortlist companies from the public yc-oss hiring mirror, cached for a day.

  python3 scripts/discover.py
  python3 scripts/discover.py --limit 5 --roles
  python3 scripts/discover.py --where "san francisco" --tags "developer tools,infrastructure" --since 2023

By default shortlist five, with a hard limit of ten. With --roles, read companies
sequentially and prioritize recent relevant roles. A shortlist is not a verdict.
"""
import datetime as dt, http.client, json, re, sys, time
if __package__:
    from . import build, signals
else:
    import build
    import signals

SOURCE = "https://yc-oss.github.io/api/companies/hiring.json"
DEFAULT_LIMIT = 5
MAX_LIMIT = 10
SEASON = {"winter": 0, "spring": 1, "summer": 2, "fall": 3}
INTERN_TITLE = re.compile(r"\b(?:interns?|internships?)\b", re.I)


def fetch():
    cache = build.workspace_path(".cache/yc_hiring.json")
    if cache.exists() and time.time() - cache.stat().st_mtime < 86400:
        return json.loads(cache.read_text(encoding="utf-8"))
    data = signals.get(SOURCE, timeout=60)
    companies = json.loads(data)
    build.workspace_write(cache, data)
    return companies


def batch_year(batch):
    m = re.search(r"(\d{4})", batch or "")
    return int(m.group(1)) if m else 0


def batch_key(batch):
    m = re.match(r"(\w+)\s+(\d{4})", batch or "")
    return (int(m.group(2)), SEASON.get(m.group(1).lower(), 0)) if m else (0, 0)


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def main():
    if any(option in ("-h", "--help") for option in sys.argv[1:]):
        print(__doc__.strip())
        return
    cfg = build.config()
    d = cfg.get("discover", {})
    where = [w.strip().lower() for w in (arg("--where") or ",".join(d.get("where", []))).split(",") if w.strip()]
    tags = [t.strip().lower() for t in (arg("--tags") or ",".join(d.get("tags", []))).split(",") if t.strip()]
    min_team = int(arg("--min-team", d.get("min_team", 2)))
    max_team = int(arg("--max-team", d.get("max_team", 200)))
    since = int(arg("--since", d.get("since", 2021)))
    limit = max(0, min(MAX_LIMIT, int(arg("--limit", DEFAULT_LIMIT))))

    have = {norm(c.get(key)) for c in build.load() for key in ("company", "slug")}
    feedback = build.workspace_path("feedback.md")
    fb = feedback.read_text(encoding="utf-8").lower() if feedback.exists() else ""
    blocked = build.do_not_contact()

    try:
        companies = fetch()
    except (http.client.HTTPException, OSError, ValueError):
        raise SystemExit("Could not load the yc-oss startup list. Check your connection or retry from a network "
                         "that allows direct HTTPS.") from None
    out = []
    for c in companies:
        if c.get("status") not in (None, "Active") or not c.get("isHiring", True):
            continue
        loc = (c.get("all_locations") or "").lower()
        if where and not any(w in loc for w in where):
            continue
        size = c.get("team_size") or 0
        if size and not (min_team <= size <= max_team):
            continue
        if batch_year(c.get("batch")) < since:
            continue
        if norm(c.get("name")) in have or (c.get("name") and c["name"].lower() in fb):
            continue
        if blocked:
            url = c.get("url") or ""
            slug = c.get("slug") or url.rstrip("/").rsplit("/", 1)[-1]
            if build.dnc_match({"company": c.get("name"), "slug": slug, "website": c.get("website")},
                               entries=blocked):
                continue
        text = " ".join([*(c.get("tags") or []), *(c.get("industries") or []), c.get("one_liner") or "",
                         c.get("long_description") or ""]).lower()
        hits = [t for t in tags if re.search(rf"\b{re.escape(t)}\b", text)]
        if tags and not hits:
            continue
        # More matching tags, newer batch and a smaller team (more likely to answer) rank higher.
        score = len(hits) * 3 + (batch_year(c.get("batch")) - since) + (2 if size and size <= 40 else 0)
        out.append({"name": c.get("name"), "website": c.get("website"), "yc_url": c.get("url"),
                    "batch": c.get("batch"), "team_size": size, "location": c.get("all_locations"),
                    "tags": (c.get("tags") or [])[:6], "one_liner": c.get("one_liner"), "score": score,
                    "_key": batch_key(c.get("batch"))})
    out.sort(key=lambda x: (x["score"], x["_key"]), reverse=True)
    out = out[:limit]
    for x in out:
        x.pop("_key")

    if "--roles" in sys.argv:
        kw = cfg.get("role_keywords", [])
        pats = [re.compile(rf"\b{re.escape(k)}(?:s|ship|ships)?\b", re.I) for k in kw]
        max_age = max(0, min(60, int(arg("--days", d.get("max_age_days", 60)))))
        today = dt.date.today()
        cutoff = (today - dt.timedelta(days=max_age)).isoformat()

        def years(j):
            m = re.search(r"(\d+)\+?\s*year", str(j.get("min_experience") or ""))
            return int(m.group(1)) if m else 0

        def pick(jobs, *, board=False):
            """Exact matches first (internships, keyword titles), then fresh engineering seats; 3 at most."""
            fresh = lambda j: (cutoff <= (j.get("posted") or "") <= today.isoformat()
                               and signals.public_url(j.get("url", "")))
            exact = [dict(j, match="exact") for j in jobs if (j.get("type", "").lower() == "internship"
                     or (board and INTERN_TITLE.search(j["title"]))
                     or any(p.search(j["title"]) for p in pats))]
            kept = [j for j in exact if fresh(j)]
            kept.sort(key=lambda j: j["posted"], reverse=True)
            # Early-career targets (intern / new grad): a "3+ years" seat is still a hiring signal, but not
            # a match, so it's demoted to related and listed after seats they could actually get.
            senior = lambda j: years(j) >= 3
            exact, demoted = [j for j in kept if not senior(j)], [dict(j, match="related") for j in kept if senior(j)]
            related = demoted + [dict(j, match="related") for j in jobs if fresh(j) and signals.RELATED.search(j["title"])
                                 and j["title"] not in {e["title"] for e in kept}]
            related.sort(key=lambda j: j.get("posted") or "", reverse=True)
            related.sort(key=senior)
            keep = ("title", "posted", "posted_approx", "url", "match", "type", "min_experience")
            return [{k: j[k] for k in keep if k in j} for j in (exact + related)[:3]]

        def lookup(x):
            slug = (x.get("yc_url") or "").rstrip("/").split("/")[-1]
            try:
                info = signals.yc(slug) if slug else None
            except (OSError, ValueError):
                info = None
            if info:
                x["founders"] = [{**f, "source_url": info["yc_url"]} for f in info["founders"]
                                 if not build.contact_blocked(f, blocked)]
                x["roles"], x["open_roles"], x["board"] = pick(info["jobs"]), len(info["jobs"]), {"ats": "yc", "token": slug}
                if x["roles"]:
                    return x
            board = (signals.detect(x["website"]) if x.get("website") else None) or (
                signals.find(x["website"] or x["name"]) if x.get("website") or x.get("name") else None
            )
            if board:
                try:
                    roles = signals.roles(board["ats"], board["token"])
                    x["board"], x["open_roles"] = board, len(roles)
                    x["roles"] = pick([dict(r, type="") for r in roles], board=True)
                except (OSError, ValueError):
                    pass
            x.setdefault("roles", [])
            return x

        out = [lookup(company) for company in out]
        out.sort(key=lambda company: max((role["posted"] for role in company["roles"]), default=""), reverse=True)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

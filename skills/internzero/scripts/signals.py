#!/usr/bin/env python3
"""Read one company’s public pages or job board.

  python3 scripts/signals.py yc <slug>
  python3 scripts/signals.py detect <careers-url>
  python3 scripts/signals.py emails <page-url>
  python3 scripts/signals.py roles <greenhouse|lever|ashby> <board-slug>
"""
import datetime as dt, json, re, sys, urllib.error, urllib.parse, urllib.request
import http.client
import ipaddress
import socket


UA = {"User-Agent": "Mozilla/5.0 (internzero)"}
MAX_RESPONSE_BYTES = 5 * 1024 * 1024
BOARD_PATTERNS = [
    ("greenhouse", r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board\?for=)?([A-Za-z0-9_-]+)"),
    ("lever", r"jobs\.(?:eu\.)?lever\.co/([A-Za-z0-9_.-]+)"),
    ("ashby", r"jobs\.ashbyhq\.com/([A-Za-z0-9_.%-]+)"),
]
SKIP_TOKENS = {"embed", "js", "v1", "api"}
# Names a proxy could resolve to a private network; never fetch them through one.
PRIVATE_SUFFIXES = (".local", ".localhost", ".localdomain", ".internal", ".intranet", ".lan", ".home",
                    ".corp", ".home.arpa")


def global_address(address):
    ip = ipaddress.ip_address(address)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or getattr(ip, "is_site_local", False))


def public_url(url):
    try:
        parts = urllib.parse.urlsplit(url)
        host = urllib.parse.unquote(parts.hostname or "").encode("idna").decode("ascii").lower().rstrip(".")
    except (UnicodeError, ValueError):
        return False
    if (parts.scheme not in ("http", "https") or not host or parts.username is not None
            or parts.password is not None or host in ("linkedin.com", "localhost")
            or host.endswith((".linkedin.com", ".localhost"))):
        return False
    try:
        return global_address(host)
    except ValueError:
        return ":" not in host and "%" not in host


def connect_public(address, timeout, source_address=None):
    host, port = address
    endpoints = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not endpoints or any(not global_address(endpoint[4][0]) for endpoint in endpoints):
        raise ValueError("source URL resolves to a non-public address")
    error = None
    for family, socktype, proto, _, destination in endpoints:
        connection = None
        try:
            connection = socket.socket(family, socktype, proto)
            if timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
                connection.settimeout(timeout)
            if source_address:
                connection.bind(source_address)
            connection.connect(destination)
            return connection
        except OSError as exc:
            if connection is not None:
                connection.close()
            error = exc
    raise error


def proxied_target_allowed(hostport):
    """A proxy resolves names itself, so check the target before handing it over: an IP must be
    public, a name must look public, and a name this machine can resolve must resolve publicly."""
    host = (urllib.parse.urlsplit("//" + hostport).hostname or "").lower().rstrip(".")
    try:
        return global_address(host)
    except ValueError:
        pass
    if "." not in host or host.endswith(PRIVATE_SUFFIXES):
        return False
    try:
        endpoints = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        return True  # Only the proxy can resolve it.
    return bool(endpoints) and all(global_address(endpoint[4][0]) for endpoint in endpoints)


class GuardedProxyHandler(urllib.request.ProxyHandler):
    """Use the student's HTTP(S) proxy settings, checking each target first, redirects included."""

    def proxy_open(self, req, proxy, type):
        if req.host and urllib.request.proxy_bypass(req.host):
            return None  # Direct connection; connect_public checks the resolved address.
        if not proxied_target_allowed(req.host):
            raise ValueError("source URL is not a public host")
        req.internzero_proxy = urllib.parse.urlsplit(proxy if "://" in proxy else "//" + proxy).hostname
        return super().proxy_open(req, proxy, type)


def connection_for(base, req):
    """A connection for this request: only a proxied request may reach the (often local) proxy."""
    proxy = (getattr(req, "internzero_proxy", None) or "").lower().rstrip(".")
    if not proxy:
        return base

    def connect_proxy(address, timeout, source_address=None):
        if address[0].lower().rstrip(".") != proxy:
            raise ValueError("connection does not match the configured proxy")
        return socket.create_connection(address, timeout, source_address)

    class ProxiedConnection(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._create_connection = connect_proxy

    return ProxiedConnection


class PublicHTTPConnection(http.client.HTTPConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = connect_public


class PublicHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = connect_public


class PublicHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(connection_for(PublicHTTPConnection, req), req)


class PublicHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(connection_for(PublicHTTPSConnection, req), req, context=self._context)


class PublicRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not public_url(newurl):
            raise ValueError("unsupported redirect destination")
        redirect = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirect is not None:
            # urllib drains redirect bodies by default; this connection is not reused.
            fp.close()
        return redirect


def open_public(url, timeout=15):
    if not public_url(url):
        raise ValueError("unsupported source URL")
    req = urllib.request.Request(url, headers=UA)
    proxies = {scheme: proxy for scheme, proxy in urllib.request.getproxies().items() if scheme in ("http", "https")}
    opener = urllib.request.build_opener(GuardedProxyHandler(proxies), PublicRedirectHandler(),
                                         PublicHTTPHandler(), PublicHTTPSHandler())
    return opener.open(req, timeout=timeout)


def get(url, timeout=15):
    with open_public(url, timeout) as response:
        body = response.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            raise ValueError("source response exceeds the 5 MiB download limit")
        return body.decode("utf-8", "replace")


def detect(url):
    try:
        page = get(url)
    except (OSError, ValueError):
        return None
    for ats, pat in BOARD_PATTERNS:
        for m in re.finditer(pat, page):
            if m.group(1).lower() not in SKIP_TOKENS:
                return {"ats": ats, "token": m.group(1)}
    return None


def _ago_to_date(ago):
    """YC shows '24 days', 'about 1 month', 'over 1 year': an approximate YYYY-MM-DD.
    'over N years' is pushed back half a year so it never looks fresher than it is."""
    m = re.search(r"(\d+)\s+(day|week|month|year)", ago or "")
    if not m:
        return ""
    days = int(m.group(1)) * {"day": 1, "week": 7, "month": 30, "year": 365}[m.group(2)]
    if "over" in (ago or ""):
        days += 182 if m.group(2) == "year" else 15
    return (dt.date.today() - dt.timedelta(days=days)).isoformat()


# Titles that mean "an engineering seat", for when nothing matches the person's keywords exactly.
RELATED = re.compile(r"\b(engineer\w*|developer|technical staff|techincal staff|swe|scientist|researcher|research)\b", re.I)


def page_emails(url):
    """Every email on a page: mailto links, plain text, and Cloudflare-hidden addresses (data-cfemail)."""
    import html as _html
    page = get(url)
    found = set()
    def cf(hexs):
        try:
            key = int(hexs[:2], 16)
            return "".join(chr(int(hexs[i:i + 2], 16) ^ key) for i in range(2, len(hexs), 2))
        except ValueError:
            return ""
    for h in re.findall(r'data-cfemail="([0-9a-fA-F]+)"', page) + re.findall(r"/cdn-cgi/l/email-protection#([0-9a-fA-F]+)", page):
        found.add(cf(h))
    text = _html.unescape(page)
    # Pages that embed JSON escape < and > as \u003c / \u003e; undo that so it can't glue onto addresses.
    text = re.sub(r"\\u00([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), text)
    mailto = re.compile(r"mailto:([^\"'?>\s<]+)", re.IGNORECASE)
    found.update(urllib.parse.unquote(address)
                 for recipients in mailto.findall(text) for address in recipients.split(","))
    found |= set(re.findall(r"(?<![A-Za-z0-9._%+'-])[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}\b",
                            mailto.sub("", text)))
    valid = re.compile(r"[a-z0-9._%+'-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,24}")
    junk = ("sentry", "wixpress", ".png", ".jpg", ".svg", ".webp", "@2x")
    clean = {e.strip().strip(".,;:)(<>[]'\"").lower() for e in found}
    return sorted(e for e in clean if valid.fullmatch(e) and not any(j in e for j in junk))


def yc(slug):
    """A YC company page: founders (with real LinkedIn URLs and bios), company facts and open jobs."""
    import html as _html
    if not re.fullmatch(r"[a-zA-Z0-9-]+", slug):
        raise ValueError("invalid YC company slug")
    page = get(f"https://www.ycombinator.com/companies/{slug}/jobs")
    m = re.search(r'data-page="([^"]+)"', page)
    if not m:
        raise ValueError("no YC company data on that page")
    props = json.loads(_html.unescape(m.group(1))).get("props", {})
    c = props.get("company") or {}
    return {
        "company": {k: c.get(k) for k in ("name", "website", "location", "team_size", "batch_name",
                                          "year_founded", "linkedin_url", "one_liner")},
        "yc_url": f"https://www.ycombinator.com/companies/{slug}",
        "founders": [{"name": f.get("full_name"), "title": f.get("title") or "Co-founder",
                      "linkedin": f.get("linkedin_url") or "", "twitter": f.get("twitter_url") or "",
                      "bio": f.get("founder_bio") or ""} for f in c.get("founders") or []],
        "jobs": [{"title": j.get("title", ""), "type": j.get("type", ""), "location": j.get("location", ""),
                  "url": f"https://www.ycombinator.com{j.get('url', '')}", "posted": _ago_to_date(j.get("createdAt")),
                  "posted_ago": j.get("createdAt", ""), "posted_approx": True, "salary": j.get("salaryRange", ""),
                  "min_experience": j.get("minExperience", "")} for j in props.get("jobPostings") or []],
    }


def find(name_or_domain):
    """Careers pages are often JavaScript, so also try the boards directly with slugs made from the name."""
    base = re.sub(r"^https?://(www\.)?", "", name_or_domain.strip().lower()).split("/")[0]
    stem = base.split(".")[0] if "." in base else base
    slugs = list(dict.fromkeys([stem, re.sub(r"[^a-z0-9]", "", stem), stem.replace(" ", "-"), base.replace(".", "")]))
    for slug in [s for s in slugs if s]:
        for ats in ("greenhouse", "ashby", "lever"):
            try:
                if roles(ats, slug) is not None:
                    return {"ats": ats, "token": slug}
            except (OSError, ValueError):
                continue
    return None


def _day(value):
    if not value:
        return ""
    if isinstance(value, (int, float)):  # Lever: milliseconds
        return dt.datetime.fromtimestamp(value / 1000, dt.timezone.utc).date().isoformat()
    return str(value)[:10]


def roles(ats, token):
    if ats == "greenhouse":
        data = json.loads(get(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"))
        return [{"title": j.get("title", ""), "location": (j.get("location") or {}).get("name", ""),
                 "url": j.get("absolute_url", ""), "posted": _day(j.get("first_published"))}
                for j in data.get("jobs", [])]
    if ats == "lever":
        data = json.loads(get(f"https://api.lever.co/v0/postings/{token}?mode=json"))
        return [{"title": j.get("text", ""), "location": (j.get("categories") or {}).get("location", ""),
                 "url": j.get("hostedUrl", ""), "posted": _day(j.get("createdAt"))} for j in data]
    if ats == "ashby":
        data = json.loads(get(f"https://api.ashbyhq.com/posting-api/job-board/{token}"))
        return [{"title": j.get("title", ""), "location": j.get("location", ""),
                 "url": j.get("jobUrl", ""), "posted": _day(j.get("publishedAt"))} for j in data.get("jobs", [])]
    raise ValueError(f"unknown board type {ats}")


def keywords_default():
    if __package__:
        from . import build
    else:
        import build
    return build.config().get("role_keywords", [])


def main():
    a = sys.argv[1:]
    if any(arg in ("-h", "--help") for arg in a):
        print(__doc__.strip())
        return
    if len(a) >= 2 and a[0] == "detect":
        print(json.dumps(detect(a[1]) or find(a[1])))
        return
    if len(a) >= 2 and a[0] == "emails":
        try:
            print(json.dumps(page_emails(a[1])))
        except (OSError, ValueError) as e:
            print(json.dumps({"error": str(e)}))
            sys.exit(1)
        return
    if len(a) >= 2 and a[0] == "yc":
        try:
            print(json.dumps(yc(a[1].rstrip("/").split("/")[-1]), indent=1))
        except (OSError, ValueError) as e:
            print(json.dumps({"error": str(e)}))
            sys.exit(1)
        return
    if len(a) >= 2 and a[0] == "find":
        print(json.dumps(find(" ".join(a[1:]))))
        return
    if len(a) >= 3 and a[0] == "roles":
        kw = keywords_default()
        if "--keywords" in a:
            kw = [k.strip() for k in a[a.index("--keywords") + 1].split(",") if k.strip()]
        days = int(a[a.index("--days") + 1]) if "--days" in a else 0
        try:
            found = roles(a[1], a[2])
        except (OSError, ValueError) as e:
            print(json.dumps({"error": str(e)}))
            sys.exit(1)
        def matching(words):
            # Whole words (plus -s / -ship), so "intern" finds Internship but not International.
            pats = [re.compile(rf"\b{re.escape(k)}(?:s|ship|ships)?\b", re.I) for k in words]
            return [r for r in found if any(p.search(r["title"]) for p in pats)]
        related = [k.strip() for k in a[a.index("--related") + 1].split(",")] if "--related" in a else []
        if kw:
            exact = matching(kw)
            if exact or not related:
                found = [dict(r, match="exact") for r in exact]
            else:
                found = [dict(r, match="related") for r in matching(related)]
        if days:
            cutoff = (dt.date.today() - dt.timedelta(days=days)).isoformat()
            found = [r for r in found if cutoff <= r["posted"] <= dt.date.today().isoformat()]
        found.sort(key=lambda r: r["posted"], reverse=True)
        print(json.dumps(found[:25], indent=1))
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Check a draft's artifact link, or start an evening build: python3 scripts/proof.py <slug> [--start "<plan>"]."""
import argparse
import datetime as dt
import http.client
import urllib.error
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

if __package__:
    from . import build, lint, signals
else:
    import build
    import lint
    import signals


BUILDS_PER_WEEK = 3
BUILD_HOME = Path.home() / "internzero-proofs"
AUTH_NAMES = {"login", "log-in", "signin", "sign-in", "auth", "sso", "oauth", "oauth2", "authorize", "accounts"}
HTML_CHECK_LIMIT = 64 * 1024


class PasswordInput(HTMLParser):
    found = False

    def handle_starttag(self, tag, attrs):
        if tag == "input" and any(key == "type" and (value or "").strip().casefold() == "password"
                                  for key, value in attrs):
            self.found = True


def has_password_input(response):
    content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
    if content_type not in ("text/html", "application/xhtml+xml"):
        return False
    parser = PasswordInput()
    prefix = response.read(HTML_CHECK_LIMIT)
    encoding = "utf-16" if prefix.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8"
    parser.feed(prefix.decode(encoding, errors="replace"))
    return parser.found


def same_host_artifact(url, final_url):
    if url == final_url:
        return True
    original, final = map(urllib.parse.urlsplit, (url, final_url))
    host = (final.hostname or "").lower().rstrip(".")
    if not host or host != (original.hostname or "").lower().rstrip("."):
        return False
    segments = urllib.parse.unquote(final.path).casefold().split("/")
    return not (AUTH_NAMES.intersection(host.split(".")) or
                any(segment.split(".", 1)[0] in AUTH_NAMES for segment in segments))


def check_artifact(proof):
    url, rung = proof.get("artifact_url"), proof.get("proof_rung")
    working = False
    final_url = None
    if type(rung) is int and rung in (2, 3) and lint.artifact_url_allowed(url, rung):
        try:
            with signals.open_public(url, timeout=10) as response:
                final_url = response.geturl()
                working = (200 <= response.status < 300 and same_host_artifact(url, final_url)
                           and not has_password_input(response))
        except urllib.error.HTTPError as error:
            final_url = error.geturl()
            error.close()
        except (http.client.HTTPException, OSError, ValueError):
            pass
    proof["artifact_check"] = {"url": url, "final_url": final_url, "working": working,
                               "checked_on": dt.date.today().isoformat()}
    return working


def build_started(record, today):
    try:
        started = dt.date.fromisoformat((record.get("proof_build") or {}).get("started_on", ""))
    except (TypeError, ValueError):
        return False
    return 0 <= (today - started).days < 7


def build_folder(slug, folder=None):
    path = Path(folder).expanduser() if folder else BUILD_HOME / slug
    path = path.resolve()
    workspace = build.ROOT.parent.resolve() / build.ROOT.name
    if path == workspace or path.is_relative_to(workspace) or workspace.is_relative_to(path):
        raise ValueError("keep the build outside ~/.internzero; student data never goes to Git")
    return path


def start_build(record, plan, companies, *, folder=None, today=None):
    """Record a one-evening build so the student can pick it up later. Returns the folder."""
    today = today or dt.date.today()
    plan = " ".join(plan.split())
    if not plan or len(plan.split()) > 40:
        raise ValueError("describe the build in one line of at most 40 words")
    others = [c for c in companies if c.get("slug") != record.get("slug") and build_started(c, today)]
    if len(others) >= BUILDS_PER_WEEK:
        raise ValueError(f"{BUILDS_PER_WEEK} builds started in the last 7 days: finish one first, "
                         "or keep this note at rung 1")
    path = build_folder(record["slug"], folder)
    path.mkdir(parents=True, exist_ok=True)
    earlier = record.get("proof_build") or {}
    record["proof_build"] = {"plan": plan, "folder": str(path),
                             "started_on": earlier.get("started_on") or today.isoformat()}
    return path, len(others) + 1


def draft_proof(record, followup):
    return (record.get("followup_proof", {}).get(str(followup)) if followup else record.get("email"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--followup", type=int, choices=(1, 2))
    parser.add_argument("--start", metavar="PLAN", help="record a one-evening build and make its folder")
    parser.add_argument("--dir", help="build folder (default ~/internzero-proofs/<slug>)")
    args = parser.parse_args()
    companies = build.load()
    record = next((c for c in companies if c.get("slug") == args.slug), None)
    if record is None:
        parser.error("no matching company record")
    if args.start is not None:
        if args.followup:
            parser.error("--start applies to the first note")
        try:
            path, number = start_build(record, args.start, companies, folder=args.dir)
        except ValueError as error:
            print(f"Build not started: {error}.")
            return 1
        build.save(record)
        print(f"Build {number} of {BUILDS_PER_WEEK} this week: {path}")
        print("Run python3 scripts/build.py to refresh today.md; it lists the build until the link is "
              "recorded as working. The student pushes it.")
        return 0
    if args.dir:
        parser.error("--dir needs --start")
    proof = draft_proof(record, args.followup)
    if not proof:
        parser.error("no saved proof for this draft")
    working = check_artifact(proof)
    latest = next((c for c in build.load() if c["_path"] == record["_path"] and c.get("slug") == args.slug), None)
    updated = draft_proof(latest, args.followup) if latest else None
    if not updated or any(updated.get(key) != proof.get(key) for key in ("artifact_url", "proof_rung")):
        print("The saved artifact changed during the check; run the check again.")
        return 1
    updated["artifact_check"] = proof["artifact_check"]
    build.save(latest)
    print("Artifact link recorded as working." if working else "Artifact link could not be verified.")
    return 0 if working else 1


if __name__ == "__main__":
    raise SystemExit(main())

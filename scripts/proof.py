#!/usr/bin/env python3
"""Check one saved draft artifact with a guarded public HTTP request."""
import argparse
import datetime as dt
import urllib.error
import urllib.parse

if __package__:
    from . import build, lint, signals
else:
    import build
    import lint
    import signals


AUTH_NAMES = {"login", "log-in", "signin", "sign-in", "auth", "sso", "oauth", "oauth2", "authorize", "accounts"}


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
                working = 200 <= response.status < 300 and same_host_artifact(url, final_url)
        except urllib.error.HTTPError as error:
            final_url = error.geturl()
            error.close()
        except (OSError, ValueError):
            pass
    proof["artifact_check"] = {"url": url, "final_url": final_url, "working": working,
                               "checked_on": dt.date.today().isoformat()}
    return working


def draft_proof(record, followup):
    return (record.get("followup_proof", {}).get(str(followup)) if followup else record.get("email"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--followup", type=int, choices=(1, 2))
    args = parser.parse_args()
    record = next((c for c in build.load() if c.get("slug") == args.slug), None)
    if record is None:
        parser.error("no matching company record")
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

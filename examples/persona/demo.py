"""Replay fictional saved research through the real local engine, without a host agent."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def company_record(item):
    site = item["site"]
    source = site + "/docs"
    contact_source = site + "/about"
    return {
        "slug": item["slug"], "company": item["company"], "website": site, "hq": "San Francisco",
        "stage": "Seed", "status": "research", "sources": [source, contact_source],
        "signal": {"type": item["signal_type"], "title": item["signal"], "posted": item["posted"],
                   "url": site + "/updates"},
        "contacts": [{"name": item["founder"], "title": "Founder", "email": item["address"],
                      "deliverability": "verified", "deliverability_source": contact_source,
                      "deliverability_note": "fictional fixture, not live-verified"}],
        "email": {"subject": item["subject"], "body": " ".join((item["detail"], item["idea"], item["ask"])),
                  "proof_rung": 1, "company_details": [{"text": item["detail"], "url": source}]},
    }


def run(mode):
    profile = (HERE / "profile.md").read_text(encoding="utf-8")
    source = (HERE / "companies.json").read_text(encoding="utf-8")
    companies = json.loads(source)
    with tempfile.TemporaryDirectory(prefix="internzero-persona-") as home:
        env = dict(os.environ, HOME=home, USERPROFILE=home)
        workspace = Path(home) / ".internzero"
        folder = workspace / "companies"
        folder.mkdir(parents=True)
        (workspace / "profile.md").write_text(profile, encoding="utf-8")

        def engine(module, *args):
            result = subprocess.run([sys.executable, "-m", f"skills.internzero.scripts.{module}", *args], env=env,
                                    cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8")
            return result.stdout

        for item in companies:
            (folder / (item["slug"] + ".json")).write_text(json.dumps(company_record(item)), encoding="utf-8")
        if mode is None:
            print("internzero / fictional student replay")
            print(f"Fixture input estimate: {(len(profile + source) + 3) // 4:,} tokens (no model used)")
            print(f"Loaded {len(companies)} fictional companies. Checking the drafts locally.\n")

        for item in companies:
            engine("build", "review", item["slug"], "yes")
            engine("build", "mark", item["slug"], "READY")
            if mode is None:
                print(f"Ready | {item['company']} | {item['subject']}")

        queue = (workspace / "today.md").read_text(encoding="utf-8")
        if mode == "queue":
            print("> Fictional replay. These are examples, not outreach records.\n")
            print("\n".join(line.rstrip() for line in queue.splitlines()))
        elif mode == "card":
            print("> Fictional replay. These are not real outreach results.\n")
            print(engine("ledger", "--card"), end="")
        else:
            summary = queue.splitlines()[2].strip("*").replace("**", "")
            print(f"\nQueue: {summary}")
            print("Drafts only. The student chooses whether to contact anyone.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", choices=("queue", "card"))
    run(parser.parse_args().show)


if __name__ == "__main__":
    main()

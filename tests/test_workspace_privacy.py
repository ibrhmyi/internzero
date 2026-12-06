import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from examples.persona.demo import company_record
from skills.internzero.scripts import build, discover, ledger, lint, signals

ROOT = Path(__file__).resolve().parents[1]
PERSONA = json.loads((ROOT / "examples/persona/companies.json").read_text(encoding="utf-8"))


class PrivacyControls(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / ".internzero"
        (self.root / "companies").mkdir(parents=True)
        patcher = patch.object(build, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, record, *, age_days=0):
        path = self.root / "companies" / f"{record['slug']}.json"
        path.write_text(json.dumps(record), encoding="utf-8")
        if age_days:
            stamp = (dt.datetime.now() - dt.timedelta(days=age_days)).timestamp()
            os.utime(path, (stamp, stamp))
        return path

    def cli(self, *args):
        out = io.StringIO()
        with patch.object(sys, "argv", ["build.py", *args]), contextlib.redirect_stdout(out):
            build.main()
        return out.getvalue()

    def by_slug(self, slug):
        return next(c for c in build.load() if c["slug"] == slug)

    # ---------- do-not-contact ----------
    def test_block_matches_company_domain_address_and_person(self):
        record = company_record(PERSONA[0])
        contact = record["contacts"][0]
        domain = build.site_host(record["website"])
        for entry, expected in ((record["company"].upper(), "company"), (record["slug"], "company"),
                                (domain, "company"), ("@" + domain.split(".", 1)[1], "company"),
                                (contact["email"], "contact"), (contact["name"], "contact")):
            with self.subTest(entry=entry):
                (self.root / build.DNC_FILE).unlink(missing_ok=True)
                self.assertTrue(build.add_do_not_contact(entry))
                self.assertFalse(build.add_do_not_contact(entry.lower()))
                self.assertEqual(build.dnc_match(record), expected)
        (self.root / build.DNC_FILE).write_text("# just a heading\n- someone@example.net\n", encoding="utf-8")
        self.assertIsNone(build.dnc_match(record))

    def test_blocked_records_cannot_be_drafted_and_get_no_follow_ups(self):
        record = company_record(PERSONA[0])
        self.write(record)
        self.cli("block", record["contacts"][0]["email"])
        self.assertIn("contact is on the do-not-contact list; skip or delete this record",
                      build.problems(self.by_slug(record["slug"])))
        sent = dict(record, status="sent", sent_on=(dt.date.today() - dt.timedelta(days=5)).isoformat(),
                    _path=self.root / "companies" / "x.json")
        self.assertIsNone(build.followup_due(sent))
        self.assertFalse(any("do-not-contact" in error for error in build.problems(sent)))

    def test_bounce_skips_a_blocked_backup_contact(self):
        record = company_record(PERSONA[0])
        backup = {"name": "Backup Person", "email": "backup@example.com", "deliverability": "guess"}
        record["contacts"].append(backup)
        build.add_do_not_contact(backup["email"])
        self.assertIsNone(build.next_contact(record))

    def test_discovery_skips_companies_on_the_list(self):
        companies = [{"name": f"Company {i}", "website": f"https://c{i}.example.com", "batch": "Fall 2025",
                      "all_locations": "San Francisco", "team_size": 12, "status": "Active"} for i in range(3)]
        build.add_do_not_contact("c1.example.com")
        build.add_do_not_contact("Company 2")
        out = io.StringIO()
        with patch.object(signals, "get", return_value=json.dumps(companies)), \
                patch.object(sys, "argv", ["discover.py"]), contextlib.redirect_stdout(out):
            discover.main()
        self.assertEqual([c["name"] for c in json.loads(out.getvalue())], ["Company 0"])

    # ---------- delete ----------
    def test_delete_one_record_or_everything_but_the_list(self):
        for item in PERSONA[:2]:
            self.write(company_record(item))
        (self.root / "profile.md").write_text("- I study CS.\n", encoding="utf-8")
        build.add_do_not_contact("nobody@example.com")
        self.assertIn(f"deleted {PERSONA[0]['slug']}", self.cli("delete", PERSONA[0]["slug"]))
        self.assertEqual([c["slug"] for c in build.load()], [PERSONA[1]["slug"]])
        with self.assertRaises(SystemExit):
            self.cli("delete", "--all")
        self.assertTrue((self.root / "profile.md").exists())
        output = self.cli("delete", "--all", "--yes")
        self.assertIn("kept do-not-contact.md", output)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), [build.DNC_FILE])

    # ---------- retention ----------
    def old_replied_record(self):
        record = company_record(PERSONA[0])
        contact = record["contacts"][0]
        record.update(status="replied", sent_on="2025-01-06", replied_on="2025-01-09", followups=["More."],
                      ledger_events=[
                          {"kind": "SENT", "date": "2025-01-06", "address": contact["email"],
                           "person": contact["name"].casefold(), "signal": "launch", "proof_rung": 1},
                          {"kind": "REPLIED", "date": "2025-01-09", "address": contact["email"], "send_index": 0},
                          {"kind": "CALL", "date": "2025-01-14"}])
        return record

    def test_old_records_lose_personal_data_but_keep_ledger_counts(self):
        old, fresh = self.old_replied_record(), company_record(PERSONA[1])
        skipped = dict(company_record(PERSONA[2]), status="skipped")
        self.write(old, age_days=400)
        self.write(skipped, age_days=400)
        self.write(fresh)
        connections = self.root / "Connections.csv"
        connections.write_text("First Name,Last Name,URL,Connected On\n", encoding="utf-8")
        stamp = (dt.datetime.now() - dt.timedelta(days=400)).timestamp()
        os.utime(connections, (stamp, stamp))
        before = ledger.summarize(build.load())

        output = self.cli()
        self.assertIn("removed personal data untouched for 180 days", output)
        self.assertFalse(connections.exists())
        after = ledger.summarize(build.load())
        self.assertEqual(before, after)

        purged = json.loads((self.root / "companies" / f"{old['slug']}.json").read_text(encoding="utf-8"))
        text = json.dumps(purged).casefold()
        for secret in (old["contacts"][0]["email"], old["contacts"][0]["name"], old["email"]["body"][:30]):
            self.assertNotIn(secret.casefold(), text)
        self.assertNotIn("contacts", purged)
        self.assertNotIn("email", purged)
        self.assertEqual(purged["status"], "closed")
        self.assertEqual(self.by_slug(skipped["slug"])["status"], "skipped")
        self.assertIn("contacts", self.by_slug(fresh["slug"]))
        self.assertNotIn("removed personal data", self.cli())

    def test_retention_can_be_raised_but_not_below_thirty_days(self):
        (self.root / "config.json").write_text(json.dumps({"retain_days": 5}), encoding="utf-8")
        self.assertEqual(build.retain_days(), 30)
        (self.root / "config.json").write_text(json.dumps({"retain_days": 500}), encoding="utf-8")
        self.write(self.old_replied_record(), age_days=400)
        self.assertEqual(build.purge_old(build.load()), [])

    # ---------- EU source line ----------
    def test_eu_recipient_needs_a_line_on_where_the_address_came_from(self):
        record = company_record(PERSONA[0])
        record["hq"] = "Berlin, Germany"
        email = record["email"]
        error = "EU recipient needs one line on where the address came from"
        self.assertIn(error, lint.problems(record, ""))
        detail, rest = email["body"].split(". ", 1)
        email["body"] = f"{detail}. I found your address on the {record['company']} about page. {rest}"
        self.assertEqual(lint.problems(record, ""), [])
        record["hq"] = "San Francisco"
        record["eu_recipient"] = True
        email["body"] = " ".join((PERSONA[0]["detail"], PERSONA[0]["idea"], PERSONA[0]["ask"]))
        self.assertEqual(lint.problems(record, ""), [error])
        record["hq"], record["eu_recipient"] = "Paris, France", False
        self.assertEqual(lint.problems(record, ""), [])

    # ---------- unsafe workspace ----------
    def test_git_workspace_is_refused_without_a_traceback(self):
        home = self.root.parent
        (home / ".git").mkdir()
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        for script in ("build.py", "ledger.py"):
            with self.subTest(script=script):
                result = subprocess.run([sys.executable, str(ROOT / "skills/internzero/scripts" / script)],
                                        env=env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Traceback", result.stderr)
                self.assertIn("outside any Git workspace", result.stderr)


if __name__ == "__main__":
    unittest.main()

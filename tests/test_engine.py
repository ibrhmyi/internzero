import contextlib
import csv
import datetime as dt
import html
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

from skills.internzero.scripts import build, discover, ledger, lint, signals, verify


def days_ago(days):
    return (dt.date.today() - dt.timedelta(days=days)).isoformat()


class WorkspaceTest(unittest.TestCase):
    def test_discover_reports_failed_direct_connection_without_a_traceback(self):
        with patch.object(signals, "get", side_effect=TimeoutError("network details")):
            with self.assertRaises(SystemExit) as error:
                self.discover()
        self.assertEqual(str(error.exception), "Could not load the yc-oss startup list. "
                         "Check your connection or retry from a network that allows direct HTTPS.")
        self.assertTrue(error.exception.__suppress_context__)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / ".internzero"
        root = patch.object(build, "ROOT", self.root)
        root.start()
        self.addCleanup(root.stop)

    def discover(self, *args):
        out = io.StringIO()
        with patch.object(sys, "argv", ["discover.py", *args]), contextlib.redirect_stdout(out):
            discover.main()
        return json.loads(out.getvalue())

    def test_discovery_defaults_to_five_and_caches_the_mirror(self):
        with patch.object(signals, "get", return_value=json.dumps(self.companies(12))) as get:
            self.assertEqual(len(self.discover()), 5)
            self.assertEqual(len(self.discover("--limit", "100")), 10)
            get.assert_called_once_with(discover.SOURCE, timeout=60)
        self.assertTrue((self.root / ".cache/yc_hiring.json").is_file())

    @staticmethod
    def companies(count):
        return [
            {"name": f"Company {i}", "website": f"https://c{i}.example.com",
             "url": f"https://yc.example.org/companies/c{i}", "batch": "Fall 2025",
             "all_locations": "San Francisco", "team_size": 12, "status": "Active"}
            for i in range(count)
        ]

    def test_research_is_sequential_capped_and_prioritizes_fresh_sourced_roles(self):
        order = []

        def get_yc(slug):
            order.append(slug)
            date = days_ago(1 if slug in ("c3", "c4") else 61)
            url = "" if slug == "c4" else "https://jobs.example.com/intern"
            return {"founders": [], "yc_url": "https://example.com/company",
                    "jobs": [{"title": "Engineering intern", "type": "internship", "posted": date, "url": url}]}

        with (patch.object(discover, "fetch", return_value=self.companies(20)),
              patch.object(signals, "yc", side_effect=get_yc),
              patch.object(signals, "detect", return_value=None),
              patch.object(signals, "find", return_value=None)):
            result = self.discover("--roles", "--limit", "20", "--days", "120")
        self.assertEqual(order, [f"c{i}" for i in range(10)])
        self.assertEqual(result[0]["name"], "Company 3")
        self.assertTrue(all(not row["roles"] for row in result[1:]))

    def test_discovery_keeps_board_intern_titles_without_keywords(self):
        jobs = [{"title": title, "posted": days_ago(1), "url": f"https://example.org/jobs/{i}"}
                for i, title in enumerate(("Data Science Intern", "Design Internship", "International Sales"))]
        with (patch.object(discover, "fetch", return_value=self.companies(1)),
              patch.object(signals, "yc", return_value=None),
              patch.object(signals, "detect", return_value={"ats": "ashby", "token": "example"}),
              patch.object(signals, "roles", return_value=jobs)):
            company, = self.discover("--roles")
        self.assertEqual([(r["title"], r["match"]) for r in company["roles"]],
                         [("Data Science Intern", "exact"), ("Design Internship", "exact")])

    @unittest.skipUnless(os.name == "posix", "POSIX workspace permissions")
    def test_workspace_outputs_use_owner_only_permissions(self):
        company = self.record("acme")
        old_umask = os.umask(0)
        try:
            build.save(company)
            build.write_pipeline([company])
            build.write_today([company])
            build.note_feedback("Private feedback")
            with patch.object(signals, "get", return_value="[]"):
                discover.fetch()
            with patch.object(sys, "argv", ["verify.py", "other"]), contextlib.redirect_stdout(io.StringIO()):
                verify.main()
        finally:
            os.umask(old_umask)
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o700)
        for path in self.root.rglob("*"):
            self.assertEqual(path.stat().st_mode & 0o777, 0o700 if path.is_dir() else 0o600, path)
        pipeline = self.root / "pipeline.csv"
        pipeline.chmod(0o644)
        build.write_pipeline([company])
        self.assertEqual(pipeline.stat().st_mode & 0o777, 0o600)

    def test_git_workspace_and_symlink_escape_are_refused(self):
        self.root.mkdir()
        (self.root / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "outside any Git workspace"):
            build.workspace_path("companies")
        (self.root / ".git").rmdir()
        (self.root / "companies").symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "outside any Git workspace"):
            build.load()

    def record(self, slug, body=None):
        site = "https://example.org"
        topic = "Trace" + slug.replace("-", "")
        detail = f"{topic} flags cyclic imports in {topic} modules."
        if body is None:
            body = f"{detail} Could we talk for 15 minutes this week?"
        email = {"subject": f"{topic} diagnostics", "body": body, "company_details": [{"text": detail, "url": site}]}
        email["founder_review"] = build.review_record(email, "yes")
        return {
            "_path": self.root / "companies" / f"{slug}.json", "slug": slug, "company": slug,
            "website": site, "hq": "San Francisco", "stage": "Seed", "sources": [site],
            "signal": {"type": "role", "url": site, "posted": days_ago(1)}, "status": "ready",
            "email": email,
            "contacts": [{"name": "Riley Test", "title": "CTO", "email": "riley@example.org",
                          "deliverability": "verified", "deliverability_source": site}],
        }

    def build_cli(self, *args):
        out = io.StringIO()
        with patch.object(sys, "argv", ["build.py", *args]), contextlib.redirect_stdout(out):
            build.main()
        return out.getvalue()

    def age_file(self, relative, days):
        stamp = (dt.datetime.now() - dt.timedelta(days=days)).timestamp()
        os.utime(self.root / relative, (stamp, stamp))

    def test_do_not_contact_normalizes_entries_without_matching_unrelated_domains(self):
        company = self.record("acme-labs")
        company.update(company="Acme Labs", website="https://www.dev.example.org./careers")
        for entry, scope in [
            ("ACME   LABS", "company"), ("ACME-LABS", "company"), ("@example.org", "company"),
            ("Riley   Test", "contact"), (" RILEY@EXAMPLE.ORG ", "contact"),
            ("example.net", None), ("ample.org", None),
        ]:
            with self.subTest(entry=entry):
                build.workspace_write(build.DNC_FILE, f"# Acme Labs\n* {entry}\n")
                self.assertEqual(build.dnc_match(company), scope)
                self.assertFalse(build.add_do_not_contact(entry.lower()))
        self.assertIsNone(build.dnc_match(dict(company, website="https://[invalid")))

    def test_block_removes_saved_ready_draft_and_disallows_ready_again(self):
        company = self.record("acme")
        build.save(company)
        self.build_cli()
        queue = self.root / "today.md"
        self.assertIn(company["email"]["body"], queue.read_text())
        self.assertIn("added to do-not-contact", self.build_cli("block", "Riley Test"))
        self.assertEqual(build.load()[0]["status"], "rewrite")
        self.assertNotIn(company["email"]["body"], queue.read_text())
        with self.assertRaises(SystemExit) as error:
            self.build_cli("mark", "acme", "READY")
        self.assertEqual(error.exception.code, 1)
        with self.assertRaises(SystemExit) as error:
            self.build_cli("--check")
        self.assertEqual(error.exception.code, 1)
        self.assertIn("already on do-not-contact", self.build_cli("block", "riley test"))
        self.assertEqual(build.do_not_contact(), {"riley test"})

    def test_opt_out_stops_followup_on_original_thread_but_keeps_reported_reply(self):
        company = self.record("acme")
        self.assertTrue(build.apply_action(company, "SENT", sent_date=dt.date.fromisoformat(days_ago(8))))
        self.build_cli()
        queue = self.root / "today.md"
        self.assertIn("FOLLOWUP acme", queue.read_text())
        original = company["contacts"][0]["email"]
        company["contacts"][0].update(name="New Founder", email="new@example.net")
        build.save(company)
        self.build_cli("block", original)
        self.assertNotIn("FOLLOWUP acme", queue.read_text())
        self.assertIn("nothing to change", self.build_cli("mark", "acme", "FOLLOWUP"))
        self.build_cli("mark", "acme", "REPLIED", original)
        self.build_cli("mark", "acme", "CLOSE")
        saved = build.load()[0]
        self.assertEqual(saved["status"], "closed")
        self.assertEqual([e["kind"] for e in saved["ledger_events"]], ["SENT", "REPLIED"])

    def test_block_records_checked_followup_without_scheduling_another(self):
        company = self.record("acme")
        address = company["contacts"][0]["email"]
        self.assertTrue(build.apply_action(company, "SENT", sent_date=dt.date.fromisoformat(days_ago(12))))
        self.build_cli()
        queue = self.root / "today.md"
        unchecked = "- [ ] FOLLOWUP acme"
        self.assertIn(unchecked, queue.read_text())
        build.workspace_write("today.md", queue.read_text().replace(unchecked, "- [x] FOLLOWUP acme"))
        self.build_cli("block", address)
        saved, = build.load()
        self.assertEqual([e["kind"] for e in saved["ledger_events"]], ["SENT", "FOLLOWUP"])
        self.assertNotIn("FOLLOWUP acme", queue.read_text())
        self.assertIsNone(build.followup_due(saved))

    def test_bounce_excludes_blocked_backup_and_never_suggests_company_opt_out(self):
        company = self.record("acme")
        company["contacts"] += [
            {"name": "Blocked Backup", "email": "backup@example.net", "title": "CTO"},
            {"name": "Allowed Backup", "email": "alternate@example.net", "title": "CEO"},
        ]
        build.add_do_not_contact("Blocked Backup")
        self.assertTrue(build.apply_action(company, "SENT"))
        bounced = self.build_cli("mark", "acme", "BOUNCED")
        self.assertIn("next contact: Allowed Backup", bounced)
        self.assertNotIn("Blocked Backup", bounced)
        self.build_cli("mark", "acme", "UNDO")
        build.add_do_not_contact("acme")
        bounced = self.build_cli("mark", "acme", "BOUNCED")
        self.assertNotIn("next contact", bounced)
        self.assertNotIn("research another contact", bounced)

    def test_discovery_excludes_blocked_companies_before_research_and_filters_founders(self):
        for entry in ("c0", "@c1.example.com", "Company 2", "Blocked Founder"):
            build.add_do_not_contact(entry)
        info = {"founders": [{"name": "Blocked Founder"}, {"name": "Allowed Founder"}],
                "yc_url": "https://example.org/company",
                "jobs": [{"title": "Intern", "type": "internship", "posted": days_ago(1),
                          "url": "https://example.org/intern"}]}
        with (patch.object(discover, "fetch", return_value=self.companies(4)),
              patch.object(signals, "yc", return_value=info) as yc):
            company, = self.discover("--roles", "--limit", "1")
        yc.assert_called_once_with("c3")
        self.assertEqual([founder["name"] for founder in company["founders"]], ["Allowed Founder"])

    def test_delete_record_refreshes_outputs_and_removes_only_matching_feedback(self):
        deleted, kept = self.record("acme"), self.record("acme-labs")
        self.assertTrue(build.apply_action(deleted, "REWRITE", "Private note\nSecond line"))
        deleted["status"] = "ready"
        build.save(deleted)
        build.save(kept)
        build.note_feedback("Skipped acme-labs: keep this")
        build.add_do_not_contact("Nobody Test")
        build.workspace_write("profile.md", "Keep the profile")
        build.workspace_write("today.md", "- [x] SENT acme\n- [x] SENT acme-labs\n")
        self.assertIn("deleted acme", self.build_cli("delete", "acme"))
        saved, = build.load()
        self.assertEqual((saved["slug"], saved["status"]), ("acme-labs", "sent"))
        for path in ("today.md", "pipeline.csv"):
            self.assertNotIn("\nacme,", (self.root / path).read_text())
            self.assertNotIn("SENT acme\n", (self.root / path).read_text())
        feedback = (self.root / "feedback.md").read_text()
        self.assertNotIn("Private note", feedback)
        self.assertNotIn("Second line", feedback)
        self.assertIn("keep this", feedback)
        self.assertEqual(build.do_not_contact(), {"nobody test"})
        self.assertTrue((self.root / "profile.md").exists())

    def test_delete_and_retention_remove_legacy_multiline_feedback(self):
        before = "# Feedback\n\n- 2025-01-01: Skipped keep-before: Keep first\nKeep continuation\n"
        after = "- 2025-01-03: Skipped keep-after: Keep last\nKeep another continuation\n"
        private = ("- 2025-01-02: Asked to rewrite acme: Remove first line\n"
                   "Remove private second line\n\n- Remove private bullet\n")
        for command in (("delete", "acme"), ()):
            with self.subTest(command=command):
                build.save(self.record("acme"))
                self.age_file("companies/acme.json", 200)
                build.workspace_write("feedback.md", before + private + after)
                self.build_cli(*command)
                self.assertEqual((self.root / "feedback.md").read_text(), before + after)

    def test_delete_all_requires_confirmation_and_keeps_only_dnc(self):
        build.save(self.record("acme"))
        build.add_do_not_contact("nobody@example.org")
        build.workspace_write(".cache/nested/item", "old data")
        build.workspace_write("Connections.csv", "local export")
        for args in (("--all",), ("--all", "--yes", "extra"), ("../config",)):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.build_cli("delete", *args)
        self.assertTrue((self.root / "companies/acme.json").is_file())
        link = self.root / "outside"
        link.symlink_to(self.root.parent / "not-owned")
        self.assertIn("kept do-not-contact.md", self.build_cli("delete", "--all", "--yes"))
        self.assertEqual([p.name for p in self.root.iterdir()], [build.DNC_FILE])
        self.assertEqual(build.do_not_contact(), {"nobody@example.org"})

    def test_delete_refuses_symlinked_record_and_nested_git_workspace(self):
        record = self.record("acme")
        build.save(record)
        alias = self.root / "companies/alias.json"
        alias.symlink_to(record["_path"])
        with self.assertRaisesRegex(SystemExit, "symlinked company"):
            self.build_cli("delete", "alias")
        (self.root / "nested/.git").mkdir(parents=True)
        with self.assertRaisesRegex(SystemExit, "Git repository"):
            self.build_cli("delete", "--all", "--yes")
        self.assertTrue(record["_path"].is_file())

    def test_retention_scrubs_stale_artifacts_but_preserves_stats_and_ledger(self):
        old = self.record("acme")
        self.assertTrue(build.apply_action(old, "SENT", sent_date=dt.date.fromisoformat(days_ago(195))))
        first = old["ledger_events"][0]
        first["private_note"] = "Remove this event detail"
        old["ledger_events"] += [
            {**first, "date": days_ago(192)},
            {"kind": "REPLIED", "address": first["address"], "date": days_ago(191), "send_index": 1},
            {"kind": "SENT", "date": days_ago(190), "address": "founders@example.org", "person": "team"},
            {"kind": "CALL", "date": days_ago(190)},
        ]
        old.update(status="replied", replied_on=days_ago(191), followups=["Remove this follow-up"])
        build.save(old)
        build.save(self.record("fresh"))
        build.workspace_write("Connections.csv", "old local export")
        build.note_feedback("Asked to rewrite acme: Remove this feedback")
        build.write_pipeline([old])
        build.workspace_write("today.md", "Stale queue with " + first["address"])
        build.add_do_not_contact("Nobody Test")
        self.age_file("companies/acme.json", 180)
        self.age_file("Connections.csv", 180)
        before = build.load()
        self.assertIn("removed personal data untouched for 180 days: acme, Connections.csv", self.build_cli())
        after = build.load()
        self.assertEqual(ledger.summarize(before), ledger.summarize(after))
        self.assertEqual(build.stats(before), build.stats(after))
        purged, fresh = after
        self.assertEqual(purged["status"], "closed")
        self.assertIn("contacts", fresh)
        content = (self.root / "companies/acme.json").read_text()
        for secret in ("riley", "founders@", "remove this", "diagnostics", "_undo"):
            self.assertNotIn(secret, content.casefold())
        self.assertNotIn("Remove this feedback", (self.root / "feedback.md").read_text())
        self.assertNotIn("Stale queue", (self.root / "today.md").read_text())
        self.assertNotIn("acme,acme,closed,Seed,San Francisco,Riley", (self.root / "pipeline.csv").read_text())
        self.assertFalse((self.root / "Connections.csv").exists())
        self.assertEqual(build.do_not_contact(), {"nobody test"})
        self.assertNotIn("removed personal data", self.build_cli())
        self.assertEqual((self.root / "companies/acme.json").read_text(), content)

    def test_retention_on_mark_respects_minimum_recent_activity_and_read_only_check(self):
        for slug in ("expired", "recent", "activity"):
            build.save(dict(self.record(slug), status="research"))
        self.age_file("companies/expired.json", 30)
        self.age_file("companies/recent.json", 29)
        activity = next(c for c in build.load() if c["slug"] == "activity")
        activity.update(status="closed", sent_on=days_ago(5))
        build.save(activity)
        self.age_file("companies/activity.json", 60)
        build.workspace_write("config.json", '{"retain_days": 5}')
        build.workspace_write("Connections.csv", "fresh export")
        self.build_cli("--check")
        self.assertTrue(all("contacts" in c for c in build.load()))
        self.assertIn("removed personal data untouched for 30 days: expired",
                      self.build_cli("mark", "recent", "CLOSE"))
        self.assertEqual([c["slug"] for c in build.load() if c.get("purged_on")], ["expired"])
        self.assertTrue((self.root / "Connections.csv").is_file())
        build.workspace_write("config.json", '{"retain_days": 500}')
        self.age_file("companies/recent.json", 400)
        self.assertNotIn("removed personal data", self.build_cli())

    def test_reporting_new_milestone_precedes_retention(self):
        old = self.record("acme")
        self.assertTrue(build.apply_action(old, "SENT", sent_date=dt.date.fromisoformat(days_ago(200))))
        self.age_file("companies/acme.json", 200)
        self.build_cli("mark", "acme", "CALL")
        saved, = build.load()
        self.assertEqual([e["kind"] for e in saved["ledger_events"]], ["SENT", "CALL"])
        self.assertNotIn("purged_on", saved)

    def test_build_records_checked_close_before_retention(self):
        old = self.record("acme")
        self.assertTrue(build.apply_action(old, "SENT", sent_date=dt.date.fromisoformat(days_ago(200))))
        self.age_file("companies/acme.json", 200)
        build.workspace_write("today.md", "- [x] CLOSE acme\n")
        self.assertIn("recorded CLOSE acme", self.build_cli())
        saved, = build.load()
        self.assertEqual(saved["status"], "closed")
        self.assertNotIn("purged_on", saved)

    def test_basic_note_gate_at_90_words_and_no_funding_opener_after_greeting(self):
        ask = "Could we talk for 15 minutes this week?"
        for body, reason in [
            (" ".join(["word"] * (90 - len(ask.split()))) + ". " + ask, None),
            (" ".join(["word"] * 91), "note exceeds 90 words"),
            ("Hi Riley,\n\nCongrats on the seed round. I tried your compiler.", "funding congratulation opener"),
        ]:
            with self.subTest(reason=reason):
                company = self.record("acme", body)
                if reason is None:
                    company["email"]["company_details"][0]["text"] = body.partition(".")[0] + "."
                errors = build.problems(company)
                if reason:
                    self.assertIn(reason, errors)
                else:
                    self.assertEqual(errors, [])

    def test_cli_lint_and_ready_require_evidence_and_lint_the_revised_opening(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company["status"] = "research"
        company["email"]["body"] += " I graduate in May."
        company["email"]["founder_review"] = build.review_record(company["email"], "yes")
        build.save(company)
        with patch.object(sys, "argv", ["lint.py", "acme"]), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(lint.main(), 1)
        self.assertIn("claim without company or profile evidence", out.getvalue())
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "READY"]),
              contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as exc):
            build.main()
        self.assertEqual(exc.exception.code, 1)
        self.assertEqual(build.load()[0]["status"], "research")
        self.assertNotIn("SENT acme", (self.root / "today.md").read_text(encoding="utf-8"))
        (self.root / "profile.md").write_text("- I graduate in May.\n", encoding="utf-8")
        with patch.object(sys, "argv", ["lint.py", "acme"]), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(lint.main(), 0)
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "READY"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()
        self.assertEqual(build.load()[0]["status"], "ready")
        self.assertIn("- [ ] SENT acme", (self.root / "today.md").read_text(encoding="utf-8"))
        company = build.load()[0]
        company["email"]["body"] = company["email"]["body"].replace("flags", "finds")
        build.save(company)
        self.assertIn("opening needs a sourced company detail", build.problems(company))
        self.assertFalse(build.apply_action(company, "READY"))

    def test_greeting_with_honorific_does_not_hide_funding_opener(self):
        for separator in (" ", "\n\n"):
            with self.subTest(separator=separator):
                bad = self.record("acme", f"Hi Dr. Lee,{separator}Congrats on the seed round. I tried your compiler.")
                self.assertIn("funding congratulation opener", build.problems(bad))
                good = self.record("acme")
                good["email"]["body"] = f"Hi Dr. Lee,{separator}" + good["email"]["body"]
                good["email"]["founder_review"] = build.review_record(good["email"], "yes")
                self.assertEqual(build.problems(good), [])

    def test_only_a_yes_founder_review_allows_ready(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company["status"] = "research"
        for verdict in (None, "no", "leaning no", "yes"):
            with self.subTest(verdict=verdict):
                company["email"]["founder_review"] = build.review_record(company["email"], verdict) if verdict else None
                build.save(company)
                with (patch.object(sys, "argv", ["lint.py", "acme"]),
                      contextlib.redirect_stdout(io.StringIO())):
                    self.assertEqual(lint.main(), 0)
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(build.apply_action(company, "READY"), verdict == "yes")
                if verdict != "yes":
                    self.assertIn("READY requires a founder review verdict of yes", out.getvalue())
                self.assertEqual(build.load()[0]["status"], "ready" if verdict == "yes" else "research")

    def test_founder_approval_expires_when_subject_or_body_changes(self):
        for field, suffix in (("subject", " replay"), ("body", "\nThanks.")):
            with self.subTest(field=field):
                company = self.record("acme")
                company["_path"].parent.mkdir(parents=True, exist_ok=True)
                company["status"] = "research"
                del company["email"]["founder_review"]
                build.save(company)
                with (patch.object(sys, "argv", ["build.py", "review", "acme", "yes"]),
                      contextlib.redirect_stdout(io.StringIO())):
                    build.main()
                company = build.load()[0]
                self.assertTrue(build.has_approved_review(company))
                company["email"][field] += suffix
                build.save(company)
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertFalse(build.apply_action(company, "READY"))
                self.assertIn("READY requires a founder review verdict of yes on the current text", out.getvalue())
                self.assertEqual(build.load()[0]["status"], "research")
                with (patch.object(sys, "argv", ["build.py", "review", "acme", "yes"]),
                      contextlib.redirect_stdout(io.StringIO())):
                    build.main()
                self.assertTrue(build.apply_action(build.load()[0], "READY"))

    def test_legacy_ready_without_review_is_kept_in_pipeline_as_draft(self):
        company = self.record("legacy")
        company["_path"].parent.mkdir(parents=True)
        del company["email"]["founder_review"]
        build.save(company)

        with (patch.object(sys, "argv", ["build.py", "--check"]),
              contextlib.redirect_stdout(io.StringIO()) as out):
            build.main()
        self.assertIn("would return to draft: READY requires a founder review verdict of yes", out.getvalue())
        self.assertEqual(build.load()[0]["status"], "ready")

        with (patch.object(sys, "argv", ["build.py"]), contextlib.redirect_stdout(io.StringIO()) as out):
            build.main()
        self.assertIn("returned to draft: READY requires a founder review verdict of yes", out.getvalue())
        saved = build.load()[0]
        self.assertEqual((saved["status"], saved["ready_before"]), ("rewrite", True))
        self.assertEqual(saved["email"], company["email"])
        self.assertNotIn("SENT legacy", (self.root / "today.md").read_text(encoding="utf-8"))
        with (self.root / "pipeline.csv").open(encoding="utf-8") as rows:
            self.assertEqual([(row["slug"], row["status"]) for row in csv.DictReader(rows)], [("legacy", "rewrite")])

    def test_stale_ready_approval_does_not_count_in_intro_history_in_either_order(self):
        intro = "I'm a CS student looking for a summer internship."
        stale, current = (self.record(slug) for slug in ("older", "newer"))
        stale["_path"].parent.mkdir(parents=True)
        (self.root / "profile.md").write_text(f"- {intro}\n", encoding="utf-8")
        for record, date in ((stale, "2026-08-01"), (current, "2026-08-02")):
            email = record["email"]
            opener = email["company_details"][0]["text"]
            email["body"] = f"{opener}\n{intro}\nCould we talk for 15 minutes this week?"
            email["founder_review"] = build.review_record(email, "yes")
            record["ready_on"] = date
        stale["email"]["subject"] += " replay"
        for persist in (False, True):
            for order in (("older", "newer"), ("newer", "older")):
                with (self.subTest(persist=persist, order=order), contextlib.redirect_stdout(io.StringIO())):
                    for record in (stale, current):
                        build.save(record)
                    records = {record["slug"]: record for record in build.load()}
                    valid = build.valid_records([records[slug] for slug in order], persist=persist)
                    self.assertEqual({record["slug"]: record["status"] for record in valid},
                                     {"older": "rewrite", "newer": "ready"})
                    saved = {record["slug"]: record["status"] for record in build.load()}
                    self.assertEqual(saved, {"older": "rewrite" if persist else "ready", "newer": "ready"})

    def test_recheck_ready_returns_stale_notes_to_draft_and_refreshes_the_queue(self):
        stale, valid, reported = (self.record(slug) for slug in ("stale", "valid", "reported"))
        companies = [stale, valid, reported]
        stale["_path"].parent.mkdir(parents=True)
        old_intro = "I'm graduating in May 2028 and looking for a summer internship."
        reported_intro = "I hope to intern this summer before graduating in May 2028."
        new_intro = "I'm graduating in May 2029 and looking for a fall internship."
        for record, intro in ((stale, old_intro), (reported, reported_intro)):
            opener = record["email"]["company_details"][0]["text"]
            record["email"]["body"] = f"{opener}\n{intro}\nCould we talk for 15 minutes this week?"
            record["email"]["founder_review"] = build.review_record(record["email"], "yes")
        for record in companies:
            build.save(record)
        profile = self.root / "profile.md"
        profile.write_text(f"- {old_intro}\n- {reported_intro}\n", encoding="utf-8")
        build.write_today(companies)
        queue = self.root / "today.md"
        initial = queue.read_text(encoding="utf-8")
        self.assertIn("- [ ] SENT stale", initial)
        self.assertIn("- [ ] SENT reported", initial)
        queue.write_text(initial.replace("[ ] SENT reported", "[x] SENT reported"), encoding="utf-8")
        profile.write_text(f"- {new_intro}\n", encoding="utf-8")

        with (patch.object(sys, "argv", ["build.py", "--recheck-ready"]),
              contextlib.redirect_stdout(io.StringIO()) as out):
            build.main()

        self.assertIn("stale.json: returned to draft: claim without company or profile evidence", out.getvalue())
        saved = {record["slug"]: record for record in build.load()}
        self.assertEqual({slug: record["status"] for slug, record in saved.items()},
                         {"stale": "rewrite", "valid": "ready", "reported": "sent"})
        self.assertEqual(saved["stale"]["email"], stale["email"])
        updated = queue.read_text(encoding="utf-8")
        self.assertNotIn("SENT stale", updated)
        self.assertIn("- [ ] SENT valid", updated)
        with (self.root / "pipeline.csv").open(encoding="utf-8") as rows:
            self.assertEqual({row["slug"]: row["status"] for row in csv.DictReader(rows)},
                             {"stale": "rewrite", "valid": "ready", "reported": "sent"})

    def test_reported_send_after_ready_recheck_records_delivery_and_schedules_followups(self):
        company = self.record("acme", "Unconfirmed product claim. Could we talk for 15 minutes this week?")
        company["_path"].parent.mkdir(parents=True)
        build.save(company)
        with (patch.object(sys, "argv", ["build.py", "--recheck-ready"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()
        company = build.load()[0]
        self.assertEqual(company["status"], "rewrite")
        self.assertIs(company["ready_before"], True)

        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "SENT"]),
              contextlib.redirect_stdout(io.StringIO()) as out):
            build.main()

        self.assertIn("recorded: acme is now sent; follow-up 1 due", out.getvalue())
        saved = build.load()[0]
        self.assertEqual((saved["status"], saved["sent_on"]), ("sent", days_ago(0)))
        self.assertFalse(build.apply_action(saved, "SENT"))
        self.assertEqual([(event["kind"], event["date"], event["address"]) for event in saved["ledger_events"]],
                         [("SENT", days_ago(0), "riley@example.org")])
        saved["sent_on"] = days_ago(3)
        self.assertIsNone(build.followup_due(saved))
        saved["sent_on"] = days_ago(4)
        self.assertEqual(build.followup_due(saved), (0, dt.date.today()))
        self.assertTrue(build.apply_action(saved, "FOLLOWUP"))
        saved["sent_on"] = days_ago(9)
        self.assertIsNone(build.followup_due(saved))
        saved["sent_on"] = days_ago(10)
        self.assertEqual(build.followup_due(saved), (1, dt.date.today()))

    def test_build_reads_utf8_profile_under_non_utf8_locale(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company["email"]["body"] += " I maintain a café parser."
        company["email"]["founder_review"] = build.review_record(company["email"], "yes")
        build.save(company)
        (self.root / "profile.md").write_text("- I maintain a café parser.\n", encoding="utf-8")
        code = (
            "import locale, sys; from pathlib import Path; from skills.internzero.scripts import build; "
            "assert locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8'; "
            "build.ROOT = Path(sys.argv[1]); assert not build.problems(build.load()[0])"
        )
        env = dict(os.environ, LC_ALL="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0")
        result = subprocess.run([sys.executable, "-c", code, str(self.root)], env=env,
                                cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", errors="replace"))

    def test_checked_send_is_recorded_with_warning_even_if_the_draft_now_fails(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        build.save(company)
        build.write_today([company])
        queue = self.root / "today.md"
        queue.write_text(queue.read_text(encoding="utf-8").replace("[ ] SENT acme", "[x] SENT acme"), encoding="utf-8")
        company["email"]["body"] = "TODO"
        build.save(company)
        with patch.object(sys, "argv", ["build.py"]), contextlib.redirect_stdout(io.StringIO()) as out:
            build.main()
        self.assertIn("Warning: recording reported send for acme", out.getvalue())
        self.assertIn("opening needs a sourced company detail", out.getvalue())
        saved = build.load()[0]
        self.assertEqual((saved["status"], saved["sent_on"]), ("sent", days_ago(0)))
        self.assertNotIn("[x] SENT acme", queue.read_text(encoding="utf-8"))

    def test_ready_checks_similarity_against_the_saved_workspace(self):
        company, recent = self.record("acme"), self.record("recent")
        company["_path"].parent.mkdir(parents=True)
        recent.update(status="sent", ready_on="2025-01-01")
        company["status"] = "research"
        company["email"]["subject"] = recent["email"]["subject"]
        company["email"]["founder_review"] = build.review_record(company["email"], "yes")
        build.save(company)
        build.save(recent)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertFalse(build.apply_action(company, "READY"))
        self.assertIn("note too similar to another note", out.getvalue())
        self.assertEqual(build.load()[0]["status"], "research")

    def test_pipeline_exports_formula_prefixes_as_text(self):
        company = self.record("acme")
        company.update(company="=1+1", stage="+Stage", hq="-Location")
        company["contacts"][0].update(name="@Name", title="\tTitle", email="\rAddress")
        build.write_pipeline([company])
        with (self.root / "pipeline.csv").open(encoding="utf-8", newline="") as file:
            row = next(csv.DictReader(file))
        for key, value in {"company": "=1+1", "stage": "+Stage", "hq": "-Location",
                           "contact": "@Name", "title": "\tTitle", "email": "\rAddress"}.items():
            self.assertEqual(row[key], "'" + value)
        self.assertEqual(row["website"], "https://example.org")
        self.assertEqual(row["followups_sent"], "0")

    def test_queue_orders_signals_caps_ready_notes_and_keeps_outputs_local(self):
        records = [self.record(f"company-{i}") for i in range(12)]
        records[0]["signal"].update(type="funding")
        records[1]["signal"].update(type="launch")
        records[2]["signal"].update(posted=days_ago(61))
        records[3].update(status="sent", sent_on=days_ago(0))
        self.root.mkdir()
        self.assertEqual([c["slug"] for c in sorted(records[:4], key=build.queue_order)],
                         ["company-3", "company-1", "company-0", "company-2"])
        build.write_today(records)
        self.assertEqual((self.root / "today.md").read_text(encoding="utf-8").count("- [ ] SENT "), 4)
        (self.root / "config.json").write_text(json.dumps({"daily_limit": 99}), encoding="utf-8")
        build.write_today(records)
        self.assertEqual((self.root / "today.md").read_text(encoding="utf-8").count("- [ ] SENT "), 9)
        build.write_pipeline(records)
        with (self.root / "pipeline.csv").open(encoding="utf-8") as f:
            self.assertEqual(next(csv.DictReader(f))["address_source"], "https://example.org")

    def test_daily_cap_counts_first_time_sends_held_out_of_the_queue(self):
        sent, ready = self.record("acme"), self.record("other")
        sent["_path"].parent.mkdir(parents=True)
        sent.update(status="sent", sent_on=days_ago(0), followups=["TODO: draft text"])
        build.save(sent)
        build.save(ready)
        (self.root / "config.json").write_text('{"daily_limit": 1}', encoding="utf-8")
        with patch.object(sys, "argv", ["build.py"]), contextlib.redirect_stdout(io.StringIO()) as out:
            build.main()
        self.assertIn("acme.json: placeholder text left in pending follow-up", out.getvalue())
        self.assertNotIn("- [ ] SENT other", (self.root / "today.md").read_text(encoding="utf-8"))

    def test_reported_bounce_invalidates_and_suggests_a_different_person(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company["contacts"] += [
            {"name": "Riley Test", "email": "riley.other@example.org"},
            {"name": "Casey Test", "email": "casey@example.org"},
        ]
        self.assertTrue(build.apply_action(company, "SENT"))
        self.assertTrue(build.apply_action(company, "BOUNCED"))
        self.assertEqual(company["status"], "research")
        self.assertEqual(build.load()[0]["contacts"][0]["deliverability"], "invalid")
        self.assertEqual(build.next_contact(company)["name"], "Casey Test")

    def test_next_contact_skips_addresses_matching_any_bounced_contact(self):
        company = self.record("acme")
        company["contacts"] += [
            {"name": "Another Founder", "email": " RILEY@EXAMPLE.ORG ", "deliverability": "verified"},
            {"name": "Former Contact", "email": "former@example.org", "bounced": True},
            {"name": "Another Alias", "email": "Former@example.org", "deliverability": "verified"},
            {"name": "Casey Test", "email": "casey@example.org", "deliverability": "verified"},
        ]
        self.assertTrue(build.apply_action(company, "SENT"))
        self.assertTrue(build.apply_action(company, "BOUNCED"))
        self.assertEqual(build.next_contact(build.load()[0])["name"], "Casey Test")

    def test_mark_ready_and_rebuild_agree_on_replacement_intro_after_bounce(self):
        company, recent = (self.record(slug) for slug in ("acme", "recent"))
        company["_path"].parent.mkdir(parents=True)
        intro = "I'm a CS student looking for a summer internship."
        alternate = "I study CS and hope to intern this summer."
        (self.root / "profile.md").write_text(f"- {intro}\n- {alternate}\n", encoding="utf-8")
        company.update(status="sent", ready_on=days_ago(4), sent_on=days_ago(3))
        self.assertTrue(build.apply_action(company, "BOUNCED"))
        company["contacts"][0].update(name="Casey Test", email="casey@example.org", deliverability="verified",
                                      bounced=False)
        recent.update(status="sent", ready_on=days_ago(2), sent_on=days_ago(1))
        for record in (company, recent):
            email = record["email"]
            opener = email["company_details"][0]["text"]
            email["body"] = f"{opener}\n{intro}\nCould we talk for 15 minutes this week?"
            email["founder_review"] = build.review_record(email, "yes")
            build.save(record)

        argv = ["build.py", "mark", "acme", "READY"]
        queue = self.root / "today.md"
        with (patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()) as out,
              self.assertRaises(SystemExit) as failure):
            build.main()
        self.assertEqual(failure.exception.code, 1)
        self.assertIn("note too similar to another note", out.getvalue())
        self.assertEqual(build.load()[0]["status"], "research")
        self.assertNotIn("- [ ] SENT acme", queue.read_text(encoding="utf-8"))

        email = company["email"]
        email["body"] = email["body"].replace(intro, alternate)
        email["founder_review"] = build.review_record(email, "yes")
        build.save(company)
        for args in (argv, ["build.py"]):
            with patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()):
                build.main()
            self.assertIn("- [ ] SENT acme", queue.read_text(encoding="utf-8"))

    def test_undo_bounce_preserves_new_backup_verification(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(4))
        company["contacts"].append({"name": "Casey Test", "email": "casey@example.org",
                                    "email_source": "https://example.org"})
        original = company["contacts"][0].copy()
        self.assertTrue(build.apply_action(company, "BOUNCED"))
        with (patch.object(signals, "page_emails", return_value=["casey@example.org"]),
              patch.object(verify, "has_mx", return_value=True),
              patch.object(sys, "argv", ["verify.py"]),
              contextlib.redirect_stdout(io.StringIO())):
            verify.main()
        reloaded = build.load()[0]
        backup = reloaded["contacts"][1].copy()
        self.assertEqual(backup["deliverability"], "verified")
        self.assertTrue(build.apply_action(reloaded, "UNDO"))
        saved = build.load()[0]
        self.assertEqual(saved["status"], "sent")
        self.assertEqual(saved["contacts"], [original, backup])

    def test_undo_bounce_does_not_restore_sent_status_for_a_replacement(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(4))
        self.assertTrue(build.apply_action(company, "BOUNCED"))
        company["contacts"][0] = {"name": "Casey Test", "email": "casey@example.org"}
        snapshot = company["_undo"].copy()
        self.assertFalse(build.apply_action(company, "UNDO"))
        self.assertEqual(company["status"], "research")
        self.assertEqual(company["_undo"], snapshot)

    def test_mark_records_checked_queue_before_replacing_it(self):
        checked, other = self.record("checked"), self.record("other")
        checked["_path"].parent.mkdir(parents=True)
        build.save(checked)
        build.save(other)
        (self.root / "today.md").write_text("- [x] SENT checked\n", encoding="utf-8")
        with (patch.object(sys, "argv", ["build.py", "mark", "other", "SKIP"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()
        self.assertEqual({c["slug"]: c["status"] for c in build.load()}, {"checked": "sent", "other": "skipped"})
        self.assertNotIn("- [x] SENT checked", (self.root / "today.md").read_text(encoding="utf-8"))

    def test_checked_send_uses_queue_date_or_falls_back_to_import_date(self):
        sent_date = dt.date.today() - dt.timedelta(days=5)
        for heading, expected in ((f"# internzero: {sent_date:%A %d %B %Y}", sent_date.isoformat()),
                                  ("# internzero: unknown", days_ago(0)),
                                  ("", days_ago(0))):
            with self.subTest(heading=heading):
                company = self.record("acme")
                build.save(company)
                (self.root / "today.md").write_text(f"{heading}\n- [x] SENT acme\n", encoding="utf-8")
                with patch.object(sys, "argv", ["build.py"]), contextlib.redirect_stdout(io.StringIO()):
                    build.main()
                saved = build.load()[0]
                self.assertEqual(saved["sent_on"], expected)
                self.assertEqual(saved["ledger_events"][0]["date"], expected)

    def test_checked_line_in_a_draft_is_not_recorded_as_an_action(self):
        acme = self.record("acme")
        other = self.record("other")
        sent = self.record("sent")
        sent.update(status="sent", sent_on=days_ago(4), followups=["Draft\n```\n- [x] SENT acme\n```"])
        acme["_path"].parent.mkdir(parents=True)
        for company in (acme, other, sent):
            build.save(company)
        build.write_today([acme, other, sent])
        queue = self.root / "today.md"
        queue.write_text(queue.read_text(encoding="utf-8").replace("[ ] SENT other", "[x] SENT other"), encoding="utf-8")
        with patch.object(sys, "argv", ["build.py"]), contextlib.redirect_stdout(io.StringIO()):
            build.main()
        self.assertEqual({c["slug"]: c["status"] for c in build.load()},
                         {"acme": "ready", "other": "sent", "sent": "sent"})

    def test_unfiltered_verify_names_skipped_records_and_accepts_explicit_slugs(self):
        records = [{"slug": f"company-{i:02d}"} for i in range(12)]
        with (patch.object(build, "load", return_value=records),
              patch.object(verify, "check", return_value=False) as check):
            with (patch.object(sys, "argv", ["verify.py"]), contextlib.redirect_stdout(io.StringIO()) as out):
                verify.main()
            self.assertEqual([call.args[0] for call in check.call_args_list], records[:10])
            self.assertIn("checks at most 10): company-10, company-11", out.getvalue())
            self.assertIn("python3 scripts/verify.py company-10 company-11", out.getvalue())
            check.reset_mock()
            with (patch.object(sys, "argv", ["verify.py", *(c["slug"] for c in records[10:])]),
                  contextlib.redirect_stdout(io.StringIO())):
                verify.main()
            self.assertEqual([call.args[0] for call in check.call_args_list], records[10:])

    def test_verify_suggests_at_most_ten_skipped_slugs_per_command(self):
        records = [{"slug": f"company-{i:02d}"} for i in range(21)]
        slugs = [c["slug"] for c in records]
        for args in ([], slugs):
            with (patch.object(build, "load", return_value=records),
                  patch.object(verify, "check", return_value=False) as check,
                  patch.object(sys, "argv", ["verify.py", *args]),
                  contextlib.redirect_stdout(io.StringIO()) as out):
                verify.main()
            self.assertEqual(check.call_count, 10)
            lines = out.getvalue().splitlines()
            self.assertIn("company-20", lines[0])
            self.assertEqual(lines[1].split(": ", 1)[1].split(),
                             ["python3", "scripts/verify.py", *slugs[10:20]])

    def test_queue_withholds_followup_to_contact_verify_marked_invalid(self):
        company, other = (self.record(slug) for slug in ("acme", "other"))
        company.update(status="sent", sent_on=days_ago(4), followups=["Private follow-up draft."])
        other.update(status="sent", sent_on=days_ago(4))
        company["contacts"].append({"name": "Casey Test", "email": "casey@example.org",
                                    "email_source": "https://example.org"})
        with patch.object(signals, "page_emails", return_value=["casey@example.org"]), \
                patch.object(verify, "has_mx", return_value=True):
            self.assertTrue(verify.check(company, {}))
        self.assertEqual(company["contacts"][0]["deliverability"], "invalid")
        build.write_today([company, other])
        output = (self.root / "today.md").read_text(encoding="utf-8")
        self.assertIn("1 follow-ups due", output)
        self.assertIn("- [ ] FOLLOWUP other", output)
        self.assertNotIn("FOLLOWUP acme", output)
        self.assertNotIn("Private follow-up draft.", output)
        self.assertIn("Review next contact: Casey Test.", output)

    def test_checked_followup_and_explicit_mark_record_only_one_event(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(10))
        build.save(company)
        build.write_today([company])
        queue = self.root / "today.md"
        queue.write_text(queue.read_text(encoding="utf-8").replace("[ ] FOLLOWUP acme", "[x] FOLLOWUP acme"), encoding="utf-8")

        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "FOLLOWUP"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()

        self.assertEqual(build.load()[0]["followups_sent"], [days_ago(0)])
        self.assertIn("- [ ] FOLLOWUP acme: acme, follow-up 2 to", queue.read_text(encoding="utf-8"))

    def test_checked_queue_uses_the_full_slug_even_with_an_underscore(self):
        short, full = self.record("acme"), self.record("acme_labs")
        short["_path"].parent.mkdir(parents=True)
        build.save(short)
        build.save(full)
        build.write_today([short, full])
        queue = self.root / "today.md"
        queue.write_text(queue.read_text(encoding="utf-8").replace("[ ] SENT acme_labs", "[x] SENT acme_labs"), encoding="utf-8")
        with patch.object(sys, "argv", ["build.py"]), contextlib.redirect_stdout(io.StringIO()):
            build.main()
        self.assertEqual({c["slug"]: c["status"] for c in build.load()}, {"acme": "ready", "acme_labs": "sent"})

    def test_matched_followup_is_recorded_before_reply_and_only_orphan_is_retained(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(10))
        build.save(company)
        queue = self.root / "today.md"
        queue.write_text("- [x] SENT missing\n- [x] FOLLOWUP acme: acme, follow-up 1\n", encoding="utf-8")
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "REPLIED"]),
              contextlib.redirect_stdout(io.StringIO()) as out):
            build.main()
        self.assertIn("checked actions have no record for: missing", out.getvalue())
        self.assertEqual([line for line in queue.read_text(encoding="utf-8").splitlines() if "[x]" in line], ["- [x] SENT missing"])
        self.assertEqual(build.load()[0]["followups_sent"], [days_ago(0)])
        self.assertEqual(build.load()[0]["status"], "replied")
        build.save(self.record("missing"))
        with patch.object(sys, "argv", ["build.py"]), contextlib.redirect_stdout(io.StringIO()):
            build.main()
        self.assertEqual(build.load()[0]["followups_sent"], [days_ago(0)])
        self.assertEqual(build.load()[1]["status"], "sent")
        self.assertNotIn("[x]", queue.read_text(encoding="utf-8"))

    def test_invalid_record_is_omitted_without_blocking_other_records(self):
        good, bad = self.record("good"), self.record("bad")
        good["_path"].parent.mkdir(parents=True)
        bad.pop("slug")
        build.save(good)
        build.save(bad)
        pipeline, queue = self.root / "pipeline.csv", self.root / "today.md"
        pipeline.write_text("existing pipeline\n", encoding="utf-8")
        queue.write_text("existing queue\n", encoding="utf-8")
        for args in ([], ["mark", "good", "SKIP"]):
            with self.subTest(args=args), patch.object(sys, "argv", ["build.py", *args]):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    build.main()
                self.assertIn("missing slug", output.getvalue())
                with pipeline.open(encoding="utf-8") as rows:
                    self.assertEqual([row["slug"] for row in csv.DictReader(rows)], ["good"])
                self.assertNotIn("bad", queue.read_text(encoding="utf-8"))
        self.assertEqual(next(c for c in build.load() if c.get("slug") == "good")["status"], "skipped")

    def test_mark_can_rewrite_or_skip_a_ready_note_that_fails_validation(self):
        for kind, status in (("REWRITE", "rewrite"), ("SKIP", "skipped")):
            with self.subTest(kind=kind):
                company = self.record("acme", body="TODO " + "word " * 90)
                company["_path"].parent.mkdir(parents=True, exist_ok=True)
                build.save(company)
                self.assertIn("note exceeds 90 words", build.problems(company))
                with (patch.object(sys, "argv", ["build.py", "mark", "acme", kind]),
                      contextlib.redirect_stdout(io.StringIO())):
                    build.main()
                saved = build.load()[0]
                self.assertEqual(saved["status"], status)
                self.assertNotIn("sent_on", saved)
                self.assertEqual(build.problems(saved), [])

    def test_skip_and_rewrite_record_when_company_name_is_missing(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.pop("company")
        for mark, status, feedback in (("REWRITE", "rewrite", "Asked to rewrite acme"), ("SKIP", "skipped", "Skipped acme")):
            with self.subTest(mark=mark):
                build.save(company)
                with (patch.object(sys, "argv", ["build.py", "mark", "acme", mark]),
                      contextlib.redirect_stdout(io.StringIO()) as out):
                    build.main()
                self.assertIn("missing company", out.getvalue())
                self.assertEqual(build.load()[0]["status"], status)
                self.assertIn(feedback, (self.root / "feedback.md").read_text(encoding="utf-8"))

    def test_close_with_placeholder_draft_passes_check_and_can_be_undone(self):
        for status in ("rewrite", "skipped"):
            with self.subTest(status=status):
                company = self.record("acme", body="TODO")
                company["_path"].parent.mkdir(parents=True, exist_ok=True)
                company["status"] = status
                build.save(company)
                for args in (["mark", "acme", "CLOSE"], ["--check"], ["mark", "acme", "UNDO"]):
                    with patch.object(sys, "argv", ["build.py", *args]), contextlib.redirect_stdout(io.StringIO()):
                        build.main()
                self.assertEqual(build.load()[0]["status"], status)

    def test_undo_of_skip_keeps_an_invalid_draft_out_of_ready(self):
        company = self.record("acme", body="word " * 91)
        company["_path"].parent.mkdir(parents=True)
        self.assertTrue(build.apply_action(company, "SKIP"))
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "UNDO"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()
        self.assertEqual(build.load()[0]["status"], "rewrite")
        self.assertNotIn("- [ ] SENT acme", (self.root / "today.md").read_text(encoding="utf-8"))

    def test_undo_saves_and_renders_with_invalid_records_held_out(self):
        company, bad = self.record("acme"), self.record("bad")
        company["_path"].parent.mkdir(parents=True)
        self.assertTrue(build.apply_action(company, "CLOSE"))
        bad.pop("slug")
        build.save(bad)
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "UNDO"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()
        self.assertEqual(build.load()[0]["status"], "ready")
        self.assertIn("- [ ] SENT acme", (self.root / "today.md").read_text(encoding="utf-8"))

    def test_undo_that_clears_validation_records_other_queue_ticks(self):
        invalid, other = self.record("acme", body="TODO"), self.record("other")
        invalid["_path"].parent.mkdir(parents=True)
        invalid["status"] = "research"
        self.assertTrue(build.apply_action(invalid, "SKIP"))
        invalid["status"] = "ready"
        build.save(invalid)
        build.save(other)
        (self.root / "today.md").write_text("- [x] SENT other\n", encoding="utf-8")
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "UNDO"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()
        self.assertEqual({c["slug"]: c["status"] for c in build.load()}, {"acme": "research", "other": "sent"})

    def test_replacement_contact_has_its_own_followup_schedule(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(12), followups_sent=[days_ago(8), days_ago(2)])
        self.assertTrue(build.apply_action(company, "BOUNCED"))
        replacement = self.record("acme")["contacts"][0]
        replacement.update(name="Casey Test", email="casey@example.org")
        company.update(status="ready", contacts=[replacement])
        self.assertTrue(build.apply_action(company, "SENT"))
        self.assertEqual(company.get("followups_sent", []), [])
        company["sent_on"] = days_ago(4)
        self.assertEqual(build.followup_due(company)[0], 0)

    def test_followup_due_on_days_four_and_ten_stops_on_reply(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(3))
        self.assertIsNone(build.followup_due(company))

        company["sent_on"] = days_ago(4)
        self.assertEqual(build.followup_due(company)[0], 0)
        self.assertTrue(build.apply_action(company, "FOLLOWUP"))
        self.assertIsNone(build.followup_due(company))
        company["sent_on"] = days_ago(10)
        self.assertEqual(build.followup_due(company)[0], 1)
        self.assertTrue(build.apply_action(company, "FOLLOWUP"))
        self.assertFalse(build.apply_action(company, "FOLLOWUP"))
        self.assertTrue(build.apply_action(company, "REPLIED"))
        self.assertIsNone(build.followup_due(company))

    def test_pending_followup_placeholders_are_held_out_but_past_drafts_are_not(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(10), followups=["TODO: draft text", "A new fixture idea."])
        build.save(company)
        queue = self.root / "today.md"
        queue.write_text("previous queue\n", encoding="utf-8")
        with patch.object(sys, "argv", ["build.py"]), contextlib.redirect_stdout(io.StringIO()) as out:
            build.main()
        self.assertIn("placeholder text left in pending follow-up", out.getvalue())
        self.assertNotIn("draft text", queue.read_text(encoding="utf-8"))
        self.assertNotIn("previous queue", queue.read_text(encoding="utf-8"))
        company["followups_sent"] = [days_ago(6)]
        self.assertEqual(build.problems(company), [])
        company["status"] = "replied"
        company["followups"][1] = "TODO: second draft"
        self.assertEqual(build.problems(company), [])

    def test_automatic_response_stops_followups_without_counting_a_human(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(10), followups=["TODO: draft text"])
        build.save(company)
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "AUTO_REPLIED"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()
        saved = build.load()[0]
        self.assertEqual(saved["status"], "auto_replied")
        self.assertIsNone(build.followup_due(saved))
        self.assertEqual(build.stats([saved])["role"]["replied"], 0)
        self.assertNotIn("- [ ] FOLLOWUP acme", (self.root / "today.md").read_text(encoding="utf-8"))
        self.assertTrue(build.apply_action(saved, "REPLIED"))
        self.assertEqual(build.stats([saved])["role"]["replied"], 1)
        self.assertTrue(build.apply_action(saved, "UNDO"))
        self.assertIsNone(build.followup_due(saved))
        self.assertEqual(build.stats([saved])["role"]["replied"], 0)

    def test_human_response_and_bounce_can_be_recorded_with_bad_followup_drafts(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        for kind, status in (("REPLIED", "replied"), ("BOUNCED", "research")):
            with self.subTest(kind=kind):
                company = self.record("acme")
                company.update(status="sent", sent_on=days_ago(4), followups=["TODO: draft text"])
                build.save(company)
                with (patch.object(sys, "argv", ["build.py", "mark", "acme", kind]),
                      contextlib.redirect_stdout(io.StringIO())):
                    build.main()
                self.assertEqual(build.load()[0]["status"], status)

    def test_automatic_response_is_saved_when_another_followup_draft_is_invalid(self):
        company, other = self.record("acme"), self.record("other")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(4))
        other.update(status="sent", sent_on=days_ago(4), followups=["TODO: draft text"])
        build.save(company)
        build.save(other)
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "AUTO_REPLIED"]),
              contextlib.redirect_stdout(io.StringIO()) as out):
            build.main()
        self.assertIn("other.json: placeholder text left in pending follow-up", out.getvalue())
        self.assertEqual(build.load()[0]["status"], "auto_replied")
        self.assertNotIn("FOLLOWUP other", (self.root / "today.md").read_text(encoding="utf-8"))

    def test_undo_of_reply_with_bad_followup_still_refreshes_other_queue_rows(self):
        company, other = self.record("acme"), self.record("other")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(4), followups=["TODO: draft text"])
        build.save(other)
        self.assertTrue(build.apply_action(company, "REPLIED"))
        queue = self.root / "today.md"
        queue.write_text("stale queue\n", encoding="utf-8")
        with (patch.object(sys, "argv", ["build.py", "mark", "acme", "UNDO"]),
              contextlib.redirect_stdout(io.StringIO()) as out):
            build.main()
        self.assertIn("acme.json: placeholder text left in pending follow-up", out.getvalue())
        self.assertEqual(build.load()[0]["status"], "sent")
        self.assertNotIn("FOLLOWUP acme", queue.read_text(encoding="utf-8"))
        self.assertIn("- [ ] SENT other", queue.read_text(encoding="utf-8"))

    def test_repeated_close_keeps_the_pre_closure_status_for_undo(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        self.assertTrue(build.apply_action(company, "CLOSE"))
        reloaded = build.load()[0]
        self.assertFalse(build.apply_action(reloaded, "CLOSE"))
        self.assertTrue(build.apply_action(reloaded, "UNDO"))
        self.assertEqual(build.load()[0]["status"], "ready")

    def test_undo_mistaken_reply_preserves_original_send_and_followups(self):
        company = self.record("acme")
        company["_path"].parent.mkdir(parents=True)
        company.update(status="sent", sent_on=days_ago(6), followups_sent=[days_ago(2)])
        self.assertTrue(build.apply_action(company, "REPLIED"))
        reloaded = build.load()[0]
        self.assertTrue(build.apply_action(reloaded, "UNDO"))
        self.assertEqual(reloaded["status"], "sent")
        self.assertEqual(reloaded["sent_on"], days_ago(6))
        self.assertEqual(reloaded["followups_sent"], [days_ago(2)])
        self.assertNotIn("replied_on", reloaded)


class SignalsTest(unittest.TestCase):
    def test_extracts_each_recipient_from_a_multi_address_mailto(self):
        body = '<a href="mailto:riley%2btag@example.org,casey@example.net?subject=Hello">Contact</a>'
        with patch.object(signals, "get", return_value=body):
            self.assertEqual(signals.page_emails("https://example.org"), [
                "casey@example.net", "riley+tag@example.org",
            ])

    def test_plain_text_addresses_keep_internal_apostrophes(self):
        page = "<p>Contact 'riley.o'neil@example.org' or casey.o&#39;neil@example.net.</p>"
        with patch.object(signals, "get", return_value=page):
            self.assertEqual(signals.page_emails("https://example.org"),
                             ["casey.o'neil@example.net", "riley.o'neil@example.org"])

    def test_mailto_plus_is_decoded_without_an_encoded_duplicate(self):
        body = '<a href="mailto:riley%2btag@example.org">Contact us</a>'
        with patch.object(signals, "get", return_value=body):
            self.assertEqual(signals.page_emails("https://example.org"), ["riley+tag@example.org"])

    def test_extracts_mailto_plain_and_cloudflare_hidden_addresses(self):
        protected = "casey@example.net"
        encoded = "42" + "".join(f"{ord(char) ^ 0x42:02x}" for char in protected)
        body = f'<a href="mailto:riley%40example.org">mail</a> sam@example.com <a data-cfemail="{encoded}"></a>'
        with patch.object(signals, "get", return_value=body):
            self.assertEqual(signals.page_emails("https://example.org"), [
                "casey@example.net", "riley@example.org", "sam@example.com",
            ])

    def test_get_bounds_response_reads_and_rejects_oversized_bodies(self):
        with patch.object(signals, "MAX_RESPONSE_BYTES", 8):
            for data in (b"12345678", b"123456789" * 3):
                with self.subTest(length=len(data)), patch.object(signals, "open_public") as request:
                    response = request.return_value.__enter__.return_value
                    response.read.side_effect = io.BytesIO(data).read
                    if len(data) <= 8:
                        self.assertEqual(signals.get("https://example.org"), "12345678")
                    else:
                        with self.assertRaisesRegex(ValueError, "download limit"):
                            signals.get("https://example.org")
                    response.read.assert_called_once_with(9)
                    request.return_value.__exit__.assert_called_once()
        handler = signals.PublicRedirectHandler()
        sock = unittest.mock.Mock()
        sock.makefile.return_value = io.BytesIO(b"HTTP/1.1 302 Found\r\nContent-Length: 4\r\n\r\nbody")
        response = signals.http.client.HTTPResponse(sock)
        response.begin()
        request = signals.urllib.request.Request("https://example.org")
        handler.redirect_request(request, response, 302, "Found", {}, "https://example.org/next")
        self.assertTrue(response.closed)
        self.assertEqual(response.read(), b"")

    def test_blocks_linkedin_directly_and_on_redirect(self):
        for url in ("https://uk.linkedin.com/path", "https://linkedin.com./p", "https://ｌinkedin.com/p",
                    "https://%6cinkedin.com/p"):
            with self.subTest(url=url), patch.object(signals.urllib.request, "build_opener") as opener:
                with self.assertRaises(ValueError):
                    signals.get(url)
                opener.assert_not_called()
                handler = signals.PublicRedirectHandler()
                with self.assertRaises(ValueError):
                    handler.redirect_request(None, None, 302, "Found", {}, url)

    def test_blocks_non_public_ip_sources_and_redirects(self):
        for host in ("127.0.0.1", "10.0.0.1", "169.254.1.1", "[::1]", "[::ffff:127.0.0.1]",
                     "[fe80::1]", "localhost", "224.0.0.1"):
            url = f"http://{host}/"
            with self.subTest(host=host), patch.object(signals.urllib.request, "build_opener") as opener:
                with self.assertRaises(ValueError):
                    signals.get(url)
                opener.assert_not_called()
                with self.assertRaises(ValueError):
                    signals.PublicRedirectHandler().redirect_request(None, None, 302, "Found", {}, url)

    def test_http_and_https_connect_only_to_validated_dns_endpoints(self):
        sock = signals.socket
        public = (sock.AF_INET, sock.SOCK_STREAM, sock.IPPROTO_TCP, "", ("8.8.8.8", 443))
        private = (sock.AF_INET, sock.SOCK_STREAM, sock.IPPROTO_TCP, "", ("192.168.1.1", 443))
        for cls in (signals.PublicHTTPConnection, signals.PublicHTTPSConnection):
            with self.subTest(connection=cls.__name__):
                connect = cls("example.org")._create_connection
                with (patch.object(sock, "getaddrinfo", return_value=[public, private]) as resolve,
                      patch.object(sock, "socket") as new_socket):
                    with self.assertRaisesRegex(ValueError, "non-public"):
                        connect(("example.org", 443), 1)
                    new_socket.assert_not_called()
                    resolve.return_value = [public]
                    actual = connect(("example.org", 443), 1)
                    actual.connect.assert_called_once_with(public[4])

    def test_supported_job_boards_use_posting_dates(self):
        data = {
            "greenhouse": {"jobs": [{"title": "Engineering Intern", "updated_at": "2025-09-04",
                                     "absolute_url": "https://example.org/jobs/1"}]},
            "lever": [{"text": "Engineering Intern", "createdAt": 1609459200000}],
            "ashby": {"jobs": [{"title": "Engineering Intern", "publishedAt": "2025-09-04T00:00:00Z"}]},
        }
        for name, posted in (("greenhouse", ""), ("lever", "2021-01-01"), ("ashby", "2025-09-04")):
            with self.subTest(name=name), patch.object(signals, "get", return_value=json.dumps(data[name])):
                self.assertEqual(signals.roles(name, "example")[0]["posted"], posted)

    def test_yc_reads_one_company_and_labels_relative_dates(self):
        data = {"props": {"company": {"name": "Acme", "founders": [{"full_name": "Riley Test"}]},
                          "jobPostings": [{"title": "Intern", "url": "/jobs/1", "createdAt": "2 days"}]}}
        with patch.object(signals, "get", return_value=f'<div data-page="{html.escape(json.dumps(data))}">') as get:
            result = signals.yc("acme")
        get.assert_called_once_with("https://www.ycombinator.com/companies/acme/jobs")
        self.assertEqual(result["founders"][0]["name"], "Riley Test")
        self.assertEqual(result["jobs"][0]["posted"], days_ago(2))
        self.assertTrue(result["jobs"][0]["posted_approx"])


class VerifyTest(unittest.TestCase):
    site = "https://example.org"
    staff = site + "/team"

    def test_dns_looks_for_mx_only_rejects_null_mx_and_caches(self):
        answers = [
            {"Status": 0, "Answer": [{"type": 15, "data": "10 mail.example.org."}]},
            {"Status": 0, "Answer": [{"type": 15, "data": "0 ."}, {"type": 1, "data": "192.0.2.1"}]},
            {"Status": 2},
        ]
        with patch.object(signals, "get", side_effect=[json.dumps(value) for value in answers]) as get:
            cache = {}
            self.assertIs(verify.has_mx("example.org", cache), True)
            self.assertIs(verify.has_mx("example.org", cache), True)
            self.assertIs(verify.has_mx("example.net", cache), False)
            self.assertIsNone(verify.has_mx("example.com", cache))
        self.assertEqual(get.call_count, 3)
        for call in get.call_args_list:
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(call.args[0]).query)
            self.assertEqual(query["type"], ["MX"])

    def check(self, people, published=(), known=(), size=12, mx=True):
        company = {"website": self.site, "contacts": people, "known_emails": known, "team_size": size}
        with (patch.object(signals, "page_emails", return_value=published),
              patch.object(verify, "has_mx", return_value=mx)):
            verify.check(company, {})
        return [(p["deliverability"], p["deliverability_source"]) for p in people]

    def test_verified_requires_exact_publication_not_an_input_label_or_source_alone(self):
        people = [
            {"email": "riley@example.org", "email_source": self.staff},
            {"email": "casey@example.org", "email_source": self.staff, "email_confidence": "verified"},
        ]
        self.assertEqual(self.check(people, published=["riley@example.org"]),
                         [("verified", self.staff), ("invalid", "")])

    def test_pattern_needs_distinct_published_address_and_guess_needs_mx(self):
        guess = {"name": "Riley Test", "email": "riley.test@example.org", "email_confidence": "guess"}
        known = [{"name": "Casey Test", "email": "casey.test@example.org", "email_source": self.staff}]
        self.assertEqual(self.check([guess], known=known), [("guess", self.site)])
        self.assertEqual(self.check([guess], known=known, published=["casey.test@example.org"]),
                         [("likely", self.staff)])
        self.assertEqual(self.check([guess], known=known, mx=None), [("invalid", self.site)])
        self.assertEqual(guess["email"], "riley.test@example.org")

    def test_shared_inbox_exception_and_bounce(self):
        addresses = ["founders@example.org", "team@example.org", "riley@example.org"]
        people = [{"email": email, "email_source": self.staff} for email in addresses]
        people[2].update(bounced=True, deliverability_source=self.staff)
        self.assertEqual(self.check(people, published=addresses),
                         [("verified", self.staff), ("invalid", ""), ("invalid", self.staff)])
        self.assertEqual(self.check(people[:1], published=addresses, size=20), [("invalid", "")])

    def test_no_longer_eligible_primary_contact_moves_note_out_of_ready(self):
        company = {"slug": "acme", "website": self.site, "status": "ready",
                   "contacts": [{"email": "team@example.org", "email_source": self.staff}]}
        with tempfile.TemporaryDirectory() as tmp:
            with (patch.object(build, "ROOT", Path(tmp) / ".internzero"),
                  patch.object(build, "load", return_value=[company]),
                  patch.object(build, "save") as save,
                  patch.object(sys, "argv", ["verify.py"]), contextlib.redirect_stdout(io.StringIO())):
                verify.main()
            save.assert_called_once_with(company)
        self.assertEqual(company["status"], "research")

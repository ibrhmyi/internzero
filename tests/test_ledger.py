import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from skills.internzero.scripts import build, ledger


class LedgerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = patch.object(build, "ROOT", Path(tmp.name) / ".internzero")
        root.start()
        self.addCleanup(root.stop)

    def contact(self, name="Riley Test", address="riley@example.org"):
        return {"name": name, "email": address, "deliverability": "verified",
                "deliverability_source": "https://example.org/product"}

    def ready_company(self):
        path = build.workspace_path("companies/orbit.json")
        path.parent.mkdir(parents=True)
        source = "https://example.org/product"
        artifact = "https://example.org/diagnostics"
        detail = "Orbit exports diagnostics as text."
        company = {"_path": path, "slug": "orbit", "company": "Orbit", "website": source, "hq": "SF",
                   "stage": "seed", "sources": [source], "status": "ready", "signal": {"type": "launch"},
                   "contacts": [self.contact()],
                   "email": {"subject": "Exported diagnostics", "body": f"{detail} {artifact}\nCould we talk for 15 minutes this week?",
                             "proof_rung": 2, "artifact_url": artifact,
                             "artifact_check": {"url": artifact, "working": True},
                             "company_details": [{"text": detail, "url": source}]}}
        company["email"]["founder_review"] = build.review_record(company["email"], "yes")
        build.save(company)
        return company

    def test_reply_from_original_contact_is_not_attributed_to_the_replacement(self):
        company = self.ready_company()
        self.assertTrue(build.apply_action(company, "SENT"))
        self.assertTrue(build.apply_action(company, "BOUNCED"))
        company.update(status="ready", contacts=[self.contact("Casey Test", "casey@example.org")],
                       signal={"type": "role"})
        self.assertTrue(build.apply_action(company, "SENT"))
        with (patch("sys.argv", ["build.py", "mark", "orbit", "REPLIED", "Riley@example.org"]),
              contextlib.redirect_stdout(io.StringIO())):
            build.main()
        saved = build.load()[0]
        self.assertEqual(saved["status"], "sent")
        self.assertEqual(saved["ledger_events"][-1]["address"], "riley@example.org")
        self.assertFalse(build.apply_action(saved, "REPLIED", "riley@example.org"))
        first = ledger.summarize([saved])
        self.assertEqual(first["by_signal"]["launch"]["human_replies"], 1)
        self.assertEqual(first["by_signal"]["role"]["human_replies"], 0)
        self.assertTrue(build.apply_action(saved, "REPLIED"))
        self.assertEqual(saved["ledger_events"][-1]["address"], "casey@example.org")
        self.assertEqual(ledger.summarize([saved])["by_signal"]["role"]["human_replies"], 1)

    def test_reply_from_another_address_uses_the_latest_recipient_and_stops_followups(self):
        company = self.ready_company()
        self.assertFalse(build.apply_action(company, "REPLIED", "riley@example.org"))
        self.assertTrue(build.apply_action(company, "SENT"))
        self.assertTrue(build.apply_action(company, "BOUNCED"))
        company.update(status="ready", contacts=[self.contact(address="founders@example.org")],
                       signal={"type": "role"})
        self.assertTrue(build.apply_action(company, "SENT"))
        company["sent_on"] = "2026-01-01"
        self.assertIsNotNone(build.followup_due(company))
        self.assertTrue(build.apply_action(company, "REPLIED", "casey@example.org"))
        saved = build.load()[0]
        self.assertEqual(saved["status"], "replied")
        self.assertIsNone(build.followup_due(saved))
        event = saved["ledger_events"][-1]
        self.assertEqual(event["address"], "casey@example.org")
        self.assertEqual(saved["ledger_events"][event["send_index"]]["address"], "founders@example.org")
        result = ledger.summarize([saved])
        self.assertEqual(result["by_signal"]["launch"]["human_replies"], 0)
        self.assertEqual(result["by_signal"]["role"]["human_replies"], 1)

    def test_repeated_undo_removes_only_the_matching_event_after_each_reload(self):
        company = self.ready_company()
        for mark in ("SENT", "AUTO_REPLIED", "REPLIED", "CALL", "OFFER", "CLOSE"):
            self.assertTrue(build.apply_action(company, mark))
        for mark in ("CLOSE", "OFFER", "CALL", "REPLIED", "AUTO_REPLIED", "SENT"):
            saved = build.load()[0]
            self.assertTrue(build.apply_action(saved, "UNDO"), mark)
            result = ledger.summarize([saved])
            self.assertNotIn(mark, [event["kind"] for event in ledger.events(saved)])
            if mark == "CLOSE":
                self.assertEqual(result["funnel"]["Offers"], 1)
            if mark == "REPLIED":
                self.assertEqual(result["funnel"]["Human replies"], 0)
                self.assertEqual(result["overall"]["automatic_replies"], 1)
        self.assertFalse(build.apply_action(build.load()[0], "UNDO"))

    def test_repeated_undo_also_clears_a_reply_with_only_the_old_single_snapshot(self):
        company = self.ready_company()
        for mark in ("SENT", "AUTO_REPLIED", "REPLIED", "CALL"):
            self.assertTrue(build.apply_action(company, mark))
        company.pop("_undo_history")
        for mark in ("Calls", "Human replies"):
            self.assertTrue(build.apply_action(company, "UNDO"))
            self.assertEqual(ledger.summarize([company])["funnel"][mark], 0)
        self.assertEqual(company["status"], "auto_replied")

    def test_team_inbox_counts_as_email_even_when_contact_has_a_person_name(self):
        company = self.ready_company()
        company["contacts"] = [self.contact(address="Founders@example.org")]
        self.assertTrue(build.apply_action(company, "SENT"))
        self.assertIsNone(company["ledger_events"][-1]["person"])
        self.assertTrue(build.apply_action(company, "REPLIED"))
        result = ledger.summarize(build.load())
        overall = result["overall"]
        self.assertEqual(overall["reply_rate_per_email"], 1)
        self.assertEqual(overall["people_contacted"], 0)
        self.assertEqual(overall["people_who_replied"], 0)
        self.assertIsNone(overall["reply_rate_per_person"])
        self.assertIn("Team inboxes count per email, not per person.", ledger.funnel_card(result["funnel"]))

    def test_email_and_person_denominators_and_separate_auto_responses(self):
        companies = [{"ledger_events": [
            {"kind": "SENT", "date": "2026-01-01", "person": "riley", "signal": "role", "proof_rung": 1},
            {"kind": "FOLLOWUP", "date": "2026-01-05"},
            {"kind": "AUTO_REPLIED", "date": "2026-01-06"},
            {"kind": "REPLIED", "date": "2026-01-07"},
            {"kind": "SENT", "date": "2026-02-01", "person": "riley", "signal": "launch", "proof_rung": 2},
        ]}, {"ledger_events": [
            {"kind": "SENT", "date": "2026-02-02", "person": "casey", "signal": "role", "proof_rung": 1},
            {"kind": "AUTO_REPLIED", "date": "2026-02-02"},
        ]}, {"sent_on": "2026-01-01", "replied_on": "2026-01-03"}, {"status": "skipped"}]
        result = ledger.summarize(companies)
        self.assertEqual(result["overall"], {
            "emails_sent": 5, "people_contacted": 2, "first_notes_without_person": 1, "human_replies": 2,
            "automatic_replies": 2, "people_who_replied": 1, "reply_rate_per_email": 2 / 5,
            "reply_rate_per_person": 1 / 2, "time_to_human_reply_days": {"samples": 2, "median": 4.0},
        })
        self.assertEqual(result["by_signal"]["role"]["reply_rate_per_email"], 1 / 3)
        self.assertEqual(result["by_proof_rung"]["2"]["human_replies"], 0)
        self.assertEqual(result["by_proof_rung"]["unlabeled"]["human_replies"], 1)
        self.assertEqual(result["funnel"], {
            "Screened": 4, "Skipped": 1, "Sent": 4, "Human replies": 2, "Calls": 0, "Interviews/OAs": 0, "Offers": 0,
        })

    def test_build_records_attribution_and_funnel_milestones_and_undo(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp) / ".internzero"):
            path = build.workspace_path("companies/orbit.json")
            path.parent.mkdir(parents=True)
            source = "https://example.org/product"
            artifact = "https://example.org/diagnostics"
            detail = "Orbit exports diagnostics as text."
            company = {"_path": path, "slug": "orbit", "company": "Orbit", "website": source, "hq": "SF",
                       "stage": "seed", "sources": [source], "status": "ready", "signal": {"type": "launch"},
                       "contacts": [{"name": "Riley Test", "email": "riley@example.org", "deliverability": "verified",
                                     "deliverability_source": source}],
                       "email": {"subject": "Exported diagnostics",
                                 "body": f"{detail} {artifact}\nCould we talk for 15 minutes this week?",
                                 "proof_rung": 2, "artifact_url": artifact,
                                 "artifact_check": {"url": artifact, "working": True},
                                 "company_details": [{"text": detail, "url": source}]}}
            company["email"]["founder_review"] = build.review_record(company["email"], "yes")
            build.save(company)
            self.assertFalse(build.apply_action(company, "CALL"))
            self.assertTrue(build.apply_action(company, "SENT"))
            company["sent_on"] = "2026-01-01"
            self.assertTrue(build.apply_action(company, "FOLLOWUP"))
            self.assertEqual(company["ledger_events"][-1]["proof_rung"], 2)
            self.assertTrue(build.apply_action(company, "BOUNCED"))
            company["contacts"][0].update(name="Casey Test", email="casey@example.org", deliverability="verified")
            company.update(status="ready", signal={"type": "funding"})
            del company["email"]["proof_rung"]
            del company["email"]["artifact_url"]
            del company["email"]["artifact_check"]
            company["email"]["body"] = f"{detail} Could we talk for 15 minutes this week?"
            company["email"]["founder_review"] = build.review_record(company["email"], "yes")
            self.assertTrue(build.apply_action(company, "SENT"))
            self.assertTrue(build.apply_action(company, "AUTO_REPLIED"))
            self.assertTrue(build.apply_action(company, "REPLIED"))
            self.assertTrue(build.apply_action(company, "UNDO"))
            self.assertEqual(company["status"], "auto_replied")
            self.assertTrue(build.apply_action(company, "REPLIED"))
            self.assertTrue(build.apply_action(company, "CLOSE"))
            for kind in ("CALL", "OA", "INTERVIEW", "OFFER"):
                self.assertTrue(build.apply_action(company, kind))
                self.assertFalse(build.apply_action(company, kind))
            self.assertTrue(build.apply_action(company, "UNDO"))
            result = ledger.summarize(build.load())
            self.assertEqual(result["by_signal"]["launch"]["human_replies"], 0)
            self.assertEqual(result["by_signal"]["funding"]["human_replies"], 1)
            self.assertEqual(result["by_proof_rung"]["2"]["emails_sent"], 2)
            self.assertEqual(result["by_proof_rung"]["1"]["automatic_replies"], 1)
            self.assertEqual(result["funnel"], {
                "Screened": 1, "Skipped": 0, "Sent": 2, "Human replies": 1,
                "Calls": 1, "Interviews/OAs": 1, "Offers": 0,
            })
            with patch("sys.argv", ["ledger.py", "--card"]), contextlib.redirect_stdout(io.StringIO()) as out:
                ledger.main()
            for term, description in ledger.DEFINITIONS.items():
                self.assertIn(f"| {term} | {result['funnel'][term]} | {description} |", out.getvalue())
            self.assertNotIn("Riley", out.getvalue())
            self.assertNotIn("example.org", out.getvalue())

    def test_unknown_or_invalid_time_does_not_become_zero(self):
        result = ledger.summarize([{"status": "closed", "sent_on": "2026-01-02", "replied_on": "2026-01-01",
                                    "_undo": {"status": "auto_replied"}}])["overall"]
        self.assertEqual(result["human_replies"], 1)
        self.assertEqual(result["automatic_replies"], 1)
        self.assertIsNone(result["reply_rate_per_person"])
        self.assertEqual(result["time_to_human_reply_days"], {"samples": 0, "median": None})
        self.assertIsNone(ledger.summarize([])["overall"]["reply_rate_per_email"])

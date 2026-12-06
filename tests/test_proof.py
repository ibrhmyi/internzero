import http.client
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

from skills.internzero.scripts import build, lint, proof, signals


class ProofTest(unittest.TestCase):
    def test_check_merges_result_without_overwriting_a_reply_recorded_during_http(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp) / ".internzero"):
            path = build.workspace_path("companies/orbit.json")
            path.parent.mkdir(parents=True)
            url = "https://example.org/orbit/demo"
            build.save({"_path": path, "slug": "orbit", "status": "sent", "sent_on": "2026-01-01",
                        "email": {"proof_rung": 2, "artifact_url": url}})

            def record_reply(*args, **kwargs):
                company = build.load()[0]
                self.assertTrue(build.apply_action(company, "REPLIED", "riley@example.org"))
                response = MagicMock(status=200)
                response.geturl.return_value = url
                response.__enter__.return_value = response
                return response

            with (patch("sys.argv", ["proof.py", "orbit"]),
                  patch.object(signals, "open_public", side_effect=record_reply),
                  redirect_stdout(io.StringIO())):
                self.assertEqual(proof.main(), 0)
            saved = build.load()[0]
            self.assertEqual(saved["status"], "replied")
            self.assertEqual(saved["ledger_events"][-1]["address"], "riley@example.org")
            self.assertTrue(saved["email"]["artifact_check"]["working"])

    def test_check_records_guarded_response_without_reading_non_html_body(self):
        url = "https://example.org/orbit/issues/7"
        artifact = {"proof_rung": 3, "artifact_url": url}
        response = MagicMock(status=200)
        response.headers = {"Content-Type": "application/pdf"}
        response.geturl.return_value = url
        with patch.object(signals.urllib.request, "build_opener") as opener:
            open_url = opener.return_value.open
            open_url.return_value.__enter__.return_value = response
            self.assertTrue(proof.check_artifact(artifact))
            self.assertEqual(open_url.call_args.args[0].full_url, url)
            self.assertIn(signals.PublicRedirectHandler, [type(handler) for handler in opener.call_args.args])
            response.read.assert_not_called()
            self.assertEqual(lint.proof_problems(artifact, url), [])
            open_url.side_effect = OSError()
            self.assertFalse(proof.check_artifact(artifact))
            self.assertEqual(lint.proof_problems(artifact, url), ["artifact link must be recorded as working"])
            open_url.reset_mock()
            artifact["artifact_url"] = "http://localhost/issues/7"
            self.assertFalse(proof.check_artifact(artifact))
            open_url.assert_not_called()

    def test_redirect_result_must_remain_on_host_and_not_be_an_auth_page(self):
        url = "https://example.org/orbit/issues/7"
        urls = {"https://example.org/orbit/issues/7/": True,
                "https://example.net/orbit/issues/7": False, "https://accounts.example.org/": False,
                "https://example.org/login": False, "https://example.org/signin": False,
                "https://example.org/sign-in.html": False, "https://example.org/auth/authorize": False,
                "https://example.org/%73so/start": False}
        with patch.object(signals, "open_public") as request:
            response = request.return_value.__enter__.return_value
            response.status = 200
            for final_url, expected in urls.items():
                with self.subTest(final_url=final_url):
                    artifact = {"proof_rung": 3, "artifact_url": url}
                    response.geturl.return_value = final_url
                    self.assertIs(proof.check_artifact(artifact), expected)
                    self.assertEqual(artifact["artifact_check"]["final_url"], final_url)

    def test_direct_artifact_response_can_have_auth_in_the_repo_path(self):
        url = "https://example.org/orbit/auth/issues/7"
        artifact = {"proof_rung": 3, "artifact_url": url}
        with patch.object(signals, "open_public") as request:
            response = request.return_value.__enter__.return_value
            response.status = 200
            response.geturl.return_value = url
            response.headers = {"Content-Type": "text/html; charset=UTF-8"}
            response.read.return_value = b"<h1>Issue 7</h1><code>&lt;input type=password&gt;</code>"
            self.assertTrue(proof.check_artifact(artifact))
            response.read.assert_called_once_with(64 * 1024)
        self.assertEqual(artifact["artifact_check"]["final_url"], url)

    def test_direct_200_with_a_password_field_is_not_a_working_artifact(self):
        url = "https://example.org/orbit/auth/issues/7"
        artifact = {"proof_rung": 3, "artifact_url": url}
        bodies = (b'<input type="password">', b"<INPUT NAME=pwd TyPe='PASSWORD'/>", b"<input type=password>")
        with patch.object(signals, "open_public") as request:
            response = request.return_value.__enter__.return_value
            response.status = 200
            response.geturl.return_value = url
            response.headers = {"Content-Type": "text/html"}
            for body in bodies:
                with self.subTest(body=body):
                    response.read.return_value = body
                    self.assertFalse(proof.check_artifact(artifact))
                    self.assertFalse(artifact["artifact_check"]["working"])

    def test_body_read_errors_replace_a_saved_success_with_a_failed_check(self):
        url = "https://example.org/orbit/issues/7"
        errors = (http.client.IncompleteRead(b"partial"), http.client.HTTPException("invalid response"),
                  OSError("read failed"), TimeoutError("read timed out"))
        with (tempfile.TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp) / ".internzero"),
              patch.object(signals, "open_public") as request, patch("sys.argv", ["proof.py", "orbit"]),
              redirect_stdout(io.StringIO())):
            path = build.workspace_path("companies/orbit.json")
            path.parent.mkdir(parents=True)
            response = request.return_value.__enter__.return_value
            response.status = 200
            response.geturl.return_value = url
            response.headers = {"Content-Type": "text/html"}
            for error in errors:
                with self.subTest(error=type(error).__name__):
                    build.save({"_path": path, "slug": "orbit",
                                "email": {"proof_rung": 3, "artifact_url": url,
                                          "artifact_check": {"url": url, "working": True}}})
                    response.read.side_effect = error
                    self.assertEqual(proof.main(), 1)
                    check = build.load()[0]["email"]["artifact_check"]
                    self.assertFalse(check["working"])
                    self.assertEqual(check["final_url"], url)

    def test_reported_send_keeps_proof_rung_and_queue_only_uses_locally_checked_links(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp) / ".internzero"):
            path = build.workspace_path("companies/orbit.json")
            path.parent.mkdir(parents=True)
            source = "https://example.org/"
            url = "https://example.org/orbit/pull/2"
            detail = "Orbit exports diagnostics as text."
            record = {"_path": path, "slug": "orbit", "company": "Orbit", "website": source, "hq": "SF",
                      "stage": "seed", "sources": [source], "status": "research",
                      "contacts": [{"name": "Riley Test", "email": "riley@example.org", "deliverability": "verified",
                                    "deliverability_source": source}],
                      "email": {"subject": "Exported diagnostics",
                                "body": f"{detail} {url}\nCould we talk for 15 minutes this week?",
                                "proof_rung": 3, "artifact_url": url,
                                "company_details": [{"text": detail, "url": source}]}}
            record["email"]["founder_review"] = build.review_record(record["email"], "yes")
            build.save(record)
            with patch.object(signals, "open_public") as request, redirect_stdout(io.StringIO()):
                self.assertFalse(build.apply_action(record, "READY"))
                request.assert_not_called()
                request.return_value.__enter__.return_value.status = 204
                request.return_value.__enter__.return_value.geturl.return_value = url
                with patch("sys.argv", ["proof.py", "orbit"]):
                    self.assertEqual(proof.main(), 0)
                record = build.load()[0]
                self.assertTrue(build.apply_action(record, "READY"))
                newer_url = url.replace("/2", "/3")
                record["email"]["artifact_url"] = newer_url
                record["email"]["body"] = record["email"]["body"].replace(url, newer_url)
                self.assertIn("artifact link must be recorded as working", build.problems(record))
                build.write_today([record])
                self.assertNotIn("[ ] SENT orbit", build.workspace_path("today.md").read_text(encoding="utf-8"))
                self.assertTrue(build.apply_action(record, "SENT"))
                self.assertEqual(request.call_count, 1)
                record["sent_on"] = "2026-01-01"
                followup_url = "https://example.org/parser"
                record["followups"] = [f"I built a parser. {followup_url}"]
                record["followup_proof"] = {"1": {"proof_rung": 2, "artifact_url": followup_url}}
                build.save(record)
                self.assertIn("follow-up 1: artifact link must be recorded as working", build.problems(record))
                request.return_value.__enter__.return_value.geturl.return_value = followup_url
                with patch("sys.argv", ["proof.py", "orbit", "--followup", "1"]):
                    self.assertEqual(proof.main(), 0)
                record = build.load()[0]
                self.assertEqual(build.problems(record), [])
                self.assertTrue(build.apply_action(record, "FOLLOWUP"))
                self.assertEqual(request.call_count, 2)
            self.assertEqual([event["proof_rung"] for event in build.load()[0]["ledger_events"]], [3, 2])

    def test_artifact_claim_requires_a_checked_link_even_without_a_url(self):
        self.assertEqual(lint.proof_problems({}, "I built a small parser."),
                         ["artifact mentions need proof rung 2 or 3 and a checked link"])
        self.assertEqual(lint.proof_problems({}, "I'd build a small parser."), [])
        source = "https://example.org/product"
        self.assertEqual(lint.proof_problems({}, source, [source]), [])

import http.client
import json
import re
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

from examples.persona.demo import company_record
from skills.internzero.scripts import app, build

ROOT = Path(__file__).resolve().parents[1]
PERSONA = json.loads((ROOT / "examples/persona/companies.json").read_text(encoding="utf-8"))


class LocalView(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / ".internzero"
        (self.root / "companies").mkdir(parents=True)
        (self.root / "profile.md").write_text((ROOT / "examples/persona/profile.md").read_text(encoding="utf-8"),
                                              encoding="utf-8")
        patcher = patch.object(build, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        for item in PERSONA[:2]:
            record = company_record(item)
            record["email"]["founder_review"] = build.review_record(record["email"], "yes")
            (self.root / "companies" / f"{item['slug']}.json").write_text(json.dumps(record), encoding="utf-8")
            build.mark(item["slug"], "READY")
        self.server = app.Server(0)
        self.port = self.server.server_address[1]
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, host=None, origin=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Host": host or f"127.0.0.1:{self.port}"}
        if origin:
            headers["Origin"] = origin
        if body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            body = urllib.parse.urlencode(body)
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        data = response.read().decode("utf-8")
        connection.close()
        return response, data

    def post(self, path, **fields):
        fields.setdefault("token", self.server.token)
        return self.request("POST", path, fields, origin=f"http://127.0.0.1:{self.port}")

    def status(self, slug):
        return next(c for c in build.load() if c["slug"] == slug).get("status")

    def test_page_shows_ready_notes_with_mailto_and_no_external_resources(self):
        response, page = self.request("GET", "/")
        self.assertEqual(response.status, 200)
        self.assertIn("Ready to send", page)
        for item in PERSONA[:2]:
            self.assertIn(item["subject"], page)
        self.assertIn("mailto:" + PERSONA[0]["address"], page)
        self.assertNotRegex(page, r'<(?:script|link|img)[^>]+(?:src|href)="https?://')
        self.assertIn("script-src 'nonce-", response.getheader("Content-Security-Policy"))

    def test_foreign_hosts_origins_and_missing_tokens_are_refused(self):
        slug = PERSONA[0]["slug"]
        self.assertEqual(self.request("GET", "/", host="attacker.example")[0].status, 403)
        self.assertEqual(self.post("/act", slug=slug, kind="SENT", token="wrong")[0].status, 403)
        response, _ = self.request("POST", "/act", {"token": self.server.token, "slug": slug, "kind": "SENT"},
                                   origin="https://attacker.example")
        self.assertEqual(response.status, 403)
        self.assertEqual(self.status(slug), "ready")

    def test_recording_a_send_and_undoing_it(self):
        slug = PERSONA[0]["slug"]
        response, _ = self.post("/act", slug=slug, kind="SENT")
        self.assertEqual((response.status, response.getheader("Location")), (303, "/"))
        self.assertEqual(self.status(slug), "sent")
        page = self.request("GET", "/")[1]
        self.assertIn("is now sent; follow-up 1 due", page)
        self.assertIn('name="kind" value="UNDO"', page)
        self.post("/act", slug=slug, kind="UNDO")
        self.assertEqual(self.status(slug), "ready")

    def test_the_view_cannot_mark_a_note_ready_or_send_anything(self):
        self.assertNotIn("READY", app.ACTIONS)
        source = (ROOT / "skills/internzero/scripts/app.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"smtplib|sendmail|googleapis|/messages/send|urlopen|http\.client", source, re.I))
        compose = app.gmail("a@example.com", "Hi", "Body")
        self.assertTrue(compose.startswith("https://mail.google.com/mail/?view=cm&"))
        self.post("/act", slug=PERSONA[0]["slug"], kind="READY")
        self.assertIn("Could not do that", self.request("GET", "/")[1])

    def test_opt_out_blocks_the_address_for_good_and_closes_the_thread(self):
        slug = PERSONA[0]["slug"]
        self.post("/act", slug=slug, kind="SENT")
        self.post("/optout", slug=slug)
        self.assertEqual(self.status(slug), "closed")
        self.assertIn(PERSONA[0]["address"], build.do_not_contact())

    def test_delete_and_version_fingerprint(self):
        before = self.request("GET", "/version")[1]
        self.post("/delete", slug=PERSONA[1]["slug"])
        self.assertEqual([c["slug"] for c in build.load()], [PERSONA[0]["slug"]])
        self.assertNotEqual(self.request("GET", "/version")[1], before)

    def test_empty_workspace_offers_copyable_first_prompts(self):
        self.post("/delete-all")
        page = self.request("GET", "/")[1]
        self.assertIn("Start here", page)
        for prompt in app.FIRST_PROMPTS:
            self.assertIn(app.esc(prompt), page)

    def reviewed_draft(self, item):
        record = company_record(item)
        record["status"] = "rewrite"
        record["email"]["founder_review"] = build.review_record(record["email"], "yes")
        (self.root / "companies" / f"{item['slug']}.json").write_text(json.dumps(record), encoding="utf-8")
        return record

    def test_student_rewrites_the_opener_in_the_view_then_waits_for_the_final_check(self):
        item = PERSONA[2]
        self.reviewed_draft(item)
        page = self.request("GET", "/")[1]
        self.assertIn("Your turn", page)
        self.assertIn("Put 1 opening line in your own words", page)
        mine = item["detail"].replace(item["company"], item["company"] + " now", 1)
        self.post("/rewrite", slug=item["slug"], opener=mine)
        record = next(c for c in build.load() if c["slug"] == item["slug"])
        self.assertTrue(record["email"]["body"].startswith(mine))
        self.assertEqual(record["email"]["company_details"][0]["text"], mine)
        self.assertNotIn("founder_review", record["email"])
        self.assertTrue(record["email"]["opener_rewritten"])
        page = self.request("GET", "/")[1]
        self.assertIn("review my rewrites", page)
        self.assertIn("Final check", page)
        record["email"]["founder_review"] = build.review_record(record["email"], "yes")
        build.save(record)
        self.assertEqual(build.mark(item["slug"], "READY")[0], True)

    def test_a_rewrite_that_breaks_the_rules_is_explained_in_plain_words(self):
        item = PERSONA[3]
        self.reviewed_draft(item)
        self.post("/rewrite", slug=item["slug"], opener="Congrats on the seed round.")
        page = self.request("GET", "/")[1]
        self.assertIn("Opens with funding news. Open with something about their product.", page)
        self.assertNotIn("funding congratulation opener", page)

    def test_ready_notes_open_in_gmail_compose_or_a_mail_app_with_separate_copy(self):
        page = self.request("GET", "/")[1]
        self.assertIn("https://mail.google.com/mail/?view=cm&amp;fs=1&amp;to=" +
                      urllib.parse.quote(PERSONA[0]["address"], safe=""), page)
        self.assertIn("Copy subject", page)
        self.assertIn("Copy body", page)
        self.assertIn('<span class="label">Next</span> Send your note to', page)


if __name__ == "__main__":
    unittest.main()

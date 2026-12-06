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
        self.assertIsNone(re.search(r"smtplib|gmail|sendmail", source, re.I))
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

    def test_empty_workspace_explains_the_first_step(self):
        self.post("/delete-all")
        page = self.request("GET", "/")[1]
        self.assertIn("find me 5 startups to email", page)


if __name__ == "__main__":
    unittest.main()

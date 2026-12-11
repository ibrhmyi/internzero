import datetime as dt
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, unquote, urlsplit

from examples.persona.studio_demo import prepare
from skills.internzero.scripts import build, ledger, render_studio as studio


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs))


class StudioTest(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name) / ".internzero"
        workspace = patch.object(build, "ROOT", self.root)
        workspace.start()
        self.addCleanup(workspace.stop)
        self.companies = prepare()

    def test_demo_can_run_as_a_script(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "examples/persona/studio_demo.py"], cwd=root,
            check=True, capture_output=True, text=True, timeout=15)
        self.assertTrue(result.stdout.startswith("<!doctype html>"))
        self.assertIn("Fictional workspace and simulated outcomes", result.stdout)

    def test_render_matches_ledger_and_shows_three_card_states(self):
        html = studio.render(build.load(), demo=True)
        funnel = ledger.summarize(self.companies)["funnel"]
        for term, definition in ledger.DEFINITIONS.items():
            self.assertIn(f"<dt>{term}</dt><dd>{funnel[term]}</dd>", html)
            self.assertIn(definition, html)
        self.assertEqual(html.count('<article class="draft" data-status="READY"'), 3)
        self.assertEqual(html.count('<article class="draft" data-status="FOLLOW-UP"'), 1)
        self.assertEqual(html.count('<article class="draft" data-status="WAITING"'), 1)
        self.assertIn(self.companies[-2]["followups"][0], html)
        self.assertIn("Rung 1 · One-evening idea", html)
        self.assertIn("Fictional workspace and simulated outcomes", html)
        waiting = html.split('<article class="draft" data-status="WAITING"')[1].split("</article>")[0]
        self.assertNotIn("data-copy", waiting)
        self.assertNotIn("mailto:", waiting)

    def test_ready_gate_address_provenance_and_daily_limit(self):
        changed, invalid, limited = self.companies[:3]
        changed["email"]["body"] += " An unsupported change."
        invalid["contacts"][0]["deliverability_source"] = "javascript:alert(1)"
        html = studio.render(self.companies)
        self.assertNotIn(changed["company"], html)
        self.assertNotIn(invalid["company"], html)
        self.assertIn(limited["company"], html)
        self.assertIn("Address source", html)
        build.workspace_write("config.json", '{"daily_limit": 1}')
        limited["sent_on"] = dt.date.today().isoformat()
        self.assertNotIn('<article class="draft" data-status="READY"', studio.render(self.companies))

    def test_dnc_bounces_recipient_changes_and_replies_withhold_actions(self):
        first, second, third, due, waiting = self.companies
        build.workspace_write("do-not-contact.md", "- " + first["contacts"][0]["email"].upper() +
                              "\n- **" + second["company"] + "** (opted out)\n")
        third["contacts"][0]["bounced"] = True
        due["contacts"][0]["email"] = "replacement@example.org"
        waiting["ledger_events"].append({"kind": "AUTO_REPLIED", "send_index": 0})
        html = studio.render(self.companies)
        for record in self.companies:
            self.assertNotIn(record["company"], html)
        self.assertIn('<p class="empty">No drafts in this view.</p>', html)
        self.assertNotIn("mailto:", html)

    def test_dnc_distinguishes_address_from_standalone_domain(self):
        record = self.companies[0]
        sam = record["contacts"][0]
        kit = dict(sam, name="Kit Birch", email="kit@mica.example.org")
        self.assertTrue(studio.blocked(record, sam, "- sam@mica.example.org"))
        self.assertFalse(studio.blocked(record, kit, "- sam@mica.example.org"))
        self.assertFalse(studio.blocked(record, kit, "- sub.mica.example.org"))
        self.assertFalse(studio.blocked(record, kit, "- mica.example.org.example.net"))
        self.assertTrue(studio.blocked(record, kit, "- `mica.example.org` (opted out)"))

    def test_follow_up_ten_and_no_third_without_ready_text(self):
        record = self.companies[-2]
        record["sent_on"] = (dt.date.today() - dt.timedelta(days=10)).isoformat()
        record["followups_sent"] = [dt.date.today().isoformat()]
        self.assertIn("Due · no eligible follow-up draft", studio.render([record]))
        record["followups"].append("One idea is to include an offline example.")
        self.assertIn("Follow-up 2 · due", studio.render([record]))
        record["followups_sent"].append(dt.date.today().isoformat())
        html = studio.render([record])
        self.assertIn("Follow-ups complete · no further note", html)
        self.assertNotIn("mailto:", html)

    def test_follow_up_cites_only_its_own_validated_link(self):
        record = self.companies[-2]
        opener_source = record["email"]["company_details"][0]["url"]
        followup_source = "https://example.org/cold-run-report"
        record["sources"].append(followup_source)
        self.assertNotIn('class="citations"', studio.render([record]))

        record["followups"] = [f"One idea is to compare the report against {followup_source}."]
        html = studio.render([record])
        self.assertIn('<article class="draft" data-status="FOLLOW-UP"', html)
        self.assertIn(f'href="{followup_source}" target="_blank" rel="noopener noreferrer">Follow-up source</a>', html)
        self.assertNotIn(opener_source, [item["href"] for item in Links(html).links])

        artifact = "https://example.org/offline-replay"
        record["followups"] = [f"I built an offline replay. {artifact}"]
        record["followup_proof"] = {"1": {"proof_rung": 2, "artifact_url": artifact,
                                          "artifact_check": {"url": artifact, "working": True}}}
        html = studio.render([record])
        self.assertIn(f'href="{artifact}" target="_blank" rel="noopener noreferrer">Checked artifact</a>', html)
        self.assertNotIn(opener_source, [item["href"] for item in Links(html).links])

    def test_compose_links_encode_fields_and_html_escapes_workspace_text(self):
        subject = "A & B # café? bcc=not-a-header"
        body = "Hi!\n\n<svg onload=\"alert(1)\"></svg>\nA + B"
        record = dict(self.companies[0], company='Name <img src="private">')
        person = dict(record["contacts"][0], email="sam+tag@example.org")
        html = studio.draft_card("READY", record, person, subject, body, 2, "Draft")
        self.assertIn("Rung 2 · Shipped artifact", html)
        self.assertIn("&lt;svg", html)
        self.assertNotIn("<img", html)
        self.assertNotIn("<svg", html)
        mail, gmail = Links(html).links[-2:]
        mail_url, gmail_url = [urlsplit(item["href"]) for item in (mail, gmail)]
        self.assertEqual((mail_url.scheme, unquote(mail_url.path)), ("mailto", person["email"]))
        self.assertEqual(parse_qs(mail_url.query), {"subject": [subject], "body": [body.replace("\n", "\r\n")]})
        self.assertEqual((gmail_url.scheme, gmail_url.netloc, gmail_url.path), ("https", "mail.google.com", "/mail/"))
        self.assertEqual(parse_qs(gmail_url.query),
                         {"view": ["cm"], "fs": ["1"], "to": [person["email"]], "su": [subject], "body": [body]})
        self.assertEqual(gmail["rel"], "noopener noreferrer")

    def test_output_is_private_and_does_not_write_through_links(self):
        output = self.root / "studio.html"
        outside = self.root.parent / "outside.html"
        outside.write_text("do not change", encoding="utf-8")
        output.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "outside any Git workspace"):
            studio.write_studio()
        output.unlink()
        os.link(outside, output)
        self.assertEqual(studio.write_studio(), output)
        self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)
        self.assertEqual(outside.read_text(encoding="utf-8"), "do not change")
        self.assertIn("default-src 'none'", output.read_text(encoding="utf-8"))
        (self.root / ".git").touch()
        with self.assertRaisesRegex(ValueError, "outside any Git workspace"):
            studio.write_studio()

"""Keep the public note-gate illustration honest against the real offline gate."""
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

from examples.persona.demo import company_record
from skills.internzero.scripts import lint


ROOT = Path(__file__).resolve().parents[1]


class LandingParser(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.fields = {}
        self.links = []
        self.ids = []
        self.label_targets = []
        self.capture = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        field = attrs.get("id", "")
        if field:
            self.ids.append(field)
        self.label_targets.extend(attrs.get("aria-labelledby", "").split())
        if field in {"before-subject", "before-body", "after-subject", "after-body", "install-command"}:
            self.capture = (tag, field)
            self.fields[field] = ""
        if tag == "a":
            self.links.append(attrs.get("href", ""))

    def handle_endtag(self, tag):
        if self.capture:
            if tag == self.capture[0]:
                self.capture = None
            elif tag == "p":
                self.fields[self.capture[1]] += "\n\n"

    def handle_data(self, data):
        if self.capture:
            self.fields[self.capture[1]] += data


class LandingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = LandingParser((ROOT / "docs/index.html").read_text(encoding="utf-8"))
        persona = ROOT / "examples/persona"
        cls.item = json.loads((persona / "companies.json").read_text(encoding="utf-8"))[0]
        cls.profile = (persona / "profile.md").read_text(encoding="utf-8")

    def record(self, version):
        record = company_record(self.item)
        record["email"].update(subject=self.page.fields[f"{version}-subject"].strip(),
                               body=self.page.fields[f"{version}-body"].strip())
        # The existing live persona notes use this equivalent product detail.
        record["email"]["company_details"][0]["text"] = "On Mica Trace, each retry gets its own group of spans."
        return record

    def test_after_note_is_the_reviewed_persona_note_and_passes_real_gate(self):
        record = self.record("after")
        subject, body = (ROOT / "examples/persona/live/final-1.txt").read_text(encoding="utf-8").split("\n\n", 1)
        self.assertEqual(record["email"]["subject"], subject.removeprefix("Subject: "))
        self.assertEqual(record["email"]["body"], body.strip())
        self.assertEqual(lint.problems(record, self.profile, []), [])
        self.assertLess(len(lint.words(record["email"]["body"])), 90)

    def test_generic_note_fails_for_the_reasons_shown(self):
        problems = lint.problems(self.record("before"), self.profile, [])
        self.assertIn("fake Re: subject", problems)
        self.assertIn("opening needs a sourced company detail", problems)
        self.assertTrue(any(problem.startswith("banned phrasing:") for problem in problems))

    def test_install_and_source_links_are_explicit_and_pages_safe(self):
        self.assertEqual(self.page.fields["install-command"], "npx skills add ibrhmyi/internzero")
        for path in ("", "/tree/main/examples/persona", "/blob/main/docs/never.md", "/blob/main/docs/install.md"):
            self.assertIn("https://github.com/ibrhmyi/internzero" + path, self.page.links)
        # Parent-relative repo files are not published under the docs Pages root.
        self.assertFalse(any(link.startswith("../") for link in self.page.links))

    def test_accessible_labels_reference_existing_unique_ids(self):
        self.assertEqual(len(self.page.ids), len(set(self.page.ids)))
        for target in self.page.label_targets:
            with self.subTest(target=target):
                self.assertIn(target, self.page.ids)


if __name__ == "__main__":
    unittest.main()

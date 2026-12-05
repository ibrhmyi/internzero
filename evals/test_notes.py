import json
import unittest
from pathlib import Path

from scripts import lint


FIXTURES = Path(__file__).with_name("note-fixtures")
SOURCE = "https://example.org/product"


def evaluate(case):
    record = {
        "slug": "orbit", "company": "Orbit", "sources": [SOURCE],
        "email": {
            "subject": case["subject"], "body": case["body"],
            "company_details": [{"text": case["detail"], "url": case.get("source", SOURCE)}],
        },
    }
    others = [{"slug": note["company"].lower(), "company": note["company"],
               "email": {"subject": note["subject"], "body": note["body"]},
               "ready_on": note.get("ready_on")}
              for note in case.get("others", [])]
    return lint.problems(record, case.get("profile", ""), others)


class NoteFixtures(unittest.TestCase):
    def test_twenty_good_notes_pass(self):
        cases = json.loads((FIXTURES / "good.json").read_text())
        self.assertEqual(len(cases), 20)
        self.assertEqual(len({case["body"] for case in cases}), 20)
        for case in cases:
            with self.subTest(subject=case["subject"]):
                self.assertEqual(evaluate(case), [])

    def test_twenty_bad_notes_fail_for_the_expected_reasons(self):
        cases = json.loads((FIXTURES / "bad.json").read_text())
        self.assertEqual(len(cases), 20)
        self.assertEqual(len({case["id"] for case in cases}), 20)
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertEqual(evaluate(case), case["expected"])

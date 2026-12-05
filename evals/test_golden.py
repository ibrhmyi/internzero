import html
import json
import unittest
from unittest.mock import patch

from evals.golden import run
from skills.internzero.scripts import signals


class GoldenEvalTest(unittest.TestCase):
    def test_dataset_has_25_distinct_small_sf_startups_with_explicit_sources(self):
        cases = run.load_cases()
        self.assertEqual(len(cases), 25)
        self.assertEqual(len({case["slug"] for case in cases}), 25)
        self.assertEqual(len({case["domain"] for case in cases}), 25)
        for case in cases:
            self.assertEqual(case["location"], "San Francisco")
            self.assertIn(case["team_size"], range(1, 25))
            self.assertEqual(case["yc_url"], f"https://www.ycombinator.com/companies/{case['slug']}")
            self.assertTrue(signals.public_url(case["expected"]["email_source"]))

    def test_live_runner_uses_yc_extraction_and_rechecks_publication(self):
        yc = "https://www.ycombinator.com/companies/orbit"
        website = "https://orbit.example.org"
        email = "riley@orbit.example.org"
        props = {"company": {"location": "San Francisco", "team_size": 4, "founders": [
            {"full_name": "Casey Test", "title": "Founder"},
            {"full_name": "Ríley Test", "title": "Founder/CTO"},
        ]}}
        requested = []

        def fetch(url, **kwargs):
            requested.append(url)
            if url == yc + "/jobs":
                return '<div data-page="' + html.escape(json.dumps({"props": props}), quote=True) + '"></div>'
            if url == website:
                return "Support: support@orbit.example.org"
            if url == yc:
                return "Reach Ríley at <a href='mailto:" + email + "'>this address</a>."
            if url == "https://dns.google/resolve?name=orbit.example.org&type=MX":
                return '{"Status":0,"Answer":[{"type":15,"data":"10 mx.orbit.example.org."}]}'
            self.fail(f"unexpected fetch: {url}")

        with patch.object(signals, "get", side_effect=fetch):
            summary = run.evaluate([{"slug": "orbit", "domain": "orbit.example.org",
                                     "expected": {"name": "Ríley Test", "email": email}}])
        self.assertEqual(requested, [yc + "/jobs", website, yc, yc,
                                    "https://dns.google/resolve?name=orbit.example.org&type=MX"])
        self.assertEqual(summary["right_person_percent"], 100)
        self.assertEqual(summary["published_address_found_percent"], 100)
        self.assertEqual(summary["invented_addresses"], 0)
        self.assertEqual(summary["guesses_labeled_verified"], 0)

    def test_runner_does_not_associate_a_shared_or_ambiguous_address(self):
        founders = [{"name": "Riley Test"}, {"name": "Riley Dev"}]
        for email in ("riley@orbit.example.org", "founders@orbit.example.org", "test@elsewhere.example.org"):
            with self.subTest(email=email):
                self.assertIsNone(run.matching_founder(email, founders, "orbit.example.org"))

    def test_scoring_counts_an_unsupported_verified_guess_as_both_errors(self):
        expected = {"name": "Riley Test", "email": "riley@orbit.example.org"}
        url = "https://orbit.example.org/about"
        actual = {"name": expected["name"], "email": "guess@orbit.example.org", "email_confidence": "guess",
                  "deliverability": "verified", "deliverability_source": url}
        self.assertEqual(run.score(expected, actual, {url: [expected["email"]]}), {
            "right_person": True,
            "published_address_found": False,
            "invented_address": True,
            "guess_labeled_verified": True,
        })

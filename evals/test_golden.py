import html
import io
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

    def test_synthetic_cohorts_are_disjoint_and_each_cover_all_larger_size_bands(self):
        live = run.load_cases()
        slugs = {case["slug"] for case in live}
        domains = {case["domain"] for case in live}
        names = {case["expected"]["name"] for case in live}
        for cohort in ("larger-teams", "held-out"):
            with self.subTest(cohort=cohort):
                cases = run.load_cases(cohort)
                sizes = [case["team_size"] for case in cases]
                self.assertTrue(all(size >= 50 for size in sizes))
                self.assertTrue(any(50 <= size < 200 for size in sizes))
                self.assertTrue(any(200 <= size < 1000 for size in sizes))
                self.assertTrue(any(size >= 1000 for size in sizes))
                self.assertTrue(any(case["expected"]["name"] is None for case in cases))
                for case in cases:
                    self.assertNotIn("San Francisco", case["location"])
                    self.assertRegex(case["domain"], r"\.example\.(com|net|org)$")
                    self.assertNotIn(case["slug"], slugs)
                    self.assertNotIn(case["domain"], domains)
                    slugs.add(case["slug"])
                    domains.add(case["domain"])
                    for candidate in case["candidates"]:
                        self.assertNotIn(candidate["name"], names)
                        names.add(candidate["name"])

    def test_offline_runner_scores_both_cohorts_without_live_lookup(self):
        for cohort in ("larger-teams", "held-out"):
            with self.subTest(cohort=cohort), patch("sys.argv", ["run", "--cohort", cohort]), \
                    patch("sys.stdout", new_callable=io.StringIO) as stdout, \
                    patch.object(run, "find_contact") as live_lookup:
                run.main()
                live_lookup.assert_not_called()
                summary = json.loads(stdout.getvalue())
                cases = run.load_cases(cohort)
                self.assertEqual(summary["total"], len(cases))
                self.assertEqual(summary["right_recipient_percent"], 100)
                self.assertEqual([row["selected"] for row in summary["cases"]],
                                 [case["expected"]["name"] for case in cases])

    def test_offline_selection_switches_from_founder_to_team_lead_at_25(self):
        candidates = [
            {"name": "Riley Test", "title": "Founder", "team": "Engineering"},
            {"name": "Casey Test", "title": "Engineering Lead", "team": "Search"},
        ]
        self.assertEqual(run.select_recipient(24, "Search", candidates), "Riley Test")
        self.assertEqual(run.select_recipient(25, "Search", candidates), "Casey Test")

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

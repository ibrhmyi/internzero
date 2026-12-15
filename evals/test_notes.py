import json
import unittest
from pathlib import Path

from examples.persona.demo import company_record
from skills.internzero.scripts import build, lint


FIXTURES = Path(__file__).with_name("note-fixtures")
SOURCE = "https://example.org/product"


def evaluate(case):
    record = {
        "slug": "orbit", "company": "Orbit", "sources": [SOURCE],
        "ready_on": case.get("ready_on"),
        "email": {
            "subject": case["subject"], "body": case["body"],
            "company_details": [{"text": case["detail"], "url": case.get("source", SOURCE)}],
        },
    }
    record["email"].update(case.get("proof", {}))
    others = []
    for note in case.get("others", []):
        email = {"subject": note["subject"], "body": note["body"]}
        status = note.get("status", "ready")
        verdict = note.get("verdict", "yes" if status == "ready" else None)
        if verdict:
            email["founder_review"] = build.review_record(email, verdict)
        others.append({"slug": note["company"].lower(), "company": note["company"], "email": email,
                       "status": status, "ready_on": note.get("ready_on"), "sent_on": note.get("sent_on"),
                       "ledger_events": note.get("ledger_events", []),
                       "_modified": note.get("_modified", 0)})
    return lint.problems(record, case.get("profile", ""), others)


def intervening_notes():
    return [
        {"company": "Cedar", "subject": "Keyboard focus", "ready_on": "2026-08-02",
         "body": "Cedar highlights invalid fields. Can we talk for 15 minutes this week?"},
        {"company": "Flint", "subject": "Worker leases", "ready_on": "2026-08-03",
         "body": "Flint assigns leases by queue. Are you free for a 15-minute chat this week?"},
    ]


class NoteFixtures(unittest.TestCase):
    def test_shipped_profile_backs_all_reviewed_persona_notes(self):
        persona = FIXTURES.parent.parent / "examples/persona"
        profile = (persona / "profile.md").read_text(encoding="utf-8")
        items = json.loads((persona / "companies.json").read_text(encoding="utf-8"))
        records = []
        for number, item in enumerate(items, 1):
            record = company_record(item)
            record["ready_on"] = f"2026-08-0{number}"
            subject, body = (persona / f"live/final-{number}.txt").read_text(encoding="utf-8").split("\n\n", 1)
            record["email"].update(subject=subject.removeprefix("Subject: "), body=body)
            record["email"]["company_details"][0]["text"] = body.split("\n\n", 1)[0]
            records.append(record)
        for record in records:
            with self.subTest(company=record["company"]):
                self.assertEqual(lint.problems(record, profile, records), [])

    def test_similarity_does_not_join_words_across_the_skipped_intro(self):
        intro = "I'm a CS student looking for a summer internship."
        left = "one two three four five six"
        right = "seven eight nine ten eleven"
        with_intro = {"company": "Orbit", "email": {"subject": "Broken query",
                      "body": f"Orbit shows {left}. {intro} {right}."}}
        without_intro = {"company": "Quill", "email": {"subject": "Log retry",
                         "body": f"Quill logs {left} {right}."}}
        self.assertTrue(lint.unique_note(with_intro, [without_intro], {lint.normalized(intro)}))

    def test_reused_profile_intro_does_not_hide_other_shared_text(self):
        intro = "I'm a CS student at Example University, graduating in May 2028 and looking for a summer internship."
        detail = "Orbit saves failing queries as fixtures."
        prior_detail = "Quill lists retry attempts by job."
        idea = "I could write a local replay fixture to make it easier to spot missing query results."
        ask = "Could we talk for 15 minutes this week?"
        prior = {"company": "Quill", "subject": "Job retries",
                 "ready_on": "2026-08-01",
                 "body": f"{prior_detail}\n{intro}\nOne idea is to sample retry logs.\nCan we chat for 15 minutes this week?"}
        case = {"detail": detail, "subject": "Query fixtures", "body": f"{detail}\n{intro}\n{idea}\n{ask}",
                "profile": f"- {intro}", "others": [prior, *intervening_notes()]}
        self.assertEqual(evaluate(case), [])
        prior["body"] = f"{prior_detail}\n{intro}\n{idea}\nCan we chat for 15 minutes this week?"
        self.assertEqual(evaluate(case), ["note too similar to another note"])

    def test_reused_profile_proof_statement_still_counts_as_overlap(self):
        intro = "I'm a CS student looking for a summer internship."
        proof = "I maintain a local parser fixture that maps every invalid input to its expected diagnostic."
        detail = "Orbit saves failing queries as fixtures."
        case = {"detail": detail, "subject": "Query fixtures",
                "body": f"{detail}\n{intro}\n{proof}\nCould we talk for 15 minutes this week?",
                "profile": f"- {intro}\n- {proof}"}
        self.assertEqual(evaluate(case), [])
        prior = {"company": "Quill", "subject": "Job retries", "ready_on": "2026-08-01",
                 "body": f"Quill lists retries by job.\n{intro}\n{proof}\nCan we chat for 15 minutes this week?"}
        self.assertEqual(evaluate({**case, "others": [prior, *intervening_notes()]}),
                         ["note too similar to another note"])

    def test_reused_profile_sentence_about_internal_tools_is_not_exempt(self):
        proof = "I maintain internal tooling that maps every invalid input to its expected diagnostic."
        detail = "Orbit saves failing queries as fixtures."
        case = {"detail": detail, "subject": "Query fixtures",
                "body": f"{detail}\n{proof}\nCould we talk for 15 minutes this week?",
                "profile": f"- {proof}"}
        self.assertEqual(evaluate(case), [])
        prior = {"company": "Quill", "subject": "Job retries",
                 "body": f"Quill lists retries by job.\n{proof}\nCan we chat this week?"}
        self.assertEqual(evaluate({**case, "others": [prior]}), ["note too similar to another note"])

    def test_reused_profile_intro_can_say_hoping_to_land_an_internship(self):
        intro = "I'm a third-year CS student hoping to land a summer internship."
        detail = "Orbit saves failing queries as fixtures."
        case = {"detail": detail, "subject": "Query fixtures",
                "body": f"{detail}\n{intro}\nCould we talk for 15 minutes this week?",
                "profile": f"- {intro}",
                "others": [{"company": "Quill", "subject": "Job retries", "ready_on": "2026-08-01",
                            "body": f"Quill lists retries by job.\n{intro}\nCan we chat this week?"},
                           *intervening_notes()]}
        self.assertEqual(evaluate(case), [])

    def test_confirmed_intro_cannot_repeat_in_three_consecutive_notes(self):
        intro = "I'm a CS student looking for a summer internship."
        alternate = "I study CS and hope to intern this summer."
        detail = "Orbit saves failing queries as fixtures."
        prior = {"company": "Quill", "subject": "Job retries", "ready_on": "2026-08-01",
                 "body": f"Hi Riley,\n\nQuill lists retries by job.\n{intro}\nCan we chat this week?"}
        case = {"detail": detail, "subject": "Query fixtures",
                "body": f"{detail}\n{intro}\nCould we talk for 15 minutes this week?",
                "profile": f"- {intro}\n- {alternate}"}
        for newer in ([], intervening_notes()[:1]):
            with self.subTest(intervening=len(newer)):
                self.assertEqual(evaluate({**case, "others": [prior, *newer]}),
                                 ["note too similar to another note"])
        rotated = {**case, "body": case["body"].replace(intro, alternate), "others": [prior]}
        self.assertEqual(evaluate(rotated), [])
        self.assertEqual(evaluate({**case, "others": [prior, *intervening_notes()]}), [])

    def test_intro_rotation_ignores_unready_or_rejected_drafts(self):
        intro = "I'm a CS student looking for a summer internship."
        detail = "Orbit saves failing queries as fixtures."
        case = {"detail": detail, "subject": "Query fixtures", "profile": f"- {intro}",
                "body": f"{detail}\n{intro}\nCould we talk for 15 minutes this week?"}
        prior = {"company": "Quill", "subject": "Job retries", "ready_on": "2026-08-01",
                 "body": f"Quill lists retries by job.\n{intro}\nCan we chat this week?"}
        for status, verdict in (("research", None), ("rewrite", "no"), ("rewrite", "leaning no"),
                                ("sent", None), ("research", "yes")):
            with self.subTest(status=status, verdict=verdict):
                other = dict(prior, status=status, verdict=verdict)
                if status == "sent":
                    other["sent_on"] = "2026-08-01"
                expected = ["note too similar to another note"] if status == "sent" else []
                self.assertEqual(evaluate({**case, "others": [other]}), expected)
        for sent_record in ({"sent_on": "2026-08-01"},
                            {"ledger_events": [{"kind": "SENT", "date": "2026-08-01"}]}):
            with self.subTest(sent_record=sent_record):
                replied = dict(prior, status="replied", ready_on=None, _modified=1_900_000_000_000_000_000,
                               **sent_record)
                self.assertEqual(evaluate({**case, "ready_on": "2026-08-02", "others": [replied]}),
                                 ["note too similar to another note"])
        intervening = [dict(note, status="rewrite", verdict="no") for note in intervening_notes()]
        self.assertEqual(evaluate({**case, "others": [prior, *intervening]}),
                         ["note too similar to another note"])

    def test_student_internship_intro_uses_confirmed_profile_wording(self):
        detail = "Orbit's CLI saves failing queries as fixtures."
        intro = "I'm a CS student at Example University, graduating in May 2028 and looking for a summer internship."
        body = f"{detail}\n{intro}\nI could add a replay fixture so users can isolate parse failures.\nCould we talk for 15 minutes this week?"
        case = {"detail": detail, "subject": "A replay for parse failures", "body": body}
        self.assertEqual(evaluate({**case, "profile": f"- {intro}"}), [])
        self.assertEqual(evaluate(case), ["claim without company or profile evidence"])

    def test_proposed_wording_backs_no_claim_until_the_student_confirms_it(self):
        detail = "Orbit's CLI saves failing queries as fixtures."
        intro = "I'm a CS student at Example University, graduating in May 2028 and looking for a summer internship."
        body = f"{detail}\n{intro}\nI could add a replay fixture so users can isolate parse failures.\nCould we talk for 15 minutes this week?"
        case = {"detail": detail, "subject": "A replay for parse failures", "body": body}
        proposed = f"# Profile\n- Graduates in May 2028.\n\n## Proposed introductions\n- {intro}\n\n## Proof bank\n- none yet"
        self.assertEqual(evaluate({**case, "profile": proposed}), ["claim without company or profile evidence"])
        confirmed = proposed.replace("## Proposed introductions", "## Confirmed internship introductions")
        self.assertEqual(evaluate({**case, "profile": confirmed}), [])

    def test_replacing_confirmed_intro_invalidates_drafts_with_old_details(self):
        detail = "Orbit saves failing queries as fixtures."
        old_intro = "I'm graduating in May 2028 and looking for a summer internship."
        new_intro = "I'm graduating in May 2029 and looking for a fall internship."
        case = {"detail": detail, "subject": "Query fixtures",
                "body": f"{detail}\n{old_intro}\nCould we talk for 15 minutes this week?"}
        self.assertEqual(evaluate({**case, "profile": f"- {old_intro}"}), [])
        self.assertEqual(evaluate({**case, "profile": f"- {new_intro}"}),
                         ["claim without company or profile evidence"])
        self.assertEqual(evaluate({**case, "profile": f"- {new_intro}",
                                   "body": case["body"].replace(old_intro, new_intro)}), [])

    def test_abbreviated_school_name_stays_in_the_profile_intro(self):
        intro = "I'm at St. John's University, graduating in May 2028 and looking for a summer internship."
        detail = "Orbit saves failing queries as fixtures."
        ask = "Could we talk for 15 minutes this week?"
        case = {"detail": detail, "subject": "Query fixtures", "body": f"{detail} {intro} {ask}",
                "profile": f"- {intro}"}
        self.assertEqual(evaluate(case), [])
        for abbreviation in ("St.", "Dr.", "Mr.", "Ms.", "Mrs.", "Jr.", "Sr.", "U.S.", "Inc.", "vs.", "e.g.", "i.e."):
            with self.subTest(abbreviation=abbreviation):
                sentence = f"An example contains {abbreviation} two words."
                self.assertEqual(lint.units(f"{sentence} {ask}"), [sentence, ask])

    def test_opener_ending_in_inc_keeps_the_following_intro_separate(self):
        detail = "Orbit lists its fixtures under Orbit Labs Inc."
        intro = "I'm a CS student looking for a summer internship."
        ask = "Could we talk for 15 minutes this week?"
        case = {"detail": detail, "subject": "Query fixtures", "body": f"{detail} {intro} {ask}",
                "profile": f"- {intro}"}
        self.assertEqual(evaluate(case), [])
        for abbreviation in ("Inc.", "Jr.", "Sr.", "U.S."):
            with self.subTest(abbreviation=abbreviation):
                self.assertEqual(lint.units(f"About {abbreviation} Next sentence."),
                                 [f"About {abbreviation}", "Next sentence."])
                self.assertEqual(lint.units(f"About {abbreviation} 42 examples."),
                                 [f"About {abbreviation} 42 examples."])

    def test_newer_notes_do_not_make_an_existing_ready_note_fail_similarity(self):
        phrase = "I could add a tiny example that recreates the timeout and checks the failure message."
        older = {"company": "Orbit", "ready_on": "2026-01-01",
                 "email": {"subject": "Query fixtures", "body": f"Orbit exports query fixtures. {phrase}"}}
        newer = {"company": "Quill", "ready_on": "2026-01-02",
                 "email": {"subject": "Query fixtures", "body": f"Quill tracks failures. {phrase}"}}
        for candidate in (older, dict(older, ready_on=None, _modified=1_767_225_600_000_000_000)):
            self.assertTrue(lint.unique_note(candidate, [newer]))
            self.assertFalse(lint.unique_note(newer, [candidate]))
            self.assertFalse(lint.unique_note(lint.ready_candidate(candidate), [newer]))

    def test_recent_undated_note_is_compared_ahead_of_old_dated_notes(self):
        detail = "Orbit's CLI saves failing queries as fixtures."
        case = {"detail": detail, "subject": "Shared query fixtures",
                "body": f"{detail} Could we talk for 15 minutes this week?",
                "others": [
                    {"company": "Reed", "subject": "Manual", "body": "Reed tracks parse errors.", "ready_on": "2025-01-01"},
                    {"company": "Pine", "subject": "Parser", "body": "Pine catches overflow.", "ready_on": "2025-01-02"},
                    {"company": "Flint", "subject": "Timing", "body": "Flint measures startup.", "ready_on": "2025-01-03"},
                    {"company": "Quill", "subject": "Shared query fixtures", "body": "Quill logs parse boundaries.",
                     "_modified": 1_800_000_000_000_000_000},
                ]}
        self.assertEqual(evaluate(case), ["note too similar to another note"])
        case["others"][-1]["_modified"] = 0
        self.assertEqual(evaluate(case), [])

    def test_twenty_good_notes_pass(self):
        cases = json.loads((FIXTURES / "good.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 20)
        self.assertEqual(len({case["body"] for case in cases}), 20)
        for case in cases:
            with self.subTest(subject=case["subject"]):
                self.assertEqual(evaluate(case), [])

    def test_first_person_assertions_in_subject_or_idea_need_profile_evidence(self):
        detail = "Orbit's CLI saves failing queries as fixtures."
        ask = "Could we talk for 15 minutes this week?"
        for verb in ("maintain", "run", "wrote", "created", "shipped", "lead"):
            claim = f"I {verb} a parser"
            idea = f"I could add an example because {claim}."
            subject_case = {"detail": detail, "subject": claim, "body": f"{detail} {ask}"}
            idea_case = {"detail": detail, "subject": "Query fixtures", "body": f"{detail} {idea} {ask}"}
            for case, fact in ((subject_case, claim), (idea_case, idea)):
                with self.subTest(verb=verb, subject=case["subject"]):
                    self.assertEqual(evaluate(case), ["claim without company or profile evidence"])
                    backed = {**case, "profile": f"- {fact}"}
                    if verb in ("wrote", "created", "shipped"):
                        url = "https://example.org/parser"
                        backed.update(body=f"{case['body']}\n{url}", proof={"proof_rung": 2, "artifact_url": url,
                                      "artifact_check": {"url": url, "working": True}})
                    self.assertEqual(evaluate(backed), [])

    def test_proposed_ideas_can_use_hypotheticals_but_not_unbacked_actual_claims(self):
        detail = "Orbit's CLI saves failing queries as fixtures."
        ask = "Could we talk for 15 minutes this week?"
        for idea in ("I could draft an example if I run into another timeout.",
                     "If I run into a timeout, I would draft a reproduction.",
                     "I'd build a short replay demo if I run into the same error."):
            with self.subTest(idea=idea):
                self.assertEqual(evaluate({"detail": detail, "subject": "Query fixtures",
                                           "body": f"{detail} {idea} {ask}"}), [])
        for claimed in ("If I run into a timeout, I could add a fixture because I maintain a parser.",
                        "I could add a fixture if the parser I built supports your syntax.",
                        "I'd built a parser for this format.", "I'd already built a parser for this format.",
                        "I could verify the format if I run into issues with the parser I built."):
            with self.subTest(claimed=claimed):
                self.assertEqual(evaluate({"detail": detail, "subject": "Query fixtures",
                                           "body": f"{detail} {claimed} {ask}"}),
                                 ["claim without company or profile evidence"])

    def test_twenty_bad_notes_fail_for_the_expected_reasons(self):
        cases = json.loads((FIXTURES / "bad.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 20)
        self.assertEqual(len({case["id"] for case in cases}), 20)
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertEqual(evaluate(case), case["expected"])

    def test_profile_backed_artifact_claims_still_need_a_checked_link(self):
        case = json.loads((FIXTURES / "bad-artifact.json").read_text(encoding="utf-8"))
        self.assertEqual(evaluate(case), case["expected"])
        for assertion in ("I built", "I just made", "I already shipped", "I wrote",
                          "I had already built", "I'd already built", "I've recently built"):
            with self.subTest(assertion=assertion):
                changed = {**case, **{key: case[key].replace("I recently built", assertion)
                                      for key in ("body", "profile")}}
                self.assertEqual(evaluate(changed), case["expected"])

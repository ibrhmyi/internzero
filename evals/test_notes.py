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
    for key in ("hq", "contacts", "eu_recipient"):
        if key in case:
            record[key] = case[key]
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


class GateLoopholes(unittest.TestCase):
    """Notes that once slipped through the gate, and product notes that must keep passing."""

    DETAIL = "Orbit's CLI saves failing queries as fixtures."
    ASK = "Could we talk for 15 minutes this week?"

    def note(self, middle, *, detail=None, subject="Query fixtures", tail="", **extra):
        detail = detail or self.DETAIL
        return evaluate({"subject": subject, "detail": detail,
                         "body": f"{detail} {middle}\n\n{self.ASK}{tail}".replace("  ", " "), **extra})

    def test_ideas_cannot_carry_unsourced_figures_criticism_or_self_praise(self):
        claim = ["claim without company or profile evidence"]
        for idea in ("I could fix the crash that hits 40% of your users at checkout.",
                     "I could cut your bill by $2k a month.",
                     "I could make the CLI 3x faster.",
                     "I could fix your broken onboarding.",
                     "I could clean up the confusing setup guide.",
                     "I'd be a strong addition to the team.",
                     "I would bring a lot of energy to this."):
            with self.subTest(idea=idea):
                self.assertEqual(self.note(idea), claim)

    def test_funding_and_congratulation_openers_fail_without_the_word_congrats(self):
        cases = {
            "You just raised a $4M seed round led by Example Ventures.": ["funding opener"],
            "Orbit closed a funding round last week.": ["funding opener"],
            "Orbit is fundraising for its next stage.": ["funding opener"],
            "Orbit raised $500k last week.": ["funding opener"],
            "Congrats on the $4M from Example Ventures.": ["funding congratulation opener"],
            "Congratulations on the Orbit launch.": ["congratulation opener"],
        }
        for opener, expected in cases.items():
            with self.subTest(opener=opener):
                self.assertEqual(self.note("I could add a replay example.", detail=opener), expected)

    def test_forwarded_thread_subjects_are_fake(self):
        for subject in ("Fwd: Query fixtures", "FW: Query fixtures", "Re[2]: Query fixtures",
                        "Re(2): Query fixtures", "AW: Query fixtures"):
            with self.subTest(subject=subject):
                self.assertEqual(self.note("I could add a replay example.", subject=subject),
                                 ["fake reply or forward subject"])

    def test_extended_stock_phrases_are_banned(self):
        for phrase in ("I wanted to reach out", "hope this email finds you", "hope you're doing well",
                       "I'm a fast learner", "a great fit", "I know you're busy", "I would love to connect"):
            with self.subTest(phrase=phrase):
                errors = self.note(f"I could add a replay example, {phrase}.")
                self.assertTrue(errors and errors[0].startswith("banned phrasing: "), errors)

    def test_an_imperative_request_counts_as_a_second_ask(self):
        for extra in (" Also send me the repo.", " Please share a fixture.", " Feel free to forward this."):
            with self.subTest(extra=extra):
                self.assertEqual(self.note("I could add a replay example.", tail=extra),
                                 ["note needs exactly one ask"])

    def test_ordinary_product_details_and_ideas_still_pass(self):
        cases = (
            ("Orbit raises a clear error when a query times out.", "I could add a timeout example."),
            ("Orbit cuts the round trip to the database.", "I could add a latency sample."),
            ("Orbit costs $20 per seat for small teams.", "I could write a pricing calculator."),
            ("Orbit gives investors a dashboard of portfolio metrics.", "I could add a sample portfolio."),
            (self.DETAIL, "I could write a 20-line script that replays a fixture."),
            (self.DETAIL, "I'd sketch a dashboard for fixture runs."),
            (self.DETAIL, "I could build a seed script for the demo database."),
        )
        for detail, idea in cases:
            with self.subTest(detail=detail, idea=idea):
                self.assertEqual(self.note(idea, detail=detail), [])

    def test_eu_recipient_requires_address_source_line(self):
        error = "EU recipient needs one line on where the address came from"
        for extra in ({"hq": "Berlin, Germany"}, {"hq": "Oslo, Norway"}, {"hq": "München, Deutschland"},
                      {"hq": "Milan, MI, IT"},
                      {"hq": "San Francisco", "contacts": [{"location": "Paris, France"}]},
                      {"hq": "San Francisco", "eu_recipient": True}):
            with self.subTest(extra=extra):
                self.assertEqual(self.note("I could add a replay example.", **extra), [error])
                self.assertEqual(
                    self.note("I could add a replay example. I found your address on the Orbit about page.", **extra),
                    [],
                )
        for disclosure in ("I found your email on the Orbit team page.",
                           "I inferred your address from Orbit's published email format.",
                           "I guessed your address from Orbit's domain."):
            with self.subTest(disclosure=disclosure):
                self.assertEqual(
                    self.note(f"I could add a replay example. {disclosure}", hq="Berlin, Germany"),
                    [],
                )
        for non_eu in ({"hq": "Dublin, California, USA"}, {"hq": "Paris, TX"}, {"hq": "Wilmington, DE, USA"},
                       {"hq": "Paris, France", "eu_recipient": False}):
            with self.subTest(non_eu=non_eu):
                self.assertEqual(self.note("I could add a replay example.", **non_eu), [])

    def test_eu_source_line_cannot_hide_student_claims_or_trigger_similarity(self):
        for smuggled in ("I found your address on your team page after I built a parser.",
                         "I found your address on the team page, and your CLI loses 40% of queries.",
                         "I found your address on the team page and your CLI is 3x slower."):
            with self.subTest(smuggled=smuggled):
                self.assertEqual(
                    self.note(f"I could add a replay example. {smuggled}", hq="Berlin, Germany"),
                    ["claim without company or profile evidence",
                     "EU recipient needs one line on where the address came from"],
                )
        source_line = "I found your email address on the company's public team page."
        prior = {"company": "Quill", "subject": "Job retries", "ready_on": "2026-08-01",
                 "body": f"Quill lists retries by job. {source_line} Can we chat for 15 minutes this week?"}
        self.assertEqual(
            self.note(f"I could add a replay example. {source_line}", hq="Berlin, Germany", others=[prior]),
            [],
        )

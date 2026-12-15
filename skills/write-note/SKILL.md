---
name: write-note
description: Use to "write a founder note", "draft outreach" or "draft a follow-up" after recipient and company research.
---

# write-note

If the sibling `internzero` skill's `scripts/` directory can't be found, stop and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. Do not improvise without the scripts.

Run Python commands from the sibling `internzero` skill directory in the same installation.

Use the local `profile.md`, a confirmed recipient with address provenance, and a sourced product
detail. Keep the company source alongside the draft; don't add extra links to the note.
For a first note, open with the product or work, not the funding round or job signal. Then
add one short line in the student's voice saying who they are and that they're looking for
an internship. Use the confirmed school, year or graduation date, and internship availability
from `profile.md`; omit unknown details. Rotate the exact confirmed introductions: choose a variant
not used in either of the two most recent first notes that were sent or are READY with a current
founder approval. If none is available, have the student confirm additional variants together
and save each as a standalone fact for future first notes. Don't paraphrase a confirmed
introduction without the student's approval.
Offer one true proof point or a small idea they could actually build, and say what the
company or its users would get out of it. Don't imply an artifact exists without a working
link and the student's review.

Draft at most 90 words of plain text before the sign-off, with one small ask and at most one
link in the body. Size the ask to the proof: for an idea, whether it's worth building or a
15-minute call this week; for a shipped artifact, whether to keep going; for an issue or PR, a
look at it. Never ask for a job, an internship or a referral; the introduction already says
what the student wants. End with a sign-off, the student's name and, if `profile.md` has one,
their GitHub or portfolio link, each on its own line. That link doesn't count against the
body's one link. For a recipient in the EU or EEA, end the note with one more line, after the
closing, saying where the address came from. Use the exact wording for the first contact's
`deliverability`, with `<source>` replaced by its `deliverability_source` URL:
`I found your address on <source>.` (`verified`),
`I inferred your address from a colleague's address on <source>.` (`likely`) or
`I guessed your address from your domain, <source>.` (`guess`). That line stays outside the
90 words and the body's one link. No tracking, fake thread subjects, funding congratulations or stock AI
phrases. Vary the subject and opener across the workspace. Preserve wording the student
already rewrote unless they ask to change it.

Prepare at most two follow-up drafts, on day 4 and day 10 after the student reports first
contact; each adds something new. Stop after any response, including an automatic or
out-of-office notice, or after an opt-out or bounce. There is no third.

Use only clipboard-ready text, a `mailto:` link, an `.eml` file or a Gmail draft when the host
offers a dedicated draft action and the student explicitly chooses it. Prefer text by default.
Do not grant mailbox access. The student reviews the recipient and text.

**Gate:** Save the draft with status `research` or `rewrite`. In `email`, keep the
`subject`, the `body`, the selected `proof_rung` as an integer (use 1 for the default idea),
and `company_details` entries with the exact draft sentence as
`text` and its supporting `url` (also in the record's `sources`). Confirm the supporting
page actually backs the sentence. Match each student claim to a standalone confirmed fact in
`profile.md`. If a claim needs new wording, add it under `## Proposed` in `profile.md` and ask the
student to confirm it; the gate ignores proposed lines. Never add or change confirmed facts just to
make the draft pass, and never cut what the company would get out of the idea to fit the word limit. Keep ideas separate from claims,
for example, “I could add a local replay fixture.” For the ask, use one standalone question of at most
16 words, such as “Would that be worth building?” A call is always 15 minutes this week. Use `proof` to record a working link before
mentioning an artifact, including in a follow-up. Lint only reads the saved check.
Run `python3 scripts/lint.py <slug>` and fix the
reported issues without inventing evidence. Show the student the draft as soon as it exists, with
the lint result and review verdict, even before it's READY.

**Founder's-eye review:** Start a fresh context with only the subject and note. Ask it to read as
a busy founder and say whether it would answer, what caught its attention, and what felt generic
or unclear. Share that judgment with the student. Record the verdict on the saved text with
`python3 scripts/build.py review <slug> <yes|no|"leaning no">`. If it isn't an unqualified `yes`,
keep the note private, revise it, and ask a fresh
reviewer again. If a fresh context isn't available, leave the draft unchecked; do not claim a
review ran. Ask the student to rewrite the opening line in their own words. Keep their wording
and confirm its source again. Clear the old verdict when revising a reviewed draft, then rerun
lint and obtain a fresh verdict on the final text. Only after the student's rewrite, passing lint,
and a recorded `yes` on the final note, run `python3 scripts/build.py mark <slug> READY`.

Never send, reply or forward a message on the student's behalf. The student presses send.

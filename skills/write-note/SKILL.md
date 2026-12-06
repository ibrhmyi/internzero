---
name: write-note
description: Use to "write a founder note", "draft outreach", "draft a follow-up" or "review my rewrites" after recipient and company research.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/build.py" review *) Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/build.py" mark *) Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/build.py" rewrite *) Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/lint.py" *)
---

# write-note

If the sibling `internzero` skill's `scripts/` directory can't be found, stop and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. Do not improvise without the scripts.

Engine commands live in the sibling `internzero` skill. Below, `python3 scripts/<script>.py` is short for
`python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/<script>.py"`; run that full form from any folder. If
the `internzero` skill is loaded, use the command form it gives instead. Where a host doesn't expand
`${CLAUDE_SKILL_DIR}`, it means the folder containing this SKILL.md.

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

Draft at most 90 words of plain text, with one small ask for a 15-minute call this week and
at most one link. No tracking, fake thread subjects, funding congratulations or stock AI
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
`profile.md`; don't add facts just to make the draft pass. Keep ideas separate from claims,
for example, “I could add a local replay fixture.” An idea can't carry figures about the company,
criticism of its product or praise of the student; lint treats those as claims that need evidence. For the ask, use a standalone question such as
“Could we talk for 15 minutes this week?” Use `proof` to record a working link before
mentioning an artifact, including in a follow-up. Lint only reads the saved check.
Run `python3 scripts/lint.py <slug>` and fix the
reported issues without inventing evidence.

**Founder's-eye review:** Start a fresh context with only the subject and note: in Claude Code, a
subagent (the Agent or Task tool) whose prompt holds just those two; in other hosts, their
equivalent. For several notes, start one reviewer per note, in parallel. Ask it to read as
a busy founder and say whether it would answer, what caught its attention, and what felt generic
or unclear. Share that judgment with the student. Record the verdict on the saved text with
`python3 scripts/build.py review <slug> <yes|no|"leaning no">`. If it isn't an unqualified `yes`,
keep the note private, revise it, and ask a fresh
reviewer again. If a fresh context isn't available, leave the draft unchecked; do not claim a
review ran. Ask the student to rewrite the opening line in their own words. Once a draft has a
`yes`, it shows under "Your turn" in the local view, where the student can edit every opener at
once; offer that first. If they write it in chat instead, save it with
`python3 scripts/build.py rewrite <slug> "<their sentence>"`. Either way their wording replaces the
opener and its recorded detail, keeps the source URL, clears the old verdict and returns the note
to draft. Confirm the source still supports their sentence. When the student says "review my
rewrites", take every draft with `email.opener_rewritten` that isn't READY: rerun lint, get a fresh
verdict on the final text, and record it. Only after the student's rewrite, passing lint, and a
recorded `yes` on the final note, run `python3 scripts/build.py mark <slug> READY`.

Never send, reply or forward a message on the student's behalf. The student presses send.

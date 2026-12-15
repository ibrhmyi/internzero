---
name: proof
description: Use to "plan a proof project", "build it tonight", "pick a proof rung" or "review an artifact link" for one company.
---

# proof

If the sibling `internzero` skill's `scripts/` directory can't be found, stop and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. Do not improvise without the scripts.

Run Python commands from the sibling `internzero` skill directory in the same installation.

Read the company's product docs, changelog or official public repo. Pick one specific idea
connected to a sourced detail and to something in the student's local proof bank. Keep it
non-critical, respectful and owned by the student. Don't frame work as fixing a broken product.

- **Rung 1 (default):** An idea the student can try in one evening. Describe it as an idea,
  not something they already built.
- **Rung 2:** A small artifact the student shipped and reviewed. Save this effort for their
  best one to three targets per week.
- **Rung 3:** An existing issue or PR in the company's public repo from the student's work.
  If it doesn't exist, prepare a private draft only; never create or publish it for them.

For rung 1, keep the draft an idea with no artifact link. For rung 2 or 3, save the selected
integer as `email.proof_rung` and the exact URL as `email.artifact_url` in the local company
record. Confirm that the student owns the work and that a rung 3 issue or PR is in the
company's public repository. Run `python3 scripts/proof.py <slug>`. Include the artifact
only if the command records its link as working. Recheck a changed URL; if it does not
work, omit the artifact and use rung 1 instead. A check confirms that the link works,
not who owns the work. Don't present agent-built work as the student's without their review.

## Build it tonight

A working thing gets answers that an idea doesn't. Offer this when the founder's-eye review
says the idea needs to exist, or for the student's best targets, at most three a week. The
student chooses; rung 1 is fine on other days. A build uses far more of their AI plan than a
note, so keep it to one evening and stop when the time is up.

1. Agree on one line with the student: what it does with something the company made public
   (their open repo, API, SDK or docs), and the one number it will measure. Size it to one to
   three hours: a benchmark, a small reproduction, a tiny integration or a good-first-issue fix.
2. Run `python3 scripts/proof.py <slug> --start "<one-line plan>"`. It records the plan, makes
   a folder outside `~/.internzero` (by default `~/internzero-proofs/<slug>`; pass
   `--dir <folder>` for another) and refuses a fourth build in seven days. Then
   `python3 scripts/build.py` refreshes `today.md`, which lists the build until its link checks
   out, so the student can pick it up later.
3. Build it together in that folder. Keep it small, explain each step, and let the student
   write or change parts. The student runs it on their own machine and reads every file before
   it goes in a note. Take the number from their run; never estimate or invent one. If it
   doesn't work by the end of the evening, say so and keep the note at rung 1.
4. Help write a short README: what it does, how to run it, the number and how it was measured.
   Suggest one line on how it was made, such as "Built with an AI pair programmer; I reviewed
   and ran every step." The student decides.
5. The student creates the public repository and pushes it. Give them the commands; never
   create, publish or push it for them.
6. Propose the note's sentence about it under `## Proposed` in `profile.md`: what they built
   and the number, in their words. After they confirm it, save rung 2 and the link, run
   `python3 scripts/proof.py <slug>`, and hand the draft to `write-note`.

For an artifact in a follow-up, save the same fields under `followup_proof["1"]` or
`followup_proof["2"]` and run the same command with `--followup 1` or `--followup 2`.

Never send, reply or forward a message on the student's behalf. The student presses send.

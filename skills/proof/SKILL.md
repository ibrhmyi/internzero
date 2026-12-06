---
name: proof
description: Use to "plan a proof project", "pick a proof rung" or "review an artifact link" for one company.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/proof.py" *)
---

# proof

If the sibling `internzero` skill's `scripts/` directory can't be found, stop and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. Do not improvise without the scripts.

Engine commands live in the sibling `internzero` skill. Below, `python3 scripts/<script>.py` is short for
`python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/<script>.py"`; run that full form from any folder. If
the `internzero` skill is loaded, use the command form it gives instead. Where a host doesn't expand
`${CLAUDE_SKILL_DIR}`, it means the folder containing this SKILL.md.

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

For an artifact in a follow-up, save the same fields under `followup_proof["1"]` or
`followup_proof["2"]` and run the same command with `--followup 1` or `--followup 2`.

Never send, reply or forward a message on the student's behalf. The student presses send.

---
name: warm-paths
description: Use to "check a warm path", "read Connections.csv" or "draft a warm intro blurb" for a selected startup.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/connections.py" *)
---

# warm-paths

If the sibling `internzero` skill's `scripts/` directory can't be found, stop and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. Do not improvise without the scripts.

Engine commands live in the sibling `internzero` skill. Below, `python3 scripts/<script>.py` is short for
`python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/<script>.py"`; run that full form from any folder. If
the `internzero` skill is loaded, use the command form it gives instead. Where a host doesn't expand
`${CLAUDE_SKILL_DIR}`, it means the folder containing this SKILL.md.

Ask, "Who do you know there?" Use only the student's own LinkedIn export that they give you
locally. Never log in, fetch a profile, or request the export on their behalf.

Ask the student to place their export at `~/.internzero/Connections.csv`. Run
`python3 scripts/connections.py <slug>` to compare the saved contacts by name; pass any other
sourced founder or team names as additional quoted arguments. The script accepts the full
and short CSV formats and never opens profile URLs. The shorter format has no company or title;
don't infer them. Treat every match as a candidate until the student confirms it, especially
when names are common or the company in an older export differs. Keep the export and matches
local; do not retain a copy in a checkout.

If there is a confirmed connection, ask whether the student wants to use it. Prepare a two-line
blurb the connection could share: one line introducing the student and their relevant work, one
line with the specific low-pressure ask. Return exactly two lines of draft text, not a message
for delivery. Use only confirmed profile facts. If there's no
match, say so and hand back to the main skill.

Never send, reply or forward a message on the student's behalf. The student presses send.

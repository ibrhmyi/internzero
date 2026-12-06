---
name: find-startups
description: Use to "find startups with recent signals", "shortlist startup targets" or "rank startup opportunities" for a CS student.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/discover.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/signals.py" *)
---

# find-startups

If the sibling `internzero` skill's `scripts/` directory can't be found, stop and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. Do not improvise without the scripts.

Read the student's local interests and availability and honor `feedback.md` and `do-not-contact.md`;
discovery already drops companies on the do-not-contact list.
Do not target by work authorization.

Engine commands live in the sibling `internzero` skill. Below, `python3 scripts/<script>.py` is short for
`python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/<script>.py"`; run that full form from any folder. If
the `internzero` skill is loaded, use the command form it gives instead. Where a host doesn't expand
`${CLAUDE_SKILL_DIR}`, it means the folder containing this SKILL.md.

Start with `python3 scripts/discover.py --roles`.
It shortlists five by default and caps research at ten.

For a named company, research just that company. Use the yc-oss mirror for discovery, individual YC
company pages, the company's own site and Greenhouse, Lever or Ashby. Use `scripts/signals.py` to
check one company at a time. Confirm a discovered board belongs to the company. Do not bulk crawl
YC, automate LinkedIn, or use data brokers.

Rank a relevant role posted in the last 60 days first, then a dated launch, then a dated funding
round. Treat approximate YC dates as approximate. An engineering role can be a signal without
being an internship; don't pretend a role is open to interns. Attach the date and source URL:
`signal: {type, title, posted, url}` using YYYY-MM-DD. Use the signal to choose who and when, not
to open a note. Return the shortlist with one reason per company or SKIP if the fit or evidence
is weak, and hand off recipient research.

Never send, reply or forward a message on the student's behalf. The student presses send.

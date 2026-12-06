---
name: replies
description: Use to "coach a founder response", "turn a response into a referral" or "classify a pasted response" the student shares.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/build.py" mark *) Bash(python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/build.py" block *)
---

# replies

If the sibling `internzero` skill's `scripts/` directory can't be found, stop and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. Do not improvise without the scripts.

Engine commands live in the sibling `internzero` skill. Below, `python3 scripts/<script>.py` is short for
`python3 "${CLAUDE_SKILL_DIR}/../internzero/scripts/<script>.py"`; run that full form from any folder. If
the `internzero` skill is loaded, use the command form it gives instead. Where a host doesn't expand
`${CLAUDE_SKILL_DIR}`, it means the folder containing this SKILL.md.

Work only from a message the student pastes or reports. Do not open or monitor their mailbox.
Classify before recording anything. Honor opt-outs permanently: run
`python3 scripts/build.py block <sender-address>` (or the company name if they speak for the
company), then `python3 scripts/build.py mark <slug> CLOSE`. For a bounce, use
`founder-email` to invalidate the address before considering another contact.

Classify what the person actually said. For a confirmed human response, pick exactly one
next step and return one plain-text draft. Don't give multiple options or stack asks:

- **Automatic or out of office:** record `python3 scripts/build.py mark <slug> AUTO_REPLIED`.
  This stops follow-ups without counting a human response. Do not mark `REPLIED` or draft a
  response to the notice.
- **Interested and able to help directly:** propose one specific 15-minute slot, including the
  day, date, time and time zone. If the student's availability is missing, ask for it first.
- **Not the right person or open to an intro:** ask, “Would you pass this along to the engineering
  lead?” Include one line of relevant, confirmed student work that can go with the request.
- **No or not now:** thank them and ask, “Who else would you suggest I talk to?” If they
  asked for no further contact, honor the opt-out without a draft.
- **Unclear:** if you cannot tell whether a human wrote it, ask the student before recording it.

Only for a confirmed human response, record it with `python3 scripts/build.py mark <slug> REPLIED`;
this stops follow-ups to that contact and updates local stats. When the sender's address is
known, pass it as the last argument to either outcome mark, for example
`python3 scripts/build.py mark <slug> REPLIED <sender-address>`. Without it, the engine uses
the current contact. Don't guess an address. If a known address doesn't match an earlier
recipient, the response is recorded against the most recent outreach.

Use the student's availability and claims from `profile.md`. A clear opt-out overrides the
other categories. A bounce or automatic notice gets no draft; clarify rather than guess
when a pasted excerpt doesn't give enough context. The draft is for the student's review only.

Never send, reply or forward a message on the student's behalf. The student presses send.

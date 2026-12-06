---
name: replies
description: Use to "coach a founder response", "turn a response into a referral" or "classify a pasted response" the student shares.
---

# replies

Work only from a message the student pastes or reports. Do not open or monitor their mailbox.
Classify before recording anything. Honor opt-outs permanently; for a bounce, use
`founder-email` to invalidate the address before considering another contact.

Classify what the person actually said and offer one next step:

- **Automatic or out of office:** record `python3 scripts/build.py mark <slug> AUTO_REPLIED`.
  This stops follow-ups without counting a human response. Do not mark `REPLIED` or draft a
  response to the notice.
- **Interested:** propose a specific 15-minute time with a time zone and one alternative if useful.
- **Not the right person or open to an intro:** draft an ask for an internal introduction to the
  engineering lead, with a one-line summary that makes the introduction easy.
- **No or not now:** offer a gracious close; when welcome, ask who else might be a better fit.
  If they asked for no further contact, close without drafting anything else.
- **Unclear:** if you cannot tell whether a human wrote it, ask the student before recording it.

Only for a confirmed human response, record it with `python3 scripts/build.py mark <slug> REPLIED`;
this stops follow-ups to that contact and updates local stats. When the sender's address is
known, pass it as the last argument to either outcome mark, for example
`python3 scripts/build.py mark <slug> REPLIED <sender-address>`. Without it, the engine uses
the current contact. Don't guess an address. If a known address doesn't match an earlier
recipient, the response is recorded against the most recent outreach.

Use the student's availability and claims from `profile.md`. Return plain text for their
review, not a delivered message.

Never send, reply or forward a message on the student's behalf. The student presses send.

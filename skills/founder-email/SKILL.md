---
name: founder-email
description: Use to "find the right founder", "verify a founder email" or "check address provenance" for one startup.
---

# founder-email

Find one person who can say yes. Prefer a founder or CTO below about 25 people; above that,
prefer the relevant engineering lead or hiring manager. Record name, title, company-size evidence
and visible source URLs. Return one primary and the next distinct person to try; skip if the
identity is uncertain or on the student's permanent do-not-contact list.

Look at the individual YC company page, its launch and job listings, and its own About, Team,
Contact, blog and docs pages. Use `python3 scripts/signals.py emails <page-url>` on an allowed
public page. If needed, show a plain web search for name and company. A known LinkedIn URL is a
link for the student to open; do not fetch LinkedIn, invent URLs, or use people-search brokers.

Prefer an address the page actually publishes for that person (`verified` after checking), then a
pattern confirmed by a distinct published address (`likely`), then a clearly labeled `guess` only
on a domain with MX. Never invent an address. A guess supplied by the student stays a guess
without independent evidence; do not make up a contact to fill the queue. Skip unknown addresses.
The sole shared inbox exception is a published founders alias at a company under about 20 people.

Store the publishing page in `email_source`, and distinct published pattern evidence as
`known_emails` entries with `name`, `email` and `email_source`. Run
`python3 scripts/verify.py <slug>` and show its confidence and source URL. Use DNS MX only;
do not probe mail servers or use address-checking vendors. For a reported bounce, record it with
`python3 scripts/build.py mark <slug> BOUNCED` and offer the next distinct person. Don't reuse an
`invalid` address. A draft for an EU recipient includes one short line saying where the address
came from.

Never send, reply or forward a message on the student's behalf. The student presses send.

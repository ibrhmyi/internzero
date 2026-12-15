---
name: founder-email
description: Use to "find the right founder", "verify a founder email" or "check address provenance" for one startup.
---

# founder-email

If the sibling `internzero` skill's `scripts/` directory can't be found, stop and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. Do not improvise without the scripts.

Run Python commands from the sibling `internzero` skill directory in the same installation.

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
on a domain with MX. Never write an address yourself. Record each sourced person, with or without
an address, and the company's sourced `team_size`. When nothing usable is published, `verify.py`
fills a labeled address on the company's own domain: a colleague's published pattern (`likely`),
or the first name at a team of ten or fewer (`guess`). Tell the student a guess can bounce. A guess
supplied by the student stays a guess without independent evidence; do not make up a contact to
fill the queue. Skip a person `verify.py` leaves without an address. If the YC page lists the
person's X profile, save it as `x` on the contact; the queue shows it as a link the student opens.
The sole shared inbox exception is a published founders alias at a company under about 20 people.

Store candidates in the company record's `contacts` list. Put the publishing page in
`email_source` for a published address. For a student-supplied unpublished address, set
`email_confidence` to `guess` (or `likely` for a proposed pattern); the address must be on the
company website's domain. Store distinct published pattern evidence in company-level
`known_emails` entries with `name`, `email` and `email_source`. For the published founders
alias, record a sourced integer `team_size` from 1 through 19 and the page that publishes
the same-domain alias.

For example, merge these fields into the local record for `sample`:

```json
{
  "website": "https://example.org",
  "team_size": 12,
  "contacts": [
    {"name": "Riley Test", "email": "riley@example.org", "email_confidence": "guess"},
    {"name": "Founders", "email": "founders@example.org", "email_source": "https://example.org/team"}
  ]
}
```

Run `python3 scripts/verify.py <slug>` with the current company record's slug and show its
confidence and source URL. Use DNS MX only;
do not probe mail servers or use address-checking vendors. For a reported bounce, record it with
`python3 scripts/build.py mark <slug> BOUNCED` and offer the next distinct person. Don't reuse an
`invalid` address.

A note to a recipient in the EU or EEA (from the company's `hq` or the person's own page) ends
with one line saying where the address came from. Word it by the first contact's `deliverability`,
with `<source>` replaced by its `deliverability_source` URL (dropping `https://` is fine):

- `verified`: `I found your address on <source>.`
- `likely`: `I inferred your address from a colleague's address on <source>.`
- `guess`: `I guessed your address from your domain, <source>.`

Put it on its own line as the last line of the note, after the closing. Lint accepts only that
line, once, and prints the expected wording when it differs. It isn't a claim, and it doesn't
count toward the 90 words or the body's one link. Without a checked address and a public source
there is no line to write; run `verify.py` first.

Never send, reply or forward a message on the student's behalf. The student presses send.

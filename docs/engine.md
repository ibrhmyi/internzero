# Local engine

The discovery, signals, verification and pipeline scripts are adapted from the MIT-licensed
[jobhunter-plugin engine](https://github.com/ibrhmyi/jobhunter-plugin/tree/main/plugins/jobhunter/engine).
They use Python 3.9 or newer and no packages. Run the commands below from the installed
`internzero` skill directory, or from `skills/internzero/` in a source checkout.

- `python3 scripts/discover.py --roles` starts with the yc-oss mirror. It shortlists five by
  default, researches at most ten companies sequentially and prioritizes dated, relevant roles
  in the last 60 days. Consider a sourced launch next, then funding. Skip when there's no fit.
- `python3 scripts/signals.py yc <slug>` reads one YC company. Use `detect <careers-url>` and
  `roles <board> <slug>` for Greenhouse, Lever or Ashby. Treat relative YC dates as approximate.
- `python3 scripts/signals.py emails <page-url>` finds addresses published on one public page.
  First look for a founder or CTO at a company under about 25 people; otherwise look for an
  engineering lead or hiring manager. If you need a people lookup, use a plain
  [web search](https://www.google.com/search?q=First+Last+Company), not a LinkedIn search URL.
  Only show LinkedIn links for the student to click; never fetch them.
- `python3 scripts/verify.py [company-slug ...]` checks addresses already in the local company
  records. For a published address, set `email_source` to the page publishing it. Use
  `known_emails` entries with `name`, `email` and `email_source` as pattern evidence. A
  supplied guess needs MX and stays a guess unless a distinct published address confirms
  the pattern. Only a directly published address is verified. Avoid shared inboxes other
  than a published founders alias at a company under 20 people.
- `python3 scripts/build.py --check` validates company records without changing them. It warns
  if a READY note needs a review; the next rebuild returns that note to draft in the pipeline.
  `python3 scripts/build.py` writes `pipeline.csv` and `today.md` locally.
  `mark <slug> BOUNCED` invalidates a bounced primary address and suggests the next contact.
  `mark <slug> SENT` only records what the student already did; nothing is delivered.
- `python3 scripts/lint.py <slug>` checks a draft without changing it, even before founder review.
  After the student's opener rewrite, get a fresh founder's-eye verdict on the final note and
  record it with `python3 scripts/build.py review <slug> <yes|no|"leaning no">`. Only a verdict of
  `yes` matching the saved subject and body allows the note to become READY. Use
  `python3 scripts/build.py mark <slug> READY` rather than editing the status by hand. The same
  gate runs before a ready note enters the queue. If the student reports a send for a ready
  note that now fails lint or was returned to draft by a recheck, the build records the send
  with a warning if the note still fails.
  After updating the student's introduction, graduation date, or availability, run
  `python3 scripts/build.py --recheck-ready` to return failing READY notes to draft and refresh
  the local pipeline and queue.

Keep company JSON files in `~/.internzero/companies/`. The optional `~/.internzero/config.json`
can set `role_keywords`, discovery filters, and a `daily_limit` up to ten. Never make the
workspace a Git repo, copy it into a checkout, or commit or push student data.

Open drafts with the company's product or work, never congratulations on funding. Use claims
from `profile.md` and a sourced company detail. Use plain text, up to 90 words, at most one
working link, and a single ask for a 15-minute call this week. Propose an idea unless the
student has actually shipped and reviewed the work. Use one unwrapped sentence per claim.
Save the opening product detail and any other company claims in `email.company_details`
as `{"text": "...", "url": "..."}` entries; the URL must also appear in `sources`. Put each
confirmed student fact on its own line in `profile.md` (bullets are fine) and use the same
wording in the note. The offline gate checks that evidence is present and matches the text;
the student and agent still check that pages actually support the claims.
For rung 2 or 3, save the link in `email.artifact_url` and run `python3 scripts/proof.py <slug>`
before using it in a note. For a follow-up, put the proof fields under `followup_proof["1"]`
or `followup_proof["2"]` and add `--followup 1` or `--followup 2`. The check uses guarded
public HTTP; lint uses only the stored URL and result. A working link does not establish
who made the artifact or whose repository hosts it.
For similarity it rejects a shared ten-word run anywhere in the saved notes, or a matching
four-word opener or three-word subject pattern (normalizing the company name) in the three preceding notes.
Recency uses the ready timestamp, falling back to the record's modification time for older notes.

## Local view

`python3 scripts/app.py` serves the queue at http://127.0.0.1:8765/ (the next free port if that
one is taken) and opens a browser tab; `--no-open` skips the tab. It listens only on 127.0.0.1,
checks the Host and Origin headers and a per-launch token on every change, and loads nothing
from other sites. A "Next" line names the single most useful action. It shows follow-ups due,
openers waiting for the student's own words ("Your turn"), ready notes with their source and
address confidence, notes waiting for the final check, threads waiting on a response, drafts
with their stage and any checker problems in plain language, what's working by proof and signal,
and the funnel. The buttons call the same code as `build.py mark`, `rewrite`, `block` and `delete`,
with undo for the last recorded action. "Open in Gmail" opens Gmail's own compose window with the
note filled in, and "Mail app" is a plain `mailto:` link; either way the student presses send.
The page polls a file fingerprint and reloads when the workspace changes.

`python3 scripts/build.py rewrite <slug> "<sentence>"` saves the student's opener from chat the same
way: it replaces the opener and its `company_details` text, keeps the source URL, clears the founder
review, sets `email.opener_rewritten` and returns a READY note to draft. Lint runs right away.

## Do-not-contact, deletion and retention

- `~/.internzero/do-not-contact.md` holds one entry per line: an address, a domain (`example.org`
  or `@example.org`, which also covers subdomains), a company name or slug, or a person's name.
  Lines starting with `#` are comments. `python3 scripts/build.py block <entry>` appends one.
  Discovery skips listed companies; a listed company or first contact fails `--check` while the
  record is in research, rewrite or ready; follow-ups stop; a bounce never suggests a listed backup.
- `python3 scripts/build.py delete <slug>` removes one record. `python3 scripts/build.py delete --all --yes`
  removes the whole workspace except the do-not-contact list.
- Every `build.py` run and `mark` first purges records untouched for `retain_days` (default 180,
  minimum 30). A purged record keeps its company, status and ledger events with the person
  replaced by a one-way pseudonym and addresses removed, so the funnel stays the same. Contacts,
  drafts, follow-ups and notes are gone. A `Connections.csv` older than the same limit is deleted.
- A note to an EU recipient must include a line such as “I found your address on the Example team
  page.” A record counts as EU when `hq` or the first contact's `location` names an EU or EEA
  country or city; `eu_recipient: true|false` overrides that guess.

## Local ledger

- `python3 scripts/ledger.py` summarizes all retained records as JSON; use `--card` to print an
  aggregate Markdown funnel with definitions. The script does not upload or write an export.
  Keep the numbers private unless you choose to share them.
- Record student-reported calls that took place, interviews, online assessments or offers with
  `python3 scripts/build.py mark <slug> CALL` (or `INTERVIEW`, `OA`, `OFFER`). These marks require
  a recorded first note. They don't imply that any earlier stage happened. The funnel counts
  distinct companies in each of these stages, including one combined interview/OA per company.
  Save screened companies if they should count; a discovery result alone isn't a screened record.
- The email-rate denominator includes every reported first note and follow-up, even bounced
  mail. One thread can contribute at most one human reply. The person rate deduplicates the
  recorded name within a company; team inboxes and threads with no recorded name are excluded
  from that rate and counted separately. Automatic responses count separately even when a human responds later.
  Time to reply is the median calendar days between first-send and first-human-reply recording;
  report events promptly, since delayed recording can skew it.
- A first note snapshots its signal type, recipient name and `email.proof_rung` (1 by default).
  A follow-up can record its own tag; the ledger groups a thread by the rung of its first note.
  Old records contribute only the outcomes still
  present in their saved state; historical attribution is unlabeled rather than guessed from
  current contact or draft data. A rate or median with no denominator is shown as `null`.

## Warm paths

Put your own export at `~/.internzero/Connections.csv` and run
`python3 scripts/connections.py <slug> ["Additional Team Member" ...]`. Matches are based on
names, including saved contacts; confirm the match before using it. The script reads both CSV
formats locally, does not load any profile URL, and does not copy the export.

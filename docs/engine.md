# Local engine

The discovery, signals, verification and pipeline scripts are adapted from the MIT-licensed
[jobhunter-plugin engine](https://github.com/ibrhmyi/jobhunter-plugin/tree/main/plugins/jobhunter/engine).
They use Python 3.10 or newer and no packages.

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
- `python3 scripts/build.py --check` validates company records.
  `python3 scripts/build.py` writes `pipeline.csv` and `today.md` locally.
  `mark <slug> BOUNCED` invalidates a bounced primary address and suggests the next contact.
  `mark <slug> SENT` only records what the student already did; nothing is delivered.

Keep company JSON files in `~/.internzero/companies/`. The optional `~/.internzero/config.json`
can set `role_keywords`, discovery filters, and a `daily_limit` up to ten. Never make the
workspace a Git repo, copy it into a checkout, or commit or push student data.

Open drafts with the company's product or work, never congratulations on funding. Use claims
from `profile.md` and a sourced company detail. Use plain text, up to 90 words, at most one
working link, and a single ask for a 15-minute call this week. Propose an idea unless the
student has actually shipped and reviewed the work. The full note gate and launch ledger
are separate from this port.

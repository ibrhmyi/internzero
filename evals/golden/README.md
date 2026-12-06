# Golden founder-email eval

`cases.json` contains 25 active San Francisco startups with 1–24 people, checked on
2026-12-05. For each case, the individual YC company page (`yc_url`) is the source for
the location, team size, and named founder or CTO. The expected address was seen on the
linked publishing page (`expected.email_source`), generally in the founder's public YC
launch text or biography. Each company website was also checked. The data is for evaluation,
not an outreach list. Never contact the people in the set.

Run the live eval from the repo root, one batch at a time:

```sh
python3 -m evals.golden.run --batch 1
python3 -m evals.golden.run --batch 2
python3 -m evals.golden.run --batch 3
```

The runner gets only a company slug and domain as inputs to contact selection. It reads
live YC founder metadata via `skills/internzero/scripts/signals.py`, extracts published candidates from the
company homepage or YC profile, and checks the selected candidate with `skills/internzero/scripts/verify.py`.
A same-domain address must match one current founder's name; ambiguous matches are skipped.
An address is never synthesized. The expected person and address are used only for scoring.
The runner does not write to the student workspace, send messages, use LinkedIn, or probe
mail servers. Network accesses are sequential; each batch screens at most ten companies.

Sum the per-batch counts before calculating overall percentages. The denominator for each
percentage is all 25 cases, including fetch failures and skips:

- **Right person:** selected the exact expected founder or CTO, whether or not an address was extracted.
- **Published address found:** returned the exact expected address and verified it against a
  source where the runner observed it.
- **Invented addresses:** returned an address that was not observed on any source the runner read.
- **Guesses labeled verified:** returned a verified result for a guess or without observed publication at the verification source.

This measures the scripted workflow on a handpicked, source-known cohort. It does not
measure an interactive host agent, generalize to all startups, or prove a mailbox receives mail.

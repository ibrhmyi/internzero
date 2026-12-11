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

## Offline recipient selection

Run the two larger-team cohorts separately from the live address eval:

```sh
python3 -m evals.golden.run --cohort larger-teams
python3 -m evals.golden.run --cohort held-out
```

Each cohort uses fictional companies, invented candidate names, and reserved domains.
They cover non-San Francisco locations and have the following case counts:

| Cohort | 50–199 people | 200–999 people | 1,000+ people |
| --- | ---: | ---: | ---: |
| Larger teams | 2 | 1 | 1 |
| Held out | 1 | 2 | 1 |

Use `larger-teams.json` when changing the reference selector; keep `held-out.json`
separate for scoring, not for tuning the selector or supplying examples to it. The
cohorts share no companies or candidates. This is a checked-in regression holdout,
not a blind sample of real companies.

The offline runner gives the reference selector only the headcount, target team,
and candidate names, titles, and team assignments. It scores the selected name
against `expected.name`; `null` is an expected skip. Cases include executives and
wrong-team leads as distractors, a team with no eligible recipient, and an
ambiguous team with two equally eligible leads.

The reference selector checks the size-and-role rule from `founder-email` on
structured inputs. It does not test how a host agent discovers people or
interprets arbitrary job titles. No addresses are collected or verified in these
cohorts, and their scores are not pooled with the live founder-email metrics.

# Claude Code onboarding run — 2026-12-05

**Prompt:** “Here's my resume, find me 5 startups to email”, followed by the fictional student’s
profile. The tester installed the seven skills from the bundled-engine ZIP using `npx skills add`.

**Host:** Claude Code, Opus 5.5 at medium effort, signed in as “Claude API” rather than Pro/Max.
The run used a Devin container with a host allowlist and a Python proxy shim. Discovery was
pre-run to identify sites to allow. No connectors were attached. The first attempt was void
because the shim missed scripts run directly; the results below are from the restart. This
was not a normal laptop or subscription-plan run, and it predates the fixes below.

| Measure | Result |
| --- | --- |
| Timed run | 20:22:14–20:27:47 UTC (5 min 33 s) |
| `/cost` | $1.51 estimated; 2.1k input, 22.1k output, 2.1m cache read, 85.8k cache write |
| Setup questions | 2: proof-bank links and confirmation of the internship intro |
| Opening-line rewrites | 5, supplied in one message |
| Permission prompts | 1, at the first shell command; tester switched to auto mode |
| Result | 5 READY, all passed the note checker at the time; 0 sent |

## Findings

[PR #13](https://github.com/ibrhmyi/internzero/pull/13) addresses three findings from the run:

- `--help` ran scripts and wrote workspace files. It now prints usage and exits.
- Four of five founder reviews said “no” or “leaning no,” yet all five drafts reached READY.
  READY now requires a recorded “yes” that matches the exact subject and body.
- All five drafts reused the same introduction. The skill now rotates confirmed variants;
  lint checks the two preceding first notes that were sent or are READY with a current approval.

Other findings: a backup contact without a published address was labeled `invalid`, which
read like a bounce; a posting with an approximate date just outside the 60-day window was
missed by discovery and found separately by Claude. PR #13 did not change either behavior.
Confirming the intro used the second setup question; the revised onboarding asks for intro
variants together.

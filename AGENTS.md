# internzero: instructions for agents working on this repo

Read this at the start of every session. It is the spec. If anything else (a ticket, a comment, an old file)
disagrees with it, this file wins. Ibrahim (repo owner) can change it; agents can't. The research behind every
decision here is summarized in `docs/research.md`; where this file says "evidence", that's where it comes from.

## What internzero is

**Be intern zero:** the first intern at a startup that never posted the role.

The project was renamed from warmdoor on 2026-12-05. Don't rename it again.

A free, open-source agent skill for CS students (undergrad and grad) who want an internship at a startup that
hasn't posted the role.

- **Install:** one command, `npx skills add ibrhmyi/internzero`. It uses the Agent Skills format, so it works in
  Claude Code, Codex and Cursor, and it runs on the AI plan the student already pays for.
- **Each day** it gives the student a few startups with a dated reason to talk to them now. It names the one
  person there who can say yes, and shows exactly where that person's address came from.
- **The note:** it helps the student write a note of under 90 words, built around something small they
  actually made for that company.
- **The record:** it keeps an honest log of what happened, on the student's machine.
- **The student presses send, always.**

Positioning, one line each:
- *career-ops is for posted roles; internzero is for the founder of the 12-person startup that hasn't posted one.*
- *Gambit writes the pitch. Backdoor sends it for a fee. internzero helps you build the proof and reach the
  right person, free and local, and you press send.*

What's actually new is narrow:
- it's calibrated for students
- it's built around proof the student makes
- every address shows its source
- the results log is honest

Don't dilute those with features other tools already do well.

## Starting point

- **The prototype:** this repo currently holds a hosted Next.js prototype. Move it untouched to the branch
  `archive/saas-prototype`; `main` starts clean.
- **The engine:** port it from https://github.com/ibrhmyi/jobhunter-plugin (MIT, same author). Don't rewrite
  it. The files are:
  - `engine/playbook.md`: the research and writing rules
  - `engine/scripts/discover.py`: the company shortlist, from the yc-oss mirror of the YC directory
  - `signals.py`: open roles on Greenhouse, Lever and Ashby, plus a company's YC page
  - `verify.py`: email checks from MX records, the company's published pattern and an optional Hunter key
  - `build.py`: the pipeline and stats
- **Required changes to the port:**
  1. Remove the run step that does `git add -A`, commits and pushes the workspace. Student data never goes
     to git.
  2. Cut the note length from 90–130 words to at most 90.
  3. Remove the "congrats on the round" funding opener.
  4. Lower the number of company pages fetched per run (jobhunter fetches up to 25).
  5. Use a plain web-search link instead of a LinkedIn people-search link as the fallback.
  6. Keep jobhunter's unsourced "1–6% callbacks" line out of anything public.
- **Scripts:** Python standard library only.

## Rules that never bend

1. **The student presses send.**
   - Never call send, reply or forward tools, even when the host's Gmail connector offers them. Claude's Gmail
     connector can send without asking in Auto mode, so this rule has to live in the skills.
   - Output only Gmail drafts (when the host has a connector), `mailto:` links, clipboard text or `.eml` files.
2. **No automated contact with linkedin.com, ever.** No scraping, browser automation, extensions or data
   vendors. LinkedIn appears only as a link the student clicks and text the student pastes.
3. **No claim without a source.**
   - Company facts carry URLs the student can see.
   - Student facts come only from `profile.md`.
   - "I built" requires a working link.
   - Never invent an email address, a LinkedIn URL, a number or a fact.
4. **Every address shows its source and confidence.**
   - Prefer, in this order: a published address; a pattern confirmed by a published address; a clearly
     labeled guess at a domain whose MX records exist.
   - No SMTP probing.
   - No team inboxes, except a published founders@ at a company under ~20 people.
   - A bounce marks the contact invalid and suggests the next person.
5. **The note:** under 90 words before the sign-off, plain text, no tracking.
   - One small ask, sized to the proof: for an idea, whether it's worth building or a 15-minute call this
     week; for a shipped artifact, whether to keep going; for an issue or PR, a look at it. Never a job,
     internship or referral in the first note.
   - At most one link in the body (the proof). The sign-off may add one link to the student's own GitHub or
     portfolio from `profile.md`.
6. **Signals decide who to write to and when. They never write the first line.** The first line is about the
   product or the work.
7. **Fewer, better.**
   - Default 5 first-time notes a day, ceiling 10.
   - Research at most 10 companies per run.
   - A SKIP is a good outcome.
8. **At most two follow-ups** (day 4 and day 10). Each one adds something new, and they stop at any reply.
9. **Proof is small, real, not critical, and owned by the student.** Frame it as "I tried your product and
   built X", never "your product is broken". Never present agent-built work as something the student did
   without their review.
10. **The student's data stays theirs.**
    - Keep it in `~/.internzero/`, outside any repo; refuse to push it to a remote.
    - No telemetry.
    - Honor a permanent do-not-contact list.
    - Provide a delete command and purge old data automatically.
    - For EU recipients, add a one-line note on where the address came from.
11. **Data sources:**
    - Companies come from the yc-oss mirror, job board APIs and each company's own site.
    - Read one company at a time.
    - No bulk crawling of YC's directory, and no Crunchbase or people-search brokers.
12. **Spend tokens like a student.** Scripts do the fetching, filtering and checking, not the model. Cap each
    run and show a cost estimate.
13. **Public numbers come only from the ledger**, with every term defined.

## Must-have for launch

1. **Install and onboarding.**
   - One-command install; setup by chat from a resume plus one sentence.
   - First draft within minutes, for one company the student names.
   - Warn if `ANTHROPIC_API_KEY` is set, since it would override their subscription.
2. **Student calibration.**
   - Collect graduation date, availability window, a proof bank and a voice sample. Work authorization is
     an optional one-line logistics note, never a filter on which companies to target.
   - Size every ask for an intern, not by job titles.
3. **Daily queue with dated signals.** Rank by a relevant role posted in the last ~60 days, then a launch, then
   a funding round. Default 5 a day, ceiling 10, with SKIP as a normal outcome.
4. **Recipient by company size.** Founder or CTO under ~25 people; engineering lead or hiring manager above that.
5. **Address provenance:** a source URL, a confidence label (verified, likely, guess or invalid), and the next
   person to try after a bounce.
6. **Note gate.** `scripts/lint.py` enforces all of this deterministically; a note can't be marked ready while
   it fails.
   - At most 90 words before the sign-off.
   - At least one sourced, company-specific detail.
   - Only claims backed by the profile.
   - One short question as the ask (a call only for 15 minutes this week; never a job, internship or
     referral), plain text, at most one link in the body plus the student's own link in the sign-off.
   - Rejected: fake "Re:" subjects, banned AI-tell phrases (port jobhunter's list and extend it), funding
     congratulation openers, and notes too similar to any other note in the workspace (long shared word
     sequences, or the same opener or subject pattern as the last 3).
7. **Founder's-eye review.**
   - A second pass in a fresh context reads the note as a busy founder would and says whether they'd answer.
   - The student is then asked to rewrite the opening line in their own words.
8. **Proof ladder.**
   - Rung 1: an idea sized to one evening (the default).
   - Rung 2: a link to a small thing the student actually shipped (best 1–3 targets a week).
   - Rung 3: an issue or PR in the company's public repo, when one exists.
   - A note mentions an artifact only once its link works.
   - Tag every send with its rung; this is the least proven feature, so the ledger has to measure it.
9. **Warm-path check.**
   - Import the student's own LinkedIn `Connections.csv` in both formats. The export changes on 2026-12-20:
     after that it has only name, profile URL and connection date.
   - Match it against founder and team names, and ask "who do you know there?"
   - Draft a two-line blurb a contact can forward.
10. **Delivery that never sends** (rule 1), and a README that tells users to keep their Gmail connector on
    "ask before sending".
11. **Follow-up queue:** day 4 and day 10, each adding something new, never a third, and stopping at any reply.
12. **Reply-to-referral coach.** Classify each reply the student pastes or reports, and draft the next step:
    - a specific 15-minute slot
    - a request to forward the student to the engineering lead
    - a gracious close that asks who else to talk to

    Evidence: referred applicants reach an interview about 40% of the time, against 3% for inbound applicants.
    Turning a reply into an internal forward is the real goal.
13. **Honest ledger.**
    - Reply rate per email and per person, and time to reply.
    - Results by signal type and by proof rung.
    - An exportable funnel card with definitions: screened, skipped, sent, human replies, calls,
      interviews/OAs, offers.
14. **Local-first plumbing.**
    - The data rules in rule 10.
    - `CONTRIBUTING.md` with a pre-commit check that rejects real-looking email addresses.
    - Fixtures only on reserved domains (example.com and similar).
    - MIT license.
15. **Token budget** (rule 12).

## Later (only once the launch ledger exists)

- LinkedIn note drafts for the student to paste by hand.
- Opt-in reply detection through the host's Gmail connector.
- Community source adapters (accelerator cohorts, Launch YC, Show HN, campus incubators).
- An opt-in third-party email checker, with the student's own key.
- Interop with career-ops and ai-job-search: read their `cv.md` and `contacts.tsv`, and write to their trackers.
- A static proof page for GitHub Pages.
- A local "today" view (reuse the jobhunter app).
- Paths through alumni, clubs and hackathons. Same-school effects were null in randomized evidence, so don't
  market them.
- Recruiting-calendar nudges.

## Cut: don't build these

- Auto-send, scheduled sends, autopilot.
- A Gmail OAuth client owned by the project, or any scope that reads the mailbox.
- Any LinkedIn automation.
- SMTP probing.
- Bulk YC crawling, Crunchbase scraping, people-search brokers.
- Open or click tracking, link shorteners.
- Shared templates and mail merge.
- Funding congratulation openers.
- Presenting agent-built work as the student's own, or claiming work that hasn't been done.
- Resume tailoring, application autofill, interview prep. The README links career-ops and ai-job-search for
  those.
- A hosted web app.
- Volume metrics, leaderboards, affiliate or sponsored blocks.

## Target shape

```
skills/
  internzero/        the one students talk to: setup, daily queue, next step; runs the others
  find-startups/   dated signals, ranking, the 10-company cap
  founder-email/   the right person by company size, address provenance
  write-note/      note, follow-ups, lint gate, founder's-eye review
  proof/           the proof ladder: idea, shipped artifact, issue/PR
  warm-paths/      Connections.csv (both formats), "who do you know", forwardable blurb
  replies/         the reply-to-referral coach
scripts/           discover, signals, verify, lint, ledger, connections (stdlib Python)
evals/             skill lint, trigger tests, golden set, note fixtures
examples/persona/  a fictional student on reserved domains: profile, outputs, funnel card
docs/              research.md, never.md ("What internzero will never do", written for founders)
.claude-plugin/    marketplace.json and plugin.json
README.md  AGENTS.md  CONTRIBUTING.md  LICENSE
```

## Launch-ready means all of these are true

Show the evidence in the PR that completes each item.

1. **Install:** `npx skills add ibrhmyi/internzero` followed by "Here's my resume, find me 5 startups to email"
   works in Claude Code. Steps for Codex and Cursor are documented. The Claude Code plugin install works.
2. **Golden set:** `evals/golden/` holds 25 real startups (SF, under 50 people). For each one it records the
   founder and an address published on a public page, with the URL. Run `founder-email` on them:
   - right person on at least 95%
   - published address found on at least 80%
   - invented addresses: 0
   - guesses labeled as verified: 0

   Report the real numbers even when they miss the targets.
3. **Note gate:**
   - 20 good fixture notes pass.
   - 20 bad ones fail, each for the right reason: too long, a funding opener, an unsourced claim, two asks, a
     "Re:" subject, a banned phrase, too similar to another note.
4. **Never sends:**
   - a test shows the skills contain no send, reply or forward instructions
   - `grep` finds no SMTP probing
   - the workspace refuses to push to a remote
5. **End to end:** following the SKILL.md files exactly as a host agent would, the persona gets 5 ready notes in
   at most 15 minutes of agent time, with a printed token estimate. Commit the outputs and the funnel card to
   `examples/persona/`.
6. **Privacy:** the pre-commit check runs in CI, and a scan finds no real personal data in the repo.
7. **README** is done (below), and `docs/never.md` exists.
8. **CI** (GitHub Actions) is green.

## README

Follow career-ops' structure and keep it short.

1. The funnel at the top, as a placeholder table: screened, skipped, sent, replies, calls, interviews, offers.
   It stays empty until Ibrahim fills it from his ledger. **Never write a number that isn't real.**
2. Install (one line).
3. "Try it on one startup tonight" (one prompt).
4. A GIF using the fictional persona.
5. What you get (5 bullets).
6. An honest comparison: internzero, career-ops gambit, Backdoor, and auto-apply bots, with links.
7. What it never does (links to `docs/never.md`).
8. A "Got the internship" issue template.
9. The skills, one line each.
10. MIT license.

## How to work

- **Pull requests:** keep them small. Each one says what changed and shows evidence. `main` must always install.
- **Order:**
  1. archive the prototype, add the skeleton, CI and privacy check
  2. port the scripts, with the required changes and tests
  3. the skills, ported from the playbook
  4. the note gate and the founder's-eye review
  5. the golden set and the `founder-email` evals
  6. the ledger and the funnel card
  7. proof ladder tags, warm paths, the reply coach
  8. README, `docs/never.md`, the persona and the GIF
  9. the launch-readiness PR
- **Decide yourself:** code structure, tests, names inside the code, small UX choices.
- **Ask Ibrahim only about:**
  - public claims (README numbers, comparisons)
  - the license
  - adding a dependency or paid service
  - anything that would send, post or contact a real person

  Batch these questions into at most one message a day.
- **Daily update** in the Bot chat: what shipped, eval numbers, what's next, decisions needed.
- **Finish:** when every launch-ready item is true, open a PR titled "Launch readiness" with the checklist and
  evidence, then stop. Target: by 2026-12-20.

## Taste

- Cut before you add. If a student wouldn't notice something missing, delete it.
- The first run should feel like magic within minutes. Setup asks at most 2 questions.
- Product text reads like a person wrote it: short sentences, no hype, no emoji.
- Before merging anything that changes notes, read the example notes as a busy founder would. If you wouldn't
  answer one, it isn't done.

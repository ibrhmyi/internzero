# internzero product review, 2026-12-15

A YC-style teardown: who it's for, what happens when a student actually uses it, what students use
instead, and what to change. Everything under "What I tested" was run on 2026-12-15 against live
YC data with a fictional student. Nobody was contacted.

## TL;DR

1. **It doesn't finish the job it promises.** A student who types "find me 5 startups to email"
   gets 5 company names and 4 setup questions. Two turns and $1.48 later they have 1 draft. It's
   addressed to a team inbox, the tool's own reviewer scored it "leaning no", and it isn't ready.
2. **Most companies have no published founder address, and the engine won't propose one.** In
   15 real YC startups, 1 had a founder's own address, 4 had a `founders@` alias and 10 had nothing
   usable. The spec allows a labeled, MX-checked guess; the code refuses to make one.
3. **The default note has nothing a founder can check.** Rung 1 is an *idea* in text, with no
   link, no GitHub and no result. The project's own research says text is now cheap talk. The gate
   also forces every note to end with the same "15 minutes this week?" question.
4. **The process is louder than the product.** There are 7 skills, JSON records, an exact-string
   claim matcher, a fresh-context review, a mandatory opener rewrite and a re-lint. In the test the
   agent read the gate's source code and edited the student's "confirmed" facts to get through it.
5. **The real wedge is unused.** internzero runs inside a *coding agent*, the one tool that can
   help a CS student actually build something for a startup tonight. Make "build the proof, then
   send the link" the product, and make the email the delivery.

## What I tested

| Step | Result |
| --- | --- |
| Install (`npx skills add ibrhmyi/internzero --agent claude-code -y`) | 2 s, 7 skills, clean |
| `discover.py` with no config (what a fresh student gets) | The 5 newest YC companies: 2–4 people, drones, legal, hardware, Milan and Waterloo. The same 5 for every student |
| `discover.py --roles --tags "developer tools,infrastructure,…"` | Relevant list (Dedalus, Reflex, Unsloth, Zep…), 2 s |
| Published addresses on 15 YC company pages | 1 personal founder address, 4 `founders@`, 1 junk (a placeholder address from a code sample), 9 none |
| Headless Claude Code, fictional student, prompt "Here's my resume, find me 5 startups to email" | Turn 1: 76 s, $0.38, **0 emails, 0 drafts**, 5 companies and 4 questions |
| Turn 2: student answers in one line, picks Dedalus | 106 s, $1.10, 1 draft to `founders@`, reviewer "leaning no", not READY, 4 more asks of the student |

Network note: the company websites were blocked in this sandbox, so the agent relied on YC pages. On a
laptop it would also read company sites, which could raise address coverage a bit. Costs are API-equivalent
figures from Claude Code's own reporting.

The draft the student got after ~3 minutes of agent time:

> **Subject:** Summer 2027 intern: timing Hollywood CI runs
>
> Hi [founder],
>
> Hollywood generates GitHub Actions from typed TypeScript definitions and runs them locally. I'm looking
> for a summer 2027 internship at a small dev tools team. I'm a CS student at Lakeview State, graduating
> May 2028 and free June to August 2027.
>
> I build tools developers use: termtodo, a Rust terminal todo app with SQLite sync, has 180 GitHub stars.
> I like making slow things fast and showing the numbers. I could time a Hollywood workflow locally versus
> on GitHub runners.
>
> Could we talk for 15 minutes this week?

The fresh-context reviewer's own critique: the opener "describes their own product back to them", there are
"no numbers", and "a result would be much stronger" than an offer. That is the same diagnosis as this review.

How it got through the gate (from the transcript): the agent read `lint.py`, found that student sentences
must exactly match a line in `profile.md`, rewrote the profile line to match the note, and cut the idea's
payoff clause ("and chart where the minutes go") to land on exactly 90 words. `profile.md` is headed
"confirmed by student", but the student never saw those sentences.

## Why nobody wants it yet

Ranked by how much each one blocks a student from getting a reply.

### 1. Time to value is too long, and the value at the end is weak

The promise is a first draft within minutes. In practice turn 1 returns research and a questionnaire, and
turn 2 returns a draft the tool itself won't release. A student comparing this with "ask Claude to write a
cold email" sees more work and a worse first result. The default competitor is a chat window, not Backdoor.

### 2. Address coverage is low by design

`verify.py` says "Never generate an address." AGENTS.md rule 4 permits, as the third choice, "a clearly
labeled guess at a domain whose MX records exist." So for most small startups (10 of 15 here) the student
gets SKIP or a team alias. At a 2–10 person company, `first@domain` is usually right, and a bounce is cheap
because the bounce flow already exists. The golden set's 80% "published address found" is measured on 25
companies chosen *because* an address was known. It says nothing about coverage on the companies discovery
actually returns.

YC pages also list founders' X and GitHub handles. These are channels founders answer, and showing them as
links for the student to click breaks no rule.

### 3. The targets are wrong for interns

- With no config, discovery ranks purely by batch recency and small team size, and ignores the student's
  interests. Setup never writes `config.json`, so interests only reach discovery if the host agent improvises
  `--tags` (it did in this run; nothing guarantees it).
- Ranking is deterministic, so students with similar interests get the same founders. At any scale that
  floods the same 2-person teams with near-identical notes.
- Two-person pre-seed teams rarely host interns. In the test only 1 of the 5 picks had a current intern role.
- Discovery reads YC's *hiring* list and ranks posted roles first. That contradicts the pitch ("a startup that
  never posted the role") and overlaps with Work at a Startup, where a student can apply to YC companies and
  reach founders with one profile.

### 4. The note carries no credible signal

- Default proof is rung 1: "I could…". Text offers are exactly the cheap talk `docs/research.md` warns about.
- Zero links by default, so no GitHub and no portfolio. The founder can't check anything in 10 seconds.
- `lint.py` rejects any ask that isn't one of a few fixed phrasings of "15 minutes this week". Every
  internzero note ends the same way, which makes them easy to fingerprint as a tool's output. That's the
  failure the similarity checks exist to prevent. A call is also the most expensive thing a stranger can ask
  a founder for. "Want me to send the results?" or "Should I open a PR?" costs the founder less.

### 5. Ceremony outweighs value

There are 2,676 lines across skills, scripts and docs. The SKILL.md files are mostly guardrails and
bookkeeping: verdict hashes, intro rotation across READY notes, ten-word n-gram checks, rung snapshots. The
gate checks exact string matches, so the agent ends up writing toward the checker. In the earlier
2026-12-05 run, 4 of 5 founder reviews said no and the student had to rewrite 5 openers. Keep the rules that
protect people (never send, no LinkedIn automation, no invented facts, address provenance). Make the rest
advisory.

### 6. Nothing brings the student back, so the ledger stays empty

The daily queue is a `today.md` file the student has to ask for. Follow-ups on day 4 and day 10 depend on
the student reporting each send by hand. Without sends, the ledger can't show a funnel, and the launch plan in
`docs/research.md` depends on that funnel.

### 7. It breaks in common environments

`signals.open_public` installs `ProxyHandler({})` and connects sockets directly, so every fetch fails behind
an HTTP proxy. That covers Claude Code on the web, Codex cloud, many corporate and some campus networks, and
this sandbox ("Could not load the yc-oss startup list"). Codex CLI's default sandbox also has no network.
The earlier live run needed a "Python proxy shim" for the same reason.

### 8. Nothing shows it works

The README funnel table is empty and the GIF uses a fictional student. career-ops and ai-job-search spread
on a real funnel ending in a hire. Until one exists, there is no reason to trust internzero over a chat window.

## What students use instead

| Option | What it does well | Where internzero can win |
| --- | --- | --- |
| Claude or ChatGPT in a chat window | Instant, free, no install | Sourced addresses, real targets, and proof the student builds |
| [Work at a Startup](https://workatastartup.com/internships) (YC) | One profile, internship listings, a direct line to YC founders | Startups without a posting, proof attached, non-YC startups |
| [career-ops](https://github.com/career-ops-hq/career-ops) Gambit (88.8k stars) | Pitches unposted roles: synthetic JD, CV, 150–200-word email, DM, memo; Hired wall; one-command init | Student calibration, short notes, verified addresses (Gambit only web-searches names) |
| [Backdoor](https://www.producthunt.com/posts/1329956) (~$29/mo) | Daily founder picks, finds the address, SEND/EDIT/SKIP, sends from your Gmail, automatic follow-ups | Free, local, open, nothing leaves without a human click |
| [Whali](https://whali.co.uk/blog/cold-email-data-study-students-2026) | Gmail-connected student outreach; published a 6,337-email student study (vendor data: under 100 words 11.9% reply vs 0.3% at 200–300; 1 follow-up lifts 4.1% to 6.6%) | Same brevity, no tracking, proof |
| [Chiaro](https://www.producthunt.com/products/chiaro) | Mobile app matching students to YC/a16z startups, "autopilot" applications | Quality over volume |
| [sellbird](https://github.com/ethanplusai/sellbird) (11.5k stars, sales) | Learns each domain's pattern, labels verified/risky/guess/invalid, runs on your Claude plan | Borrow its pattern-learning and labeling; it isn't aimed at students |

Every tool above writes text. None helps a CS student *build* something for one company. Search results keep
repeating the same advice: build one small thing, put the link in the first line, send 10 good emails instead
of 100 ([AI cold email guidance roundup](https://unitewings.com/blogs/how-to-write-cold-emails-for-internships-using-claude);
[15 identical AI student emails](https://prospectrockpartners.com/15-students-just-sent-me-the-exact-same-cutting-your-teeth-in-finance-cold-email-lets-talk-about-ai-and-networking/)).

## What to build

The positioning shift: **from "a cold email writer with guardrails" to "the agent that helps you build
something real for a startup tonight and put it in front of the founder."** Email is the delivery. The
artifact is the product.

### P0: make the loop finish (this week)

1. **One-turn first run.** Résumé + one company → recipient, labeled address and a draft in the *first*
   reply, then the questions. Treat facts the student pasted as usable; confirm wording afterwards. Target:
   a sendable draft in under 3 minutes and at most 1 question.
2. **Address coverage.** When nothing is published, the team has 10 or fewer people and MX exists, propose
   `first@domain` labeled `guess` (allowed by rule 4). Show the founder's X and GitHub links from the YC page
   as alternatives the student clicks. Measure coverage on a *random* sample of discovered companies.
3. **Honor `HTTPS_PROXY`.** Keep the public-address check on the target host, not the proxy. Document that
   Codex needs network enabled.
4. **Discovery defaults.** Write interests to `config.json` at setup. Prefer intern postings, or 5–50 people
   at seed or later. Drop 2-person teams by default. Shuffle within the top ~20 so students don't converge on
   the same founders. Add the non-hiring YC list so "hasn't posted the role" is true.

**P0 status (shipped 2026-12-15 on `claude/dreamy-maxwell-pfogl2`).** All four items above are in.
Same fictional student, same prompt, fresh install, no network shim:

| | Before P0 | After P0 |
| --- | --- | --- |
| First draft | After 2 turns, 182 s, $1.48 | In turn 1, 148 s, $0.89 |
| Address on that draft | `founders@` team inbox | The founder's own address, labeled `guess`, with a bounce warning |
| Shortlist | Three 2-person teams; identical for every student | 5–20 people; varies by student and day |
| Questions to the student | 4 before any draft, then 4 more | 2, after the draft |
| Founder's-eye review | "leaning no" | Still "leaning no": no link to anything built, and a call is a big ask |

On the same 15 YC companies, those with a labeled address went from 5 to 12 (3 verified, 9 first-name
guesses); 12 also show the founder's X link. Guesses are unconfirmed until real use shows their bounce rate.
The remaining "leaning no" is what items 5 and 6 address. The agent also still reads `lint.py` to learn
the gate's rules, so lint's messages should say what would pass.

### P1: the wedge (next 2 weeks)

5. **"Build it tonight" mode as the hero path.** Pick something the company has made public: their open
   repo, API, SDK or docs. Find a good-first-issue, a tiny integration, a benchmark or a repro, and
   pair-program it with the student in 1–3 hours. The student reviews and pushes it, and owns the result.
   The note opens with the link and one number ("cut cold start from 4.1 s to 1.3 s: <link>"). Rung 1 stays
   for volume days.
   *Built on 2026-12-15: `proof.py <slug> --start` and the proof skill's "Build it tonight" steps. In a
   live run the agent offered the build after a "leaning no" review, scoped it to the student's CPU-only
   laptop, left the run and the push to the student, and refused to mark READY while the link check failed.
   With the result and link in the note (numbers supplied by the test persona), a fresh review said yes.*
6. **Let the note carry credibility.** Always allow a GitHub or portfolio link in the signature. Let the ask
   match the proof ("Want me to open the PR?", "Should I keep going?") instead of forcing a call.
   *Done on 2026-12-15 at the owner's request: rule 5 now allows any short question sized to the proof (a
   call is still 15 minutes this week; never a job, internship or referral) and one link of the student's
   own from `profile.md` in the sign-off, outside the 90 words.*
7. **Cut the ceremony.** One visible skill, with the others as reference files. Lint keeps only hard rules:
   length, no invented claims, no funding opener, no fake "Re:", one ask. Make the founder review advisory,
   make the opener rewrite a suggestion, and replace exact-string fact matching with a check that each claim
   cites a profile line.

### P2: retention and distribution

8. **A reason to come back.** Open a local HTML "today" view, write `.ics` reminders for day 4 and day 10
   (no sending), and start each session with "which of these did you send?" so the ledger fills with one
   word per send.
9. **Channels founders actually answer.** X DM text when the founder lists X (the student sends it), a
   GitHub issue or PR as the outreach itself, and Work at a Startup application text.
10. **Proof before launch.** Ibrahim sends 100–150 notes over 4–6 weeks, onboards 10–20 classmates, and
    publishes the real funnel. Add a "proof gallery" of artifacts students built (with permission). The
    shareable object is the artifact, not the email.

### Stop doing (until there are users)

Per-person reply rates, median days to reply, ten-word n-gram similarity, intro rotation across READY notes,
verdict hashes. They are good engineering for a product nobody uses yet.

## How to know it's working

| Metric | Definition | First target |
| --- | --- | --- |
| Activation | Share of installs that reach a draft the student says they'd send within 10 minutes | > 50% |
| Send rate | Drafts the student reports as sent ÷ drafts shown | > 40% |
| Reply rate by rung | Human replies ÷ first notes, split by idea, artifact and PR | Rung 2/3 beats rung 1 |
| D7 return | Students who run a second session within 7 days | > 30% |

Cheap next tests (do things that don't scale):

- Watch 5 CS students install and use it, in person or on a call, without helping. Time to first send is
  the number that matters.
- Blind founder test: give 5 YC founders 9 unlabeled notes (3 internzero default, 3 with a built artifact,
  3 plain ChatGPT) and ask which they'd answer. One afternoon, and it settles the proof question faster
  than the ledger will.

## Sources

- Test transcripts and numbers: this session, 2026-12-15 (fictional student, reserved domains, nothing sent).
- [Work at a Startup internships](https://workatastartup.com/internships)
- [career-ops](https://github.com/career-ops-hq/career-ops) and [Gambit](https://github.com/career-ops-hq/career-ops/blob/main/modes/gambit.md)
- [sellbird](https://github.com/ethanplusai/sellbird)
- [Backdoor on Product Hunt](https://www.producthunt.com/posts/1329956), [Backdoor review](https://www.gappsy.com/tools/hiring-right-now/)
- [Whali student cold email study](https://whali.co.uk/blog/cold-email-data-study-students-2026) (vendor data)
- [Chiaro on Product Hunt](https://www.producthunt.com/products/chiaro)
- [Standout on reaching YC founders directly](https://standout.work/blog/best-way-to-get-a-job-at-a-yc-startup) (vendor opinion)
- `docs/research.md` for the referral, brevity and signal-collapse evidence.

---
name: internzero
description: Use when a CS student wants to "find an internship", "find me 5 startups to email", "set up internzero", "show today's startup queue" or "open my internzero view". Coordinates setup and the next step.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/build.py") Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" --check) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" --recheck-ready) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" stats) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" mark *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" review *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" block *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/build.py" rewrite *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/discover.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/signals.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/verify.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/lint.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/proof.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/ledger.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/connections.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/doctor.py" *) Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/app.py" *)
---

# internzero

Coordinate the workflow; let each specialist do its own step. Read the companion SKILL.md files in this
pack by name when they are not already loaded. Do not run the old hosted prototype.

## Start with the student

1. The engine is this skill's `scripts/` folder, shared with the companion skills. In this pack,
   `python3 scripts/<script>.py` is short for `python3 "${CLAUDE_SKILL_DIR}/scripts/<script>.py"`: always
   run that full form, from any folder, including for commands in the companion skills. Where a
   host doesn't expand `${CLAUDE_SKILL_DIR}`, it means the folder containing this SKILL.md.
   Run `python3 scripts/build.py --check` before writing anything. If the scripts are missing, ask
   the student to reinstall internzero; if the workspace is unsafe, stop. Data stays in
   `~/.internzero/`, outside Git. Never initialize a repo there, attach a remote, sync or upload it.
   Use owner-only permissions for workspace files (0600) and directories (0700) you create.
2. During setup, run `python3 scripts/doctor.py --project "<absolute host project folder>"` from that
   same directory. Show any warnings so the student can unset the named variables or remove the named
   settings, then restart the host to use their account quota. Do not look up API key values or
   change the environment yourself.
3. Ask for a resume and one sentence about the work they want. Offer about three short internship
   introductions based on their details, including any suitable wording they provided. Ask the
   student to confirm the variants together in the same follow-up as any missing essentials or
   the first company. Save each as a standalone confirmed fact in `profile.md` and rotate the
   exact wording without asking again. If enough variants are already confirmed, reuse them.
   Save the other confirmed facts there too:
   graduation date, availability, a small proof bank with real links, and a voice sample (their
   own sentence works). Note unknowns instead of guessing. Work authorization is optional logistics,
   never a targeting filter. Don't retain the original resume unless the student asks.
   When graduation or internship availability changes, remove any introduction wording with the
   old facts from `profile.md`. Ask the student to confirm updated variants together before saving
   them in place of the old ones. Whenever the introductions, graduation date, or internship
   availability in `profile.md` changes, run `python3 scripts/build.py --recheck-ready` before
   presenting the queue. It moves any READY note that fails the gate back to draft.
   Update affected unsent drafts and follow the `write-note` readiness steps again before
   presenting them as ready.
4. Try one company they name first; aim for a draft in minutes. If they're already set up and want
   a daily queue, start at five first-time notes, never over ten. Check `do-not-contact.md` before
   researching or drafting, and honor skips in `feedback.md`. Read one company at a time.

## Route the next step

- `find-startups` returns a short, dated shortlist or SKIP.
- `founder-email` chooses the person and records address provenance.
- `warm-paths` checks whether the student has a connection before drafting.
- `proof` suggests a small, student-owned piece of work.
- `write-note` prepares a private draft. It stays in research until it passes lint, gets a fresh
  founder review, and the student rewrites the opener and the revised note passes lint.
  For a queue of several notes, finish research, drafts and first reviews for all of them, then
  point the student to "Your turn" in the local view to put every opener in their own words at
  once. When they say "review my rewrites", run the final checks and mark the notes READY.
- `replies` coaches the next step from a response the student shares.

Use the Python scripts for fetching, filtering and verification. For a five-company run, start with
the shortlist and read only the evidence needed for each signal, recipient and product detail.
Budget at most about 1,500 input tokens of additional source text per company: use short excerpts,
not whole pages. Estimate input tokens as characters divided by four, tell the student the estimate,
and stop adding material at 12,000 estimated input tokens or ten companies per run, whichever comes
first. Prefer fewer, better records.

## The student's view

Open the local view without being asked once setup is done, and whenever the student wants
today's queue: start `python3 scripts/app.py` as a background command (in Claude Code, run it in
the background so it keeps going) and give the student the link it prints, normally
http://127.0.0.1:8765/. It opens a browser tab on their computer and refreshes itself while you
research and draft, so start it early in a run. From it the student copies a note or opens it in
their own mail app, then records what they did: sent, skipped, a response, a bounce, a call or an
opt-out. Start it once per session. The view never contacts anyone and can't mark a note READY;
that still takes lint and a founder review.

## The student's data

- `python3 scripts/build.py block <address|domain|company|name>` adds a permanent do-not-contact
  entry. Records it covers can't become READY, and their follow-ups stop.
- `python3 scripts/build.py delete <slug>` removes one company. When the student asks to delete
  everything, confirm first, then run `python3 scripts/build.py delete --all --yes`. It keeps
  `do-not-contact.md` so nobody on it is contacted again.
- Each build strips contacts, drafts and notes from records untouched for 180 days
  (`retain_days` in `config.json`, at least 30), keeping only anonymous ledger outcomes.
  It also removes a `Connections.csv` that old.

Never send, reply or forward a message on the student's behalf. The student presses send.

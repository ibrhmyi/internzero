---
name: internzero
description: Use when a CS student wants to "find an internship", "find me 5 startups to email", "set up internzero" or "show today's startup queue". Coordinates setup and the next step.
---

# internzero

Coordinate the workflow; let each specialist do its own step. Read the companion SKILL.md files in this
pack by name when they are not already loaded. Do not run the old hosted prototype.

## Start with the student

1. Run the Python commands from the directory containing this installed `SKILL.md`, not from the
   student's project. Its bundled `scripts/` directory is also used by the companion skills.
   Run `python3 scripts/build.py --check` before writing anything. If the scripts are missing, ask
   the student to reinstall internzero; if the workspace is unsafe, stop. Data stays in
   `~/.internzero/`, outside Git. Never initialize a repo there, attach a remote, sync or upload it.
   Use owner-only permissions for workspace files (0600) and directories (0700) you create.
2. During setup, run `python3 scripts/doctor.py --project "<absolute host project folder>"` from that
   same directory. Show any warnings so the student can unset the named variables or remove the named
   settings, then restart the host to use their account quota. Do not look up API key values or
   change the environment yourself.
3. Read the résumé and the student's one sentence about the work they want. Save their facts to
   `profile.md` in their own wording: school, graduation date, availability if given, a proof bank
   of real links, and one sentence of theirs as a voice sample. Save their GitHub or portfolio
   link as its own confirmed line; every note can sign with it. Note unknowns instead of guessing.
   Work authorization is optional logistics, never a targeting filter. Don't retain the original
   résumé unless the student asks. Put every sentence you compose, such as about three internship
   introductions or a shortened project line, under a `## Proposed` heading. The note gate ignores
   proposed lines until the student confirms them and you move them under
   `## Confirmed internship introductions` or their facts. Never edit a confirmed line to make a
   draft pass. Rotate confirmed introductions without asking again; if enough are confirmed,
   reuse them.
   When graduation or internship availability changes, remove any introduction wording with the
   old facts from `profile.md` and propose updated variants for the student to confirm together.
   Whenever the introductions, graduation date, or internship availability in `profile.md`
   changes, run `python3 scripts/build.py --recheck-ready` before presenting the queue. It moves
   any READY note that fails the gate back to draft. Update affected unsent drafts and follow the
   `write-note` readiness steps again before presenting them as ready.
4. Make the first answer a real draft, and ask nothing before it. Take one company all the way:
   the one the student named, or the top of
   `python3 scripts/discover.py --roles --save --tags "<their interests>"`, which also keeps their
   interests for later runs. Find the recipient and labeled address with `founder-email`, pick an
   idea with `proof`, and write the note with `write-note`, including the founder's-eye verdict.
   Show the draft with its address label and source even though it isn't READY yet. For a
   shortlist, list the other companies with their signal and recipient. Then ask at most two
   questions together: confirm or edit the proposed lines and rewrite the opener in their own
   words, and one missing essential, such as availability or a project link. If the review
   wants to see the idea working, make the second question whether they'd like to build a
   rough version tonight with `proof`. When they answer,
   move the confirmed lines out of `## Proposed` and finish the `write-note` readiness steps.
   If they're already set up and want a daily queue, start at five first-time notes, never over
   ten. Check `do-not-contact.md` before researching or drafting, and honor skips in
   `feedback.md`. Read one company at a time.

## Route the next step

- `find-startups` returns a short, dated shortlist or SKIP.
- `founder-email` chooses the person and records address provenance.
- `warm-paths` checks whether the student has a connection before drafting.
- `proof` suggests a small, student-owned piece of work and can build it with them in one
  evening. When `today.md` lists a build in progress, offer to pick it up.
- `write-note` prepares a private draft. It stays in research until it passes lint, gets a fresh
  founder review, and the student rewrites the opener and the revised note passes lint.
- `replies` coaches the next step from a response the student shares.

Use the Python scripts for fetching, filtering and verification. For a five-company run, start with
the shortlist and read only the evidence needed for each signal, recipient and product detail.
Budget at most about 1,500 input tokens of additional source text per company: use short excerpts,
not whole pages. Estimate input tokens as characters divided by four, tell the student the estimate,
and stop adding material at 12,000 estimated input tokens or ten companies per run, whichever comes
first. Prefer fewer, better records.

Never send, reply or forward a message on the student's behalf. The student presses send.

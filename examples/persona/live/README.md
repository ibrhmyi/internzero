# Fictional host-agent persona run

host: Devin following SKILL.md (founder review by a separate Devin context); not Claude Code

Rowan Vale, the five companies, and their contacts are fictional. All source URLs and
addresses use reserved example domains. Discovery and contact verification used local
fixtures, not live websites or DNS. Nobody was contacted.

- **Onboarding prompt:** “Here's my resume, find me 5 startups to email”
- **Result:** 5 drafts passed lint and were marked READY in the local engine. A separate
  Devin context reviewed only the subject and body, gave feedback, and approved all five
  revised notes on a second pass.
- **Time to READY:** 119 seconds, including the first review wait (96 seconds excluding it).
- **Estimated input:** 786 tokens, calculated as fixture input characters divided by four
  and rounded up. This is an estimate, not metered model usage.

Read the final notes: [Mica Trace](final-1.txt), [Cedar Forms](final-2.txt),
[Opal SQL](final-3.txt), [Quill Cache](final-4.txt), and [Flint Jobs](final-5.txt).
The [funnel card](funnel.md) was exported from the same isolated workspace.
The run confirmed the five introduction wordings in the [shipped profile](../profile.md).
The profile now designates one of those lines to reuse on future runs; the approved notes
are unchanged.

This run does not verify Claude Code onboarding or live research.

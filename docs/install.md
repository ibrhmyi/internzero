# Install internzero

Use Node.js 22.20 or newer for the skills installer and Python 3.10 or newer for the engine.
Run `npx skills add ibrhmyi/internzero` from the project where you want to use the skills, and
choose your agent when prompted. If the repository is private, your GitHub access must allow you to read it.

| Host | What to do |
| --- | --- |
| Claude Code | Choose **Claude Code**, start a new Claude Code session in the project, then paste the prompt below. |
| Codex | Choose **Codex**, open a new Codex session in the same project, then paste the prompt. |
| Cursor | Choose **Cursor**, open the same folder in Cursor, then paste the prompt in Agent chat. |

If the host can't find `scripts/`, keep a trusted source checkout available
(`git clone https://github.com/ibrhmyi/internzero.git`) and tell it where the checkout is.
The [engine](engine.md) looks for student data under `~/.internzero/`, not in the project.

> Here's my resume, find me 5 startups to email.

## Claude Code plugin instead of the skills installer

In Claude Code, run these commands, then start a new session and try the same prompt:

```text
/plugin marketplace add ibrhmyi/internzero
/plugin install internzero@internzero
```

These are setup instructions, not an install verification. Keep the Gmail connector on
**ask before sending**. If `ANTHROPIC_API_KEY` is set, check your Claude Code authentication
before proceeding; the key can override your subscription.

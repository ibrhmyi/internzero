# Install internzero

Use Node.js 22.20 or newer for the skills installer and Python 3.9 or newer for the engine (on a Mac, the `python3` from Apple's Command Line Tools works).
Run `npx skills add ibrhmyi/internzero` from the project where you want to use the skills, and
choose your agent when prompted. If the repository is private, your GitHub access must allow you to read it.

internzero has no account or API key of its own. Sign in to the agent you already use. The host
handles model access, account limits and billing; internzero doesn't buy credits, switch providers
or fall back to an API key. To skip the installer prompt, append `--agent` and the target below.

| Host | Installer target | Account setup |
| --- | --- | --- |
| Claude Code | `claude-code` | Run `claude auth login --claudeai` and sign in with an eligible Claude plan. Start `claude` in the project. |
| Codex CLI | `codex` | Run `codex login`, choose **Sign in with ChatGPT**, and start `codex` in the project. [Codex authentication](https://developers.openai.com/codex/auth) |
| Gemini CLI | `gemini-cli` | If your Google account still has Gemini CLI access, run `gemini` in the project and choose **Sign in with Google**. [Gemini CLI authentication](https://geminicli.com/docs/get-started/authentication/) |
| Antigravity CLI | `antigravity-cli` | Google moved unpaid-tier and Google One users from Gemini CLI to Antigravity CLI. [Follow Google's migration and sign-in instructions](https://antigravity.google/docs/cli/gcli-migration/) and open the CLI in the same project. |
| Cursor | `cursor` | Sign in to Cursor, open the same folder, and use Agent chat with your Cursor account. |

The installed `internzero` skill includes the Python scripts; no separate checkout is needed.
The [engine](engine.md) looks for student data under `~/.internzero/`, not in the project.

For account quota rather than API billing, check your host's authentication settings. Setup runs
`python3 scripts/doctor.py --project "<absolute host project folder>"` from the installed skill's
directory. It warns about `ANTHROPIC_API_KEY`,
`OPENAI_API_KEY`, `GEMINI_API_KEY` or `GOOGLE_API_KEY` in the host environment and looks for
saved API configuration in standard Claude Code, Codex and Gemini CLI files. It reports names
and locations, never key values. If it warns, follow the suggested `unset` command or remove
the named setting, then restart the host and sign in. The check doesn't verify your plan.

> Here's my resume, find me 5 startups to email.

In Claude Code, each skill pre-approves its own engine commands while it runs, so a first run
shouldn't stop for a permission prompt at every step. Deleting data still asks first, and so do
any web pages the agent opens with its own tools.

Run internzero on your own computer. Finding startups and checking addresses need direct HTTPS,
and your workspace lives in `~/.internzero/`. In a cloud session the lookups fail and the workspace,
including your do-not-contact list, disappears when the session ends.

## Claude Code plugin instead of the skills installer

In Claude Code, run these commands, then start a new session and try the same prompt:

```text
/plugin marketplace add ibrhmyi/internzero
/plugin install internzero@internzero
```

Keep the Gmail connector on **ask before sending**.

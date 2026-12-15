# Install internzero

## Install the skills

You'll need Node.js 22.20+ (with `npx`) for the installer and Python 3.10+ (`python3`) where
your agent runs. No Python packages or separate internzero checkout are needed.

From the folder you'll open in your agent, run:

```sh
npx skills add ibrhmyi/internzero
```

Choose your host, install **all seven skills**, and choose project scope if prompted. The
`internzero` skill contains the Python scripts; the other skills use them. If the installer
auto-selects a different host, append `--agent` and the target below (for example, `--agent cursor`).

## Open your agent

Sign in to your host, not internzero. Your host controls model access, quota, and billing.

| Host | Installer target | Sign in and open the same folder |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/setup) | `claude-code` | Run `claude auth login` and sign in with an eligible Claude plan. Then run `claude` from the install folder. |
| [Codex CLI](https://developers.openai.com/codex/cli/) | `codex` | Run `codex login` to sign in with ChatGPT. Then run `codex` from the install folder. [Codex authentication](https://developers.openai.com/codex/auth) |
| [Cursor](https://cursor.com/download) | `cursor` | Sign in to the Cursor editor, open the install folder, and start a new chat in **Agent** mode. |
| Gemini CLI | `gemini-cli` | If your Google account still has Gemini CLI access, run `gemini` in the project and choose **Sign in with Google**. [Gemini CLI authentication](https://geminicli.com/docs/get-started/authentication/) |
| Antigravity CLI | `antigravity-cli` | Google moved unpaid-tier and Google One users from Gemini CLI to Antigravity CLI. [Follow Google's migration and sign-in instructions](https://antigravity.google/docs/cli/gcli-migration/) and open the CLI in the same project. |

If your agent was already open when you installed the skills, start a new session in that folder.

## Try one startup

Share your résumé in your agent chat. Adapt the sentence about the work you want and replace
`[startup]` with the company you want to try:

> Set up internzero. Here's my résumé. I'm looking for a software engineering internship. Help me find one small thing I could build for [startup] and draft a note for me to review.

Confirm the details the agent asks for, including your graduation date and when you're available.
Your confirmed profile and drafts live in `~/.internzero/`, outside Git. Review the recipient and
address source, then rewrite the opener in your own words. **Only you press send.** To build a
shortlist instead, ask: “Here's my resume, find me 5 startups to email.”

Want to see the output first? [Walk through the fictional demo](../examples/persona/README.md).

### If setup warns about API billing

The agent runs `python3 scripts/doctor.py --project "<absolute host project folder>"` from the
installed skill directory. It warns about keys such as `ANTHROPIC_API_KEY` (which can override
your Claude subscription), `OPENAI_API_KEY`, `GEMINI_API_KEY`, and `GOOGLE_API_KEY`. It also checks
some saved Claude Code, Codex, and Gemini CLI settings. It reports names and locations, never key
values, and doesn't verify your plan. If you want to use your account quota, follow the warning
to unset the named variable or remove the named setting, then restart your host and sign in.

### If the scripts can't reach the network

The scripts read public pages: the yc-oss mirror, YC company pages, Greenhouse, Lever and Ashby
boards, company sites, and DNS-over-HTTPS for MX records.

- **Behind a proxy:** set `HTTPS_PROXY` (and `NO_PROXY` if needed) before you start your agent.
  The scripts use it, but still refuse private or internal hosts.
- **Codex CLI:** the default sandbox blocks network access. Approve the command when Codex asks,
  or allow network in `~/.codex/config.toml`:

  ```toml
  [sandbox_workspace_write]
  network_access = true
  ```

- **Cloud agents** (Claude Code on the web, Codex cloud): the environment's network settings
  must allow the hosts above, and company sites vary, so a local install works best.

## Claude Code plugin instead of the skills installer

If you prefer the plugin, skip `npx` (you still need Python). Run these commands **in Claude
Code chat**, not your terminal:

```text
/plugin marketplace add ibrhmyi/internzero
/plugin install internzero@internzero
```

Start a new Claude Code session and try the same setup prompt. If you use the Gmail connector,
keep it on **ask before sending**.

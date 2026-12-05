# Contributing

Read [AGENTS.md](AGENTS.md) first. Keep student data in `~/.internzero/`, outside the repository.
Use fictional people and reserved domains such as `example.com`, `example.org`, `example.net`, or `.test`
in fixtures. The only exception is the curated public founder-address eval under
[`evals/golden/`](evals/golden/). Never commit student data, resumes, or contact lists.

Enable the privacy check as a Git pre-commit hook from the repository root:

```sh
git config --local core.hooksPath .githooks
```

The hook scans staged content for email addresses and rejects non-reserved domains. Run
`python3 scripts/check_privacy.py --all` to scan the entire Git index as CI does. Only regular
file contents under `evals/golden/` are exempt; paths and symlink targets are still scanned. This check
does not replace reviewing your changes for other personal data.

Run the tests with `python3 -m unittest discover -s tests`.

#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

if sys.version_info < (3, 9):
    sys.exit(f"internzero needs Python 3.9 or newer; this is {sys.version.split()[0]}. "
             "Install a current Python from python.org, then try again.")

API_KEYS = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")
JSON_STRING = re.compile(r'"(?:[^"\\]|\\.)*"(?P<key>\s*:)?')
MAX_CONFIG_BYTES = 64 * 1024


def read_config(path):
    try:
        before = path.stat()
        if not stat.S_ISREG(before.st_mode):
            return ""
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as file:
            opened = os.fstat(file.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
                return ""
            return file.read(MAX_CONFIG_BYTES).decode("utf-8-sig")
    except (OSError, UnicodeError):
        return ""


def json_keys(path):
    redacted = JSON_STRING.sub(lambda match: match[0] if match["key"] else '"*"', read_config(path))
    try:
        data = json.loads(redacted)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def assignments(path, keys):
    for number, line in enumerate(read_config(path).splitlines(), 1):
        for key in keys:
            if re.match(rf"""^\s*(?:export\s+)?(?:{key}|"{key}"|'{key}')\s*=""", line):
                yield path, f"{key} (line {number})"


def project_folders(project):
    project = project.resolve()
    for folder in (project, *project.parents):
        yield folder
        if (folder / ".git").exists():
            break


def saved_keys(home, project):
    folders = tuple(project_folders(project))
    for root in dict.fromkeys((home, *folders)):
        yield from assignments(root / ".gemini/.env", ("GEMINI_API_KEY", "GOOGLE_API_KEY"))
    for root in dict.fromkeys((home, folders[0])):
        yield from assignments(root / ".codex/config.toml", ("OPENAI_API_KEY",))
    for path in dict.fromkeys((home / ".claude/settings.json",
                               *(path for folder in folders
                                 for path in sorted((folder / ".claude").glob("settings*.json"))))):
        settings = json_keys(path)
        env = settings.get("env")
        if isinstance(env, dict) and env.get("ANTHROPIC_API_KEY") is not None:
            yield path, "env.ANTHROPIC_API_KEY"
        if settings.get("apiKeyHelper") is not None:
            yield path, "apiKeyHelper"
    auth = home / ".codex/auth.json"
    if json_keys(auth).get("OPENAI_API_KEY") is not None:
        yield auth, "OPENAI_API_KEY"


def main(project=None):
    names = set(os.environ)
    for name in API_KEYS:
        if name in names:
            print(f"Warning: {name} is set. Your host may use paid API billing instead of your account quota.")
            print(f"To use your account quota, run `unset {name}` in the shell that starts your host, "
                  "then restart the host and sign in there.")
    for path, key in saved_keys(Path.home(), project if project is not None else Path.cwd()):
        print(f"Warning: {path} configures {key}. Your host may use paid API billing instead of your account quota.")
        print(f"Remove {key} from {path}, then restart the host and sign in there.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check for settings that can use API billing.")
    parser.add_argument("--project", type=Path, help="host project folder (defaults to the current directory)")
    main(parser.parse_args().project)

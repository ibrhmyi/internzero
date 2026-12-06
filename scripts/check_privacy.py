import argparse
import codecs
import json
import os
import re
import subprocess
import sys


LOCAL_CHAR = r"[\w.!#$%&'*+/=?^`{|}~-]"
EMAIL = re.compile(
    rf"(?<!{LOCAL_CHAR}){LOCAL_CHAR}+@"
    r"((?:[^\W_](?:[^\W_]|-)*\.)+(?:[^\W\d_]+|xn--[a-z0-9-]+)|localhost)"
    r"(?![\w-]|\.[\w.-])",
    re.IGNORECASE,
)
RESERVED = ("example.com", "example.net", "example.org", "example", "invalid", "test", "localhost")
GOLDEN_DATASET = b"evals/golden/cases.json"


def git(*args):
    return subprocess.check_output(("git", *args))


def has_non_reserved_email_text(text):
    for match in EMAIL.finditer(text):
        domain = match[1].casefold()
        if not any(domain == suffix or domain.endswith("." + suffix) for suffix in RESERVED):
            return True
    return False


def has_non_reserved_email(data):
    encoding = "utf-16" if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) else "utf-8"
    return has_non_reserved_email_text(data.decode(encoding, errors="replace"))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate dataset key")
    return obj


def json_has_non_reserved_email(value):
    if isinstance(value, dict):
        return any(has_non_reserved_email_text(key) or json_has_non_reserved_email(item)
                   for key, item in value.items())
    if isinstance(value, list):
        return any(json_has_non_reserved_email(item) for item in value)
    return isinstance(value, str) and has_non_reserved_email_text(value)


def golden_problem(data):
    try:
        records = json.loads(data, object_pairs_hook=unique_object)
        if not isinstance(records, list):
            return "invalid golden dataset"
        for record in records:
            if not isinstance(record, dict):
                return "invalid golden dataset"
            domain, expected = record.get("domain"), record.get("expected")
            if not isinstance(domain, str) or not isinstance(expected, dict):
                continue
            email = expected.get("email")
            match = EMAIL.fullmatch(email) if isinstance(email, str) else None
            if match and match[1].casefold() == domain.casefold():
                del expected["email"]
        if json_has_non_reserved_email(records):
            return "non-reserved email address"
    except (ValueError, RecursionError):
        return "invalid golden dataset"
    return None


def has_email_in_path(path):
    stem = re.sub(rb"\.(?=[a-z0-9]*\d)[a-z0-9]+(?=/|$)", b"", path, flags=re.IGNORECASE)
    return has_non_reserved_email(path) or has_non_reserved_email(stem)


def main():
    parser = argparse.ArgumentParser(description="Reject email addresses on non-reserved domains.")
    parser.add_argument("--all", action="store_true", help="scan all tracked index entries")
    args = parser.parse_args()
    changed = None if args.all else set(
        git("diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z").split(b"\0")
    )
    rejected = 0
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        mode, blob, stage = metadata.split()
        if stage != b"0" or mode == b"160000" or (changed is not None and path not in changed):
            continue
        private_path = has_email_in_path(path)
        problem = None
        if private_path:
            problem = "non-reserved email address"
        else:
            contents = git("cat-file", "blob", blob.decode("ascii"))
            if path == GOLDEN_DATASET and mode in (b"100644", b"100755"):
                problem = golden_problem(contents)
            elif has_non_reserved_email(contents):
                problem = "non-reserved email address"
        if problem:
            label = "[path redacted]" if private_path else EMAIL.sub("[address redacted]", os.fsdecode(path))
            print(f"{label!r}: {problem} (redacted)", file=sys.stderr)
            rejected += 1
    if rejected:
        return 1
    print("Privacy check passed: no non-reserved email addresses found outside the golden-set exception.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

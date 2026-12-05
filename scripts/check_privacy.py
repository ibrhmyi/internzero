import argparse
import codecs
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
GOLDEN_DIR = b"evals/golden/"


def git(*args):
    return subprocess.check_output(("git", *args))


def has_non_reserved_email(data):
    encoding = "utf-16" if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) else "utf-8"
    for match in EMAIL.finditer(data.decode(encoding, errors="replace")):
        domain = match[1].casefold()
        if not any(domain == suffix or domain.endswith("." + suffix) for suffix in RESERVED):
            return True
    return False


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
        exempt_contents = path.startswith(GOLDEN_DIR) and mode in (b"100644", b"100755")
        if private_path or (not exempt_contents and has_non_reserved_email(git("cat-file", "blob", blob.decode("ascii")))):
            label = "[path redacted]" if private_path else EMAIL.sub("[address redacted]", os.fsdecode(path))
            print(f"{label!r}: non-reserved email address (redacted)", file=sys.stderr)
            rejected += 1
    if rejected:
        return 1
    print("Privacy check passed: no non-reserved email addresses found outside the golden-set exception.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

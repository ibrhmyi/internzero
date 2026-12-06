import base64
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


CHECK = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "check_privacy.py"


class PrivacyCheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.git("init", "--quiet")
        self.fixture = self.root / "fixture.md"

    def git(self, *args):
        return subprocess.run(("git", *args), cwd=self.root, check=True, capture_output=True)

    def scan(self, *args):
        return subprocess.run(
            (sys.executable, str(CHECK), *args), cwd=self.root, capture_output=True, text=True, timeout=5
        )

    def test_accepts_reserved_domains_in_the_index_not_the_worktree(self):
        self.fixture.write_text("one@EXAMPLE.com two@mx.example.org three@startup.test\n", encoding="utf-8")
        self.git("add", "fixture.md")
        self.fixture.write_text("person@" + "unreserved.dev", encoding="utf-8")
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_non_reserved_domains_without_echoing_the_address(self):
        address = "person@" + "example.com.unreserved.dev"
        self.fixture.write_text("Contact " + address + ".", encoding="utf-8")
        self.git("add", "fixture.md")
        self.fixture.write_text("person@example.com", encoding="utf-8")
        for args in ((), ("--all",)):
            with self.subTest(args=args):
                result = self.scan(*args)
                self.assertEqual(result.returncode, 1)
                self.assertIn("'fixture.md': non-reserved email address", result.stderr)
                self.assertNotIn(address, result.stderr)

    def test_rejects_unicode_domain(self):
        self.fixture.write_text("student@" + "café.dev", encoding="utf-8")
        self.git("add", "fixture.md")
        self.assertEqual(self.scan().returncode, 1)

    def test_accepts_unicode_subdomain_of_reserved_domain(self):
        self.fixture.write_text("student@" + "café.example.org", encoding="utf-8")
        self.git("add", "fixture.md")
        self.assertEqual(self.scan().returncode, 0)

    def test_rejects_bom_encoded_utf16(self):
        for bom, encoding in ((b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be")):
            with self.subTest(encoding=encoding):
                address = "student@" + "unreserved.dev"
                self.fixture.write_bytes(bom + address.encode(encoding))
                self.git("add", "fixture.md")
                result = self.scan()
                self.assertEqual(result.returncode, 1)
                self.assertNotIn(address, result.stderr)

    def test_large_inline_base64_finishes(self):
        payload = base64.b64encode(b"image" * 300_000)
        self.fixture.write_bytes(b'<image href="data:image/png;base64,' + payload + b'"/>')
        self.git("add", "fixture.md")
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_accepts_dotted_action_pin(self):
        self.fixture.write_text("uses: actions/checkout@v4.1.1", encoding="utf-8")
        self.git("add", "fixture.md")
        self.assertEqual(self.scan().returncode, 0)

    def test_rejects_an_address_in_an_archive_filename(self):
        address = "student@" + "unreserved.dev"
        archive = self.root / (address + ".7z")
        archive.write_bytes(b"no address in content")
        self.git("add", archive.name)
        for args in ((), ("--all",)):
            with self.subTest(args=args):
                result = self.scan(*args)
                self.assertEqual(result.returncode, 1)
                self.assertIn("[path redacted]", result.stderr)
                self.assertNotIn(address, result.stderr)

    def test_only_the_root_golden_dataset_file_can_contain_published_addresses(self):
        address = "student@" + "unreserved.dev"
        golden = self.root / "evals/golden"
        golden.mkdir(parents=True)
        (golden / "cases.json").write_text(json.dumps([
            {"domain": "unreserved.dev", "expected": {"email": address}},
        ]), encoding="utf-8")
        self.git("add", "evals/golden/cases.json")
        for args in ((), ("--all",)):
            self.assertEqual(self.scan(*args).returncode, 0)

        outside = ("evals/golden/run.py", "evals/golden/extra.json", "evals/golden-extra/cases.json",
                   "nested/evals/golden/cases.json", "evals/golden.json")
        for relative in outside:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(address, encoding="utf-8")
        (golden / "link").symlink_to(address)
        (golden / (address + ".7z")).write_bytes(b"")
        self.git("add", "--", *outside, "evals/golden")
        for args in ((), ("--all",)):
            with self.subTest(args=args):
                result = self.scan(*args)
                self.assertEqual(result.returncode, 1)
                for path in (*outside, "evals/golden/link"):
                    self.assertIn(f"'{path}': non-reserved email address", result.stderr)
                self.assertIn("[path redacted]", result.stderr)
                self.assertNotIn(address, result.stderr)

    def test_golden_dataset_exempts_only_the_expected_address_on_that_records_domain(self):
        allowed = "founder@" + "unreserved.dev"
        other = "student@" + "other.dev"
        entries = [{"domain": "unreserved.dev", "expected": {"email": allowed}},
                   {"domain": "other.dev", "expected": {"email": other}}]
        dataset = self.root / "evals/golden/cases.json"
        dataset.parent.mkdir(parents=True)
        examples = {
            "wrong record": json.dumps([{"domain": "unreserved.dev", "expected": {"email": other}}, entries[1]]),
            "unexpected field": json.dumps([{**entries[0], "notes": allowed}]),
            "JSON escape": json.dumps([{**entries[0], "notes": other}]).replace("@", r"\u0040"),
            "duplicate key": '[{"domain":"unreserved.dev","expected":{"email":'
                             + json.dumps(other) + ',"email":' + json.dumps(allowed) + "}}]",
        }
        for name, contents in examples.items():
            with self.subTest(name=name):
                dataset.write_text(contents, encoding="utf-8")
                self.git("add", "evals/golden/cases.json")
                for args in ((), ("--all",)):
                    result = self.scan(*args)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("'evals/golden/cases.json':", result.stderr)
                    self.assertNotIn(allowed, result.stderr)
                    self.assertNotIn(other, result.stderr)

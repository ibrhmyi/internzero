import contextlib
import io
import unittest
from unittest.mock import patch

from scripts import doctor


class NamesOnly(dict):
    def __getitem__(self, key):
        raise AssertionError("doctor must not read environment values")


class DoctorTests(unittest.TestCase):
    def check(self, **env):
        output = io.StringIO()
        with patch.object(doctor.os, "environ", NamesOnly(env)), contextlib.redirect_stdout(output):
            doctor.main()
        return output.getvalue()

    def test_no_api_keys(self):
        self.assertEqual(self.check(PATH="/bin", OTHER_API_KEY="sentinel-secret"), "")

    def test_only_present_key_names_and_how_to_unset_them(self):
        names = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")
        for name in names:
            with self.subTest(name=name):
                output = self.check(**{name: "sentinel-secret"})
                self.assertIn(f"Warning: {name} is set", output)
                self.assertIn("paid API billing", output)
                self.assertIn(f"unset {name}", output)
                self.assertNotIn("sentinel-secret", output)
                for other in set(names) - {name}:
                    self.assertNotIn(other, output)

    def test_empty_but_set_key(self):
        self.assertIn("unset GEMINI_API_KEY", self.check(GEMINI_API_KEY=""))

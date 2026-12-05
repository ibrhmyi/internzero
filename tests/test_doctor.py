import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from skills.internzero.scripts import doctor


class NamesOnly(dict):
    def __getitem__(self, key):
        raise AssertionError("doctor must not read environment values")


class DoctorTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name) / "home"
        self.project = Path(directory.name) / "project"

    def write(self, root, relative, content):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def check(self, project=None, **env):
        output = io.StringIO()
        with (patch.object(doctor.os, "environ", NamesOnly(env)),
              patch.object(Path, "home", return_value=self.home),
              patch.object(Path, "cwd", return_value=self.project),
              contextlib.redirect_stdout(output)):
            doctor.main(project)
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

    def test_saved_keys_identify_the_file_and_key_not_the_value(self):
        configs = (
            (self.home, ".gemini/.env", "# GOOGLE_API_KEY=ignored\nGEMINI_API_KEY=sentinel-secret",
             "GEMINI_API_KEY (line 2)"),
            (self.project, ".gemini/.env", 'export GOOGLE_API_KEY="sentinel-secret"', "GOOGLE_API_KEY (line 1)"),
            (self.home, ".claude/settings.json", '{"env":{"ANTHROPIC_API_KEY":"sentinel-secret"}}',
             "env.ANTHROPIC_API_KEY"),
            (self.project, ".claude/settings.local.json", '{"apiKeyHelper":"sentinel-secret"}', "apiKeyHelper"),
            (self.home, ".codex/auth.json", '{"OPENAI_API_KEY":"sentinel-secret"}', "OPENAI_API_KEY"),
            (self.home, ".codex/config.toml", 'OPENAI_API_KEY = "sentinel-secret"', "OPENAI_API_KEY (line 1)"),
        )
        for root, file, content, key in configs:
            path = self.write(root, file, content)
            self.assertIn(f"Remove {key} from {path}", self.check())
        self.assertNotIn("sentinel-secret", self.check())

    def test_oauth_and_mentions_of_keys_do_not_warn(self):
        self.write(self.home, ".codex/auth.json", '{"auth_mode":"chatgpt","OPENAI_API_KEY":null}')
        self.write(self.home, ".gemini/.env", "# GEMINI_API_KEY=comment\nOTHER=GOOGLE_API_KEY=embedded")
        self.write(self.project, ".claude/settings.json",
                   r'{"someValue":"\"apiKeyHelper\": \"not-a-setting\"","ANTHROPIC_API_KEY":"wrong-location"}')
        self.assertEqual(self.check(), "")

    def test_explicit_project_overrides_current_directory(self):
        other = self.project.parent / "other"
        path = self.write(other, ".gemini/.env", "GOOGLE_API_KEY=sentinel-secret")
        self.assertIn(f"Remove GOOGLE_API_KEY (line 1) from {path}", self.check(project=other))
        self.assertEqual(self.check(), "")

    def test_nonregular_config_files_are_ignored(self):
        other = self.project / ".gemini/.env"
        other.mkdir(parents=True)
        self.assertEqual(self.check(), "")
        if hasattr(os, "mkfifo"):
            other.rmdir()
            os.mkfifo(other)
            self.assertEqual(self.check(), "")

    def test_symlinked_settings_file_is_detected(self):
        real = self.write(self.home, "dotfiles/settings.json", '{"apiKeyHelper":"sentinel-secret"}')
        link = self.home / ".claude/settings.json"
        link.parent.mkdir()
        link.symlink_to(real)
        output = self.check()
        self.assertIn(f"Remove apiKeyHelper from {link}", output)
        self.assertNotIn("sentinel-secret", output)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "Requires named pipes")
    def test_symlink_to_fifo_is_not_opened(self):
        link = self.project / ".gemini/.env"
        link.parent.mkdir(parents=True)
        target = self.project / "pipe"
        os.mkfifo(target)
        link.symlink_to(target)
        with patch.object(doctor.os, "open", side_effect=AssertionError("opened a FIFO")):
            self.assertEqual(self.check(), "")

    def test_config_read_is_capped_at_64_kib(self):
        prefix = "#" * (64 * 1024 - 1) + "\n"
        config = self.write(self.home, ".gemini/.env", prefix + "GEMINI_API_KEY=sentinel-secret")
        self.assertEqual(doctor.read_config(config), prefix)
        self.assertEqual(self.check(), "")

    def test_config_search_stops_at_git_root(self):
        outer = self.project.parent
        inner = self.project / "src" / "pkg"
        inner.mkdir(parents=True)
        self.write(self.project, ".git", "gitdir: /tmp/fictional-worktree")
        root_config = self.write(self.project, ".gemini/.env", "GOOGLE_API_KEY=sentinel-secret")
        parent_config = self.write(inner.parent, ".claude/settings.local.json",
                                   '{"env":{"ANTHROPIC_API_KEY":"sentinel-secret"}}')
        above_repo = self.write(outer, ".claude/settings.json", '{"apiKeyHelper":"sentinel-secret"}')
        result = self.check(project=inner)
        self.assertIn(f"Remove GOOGLE_API_KEY (line 1) from {root_config}", result)
        self.assertIn(f"Remove env.ANTHROPIC_API_KEY from {parent_config}", result)
        self.assertNotIn(str(above_repo), result)

    def test_config_search_continues_through_parents_outside_git(self):
        outer = self.project.parent
        self.project.mkdir()
        config = self.write(outer, ".gemini/.env", "GEMINI_API_KEY=sentinel-secret")
        self.assertIn(f"Remove GEMINI_API_KEY (line 1) from {config}", self.check())

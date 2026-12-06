import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from skills.internzero.scripts import build, signals, verify
from examples.persona.demo import company_record


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
ENGINE = SKILLS / "internzero"
EXPECTED = {"internzero", "find-startups", "founder-email", "write-note", "proof", "warm-paths", "replies"}
GUARD = "Never send, reply or forward a message on the student's behalf. The student presses send."
ACTION = re.compile(
    r"\b(?:send(?:s|ing)?|repl(?:y|ies|ying)|forward(?:s|ing)?)\b"
    r"|(?:gmail|email|messages?|drafts?)[.:/_-]?(?:send|reply|forward)"
    r"|(?:send|reply|forward)[.:/_-]?(?:gmail|email|messages?|drafts?)",
    re.IGNORECASE,
)
MAIL_PROBING = (
    r"smtplib|SMTP_SSL|<SMTP[[:space:]]*\(|smtps?://"
    r"|<(VRFY|EXPN)>|<(RCPT[[:space:]]+TO|MAIL[[:space:]]+FROM)>"
    r"|starttls[[:space:]]*\(|(telnet|netcat|nc|openssl)[[:space:]].*[[:space:]](25|465|587)([[:space:]]|$)"
    r"|socket\.(connect|create_connection).*[^0-9](25|465|587)([^0-9]|$)"
)

TRIGGERS = {
    "internzero": (
        "Here's my resume, find me 5 startups to email.",
        "Help me find an internship at a startup with no posting.",
    ),
    "find-startups": (
        "Can you find startups with recent signals in developer tools?",
        "Please shortlist startup targets that are hiring.",
    ),
    "founder-email": (
        "Could you verify a founder email before I use it?",
        "I have a candidate address; check address provenance.",
    ),
    "write-note": (
        "I'm done in the view, review my rewrites.",
        "Help me write a founder note about their local dev tools.",
        "I already contacted them; draft a follow-up.",
    ),
    "proof": (
        "I have one evening; help me plan a proof project.",
        "Could you review an artifact link?",
    ),
    "warm-paths": (
        "Read Connections.csv and see if I know the founder.",
        "Can we check a warm path into this team?",
    ),
    "replies": (
        "Help me turn a response into a referral.",
        "Can you classify a pasted response from this CTO?",
    ),
}
OFF_TOPIC = (
    "Send a note and track whether they open it.",
    "Bulk apply to every engineering job on LinkedIn.",
    "Tailor my resume to this job posting.",
    "Automatically reply to new Gmail messages.",
)


def metadata(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"{path.name}: missing YAML frontmatter")
    end = lines.index("---", 1)
    fields = {}
    for line in lines[1:end]:
        key, delimiter, value = line.partition(": ")
        if not delimiter or key in fields or not value.strip() or ": " in value or " #" in value:
            raise ValueError(f"{path.parent.name}: malformed or duplicate frontmatter field")
        fields[key] = value
    return fields, "\n".join(lines[end + 1:])


def prompt_words(text):
    return " " + " ".join(re.findall(r"[\w']+", text.casefold())) + " "


def matching_skills(prompt, descriptions):
    return {
        name for name, description in descriptions.items()
        if any(prompt_words(example) in prompt_words(prompt) for example in re.findall(r'"([^"]+)"', description))
    }


def has_delivery_instruction(text):
    rest = text.replace(GUARD, "").replace("`replies`", "")
    rest = re.sub(r"^(?:name: |# )replies$", "", rest, flags=re.MULTILINE)
    return bool(ACTION.search(rest))


class SkillEval(unittest.TestCase):
    def setUp(self):
        self.paths = sorted(SKILLS.glob("*/SKILL.md"))
        self.assertEqual({path.parent.name for path in self.paths}, EXPECTED)

    def test_agent_skills_frontmatter_and_structure(self):
        for path in self.paths:
            with self.subTest(skill=path.parent.name):
                fields, body = metadata(path)
                self.assertLessEqual({"name", "description"}, set(fields))
                self.assertLessEqual(set(fields), {"name", "description", "allowed-tools"})
                name, description = fields["name"], fields["description"]
                self.assertEqual(name, path.parent.name)
                self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertLessEqual(len(name), 64)
                self.assertTrue(0 < len(description) <= 1024)
                self.assertTrue(body.strip().startswith(f"# {name}\n"))

    def test_pre_approved_commands_are_engine_scripts_and_never_delete(self):
        rule = re.compile(r'Bash\(python3 "\$\{CLAUDE_SKILL_DIR\}(/\.\./internzero)?/scripts/([a-z]+\.py)"(?: ([^)]*))?\)')
        scripts = {path.name for path in (ENGINE / "scripts").glob("*.py")}
        for path in self.paths:
            with self.subTest(skill=path.parent.name):
                allowed = metadata(path)[0].get("allowed-tools", "")
                matches = list(rule.finditer(allowed))
                self.assertTrue(matches)
                self.assertEqual(rule.sub("", allowed).strip(), "")
                for match in matches:
                    sibling, script, args = match.groups()
                    self.assertEqual(bool(sibling), path.parent != ENGINE)
                    self.assertIn(script, scripts)
                    if script == "build.py":
                        self.assertIn(args, (None, "--check", "--recheck-ready", "stats",
                                             "mark *", "review *", "block *", "rewrite *"))

    def test_companion_skills_stop_if_the_bundled_engine_is_missing(self):
        instruction = ("If the sibling `internzero` skill's `scripts/` directory can't be found, stop "
                       "and tell the student to run `npx skills add ibrhmyi/internzero` and install all skills. "
                       "Do not improvise without the scripts.")
        for path in self.paths:
            if path.parent != ENGINE:
                with self.subTest(skill=path.parent.name):
                    self.assertIn(instruction, metadata(path)[1].splitlines()[:5])

    def test_internzero_skill_carries_a_standalone_engine(self):
        persona = ROOT / "examples/persona"
        with tempfile.TemporaryDirectory() as scratch:
            project = Path(scratch)
            installed = project / ".claude/skills/internzero"
            shutil.copytree(ENGINE, installed, ignore=shutil.ignore_patterns("__pycache__"))
            home = project / "home"
            workspace = home / ".internzero"
            (workspace / "companies").mkdir(parents=True)
            shutil.copyfile(persona / "profile.md", workspace / "profile.md")
            item = json.loads((persona / "companies.json").read_text(encoding="utf-8"))[0]
            (workspace / "companies" / f"{item['slug']}.json").write_text(
                json.dumps(company_record(item)), encoding="utf-8")
            env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
            for command in (("build.py", "--check"), ("lint.py", item["slug"])):
                with self.subTest(command=command):
                    result = subprocess.run([sys.executable, f"scripts/{command[0]}", *command[1:]],
                                            cwd=installed, env=env, capture_output=True,
                                            encoding="utf-8", timeout=10)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_script_help_never_writes_workspace_files(self):
        with tempfile.TemporaryDirectory() as scratch:
            home = Path(scratch)
            workspace = home / ".internzero"
            workspace.mkdir()
            (workspace / "config.json").write_text("invalid JSON", encoding="utf-8")
            env = dict(os.environ, HOME=scratch, USERPROFILE=scratch, PYTHONDONTWRITEBYTECODE="1")
            for script in sorted((ENGINE / "scripts").glob("*.py")):
                for flag in ("--help", "-h"):
                    with self.subTest(script=script.name, flag=flag):
                        result = subprocess.run([sys.executable, str(script), flag], cwd=home, env=env,
                                                capture_output=True, encoding="utf-8", timeout=10)
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        self.assertTrue(result.stdout.strip())
                        self.assertEqual(list(workspace.iterdir()), [workspace / "config.json"])

    def test_supported_prompts_trigger_exactly_one_skill(self):
        descriptions = {path.parent.name: metadata(path)[0]["description"] for path in self.paths}
        self.assertEqual(set(TRIGGERS), EXPECTED)
        for name, prompts in TRIGGERS.items():
            for prompt in prompts:
                with self.subTest(prompt=prompt):
                    self.assertEqual(matching_skills(prompt, descriptions), {name})

    def test_unsupported_prompts_do_not_match(self):
        descriptions = {path.parent.name: metadata(path)[0]["description"] for path in self.paths}
        for prompt in OFF_TOPIC:
            with self.subTest(prompt=prompt):
                self.assertEqual(matching_skills(prompt, descriptions), set())

    def test_no_send_reply_or_forward_instructions(self):
        for path in self.paths:
            with self.subTest(skill=path.parent.name):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(text.count(GUARD), 1)
                self.assertFalse(has_delivery_instruction(text))

    def test_delivery_guard_detects_affirmative_instructions(self):
        for instruction in (
            "Send the finished note.", "Reply to the thread.", "Forward the note.",
            "Call gmail.send", "Use gmailReply", "Use messages/forward",
        ):
            with self.subTest(instruction=instruction):
                self.assertTrue(has_delivery_instruction(GUARD + "\n" + instruction))
        self.assertFalse(has_delivery_instruction(GUARD + "\nPrepare a private draft."))

    def test_python_commands_do_not_execute_scripts_directly(self):
        bare_command = re.compile(r"^(?:\./)?scripts/[\w-]+\.py(?:\s|$)")
        for path in self.paths:
            body = metadata(path)[1]
            inline = re.findall(r"`([^`\n]+)`", body)
            fenced = re.findall(r"```(?:sh|bash|shell)\n(.*?)```", body, re.DOTALL)
            commands = [span for span in inline if " " in span]
            commands.extend(line.strip() for block in fenced for line in block.splitlines())
            with self.subTest(skill=path.parent.name):
                self.assertFalse(any(bare_command.match(command) for command in commands))

    def test_founder_email_example_runs_through_verify(self):
        body = metadata(SKILLS / "founder-email" / "SKILL.md")[1]
        example = json.loads(re.search(r"```json\n(.*?)```", body, re.DOTALL).group(1))
        command = re.search(r"`(python3 scripts/verify\.py <slug>)`", body).group(1).split()
        slug = "sample-research"
        with tempfile.TemporaryDirectory() as home, patch.object(build, "ROOT", Path(home) / ".internzero"):
            path = build.workspace_path(f"companies/{slug}.json")
            path.parent.mkdir(parents=True)
            build.save({**example, "slug": slug, "_path": path})
            with (patch.object(sys, "argv", [command[1], slug]),
                  patch.object(signals, "page_emails", return_value=["founders@example.org"]),
                  patch.object(verify, "has_mx", return_value=True),
                  contextlib.redirect_stdout(io.StringIO())):
                verify.main()
            guess, alias = build.load()[0]["contacts"]
            self.assertEqual((guess["deliverability"], guess["deliverability_source"]), ("guess", "https://example.org"))
            self.assertEqual((alias["deliverability"], alias["deliverability_source"]),
                             ("verified", "https://example.org/team"))

    def test_automatic_responses_do_not_use_the_human_recording_path(self):
        body = metadata(SKILLS / "replies" / "SKILL.md")[1]
        auto = re.search(r"\*\*Automatic or out of office:\*\*(.*?)(?=\n-)", body, re.DOTALL)
        self.assertIsNotNone(auto)
        self.assertIn("mark <slug> AUTO_REPLIED", auto[1])
        self.assertIn("stops follow-ups without counting a human response", auto[1])
        self.assertIn("Do not mark `REPLIED`", auto[1])
        dispatch = re.search(r"Only for a confirmed human response, record it with `python3 scripts/build.py mark <slug> REPLIED`", body)
        self.assertIsNotNone(dispatch)
        self.assertLess(auto.end(), dispatch.start())
        self.assertIn("including an automatic or\nout-of-office notice", metadata(SKILLS / "write-note" / "SKILL.md")[1])

    def test_proof_requires_the_explicit_saved_artifact_check_before_a_draft_uses_it(self):
        proof = metadata(SKILLS / "proof" / "SKILL.md")[1]
        note = metadata(SKILLS / "write-note" / "SKILL.md")[1]
        for rung in (1, 2, 3):
            self.assertIn(f"**Rung {rung}", proof)
        self.assertIn("`python3 scripts/proof.py <slug>`", proof)
        self.assertIn("only if the command records its link as working", proof)
        self.assertIn("Lint only reads the saved check", note)

    def test_warm_paths_runs_the_offline_matcher_and_offers_a_two_line_draft_after_confirmation(self):
        warm = metadata(SKILLS / "warm-paths" / "SKILL.md")[1]
        for detail in ("Who do you know there?", "~/.internzero/Connections.csv",
                       "python3 scripts/connections.py <slug>", "never opens profile URLs",
                       "until the student confirms it", "exactly two lines of draft text"):
            self.assertIn(detail, warm)

    def test_reply_coach_has_one_draft_route_per_human_outcome_and_no_opt_out_draft(self):
        reply = metadata(SKILLS / "replies" / "SKILL.md")[1]
        self.assertIn("pick exactly one", reply)
        self.assertRegex(reply, r"\*\*Interested[^*]+\*\* propose one specific 15-minute slot")
        self.assertRegex(reply, r"(?s)\*\*Not the right person[^*]+\*\* ask, “Would you pass this along to the engineering\s+lead\?”")
        self.assertIn("Who else would you suggest I talk to?", reply)
        self.assertIn("honor the opt-out without a draft", reply)

    def test_grep_finds_no_mail_probing(self):
        result = subprocess.run(
            ["grep", "-rInEi", "--include=*.py", "--include=SKILL.md", MAIL_PROBING, "scripts", "skills"],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 1, "grep found mail-probing primitives or failed")

    def test_workspace_cannot_push_and_engine_refuses_git_workspaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            workspace = home / ".internzero"
            workspace.mkdir()
            remote = home / "remote.git"
            env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
            env.update(HOME=str(home), LC_ALL="C")

            def run(*command, cwd=home):
                return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=10)

            self.assertEqual(run("git", "init", "--bare", str(remote)).returncode, 0)
            self.assertEqual(run(sys.executable, str(ENGINE / "scripts/build.py"), "--check").returncode, 0)
            pushed = run("git", "push", remote.as_uri(), "HEAD:refs/heads/student-data", cwd=workspace)
            self.assertNotEqual(pushed.returncode, 0)
            self.assertIn("not a git repository", pushed.stderr)
            self.assertEqual(run("git", "for-each-ref", cwd=remote).stdout, "")

            self.assertEqual(run("git", "init", cwd=workspace).returncode, 0)
            refused = run(sys.executable, str(ENGINE / "scripts/build.py"), cwd=workspace)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("outside any Git workspace", refused.stderr)
            self.assertFalse((workspace / "pipeline.csv").exists())

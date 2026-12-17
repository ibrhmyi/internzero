"""Install the checkout into an isolated Claude Code project and replay the persona."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        sys.exit(message)


def main():
    with tempfile.TemporaryDirectory(prefix="internzero-install-") as scratch:
        project = Path(scratch).resolve() / "project"
        home = project.parent / "home"
        project.mkdir()
        home.mkdir()
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), DISABLE_TELEMETRY="1",
                   PYTHONNOUSERSITE="1")
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONHOME", None)

        subprocess.run(
            ["npx", "--yes", "skills@1.10.1", "add", str(ROOT), "--agent", "claude-code",
             "--skill", "*", "--yes", "--copy"],
            cwd=project, env=env, check=True,
        )
        host = project / ".claude"
        skills = host / "skills"
        for source in sorted((ROOT / "skills").glob("*/SKILL.md")):
            installed = skills / source.parent.name / "SKILL.md"
            require(installed.is_file() and installed.resolve() == installed,
                    f"Missing installed copy: {installed}")

        engine = skills / "internzero/scripts/build.py"
        require(engine.is_file() and engine.resolve() == engine, f"Missing bundled engine: {engine}")
        subprocess.run([sys.executable, "scripts/build.py"], cwd=engine.parents[1], env=env, check=True)
        require((home / ".internzero/today.md").is_file(), "Bundled engine did not write its queue")

        # The demo resolves skills/ relative to its own root. Stage only its entry point and inputs.
        persona = host / "examples/persona"
        persona.mkdir(parents=True)
        for name in ("demo.py", "companies.json", "profile.md"):
            shutil.copyfile(ROOT / "examples/persona" / name, persona / name)
        result = subprocess.run(
            [sys.executable, "-m", "examples.persona.demo"],
            cwd=host, env=env, check=True, stdout=subprocess.PIPE, text=True, encoding="utf-8",
        )
        print(result.stdout, end="")
        require(sum(line.startswith("Ready | ") for line in result.stdout.splitlines()) == 5,
                "Expected five ready persona drafts")
        require(re.search(r"Fixture input estimate: [\d,]+ tokens \(no model used\)", result.stdout),
                "Expected a fixture token estimate")
        require("Queue: 0 contacted · 0 replied · 5 ready · 0 follow-ups due" in result.stdout
                and "Drafts only." in result.stdout, "Expected an unsent queue of five drafts")
        print("Installed-artifact smoke test passed.")


if __name__ == "__main__":
    main()

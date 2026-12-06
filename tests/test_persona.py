import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PersonaTest(unittest.TestCase):
    def test_replay_runs_ready_gate_and_does_not_report_contacting_anyone(self):
        result = subprocess.run([sys.executable, "-m", "examples.persona.demo"], cwd=ROOT,
                                capture_output=True, text=True, check=True, timeout=15)
        self.assertEqual(sum(line.startswith("Ready | ") for line in result.stdout.splitlines()), 5)
        self.assertRegex(result.stdout, r"Fixture input estimate: [\d,]+ tokens \(no model used\)")
        self.assertIn("0 contacted", result.stdout)
        self.assertIn("Drafts only.", result.stdout)

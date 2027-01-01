"""Offline replays for the public DL-RES-008 records."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

STUDY = Path(__file__).resolve().parents[1] / "studies/DL-RES-008-governance-is-all-you-need"


class HandoffTests(unittest.TestCase):
    def test_replays(self):
        manifest = json.loads((STUDY / "REPRODUCIBILITY_MANIFEST.json").read_bytes())
        entries = {c["result"]: c for c in manifest["controls"]}
        expected = (
            "monitor",
            "compression",
            "git_trial",
            "observations",
            "estate",
            "formal_extensions",
            "scaling_model",
            "decapod_lifecycle",
        )
        self.assertEqual(set(entries), {f"reproduction/{key}.json" for key in expected})
        for key in expected:
            with self.subTest(control=key):
                output = f"reproduction/{key}.json"
                record = entries[output]
                program = (STUDY / output).with_suffix(".py")
                for file, label in [(program, "source_sha256"), (STUDY / output, "result_sha256")]:
                    self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), record[label])
                run = subprocess.run([sys.executable, "-I", "-B", str(program), "--check"],
                                     cwd=STUDY, capture_output=True, timeout=120, text=True)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

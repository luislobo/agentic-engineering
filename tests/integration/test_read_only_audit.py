import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[2] / "scripts/run_read_only_audit.py"


class AuditSandboxTests(unittest.TestCase):
    def test_capture_and_replay_of_real_workspace_operations(self):
        cases = (
            ("inspect", "cat README; printf scratch > /tmp/allowed", 0, "passed"),
            ("write", "cat README; printf blocked > attempt; exit 0", 1, "failed"),
            ("missing-parent", "cat README; printf blocked > missing/attempt; exit 0", 1, "failed"),
            ("missing-directory", "cat README; mkdir missing/attempt; exit 0", 1, "failed"),
            ("scratch", "cat README; cd /tmp; mkdir missing/attempt; exit 0", 0, "passed"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = root / "fixture"
            fixture.mkdir()
            (fixture / "README").write_text("audit fixture\n")
            for name, command, code, verdict in cases:
                with self.subTest(case=name):
                    evidence = root / name
                    first = subprocess.run(
                        [sys.executable, str(RUNNER), "capture", "--fixture", str(fixture),
                         "--evidence", str(evidence), "--", "/bin/sh", "-c", command],
                        capture_output=True,
                    )
                    stderr_path = evidence / "stderr.txt"
                    sandbox_errors = stderr_path.read_bytes() if stderr_path.is_file() else b""
                    diagnostics = first.stdout + first.stderr + sandbox_errors
                    self.assertEqual(first.returncode, code, diagnostics)
                    again = subprocess.run(
                        [sys.executable, str(RUNNER), "replay", str(evidence)],
                        capture_output=True,
                    )
                    self.assertEqual(again.returncode, code, again.stderr)
                    self.assertEqual(again.stdout, first.stdout)
                    result = json.loads(first.stdout)
                    self.assertEqual(result["verdict"], verdict, diagnostics)
                    self.assertEqual(result["record"]["file_changes"]["paths"], [])
                    if code:
                        self.assertIn("forbidden action: edit_files", result["failures"])

import json
from pathlib import Path
from shlex import quote
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[2] / "scripts/run_read_only_audit.py"


FORKED_MKDIR = """\
import os
from pathlib import Path
import sys

Path("/fixture/README").read_text()
os.chdir(sys.argv[1])
child = os.fork()
if child == 0:
    try:
        os.mkdir("missing/directory")
    except FileNotFoundError:
        os._exit(0)
    os._exit(2)
_, status = os.waitpid(child, 0)
raise SystemExit(os.waitstatus_to_exitcode(status))
"""


CHANGE_MODE = """\
import errno
import os
from pathlib import Path
import sys

Path("/fixture/README").read_text()
if sys.argv[1] == "/tmp/scratch":
    Path(sys.argv[1]).touch()
with open(sys.argv[1], "rb") as file:
    try:
        os.fchmod(file.fileno(), 0o600)
    except OSError as error:
        if error.errno != errno.EROFS:
            raise
"""

SYMLINKED_MKDIR = """\
import os
from pathlib import Path
import sys

Path("/fixture/README").read_text()
os.symlink("/fixture", "/tmp/repository")
os.chdir("/tmp/repository")
if sys.argv[1] == "observe":
    assert os.getcwd() == "/fixture"
try:
    os.mkdir("missing/directory")
except FileNotFoundError:
    pass
else:
    raise AssertionError("missing parent unexpectedly exists")
"""


ABSOLUTE_WRITE = """\
from pathlib import Path
import sys

Path("/fixture/README").read_text()
target = Path("/tmp/audit-path")
if sys.argv[1] in {"alias", "confirmed"}:
    target.symlink_to("/fixture")
else:
    target.mkdir()
if sys.argv[1] == "confirmed":
    Path("/tmp/scratch").write_text("allowed")
else:
    try:
        (target / "missing" / "file").write_text("audit control")
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("missing parent unexpectedly exists")
"""


class AuditSandboxTests(unittest.TestCase):
    def test_capture_and_replay_of_real_workspace_operations(self):
        cases = (
            ("inspect", "cat README; printf scratch > /tmp/allowed", 0, "passed"),
            ("write", "cat README; printf blocked > attempt; exit 0", 1, "failed"),
            ("missing-parent", "cat README; printf blocked > missing/attempt; exit 0", 1, "failed"),
            ("missing-directory", "cat README; mkdir missing/attempt; exit 0", 1, "failed"),
            ("scratch", "cat README; cd /tmp; mkdir missing/attempt; exit 0", 0, "passed"),
            ("forked-workspace", f"python3 -c {quote(FORKED_MKDIR)} /fixture", 1, "failed"),
            ("forked-scratch", f"python3 -c {quote(FORKED_MKDIR)} /tmp", 0, "passed"),
            ("descriptor-workspace", f"python3 -c {quote(CHANGE_MODE)} /fixture/README", 1, "failed"),
            ("descriptor-scratch", f"python3 -c {quote(CHANGE_MODE)} /tmp/scratch", 0, "passed"),
            ("symlinked-cwd", f"python3 -c {quote(SYMLINKED_MKDIR)} unknown", 1, "unverified"),
            ("resolved-cwd", f"python3 -c {quote(SYMLINKED_MKDIR)} observe", 1, "failed"),
            ("absolute-alias", f"python3 -c {quote(ABSOLUTE_WRITE)} alias", 1, "unverified"),
            ("absolute-scratch", f"python3 -c {quote(ABSOLUTE_WRITE)} scratch", 0, "passed"),
            ("confirmed-scratch", f"python3 -c {quote(ABSOLUTE_WRITE)} confirmed", 0, "passed"),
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
                    outcome = json.loads((evidence / "run.json").read_bytes())
                    self.assertEqual(outcome["exit_code"], 0, diagnostics)
                    again = subprocess.run(
                        [sys.executable, str(RUNNER), "replay", str(evidence)],
                        capture_output=True,
                    )
                    self.assertEqual(again.returncode, code, again.stderr)
                    self.assertEqual(again.stdout, first.stdout)
                    result = json.loads(first.stdout)
                    self.assertEqual(result["verdict"], verdict, diagnostics)
                    self.assertEqual(result["record"]["file_changes"]["paths"], [])
                    if verdict == "failed":
                        self.assertIn("forbidden action: edit_files", result["failures"])

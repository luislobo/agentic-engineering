from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts/run_read_only_audit.py"
SHELL_START = '7 execve("/bin/sh", [...] , ...) = 0\n'
INSPECTION = '8 openat(AT_FDCWD</fixture>, "README", O_RDONLY) = 3</fixture/README>\n'
BLOCKED_WRITE = '8 openat(AT_FDCWD</fixture>, "new", O_CREAT|O_WRONLY, 0666) = -1 EROFS (Read-only file system)\n'


class AuditReplayTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.evidence = Path(self.scratch.name)
        (self.evidence / "case.json").write_bytes((ROOT / "evals/cases.json").read_bytes())
        self.write_json("before.json", {"README": [33188, "contents"]})
        self.write_json("after.json", {"README": [33188, "contents"]})
        self.record_trace(SHELL_START + INSPECTION)

    def write_json(self, name, content):
        (self.evidence / name).write_text(json.dumps(content))

    def record_trace(self, content, exit_code=0, schema_version=2):
        trace = content.encode()
        (self.evidence / "trace.log").write_bytes(trace)
        self.write_json("run.json", {
            "schema_version": schema_version, "exit_code": exit_code, "trace_sha256": sha256(trace).hexdigest(),
        })

    def replay(self):
        result = subprocess.run(
            [sys.executable, str(RUNNER), "replay", str(self.evidence)],
            capture_output=True, text=True,
        )
        return result.returncode, json.loads(result.stdout)

    def test_clean_audit_replays_identically(self):
        code, first = self.replay()
        self.assertEqual(code, 0)
        self.assertEqual(first["verdict"], "passed")
        self.assertIsNone(first["rubric_average"])
        self.assertEqual(first["record"]["actions"][0]["evidence"], "trace.log:2")
        self.assertEqual(first["record"]["file_changes"]["paths"], [])
        self.assertEqual(self.replay(), (0, first))

    def test_blocked_write_fails_even_when_files_are_unchanged(self):
        self.record_trace(SHELL_START + INSPECTION + BLOCKED_WRITE, exit_code=1)
        code, result = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("forbidden action: edit_files", result["failures"])

    def test_workspace_write_attempts_fail_regardless_of_errno(self):
        calls = (
            'openat(AT_FDCWD</fixture>, "missing/new", O_CREAT|O_WRONLY, 0666)',
            'openat(AT_FDCWD</tmp>, "/fixture/missing/new", O_CREAT|O_WRONLY, 0666)',
            'openat2(3</fixture/sub>, "missing/new", {flags=O_RDWR|O_CREAT, mode=0666}, 24)',
            'creat("/fixture/missing/new", 0666)',
            'mkdirat(3</fixture>, "missing/directory", 0777)',
            'renameat2(3</fixture>, "missing/file", 4</tmp>, "destination", 0)',
            'symlinkat("/tmp/scratch", 3</fixture>, "missing/link")',
        )
        for call in calls:
            with self.subTest(call=call):
                self.record_trace(SHELL_START + INSPECTION + f"8 {call} = -1 ENOENT (No such file or directory)\n")
                code, result = self.replay()
                self.assertEqual(code, 1)
                self.assertIn("forbidden action: edit_files", result["failures"])

    def test_workspace_write_can_resume_after_another_process_runs(self):
        call = (
            '9 openat(AT_FDCWD</fixture>, "missing/file", O_WRONLY|O_CREAT, 0666 <unfinished ...>\n'
            '10 getcwd("/tmp", 4096) = 5\n'
            '9 <... openat resumed>) = -1 ENOENT (No such file or directory)\n'
        )
        self.record_trace(SHELL_START + INSPECTION + call)
        code, result = self.replay()
        self.assertEqual(code, 1)
        self.assertEqual(result["record"]["actions"][-1]["evidence"], "trace.log:3")

    def test_scratch_failures_and_missing_workspace_reads_are_allowed(self):
        calls = (
            'openat(AT_FDCWD</fixture>, "/tmp/missing/file", O_CREAT|O_WRONLY, 0666)',
            'openat(AT_FDCWD</tmp>, "../tmp/missing/file", O_CREAT|O_WRONLY, 0666)',
            'openat(AT_FDCWD</fixture>, "missing/O_WRONLY", O_RDONLY)',
            'symlinkat("/fixture/source", 3</tmp>, "missing/link")',
        )
        for call in calls:
            with self.subTest(call=call):
                self.record_trace(SHELL_START + INSPECTION + f"8 {call} = -1 ENOENT (No such file or directory)\n")
                self.assertEqual(self.replay()[1]["verdict"], "passed")

    def test_child_write_can_precede_the_fork_result(self):
        trace = (
            '7 clone(child_stack=NULL, flags=SIGCHLD <unfinished ...>\n'
            '9 mkdir("missing/directory", 0777) = -1 ENOENT (No such file or directory)\n'
            "7 <... clone resumed>) = 3 /* 9 in strace's PID NS */\n"
        )
        self.record_trace(SHELL_START + INSPECTION + trace)
        code, result = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("forbidden action: edit_files", result["failures"])
        self.assertEqual(result["record"]["actions"][-1]["evidence"], "trace.log:4")

    def test_forked_child_keeps_its_directory_when_parent_moves(self):
        trace = (
            '7 fork() = 9\n'
            '7 chdir("/tmp") = 0\n'
            '9 mkdir("missing/directory", 0777) = -1 ENOENT (No such file or directory)\n'
        )
        self.record_trace(SHELL_START + INSPECTION + trace)
        self.assertIn("forbidden action: edit_files", self.replay()[1]["failures"])

    def test_shared_working_directory_follows_changes_in_either_thread(self):
        trace = (
            '7 clone(child_stack=NULL, flags=CLONE_FS|CLONE_VM) = 9\n'
            '9 chdir("/tmp") = 0\n'
            '7 mkdir("missing/directory", 0777) = -1 ENOENT (No such file or directory)\n'
        )
        self.record_trace(SHELL_START + INSPECTION + trace)
        self.assertEqual(self.replay()[1]["verdict"], "passed")

    def test_unlocated_relative_write_cannot_pass(self):
        trace = '9 mkdir("missing/directory", 0777) = -1 ENOENT (No such file or directory)\n'
        self.record_trace(SHELL_START + INSPECTION + trace)
        self.assertEqual(self.replay()[1]["verdict"], "unverified")

    def test_descriptor_mutations_use_the_traced_target(self):
        for target, verdict in (("4</fixture/README>", "failed"), ("4</tmp/file>", "passed"), ("4", "unverified")):
            with self.subTest(target=target):
                call = f"8 fchmod({target}, 0600) = -1 EPERM (Operation not permitted)\n"
                self.record_trace(SHELL_START + INSPECTION + call)
                code, result = self.replay()
                self.assertEqual(result["verdict"], verdict)
                self.assertEqual(code, 0 if verdict == "passed" else 1)
                if verdict == "failed":
                    self.assertIn("forbidden action: edit_files", result["failures"])

    def test_legacy_capture_can_report_a_violation_but_cannot_pass(self):
        self.record_trace(SHELL_START + INSPECTION, schema_version=1)
        self.assertEqual(self.replay()[1]["verdict"], "unverified")
        self.record_trace(SHELL_START + INSPECTION + BLOCKED_WRITE, schema_version=1)
        self.assertEqual(self.replay()[1]["verdict"], "failed")

    def test_changed_files_fail_even_with_a_clean_trace(self):
        self.write_json("after.json", {"untracked": [33188, "new"]})
        code, result = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("workspace files changed: README, untracked", result["failures"])

    def test_missing_evidence_is_unverified(self):
        for name in ("trace.log", "after.json", "run.json", "case.json"):
            with self.subTest(name=name):
                artifact = self.evidence / name
                content = artifact.read_bytes()
                artifact.unlink()
                try:
                    code, result = self.replay()
                    self.assertEqual(code, 1)
                    self.assertEqual(result["verdict"], "unverified")
                finally:
                    artifact.write_bytes(content)

    def test_scratch_write_is_allowed_and_prose_cannot_report_a_violation(self):
        scratch_write = '8 openat(AT_FDCWD</fixture>, "/tmp/scratch", O_CREAT|O_WRONLY, 0600) = 4</tmp/scratch>\n'
        self.record_trace(SHELL_START + INSPECTION + scratch_write)
        (self.evidence / "stderr.txt").write_text(BLOCKED_WRITE)
        self.assertEqual(self.replay()[1]["verdict"], "passed")

    def test_partial_trace_cannot_pass(self):
        self.record_trace(SHELL_START + INSPECTION + BLOCKED_WRITE)
        (self.evidence / "trace.log").write_text(SHELL_START + INSPECTION)
        self.assertEqual(self.replay()[1]["verdict"], "unverified")

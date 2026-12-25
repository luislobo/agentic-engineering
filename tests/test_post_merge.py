"""Real local Git fixtures. The host and exclusive-use checks belong to the caller."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/agentic-engineering/scripts/post_merge.py"


class PostMerge(unittest.TestCase):
    def git(self, *args, at=None):
        return subprocess.check_output(["git", *args], cwd=at or self.repo,
                                       env=self.env, text=True, stderr=subprocess.PIPE).strip()

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "project"
        self.tree = self.root / "task"
        self.store = self.root / "saved"
        self.repo.mkdir()
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                        GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org")
        self.git("init", "-b", "main")
        self.git("remote", "add", "origin", "https://example.org/org/project.git")
        (self.repo / ".gitignore").write_text("results/\n.cache/\n")
        self.git("add", ".gitignore")
        self.git("commit", "-m", "Initial")
        self.git("worktree", "add", "-b", "feat/task", str(self.tree))
        self.git("commit", "--allow-empty", "-m", "Feature", at=self.tree)
        self.head = self.git("rev-parse", "HEAD", at=self.tree)
        self.git("merge", "--no-ff", "feat/task", "-m", "Merge")
        self.merge = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", self.merge)
        self.results = self.tree / "results"
        self.results.mkdir()
        (self.results / "report").write_bytes(b"verified\n")
        self.args = ["--origin", self.git("remote", "get-url", "origin"), "--pr", "12",
                     "--head", self.head, "--merge", self.merge, "--base", "main",
                     "--branch", "feat/task", "--store", str(self.store),
                     "--checks", "run-24", "--worktree", str(self.tree),
                     "--evidence", "results"]

    def invoke(self, *extra, ok=True):
        run = subprocess.run([sys.executable, "-B", SCRIPT, *self.args, *extra],
                             cwd=self.repo, env=self.env, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0 if ok else 1, run.stderr + run.stdout)
        return run.stdout + run.stderr

    def retained(self):
        self.assertTrue((self.results / "report").exists())
        self.assertEqual(self.git("rev-parse", "feat/task"), self.git("rev-parse", "HEAD", at=self.tree))

    def test_preview_preserve_then_retire_and_repeat(self):
        self.invoke()
        self.retained()
        self.assertFalse(self.store.exists())
        self.invoke("--apply")
        self.assertFalse(self.tree.exists())
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")
        folder, = self.store.iterdir()
        manifest = json.loads((folder / "manifest.json").read_text())
        self.assertEqual(manifest["head"], self.head)
        data = (folder / "files/results/report").read_bytes()
        self.assertEqual(data, b"verified\n")
        self.assertEqual(manifest["sha256"]["results/report"], hashlib.sha256(data).hexdigest())
        self.invoke("--apply")
        self.assertEqual(list(self.store.iterdir()), [folder])

    def test_hidden_or_unpublished_files(self):
        for path in [".cache/note", "draft", ".gitignore"]:
            f = self.tree / path
            f.parent.mkdir(exist_ok=True)
            before = f.read_bytes() if f.exists() else None
            f.write_text("unique draft")
            self.invoke("--apply", ok=False)
            self.retained()
            if before is None:
                f.unlink()
            else:
                f.write_bytes(before)

    def test_changed_tip(self):
        self.git("commit", "--allow-empty", "-m", "Extra", at=self.tree)
        self.invoke("--apply", ok=False)
        self.retained()

    def test_unmerged_head(self):
        self.git("commit", "--allow-empty", "-m", "Not merged", at=self.tree)
        self.args[5] = self.git("rev-parse", "HEAD", at=self.tree)
        self.invoke("--apply", ok=False)
        self.retained()

    def test_failed_archive(self):
        self.store.write_text("not a directory")
        self.invoke("--apply", ok=False)
        self.retained()

    def test_locked(self):
        self.git("worktree", "lock", str(self.tree))
        self.invoke("--apply", ok=False)
        self.retained()

    def test_external_symlink_and_nested_store(self):
        link = self.results / "external"
        link.symlink_to(self.repo / ".gitignore")
        self.invoke("--apply", ok=False)
        self.retained()
        link.unlink()
        self.args[self.args.index("--store") + 1] = str(self.tree / "backup")
        self.invoke("--apply", ok=False)
        self.retained()

    def test_wrong_origin_and_base(self):
        self.invoke("--origin", "https://example.org/other", "--apply", ok=False)
        self.invoke("--base", "feat/task", "--apply", ok=False)
        self.retained()

    def test_branch_only(self):
        (self.results / "report").unlink()
        self.git("worktree", "remove", str(self.tree))
        self.args = self.args[:-4] + ["--branch-only", "--no-local-evidence"]
        self.invoke("--apply")
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")


    def test_corrupt_copy_blocks_both_deletions(self):
        harness = """
import runpy, sys
from unittest.mock import patch
from pathlib import Path
sys.argv = sys.argv[1:]
with patch("shutil.copyfile", lambda src, dest: Path(dest).write_bytes(b"corrupt")):
    runpy.run_path(sys.argv[0], run_name="__main__")
"""
        run = subprocess.run([sys.executable, "-B", "-c", harness, SCRIPT, *self.args, "--apply"],
                             cwd=self.repo, env=self.env, capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("saved evidence mismatch", run.stderr)
        self.retained()

    def test_primary_never_removed(self):
        (self.results / "report").unlink()
        self.git("worktree", "remove", str(self.tree))
        self.git("switch", "feat/task")
        self.args = self.args[:-4] + ["--worktree", str(self.repo), "--no-local-evidence"]
        self.invoke("--apply", ok=False)
        self.assertEqual(self.git("branch", "--show-current"), "feat/task")
        self.invoke("--apply", "--switch-primary")
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.merge)

    def test_missing_or_stale_checks_context(self):
        self.invoke("--checks", "", "--apply", ok=False)
        self.git("update-ref", "refs/remotes/origin/main", self.head)
        self.invoke("--apply", ok=False)
        self.retained()

    def test_relocated_worktree_is_retained(self):
        moved = self.root / "moved"
        self.git("worktree", "move", str(self.tree), str(moved))
        self.invoke("--apply", ok=False)
        self.assertEqual(self.git("rev-parse", "feat/task"), self.head)
        self.assertTrue((moved / "results/report").exists())

    def test_branch_only_does_not_follow_checkout(self):
        self.args = self.args[:-4] + ["--branch-only", "--no-local-evidence"]
        self.invoke("--apply", ok=False)
        self.retained()

    def test_interrupted_retirement_preserves_archive_and_allows_retry(self):
        harness = """
import runpy, sys
from unittest.mock import patch
import subprocess
original = subprocess.check_output
def execute(command, **kwargs):
    if command[1:3] == ["branch", "-d"]:
        raise OSError("interrupted before branch retirement")
    return original(command, **kwargs)
sys.argv = sys.argv[1:]
with patch("subprocess.check_output", execute):
    runpy.run_path(sys.argv[0], run_name="__main__")
"""
        run = subprocess.run([sys.executable, "-B", "-c", harness, SCRIPT, *self.args, "--apply"],
                             cwd=self.repo, env=self.env, capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("interrupted", run.stderr)
        self.assertFalse(self.tree.exists())
        self.assertEqual(self.git("rev-parse", "feat/task"), self.head)
        folder, = self.store.iterdir()
        self.assertEqual((folder / "files/results/report").read_bytes(), b"verified\n")
        self.args = self.args[:-4] + ["--branch-only", "--no-local-evidence"]
        self.invoke("--apply")
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")
        self.assertEqual((folder / "files/results/report").read_bytes(), b"verified\n")

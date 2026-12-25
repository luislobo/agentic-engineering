"""Exercise the actual manifest step with a stand-in for the external authority."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

from scripts import verify_provenance as pilot


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/quality.yml").read_text()
SHA = "a" * 40


class PilotTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        for name in ("plan.json", "report.json", "tools.json"):
            (self.root / name).write_text("{}")
        (self.root / "revision.txt").write_text(SHA + "\n")
        self.receipt = self.root / "verify.json"
        self.receipt.write_text(json.dumps({"results": [{"id": "agentic.engineering", "action": "verify",
                                                         "requirements": {"strict_details": True}}]}))
        self.cert = dict(issuer="https://token.actions.githubusercontent.com", buildTrigger="push",
                         sourceRepositoryIdentifier="1309562096", runnerEnvironment="github-hosted",
                         runInvocationURI="https://github.com/luislobo/agentic-engineering/actions/runs/12/attempts/2")
        self.issue()

    def issue(self):
        source = WORKFLOW.split("  provenance-pilot:\n", 1)[1]
        code = textwrap.dedent(source.split("python3 -I - <<'PY'\n")[1].split("\n          PY\n")[0])
        env = dict(os.environ, GITHUB_SHA=SHA, GITHUB_RUN_ID="12", GITHUB_RUN_ATTEMPT="2",
                   GITHUB_REPOSITORY_ID="1309562096", ARTIFACT_ID="93")
        subprocess.run([sys.executable, "-I", "-c", code], cwd=self.root, env=env, check=True)
        (self.root / "bundle.json").write_text("{}")

    def check(self, sha=SHA, run="12", attempt="2"):
        with patch.object(pilot, "authenticate", return_value=self.cert), patch.object(pilot, "replay") as replay:
            pilot.verify(self.root, sha, run, attempt)
            replay.assert_called_once_with(self.receipt)

    def test_valid_transfer(self):
        self.check()

    def test_run_policy(self):
        for args in [("b" * 40,), (SHA, "13"), (SHA, "12", "3")]:
            with self.assertRaisesRegex(ValueError, "context"):
                self.check(*args)
        for key in self.cert:
            with patch.dict(self.cert, {key: "different"}), self.assertRaisesRegex(ValueError, "identity"):
                self.check()

    def test_evidence_inventory_and_digest(self):
        for path in list(self.root.iterdir()):
            data = path.read_bytes()
            path.unlink()
            with self.assertRaisesRegex(ValueError, "inventory"):
                self.check()
            path.write_bytes(data)
        self.receipt.write_text("{}")
        with self.assertRaisesRegex(ValueError, "digest"):
            self.check()

    def test_replay_failure_propagates(self):
        with patch.object(pilot, "authenticate", return_value=self.cert), \
             patch.object(pilot, "replay", side_effect=ValueError("strict replay failed")), \
             self.assertRaisesRegex(ValueError, "strict replay"):
            pilot.verify(self.root, SHA, "12", "2")

    def test_reject_non_strict_even_with_matching_hash(self):
        for name in ("manifest.json", "bundle.json"):
            (self.root / name).unlink()
        self.receipt.write_text(self.receipt.read_text().replace("true", "1"))
        self.issue()
        with self.assertRaisesRegex(ValueError, "strict verification"):
            self.check()

    def test_authentication_binds_workflow_and_source(self):
        cert = {"verificationResult": {"signature": {"certificate": self.cert}}}
        with patch.object(pilot, "output", return_value=json.dumps([cert])) as call:
            self.assertEqual(pilot.authenticate(self.root, SHA), self.cert)
            cmd = call.call_args.args
            self.assertEqual(cmd[cmd.index("--signer-workflow") + 1],
                             "luislobo/agentic-engineering/.github/workflows/quality.yml")
            for flag in ("--signer-digest", "--source-digest"):
                self.assertEqual(cmd[cmd.index(flag) + 1], SHA)
            self.assertIn("--deny-self-hosted-runners", cmd)

    def test_no_acceptance_when_authentication_fails(self):
        with patch.object(pilot, "authenticate", side_effect=ValueError("untrusted workflow")), \
             patch.object(pilot, "replay") as replay, self.assertRaisesRegex(ValueError, "untrusted"):
            pilot.verify(self.root, SHA, "12", "2")
        replay.assert_not_called()

    def test_unapproved_workflow_stops_before_attestation(self):
        with patch.object(sys, "argv", ["verify", str(self.root), "--revision", SHA, "--run", "12",
                                        "--attempt", "2", "--workflow-sha256", "0" * 64]), \
             patch.object(pilot, "output", side_effect=[SHA, ""]), \
             patch.object(pilot.argparse.ArgumentParser, "error", side_effect=ValueError) as error, \
             self.assertRaises(ValueError):
            pilot.main()
        error.assert_called_once_with("unapproved workflow contents")

    def test_signer_is_separate_and_opt_in(self):
        producer, signer = WORKFLOW.split("  provenance-pilot:\n")
        self.assertNotIn("id-token: write", producer)
        self.assertNotIn("actions/checkout", signer)
        self.assertIn("github.repository_id == '1309562096'", signer)
        self.assertIn("artifact-ids:", signer)
        self.assertIn("continue-on-error: true", signer)
        self.assertIn("PROVENANCE_PILOT == 'true'", signer)
        self.assertIn("github.ref == 'refs/heads/main'", signer)
        self.assertIn("github.event_name == 'push'", signer)
        self.assertIn("needs: [validate, audit-sandbox, formal-retry]", signer)

"""Check the contract against independent observations and malformed TLC reports."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from evals.verification.workflow import check_receipt, models


ROOT = Path(__file__).resolve().parents[1]
ENGINES = json.loads((ROOT / "agentic.contract.json").read_text())["engines"]


class WorkflowDetails(unittest.TestCase):
    def test_every_check_has_its_own_observation(self):
        for engine, spec in ENGINES.items():
            with self.subTest(engine=engine):
                self.assertEqual(set(spec["checks"]), set(spec.get("detail_checks", {})))
                for name, rule in spec["detail_checks"].items():
                    self.assertEqual(rule["path"], [name])
                    self.assertIn("equals", rule)

    def test_policy_reports_actual_anchors(self):
        spec = ENGINES["policy"]
        out = subprocess.check_output(spec["command"], cwd=ROOT, text=True, input='{"run":"test"}')
        self.assertEqual(json.loads(out)["details"], dict.fromkeys(spec["checks"], True))

    def test_positive_counts_require_a_unique_completed_run(self):
        summary = "42 states generated, 16 distinct states found, 0 states left on queue."
        self.assertEqual(models.state_count(summary, 16), 16)
        for bad in ("", summary.replace("16", "116"), summary.replace("0 states", "4 states"),
                    summary + "\n" + summary, summary + "\n" + summary.replace("16", "0")):
            with self.assertRaisesRegex(ValueError, "state count"):
                models.state_count(bad, 16)

    def test_only_the_failing_state_can_witness_the_fault(self):
        expected = ('verdict = "ready"', 'checkFinding = TRUE')
        previous = 'State 1: <Initial predicate>\n/\\ checkFinding = TRUE\n/\\ verdict = "pending"\n\n'
        final = 'State 2: <Report>\n/\\ verdict = "ready"\n/\\ checkFinding = TRUE'
        self.assertEqual(models.final_witness(previous + final, expected), " | ".join(expected))
        for bad in (previous, final + "\n/\\ checkFinding = FALSE",
                    final.replace("TRUE", "FALSE"), final.replace("TRUE", "TRUE_EXTRA"),
                    final.replace("ready", "pending"), final.replace("checkFinding", "other")):
            with self.assertRaisesRegex(ValueError, "counterexample"):
                models.final_witness(previous + bad, expected)

    def test_empty_receipt_cannot_pass_the_replay_challenge(self):
        result = dict(action="verify", requirements=dict(strict_details=True), engines={})
        with self.assertRaisesRegex(ValueError, "missing engines"):
            check_receipt.challenge(dict(results=[result]), None)

    def test_ci_uses_strict_execution_and_replay(self):
        lines = (ROOT / ".github/workflows/quality.yml").read_text().splitlines()
        for action in ("verify", "report"):
            line, = [s for s in lines if s.strip().startswith(f"conformance {action} ")]
            self.assertIn("--strict-details", line.split())

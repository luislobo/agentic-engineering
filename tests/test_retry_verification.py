import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.check_retry_verification import VerificationError, check_lean_axioms, run_check


class RetryVerificationTests(unittest.TestCase):
    def run_control(self, output, returncode):
        command = [sys.executable, "-c", f"print({output!r}); raise SystemExit({returncode})"]
        with TemporaryDirectory() as directory, redirect_stdout(io.StringIO()):
            return run_check("TLC control", command, Path(directory), 12, r"Invariant AtMostOnce is violated")

    def test_negative_control_accepts_expected_violation(self):
        self.assertIn("AtMostOnce", self.run_control("Invariant AtMostOnce is violated", 12))

    def test_successful_negative_control_is_rejected(self):
        with self.assertRaisesRegex(VerificationError, "expected exit 12, got 0"):
            self.run_control("Model checking completed", 0)

    def test_unrelated_failure_is_rejected(self):
        with self.assertRaisesRegex(VerificationError, "expected output matching"):
            self.run_control("Invariant AnotherRule is violated", 12)

    def test_lean_axiom_report_rejects_sorry_or_custom_axioms(self):
        for axiom in ("sorryAx", "assume_at_most_once"):
            with self.subTest(axiom=axiom), self.assertRaisesRegex(VerificationError, "unexpected axioms"):
                check_lean_axioms(f"'at_most_once' depends on axioms: [{axiom}]")

    def test_lean_axiom_report_accepts_allowed_axioms_or_none(self):
        check_lean_axioms("'at_most_once' depends on axioms: [propext, Quot.sound]")
        check_lean_axioms("'at_most_once' does not depend on any axioms")

    def test_lean_axiom_report_must_name_target_theorem(self):
        with self.assertRaisesRegex(VerificationError, "missing axiom report for at_most_once"):
            check_lean_axioms("'unrelated' does not depend on any axioms")

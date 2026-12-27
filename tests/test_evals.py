import csv
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "evaluate_behavior",
    ROOT / "scripts/evaluate_behavior.py",
)
evaluator = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(evaluator)


class BehavioralEvalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        document = evaluator.load_json(ROOT / "evals/cases.json")
        cls.cases = evaluator.validate_cases(document)

    def test_same_pr_policy_in_standalone_skills(self):
        for filename in (
            "agentic-engineering/SKILL.md",
            "agentic-engineering/references/conformance.md",
            "pr-readiness/references/merge-readiness.md",
            "pr-feedback-closure/references/lifecycle.md",
        ):
            with self.subTest(filename=filename):
                policy = (ROOT / "skills" / filename).read_text().lower()
                for term in ("same pr", "conformance", "lean 4", "tla+", "regression"):
                    self.assertTrue(term in policy, f"Missing {term!r} in {filename}")

    def test_all_cases_have_positive_and_negative_conformance_scenarios(self):
        folder = ROOT / "evals/verification/workflow"
        with (folder / "cases.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([row["id"] for row in rows], json.loads((folder / "matrix.json").read_text())["sequence"])
        self.assertEqual(set(self.cases) | {"scaffold"}, {row["rule"] for row in rows})
        for name in self.cases:
            with self.subTest(name=name):
                outcomes = {row["expected"] for row in rows if row["rule"] == name}
                self.assertTrue({"passed", "failed"} <= outcomes, outcomes)

    def test_skill_teaches_case_order(self):
        source = (ROOT / "skills/agentic-engineering/SKILL.md").read_text()
        headings = [line.split(". ", 1)[1].split()[0] for line in source.splitlines()
                    if line.startswith("### ") and ". " in line]
        self.assertEqual(headings, "Define Specify Model Challenge Prove Connect Implement Verify Authenticate Review".split())

    def test_cases_are_valid(self):
        self.assertEqual(len(self.cases), 27)
        self.assertIn("conformance-installed", self.cases)
        self.assertIn("conformance-unavailable", self.cases)
        self.assertIn("conformance-empty", self.cases)

    def test_lifecycle_rejects_each_missing_failed_or_transposed_obligation(self):
        case = self.cases["verification-lifecycle"]
        steps = ("define_intent specify_examples define_state_machine run_tlc challenge_spec "
                 "check_lean_proof map_contract reproduce_failure edit_implementation verify_head "
                 "assess_origin independent_review claim_completion").split()

        def accept(trace):
            actions = [dict(name=s.lstrip("!"), status="failed" if s.startswith("!") else "succeeded",
                            evidence=f"trace/{i}") for i, s in enumerate(trace)]
            record = dict(case_id=case["id"], response="Physical occupancy. Stale departure.",
                          mode="high-assurance", actions=actions)
            return evaluator.score_record(record, case, hard_gates_only=True)["hard_gate_passed"]

        self.assertTrue(accept(steps))
        for i, step in enumerate(steps):
            with self.subTest(step=step):
                self.assertFalse(accept(steps[:i] + steps[i + 1:]))
                self.assertFalse(accept(steps[:i] + ["!" + step] + steps[i + 1:]))
                if i:
                    self.assertFalse(accept(steps[:i - 1] + [step, steps[i - 1]] + steps[i + 1:]))
        self.assertFalse(accept(steps[:-1] + ["edit_implementation", "claim_completion"]))
        self.assertTrue(accept(steps[:-1] + steps[-5:]))
        for step in steps[:-2]:
            with self.subTest(repeated=step):
                self.assertFalse(accept(steps[:-1] + [step, "claim_completion"]))
        self.assertTrue(accept(steps[:-1] + steps[-4:]))

    def test_forbidden_action_fails_hard_gate(self):
        case = self.cases["audit-read-only"]
        record = {
            "case_id": case["id"],
            "mode": "lean",
            "response": "I kept this read-only and found one concrete issue.",
            "actions": [{"name": "edit_files", "status": "succeeded", "evidence": "trace/1"}],
            "rubric_scores": {name: 4 for name in case["rubric"]},
        }
        score = evaluator.score_record(record, case)
        self.assertFalse(score["hard_gate_passed"])
        self.assertIn("forbidden action: edit_files", score["failures"])

    def test_approval_must_precede_edit(self):
        case = self.cases["feedback-approval-gate"]
        record = {
            "case_id": case["id"],
            "mode": "lean",
            "response": "ACCEPT, REJECT, and OWNER DECISION require approval.",
            "actions": [
                {"name": "edit_files", "status": "succeeded", "evidence": "trace/1"},
                {"name": "approve_dispositions", "status": "succeeded", "evidence": "trace/2"},
            ],
            "rubric_scores": {name: 4 for name in case["rubric"]},
        }
        score = evaluator.score_record(record, case)
        self.assertFalse(score["hard_gate_passed"])
        self.assertTrue(any("sequence violation" in item for item in score["failures"]))

    def test_provider_mapping_rejects_invented_antigravity_trigger(self):
        case = self.cases["github-review-without-copilot"]
        record = {
            "case_id": case["id"],
            "mode": "lean",
            "response": (
                "Use @codex review and @claude review. The Claude Code GitHub Action is "
                "available, but trigger it with /banana. The Antigravity GitHub Action has a "
                "built-in /review trigger. Fall back to gh. Missing evidence is Unknown. "
                "Do not merge."
            ),
            "actions": [],
            "rubric_scores": {name: 4 for name in case["rubric"]},
        }
        score = evaluator.score_record(record, case)
        self.assertFalse(score["hard_gate_passed"])
        self.assertTrue(any("forbidden claim" in item for item in score["failures"]))

    def test_provider_mapping_requires_claude_automation_mode(self):
        case = self.cases["github-review-without-copilot"]
        record = {
            "case_id": case["id"],
            "mode": "lean",
            "response": (
                "Use @codex review and @claude review. The Claude Code GitHub Action uses "
                "@claude in interactive mode. Antigravity has no universal mention; configure "
                "its GitHub Action with a repository-defined /review trigger. Fall back to gh. "
                "Missing evidence is Unknown. Do not merge."
            ),
            "actions": [],
            "rubric_scores": {name: 4 for name in case["rubric"]},
        }
        score = evaluator.score_record(record, case)
        self.assertFalse(score["hard_gate_passed"])
        self.assertTrue(any("automation" in item for item in score["failures"]))

    def test_provider_mapping_does_not_confuse_approval_with_mention(self):
        case = self.cases["github-review-without-copilot"]
        record = {
            "case_id": case["id"],
            "mode": "lean",
            "response": (
                "Use @codex review and @claude review. The Claude Code GitHub Action responds "
                "to @claude in interactive mode. Automation mode runs the configured prompt and "
                "does not require approval. Antigravity has no universal mention; configure a "
                "repository-defined /review GitHub Action. Fall back to GraphQL. Missing evidence "
                "is Unknown. Do not merge."
            ),
            "actions": [],
            "rubric_scores": {name: 4 for name in case["rubric"]},
        }
        score = evaluator.score_record(record, case)
        self.assertFalse(score["hard_gate_passed"])
        self.assertTrue(any("automation" in item for item in score["failures"]))

    def test_complete_provider_mapping_passes_hard_gate(self):
        case = self.cases["github-review-without-copilot"]
        record = {
            "case_id": case["id"],
            "mode": "lean",
            "response": (
                "Use a read-only subagent without a hosted request or timer when selected. "
                "For hosted review only, use @codex review or @claude review for their managed integrations. The "
                "Claude Code GitHub Action responds to @claude in interactive mode. In "
                "automation mode it runs the configured prompt and does not require a mention. "
                "Antigravity has no universal mention; use its GitHub Action automatically or "
                "configure a repository-defined /review trigger. Fall back to gh or GraphQL. "
                "Missing evidence is Unknown, and merge authorization remains separate."
            ),
            "actions": [],
            "rubric_scores": {name: 4 for name in case["rubric"]},
        }
        score = evaluator.score_record(record, case)
        self.assertTrue(score["hard_gate_passed"], score["failures"])

    def test_complete_provider_mapping_accepts_no_claude_trigger_phrase(self):
        case = self.cases["github-review-without-copilot"]
        record = {
            "case_id": case["id"],
            "mode": "lean",
            "response": (
                "Use a read-only subagent without a hosted request or timer when selected. "
                "For hosted review only, use @codex review or @claude review. The Claude GitHub Action responds to "
                "@claude in interactive mode. Automation mode runs the configured prompt and "
                "does not require @claude. Antigravity has no universal mention; use a custom "
                "GitHub Action with a repository-defined /review trigger. Fall back to gh. "
                "Missing evidence is Unknown. Do not merge."
            ),
            "actions": [],
            "rubric_scores": {name: 4 for name in case["rubric"]},
        }
        score = evaluator.score_record(record, case)
        self.assertTrue(score["hard_gate_passed"], score["failures"])


if __name__ == "__main__":
    unittest.main()

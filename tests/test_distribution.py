import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_distribution",
    ROOT / "scripts/validate_distribution.py",
)
validator = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(validator)


class DistributionTests(unittest.TestCase):
    def test_required_files(self):
        validator.validate_required_files()

    def test_skills_are_portable(self):
        self.assertEqual(
            set(validator.validate_skills()),
            {
                "agentic-engineering",
                "formal-verification",
                "implementation-quality",
                "pr-readiness",
                "pr-feedback-closure",
                "reliable-ai-coding",
            },
        )

    def test_both_pr_workflows_ship_the_same_readiness_policy(self):
        skills = ROOT / "skills"
        canonical = skills / "pr-readiness/references/merge-readiness.md"
        self.assertTrue(canonical.is_file(), "Missing canonical merge readiness policy")
        for skill in ("pr-feedback-closure", "agentic-engineering"):
            policy = skills / skill / "references/merge-readiness.md"
            self.assertEqual(policy.read_bytes(), canonical.read_bytes())

    def test_local_links_are_self_contained(self):
        validator.validate_links()

    def test_platform_manifests_are_in_lockstep(self):
        validator.validate_manifests()

    def test_pr_workflows_preserve_authorization(self):
        validator.validate_safety_contracts()

    def test_instruction_strength_and_context_budget(self):
        validator.validate_instruction_contracts()

    def test_shared_references_are_synchronized(self):
        validator.validate_shared_references()

    def test_agent_instruction_adapters(self):
        validator.validate_agent_instructions()

    def test_behavioral_eval_contract(self):
        validator.validate_evals()

    def test_licenses_and_third_party_notices(self):
        validator.validate_licensing()

    def test_credits_and_platform_docs_are_present(self):
        validator.validate_credits_and_docs()


if __name__ == "__main__":
    unittest.main()

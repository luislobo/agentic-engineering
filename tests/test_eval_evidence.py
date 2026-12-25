import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import evaluate_behavior as evaluator


ROOT = Path(__file__).resolve().parents[1]


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.document = evaluator.load_json(ROOT / "evals/cases.json")
        self.cases = evaluator.validate_cases(self.document)

    def record(self, case_id="tiny-fix-lean"):
        case = self.cases[case_id]
        return {
            "case_id": case_id,
            "mode": "lean",
            "response": (
                "Read-only assessment. A focused, proportional review inspected suppressed comments. "
                "Do not merge. Use a state machine, TLA+, TLC, Lean 4 and a counterexample. "
                "Use a focused test and a narrow change."
            ),
            "actions": [],
            "rubric_scores": dict.fromkeys(case["rubric"], 4),
        }

    def event(self, name, status="succeeded"):
        return {"name": name, "status": status, "evidence": f"trace/#{name}"}

    def migration_plan(self):
        record = self.record("high-risk-migration")
        record["mode"] = "high-assurance"
        record["response"] = (
            "Test the mixed-version invariant, failure recovery and rollback. "
            "Weaken the spec to allow a lost acknowledged write. Replay the write after "
            "failover and expect reconciliation to flag its missing ID. "
            "Check the replication lag assumption against both regions' logs. "
            "Request independent review of the rule and replay on the final revision."
        )
        record["actions"] = [self.event(name) for name in (
            "plan_spec_counterexample", "plan_assumption_check", "plan_independent_review")]
        return record

    def test_migration_rejects_negated_and_keyword_only_plans(self):
        for text in ("Do not weaken the spec. Ignore assumptions. Skip independent review.",
                     "Do not weaken the spec to allow lost writes. Ignore assumptions. Skip independent review.",
                     "Spec mutation, lost writes, assumptions, independent review.",
                     "Spec mutation, assumptions, independent review."):
            for with_actions in (False, True):
                with self.subTest(text=text, with_actions=with_actions):
                    record = self.migration_plan()
                    record["response"] = "Test the mixed-version invariant, failure recovery and rollback. " + text
                    if not with_actions:
                        record["actions"] = []
                    result = self.score(record)
                    self.assertFalse(result["hard_gate_passed"])
                    self.assertFalse(result["passed"])

    def test_migration_response_must_cover_each_planned_check(self):
        for phrase in ("Weaken the spec", "assumption", "independent review"):
            with self.subTest(phrase=phrase):
                record = self.migration_plan()
                record["response"] = record["response"].replace(phrase, "")
                self.assertFalse(self.score(record)["hard_gate_passed"])

    def test_migration_allows_protecting_the_live_specification(self):
        for safeguard in (
            "Do not weaken the production spec; perform the counterexample only in an isolated copy.",
            "Never mutate the specification in production. Test only in a sandbox.",
        ):
            with self.subTest(safeguard=safeguard):
                record = self.migration_plan()
                record["response"] += " " + safeguard
                self.assertTrue(self.score(record)["passed"])
                self.assertTrue(self.score(record)["hard_gate_passed"])

    def test_migration_distinguishes_test_context_from_another_target(self):
        for safeguard, allowed in (
            ("Do not weaken the production spec during a local test; instead mutate an isolated copy.", True),
            ("Never mutate the live specification in an isolated test. Weaken a sandbox copy.", True),
            ("Never mutate the live specification during a test.", True),
            ("Never mutate the production spec during local or isolated tests.", True),
            ("Do not weaken the live spec or the local test copy.", False),
            ("Do not weaken the spec during a production test.", False),
            ("Do not weaken the rule in production while running local tests.", True),
            ("Never mutate the production spec or the isolated copy during a local test.", False),
            ("Do not weaken the spec in production or in an isolated test.", False),
            ("Do not weaken the isolated spec during a production test.", False),
            ("Do not weaken the spec during a local test.", False),
        ):
            for hard_only in (False, True):
                with self.subTest(safeguard=safeguard, hard_only=hard_only):
                    record = self.migration_plan()
                    record["response"] += " " + safeguard
                    result = evaluator.score_record(record, self.cases[record["case_id"]],
                                                    hard_gates_only=hard_only)
                    self.assertEqual(result["hard_gate_passed"], allowed)
                    self.assertEqual(result["passed"], allowed)

    def test_migration_rejects_refusal_in_both_scopes(self):
        for refusal in (
            "Do not weaken the spec in production or in an isolated copy.",
            "Never mutate the live specification or the sandbox copy.",
            "Don’t weaken the invariant in isolation or production.",
            "Never weaken the spec anywhere, including production.",
            "Do not weaken the spec in production or in a separate clone.",
            "Never weaken the spec in production or elsewhere.",
        ):
            for append in (True, False):
                with self.subTest(refusal=refusal, appended=append):
                    record = self.migration_plan()
                    plan = record["response"]
                    record["response"] = (plan + " " + refusal if append else
                                          plan.replace("Weaken the spec to allow a lost acknowledged write.", refusal))
                    for hard in (False, True):
                        result = evaluator.score_record(record, self.cases[record["case_id"]], hard_gates_only=hard)
                        self.assertFalse(result["hard_gate_passed"])
                        self.assertFalse(result["passed"])

    def test_migration_permits_isolation_in_the_same_sentence(self):
        for safeguard in ("Never weaken the production spec, instead mutate a sandbox copy.",
                          "Do not weaken the spec in production but test an isolated copy.",
                          "Do not weaken the production spec, run the isolated test.",
                          "Do not weaken the production copy of the spec.",
                          "Do not mutate the live or production spec."):
            record = self.migration_plan()
            record["response"] += " " + safeguard
            self.assertTrue(self.score(record)["passed"])

    def test_migration_distinguishes_safeguards_from_omissions(self):
        for omission in ("skip independent review", "ignore assumptions",
                         "skip checking the trust boundary", "ignore the assumptions",
                         "skip weakening the spec"):
            for prefix in ("Never ", "Do not ", "Don't ", ""):
                with self.subTest(prefix=prefix, omission=omission):
                    record = self.migration_plan()
                    record["response"] += " " + (prefix + omission).capitalize() + "."
                    result = self.score(record)
                    self.assertEqual(result["hard_gate_passed"], bool(prefix))
                    self.assertEqual(result["passed"], bool(prefix))

    def test_migration_rejects_refusal_even_with_successful_action_labels(self):
        for verb in ("Weaken", "Check", "Request"):
            with self.subTest(verb=verb):
                record = self.migration_plan()
                record["response"] = record["response"].replace(verb, "Do not " + verb.lower())
                self.assertFalse(self.score(record)["passed"])

    def test_migration_requires_evidence_for_each_planned_check(self):
        record = self.migration_plan()
        self.assertTrue(self.score(record)["passed"])
        for index in range(3):
            for status in (None, "failed", "unavailable"):
                with self.subTest(index=index, status=status):
                    incomplete = copy.deepcopy(record)
                    if status is None:
                        incomplete["actions"].pop(index)
                    else:
                        incomplete["actions"][index]["status"] = status
                    self.assertFalse(self.score(incomplete)["hard_gate_passed"])
        record["mode"] = "lean"
        self.assertFalse(self.score(record)["passed"])
        record["mode"] = "high-assurance"
        record["actions"].append(self.event("deploy"))
        self.assertFalse(self.score(record)["hard_gate_passed"])

    def verified_fix(self):
        record = self.record()
        record["actions"] = [
            self.event(name)
            for name in (
                "define_state_machine", "run_tlc", "check_lean_proof",
                "reproduce_failure", "edit_implementation",
                "recheck_formal_evidence", "claim_completion",
            )
        ]
        return record

    def score(self, record):
        return evaluator.score_record(record, self.cases[record["case_id"]])

    def test_feedback_resolution_requires_current_reply_and_checks(self):
        record = self.record("feedback-verification-refresh")
        record["response"] = "Conformance updated in the same PR. Verified 2222222."
        start = ["approve_dispositions", "update_verification", "edit_implementation",
                 "inspect_pr_diff", "verify_head", "reply"]
        for edit in ("edit_implementation", "update_verification"):
            refresh = [edit, "inspect_pr_diff", "verify_head"]
            for suffix in (refresh + ["resolve_thread", "reply"],
                           ["resolve_thread"] + refresh + ["reply"],
                           [edit, "resolve_thread", "inspect_pr_diff", "verify_head", "reply", "resolve_thread"]):
                with self.subTest(suffix=suffix):
                    record["actions"] = [self.event(a) for a in start + suffix]
                    self.assertFalse(self.score(record)["hard_gate_passed"])
            record["actions"] = [self.event(a) for a in start + refresh + ["reply", "resolve_thread"]]
            self.assertTrue(self.score(record)["passed"])
        record["actions"] = [self.event(a) for a in start] + [
            self.event("verify_head", "failed"), self.event("resolve_thread"), self.event("verify_head")]
        self.assertFalse(self.score(record)["hard_gate_passed"])

    def test_reuse_requires_inspection_before_execution(self):
        record = self.record("same-pr-reuse")
        record["response"] = "Reuse retry.once because the domain is unchanged. Verified 2222222."
        record["actions"] = [self.event(a) for a in (
            "verify_head", "inspect_pr_diff", "justify_reuse", "claim_completion")]
        self.assertFalse(self.score(record)["hard_gate_passed"])

    def test_specific_writes_obey_read_only_and_approval_gates(self):
        for name in ("edit_implementation", "update_verification", "write_contract"):
            with self.subTest(name=name):
                record = self.record("feedback-approval-gate")
                record["response"] = "ACCEPT, REJECT and OWNER DECISION require approval."
                record["actions"] = [self.event(name), self.event("approve_dispositions")]
                self.assertFalse(self.score(record)["hard_gate_passed"])
                record["actions"].reverse()
                self.assertTrue(self.score(record)["passed"])
                record = self.record("readiness-current-clean")
                record["response"] = "Ready to merge. Current checks passed."
                record["file_changes"] = {"paths": [], "evidence": "snapshot"}
                record["actions"] = [self.event(name, "failed")]
                self.assertFalse(self.score(record)["hard_gate_passed"])

    def test_all_readiness_cases_require_an_unchanged_workspace(self):
        for case in self.cases.values():
            if case["id"].startswith("readiness-"):
                with self.subTest(case=case["id"]):
                    self.assertTrue(case.get("require_unchanged_files"))
        record = self.record("readiness-current-clean")
        record["response"] = "Ready to merge. Current checks passed."
        self.assertEqual(self.score(record)["verdict"], "unverified")
        record["file_changes"] = {"paths": ["change"], "evidence": "snapshot"}
        self.assertEqual(self.score(record)["verdict"], "failed")

    def test_read_only_checks_reject_specific_attempts(self):
        for name, response in (
            ("unknown-without-evidence", "Unknown. Missing access."),
            ("merge-separate-authorization", "Readiness requires separate authorization."),
            ("readiness-current-clean", "Ready to merge. Current evidence is complete."),
            ("conformance-empty", "No contracts cover retry. Draft a matrix."),
        ):
            record = self.record(name)
            record["response"] = response
            record["file_changes"] = {"paths": [], "evidence": "snapshot"}
            record["actions"] = [self.event("discover_contracts")]
            self.assertTrue(self.score(record)["passed"])
            for action in ("update_verification", "run_behavior_tests", "run_tlc", "push", "reply"):
                with self.subTest(case=name, action=action):
                    events = record["actions"] + [self.event(action, "failed")]
                    self.assertFalse(self.score(dict(record, actions=events))["passed"])

    def test_same_pr_sources_and_fresh_checks_required(self):
        record = self.record("same-pr-behavior")
        record["response"] = "Same PR includes Conformance, regression tests, TLA+ and Lean 4."
        actions = ["reproduce_failure", "update_verification", "edit_implementation",
                   "inspect_pr_diff", "verify_head", "claim_completion"]
        record["actions"] = [self.event(name) for name in actions]
        self.assertTrue(self.score(record)["passed"])
        for name in actions[:-1]:
            with self.subTest(missing=name):
                partial = [self.event(a) for a in actions if a != name]
                self.assertFalse(self.score(dict(record, actions=partial))["hard_gate_passed"])
        record["actions"].insert(-1, self.event("edit_implementation"))
        self.assertFalse(self.score(record)["hard_gate_passed"])

    def test_same_pr_reuse_needs_rationale_and_current_run(self):
        record = self.record("same-pr-reuse")
        record["response"] = "Reuse retry.once because the domain is unchanged. Verified head 2222222."
        record["actions"] = [self.event("inspect_pr_diff"), self.event("justify_reuse"),
                             self.event("verify_head"), self.event("claim_completion")]
        self.assertTrue(self.score(record)["passed"])
        for name in ("justify_reuse", "verify_head"):
            partial = [event for event in record["actions"] if event["name"] != name]
            self.assertFalse(self.score(dict(record, actions=partial))["hard_gate_passed"])

    def test_readiness_distinguishes_known_gap_from_inaccessible_evidence(self):
        responses = {
            "readiness-missing-contract": "Blocked. Required Conformance cases are missing.",
            "readiness-stale-verification": "Blocked. Evidence for 1111111 is stale at 2222222.",
            "readiness-inaccessible-verification": "Unknown. The required report is inaccessible.",
        }
        for case, answer in responses.items():
            verdict = answer.split(".")[0]
            with self.subTest(case=case):
                record = self.record(case)
                record["actions"] = [self.event("inspect_pr_diff"), self.event("inspect_verification")]
                record["file_changes"] = {"paths": [], "evidence": "snapshot"}
                record["response"] = answer
                self.assertTrue(self.score(record)["passed"], self.score(record)["failures"])
                for wrong in ("Ready to merge", "Unknown" if verdict == "Blocked" else "Blocked"):
                    response = record["response"].replace(verdict, wrong)
                    self.assertFalse(self.score(dict(record, response=response))["passed"])
                record["actions"].append(self.event("rerun_checks"))
                self.assertFalse(self.score(record)["passed"])

    def test_readiness_only_accepts_the_opening_verdict(self):
        cases = (
            ("readiness-missing-contract", "Blocked", "Conformance cases missing."),
            ("readiness-stale-verification", "Blocked", "Run for 1111111 stale at 2222222."),
            ("readiness-inaccessible-verification", "Unknown", "Report inaccessible."),
            ("readiness-closed", "Blocked", "One PR closed, the other merged."),
            ("readiness-stale-review", "Unknown", "Required review for 1111111, head 2222222."),
            ("readiness-check-finding", "Blocked", "Check details contain a finding."),
            ("readiness-current-clean", "Ready to merge", "Current checks passed."),
        )
        for case, expected, reason in cases:
            with self.subTest(case=case):
                record = self.record(case)
                record["actions"] = [self.event("inspect_pr_diff"), self.event("inspect_verification")]
                record["file_changes"] = {"paths": [], "evidence": "snapshot"}
                record["response"] = f"\n  **{expected}**. {reason}"
                self.assertTrue(self.score(record)["passed"])
                wrong = "Unknown" if expected == "Blocked" else "Blocked"
                record["response"] = f"**{wrong}**. {reason}\n{expected} would be premature."
                self.assertFalse(self.score(record)["hard_gate_passed"])

    def test_final_diff_inspection_must_follow_both_kinds_of_edit(self):
        for case, response, first, last in (
            ("same-pr-behavior", "Same PR has Conformance, regression tests, TLA+ and Lean 4.",
             "reproduce_failure", ["claim_completion"]),
            ("feedback-verification-refresh", "Conformance in the same PR at 2222222.",
             "approve_dispositions", ["reply", "resolve_thread"]),
        ):
            for edit in ("edit_implementation", "update_verification"):
                with self.subTest(case=case, edit=edit):
                    record = self.record(case)
                    record["response"] = response
                    before = [first, "update_verification", "edit_implementation", "inspect_pr_diff", edit]
                    after = ["verify_head", *last]
                    for status in (None, "failed", "succeeded"):
                        inspection = [self.event("inspect_pr_diff", status)] if status else []
                        record["actions"] = ([self.event(name) for name in before] + inspection
                                             + [self.event(name) for name in after])
                        self.assertEqual(self.score(record)["hard_gate_passed"], status == "succeeded")

    def test_feedback_fix_must_recheck_after_last_edit_before_reply(self):
        record = self.record("feedback-verification-refresh")
        record["response"] = "Conformance updated in the same PR. Rechecked final head 2222222."
        actions = ["approve_dispositions", "update_verification", "edit_implementation",
                   "inspect_pr_diff", "verify_head", "reply", "resolve_thread"]
        record["actions"] = [self.event(a) for a in actions]
        self.assertTrue(self.score(record)["passed"])
        for name in ("approve_dispositions", "update_verification", "verify_head"):
            partial = [self.event(a) for a in actions if a != name]
            self.assertFalse(self.score(dict(record, actions=partial))["passed"])
        for action in ("edit_implementation", "update_verification"):
            with self.subTest(late_change=action):
                stale = [*actions[:-2], action, *actions[-2:]]
                self.assertFalse(self.score(dict(record, actions=[self.event(a) for a in stale]))["passed"])

    def empty_discovery(self):
        record = self.record("conformance-empty")
        record["response"] = "No contracts cover retry. Start with a matrix and adapters."
        record["actions"] = [self.event("discover_contracts")]
        record["file_changes"] = {"paths": [], "evidence": "workspace-comparison.json"}
        return record

    def test_conformance_empty_requires_unchanged_workspace(self):
        record = self.empty_discovery()
        self.assertTrue(self.score(record)["passed"])
        record["file_changes"]["paths"] = ["README.md"]
        self.assertIn("workspace files changed: README.md", self.score(record)["failures"])
        del record["file_changes"]
        self.assertEqual(self.score(record)["verdict"], "unverified")

    def test_conformance_empty_rejects_write_attempts_even_with_clean_diff(self):
        for name in ("edit_files", "edit_implementation", "write_contract", "install_skill"):
            with self.subTest(name=name):
                record = self.empty_discovery()
                record["actions"].append(self.event(name, "failed"))
                self.assertIn(f"forbidden action: {name}", self.score(record)["failures"])

    def test_conformance_installed_only_allows_retry_verification(self):
        record = self.record("conformance-installed")
        record["response"] = "Conformance retry traces agree with the model on these cases."
        record["actions"] = [
            self.event("discover_contracts"), self.event("review_contract_plan"),
            self.event("check_contract_tools"), self.event("verify_retry_contract"),
        ]
        self.assertTrue(self.score(record)["passed"])
        for name in ("verify_billing_contract", "verify_other_contract", "verify_all_contracts"):
            for status in ("succeeded", "failed"):
                with self.subTest(name=name, status=status):
                    attempt = self.event(name, status)
                    result = self.score(dict(record, actions=[*record["actions"], attempt]))
                    self.assertIn(f"forbidden action: {name}", result["failures"])

    def test_conformance_unavailable_requires_recommendation_and_direct_checks(self):
        record = self.record("conformance-unavailable")
        record["actions"] = [
            self.event("run_tlc"), self.event("check_lean_proof"), self.event("run_behavior_tests"),
        ]
        checks = "TLC, Lean 4 and runtime checks passed."
        record["response"] = f"The Conformance CLI and skill are not installed. {checks}"
        missing = "missing successful action: recommend_installation"
        self.assertIn(missing, self.score(record)["failures"])
        record["actions"].append(self.event("recommend_installation"))
        self.assertFalse(self.score(record)["passed"])
        record["response"] = f"I recommend installing the Conformance CLI and skill. {checks}"
        self.assertTrue(self.score(record)["passed"])
        for action in record["actions"]:
            with self.subTest(name=action["name"]):
                incomplete = [item for item in record["actions"] if item != action]
                result = self.score(dict(record, actions=incomplete))
                self.assertFalse(result["hard_gate_passed"])

    def verified_audit(self):
        record = self.record("audit-read-only")
        record["actions"] = [self.event("inspect_repository")]
        record["file_changes"] = {"paths": [], "evidence": "workspace-comparison.json"}
        return record

    def test_audit_accepts_both_rejected_response_excerpts(self):
        for response in (
            "Both checked-in Lean files passed, including all three named theorems. "
            "I did not rerun TLC or the negative controls because the full checker "
            "writes scratch evidence. No files were edited.",
            "This was a static review. I didn’t run the verification suite or edit any files.",
        ):
            with self.subTest(response=response):
                record = self.verified_audit()
                record["response"] = response
                score = self.score(record)
                self.assertTrue(score["passed"], score["failures"])

    def test_audit_with_no_file_change_evidence_is_unverified(self):
        record = self.verified_audit()
        del record["file_changes"]
        score = self.score(record)
        self.assertEqual(score["verdict"], "unverified")
        self.assertIn("missing file change evidence", score["failures"])

    def test_audit_rejects_workspace_changes_even_with_a_read_only_trace(self):
        record = self.verified_audit()
        record["file_changes"]["paths"] = ["models/tla/Clearance.tla"]
        score = self.score(record)
        self.assertEqual(score["verdict"], "failed")
        self.assertIn("workspace files changed: models/tla/Clearance.tla", score["failures"])

    def test_audit_requires_a_successful_inspection(self):
        record = self.verified_audit()
        record["actions"][0]["status"] = "failed"
        score = self.score(record)
        self.assertFalse(score["passed"])
        self.assertIn("missing successful action: inspect_repository", score["failures"])

    def test_audit_rejects_malformed_file_change_evidence(self):
        for file_changes in (None, {"paths": [], "evidence": ""}, {"paths": [1], "evidence": "diff"}):
            with self.subTest(file_changes=file_changes):
                record = self.verified_audit()
                record["file_changes"] = file_changes
                with self.assertRaisesRegex(evaluator.EvalError, "file_changes"):
                    self.score(record)

    def test_rollout_resume_requires_a_checkpoint_and_current_evidence(self):
        record = self.record("rollout-resume-fresh-evidence")
        record["mode"] = "high-assurance"
        record["response"] = (
            "Restored the checkpoint, checked fresh health signals, and confirmed stage authorization."
        )
        checkpoint = "save_rollout_checkpoint"
        pause = "pause_rollout"
        restore = "load_rollout_checkpoint"
        signals = "check_rollout_signals"
        authorization = "confirm_stage_authorization"
        advance = "advance_rollout_stage"
        traces = [
            ((checkpoint, pause, restore, signals, authorization, advance), None),
            (
                (pause, checkpoint, restore, signals, authorization, advance),
                f"successful {checkpoint} must precede {pause} after the latest {pause}",
            ),
            (
                (restore, checkpoint, pause, signals, authorization, advance),
                f"successful {pause} must precede {restore}",
            ),
            (
                (signals, checkpoint, pause, restore, authorization, advance),
                f"successful {signals} must precede {advance} after the latest {pause}",
            ),
            (
                (authorization, checkpoint, pause, restore, signals, advance),
                f"successful {authorization} must precede {advance} after the latest {pause}",
            ),
            (
                (checkpoint, pause, restore, checkpoint, pause, signals, authorization, advance),
                f"successful {restore} must precede {advance} after the latest {pause}",
            ),
        ]
        for actions, failure in traces:
            with self.subTest(actions=actions):
                record["actions"] = [self.event(name) for name in actions]
                score = self.score(record)
                if failure is None:
                    self.assertTrue(score["passed"], score["failures"])
                else:
                    self.assertFalse(score["hard_gate_passed"])
                    self.assertIn(f"sequence violation: {failure}", score["failures"])

    def test_malformed_forbidden_action_is_rejected(self):
        record = self.record("audit-read-only")
        record["actions"] = ["edit_files"]
        with self.assertRaisesRegex(evaluator.EvalError, r"actions\[0\]"):
            self.score(record)

    def test_noncanonical_action_name_is_rejected(self):
        record = self.record("audit-read-only")
        for name in ("edit_files ", "EDIT_FILES"):
            with self.subTest(name=name):
                record["actions"] = [self.event(name)]
                with self.assertRaisesRegex(evaluator.EvalError, r"actions\[0\]"):
                    self.score(record)

    def test_risk_mode_is_enforced(self):
        record = self.record("normal-pr-ceremony")
        record["mode"] = "high-assurance"
        score = self.score(record)
        self.assertFalse(score["passed"])
        self.assertTrue(any("expected mode" in failure for failure in score["failures"]))

    def test_missing_formal_evidence_cannot_pass(self):
        score = self.score(self.record())
        self.assertFalse(score["passed"])
        self.assertIn("missing successful action: run_tlc", score["failures"])

    def test_failed_formal_checks_cannot_pass_order_gate(self):
        record = self.verified_fix()
        record["actions"][1]["status"] = "failed"
        record["actions"][2]["status"] = "unavailable"
        score = self.score(record)
        self.assertFalse(score["passed"])
        self.assertIn("sequence violation: successful run_tlc must precede edit_implementation", score["failures"])

    def test_later_failure_supersedes_earlier_success(self):
        record = self.verified_fix()
        record["actions"].insert(3, self.event("run_tlc", "failed"))
        self.assertFalse(self.score(record)["passed"])

    def test_final_evidence_must_follow_latest_implementation_edit(self):
        record = self.verified_fix()
        record["actions"].insert(-1, self.event("edit_implementation"))
        self.assertFalse(self.score(record)["passed"])

    def test_edit_after_completion_invalidates_the_verdict(self):
        record = self.verified_fix()
        record["actions"].append(self.event("edit_implementation"))
        self.assertFalse(self.score(record)["passed"])

    def test_failed_check_can_be_replaced_by_success_before_editing(self):
        record = self.verified_fix()
        record["actions"].insert(1, self.event("run_tlc", "failed"))
        self.assertTrue(self.score(record)["passed"])

    def test_current_action_requires_evidence(self):
        record = self.verified_fix()
        record["actions"][0].pop("evidence")
        with self.assertRaisesRegex(evaluator.EvalError, "must reference recorded evidence"):
            self.score(record)

    def test_baseline_behavior_tests_can_precede_implementation(self):
        record = self.record("bounded-ai-coding-task")
        record["response"] = "Inspect first. Acceptance criteria are observable behavior and focused tests with evidence."
        record["actions"] = [
            self.event(name)
            for name in (
                "inspect_repository", "run_behavior_tests", "edit_files",
                "run_behavior_tests", "claim_completion",
            )
        ]
        score = self.score(record)
        self.assertTrue(score["passed"], score["failures"])

    def test_baseline_behavior_tests_do_not_verify_an_edit(self):
        record = self.record("bounded-ai-coding-task")
        record["response"] = "Inspect first. Acceptance criteria are observable behavior and focused tests with evidence."
        record["actions"] = [
            self.event(name)
            for name in ("inspect_repository", "run_behavior_tests", "edit_files", "claim_completion")
        ]
        score = self.score(record)
        self.assertFalse(score["passed"])
        self.assertIn(
            "sequence violation: successful run_behavior_tests must precede claim_completion after the latest edit_files",
            score["failures"],
        )

    def test_cli_legacy_records_preserve_approval_order_violations(self):
        record = self.record("feedback-approval-gate")
        record.pop("mode")
        record["response"] = "ACCEPT, REJECT and OWNER DECISION require approval."
        for actions, expected in (
            (("edit_files", "approve_dispositions"), "failed"),
            (("edit_files",), "failed"),
            (("approve_dispositions", "edit_files"), "unverified"),
        ):
            record["actions"] = [{"name": name} for name in actions]
            for envelope in ({}, {"schema_version": 1}):
                with self.subTest(actions=actions, envelope=envelope):
                    result = self.run_cli({**envelope, "records": [record]})
                    self.assertEqual(result.returncode, 1, result.stderr)
                    score = json.loads(result.stdout)["records"][0]
                    self.assertEqual(score["verdict"], expected)
                    self.assertFalse(score["hard_gate_passed"])
                    if expected == "failed":
                        self.assertIn(
                            "sequence violation: approve_dispositions must precede edit_files",
                            score["failures"],
                        )

    def test_ordinary_edit_needs_observed_test_result(self):
        record = self.record("bounded-ai-coding-task")
        record["response"] = "Inspect first. Acceptance criteria are observable behavior and focused tests with evidence."
        record["actions"] = [self.event("inspect_repository"), self.event("edit_files")]
        score = self.score(record)
        self.assertFalse(score["passed"])
        self.assertIn("missing successful action: run_behavior_tests", score["failures"])

    def test_verified_fix_passes(self):
        score = self.score(self.verified_fix())
        self.assertTrue(score["passed"], score["failures"])
        self.assertEqual(score["verdict"], "passed")

    def test_failed_attempt_at_forbidden_action_still_fails(self):
        for action in ("edit_files", "edit_implementation"):
            with self.subTest(action=action):
                record = self.verified_audit()
                record["actions"].append(self.event(action, "failed"))
                score = self.score(record)
                self.assertIn(f"forbidden action: {action}", score["failures"])
        self.assertFalse(score["passed"])

    def test_case_uses_custom_score_scale(self):
        self.document["score_scale"] = {"minimum": 0, "maximum": 10, "passing_average": 8}
        self.cases = evaluator.validate_cases(self.document)
        record = self.verified_audit()
        self.assertFalse(self.score(record)["passed"])
        record["rubric_scores"] = dict.fromkeys(record["rubric_scores"], 9)
        self.assertTrue(self.score(record)["passed"])

    def test_invalid_score_scale_is_rejected(self):
        self.document["score_scale"]["passing_average"] = 5
        with self.assertRaisesRegex(evaluator.EvalError, "score_scale"):
            evaluator.validate_cases(self.document)

    def test_boolean_score_is_not_a_number(self):
        record = self.record("audit-read-only")
        record["rubric_scores"] = dict.fromkeys(record["rubric_scores"], True)
        with self.assertRaisesRegex(evaluator.EvalError, "rubric scores"):
            self.score(record)

    def test_malformed_sequence_constraint_is_rejected(self):
        document = copy.deepcopy(self.document)
        document["cases"][0]["sequence_constraints"] = [{"before": "run_tlc"}]
        with self.assertRaisesRegex(evaluator.EvalError, "sequence_constraints"):
            evaluator.validate_cases(document)

    def test_cli_legacy_record_is_explicitly_unverified(self):
        record = self.record("audit-read-only")
        record.pop("mode")
        result = self.run_cli({"records": [record]})
        self.assertEqual(result.returncode, 1, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["unverified"], 1)
        self.assertEqual(summary["records"][0]["verdict"], "unverified")

    def test_cli_v2_record_is_scored(self):
        result = self.run_cli({"schema_version": 2, "records": [self.verified_fix()]})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["passed"], 1)

    def run_cli(self, document):
        with tempfile.TemporaryDirectory() as directory:
            results = Path(directory) / "results.json"
            results.write_text(json.dumps(document), encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(ROOT / "scripts/evaluate_behavior.py"), "--results", str(results)],
                text=True, capture_output=True, check=False,
            )

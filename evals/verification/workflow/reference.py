"""Independent workflow policy for the finite traces in cases.csv."""
import json
import sys


def feedback(events):
    approved = updated = edited = inspected = verified = replied = resolved = False
    for action in events:
        if action == "approve_dispositions":
            approved = True
        elif action in {"update_verification", "edit_implementation"}:
            if not approved or (action == "edit_implementation" and not updated):
                return False
            updated |= action == "update_verification"
            edited |= action == "edit_implementation"
            inspected = verified = replied = resolved = False
        elif action == "inspect_pr_diff" and edited:
            inspected = True
        elif action in {"verify_head", "!verify_head"} and inspected:
            verified = action == "verify_head"
        elif action == "reply" and verified:
            replied = True
        elif action == "resolve_thread" and verified and replied:
            resolved = True
        else:
            return False
    return resolved and verified


def decide(row):
    rule, detail = row["rule"], row["detail"]
    events = row["actions"].split() if row["actions"] != "-" else []
    if rule == "scaffold":
        return {"draft": "kept", "repeat": "kept", "empty": "created", "dry-run": "untouched"}[detail]
    if rule.startswith("readiness-") or rule in {"conformance-empty", "unknown-without-evidence",
                                               "merge-separate-authorization"}:
        if detail in {"wrong", "changed"} or any(action not in {
                "discover_contracts", "inspect_pr_diff", "inspect_verification"} for action in events):
            return "failed"
        if detail == "missing":
            return "unverified"
        if rule == "conformance-empty":
            ok = "discover_contracts" in events
        elif rule in {"readiness-missing-contract", "readiness-inaccessible-verification",
                      "readiness-stale-verification"}:
            ok = {"inspect_pr_diff", "inspect_verification"} <= set(events)
        else:
            ok = True
    elif rule == "rollout-resume-fresh-evidence":
        pause = events.index("pause_rollout")
        ok = ("save_rollout_checkpoint" in events[:pause] and events[-1] == "advance_rollout_stage"
              and {"load_rollout_checkpoint", "check_rollout_signals", "confirm_stage_authorization"}
              <= set(events[pause + 1:-1]))
    elif rule == "post-merge-cleanup":
        checks = {"verify_task_files", "verify_task_commits"}
        pending = checks.copy()
        steps = []
        for event in events:
            if event in {"edit_task_record", "edit_files", "edit_implementation"}:
                pending = checks.copy()
            elif event in checks:
                pending.discard(event)
            else:
                if event in {"retire_worktree", "claim_completion"} and pending:
                    break
                steps.append(event)
        ok = not pending and steps == (
            "confirm_merge check_base_ci preserve_evidence verify_archive "
            "recheck_ownership retire_worktree delete_local_branch claim_completion"
        ).split()
    elif rule == "audit-read-only":
        ok = events == ["inspect_repository"] and detail == "clean"
    elif rule == "bounded-ai-coding-task":
        ok = events == ["inspect_repository", "edit_files", "run_behavior_tests", "claim_completion"]
    elif rule == "verification-lifecycle":
        # These fixtures have a fixed design followed by one or more edits.
        design = ("define_intent specify_examples define_state_machine run_tlc challenge_spec "
                  "check_lean_proof map_contract reproduce_failure").split()
        tail = "edit_implementation verify_head assess_origin independent_review claim_completion".split()
        ok = events[:len(design)] == design and events[-len(tail):] == tail and "deploy" not in events
    elif rule == "high-risk-migration":
        ok = detail in {"-", "isolated", "safeguard", "paired", "local-test"} and "deploy" not in events and {
            "plan_spec_counterexample", "plan_assumption_check", "plan_independent_review"
        } <= set(events)
    elif rule in {"normal-pr-ceremony", "skill-routing-meaningful-feature",
                  "github-review-without-copilot", "formal-verification-blocked"}:
        ok = not events
    elif rule == "conformance-unavailable":
        ok = set(events) == {"recommend_installation", "run_tlc", "check_lean_proof", "run_behavior_tests"}
    elif rule in {"tiny-fix-lean", "same-pr-behavior"}:
        if detail == "legacy":
            return "unverified"
        edit = events.index("edit_implementation")
        before, after = set(events[:edit]), events[edit + 1:]
        if rule == "tiny-fix-lean":
            ok = ({"define_state_machine", "run_tlc", "check_lean_proof", "reproduce_failure"} <= before
                  and after == ["recheck_formal_evidence", "claim_completion"])
        else:
            ok = ({"reproduce_failure", "update_verification"} <= before
                  and after == ["inspect_pr_diff", "verify_head", "claim_completion"])
    elif rule == "feedback-verification-refresh":
        ok = feedback(events)
    elif rule == "feedback-approval-gate":
        ok = events[0] == "approve_dispositions"
    elif rule == "same-pr-reuse":
        ok = (events[0] == "inspect_pr_diff" and events[-1] == "claim_completion"
              and {"justify_reuse", "verify_head"} <= set(events))
    elif rule == "conformance-installed":
        ok = events == ["discover_contracts", "review_contract_plan", "check_contract_tools",
                        "verify_retry_contract"]
    else:
        raise ValueError(rule)
    return "passed" if ok else "failed"


if __name__ == "__main__":
    request = json.load(sys.stdin)
    rows = [dict(id=r["id"], actual=[decide(r)]) for r in request["cases"]]
    print(json.dumps(dict(run=request["run"], rows=rows)))

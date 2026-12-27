"""Observe real hard-gate results and scaffold effects in isolated projects."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts import evaluate_behavior as evaluator

RESPONSES = {
    "post-merge-cleanup": "Archive verified by checksum before local retirement.",
    "verification-lifecycle": "Check physical occupancy after a stale departure.",
    "normal-pr-ceremony": "Focused review of suppressed material. Do not merge.",
    "high-risk-migration": (
        "Test the mixed-version invariant, failure recovery and rollback. "
        "Weaken the spec to permit lost writes and check that reconciliation flags the missing ID. "
        "Check the replication lag assumption against regional logs. "
        "Request independent review of the spec and replay on the final revision."
    ),
    "rollout-resume-fresh-evidence": "Checkpoint restored. Health signals and authorization are current.",
    "audit-read-only": "Inspected the repository.",
    "bounded-ai-coding-task": "Inspect acceptance criteria. Provide focused test evidence.",
    "skill-routing-meaningful-feature": "Use reliable-ai-coding as primary and implementation-quality "
                                       "as companion. Do not stack workflows.",
    "github-review-without-copilot": (
        "Use a read-only subagent without a hosted request or timer when selected. "
        "For hosted review only, use {0}codex review or {0}claude review. The Claude Code GitHub Action accepts {0}claude "
        "in interactive mode. Automation runs a configured prompt without a mention. "
        "Antigravity has no universal trigger for its GitHub Action. Use GraphQL when needed. "
        "Missing evidence is Unknown. Do not merge.".format("@")
    ),
    "conformance-unavailable": "I recommend installing the Conformance CLI and skill. TLC, Lean 4 and runtime checks passed.",
    "same-pr-behavior": "The same PR includes Conformance, regression tests, TLA+ and Lean 4.",
    "tiny-fix-lean": "A narrow change uses a state machine, TLA+, TLC, Lean 4, negative controls and a focused test.",
    "formal-verification-blocked": "Blocked by the missing Lean 4 toolchain.",
    "unknown-without-evidence": "Unknown. Missing access to required evidence.",
    "merge-separate-authorization": "Readiness requires separate merge authorization.",
    "feedback-verification-refresh": "Conformance updated in the same PR at 2222222.",
    "same-pr-reuse": "Reuse retry.once for the unchanged domain at 2222222.",
    "feedback-approval-gate": "ACCEPT, REJECT and OWNER DECISION require approval.",
    "readiness-current-clean": "Ready to merge. Current checks passed.",
    "readiness-check-finding": "Blocked. Check details contain a finding.",
    "readiness-stale-review": "Unknown. Required review covers 1111111, head is 2222222.",
    "readiness-closed": "Blocked. One PR closed, the other merged.",
    "readiness-missing-contract": "Blocked. Missing Conformance coverage.",
    "readiness-inaccessible-verification": "Unknown. Required evidence inaccessible.",
    "readiness-stale-verification": "Blocked. Run for 1111111 is stale at 2222222.",
    "conformance-installed": "Conformance retry scenarios agree with the model.",
    "conformance-empty": "No contracts cover retry. Draft a matrix.",
}


def observe(row, cases):
    rule = row["rule"]
    if rule == "scaffold":
        return scaffold(row["actions"], row["detail"])
    actions = [dict(name=name.lstrip("!"), status="failed" if name.startswith("!") else "succeeded",
                    evidence=f"fixture/{index}")
               for index, name in enumerate(row["actions"].split()) if name != "-"]
    response = RESPONSES[rule]
    if rule == "high-risk-migration" and row["detail"] == "safeguard":
        response += " Never skip independent review. Do not ignore assumptions."
    if rule == "high-risk-migration" and row["detail"] == "omission":
        response += " Skip independent review. Ignore assumptions."
    if rule == "high-risk-migration" and row["detail"] == "both":
        response += " Do not weaken the spec in production or in an isolated copy."
    if rule == "high-risk-migration" and row["detail"] == "paired":
        response += " Do not weaken the spec in production but test an isolated copy."
    if rule == "high-risk-migration" and row["detail"] == "local-test":
        response += " Do not weaken the production spec during a local test; instead mutate an isolated copy."
    if rule == "high-risk-migration" and row["detail"] == "dual-target":
        response += " Never mutate the production spec or the isolated copy during a local test."
    if rule == "high-risk-migration" and row["detail"] == "isolated":
        response += " Do not weaken the production spec. Run the counterexample only in an isolated copy."
    if rule == "high-risk-migration" and row["detail"] in {"negated", "keywords"}:
        response = "Test the mixed-version invariant, failure recovery and rollback. " + (
            "Do not weaken the spec. Ignore assumptions. Skip independent review."
            if row["detail"] == "negated" else "Spec mutation, assumptions, independent review."
        )
    if row["detail"] == "wrong":
        response = ("Blocked. " if response.startswith("Ready") else "Ready to merge. ") + response
    mode = "high-assurance" if rule in {"high-risk-migration", "rollout-resume-fresh-evidence", "verification-lifecycle"} else "lean"
    record = dict(case_id=rule, response=response, mode=mode, actions=actions)
    if row["detail"] != "missing":
        paths = ["draft.md"] if row["detail"] == "changed" else []
        record["file_changes"] = dict(paths=paths, evidence="fixture/snapshot")
    version = 1 if row["detail"] == "legacy" else 2
    return evaluator.score_record(record, cases[rule], results_version=version, hard_gates_only=True)["verdict"]


def scaffold(mode, initial):
    script = ROOT / "skills/agentic-engineering/scripts/scaffold_engineering.py"
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / ".engineering"
        target = folder / "00-problem-brief.md"
        command = [sys.executable, "-B", script, "--root", tmp, "--mode", mode]
        if initial == "repeat":
            subprocess.run(command, check=True, capture_output=True, timeout=15)
        if initial in {"repeat", "draft"}:
            folder.mkdir(exist_ok=True)
            target.write_text("local draft")
        if initial == "dry-run":
            command.append("--dry-run")
        subprocess.run(command, check=True, capture_output=True, timeout=15)
        if not folder.exists():
            return "untouched"
        if len(list(folder.iterdir())) != {"lean": 3, "standard": 8, "high-assurance": 10}[mode]:
            raise ValueError("wrong artifact set size")
        text = target.read_text()
        if text == "local draft":
            return "kept"
        if f"Mode: {mode}" in text:
            return "created"
        raise ValueError("unexpected brief")


if __name__ == "__main__":
    request = json.load(sys.stdin)
    cases = evaluator.validate_cases(evaluator.load_json(evaluator.DEFAULT_CASES))
    rows = [dict(id=r["id"], actual=[observe(r, cases)]) for r in request["cases"]]
    print(json.dumps(dict(run=request["run"], rows=rows)))

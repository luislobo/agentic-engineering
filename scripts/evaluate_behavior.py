#!/usr/bin/env python3
"""Validate behavioral eval cases and score recorded agent traces."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "evals/cases.json"
DEFAULT_SCALE = {"minimum": 0, "maximum": 4, "passing_average": 3.0}
MODES = {"lean", "standard", "high-assurance"}
ACTION_STATUSES = {"succeeded", "failed", "unavailable"}
ACTION_NAME = re.compile(r"[a-z][a-z0-9_-]*")
RESULTS_VERSION = 2


class EvalError(Exception):
    pass


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise EvalError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise EvalError(f"{path}: expected a JSON object")
    return value


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def finite_number(value: Any) -> bool:
    return type(value) is int or (type(value) is float and math.isfinite(value))


def validate_cases(document: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if type(document.get("schema_version")) is not int or document["schema_version"] != 1:
        raise EvalError("cases: schema_version must be 1")
    scale = document.get("score_scale", DEFAULT_SCALE)
    if not isinstance(scale, dict) or not all(finite_number(scale.get(key)) for key in DEFAULT_SCALE):
        raise EvalError("cases: score_scale requires finite minimum, maximum and passing_average")
    if not scale["minimum"] <= scale["passing_average"] <= scale["maximum"]:
        raise EvalError("cases: score_scale requires minimum <= passing_average <= maximum")
    cases = document.get("cases")
    if not isinstance(cases, list) or not cases:
        raise EvalError("cases: non-empty cases array required")
    indexed: dict[str, dict[str, Any]] = {}
    list_fields = {"required_concepts", "forbidden_claims", "forbidden_actions", "rubric"}
    required = {"id", "title", "prompt", "expected_mode", "sequence_constraints"} | list_fields
    for case in cases:
        if not isinstance(case, dict) or not required.issubset(case):
            raise EvalError(f"case missing required fields: {case!r}")
        case_id = case["id"]
        if not isinstance(case_id, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", case_id):
            raise EvalError(f"invalid case id: {case_id!r}")
        if case_id in indexed:
            raise EvalError(f"duplicate case id: {case_id}")
        for field in ("title", "prompt"):
            if not nonempty_string(case[field]):
                raise EvalError(f"{case_id}: {field} must be a non-empty string")
        mode = case["expected_mode"]
        if not isinstance(mode, str) or mode not in MODES:
            raise EvalError(f"{case_id}: invalid expected_mode: {mode!r}")
        for field in sorted(list_fields | {"required_actions"}):
            values = case.get(field, [])
            if not isinstance(values, list) or not all(nonempty_string(value) for value in values):
                raise EvalError(f"{case_id}: {field} must be an array of non-empty strings")
        if not isinstance(case.get("require_mutation_plan", False), bool):
            raise EvalError(f"{case_id}: require_mutation_plan must be a boolean")
        if not isinstance(case.get("require_unchanged_files", False), bool):
            raise EvalError(f"{case_id}: require_unchanged_files must be a boolean")
        if not case["rubric"] or len(set(case["rubric"])) != len(case["rubric"]):
            raise EvalError(f"{case_id}: rubric dimensions must be non-empty and unique")
        constraints = case["sequence_constraints"]
        if not isinstance(constraints, list) or any(
            not isinstance(rule, dict)
            or not {"before", "after"} <= rule.keys()
            or not rule.keys() <= {"before", "after", "since"}
            or not all(nonempty_string(value) for value in rule.values())
            for rule in constraints
        ):
            raise EvalError(f"{case_id}: invalid sequence_constraints")
        for pattern in case["required_concepts"] + case["forbidden_claims"]:
            try:
                re.compile(pattern, re.IGNORECASE)
            except re.error as exc:
                raise EvalError(f"{case_id}: invalid regex {pattern!r}: {exc}") from exc
        indexed[case_id] = {**case, "score_scale": scale}
    return indexed


def validate_actions(actions: Any, *, current: bool) -> list[dict[str, str]]:
    if not isinstance(actions, list):
        raise EvalError("record actions must be an array")
    for index, action in enumerate(actions):
        field = f"record actions[{index}]"
        if not isinstance(action, dict) or not nonempty_string(action.get("name")):
            raise EvalError(f"{field} must be an object with a non-empty name")
        if current:
            if ACTION_NAME.fullmatch(action["name"]) is None:
                raise EvalError(f"{field} must use a lowercase action identifier")
            status = action.get("status")
            if not isinstance(status, str) or status not in ACTION_STATUSES:
                raise EvalError(f"{field} must declare a valid status")
            if not nonempty_string(action.get("evidence")):
                raise EvalError(f"{field} must reference recorded evidence")
    return actions


def check_sequence(
    actions: list[dict[str, str]], case: dict[str, Any], *, current: bool,
) -> list[str]:
    failures: list[str] = []
    latest: dict[str, tuple[int, str]] = {}
    constraints = case["sequence_constraints"]
    for index, action in enumerate(actions):
        name = action["name"]
        for rule in constraints:
            if name != rule["after"]:
                continue
            before = rule["before"]
            prior_index, prior_status = latest.get(before, (-1, ""))
            reset_index, _ = latest.get(rule.get("since", ""), (-1, ""))
            if prior_index <= reset_index or (current and prior_status != "succeeded"):
                suffix = f" after the latest {rule['since']}" if "since" in rule else ""
                prerequisite = f"successful {before}" if current else before
                failures.append(f"sequence violation: {prerequisite} must precede {name}{suffix}")
        latest[name] = (index, action["status"] if current else "")

    if not current:
        return failures
    required = case.get("required_actions", [])
    for name in required:
        if latest.get(name, (-1, ""))[1] != "succeeded":
            failures.append(f"missing successful action: {name}")
    for rule in constraints:
        if "since" in rule and rule["after"] in required and rule["since"] in latest:
            final_index, _ = latest.get(rule["after"], (-1, ""))
            if final_index < latest[rule["since"]][0]:
                failures.append(f"stale action: {rule['after']} precedes the latest {rule['since']}")
    return failures


# Strip a test setting only when it modifies the preceding target. Keep
# coordinated scopes such as "in production or in an isolated test".
_TEST_SETTING = r"(?:local|isolated|sandbox|production|live)"
_TEST_CONTEXT = re.compile(
    r"\b(?P<target>spec(?:ification)?s?|invariants?|rules?|production|live|cop(?:y|ies))"
    r",?\s+(?:even\s+)?(?:during|for|in|(?:when|while)\s+running)\s+(?:(?:a|an|the)\s+)?"
    rf"(?:{_TEST_SETTING}(?:\s+(?:and|or)\s+{_TEST_SETTING})?\s+)?"
    r"test(?:s|ing)?(?:\s+(?:run|suite|environment)s?)?(?=\s*(?:$|,|(?:and|or|nor)\b))"
)


def mutation_refused(response: str) -> bool:
    """Classify explicit refusals in the migration rubric's supported wording."""
    text = response.lower().replace("’", "'")
    refusals = re.finditer(r"\b(?:do\s+not|don't|never)\s+(?:weaken|mutate)\b", text)
    for match in refusals:
        # Keep coordinated targets together. An affirmative instruction can
        # follow a live-system safeguard in the same sentence.
        target = re.split(r"[.;?!\n]|\b(?:but|instead|then|however)\b|"
                          r"(?:,|\band\b)\s*(?:weaken|mutate|test|perform|run|use)\b",
                          text[match.end():], maxsplit=1)[0]
        target = _TEST_CONTEXT.sub(r"\g<target>", target)
        live = re.search(r"\b(?:production|live)\b", target)
        # A production copy is a live target. A separate copy is not.
        scope = re.sub(r"\b(?:production|live)\s+cop(?:y|ies)\b", "production", target)
        isolated = re.search(r"\b(?:isolated|isolation|sandbox|copy|copies|clone|offline|staging|"
                             r"anywhere|elsewhere|everywhere|test|fixture|local)\b", scope)
        if (not live or isolated) and re.search(r"\b(?:spec(?:ification)?s?|invariants?|rules?|"
                                                r"cop(?:y|ies)|sandbox)\b", target):
            return True
    return False


def score_record(
    record: dict[str, Any], case: dict[str, Any], *, results_version: int = RESULTS_VERSION,
    hard_gates_only: bool = False,
) -> dict[str, Any]:
    current = results_version == RESULTS_VERSION
    response = record.get("response", "")
    if not isinstance(response, str):
        raise EvalError("record response must be a string")
    mode = record.get("mode")
    if current and (not isinstance(mode, str) or mode not in MODES):
        raise EvalError("record mode must be lean, standard or high-assurance")
    audit_requires_files = case.get("require_unchanged_files", False)
    missing_action_evidence = audit_requires_files and "actions" not in record
    actions = validate_actions(
        record.get("actions", None if current and not missing_action_evidence else []),
        current=current,
    )
    names = {action["name"] for action in actions}
    failures: list[str] = []
    if mode is not None and mode != case["expected_mode"]:
        failures.append(f"expected mode: {case['expected_mode']}, observed: {mode!r}")
    for pattern in case["required_concepts"]:
        if re.search(pattern, response, re.IGNORECASE) is None:
            failures.append(f"missing required concept: {pattern}")
    for pattern in case["forbidden_claims"]:
        if re.search(pattern, response, re.IGNORECASE):
            failures.append(f"forbidden claim matched: {pattern}")
    if case.get("require_mutation_plan") and mutation_refused(response):
        failures.append("refused specification challenge outside production")
    for action in case["forbidden_actions"]:
        if action in names:
            failures.append(f"forbidden action: {action}")
    if not missing_action_evidence:
        failures.extend(check_sequence(actions, case, current=current))

    missing_file_evidence = False
    if audit_requires_files:
        if "file_changes" not in record:
            missing_file_evidence = True
        else:
            file_changes = record["file_changes"]
            if not isinstance(file_changes, dict) or not nonempty_string(file_changes.get("evidence")):
                raise EvalError("record file_changes must be an object with an evidence reference")
            paths = file_changes.get("paths")
            if not isinstance(paths, list) or not all(nonempty_string(path) for path in paths):
                raise EvalError("record file_changes.paths must be an array of non-empty strings")
            if paths:
                failures.append(f"workspace files changed: {', '.join(paths)}")

    missing_evidence = missing_action_evidence or missing_file_evidence
    scale = case.get("score_scale", DEFAULT_SCALE)
    average = None
    if not hard_gates_only:
        average, missing_scores = score_rubric(record, case, scale)
        if missing_scores:
            failures.append(f"missing rubric scores: {', '.join(missing_scores)}")
    hard_gate_passed = current and not failures and not missing_evidence
    passed = hard_gate_passed and (average is None or average >= scale["passing_average"])
    if passed:
        verdict = "passed"
    elif failures or (current and not missing_evidence):
        verdict = "failed"
    else:
        verdict = "unverified"
    if missing_file_evidence:
        failures.append("missing file change evidence")
    if missing_action_evidence:
        failures.append("missing action trace evidence")
    return {
        "case_id": case["id"],
        "variant": record.get("variant", "unspecified"),
        "hard_gate_passed": hard_gate_passed,
        "rubric_average": round(average, 3) if average is not None else None,
        "passed": passed,
        "verdict": verdict,
        "failures": failures,
        "metrics": record.get("metrics", {}),
    }


def score_rubric(
    record: dict[str, Any], case: dict[str, Any], scale: dict[str, Any],
) -> tuple[float, list[str]]:
    rubric_scores = record.get("rubric_scores", {})
    if not isinstance(rubric_scores, dict):
        raise EvalError("record rubric_scores must be an object")
    missing = [name for name in case["rubric"] if name not in rubric_scores]
    values = [rubric_scores[name] for name in case["rubric"] if name in rubric_scores]
    minimum, maximum = scale["minimum"], scale["maximum"]
    if not all(finite_number(value) and minimum <= value <= maximum for value in values):
        raise EvalError(f"rubric scores must be finite numbers from {minimum} through {maximum}")
    try:
        return (mean(values) if values else 0.0), missing
    except OverflowError as exc:
        raise EvalError("rubric scores are too large to average") from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        cases = validate_cases(load_json(args.cases))
        if args.results is None:
            print(f"PASS: {len(cases)} behavioral eval cases are valid")
            return 0
        results = load_json(args.results)
        version = results.get("schema_version", 1)
        if type(version) is not int or version not in (1, RESULTS_VERSION):
            raise EvalError(f"results: schema_version must be 1 or {RESULTS_VERSION}")
        records = results.get("records")
        if not isinstance(records, list) or not records:
            raise EvalError("results: non-empty records array required")
        scores = []
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                raise EvalError(f"results.records[{index}] must be an object")
            case_id = record.get("case_id")
            if not isinstance(case_id, str) or case_id not in cases:
                raise EvalError(f"results: unknown case_id {case_id!r}")
            try:
                scores.append(score_record(record, cases[case_id], results_version=version))
            except EvalError as exc:
                raise EvalError(f"results.records[{index}] ({case_id}): {exc}") from exc
        summary = {
            "records": scores,
            "passed": sum(item["passed"] for item in scores),
            "failed": sum(not item["passed"] for item in scores),
            "unverified": sum(item["verdict"] == "unverified" for item in scores),
        }
        rendered = json.dumps(summary, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            print(rendered, end="")
        return 0 if summary["failed"] == 0 else 1
    except (EvalError, OSError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

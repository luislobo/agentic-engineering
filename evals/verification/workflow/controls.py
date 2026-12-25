"""Check distributed policy anchors and inject isolated faults into real handlers."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SKILL = Path("skills/agentic-engineering")
SCAFFOLD = SKILL / "scripts/scaffold_engineering.py"
MAIN = SKILL / "SKILL.md"
ANCHORS = {
    "cleanup": (MAIN, "Run the [post-merge cleanup](references/post-merge.md) automatically"),
    "authorization": (MAIN, "Treat assessment-only requests as read-only."),
    "formal": (MAIN, "Every implementation change under this skill requires a state machine, "
                     "a TLA+ model checked with TLC, and a property checked in Lean 4."),
    "same_pr": (MAIN, "Missing or stale required coverage blocks completion."),
    "routing": (MAIN, "[Conformance checks](references/conformance.md)"),
    "receipt": (SKILL / "references/conformance.md", "validate_evidence.py\" FILE --base BASE --head HEAD_SHA"),
    "reply": (SKILL / "references/pr-feedback-closure.md", "update the reply before resolving"),
    "merge": (SKILL / "references/merge-readiness.md", "Merge requires separate explicit authorization."),
}


def policy(root):
    observations = {}
    for key, (path, phrase) in ANCHORS.items():
        observations[key] = phrase in " ".join((root / path).read_text().split())
        if not observations[key]:
            raise ValueError(f"missing policy: {key}")
    return observations


def replace(path, before, after):
    text = path.read_text()
    if text.count(before) != 1 or before == after:
        raise ValueError(f"expected a unique mutation target in {path}")
    path.write_text(text.replace(before, after))


def counterexample(path, before, after, name, wrong):
    with (HERE / "cases.csv").open(newline="") as stream:
        case, = [row for row in csv.DictReader(stream) if row["id"] == name]
    expected = case.pop("expected")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        adapter = HERE.relative_to(ROOT) / "observe.py"
        for item in (adapter, "scripts/evaluate_behavior.py", "evals/cases.json", SCAFFOLD):
            (root / item).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / item, root / item)
        replace(root / path, before, after)
        request = dict(run="control", cases=[case])
        result = subprocess.run([sys.executable, "-B", adapter], input=json.dumps(request),
                                cwd=root, text=True, capture_output=True, timeout=30, check=True)
        observed = json.loads(result.stdout)
        if wrong == expected or observed != dict(run="control", rows=[dict(id=name, actual=[wrong])]):
            raise ValueError(f"missing counterexample for {name}: {observed}")
        return observed["rows"][0]["actual"][0]


def mutations():
    results = {}
    results["ignored_refusal"] = counterexample(
        "scripts/evaluate_behavior.py", "and mutation_refused(response):", "and False:",
        "migration-both", "passed")
    results["stale_inspection"] = counterexample(
        "scripts/evaluate_behavior.py", "prior_index <= reset_index", "prior_index < 0",
        "stale-inspection", "passed")
    results["stale_reply"] = counterexample(
        "evals/cases.json", '"reply", "after": "resolve_thread", "since": "edit_implementation"',
        '"reply", "after": "resolve_thread"', "reply-before-edit", "passed")
    results["ignored_write"] = counterexample(
        "scripts/evaluate_behavior.py", "if action in names:", "if False:", "attempt", "passed")
    results["overwrite"] = counterexample(
        SCAFFOLD, 'target.open("x"', 'target.open("w"', "preserve", "created")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(ROOT / SKILL, root / SKILL)
        replace(root / MAIN, ANCHORS["same_pr"][1], "Coverage is optional.")
        try:
            policy(root)
        except ValueError as exc:
            if str(exc) != "missing policy: same_pr":
                raise
            results["missing_gate"] = str(exc)
        else:
            raise ValueError("missing same-PR gate accepted")
    return results


if __name__ == "__main__":
    request = json.load(sys.stdin)
    details = policy(ROOT)
    print(json.dumps(dict(run=request["run"], status="pass", checks=list(details), details=details)))

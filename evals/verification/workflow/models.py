"""Run pinned TLC and Lean models. Require the intended counterexample for each fault."""
from dataclasses import dataclass
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

MODELS = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Model:
    path: str
    states: int
    invariant: str
    witness: tuple[str, ...]
    audit: str
    before: str
    after: str
    diagnostic: str
    broken: str = "Broken"
    additional: tuple[str, ...] = ()


MODELS_TO_CHECK = (
    Model("EvalEvidence", 16, "SuccessfulCheckBeforeEdit", ('result = "failed"', "badEdit = TRUE"),
          "'EvalEvidence.evidence_gate_safe' depends on axioms: [propext]",
          "(verified : s.checkPassed = true)", "(verified : s.checkPassed = false)",
          "error: unsolved goals\ncase edit",
          additional=("FreshOnlyAfterEdit", "AcceptedWithFreshEvidence")),
    Model("readiness/Readiness", 96, "ReadyRequiresCurrentClearOpen",
          ('verdict = "ready"', "checkFinding = TRUE"),
          "'PullRequest.readyRequiresCurrentClearOpen' depends on axioms: [propext]",
          " || checkFinding then", " then", "error: unsolved goals\ncase true.true.false.true"),
    Model("scaffold/Scaffold", 4, "DraftPreserved", ("draftCreated = TRUE", 'file = "template"'),
          "'preservesExisting' does not depend on any axioms",
          "some existing => some existing", "some existing => some template",
          "error: tactic 'rfl' failed, the left-hand side\n  createExclusively (some existing)", "Legacy"),
    Model("workflow/Obligation", 9, "Consistent", ("accepted = TRUE", "denied = TRUE"),
          "'Obligation.consistent' does not depend on any axioms",
          "planned && !denied && !deployed", "planned && !deployed",
          "error: tactic 'decide' proved that the proposition\n  accept true true false"),
    Model("workflow/Lifecycle", 11, "ProofAfterChallenge", ("phase = 5", "challenged = FALSE"),
          "'Lifecycle.proofGate' does not depend on any axioms",
          "modeled && checked && challenged", "modeled && checked",
          "error: tactic 'decide' proved that the proposition\n  mayProve true true false"),
    Model("workflow/Cleanup", 10, "Preserved", ("phase = 4", "verified = FALSE"),
          "'Cleanup.evidenceFirst' does not depend on any axioms",
          "merged && verified && eligible", "merged && eligible",
          "error: tactic 'decide' proved that the proposition\n  retire true false true"),
    Model("workflow/Origin", 17, "Complete", ("accepted = TRUE", "replayed = FALSE"),
          "'Origin.complete' does not depend on any axioms",
          "auth && context && intact && replay", "auth && context && intact",
          "error: tactic 'decide' proved that the proposition\n  accept true true true false"),
    Model("workflow/Workflow", 12, "CurrentReply", ('decision = "resolved"', "replied = FALSE"),
          "'Workflow.current_reply' does not depend on any axioms\n"
          "'Workflow.write_guard' does not depend on any axioms",
          "inspected && verified && replied", "inspected && verified",
          "error: tactic 'decide' proved that the proposition\n  resolve true true false", additional=("Reviewed",)),
)


def run(folder, command, code, *markers):
    result = subprocess.run(command, cwd=folder, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=45)
    if result.returncode != code or not all(marker in result.stdout for marker in markers):
        raise ValueError((command, result.returncode, result.stdout[-1500:]))
    return result.stdout.strip()


def state_count(output, expected):
    totals = re.findall(r"^\d+ states generated, (\d+) distinct states found, (\d+) states left on queue\.$",
                        output, re.MULTILINE)
    if totals != [(str(expected), "0")]:
        raise ValueError(f"unexpected TLC state count: {totals}")
    return int(totals[0][0])


def final_witness(output, expected):
    # An earlier state may contain the same finding before the faulty decision.
    states = re.split(r"^State \d+: [^\n]*\n", output, flags=re.MULTILINE)
    lines = states[-1].split("\n\n", 1)[0].splitlines()
    assignments = {}
    for line in lines:
        if line.startswith("/\\ "):
            field, _, _ = line[3:].partition(" = ")
            if field in assignments:
                raise ValueError(f"ambiguous counterexample field: {field}")
            assignments[field] = line[3:]
    observed = tuple(assignments.get(fact.partition(" = ")[0]) for fact in expected)
    if len(states) < 2 or observed != expected:
        raise ValueError(f"missing counterexample in final state: {expected}")
    return " | ".join(observed)


def verify(model, folder, jar, broken, override=None):
    source = MODELS / model.path
    name = source.name
    cfg = name + (model.broken if broken else "") + ".cfg"
    for filename in (cfg, name + ".lean", name + ".tla"):
        shutil.copyfile(source.parent / filename, folder / filename)
    lean = folder / (name + ".lean")
    tlc = ["java", "-Xmx512m", "-cp", jar, "tlc2.TLC", "-workers", "1", "-metadir", "states",
           "-config", override or cfg, name + ".tla"]
    if broken:
        output = run(folder, tlc, 12, f"Error: Invariant {model.invariant} is violated.")
        observation = final_witness(output, model.witness)
        text = lean.read_text()
        if text.count(model.before) != 1:
            raise ValueError(f"missing or ambiguous mutation in {name}")
        lean.write_text(text.replace(model.before, model.after))
        run(folder, ["lean", lean.name], 1, model.diagnostic)
        # Record only the confirmed diagnostic, omitting paths and line numbers.
        audit = model.diagnostic
    else:
        output = run(folder, [*tlc[:-1], "-coverage", "1", tlc[-1]], 0,
                     "Model checking completed. No error has been found.")
        observation = state_count(output, model.states)
        for invariant in (model.invariant, *model.additional):
            pattern = rf"^<{invariant} line [^\n]+>\n[ \t]+line [^\n]+: [1-9]\d*$"
            if not re.search(pattern, output, re.MULTILINE):
                raise ValueError(f"TLC did not check {invariant}")
        audit = run(folder, ["lean", "-DwarningAsError=true", lean.name], 0)
        if audit != model.audit:
            raise ValueError(f"unexpected axiom report for {name}: {audit}")
    return {f"{name}.tlc": observation, f"{name}.lean": audit}


def check_omission(folder, jar):
    model = MODELS_TO_CHECK[-1]
    source = MODELS / model.path
    config = folder / "omitted.cfg"
    config.write_text(source.with_suffix(".cfg").read_text().replace("CurrentReply Reviewed", "Reviewed"))
    try:
        verify(model, folder, jar, False, config)
    except ValueError as exc:
        if str(exc) != "TLC did not check CurrentReply":
            raise
        return str(exc)
    else:
        raise ValueError("accepted a missing CurrentReply invariant")


def models(broken):
    jar = Path(os.environ["TLA2TOOLS_JAR"]).resolve()
    if hashlib.sha256(jar.read_bytes()).hexdigest() != (
            "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"):
        raise ValueError("expected TLA+ tools 1.7.4")
    run(MODELS, ["lean", "--version"], 0, "Lean (version 4.19.0,")
    details = {}
    for model in MODELS_TO_CHECK:
        with TemporaryDirectory() as tmp:
            details.update(verify(model, Path(tmp), jar, broken))
    if broken:
        with TemporaryDirectory() as tmp:
            details["missing_invariant"] = check_omission(Path(tmp), jar)
    return details


if __name__ == "__main__":
    request = json.load(sys.stdin)
    details = models(request["engine"] == "mutation")
    if request["engine"] == "mutation":
        from controls import mutations
        details.update(mutations())
    print(json.dumps(dict(run=request["run"], status="pass", checks=list(details), details=details)))

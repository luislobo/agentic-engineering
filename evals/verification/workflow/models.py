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
    witness: str
    audit: str
    before: str
    after: str
    diagnostic: str
    broken: str = "Broken"
    additional: tuple[str, ...] = ()


MODELS_TO_CHECK = (
    Model("EvalEvidence", 16, "SuccessfulCheckBeforeEdit", "badEdit = TRUE",
          "'EvalEvidence.evidence_gate_safe' depends on axioms: [propext]",
          "(verified : s.checkPassed = true)", "(verified : s.checkPassed = false)",
          "error: unsolved goals\ncase edit",
          additional=("FreshOnlyAfterEdit", "AcceptedWithFreshEvidence")),
    Model("readiness/Readiness", 96, "ReadyRequiresCurrentClearOpen", "checkFinding = TRUE",
          "'PullRequest.readyRequiresCurrentClearOpen' depends on axioms: [propext]",
          " || checkFinding then", " then", "error: unsolved goals\ncase true.true.false.true"),
    Model("scaffold/Scaffold", 4, "DraftPreserved", 'file = "template"',
          "'preservesExisting' does not depend on any axioms",
          "some existing => some existing", "some existing => some template",
          "error: tactic 'rfl' failed, the left-hand side\n  createExclusively (some existing)", "Legacy"),
    Model("workflow/Workflow", 12, "CurrentReply", 'decision = "resolved"',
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
        run(folder, tlc, 12, f"Error: Invariant {model.invariant} is violated.", model.witness)
        text = lean.read_text()
        if text.count(model.before) != 1:
            raise ValueError(f"missing or ambiguous mutation in {name}")
        lean.write_text(text.replace(model.before, model.after))
        run(folder, ["lean", lean.name], 1, model.diagnostic)
    else:
        output = run(folder, [*tlc[:-1], "-coverage", "1", tlc[-1]], 0,
                     "Model checking completed. No error has been found.",
                     f", {model.states} distinct states found, 0 states left on queue.")
        for invariant in (model.invariant, *model.additional):
            pattern = rf"^<{invariant} line [^\n]+>\n[ \t]+line [^\n]+: [1-9]\d*$"
            if not re.search(pattern, output, re.MULTILINE):
                raise ValueError(f"TLC did not check {invariant}")
        audit = run(folder, ["lean", "-DwarningAsError=true", lean.name], 0)
        if audit != model.audit:
            raise ValueError(f"unexpected axiom report for {name}: {audit}")
    return [f"{name}.tlc", f"{name}.lean"]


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
    else:
        raise ValueError("accepted a missing CurrentReply invariant")


def models(broken):
    jar = Path(os.environ["TLA2TOOLS_JAR"]).resolve()
    if hashlib.sha256(jar.read_bytes()).hexdigest() != (
            "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"):
        raise ValueError("expected TLA+ tools 1.7.4")
    run(MODELS, ["lean", "--version"], 0, "Lean (version 4.19.0,")
    checks = []
    for model in MODELS_TO_CHECK:
        with TemporaryDirectory() as tmp:
            checks.extend(verify(model, Path(tmp), jar, broken))
    if broken:
        with TemporaryDirectory() as tmp:
            check_omission(Path(tmp), jar)
        checks.append("missing_invariant")
    return checks


if __name__ == "__main__":
    request = json.load(sys.stdin)
    checks = models(request["engine"] == "mutation")
    if request["engine"] == "mutation":
        from controls import mutations
        checks.extend(mutations())
    print(json.dumps(dict(run=request["run"], status="pass", checks=checks, details={})))

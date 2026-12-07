#!/usr/bin/env python3
"""Verify the retry example and require the intended failure from each negative control."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


RETRY = Path(__file__).resolve().parents[1] / "docs/formal-verification/retry"
CORRECT_RETRY = "  | retry (n : Nat) : Step ⟨.ready, true, n⟩ ⟨.replyPending, true, n⟩"
BROKEN_RETRY = "  | retry (n : Nat) : Step ⟨.ready, true, n⟩ ⟨.replyPending, true, n + 1⟩"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


class VerificationError(Exception):
    pass


def run_check(
    label: str, command: list[str], workspace: Path, expected_status: int, *expected_output: str,
) -> str:
    print(f"\n{label}: {subprocess.list2cmdline(command)}", flush=True)
    result = subprocess.run(
        command, cwd=workspace, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", check=False,
    )
    print(result.stdout, end="", flush=True)
    if result.returncode != expected_status:
        raise VerificationError(f"{label}: expected exit {expected_status}, got {result.returncode}")
    for pattern in expected_output:
        if re.search(pattern, result.stdout, flags=re.MULTILINE) is None:
            raise VerificationError(f"{label}: expected output matching {pattern!r}")
    return result.stdout


def check_lean_axioms(output: str) -> None:
    if re.search(r"^'at_most_once' does not depend on any axioms$", output, flags=re.MULTILINE):
        return
    reported = re.search(r"^'at_most_once' depends on axioms: \[([^\]]+)\]$", output, flags=re.MULTILINE)
    if reported is None:
        raise VerificationError("Lean proof: missing axiom report for at_most_once")
    unexpected = set(reported[1].split(", ")) - ALLOWED_AXIOMS
    if unexpected:
        raise VerificationError(f"Lean proof: unexpected axioms: {', '.join(sorted(unexpected))}")


def verify(java: str, lean: str, jar: Path, workspace: Path) -> None:
    tlc = [java, "-Xmx512m", "-XX:+UseParallelGC", "-cp", str(jar), "tlc2.TLC", "-workers", "1"]
    run_check(
        "TLC fixed model",
        tlc + ["-coverage", "1", "-metadir", "tlc-fixed", "-config", "Retry.cfg", "Retry.tla"],
        workspace, 0, r"^Model checking completed\. No error has been found\.$",
        r"^<AtMostOnce line [^\n]+>\n[ \t]+line [^\n]+: [1-9]\d*$",
    )
    run_check(
        "TLC negative control",
        tlc + ["-metadir", "tlc-broken", "-config", "RetryBroken.cfg", "Retry.tla"],
        workspace, 12, r"^Error: Invariant AtMostOnce is violated\.$",
        r"^State \d+: <Retry ", r"effects = 2\b",
    )
    proof_output = run_check("Lean fixed proof", [lean, "-DwarningAsError=true", "Retry.lean"], workspace, 0)
    check_lean_axioms(proof_output)

    source = (workspace / "Retry.lean").read_text(encoding="utf-8")
    if source.splitlines().count(CORRECT_RETRY) != 1:
        raise VerificationError("Lean negative control: expected exactly one retry transition to mutate")
    changed = source.replace(CORRECT_RETRY + "\n", BROKEN_RETRY + "\n", 1)
    (workspace / "RetryBroken.lean").write_text(changed, encoding="utf-8")
    run_check(
        "Lean negative control", [lean, "RetryBroken.lean"], workspace, 1,
        r"error: unsolved goals$", r"^case retry$",
    )


def main() -> int:
    try:
        jar_path = os.environ.get("TLA2TOOLS_JAR")
        if not jar_path or not Path(jar_path).is_file():
            raise VerificationError("Set TLA2TOOLS_JAR to the TLA+ tools JAR")
        java, lean = shutil.which("java"), shutil.which("lean")
        if not java or not lean:
            raise VerificationError("Put Java and Lean 4 on PATH")
        with tempfile.TemporaryDirectory(prefix="agentic-retry-") as directory:
            workspace = Path(directory)
            for name in ("Retry.tla", "Retry.cfg", "RetryBroken.cfg", "Retry.lean"):
                shutil.copyfile(RETRY / name, workspace / name)
            run_check("Lean version", [lean, "--version"], workspace, 0)
            verify(java, lean, Path(jar_path).resolve(), workspace)
    except (OSError, UnicodeError, VerificationError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print("\nPASS: TLC and Lean verified the retry example and detected both deliberate faults.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

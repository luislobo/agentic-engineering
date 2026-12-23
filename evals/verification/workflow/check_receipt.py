"""Replay an isolated edit of each observation through the installed CLI."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def replay(path):
    return subprocess.run(
        ["conformance", "report", path, "--rule", "agentic.engineering", "--strict-details", "--json"],
        text=True, capture_output=True, timeout=30)


def challenge(receipt, path):
    result, = receipt["results"]
    if result["action"] != "verify" or result["requirements"]["strict_details"] is not True:
        raise ValueError("expected a strict verification run")
    if not result["engines"]:
        raise ValueError("missing engines")
    path.write_text(json.dumps(receipt))
    replay(path).check_returncode()
    count = 0
    for engine, report in result["engines"].items():
        details = report["details"]
        if not details or set(details) != set(report["checks"]):
            raise ValueError(f"{engine}: expected an observation per check")
        for name, value in details.items():
            # True and 1 compare equal in Python, as do integer and float counts.
            if type(value) is bool:
                details[name] = int(value)
            elif type(value) is int:
                details[name] = float(value)
            else:
                details[name] = value + "!"
            path.write_text(json.dumps(receipt))
            details[name] = value
            edited = replay(path)
            expected = f"{engine}/{name}: detail check failed"
            if edited.returncode != 1 or json.loads(edited.stdout) != {"error": expected}:
                raise ValueError(f"expected {expected}, got {edited.stdout} {edited.stderr}")
            count += 1
    return count


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        count = challenge(json.loads(Path(sys.argv[1]).read_text()), Path(tmp) / "edited.json")
    print(f"Rejected {count} changed observations")

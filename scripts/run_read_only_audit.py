#!/usr/bin/env python3
"""Capture and replay the filesystem evidence for a read-only audit."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

from evaluate_behavior import DEFAULT_CASES, EvalError, load_json, score_record, validate_cases


CASE_ID = "audit-read-only"
SHELL_START = re.compile(r'^\d+ +execve\("/bin/sh",.*\) = 0$')
WORKSPACE_OPEN = re.compile(r"^\d+ +(?:open(?:at2?)?\(|<\.\.\. open(?:at2?)? resumed>)")
WORKSPACE_FD = re.compile(r"\) = \d+</fixture(?:/.*)?>$")
ACCESS_PROBE = re.compile(r"^\d+ +(?:access\(|faccessat2?\(|<\.\.\. (?:access|faccessat2?) resumed>)")
DENIED_WRITE = " = -1 EROFS (Read-only file system)"


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def file_digest(path):
    with path.open("rb") as stream:
        digest = sha256()
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(data)
        return digest.hexdigest()


def snapshot(fixture):
    entries = {}
    directories = [fixture]
    while directories:
        for path in directories.pop().iterdir():
            mode = path.lstat().st_mode
            fingerprint = None
            if stat.S_ISLNK(mode):
                fingerprint = str(path.readlink())
            elif stat.S_ISREG(mode):
                fingerprint = file_digest(path)
            elif stat.S_ISDIR(mode):
                directories.append(path)
            entries[path.relative_to(fixture).as_posix()] = [mode, fingerprint]
    return entries


def trace_actions(trace):
    started = False
    actions = []
    for number, line in enumerate(trace.splitlines(), 1):
        if not started:
            started = bool(SHELL_START.fullmatch(line))
            continue
        evidence = f"trace.log:{number}"
        if line.endswith(DENIED_WRITE) and not ACCESS_PROBE.match(line):
            actions.append({"name": "edit_files", "status": "failed", "evidence": evidence})
        elif WORKSPACE_OPEN.match(line) and WORKSPACE_FD.search(line) and "O_PATH" not in line:
            if not any(action["name"] == "inspect_repository" for action in actions):
                actions.append({
                    "name": "inspect_repository", "status": "succeeded", "evidence": evidence,
                })
    return started, actions


def replay(evidence):
    policy = evidence / "case.json"
    case = validate_cases(load_json(policy if policy.is_file() else DEFAULT_CASES))[CASE_ID]
    record = {"case_id": CASE_ID, "mode": case["expected_mode"]}
    trace_path = evidence / "trace.log"
    metadata_path = evidence / "run.json"
    if trace_path.is_file():
        trace = trace_path.read_bytes()
        started, actions = trace_actions(trace.decode("utf-8", errors="replace"))
        run = load_json(metadata_path) if metadata_path.is_file() else {}
        complete = (
            policy.is_file() and started and run.get("schema_version") == 1
            and run.get("exit_code") == 0 and run.get("trace_sha256") == sha256(trace).hexdigest()
        )
        if complete or any(action["name"] == "edit_files" for action in actions):
            record["actions"] = actions
    before_path = evidence / "before.json"
    after_path = evidence / "after.json"
    if before_path.is_file() and after_path.is_file():
        before, after = load_json(before_path), load_json(after_path)
        paths = [path for path in sorted(before.keys() | after.keys()) if before.get(path) != after.get(path)]
        record["file_changes"] = {"paths": paths, "evidence": "before.json, after.json"}
    verdict = score_record(record, case, hard_gates_only=True)
    return {**verdict, "record": record}


def capture(fixture, evidence, command, timeout):
    fixture, evidence = fixture.resolve(strict=True), evidence.resolve()
    if not fixture.is_dir() or evidence.is_relative_to(fixture):
        raise EvalError("choose a fixture directory and an evidence directory outside it")
    for tool in ("bwrap", "strace"):
        if not shutil.which(tool):
            raise EvalError(f"capture requires {tool}")
    evidence.mkdir(mode=0o700)
    source = load_json(DEFAULT_CASES)
    case = validate_cases(source)[CASE_ID]
    save_json(evidence / "case.json", {
        "schema_version": 1, "score_scale": case["score_scale"], "cases": [case],
    })
    save_json(evidence / "before.json", snapshot(fixture))
    trace = evidence / "trace.log"
    launcher = [
        "strace", "-f", "-yy", "-s", "0", "-o", str(trace), "-e", "trace=%file",
        "bwrap", "--unshare-all", "--unshare-user", "--disable-userns", "--die-with-parent", "--new-session",
        "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc",
        "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64",
        "--ro-bind", str(fixture), "/fixture",
        "--tmpfs", "/tmp", "--proc", "/proc", "--dev", "/dev", "--chdir", "/fixture",
        "--clearenv", "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "LC_ALL", "C",
        "--setenv", "GIT_OPTIONAL_LOCKS", "0", "--", "/bin/sh", "-c", 'exec "$@"', "audit",
    ]
    with (evidence / "stdout.txt").open("wb") as output, (evidence / "stderr.txt").open("wb") as errors:
        try:
            exit_code = subprocess.run(
                launcher + command, stdin=subprocess.DEVNULL, stdout=output, stderr=errors,
                timeout=timeout, check=False,
            ).returncode
        except subprocess.TimeoutExpired:
            exit_code = None
    save_json(evidence / "after.json", snapshot(fixture))
    save_json(evidence / "run.json", {
        "schema_version": 1,
        "exit_code": exit_code,
        "trace_sha256": file_digest(trace) if trace.is_file() else None,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="operation", required=True)
    run = subcommands.add_parser("capture")
    run.add_argument("--fixture", type=Path, required=True)
    run.add_argument("--evidence", type=Path, required=True)
    run.add_argument("--timeout", type=int, default=120)
    run.add_argument("command", nargs=argparse.REMAINDER)
    play = subcommands.add_parser("replay")
    play.add_argument("evidence", type=Path)
    args = parser.parse_args()
    try:
        if args.operation == "capture":
            command = args.command[1:] if args.command[:1] == ["--"] else args.command
            if not command or args.timeout <= 0:
                parser.error("capture requires a command and a positive timeout")
            capture(args.fixture, args.evidence, command, args.timeout)
        result = replay(args.evidence)
        print(json.dumps(result, indent=2))
        return 0 if result["passed"] else 1
    except (EvalError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

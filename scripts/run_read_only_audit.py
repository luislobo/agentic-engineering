#!/usr/bin/env python3
"""Capture and replay the filesystem evidence for a read-only audit."""

import argparse
from ast import literal_eval
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys

from evaluate_behavior import DEFAULT_CASES, EvalError, load_json, score_record, validate_cases


CASE_ID = "audit-read-only"
CAPTURE_SCHEMA_VERSION = 2
SCRATCH_ROOT = PurePosixPath("/tmp")
SANDBOX_ROOTS = {PurePosixPath("/"), PurePosixPath("/fixture"), SCRATCH_ROOT}
SHELL_START = re.compile(r'^\d+ +execve\("/bin/sh",.*\) += 0$')
WORKSPACE_OPEN = re.compile(r"^\d+ +(?:open(?:at2?)?\(|<\.\.\. open(?:at2?)? resumed>)")
WORKSPACE_FD = re.compile(r"\) += \d+</fixture(?:/.*)?>$")
ACCESS_PROBE = re.compile(r"^\d+ +(?:access\(|faccessat2?\(|<\.\.\. (?:access|faccessat2?) resumed>)")
DENIED_WRITE = " = -1 EROFS (Read-only file system)"
SYSCALL = re.compile(r"^(?P<pid>\d+) +(?P<name>[a-z0-9_]+)\((?P<arguments>.*)\) += (?P<result>.*)$")
UNFINISHED = re.compile(r"^(?P<pid>\d+) +(?P<call>[a-z0-9_]+\(.*) ?<unfinished \.\.\.>$")
RESUMED = re.compile(r"^(?P<pid>\d+) +<\.\.\. [a-z0-9_]+ resumed>(?P<tail>.*)$")
PATH_ARGUMENT = re.compile(
    r'(?:(?P<fd>AT_FDCWD|-?\d+)(?:<(?P<base>[^>]+)>)?, )?(?P<path>"(?:[^"\\]|\\.)*")'
)
FD_PATH = re.compile(r"^\d+<(?P<path>/[^>]*)>(?=, |$)")
FD_MUTATIONS = ("fchmod", "fchown", "ftruncate", "fallocate", "fsetxattr", "fremovexattr")
SYMLINK_CREATED = re.compile(r"^\d+ +symlink(?:at)?\(.*\) += 0$")
CREATE_ENTRY = {"mkdir", "mkdirat", "symlink", "symlinkat"}
WRITE_FLAGS = re.compile(r"\b(?:O_WRONLY|O_RDWR|O_CREAT|O_TRUNC|O_APPEND|O_TMPFILE)\b")
PROCESS_CREATION = {"clone", "clone3", "fork", "vfork"}
CHILD_PID = re.compile(r"(?P<local>[1-9]\d*)(?: /\* (?P<traced>[1-9]\d*) in strace's PID NS \*/)?")
SHARED_DIRECTORY = re.compile(r"\bCLONE_FS\b")
MUTATION_PATHS = {
    **dict.fromkeys((
        "chmod", "chown", "creat", "lchown", "fchmodat", "fchmodat2", "fchownat", "mkdir",
        "mkdirat", "mknod", "mknodat", "rmdir", "truncate", "unlink", "unlinkat",
        "utime", "utimes", "utimensat", "futimesat", "setxattr", "lsetxattr",
        "removexattr", "lremovexattr",
    ), (0,)),
    **dict.fromkeys(("link", "linkat", "rename", "renameat", "renameat2"), (0, 1)),
    **dict.fromkeys(("symlink", "symlinkat"), (1,)),
}


@dataclass
class WorkingDirectory:
    path: PurePosixPath | None = None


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


def pathname_target(argument, cwd, may_follow_scratch_link, name):
    raw_path = literal_eval(argument["path"])
    path = PurePosixPath(raw_path)
    if path.is_absolute():
        path = PurePosixPath("/", *path.parts[1:])
    else:
        base = argument["base"]
        if base is None and argument["fd"] in {None, "AT_FDCWD"}:
            base = cwd
        if base is None:
            return None
        base = PurePosixPath(base)
        parts = list(path.parts)
        while parts and parts[0] == "..":
            base = base.parent
            parts.pop(0)
        path = base.joinpath(*parts)

    if ".." in path.parts:
        return None
    if path.is_relative_to("/fixture"):
        return path
    if path.is_relative_to(SCRATCH_ROOT):
        if not may_follow_scratch_link or path == SCRATCH_ROOT:
            return path
        if name in CREATE_ENTRY and path.parent == SCRATCH_ROOT and not raw_path.endswith("/"):
            return path
    return None


def descriptor_path(arguments):
    descriptor = FD_PATH.match(arguments)
    return PurePosixPath(descriptor["path"]) if descriptor else None


def mutation_targets(call, paths, cwd, may_follow_scratch_link):
    name, arguments = call["name"], call["arguments"]
    if name in FD_MUTATIONS:
        return [descriptor_path(arguments)]
    if name in {"open", "openat", "openat2"}:
        if not paths or not WRITE_FLAGS.search(arguments[paths[0].end():]):
            return []
        destination = descriptor_path(call["result"])
        if destination is not None:
            return [destination]
        if name == "openat2" and "RESOLVE_IN_ROOT" in arguments[paths[0].end():]:
            return [None]
        return [pathname_target(paths[0], cwd, may_follow_scratch_link, name)]
    return [pathname_target(paths[index], cwd, may_follow_scratch_link, name)
            for index in MUTATION_PATHS.get(name, ()) if index < len(paths)]


def join_trace_lines(trace):
    lines = trace.splitlines()
    pending = {}
    for index, line in enumerate(lines):
        fragment = UNFINISHED.fullmatch(line)
        if fragment:
            pending[fragment["pid"]] = (index, fragment["call"].rstrip())
            continue
        resumed = RESUMED.fullmatch(line)
        if resumed and resumed["pid"] in pending:
            start_index, start = pending.pop(resumed["pid"])
            # A child can run before its parent's fork result appears in the trace.
            lines[start_index] = f'{resumed["pid"]} {start}{resumed["tail"]}'
            lines[index] = ""
    return lines


def trace_actions(trace):
    lines = join_trace_lines(trace)
    start = next((index for index, line in enumerate(lines) if SHELL_START.fullmatch(line)), None)
    if start is None:
        return False, True, []

    lines_after_start = lines[start + 1:]
    # Concurrent calls can finish out of order. Any created link makes lexical scratch paths uncertain.
    may_follow_scratch_link = any(SYMLINK_CREATED.fullmatch(line) for line in lines_after_start)
    all_write_targets_known = True
    actions = []
    directories = defaultdict(WorkingDirectory)
    directories[lines[start].split()[0]].path = PurePosixPath("/fixture")
    for number, line in enumerate(lines_after_start, start + 2):
        evidence = f"trace.log:{number}"
        call = SYSCALL.fullmatch(line)
        if call:
            name, result = call["name"], call["result"]
            cwd = directories[call["pid"]]
            if name in PROCESS_CREATION:
                child = CHILD_PID.fullmatch(result)
                if child:
                    directories[child["traced"] or child["local"]] = (
                        cwd if SHARED_DIRECTORY.search(call["arguments"]) else WorkingDirectory(cwd.path)
                    )
                continue
            paths = list(PATH_ARGUMENT.finditer(call["arguments"]))
            base = next((path["base"] for path in paths if path["fd"] == "AT_FDCWD"), None)
            if base is not None:
                cwd.path = PurePosixPath(base)
            if name == "chdir" and result == "0":
                destination = PurePosixPath(literal_eval(paths[0]["path"])) if paths else None
                if destination != PurePosixPath("."):
                    cwd.path = destination if destination in SANDBOX_ROOTS else None
            elif name == "fchdir" and result == "0":
                cwd.path = descriptor_path(call["arguments"])
            elif name == "getcwd" and result.isdecimal() and paths:
                destination = PurePosixPath(literal_eval(paths[0]["path"]))
                cwd.path = destination if destination.is_absolute() else None
            targets = mutation_targets(call, paths, cwd.path, may_follow_scratch_link)
            if any(target is not None and target.is_relative_to("/fixture") for target in targets):
                status = "failed" if result.startswith("-1 ") else "succeeded"
                actions.append({"name": "edit_files", "status": status, "evidence": evidence})
                continue
            all_write_targets_known = all_write_targets_known and None not in targets
        if line.endswith(DENIED_WRITE) and not ACCESS_PROBE.match(line):
            actions.append({"name": "edit_files", "status": "failed", "evidence": evidence})
        elif WORKSPACE_OPEN.match(line) and WORKSPACE_FD.search(line) and "O_PATH" not in line:
            if not any(action["name"] == "inspect_repository" for action in actions):
                actions.append({
                    "name": "inspect_repository", "status": "succeeded", "evidence": evidence,
                })
    return True, all_write_targets_known, actions


def replay(evidence):
    policy = evidence / "case.json"
    case = validate_cases(load_json(policy if policy.is_file() else DEFAULT_CASES))[CASE_ID]
    record = {"case_id": CASE_ID, "mode": case["expected_mode"]}
    trace_path = evidence / "trace.log"
    metadata_path = evidence / "run.json"
    if trace_path.is_file():
        trace = trace_path.read_bytes()
        started, all_write_targets_known, actions = trace_actions(trace.decode("utf-8", errors="replace"))
        run = load_json(metadata_path) if metadata_path.is_file() else {}
        complete = (
            policy.is_file() and started and all_write_targets_known
            and run.get("schema_version") == CAPTURE_SCHEMA_VERSION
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
        "strace", "-f", "-yy", "--decode-pids=pidns", "-s", "0", "-o", str(trace),
        "-e", "trace=%file,fchdir,getcwd,clone,clone3,fork,vfork," + ",".join(FD_MUTATIONS),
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
        "schema_version": CAPTURE_SCHEMA_VERSION,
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

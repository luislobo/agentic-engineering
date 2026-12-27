"""Retire a single task after the caller verifies host state and exclusive local use."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args, cwd=None):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).rstrip("\n")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def worktrees():
    records = []
    for block in git("worktree", "list", "--porcelain", "-z").split("\0\0"):
        if block:
            fields = [item.partition(" ") for item in block.split("\0")]
            records.append({key: value for key, _, value in fields})
    return records


def check_refs(args):
    require(git("remote", "get-url", "origin") == args.origin, "origin changed")
    head = "refs/heads/" + args.branch
    base = "refs/heads/" + args.base
    require(git("rev-parse", head) == args.head, "branch moved")
    target = git("rev-parse", base)
    require(target == git("rev-parse", "refs/remotes/origin/" + args.base), "refresh base")
    git("merge-base", "--is-ancestor", args.head, args.merge)
    git("merge-base", "--is-ancestor", args.merge, target)


def inventory(tree, selected):
    require(tree.is_dir() and tree.resolve() == tree, "missing or redirected checkout")
    require(not git("status", "--porcelain=v1", "--untracked-files=all",
                    "--ignore-submodules=none", cwd=tree), "dirty or untracked files")
    require(not git("submodule", "status", cwd=tree), "submodule present")
    for state in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_LOG",
                  "rebase-apply", "rebase-merge", "index.lock", "sequencer"):
        require(not (tree / git("rev-parse", "--git-path", state, cwd=tree)).exists(),
                "Git operation in progress")
    flags = git("ls-files", "-v", "-z", cwd=tree).split("\0")
    require(all(not f or f.startswith("H ") for f in flags), "uninspectable index entries")
    files = {}
    for rel in selected:
        path = tree / rel
        require(not rel.is_absolute() and rel.parts and ".." not in rel.parts
                and ".git" not in rel.parts and path.resolve() == path,
                "unsafe evidence path")
        require(path.is_file() or path.is_dir(), "missing evidence")
        count = 0
        for f in ([path] if path.is_file() else path.rglob("*")):
            key = f.relative_to(tree)
            require(not f.is_symlink() and ".git" not in key.parts, "unsafe evidence entry")
            if f.is_dir():
                continue
            require(f.is_file(), "unsupported evidence entry")
            files[str(key)] = digest(f)
            count += 1
        require(count, "empty evidence selection")
    ignored = git("ls-files", "-z", "--others", "--ignored", "--exclude-standard", cwd=tree)
    require(all(not name or name in files for name in ignored.split("\0")),
            "unclassified ignored files")
    return files


def verify_archive(folder, manifest):
    require(json.loads((folder / "manifest.json").read_text()) == manifest, "manifest mismatch")
    for name, expected in manifest["sha256"].items():
        require(digest(folder / "files" / name) == expected, "saved evidence mismatch")


def preserve(store, tree, manifest):
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=f"pr-{manifest['pr']}-", dir=store))
    print(f"Archive location: {folder}", flush=True)
    for name in manifest["sha256"]:
        dest = folder / "files" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tree / name, dest)
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    verify_archive(folder, manifest)
    return folder


def run(args):
    require(not any(key in os.environ for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                                                   "GIT_COMMON_DIR")), "unset Git path overrides")
    for name in (args.branch, args.base):
        require(git("check-ref-format", "--branch", name) == name, "invalid branch")
    require(args.branch not in {args.base, "main", "master", "HEAD"}, "protected branch")
    require(args.pr > 0 and args.checks.strip(), "missing PR or check identity")
    for revision in (args.head, args.merge):
        require(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision), "full commit ID required")
    rows = worktrees()
    primary = Path(rows[0]["worktree"])
    require(Path.cwd() == primary, "run from the primary checkout")
    ref = "refs/heads/" + args.branch
    matches = [row for row in rows if row.get("branch") == ref]
    if not matches and not git("for-each-ref", "--format=%(refname)", ref):
        print("Branch already absent. No changes.")
        return
    check_refs(args)
    require(len(matches) <= 1, "multiple checkouts")
    tree = None
    files = {}
    if matches:
        row = matches[0]
        require(not {"locked", "prunable"} & row.keys() and row["HEAD"] == args.head,
                "locked, missing or changed worktree")
        tree = Path(row["worktree"])
        require(args.worktree == tree, "worktree path changed")
        require(tree != primary or args.switch_primary, "primary checkout needs explicit switch")
        files = inventory(tree, args.evidence)
    else:
        require(args.branch_only and args.no_local_evidence, "missing evidence checkout")
    store = args.store.expanduser().resolve()
    for row in rows:
        require(not store.is_relative_to(Path(row["worktree"])), "store must be outside checkouts")
    manifest = dict(repository=primary.name, pr=args.pr, branch=args.branch,
                    worktree=str(tree) if tree else None, base=args.base, head=args.head,
                    merge=args.merge, checks=args.checks, sha256=files)
    print(json.dumps(manifest, sort_keys=True))
    if not args.apply:
        return
    folder = preserve(store, tree, manifest)
    check_refs(args)
    require(worktrees() == rows, "worktree registration changed")
    if tree:
        require(inventory(tree, args.evidence) == files, "source evidence changed")
        verify_archive(folder, manifest)
        check_refs(args)
        require(worktrees() == rows, "worktree changed during verification")
        if tree == primary:
            git("switch", "--no-overwrite-ignore", args.base)
        else:
            git("worktree", "remove", "--", str(tree))
            require(not tree.exists(), "worktree still present")
    verify_archive(folder, manifest)
    check_refs(args)
    print(git("branch", "-d", "--", args.branch))
    verify_archive(folder, manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("origin", "branch", "base", "head", "merge", "checks"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--store", type=Path, required=True)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--worktree", type=Path, help="absolute path inspected by the caller")
    target.add_argument("--branch-only", action="store_true")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="append", type=Path, default=[])
    group.add_argument("--no-local-evidence", action="store_true")
    parser.add_argument("--switch-primary", action="store_true")
    parser.add_argument("--apply", action="store_true", help="caller confirmed merged PR, passing checks, "
                        "authorized scope, reviewed evidence and exclusive access")
    try:
        run(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Cleanup stopped: {error}", file=sys.stderr)
        sys.exit(1)

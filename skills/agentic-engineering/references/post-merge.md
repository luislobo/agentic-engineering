# After a confirmed merge

Finish each authorized delivery in the same session. If another actor merges during
delivery, use the same procedure once the host confirms it. A status or readiness
request stays read-only. With standing authority for local cleanup, proceed without
another prompt. Otherwise report the proposed actions and the missing authority.
Keep repository-specific retention and worktree policies in force.

## Verify task delivery

Use this check for every task that changes files, including local-only work.
Compare with the starting inventory and coordinate ownership with other agents.
Include the primary checkout and worktrees used for planning, review and evidence.

1. **Files.** Run `git status --short --untracked-files=all` and inspect both
   `git diff` and `git diff --cached`. Check relevant ignored outputs separately.
   Account for task notes, handoffs and edits made after the last commit.
2. **Commits.** Check each task tip, including detached HEADs, against its
   intended destination. For
   authorized remote delivery, refresh the specific ref and inspect
   `git log --oneline <destination>..<task-tip>`. Check branches without upstreams
   too. For squash or rebase, compare the approved changes with the actual landed
   result. A clean checkout or a merged PR alone cannot establish delivery.
3. **Resolve gaps.** Put known records in the original change before review.
   Use the project's agreed location for later evidence and verify it there.
   A private backup protects data but does not publish it. For local-only work,
   confirm the requested local output and report its location. If ownership,
   authority or verification is missing, preserve the work and report the hold.
   Never stage, stash, revert or publish unrelated changes to make status clean.

Run both checks before invoking a helper that archives and retires a checkout
in one step. Record each task tip and destination before retirement. Repeat both
checks after any further task write, including a late report in a retained
checkout. Recheck retained checkouts before finishing.

## Establish the facts

1. Capture the task's exact repository, PR, base, head branch, full head ID and
   worktree during delivery. Before merge, ensure the host or merge command will
   leave local files in place. Never couple local deletion to the merge command.
2. Require the host's **merged** state, matching repository and head, full resulting
   commit and passing required checks for that commit. Record their run IDs. If
   checks are pending, wait. On failure or uncertainty, keep recovery material.
   Exclude forks, protected or shared branches, open dependencies and unrelated work.
3. Refresh the exact remote base. Fast-forward the local base only when safe.
   Require both the reviewed tip and the merge commit in its history. Hold squash
   or rebase results without that ancestry for manual reconciliation.
4. Work from the retained primary checkout. Confirm task ownership and exclusive
   use through the last deletion. Check registered worktrees, processes and working
   directories, other sessions, leases, mounts, containers, nested repositories and
   rollback dependencies. Defer if busy or visibility is incomplete. Use the native
   lifecycle for managed worktrees. Never force, unlock, sweep or prune unrelated refs.

## Preserve evidence before removing anything

Inventory tracked, staged, untracked and ignored paths including collapsed directories.
Identify reports, receipts, proofs, traces, logs and required external CI artifacts.
Keep originals until the copies are verified. Use approved private storage outside all
checkouts. Exclude credentials and unrelated user data. Copy required external artifacts
there separately and verify their checksums. Record the host, project, PR, revision,
run, source and retained paths. Local hashes establish integrity, not origin.

For a plain Git checkout use the installed helper from the primary root. Set SKILL
to the installed Agentic Engineering directory. Substitute verified values and use a
repository-specific STORE. Supply the exact credential-free origin URL. Example preview
for a task with two reviewed evidence directories follows.

~~~sh
python3 -B "$SKILL/scripts/post_merge.py" \
  --origin "$ORIGIN" --pr "$PR" --branch "$BRANCH" --base "$BASE" \
  --head "$HEAD_SHA" --merge "$MERGE_SHA" --checks "$RUN_ID" \
  --worktree "$ABSOLUTE_TASK_PATH" --store "$STORE" --evidence build/evidence --evidence evals/results
~~~

Repeat `--evidence` only for actual files or directories relative to the task checkout.
Use `--no-local-evidence` only after confirming there is nothing local to retain.
That mode still saves a manifest. Hold unknown ignored data. Dispose of proven
task-owned caches using the repository's normal procedure only after retaining any
evidence they contain. Preserve unpublished changes and avoid staging files for cleanup.

## Finish automatically

Review the preview, then repeat the same command with `--apply` once the checks above
hold. For a task occupying the primary checkout, include `--switch-primary` on both
runs only when switching that clean, idle checkout is authorized. It stays on disk.
For a branch with no checkout, verify prior retention and use
`--branch-only` instead of `--worktree`, together with `--no-local-evidence`.

The helper trusts the caller for host state, CI, permissions, storage durability and
exclusive use. It checks local Git facts, saves a unique archive with a SHA-256 manifest,
compares it with the originals, rechecks the worktree, removes only the matching
linked checkout and uses safe local branch deletion. It never pushes or deletes a remote
branch. Git operations and file copies are separate. If interrupted, inspect the
remaining files, manifest and refs before retrying. A partial directory is not proof
of a complete archive. Retain the last verified copy and report any blocked step.

Verify the retained archive, base revision, branch list and worktree inventory.
Report the archive path, removed resources, observed space change and any holds with
their release conditions. A merge can succeed while local cleanup remains pending.

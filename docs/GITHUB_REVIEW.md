# GitHub review without a Copilot dependency

GitHub Copilot is optional. The review lifecycle selects the authenticated capability available
for the repository; it does not require every project to buy or enable the same coding agent.

## Review method

Start with the repository policy. When it calls for an independent read-only subagent,
provide the exact base and head, acceptance criteria and test scope. Record the verdict
and repeat after substantive changes. Do not send a hosted review request or wait on
a timer. Report an unavailable reviewer. An existing automated comment is feedback to
inspect and cannot replace the independent review or a required approval.

## Capability order for GitHub evidence

1. Use the configured connection to inspect existing GitHub records.
2. Use an authenticated local checkout plus `gh` or GraphQL when the connected integration cannot
   expose required read-only evidence such as unresolved thread state or Actions logs.
3. Rely on repository-required human approvals, branch protection, and CI for gates that no coding
   agent owns.
4. Report **Unknown** when required checks, approvals, conflicts, or thread state remain unavailable
   or stale. Never infer a green result from missing evidence.

## Codex on GitHub.com

Prerequisites:

- Codex Cloud is set up for the repository.
- Code Review is enabled in Codex settings.
- The requester has permission to comment on the pull request.

To request a review, add this exact pull-request comment:

```text
@codex review
```

For a one-off focus, append the scope to the same comment, for example:

```text
@codex review for failure handling in the database migration
```

Codex reads the pull-request diff and applicable `AGENTS.md` review rules, then posts a standard
GitHub review. Automatic Codex reviews may be enabled in repository settings instead. Agent review
is additional evidence; it does not replace tests, deterministic CI, branch protection, or required
human approval.

## Claude by Anthropic

Claude has two GitHub integrations with different behavior:

- **Managed Claude Code Review:** available for Team and Enterprise organizations after an owner
  enables Code Review and installs the Claude GitHub App. A top-level `@claude review` comment
  requests one review. `@claude review always` also subscribes the PR to a fresh review on each
  subsequent push. Managed Code Review usage is billed separately.
- **Claude Code GitHub Action:** install the Claude GitHub App and configure
  `anthropics/claude-code-action`. In interactive mode, with comment events configured and no
  `prompt` input, its default trigger is `@claude`; for example,
  `@claude review this PR for correctness and regressions`. In automation mode, it runs the
  workflow's configured `prompt` on the selected GitHub event and does not wait for a mention. It
  can authenticate with an Anthropic API key or an eligible Claude subscription token. A workflow
  can invoke the `code-review` plugin automatically on PR events.

For local review without a GitHub integration, Claude Code supports `/code-review <PR-number>`;
`--comment` posts findings when the authenticated session has permission. Local review is not an
independent GitHub check unless its findings are posted or captured by CI.

## Google Antigravity

Antigravity has no universal GitHub mention equivalent to `@codex review` or `@claude review`.
Use one of these documented patterns:

- run the installed review skill interactively in Antigravity CLI against the branch or PR;
- build a GitHub Action with the Antigravity SDK that reviews PRs automatically and posts its
  report as a PR comment;
- configure that Action with a repository-defined on-demand comment such as `/review`.

`/review` is only an example custom trigger. Document the chosen trigger in the repository and do
not claim that it is built into Antigravity. Keep the SDK agent deny-by-default and do not expose a
writable GitHub credential to its process.

## GitHub Actions security

These controls apply to Claude, Antigravity, and other agent-backed review Actions. GitHub Actions
`permissions` are scoped to a workflow or job, not an individual step. For strongest isolation,
run the read-only review in one job, pass its report as an artifact, and post it from a separate job
with `pull-requests: write`. A simpler single-job workflow must rely on the agent's tool policy and
avoid passing the job token to the agent process before a separate posting action consumes the
report.

Treat pull-request code, metadata, artifacts, and model output as untrusted data. Prefer the
`pull_request` event for untrusted changes. Never combine `pull_request_target` or another
privileged trigger with checking out and executing the pull request's code. A privileged posting
job may read and post a report, but it must not execute artifact contents. Do not expose that
job's GitHub token or unrelated secrets to the review job; give the review process only the minimum
provider credential it requires. Fork pull requests may not receive provider secrets under
`pull_request`; skip them or require a trusted approval instead of switching to a privileged
trigger that executes the fork's code.

## Review findings in check output

For the current PR head, inspect the provider check's details and annotations as well as inline
threads. Claude Code Review can report findings that GitHub rejected as inline comments in check
details. It can also carry an older result forward when the diff is unchanged. Confirm which
revision the evidence applies to and whether the provider explicitly carried it forward. See the
[Claude Code Review check output documentation](https://code.claude.com/docs/en/code-review-pull-requests#check-run-output).

## Other agents

Use the active agent's documented GitHub app, review request, or comment trigger. Do not invent a
mention or translate `@codex review` to another provider by analogy. If the integration cannot be
verified as installed and configured, use the local authenticated fallback and state the gap.

## Local authenticated fallback

Use the smallest read-only commands needed for evidence, for example:

```bash
gh pr view <number> --repo <owner/repo>
gh pr checks <number> --repo <owner/repo>
gh pr diff <number> --repo <owner/repo>
```

Use GitHub GraphQL when unresolved review-thread state is required and the connected integration or
CLI command does not expose it. Do not claim complete comment or check coverage unless it was
actually retrieved. Local tools inspect and report evidence; they do not create an independent
agent review.

## Authorization boundaries

- `pr-readiness` is read-only. It may inspect an existing Codex or other agent review, but it does
  not post `@codex review`, request reviewers, rerun checks, edit, reply, resolve, or merge.
- `pr-feedback-closure` may request a fresh connected-agent review only when the user authorized
  that review action, repository policy selects hosted review and the integration is configured.
- Editing, pushing, replying, resolving, changing PR metadata, and rerunning checks each require
  authorization appropriate to the request.
- Merge always requires a separate explicit request, even after a Ready verdict.

## Repository setup

Keep review guidance provider-neutral in `AGENTS.md`: describe consequential behavior to protect,
the unsafe outcome, and the safe path. Leave formatting, lint, and other deterministic checks in CI.
Provider-specific setup belongs in integration documentation or repository settings, not in the
portable skill workflow.

Official integration details:

- [Review GitHub pull requests with Codex](https://learn.chatgpt.com/docs/third-party/github)
- [Claude Code Review](https://code.claude.com/docs/en/code-review)
- [Claude Code GitHub Actions](https://code.claude.com/docs/en/github-actions)
- [Antigravity CLI and SDK code review](https://codelabs.developers.google.com/agy-cli-sdk-code-review)
- [Securely using `pull_request_target`](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)

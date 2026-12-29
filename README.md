# Agentic Engineering

A portable plugin and skill pack for reliable daily AI coding and nontrivial software delivery while keeping permissions, consequential decisions, evidence, and final acceptance under human ownership.

Created and maintained by [Luis Lobo](https://github.com/luislobo).

This public repository distributes the skills under the [MIT License](LICENSE). See
[Credits and attribution](#credits-and-attribution) for the original work, adapted material,
and upstream sources.

## What it contains

| Skill | Purpose |
| --- | --- |
| `agentic-engineering` | Risk-scaled system design and delivery: outcomes, invariants, alternatives, differential analysis, keeper implementation, adversarial validation, rollout, and handoff |
| `formal-verification` | Model a transition, challenge the specification, prove a property and map it to a regression |
| `implementation-quality` | A complementary implementation lens covering TDD, SOLID, clean code, object responsibilities, code smells, patterns, testing, and local architecture |
| `reliable-ai-coding` | A daily AI-coding operating loop for precise task contracts, targeted context, bounded tools, objective verification, and efficient context reuse |
| `pr-readiness` | A strictly read-only pull-request readiness report |
| `pr-feedback-closure` | Approval-gated feedback triage, minimum-effective repairs, evidence-backed replies, verified resolution, and readiness reporting |

## Why this is a plugin

Each workflow is a self-contained Agent Skill. The plugin is the distribution layer: it installs the related skills as one versioned package and adds only the metadata each host requires.

No custom MCP server is bundled. GitHub work uses the host’s connected GitHub integration first, then a local `gh`/GraphQL fallback only when a required capability is missing. That keeps authentication and authorization in the host instead of hiding them in this package. A GitHub Copilot subscription is not required for the core skills or PR lifecycle.

## Install

Install from the public GitHub repository. Authorize the selected host for the repositories
and pull requests it will work on.

### Codex

```bash
codex plugin marketplace add luislobo/agentic-engineering
codex plugin add agentic-engineering@luislobo-agentic-engineering
```

Start a new session after installation, then invoke a skill such as:

```text
Use $agentic-engineering to design and build this distributed system.
```

For an everyday feature, bug, refactor, or prompt-improvement task:

```text
Use $reliable-ai-coding to define the task contract, work within bounded permissions,
and return objective verification evidence.
```

Use one primary skill per task. `reliable-ai-coding` is the default for ordinary code changes;
`agentic-engineering` replaces it for consequential architecture or high-risk work.
Use `formal-verification` for modeling and `implementation-quality` for implementation scrutiny. PR readiness and feedback closure remain
separate read-only and mutating workflows. See [skill selection and prompt recipes](docs/SKILL_RECIPES.md).

### Claude Code

```bash
claude plugin marketplace add luislobo/agentic-engineering
claude plugin install agentic-engineering@luislobo-agentic-engineering
```

Claude plugin skills are namespaced, for example:

```text
/agentic-engineering:agentic-engineering
```

### GitHub Copilot CLI

Copilot CLI is an optional supported host, not a dependency. Install this package there only when
the project has Copilot access:

```bash
copilot plugin install luislobo/agentic-engineering
```

Confirm installation with `copilot plugin list` and inspect loaded skills with `/skills list`.

### GitHub.com review integrations

Follow the repository's review policy first. For subagent review, run an independent
read-only reviewer on the exact base and head alongside verification. Do not post a
bot trigger or wait for a timer. Required checks and approvals still apply.

The following options apply only when the repository uses hosted review and the
review request is authorized.

- **Codex:** connect the repository to Codex Cloud, enable Code Review, then comment
  `@codex review` on the pull request. Codex reads applicable `AGENTS.md` review rules and posts a
  standard GitHub review.
- **Claude managed Code Review:** after an owner enables it, comment `@claude review` for one
  review or `@claude review always` to review subsequent pushes. A Claude GitHub Action in
  interactive mode responds to `@claude <request>`; automation mode can run its review plugin on
  configured PR events without waiting for a mention.
- **Google Antigravity:** there is no universal GitHub mention. Use an Antigravity SDK GitHub
  Action that runs automatically or define and document a repository-specific trigger such as
  `/review`.
- **Another coding agent:** use that agent's documented GitHub review trigger or app workflow.
  Do not assume that its mention syntax matches Codex.
- **No connected review agent:** inspect the pull request with an authenticated local checkout and
  `gh`/GraphQL where needed. Treat repository-required human approvals, branch protection, and CI
  as the authority. Missing required evidence produces **Unknown**.

Agent review is additional evidence; it does not replace tests, CI, branch protection, or required
human approvals. Readiness remains read-only, feedback changes require explicit authorization, and
merge requires a separate request. See [GitHub review without a Copilot dependency](docs/GITHUB_REVIEW.md).

### Google Antigravity 2

Antigravity consumes the open Agent Skills format rather than the Codex, Claude, or Copilot plugin manifests:

```bash
npx skills add luislobo/agentic-engineering --agent=antigravity
```

For a workspace-only installation, run the command from that project. Antigravity’s workspace discovery location is `.agents/skills/`.

## Operating model

The integrated 25/50/25 model is about ownership, not a literal time or code quota:

1. **Human-shaped intent:** a responsible person states or approves the outcome, constraints, non-goals, taste, and unacceptable failures.
2. **Agent-amplified execution:** agents research, compare, implement, test, challenge, and document consequential choices.
3. **Human-accepted result:** a responsible person inspects load-bearing paths and evidence, accepts residual risk, and decides whether to release.

### From intent to delivery

| Stage | What the reviewer should be able to inspect |
| --- | --- |
| 1. Define | An owner's outcome, decision boundary and unacceptable loss |
| 2. Specify | A legitimate example and its nearest forbidden neighbor |
| 3. Model | State, events, identity, guards, effects and progress assumptions |
| 4. Challenge | A bounded TLC run, the bad transition and the weakened rule that hides it |
| 5. Prove | A checked Lean theorem, dependencies and a broken-rule control |
| 6. Connect | One rule ID carried through a contract, matrix and entry point |
| 7. Implement | A red regression followed by the smallest compatible repair |
| 8. Verify | Replayed traces, negative controls and tests on the final revision |
| 9. Authenticate | Evidence origin and limits, with independent authentication where required |
| 10. Review and deliver | Review on the same head, acceptance, monitoring and rollback |

[Work through one crossing](https://github.com/luislobo/intersection-verification)
or inspect the [executable order test](evals/verification/workflow/README.md#what-the-order-test-means).
The guide defines the order of decisions. Iterate when a counterexample changes a premise.

Keep the verification sources for a behavior change in the **same PR**. Include applicable Conformance contracts and cases, regression tests, TLA+ specifications and Lean 4 proofs. If existing coverage suffices, identify the cases and explain why. Rerun on the final head after review fixes. [Review the same-PR checklist](docs/FORMAL_VERIFICATION.md#what-belongs-in-the-same-pr).

For shared CI evidence, the optional [provenance pilot](docs/PROVENANCE.md)
binds a post-merge evidence manifest to its GitHub Actions producer. Local
verification and the v1 receipt format remain unchanged.

The [formal verification guide](docs/FORMAL_VERIFICATION.md) uses a lost-reply retry to show what TLC, Lean 4, and a runtime test each check.

The planning and rollout templates draw on Addy Osmani’s task breakdown guidance and Josh
Bleecher Snyder’s staged migration practice.
[Planning and Task Breakdown](https://github.com/addyosmani/agent-skills/blob/main/skills/planning-and-task-breakdown/SKILL.md),
[Have an Agent Babysit Your Migrations](https://blog.exe.dev/autopilot-migrations)

### Before reporting completion

Check task files and commits across the primary and linked checkouts, including
late changes to task records. Verify the agreed destination, keep unrelated
edits intact and identify any local work still awaiting delivery.

### After a merge

During an authorized delivery, Agentic Engineering follows the
[post-merge procedure](skills/agentic-engineering/references/post-merge.md).
The agent confirms the merged revision and checks before saving evidence and
retiring the task's local branch and linked checkout. It reports anything it
cannot safely retire. This runs in the delivery session. Out-of-session merges
need a later authorized cleanup pass. No background watcher or Git hook is installed.

## Safety boundaries

- A status request is read-only.
- Review feedback is classified before any repair.
- Mutating PR work pauses for disposition approval.
- Production changes require explicit authorization immediately before action.
- A merge always requires a separate explicit request.
- Missing evidence produces **Unknown**, not an optimistic readiness claim.

## Repository structure

```text
skills/                    canonical, self-contained Agent Skills
.codex-plugin/plugin.json  Codex package metadata
.agents/plugins/           Codex repository marketplace
.claude-plugin/            Claude manifest and marketplace
plugin.json                GitHub Copilot CLI manifest
docs/                      compatibility contract and decisions
scripts/                   distribution validation
tests/                     safety and structure checks
AGENTS.md                  canonical repository-development instructions
CLAUDE.md                  Claude Code import of AGENTS.md
.github/copilot-instructions.md  generated Copilot repository instructions
```

See [the compatibility contract](docs/COMPATIBILITY.md), [the design decisions](docs/DECISIONS.md), and [the full notices](NOTICE.md).

## Quality controls

Run:

```bash
python3 scripts/validate_distribution.py
python3 -m unittest discover -s tests -v
python3 scripts/evaluate_behavior.py
```

[Run the Agentic Engineering Conformance checks](evals/verification/workflow/README.md)
to replay the scorer and scaffold scenarios, verify the models and exercise deliberate faults.

CI repeats these checks and validates every skill plus the Codex and Claude package contracts. The validator rejects:

- broken or escaping local links;
- non-portable canonical frontmatter;
- duplicated or mismatched skill names;
- unsupported OpenAI metadata;
- drift between manifests;
- unsafe PR trigger language;
- platform-specific assumptions in canonical workflows;
- missing credits or required package files.
- drift between generated self-contained references;
- missing MIT and third-party license notices;
- context-free implementation absolutes and main-skill context-budget regressions;
- malformed or incomplete behavioral eval definitions.

Structural checks prove that the package is internally consistent. They do not prove that the
workflow changes agent behavior. See [the behavioral evaluation protocol](docs/EVALUATION.md) for
fresh-session baseline/treatment trials, hard authorization gates, blind rubric scoring, and
token/tool/time measurement.

## License

Luis Lobo's original work is available under the [MIT License](LICENSE). Adapted MIT material and
methodological inspirations are documented in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md),
[NOTICE.md](NOTICE.md), and the skill-level attribution references.

## Credits and attribution

- **Luis Lobo** created and maintains the skill pack. His original work includes the PR review
  lifecycle, the risk-scaled workflow, and the formal verification guide and retry example.
  [Project author](https://github.com/luislobo)
- **Josh Bleecher Snyder** inspired the system design workflow and its use of independent
  implementations to expose gaps in a specification.
  [Claude Is Not a Compiler](https://blog.exe.dev/claude-is-not-a-compiler/),
  [Differential Spec Analysis](https://commaok.xyz/ai/differential-spec/)
- **Ramziddin** created Solid Skills. The `implementation-quality` skill adapts its guidance on
  testing, clean code, SOLID, and design patterns through Luis Lobo’s fork.
  [Solid Skills](https://github.com/ramziddin/solid-skills),
  [pinned revision of the fork](https://github.com/luislobo/solid-skills/commit/8c223a0ca0551f575ea1cd820cefbb15164be516)
- **Peter Yang** inspired the 25/50/25 ownership model and the practice of detecting weak spots
  before making targeted edits. The software guidance adapts those ideas from his writing skill.
  [25/50/25 essay](https://creatoreconomy.so/p/use-my-no-ai-slop-skill-to-remove-20-ai-slop-patterns),
  [pinned No AI Slop source](https://github.com/petergyang/no-ai-slop/tree/61c21c351da4dcb40946a11fead978f2078a2c65)
- **DeepLearning.AI and Anthropic** provided the course that informed the prompting, context
  caching, and tool-use guidance in `reliable-ai-coding`. Colt Steele taught the course and
  Andrew Ng introduced it.
  [Building Toward Computer Use with Anthropic](https://www.deeplearning.ai/courses/building-toward-computer-use-with-anthropic)
- **The TLA+ and Lean teams** provide the tools used in the verification examples. Leslie
  Lamport created TLA+. TLC checks the state model, and Lean 4 checks the accompanying proof.
  [TLA+](https://lamport.azurewebsites.net/tla/tla.html), [TLC](https://github.com/tlaplus/tlaplus),
  [Lean 4 by Leonardo de Moura and Sebastian Ullrich](https://lean-lang.org/papers/lean4.pdf)

The notices record source revisions, adaptation boundaries, and preserved third-party licenses.
[NOTICE.md](NOTICE.md), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

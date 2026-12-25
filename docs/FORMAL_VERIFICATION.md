# Why Agentic Engineering uses TLA+ and Lean 4

A worker commits a job, loses the reply, and retries. The timeout tells the worker that it never saw a reply. The durable job record tells it whether the effect already happened. A retry design that treats the timeout as proof of failure can apply the effect twice.

Agentic Engineering makes that conversation concrete before implementation. **TLC shows a sequence that breaks the design. Lean 4 checks an argument that the corrected rules preserve the guarantee. An integration test checks whether the running system follows those rules.** Each gives a reviewer a different way to find a mistake.

## One job, two attempts, one durable effect

Suppose a worker uses one stable job ID for every attempt. The receiver commits the effect and its receipt in one atomic transaction. After a lost reply, the worker retries with the same ID. The receiver can use the receipt to return the result of the original attempt. For an external effect, the equivalent assumption is that the recipient durably deduplicates by that ID.

The **invariant** is a condition that must hold in every reachable state. Here it is `effects ≤ 1` for the job. Eventual completion is a separate **liveness** property. This model allows a worker to keep losing replies forever.

| Event | Worker phase | Durable receipt | Effects with deduplication | Effects with blind retry |
| --- | --- | --- | --- | --- |
| Start | Ready | Absent | 0 | 0 |
| Commit the first attempt | Reply pending | Present | 1 | 1 |
| Lose the reply | Ready | Present | 1 | 1 |
| Retry the same job ID | Reply pending | Present | 1 | **2** |

### TLA+ makes possible event sequences explicit

TLA+ describes a system as states and allowed transitions. In this model, `Init` defines the starting state and `Next` lists the steps the worker and receiver can take. At a pending reply, TLC can explore both `LoseReply` and `ReceiveReply`. TLC checks `AtMostOnce` across the reachable states of the configured finite model. If a state violates the invariant, TLC can print the preceding steps. The table above includes the trace from the broken configuration. [TLA+ overview](https://lamport.org/tla/high-level-view.html) · [TLC model checker](https://docs.tlapl.us/using%3Atlc%3Astart)

The example models one job and one worker. The correct model needs effect counts of zero and one. The broken configuration allows the count to reach two, which is enough to show the violation. Repeated retries in the correct model revisit the same states. [Retry model](formal-verification/retry/Retry.tla)

### Challenge what the invariant observes

Predict the retry outcome before reading the proof. A lost reply permits another
attempt, yet the caller must receive the original result and exactly one effect
must survive. Model two attempts. A deliberately broken receiver applies the effect
twice. If the rule counts only unique job IDs in the receipt table, an overwrite
can hide that second effect. Keep a separate count at the effect boundary.
Use this thought experiment when choosing a mutation and state which checks
you actually executed. The [modeling guide](../skills/formal-verification/references/modeling.md)
uses delayed messages to illustrate the same distinction.

### Lean 4 checks why the invariant holds

The Lean example defines `Step` for allowed transitions and `Reachable` for states reached by any finite sequence of those transitions. It proves a stronger invariant that ties the receipt to the effect count. An absent receipt means zero effects. A present receipt means exactly one.

The proof checks the initial state and shows that each allowed step preserves the stronger invariant. Induction then covers every finite modeled execution, with no bound on how many replies can be lost. The theorem `at_most_once` follows because either valid count is at most one. Changing the retry rule to increment the count leaves Lean with an unprovable case. Lean's kernel checks the proof, and `#print axioms` exposes what the theorem relies on. [Retry proof](formal-verification/retry/Retry.lean) · [Lean proof validation](https://lean-lang.org/doc/reference/latest/ValidatingProofs/)

### A runtime test checks the model against the implementation

Use the counterexample as a test scenario. Let the real receiver commit, drop the reply after commit, restart the worker, and submit the same job ID. Check the durable record for exactly one effect and verify that the worker receives the original result. This scenario checks the real persistence and retry path. The example supplies the model and proof. The runtime test belongs in the service that implements the job.

Review the assumptions alongside the artifacts. If the code records the receipt in a separate write, a crash between the two writes introduces a state absent from the model. A passing model check and a valid theorem still describe their own definitions. Where an implementation adds concurrency, multiple job IDs, or a new failure path, update the affected model and runtime tests to cover it.

## How to use the gate in code review

Under the `agentic-engineering` skill, every implementation change needs a state machine for the affected behavior, a bounded TLC check, a checked Lean 4 property, and mapped behavior tests. Scope the artifacts to the change. A refactor can reuse existing verification sources when they cover the affected boundary. Ordinary coding work defaults to `reliable-ai-coding`. [Agentic Engineering workflow](../skills/agentic-engineering/SKILL.md#3-specify-behavior-before-structure) · [Skill selection](SKILL_RECIPES.md)

Agree on the invariant and assumptions with the person accountable for the change. An agent can write the first draft, run the tools, and turn the counterexample into a test. Review whether the model admits the failures you care about and whether the theorem states the intended promise. A **negative control** deliberately breaks a consequential rule and must fail for the expected reason. For a bug fix, make the behavior test fail on the unchanged implementation too.

Before handoff, compare the final implementation with the state machine and rerun the checks. Record the revision, commands, tool versions, bounds, assumptions, results, and failing trace. A reviewer can then reproduce the evidence and see where the claim ends.

The cost is writing and maintaining two formal descriptions and keeping them aligned with the code. State spaces can grow when you add workers and messages. Proofs can change when you revise a rule. Start with the smallest boundary that contains the feared failure. Bring one concrete trace and its regression test to the team so colleagues can judge what the process caught.

AWS engineers reported DynamoDB replication and group-membership bugs that required traces of up to 35 steps. The Cedar team reported four policy validator bugs found while writing proofs and 21 additional bugs found through differential and property-based testing. These are examples of design checks and implementation tests finding different defects. [AWS formal methods paper](https://lamport.azurewebsites.net/tla/formal-methods-amazon.pdf) · [Cedar paper](https://arxiv.org/abs/2407.01688)

## What belongs in the same PR

Suppose the retry rule now distinguishes a duplicate request from a second request with a different payload. A check that only repeats the original payload cannot establish the new rule.

- **Before the fix**, add the failing regression and define the expected outcome for both requests. Include the affected Conformance contract, matrix, cases, adapters and checker sources with the code. Update the state machine, TLA+ specification and Lean 4 proof where the transition or invariant changes.
- **For reuse**, identify the rule, cases and assumptions that still hold. For example, a change to logging might leave both the retry key and the state transitions unchanged. Explain that in the PR and rerun the checks. The [Conformance guide](../skills/agentic-engineering/references/conformance.md) covers manual inspection and Git-based selection.
- **Before handoff**, inspect the whole diff and rerun the affected checks on the final revision, including after a review fix. Link results to the commit and keep generated output in CI artifacts.
- **At review**, known missing or stale required coverage blocks readiness even with green unrelated checks. If you cannot inspect the evidence and know of no blocker, report Unknown. Only an explicit owner decision can defer coverage within repository policy. Document the scope, rationale, risk and follow-up. Required CI still applies.

## Run the retry example

From the repository root, use Java, a TLA+ tools JAR, and Lean 4 on your `PATH`. Set `TLA2TOOLS_JAR` to the absolute path of the JAR. The results below were checked with TLA+ tools 1.7.4 (TLC 2.19) and Lean 4.19.0. [TLA+ tools releases](https://github.com/tlaplus/tlaplus/releases) · [Lean installation](https://lean-lang.org/install/)

Run the same check as GitHub Actions from the repository root.

~~~sh
python3 scripts/check_retry_verification.py
~~~

CI downloads the pinned TLC and Lean releases and checks their SHA-256 hashes before use. The runner prints the counterexample and failed proof case in the job log. The [CI gate model](formal-verification/ci/README.md) explains how the runner distinguishes an expected rejection from a tool error.

To run the individual checks from the root, use the following commands.

```sh
cd docs/formal-verification/retry
retry_tmp=$(mktemp -d)
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -metadir "$retry_tmp/tlc-fixed" -config Retry.cfg Retry.tla
lean Retry.lean
```

TLC completes with four distinct reachable states. Lean accepts `at_most_once` and lists the standard axioms `propext` and `Quot.sound`.

Run each negative control separately. Both commands should exit with an error.

```sh
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -metadir "$retry_tmp/tlc-broken" -config RetryBroken.cfg Retry.tla
```

```sh
sed '/| retry (n : Nat)/s/true, n⟩$/true, n + 1⟩/' Retry.lean > "$retry_tmp/RetryBroken.lean"
lean "$retry_tmp/RetryBroken.lean"
```

TLC reports `Invariant AtMostOnce is violated` at the fourth state. Lean reports an unsolved goal in the `retry` case of `step_preserves_receipt`.

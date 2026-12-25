---
name: formal-verification
description: Model state transitions, challenge safety and progress specifications with TLC, check Lean 4 properties and map counterexamples to implementation observations. Use for formal modeling, specification review or a proof requested by a delivery workflow. Leave PR operations and ordinary code changes to their owning workflow.
---

# Formal verification

Start with what a caller can observe, including one success and one closely related failure. Ask who supplies each fact. If the controller loses its record of a vehicle, an independent observer can still see the vehicle.

Use the [modeling guide](references/modeling.md) from the earliest uncertain step. When invoked from a delivery task, respect its required checks, authorization, existing conventions and proof boundaries. In a read-only assessment inspect existing evidence and identify gaps. Keep experiments in authorized scratch space.

Return the claim, paired examples, model assumptions, bounds, counterexample, theorem, runtime mapping and unverified boundary. Identify any missing tool or inconclusive check. A standalone modeling request ends at the requested artifact. It does not authorize an implementation change.

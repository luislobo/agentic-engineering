# Optional origin check for shared CI evidence

A reviewer can replay an unsigned Conformance receipt against local inputs.
For a decision that also depends on who supplied it, verify a signed
manifest. Most local development needs only the existing verification commands.

## Producer

The [quality workflow](../.github/workflows/quality.yml) leaves the pilot off
unless the repository variable `PROVENANCE_PILOT` equals `true`. Enabling
it is a separate deployment decision. Only a push to the original repository's
main branch can reach the signer. Direct pushes count. No PR signing occurs.

The signer depends on validation, the audit sandbox and formal verification.
It receives the artifact by ID and verifies its attempt-specific name and run.
It has no source checkout. Embedded code inventories and hashes five files
without executing them. Only this job has OIDC and attestation write permissions.
The [attestation action](https://github.com/actions/attest) binds the manifest
bytes to the workflow. The normal artifact remains available independently.

The `authenticated-COMMIT-RUN-ATTEMPT` export contains the manifest and
bundle alongside `revision.txt`, `plan.json`, `tools.json`, `verify.json`
and `report.json`. A push has no PR base, so this profile cannot attest PR
impact. Retention is 14 days. The pilot is advisory. A missing or failed
export leaves origin unverified even when ordinary CI passed. Disable the
variable to stop future transfers.

## Independent review

Use a clean checkout of the expected commit. Keep the stationary, unpacked
export outside the checkout. Provision the verifier from a reviewed revision
and the approved Conformance runner pinned in the workflow. Pin GitHub CLI
2.108.0 for its [verified JSON format](https://cli.github.com/manual/gh_attestation_verify).
Choose the expected source commit, workflow file SHA-256, run and attempt
independently of the export. Compute the workflow digest from a separately
reviewed copy of the workflow and refresh it only after review.

~~~sh
python3 -I "$TRUSTED_VERIFIER" "$EXPORT" \
  --revision "$EXPECTED_SHA" --run "$RUN_ID" --attempt "$ATTEMPT" \
  --workflow-sha256 "$APPROVED_WORKFLOW_SHA256"
~~~

For an offline review also pass `--trusted-root "$TRUSTED_ROOT"` from a
separately maintained trust store. A stale offline root cannot report later
trust changes. Do not load tools or trust settings from the evidence directory.

The [verifier](../scripts/verify_provenance.py) requires the approved workflow,
source, GitHub-hosted identity and exact run. It checks file hashes, asserts
that the receipt records full strict verification and runs strict report
replay. The saved summary cannot determine acceptance. Missing metadata,
unavailable verification or a replay failure leaves the export unacceptable.

## Limits and rollout test

A producer could supply fabricated but internally consistent observations.
This pilot authenticates bytes and checks consistency. It does not establish
adapter honesty, protected execution, a proof of implementation equivalence
or human acceptance. The Origin model and theorem check the abstract
acceptance condition. Unit tests execute the embedded manifest code and use
a substitute for certificate verification. They cannot establish hosted
interoperability.

Before requiring this pilot, verify a real eligible export online and offline.
Require rejection of another run, attempt, workflow, altered file and
semantically incorrect receipt. Check the failed diagnostic in each case.
A protected executor and an independent rerun are separate follow-up work.

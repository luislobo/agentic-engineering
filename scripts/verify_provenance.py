"""Check a post-merge pilot export against independently chosen policy and inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


WORKFLOW = ".github/workflows/quality.yml"
REPO = "luislobo/agentic-engineering"
FILES = {"verify.json", "report.json", "plan.json", "tools.json", "revision.txt"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def output(*command):
    return subprocess.check_output(command, text=True, timeout=90)


def authenticate(root, revision, trusted_root=None):
    args = ["gh", "attestation", "verify", str(root / "manifest.json"), "--repo", REPO,
            "--bundle", str(root / "bundle.json"), "--signer-workflow", f"{REPO}/{WORKFLOW}",
            "--signer-digest", revision, "--source-digest", revision, "--source-ref", "refs/heads/main",
            "--deny-self-hosted-runners", "--predicate-type", "https://slsa.dev/provenance/v1",
            "--format", "json"]
    if trusted_root:
        args.extend(["--custom-trusted-root", str(trusted_root)])
    result, = json.loads(output(*args))
    return result["verificationResult"]["signature"]["certificate"]


def replay(path):
    result = json.loads(output("conformance", "report", str(path), "--rule", "agentic.engineering",
                               "--strict-details", "--json"))
    row, = result["contracts"]
    require(row["action"] == "verify" and row["id"] == "agentic.engineering", "wrong replay scope")


def verify(root, revision, run, attempt, trusted_root=None):
    items = list(root.iterdir())
    require({p.name for p in items} == FILES | {"bundle.json", "manifest.json"} and
            all(p.is_file() and not p.is_symlink() for p in items), "wrong evidence inventory")
    cert = authenticate(root, revision, trusted_root)
    manifest = json.loads((root / "manifest.json").read_bytes())
    expected = dict(schema="agentic-evidence/v1", repository_id="1309562096", revision=revision,
                    run_id=run, attempt=attempt, workflow=WORKFLOW, producer="formal-retry",
                    impact="not-applicable-on-push", rule="agentic.engineering",
                    conformance="6e7011f6f3be50c9f9ae0f90220505ee0cac597b")
    require(set(manifest) == set(expected) | {"artifact", "files"} and
            all(manifest[k] == v for k, v in expected.items()) and
            re.fullmatch("[1-9][0-9]*", manifest["artifact"]), "unexpected run context")
    identity = dict(issuer="https://token.actions.githubusercontent.com", buildTrigger="push",
                    sourceRepositoryIdentifier=expected["repository_id"], runnerEnvironment="github-hosted",
                    runInvocationURI=f"https://github.com/{REPO}/actions/runs/{run}/attempts/{attempt}")
    require(all(cert.get(k) == v for k, v in identity.items()), "unexpected signing identity")
    require({name: sha256((root / name).read_bytes()).hexdigest() for name in FILES} == manifest["files"],
            "evidence digest mismatch")
    require((root / "revision.txt").read_bytes() == (revision + "\n").encode(), "revision mismatch")
    receipt = root / "verify.json"
    row, = json.loads(receipt.read_bytes())["results"]
    require(row["id"] == "agentic.engineering" and row["action"] == "verify" and
            row["requirements"]["strict_details"] is True, "expected full strict verification")
    replay(receipt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for flag in ("revision", "run", "attempt", "workflow-sha256"):
        parser.add_argument("--" + flag, required=True)
    parser.add_argument("--trusted-root", type=Path)
    args = parser.parse_args()
    try:
        require(re.fullmatch("[0-9a-f]{40}", args.revision) and
                all(re.fullmatch("[1-9][0-9]*", field) for field in (args.run, args.attempt)),
                "supply the full commit and positive run and attempt numbers")
        require(output("git", "rev-parse", "HEAD").strip() == args.revision and
                not output("git", "status", "--porcelain"), "expected a clean checkout of the requested commit")
        require(sha256(Path(WORKFLOW).read_bytes()).hexdigest() == args.workflow_sha256,
                "unapproved workflow contents")
        require(output("gh", "--version").startswith("gh version 2.108.0 "), "expected GitHub CLI 2.108.0")
        verify(args.directory.resolve(), args.revision, args.run, args.attempt, args.trusted_root)
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))
    print("Authenticated evidence and replayed the strict receipt. Execution was not repeated.")


if __name__ == "__main__":
    main()

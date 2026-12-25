#!/usr/bin/env python3
"""Synchronize intentionally duplicated, self-contained skill references."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REFERENCE_PAIRS = (
    ("formal-verification/references/modeling.md", "agentic-engineering/references/modeling.md"),
    ("pr-feedback-closure/references/lifecycle.md", "agentic-engineering/references/pr-feedback-closure.md"),
    ("pr-readiness/references/merge-readiness.md", "pr-feedback-closure/references/merge-readiness.md"),
    ("pr-readiness/references/merge-readiness.md", "agentic-engineering/references/merge-readiness.md"),
)
SKILLS = ROOT / "skills"

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    for source, destination in REFERENCE_PAIRS:
        expected = (SKILLS / source).read_bytes()
        generated = SKILLS / destination
        if args.check:
            if not generated.is_file() or generated.read_bytes() != expected:
                print(f"FAIL: {destination} drift; run scripts/sync_shared_references.py", file=sys.stderr)
                return 1
        else:
            generated.write_bytes(expected)
            print(f"updated {generated.relative_to(ROOT)}")
    if args.check:
        print("PASS: shared skill references are synchronized")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

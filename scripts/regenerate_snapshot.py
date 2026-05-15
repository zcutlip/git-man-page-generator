#!/usr/bin/env python3
"""Regenerate the golden snapshot file."""

import os
import sys

os.environ["PYTHONPATH"] = os.path.join(os.path.dirname(__file__), "..", "src")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from git_man_gen.cli import build_page  # noqa: E402

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT_DIR = os.path.join(PROJECT_ROOT, "tests", "snapshots")
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

result = build_page("hello", "merge", "branch", None, False, 1)
with open(os.path.join(SNAPSHOT_DIR, "seed_hello.md"), "w") as f:
    f.write(result[0])

print("Snapshot regenerated.")

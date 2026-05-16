#!/usr/bin/env python3
import json
import sys
from pathlib import Path

try:
    grammar_path = (
        Path(__file__).parent.parent / "src" / "git_man_gen" / "data" / "grammar.json"
    )
    with open(grammar_path) as f:
        json.load(f)
    print("grammar.json is valid JSON")
    sys.exit(0)
except json.JSONDecodeError as e:
    print(f"Invalid JSON: {e}", file=sys.stderr)
    sys.exit(1)

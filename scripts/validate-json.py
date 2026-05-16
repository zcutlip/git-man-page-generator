#!/usr/bin/env python3
import json
import sys

try:
    with open("grammar.json") as f:
        json.load(f)
    print("grammar.json is valid JSON")
    sys.exit(0)
except json.JSONDecodeError as e:
    print(f"Invalid JSON: {e}", file=sys.stderr)
    sys.exit(1)

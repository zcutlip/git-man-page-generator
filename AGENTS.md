# Agent Instructions

## Running Tests

Always use the wrapper script — never `pytest` directly:

```bash
scripts/pytest [args...]
```

Examples:
```bash
scripts/pytest                    # run all tests
scripts/pytest tests/test_cli.py -v
scripts/pytest -q
scripts/pytest -k "test_render"
```

The wrapper sets `PYTHONPATH=src` automatically.

## Running the CLI

Always use the wrapper script:

```bash
scripts/git-man-gen [args...]
```

Examples:
```bash
scripts/git-man-gen                          # one page, random seed
scripts/git-man-gen --seed hello             # deterministic
scripts/git-man-gen --seed hello --brief     # one-liner
scripts/git-man-gen --command git-merge-branch
scripts/git-man-gen --count 5 -o pages/
scripts/git-man-gen -o -                     # stdout
```

The wrapper sets `PYTHONPATH=src` automatically.

## Project Structure

```
src/git_man_gen/
├── __init__.py
├── __main__.py          # python -m git_man_gen
├── engine.py            # Baba engine port
├── transforms.py        # Conjugation, plural, etc.
├── grammar.py           # Loads grammar.json, creates Parser
├── formatter.py         # Markdown output
└── cli.py               # argparse entrypoint + main()

tests/
├── test_engine.py
├── test_transforms.py
├── test_grammar.py
├── test_formatter.py
├── test_cli.py
└── snapshots/
    └── seed_hello.md    # Golden snapshot
```

## Key Design

- **Zero external dependencies** — stdlib only
- **TDD** — all code changes should be backed by tests
- **Grammar data** lives in `grammar.json` (extracted once from legacy JS repo)
- **Seed is always printed to stderr** so users can reproduce output they like

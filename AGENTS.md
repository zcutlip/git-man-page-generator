# Agent Instructions

## Test-Driven Development

**TDD is the prime directive.** Every feature or bug fix starts with one or more failing tests. Write the test first, watch it fail, then write the minimum code to make it pass.

When a bug is discovered, there are actually two failures:
1. No test caught the bug
2. The bug itself

Always fix both: write a test that would have caught it, then fix the bug.

## Git Commits

**Never commit without explicit permission.** Always ask before running `git commit`.
**Always delegate to the @commit agent** for all git commit operations.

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
├── cli.py               # argparse entrypoint + main()
└── data/
    ├── __init__.py
    └── grammar.json     # Extracted from legacy JS repo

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
- **Grammar data** lives in `data/grammar.json` (extracted once from legacy JS repo, accessed via `importlib.resources`)
- **Seed is always printed to stderr** so users can reproduce output they like

## Non-Obvious Details

### Grammar produces Markdown directly

`grammar.json` uses Markdown syntax (backticks, asterisks), not HTML. There is no `html_to_text()` function — the grammar renders Markdown natively. If you see `<code>` or `<i>` in grammar output, that's a bug.

### Brief mode output format

`--brief` outputs a single line: `git-{verb}-{noun} - {Description}` with the first letter capitalized. Example:

```
git-authorize-index - Shakes the unstaged stashes inside any rev-listed stashes...
```

### Default output behavior

- `count=1` with no `-o` → stdout
- `count>1` with no `-o` → writes `page_1.md` through `page_N.md` to cwd
- `-o -` → always stdout
- `-o DIR` → always writes files to DIR

### Snapshot regeneration

After changing output format, regenerate the golden snapshot:

```bash
scripts/regenerate_snapshot.py
```

### Pre-commit hooks

- ruff format and flake8 sometimes conflict on line length. The pre-commit config ignores E501 (`--extend-ignore=E501,E203`), but running `flake8` directly will show those errors. Trust the pre-commit hooks, not raw flake8.
- If ruff format modifies files during commit, re-stage and commit again.

### Grammar registry pattern

`Grammar("common")` registers the grammar globally by name. `git_manual.require("common")` looks it up by name and merges its transforms. You don't need to keep a variable reference after creation:

```python
Grammar("common").add_transforms(TRANSFORMS)  # registers globally
git_manual = Grammar("git-manual", ...)
git_manual.require("common")  # looks up "common" by name
```

### Transform scoping

Transforms are resolved in three levels (first match wins):
1. Exact path (e.g., `verb.tense.past`)
2. `__common__` namespace (e.g., `__common__.uppercase-first`)
3. Grammar parent namespace (e.g., `verb.uppercase-first`)

### Command description requires variables

`command-action` and `command-description` templates reference `$command-verb` and `$command-noun` variables. You must call `parser.set_variable("$command-verb", verb)` and `parser.set_variable("$command-noun", noun)` before rendering these paths, or the parser will raise an error.

### Parser creates a fresh grammar each time

`create_parser()` in `grammar.py` rebuilds and re-registers the entire grammar registry on every call. It's fine to reuse a parser instance, but don't assume grammar state persists across `create_parser()` calls — the old registry is destroyed and replaced.

### --command parsing handles compound nouns

The `--command` flag expects `git-verb-noun` format. It splits on `-`: the first part after `git` is the verb, everything else joined back with `-` is the noun. So `git-check-out-index` → verb=`check`, noun=`out-index`.

### past-participle reuses past tense rules

There is no separate conjugation table for past participles. The `past-participle` transform maps to `PAST_RULES` (same as `past`). Adding exceptions to `PAST_RULES` affects both transforms.

# git-man-page-generator

Generate fake (but realistic-looking) git man pages from a grammar. A clean-room Python port of [git-man-page-generator-legacy](https://github.com/Lokaltog/git-man-page-generator-legacy).

## Example Output

```
GIT-PIN-BRANCH(1)                 Git Manual                 GIT-PIN-BRANCH(1)

NAME
       git-pin-branch - executes a few non-performed downstream heads over a
       few sent trees, and the same set of stashes would be pulled in an
       automatic head.

SYNOPSIS
       git-pin-branch

DESCRIPTION
       `git-learn-tree` `--shoot-fund-archive` will perform a staged
       `git-dress-pack` before doing anything else, because it is a small
       chance that a bisected failure could prevent staged fscking of a few
       named changes.

OPTIONS
       --understand-path
           parse the origins of some histories that are failed

       --distribute-ref
           use base to remote `archives/subtrees/` to a noted submodule

GIT
       Part of the git(1) suite

Git 0.1.0                     2026-05-15                     GIT-PIN-BRANCH(1)
```

## Examples

See the `examples/` directory for sample output:

- [`git-dry-history.md`](examples/git-dry-history.md)
- [`git-endure-branch.md`](examples/git-endure-branch.md)
- [`git-snatch-tag.md`](examples/git-snatch-tag.md)

## Installation

```bash
pipx install git+https://codeberg.org/zcutlip/git-man-page-generator
```

For development:

```bash
pip install -e .
```

## Usage

Generate a single page to stdout (random seed):

```bash
git-man-gen
```

Generate with a deterministic seed:

```bash
git-man-gen --seed hello
```

Generate multiple pages to a directory:

```bash
git-man-gen --count 5 -o pages/
```

Generate brief one-liner descriptions:

```bash
git-man-gen --brief --count 10
```

Generate pages for a specific command name:

```bash
git-man-gen --command git-merge-branch
```

## CLI Reference

| Flag | Description |
|------|-------------|
| `--seed SEED` | Random seed for deterministic output |
| `--brief` | Output brief descriptions only |
| `--command CMD` | Command to generate pages for (e.g. `git-merge-branch`) |
| `--count N` | Number of pages to generate (default: 1) |
| `-o DIR, --output-dir DIR` | Output directory (use `-` for stdout) |
| `--name NAME` | Override the page name |

**Output behavior:**
- `count=1` with no `-o` → stdout
- `count>1` with no `-o` → writes `page_1.md` through `page_N.md` to cwd
- `-o -` → always stdout
- `-o DIR` → always writes files to DIR

The seed is always printed to stderr so you can reproduce output you like.

## Key Features

- **Zero external dependencies** — Python stdlib only
- **Deterministic** — seed any string, get reproducible output
- **Grammar-driven** — powered by a port of the Baba engine with ~500 verbs and git-specific grammar
- **TDD** — 150 tests, all passing

## Development

Run tests:

```bash
scripts/pytest
```

Run the CLI (with dev PYTHONPATH):

```bash
scripts/git-man-gen --seed hello
```

Pre-commit hooks are configured for linting and formatting:

```bash
pre-commit run --all-files
```

## Background

This is a clean-room Python port of [git-man-page-generator-legacy](https://github.com/Lokaltog/git-man-page-generator-legacy). The legacy project uses the [Baba](https://github.com/Lokaltog/baba) JS engine to generate garbage text inspired by the Dada Engine. The grammar was extracted from the legacy repo into `src/git_man_gen/data/grammar.json`, and the engine was ported to Python with zero external dependencies.

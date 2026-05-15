# PLAN: git-man-page-generator (Python)

## Overview

This is the implementation plan for a **clean-room Python port** of the
`baba-git-man-page-generator` legacy project. The goal is a CLI utility
that generates fake (but realistic-looking) git man pages, output as
Markdown, with no browser dependency.

The legacy JS project lives at this repo root and serves as the
**grammar data source only**. The Python project will be a separate
directory outside this repo.

## Key Design Decisions (from Q&A)

| Decision | Rationale |
|---|---|
| **Output: Markdown only** | User wants Markdown; no need for man/troff, plain text, or JSON formatters |
| **`--brief` flag** | One-line output: command name + short description |
| **Seed always printed to stderr** | User wants to repeat generations they like; even random seeds are echoed |
| **Seed = any string** | `--seed "hello"` or `--seed "some random phrase"` — hashed to int32 via SHA-256 |
| **`--command git-verb-noun`** | Force a specific command name; verb/noun are parsed from the hyphenated string |
| **`--count N`** writes separate files | `--count 5` → `page_1.md` through `page_5.md` in output directory |
| **Binary name: `git-man-gen`** | Installed via `pyproject.toml [project.scripts]` |
| **Zero external dependencies** | Stdlib only: `argparse`, `random`, `re`, `hashlib`, `json`, `pathlib` |
| **Grammar extracted once via Node.js script** | Output committed as `grammar.json`; extraction script is not part of the Python package |

## New Project Structure

```
git-man-page-generator/          Created outside the legacy repo
├── pyproject.toml
├── README.md
├── LICENSE.txt
├── grammar.json                 Extracted from legacy repo (committed)
├── scripts/
│   └── extract_grammar.js       One-time Node extraction script
├── src/git_man_gen/
│   ├── __init__.py
│   ├── __main__.py              # `python -m git_man_gen`
│   ├── engine.py                # Baba port — Parser + Grammar (~200 lines)
│   ├── transforms.py            # Conjugation, plural, a/an, etc. (~120 lines)
│   ├── grammar.py               # Loads grammar.json, registers with engine
│   ├── formatter.py             # Markdown output only (~80 lines)
│   └── cli.py                   # argparse entrypoint (~80 lines)
└── tests/
    ├── test_engine.py
    ├── test_transforms.py
    └── snapshots/
        └── seed_hello.md        # Golden output for deterministic seed
```

## Dependency Chain (Runtime)

```
grammar.json  ──(read by)──>  grammar.py  ──>  engine.py  ──>  cli.py
                       transforms.py ──^
                       formatter.py ──^
```

## CLI Usage

```bash
git-man-gen                              # one page, markdown, random seed
git-man-gen --brief                      # one-liner: command + description
git-man-gen --seed "hello"               # deterministic from seed string
git-man-gen --seed "hello" --brief       # deterministic brief
git-man-gen --command git-merge-base     # force specific command name
git-man-gen --count 5                    # 5 pages → page_1.md ... page_5.md
git-man-gen --count 5 -o pages/          # → pages/page_1.md ... pages/page_5.md
git-man-gen -o -                         # stdout (explicit, default)
```

Seed is always printed to stderr: `Seed: abc123`

## Markdown Output Format

### Normal mode (`git-man-gen`)
```markdown
# git-compute-branch(1)

## Name
git-compute-branch — suppress the remote branch ...

## Synopsis
`git-compute-branch` [--apply-branch | --eject-head] ...

## Description
git-compute-branch will apply the staged branch to ...

...paragraphs...

## Options
`--apply-branch`
: Decrease the file of the remote index that was previously reset.

...

## See Also
- git-achieve-pack(1)
- git-eat-head(1)
```

### Brief mode (`git-man-gen --brief`)
```
git-compute-branch — suppress the remote branch of the filtered upstream
```

## File-by-File Implementation

### Step 1: Grammar Extraction

**One-time script:** `scripts/extract_grammar.js`

Run from the legacy repo directory (requires submodules initialized). Extracts:
- Full grammar data from `Baba.Parser('git-manual').grammar.grammar` → `grammar.json`
- Transform skeleton (path names only, functions replaced with `"FUNC"`) → used as checklist for `transforms.py`

```javascript
// sketches/extract_grammar.js
var Baba = require('./app/assets/js/baba/src/baba.js');
require('./app/assets/js/baba/src/grammar/common.js')(Baba);
require('./app/assets/js/baba/src/grammar/git-manual.js')(Baba);

var parser = new Baba.Parser('git-manual');
var grammar = parser.grammar.grammar;

// Verify: no function values in grammar data (would break JSON)
function checkNoFunctions(obj, path) {
    if (typeof obj === 'function') throw new Error('Function at: ' + path);
    if (Array.isArray(obj)) obj.forEach(function(v,i) { checkNoFunctions(v, path+'['+i+']'); });
    else if (obj && typeof obj === 'object')
        Object.keys(obj).forEach(function(k) { checkNoFunctions(obj[k], path+'.'+k); });
}
checkNoFunctions(grammar, 'grammar');

process.stdout.write(JSON.stringify(grammar, null, 2));
```

Output: `grammar.json` (~25KB, committed to Python project).

### Step 2: `pyproject.toml`

```toml
[project]
name = "git-man-page-generator"
version = "0.1.0"
description = "Generate fake git man pages from a grammar"
requires-python = ">=3.9"
dependencies = []

[project.scripts]
git-man-gen = "git_man_gen.cli:main"
```

No dependencies. All stdlib.

### Step 3: `src/git_man_gen/engine.py`

**~200 lines.** Port of the JS Baba engine. Key classes:

```python
class GrammarRegistry:
    """Global singleton holding all named grammars."""
    # Dict: name -> {name, transforms, grammar, tags}

class Grammar:
    """Define a named grammar with transforms and rules."""
    def __init__(self, name, ref_tags=('{','}'), alt_tags=('[',']')): ...
    def add_transforms(self, transforms): ...    # deep merge
    def add_grammar(self, grammar): ...          # deep merge
    def require(self, name): ...                 # inherit from another grammar

class Parser:
    """Bound to one grammar. render() resolves paths to strings."""
    def __init__(self, grammar_name, variables=None): ...
    def render(self, path): ...          # walk dotted path, parse result
    def set_variable(self, key, value): ...
    def get_variable(self, key): ...

    # Private — recursive resolver chain
    def _parse_grammar(self, element):   # callable→invoke, list→choice, str→parse
    def _parse_string(self, s):          # regex replace {ref} and [alt] tags
    def _replace_ref(self, match):       # resolve one {ref|transform|...}
    def _replace_alt(self, match):       # resolve one [alt1|alt2|...]
    def _apply_transform(self, value, transform, parent):  # three-level scoping
```

**Core recursive loop:**
`render(path)` → `_parse_grammar(element)` → `_parse_string(s)` → `_replace_ref(m)` →
  resolve ref (variable/string/path) → `_parse_grammar(result)` → apply transforms →
  `_parse_string(result_again)` → return

**Transform scoping** (three levels, in order):
1. Grammar-specific transform path (e.g. `verb.tense.past`)
2. `__common__` global transforms (e.g. `__common__.prepend_an`)
3. Scoped to the grammar parent of the reference (e.g. if ref was `verb.git`, look in `verb`)

**Key regex differences** from JS:
- Pipe-splitting: `re.split(r'(?<!\\)\|', ...)` instead of JS `match(/(\\.|[^\|])+/g)`
- The engine uses `re.sub` with callbacks for ref/alt tag replacement
- Function arguments: parsed as JSON arrays (e.g. `transform(arg1, arg2)` → `json.loads('[arg1, arg2]')`)

**Variable assignment syntax**: `{ref->varname|transform}` — after resolving `ref` but before applying `transform`, store raw value in `_variables['varname']`.

### Step 4: `src/git_man_gen/transforms.py`

**~120 lines.** Hand-port of `common.js` + `constantify` from `git-manual.js`.

All transforms follow this pattern:
```python
def _replace_regexp(rules: list[tuple[str, str]], s: str) -> str:
    """Apply first matching regex rule."""
    for pattern, replacement in rules:
        if re.search(pattern, s):
            return re.sub(pattern, replacement, s)
    return s
```

**Transform registry** (matches the extracted skeleton):

| Transform | Behavior | Key Tests |
|---|---|---|
| `prepend_an(s)` | `"a "` vs `"an "` based on first letter | `"apple" → "an apple"`, `"dog" → "a dog"` |
| `uppercase_first(s)` | Capitalize first char | `"hello" → "Hello"` |
| `uppercase(s)` | `str.upper()` | |
| `lowercase(s)` | `str.lower()` | |
| `constantify(s)` | Uppercase + `_` for non-alnum | `"new_branch" → "NEW_BRANCH"` |
| `tense.past(s)` | Past tense conjugation | `"merge" → "merged"`, `"apply" → "applied"`, `"stop" → "stopped"`, `"send" → "sent"`, `"set" → "set"` (unchanged), `"checkout" → "checked out"` |
| `tense.present(s)` | 3rd-person singular | `"merge" → "merges"`, `"apply" → "applies"`, `"push" → "pushes"` |
| `tense.present_participle(s)` | -ing form | `"merge" → "merging"`, `"apply" → "applying"`, `"stop" → "stopping"` |
| `tense.past_participle(s)` | Same as past tense | Delegate to `tense.past` |
| `noun.plural(s)` | Pluralization | `"stash" → "stashes"`, `"branch" → "branches"`, `"apply" → "applies"` |

**Regex rules** (from `common.js`):
- Past: exceptions first (set, send, show, checkout), then `CVC` doubling, silent-e, y→ied, default -ed
- Present: s/sh/ch/x/z → -es, consonant+y → -ies, default -s
- Present participle: CVC doubling, silent-e → -ing, default -ing
- Plural: s/sh/ch/x/z → -es, consonant+y → -ies, f/fe → -ves, default -s

### Step 5: `src/git_man_gen/grammar.py`

**~40 lines.** Loads `grammar.json`, registers transforms, exposes `create_parser()`.

```python
from .engine import Grammar, Parser
from .transforms import TRANSFORMS
import json
from pathlib import Path

_GRAMMAR_PATH = Path(__file__).parent.parent.parent / 'grammar.json'

def load_grammar():
    """Load grammar from JSON, register transforms. Idempotent."""
    with open(_GRAMMAR_PATH) as f:
        grammar_data = json.load(f)
    
    grammar = Grammar('git-manual')
    common = Grammar('common')
    common.add_transforms(TRANSFORMS)
    grammar.require('common')
    grammar.add_grammar(grammar_data)
    return grammar

def create_parser():
    load_grammar()
    return Parser('git-manual')
```

### Step 6: `src/git_man_gen/formatter.py`

**~80 lines.** Single Markdown formatter — no abstraction layer needed.

```python
@dataclass
class ManPageParts:
    command_name: str              # "git-merge-index"
    command_action: str            # "suppress the remote branch ..."
    command_description: str       # "git-merge-index suppresses ..."
    options: list[tuple[str,str]]  # [(raw_flag, description), ...]
    paragraphs: list[str]
    see_also: list[str]

class MarkdownFormatter:
    @classmethod
    def format_page(cls, parts: ManPageParts) -> str: ...
    @classmethod
    def format_brief(cls, parts: ManPageParts) -> str: ...
```

HTML-to-Markdown conversion (handles the few inline `<code>` and `<i>` tags in grammar output):
- `<code>x</code>` → `` `x` ``
- `<i>x</i>` → `*x*`

### Step 7: `src/git_man_gen/cli.py`

**~80 lines.** argparse entrypoint. The `generate_page()` function:

1. Determines seed (user-provided → hash to int; auto → `random.randrange(2**32)`)
2. Calls `random.seed(seed_val)`
3. Renders `verb.common`, `noun.git` (or parses from `--command`)
4. Sets `command-verb`, `command-noun` variables on parser
5. Renders: `command-action`, `command-description`, `command-option-raw` (2-4 options), `option-description` (per option), `paragraph` (2-4), `command-name` (2-4 for see-also)
6. Returns `ManPageParts` + seed string

**Seed hashing:**
```python
def seed_from_string(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest(), 16) % (2**32)
```

**Seed display:** Always printed to stderr as hex: `Seed: 6b86b273`

### Step 8: Tests

```python
# tests/test_engine.py — parser resolution
# tests/test_transforms.py — every conjugation rule
# tests/snapshots/seed_hello.md — golden full-page output
```

Test approach: `random.seed(42)` before each test for determinism. Snapshot test generates a full page with `--seed hello`, writes to file on first run, compares on subsequent runs.

## Implementation Order

| # | File | Dependencies | How to verify |
|---|---|---|---|
| 1 | `extract_grammar.js` → `grammar.json` | Legacy repo with submodules | JSON is valid, `python -c "import json; json.load(open('grammar.json'))"` |
| 2 | `engine.py` | None | Inline test: create small grammar, `render()` returns expected string |
| 3 | `transforms.py` | None | `past('merge') == 'merged'`, `past('send') == 'sent'`, etc. |
| 4 | `grammar.py` | 1, 2, 3 | `create_parser().render('verb.common')` returns a real verb |
| 5 | `formatter.py` | None | Mock `ManPageParts` → valid-looking Markdown |
| 6 | `cli.py` | 1-5 | `python -m git_man_gen --brief` prints something funny |
| 7 | Tests | All | `pytest` passes |

## Edge Cases

- **Grammar dict entries**: Some grammar paths are single strings with inline `[alt]` tags, others are lists of strings. The engine's `_parse_grammar` handles both: strings pass through to `_parse_string`, lists get `random.choice()`.
- **JSON extraction**: Must verify no function values remain in grammar data (check before writing).
- **Re-parsing after transforms**: When a transform returns a string containing `{ref}` or `[alt]` tags, the engine re-parses the result. This handles the `constantify` → `<code>` wrapping path.
- **Cross-language PRNG incompatibility**: Python `random.seed(x)` produces different sequences than JS `Math.seedrandom(x)`. This is fine — only Python-internal determinism matters.
- **Compound command names**: `--command git-format-patch` works because `format-patch` is parsed as the verb and `noun` would need a third hyphen part. Parse: split on `-`, parts = `['git', format', 'patch']`, verb = `format`, noun = `patch`. Unclear compound verbs need explicit testing.
- **Empty alt choices**: `[word]` (single element, no pipe) becomes `['word', '']` — 50% chance of showing nothing.

## Relationship to Legacy Repo

- The legacy JS project (`baba-git-man-page-generator`) is the **grammar data source only**
- `grammar.json` is committed to the Python project after extraction
- The extraction script may optionally be committed to the legacy repo (not the Python project)
- If the grammar ever changes (unlikely), re-run extraction and update `grammar.json`

## What's NOT Included

- No man/troff, plain text, or JSON formatters (Markdown only, per user preference)
- No browser interface (CLI only)
- No Docker deployment (local CLI tool)
- No Node.js dependencies in the Python project (extraction is one-time, separate)
- No live-reload dev mode (this is Grunt-specific, not relevant to CLI)

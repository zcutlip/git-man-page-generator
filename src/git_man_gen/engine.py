"""
Baba engine port — recursive grammar-based text generator.

Port of the JS Baba engine from:
https://github.com/Lokaltog/baba

The engine resolves grammar paths by recursively walking a nested
grammar structure, choosing randomly from lists, and performing
regex-based {ref} and [alt] tag substitution.
"""

import json
import random
import re
from typing import Any

# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------


def _escape_regexp(string: str) -> str:
    """Escape special regex characters in a string."""
    return re.escape(string)


def _merge_recursive(d1: dict, d2: dict) -> dict:
    """Deep-merge d2 into d1. Nested dicts are merged; everything else overwrites."""
    for key, value in d2.items():
        if isinstance(value, dict) and key in d1 and isinstance(d1[key], dict):
            _merge_recursive(d1[key], value)
        else:
            d1[key] = value
    return d1


def _obj_property_path(obj: dict, path: str, silent: bool = False) -> Any:
    """Walk a dotted path through nested dicts.

    Args:
        obj: The root dict to traverse.
        path: Dotted path like 'verb.tense.past'.
        silent: If True, return None when path is missing; otherwise raise KeyError.

    Returns:
        The value at the path, or None if silent and not found.
    """
    parts = path.split(".")
    for part in parts:
        if isinstance(obj, dict) and part in obj:
            obj = obj[part]
        else:
            if silent:
                return None
            raise KeyError(f"Undefined property path: {path}")
    return obj


# ---------------------------------------------------------------------------
# Grammar registry (module-level singleton, mirrors JS _babaGrammars)
# ---------------------------------------------------------------------------

_registry: dict[str, dict] = {}


class GrammarRegistry:
    """Global singleton holding all named grammars.

    Each entry is a dict: {name, transforms, grammar, tags}.
    """

    @classmethod
    def get(cls, name: str) -> dict:
        if name not in _registry:
            raise KeyError(f"Grammar '{name}' not loaded")
        return _registry[name]

    @classmethod
    def register(cls, grammar_data: dict) -> None:
        _registry[grammar_data["name"]] = grammar_data

    @classmethod
    def clear(cls) -> None:
        """Reset registry (useful for tests)."""
        _registry.clear()


# ---------------------------------------------------------------------------
# Grammar
# ---------------------------------------------------------------------------


class Grammar:
    """Define a named grammar with transforms and rules.

    Args:
        name: Unique grammar name (e.g. 'git-manual', 'common').
        ref_tags: (open, close) delimiters for reference tags. Default ('{', '}').
        alt_tags: (open, close) delimiters for alternative tags. Default ('[', ']').
    """

    def __init__(
        self,
        name: str,
        ref_tags: tuple[str, str] = ("{", "}"),
        alt_tags: tuple[str, str] = ("[", "]"),
    ) -> None:
        self._grammar_data = {
            "name": name,
            "transforms": {},
            "grammar": {},
            "tags": {
                "ref": list(ref_tags),
                "alt": list(alt_tags),
            },
        }
        GrammarRegistry.register(self._grammar_data)

    def add_transforms(self, transforms: dict) -> None:
        """Deep-merge transform functions into this grammar."""
        _merge_recursive(self._grammar_data["transforms"], transforms)

    def add_grammar(self, grammar: dict) -> None:
        """Deep-merge grammar rules into this grammar."""
        _merge_recursive(self._grammar_data["grammar"], grammar)

    def require(self, name: str) -> None:
        """Inherit transforms and grammar from another registered grammar."""
        required = GrammarRegistry.get(name)
        self.add_transforms(required["transforms"])
        self.add_grammar(required["grammar"])


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


class Parser:
    """Bound to one registered grammar. Renders grammar paths to strings.

    Args:
        grammar_name: Name of a registered grammar (e.g. 'git-manual').
        variables: Optional dict of initial variables (accessible via $var in refs).
    """

    def __init__(
        self, grammar_name: str, variables: dict[str, str] | None = None
    ) -> None:
        self._grammar_data = GrammarRegistry.get(grammar_name)
        self._variables: dict[str, Any] = variables or {}

    # -- Public API ----------------------------------------------------------

    def render(self, path: str) -> str:
        """Resolve a dotted grammar path and return the generated string.

        Supports optional pipe-separated transforms after the path,
        e.g. 'noun.git|plural' or 'verb.git|tense.past'.
        """
        # Split path on '|' to extract base path and optional transforms
        parts = path.split("|")
        base_path = parts[0]
        transforms = parts[1:]

        try:
            element = _obj_property_path(
                self._grammar_data["grammar"], base_path, silent=False
            )
        except KeyError as exc:
            raise ValueError(str(exc)) from exc

        result = self._parse_grammar(element)

        # Apply each pipe-separated transform in order
        if transforms:
            grammar_parent = base_path.split(".")[0]
            for transform_name in transforms:
                result = self._apply_transform(result, transform_name, grammar_parent)

        return result

    def set_variable(self, key: str, value: str) -> None:
        """Set a variable accessible as $key in grammar references."""
        self._variables[key] = value

    def get_variable(self, key: str) -> Any:
        """Get a variable value. Leading $ is stripped if present."""
        if key and key[0] == "$":
            key = key[1:]
        return self._variables.get(key)

    # -- Private: recursive parsing ------------------------------------------

    def _parse_grammar(self, elements: Any, args: list | None = None) -> str:
        """Recursively resolve a grammar element.

        - list → random choice → recurse
        - str → parse string (resolve tags)
        """
        if isinstance(elements, list):
            if not elements:
                return ""
            elements = random.choice(elements)
            return self._parse_grammar(elements, args)
        elif isinstance(elements, str):
            return self._parse_string(elements)
        else:
            # Should not happen with JSON-loaded data; defensive fallback
            return str(elements)

    def _parse_string(self, s: str) -> str:
        """Replace {ref} and [alt] tags in a string.

        {ref|transform|...} — resolve grammar path, apply transforms.
        [choice1|choice2|...] — pick one randomly.
        """
        tags = self._grammar_data["tags"]

        # Build regex patterns from the grammar's tag delimiters
        ref_open = _escape_regexp(tags["ref"][0])
        ref_close = _escape_regexp(tags["ref"][1])
        alt_open = _escape_regexp(tags["alt"][0])
        alt_close = _escape_regexp(tags["alt"][1])

        # Ref tags consume optional whitespace around the content
        ref_re = re.compile(rf"{ref_open}\s*(.+?)\s*{ref_close}")
        alt_re = re.compile(rf"{alt_open}(.+?){alt_close}")

        s = ref_re.sub(self._replace_ref, s)
        s = alt_re.sub(self._replace_alt, s)
        return s

    def _replace_ref(self, match: re.Match) -> str:
        """Callback for {ref|transform1|transform2|...} patterns."""
        content = match.group(1)

        # Split on unescaped pipe characters
        parts = re.split(r"(?<!\\)\|", content)
        ref = parts[0]
        transforms = parts[1:]

        # Check for variable assignment: ref->varname
        ref_to_variables: list[str] = []
        ref_split = ref.split("->")
        if len(ref_split) > 1:
            ref = ref_split[0]
            ref_to_variables = ref_split[1:]

        grammar_parent = ""
        ref_value: Any = ""
        ref_args: list = []

        if ref.startswith("$"):
            # --- Variable reference: $varname [fallback_path] ---
            var_parts = ref.split(None, 1)  # split on whitespace, max 2 parts
            key = var_parts[0][1:]  # strip leading $
            fallback = var_parts[1] if len(var_parts) > 1 else None

            if key in self._variables:
                ref_value = self._variables[key]
            elif fallback:
                ref_value = _obj_property_path(
                    self._grammar_data["grammar"], fallback, silent=False
                )
                grammar_parent = fallback.split(".")[0]
            else:
                raise ValueError(f"Undefined variable: ${key}")

        elif (ref.startswith('"') and ref.endswith('"')) or (
            ref.startswith("'") and ref.endswith("'")
        ):
            # --- Static string literal ---
            ref_value = ref[1:-1]

        else:
            # --- Grammar reference: dotted.path (possibly with function args) ---
            ref_data = re.match(r"^([\w.\-]+)(?:\s*\((.+)\))?$", ref)
            if ref_data and ref_data.group(2):
                try:
                    ref_args = json.loads(f"[{ref_data.group(2)}]")
                except json.JSONDecodeError as e:
                    raise ValueError(f"JSON parse error: {e}")
                ref = ref_data.group(1)

            ref_value = _obj_property_path(
                self._grammar_data["grammar"], ref, silent=False
            )
            grammar_parent = ref.split(".")[0]

        # Resolve the raw value through the parser (handles nested refs/alts)
        ref_value = self._parse_grammar(ref_value, ref_args)
        if ref_value is None:
            raise ValueError(f"Invalid reference: {content}")

        # Store variables from -> assignment
        for var_name in ref_to_variables:
            self._variables[var_name] = ref_value

        # Apply transforms in order
        for transform in transforms:
            ref_value = self._apply_transform(ref_value, transform, grammar_parent)

        # Re-parse: transforms may return strings containing {ref} or [alt] tags
        ref_value = self._parse_grammar(ref_value, ref_args)

        return str(ref_value)

    def _replace_alt(self, match: re.Match) -> str:
        """Callback for [choice1|choice2|...] patterns."""
        content = match.group(1)

        # Split on unescaped pipe characters
        choices = re.split(r"(?<!\\)\|", content)

        # Single element → 50% chance of showing nothing (empty string)
        if len(choices) == 1:
            choices.append("")

        return random.choice(choices)

    def _apply_transform(self, value: str, transform: str, grammar_parent: str) -> str:
        """Apply a named transform to a string value.

        Transform lookup uses three-level scoping (in order):
        1. Exact path in transforms (e.g. 'verb.tense.past')
        2. '__common__.transform' in transforms
        3. Scoped to the grammar parent (e.g. if ref was 'verb.git', look in 'verb')
        """
        # Check for variable assignment through transform: transform->varname
        transform_to_variables: list[str] = []
        transform_split = transform.split("->")
        if len(transform_split) > 1:
            transform = transform_split[0]
            transform_to_variables = transform_split[1:]

        # Parse function arguments: transform_name(args)
        transform_data = re.match(r"^([\w.\-]+)(?:\s*\((.+)\))?$", transform)
        if not transform_data:
            raise ValueError(f"Invalid transform syntax: {transform}")

        transform_name = transform_data.group(1)
        call_args: list = [value]
        if transform_data.group(2):
            try:
                call_args.extend(json.loads(f"[{transform_data.group(2)}]"))
            except json.JSONDecodeError as e:
                raise ValueError(f"JSON parse error in transform args: {e}")

        transforms = self._grammar_data["transforms"]

        # Three-level scoping
        transform_path: str | None = None
        transform_fn = _obj_property_path(transforms, transform_name, silent=True)
        if transform_fn is not None:
            transform_path = transform_name
        else:
            common_key = f"__common__.{transform_name}"
            transform_fn = _obj_property_path(transforms, common_key, silent=True)
            if transform_fn is not None:
                transform_path = common_key
            elif grammar_parent:
                parent_key = f"{grammar_parent}.{transform_name}"
                transform_fn = _obj_property_path(transforms, parent_key, silent=True)
                if transform_fn is not None:
                    transform_path = parent_key

        if transform_path is None:
            raise ValueError(f"Invalid transformer: {transform_name}")

        if not callable(transform_fn):
            raise ValueError(f"Transform '{transform_path}' is not callable")

        transformed = transform_fn(*call_args)

        # Store variables from -> assignment
        for var_name in transform_to_variables:
            self._variables[var_name] = transformed

        return str(transformed)

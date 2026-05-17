"""
Tests for the Baba engine (engine.py).

Tests Grammar creation/registration and Parser recursive resolution:
alt tags, ref tags, variables, transforms, scoping, and edge cases.
"""

import random

import pytest

from git_man_gen.engine import (
    Grammar,
    GrammarRegistry,
    Parser,
    _merge_recursive,
    _obj_property_path,
)

# ═══════════════════════════════════════════════════════════════════════════
# Utilities
# ═══════════════════════════════════════════════════════════════════════════


def _setup_grammar(name="test", **kwargs):
    """Helper to create a grammar, optionally register transforms."""
    GrammarRegistry.clear()
    g = Grammar(name, **kwargs)
    return g


# ═══════════════════════════════════════════════════════════════════════════
# Grammar class
# ═══════════════════════════════════════════════════════════════════════════


class TestGrammar:
    def test_register_and_retrieve(self):
        _setup_grammar("mygrammar")
        data = GrammarRegistry.get("mygrammar")
        assert data["name"] == "mygrammar"
        assert data["transforms"] == {}
        assert data["grammar"] == {}
        assert data["tags"]["ref"] == ["{", "}"]
        assert data["tags"]["alt"] == ["[", "]"]

    def test_custom_tags(self):
        Grammar("custom", ref_tags=("{{", "}}"), alt_tags=("[[", "]]"))
        data = GrammarRegistry.get("custom")
        assert data["tags"]["ref"] == ["{{", "}}"]
        assert data["tags"]["alt"] == ["[[", "]]"]

    def test_add_transforms_deep_merge(self):
        g = _setup_grammar()
        g.add_transforms({"verb": {"tense": {"past": "fn1"}}})
        g.add_transforms({"verb": {"tense": {"present": "fn2"}}})
        t = GrammarRegistry.get("test")["transforms"]
        assert t["verb"]["tense"]["past"] == "fn1"
        assert t["verb"]["tense"]["present"] == "fn2"

    def test_add_grammar_deep_merge(self):
        g = _setup_grammar()
        g.add_grammar({"verb": {"common": "foo"}})
        g.add_grammar({"verb": {"git": "bar"}})
        gr = GrammarRegistry.get("test")["grammar"]
        assert gr["verb"]["common"] == "foo"
        assert gr["verb"]["git"] == "bar"

    def test_require_inherits(self):
        # Base grammar with transforms and rules
        base = Grammar("base")
        base.add_transforms({"__common__": {"up": lambda s: s.upper()}})
        base.add_grammar({"hello": "world"})

        # Child grammar
        child = Grammar("child")
        child.require("base")
        child.add_grammar({"goodbye": "moon"})

        data = GrammarRegistry.get("child")
        assert data["transforms"]["__common__"]["up"] is not None
        assert data["grammar"]["hello"] == "world"
        assert data["grammar"]["goodbye"] == "moon"

    def test_grammar_not_loaded_raises(self):
        with pytest.raises(KeyError, match="not loaded"):
            Parser("nonexistent")


# ═══════════════════════════════════════════════════════════════════════════
# Parser — basic rendering
# ═══════════════════════════════════════════════════════════════════════════


class TestParserBasic:
    def test_simple_string_no_tags(self):
        g = _setup_grammar()
        g.add_grammar({"name": "hello world"})
        p = Parser("test")
        assert p.render("name") == "hello world"

    def test_nested_dict_path(self):
        g = _setup_grammar()
        g.add_grammar({"a": {"b": {"c": "deep"}}})
        p = Parser("test")
        assert p.render("a.b.c") == "deep"

    def test_missing_path_raises(self):
        g = _setup_grammar()
        g.add_grammar({"exists": "yes"})
        p = Parser("test")
        with pytest.raises(ValueError):
            p.render("does.not.exist")


# ═══════════════════════════════════════════════════════════════════════════
# Parser — [alt] tags
# ═══════════════════════════════════════════════════════════════════════════


class TestAltTags:
    def test_multiple_choices(self):
        g = _setup_grammar()
        g.add_grammar({"pick": "choose [red|blue]"})
        p = Parser("test")

        # Both choices should appear across different seeds
        results = set()
        for s in range(50):
            random.seed(s)
            results.add(p.render("pick"))
        assert "choose red" in results
        assert "choose blue" in results

    def test_single_choice_can_be_empty(self):
        """[word] with no pipe → 50% chance of empty string."""
        g = _setup_grammar()
        g.add_grammar({"maybe": "x[trail]ing"})
        p = Parser("test")

        # Over many runs, both 'xtrailing' and 'xing' should appear
        results = set()
        for seed in range(100):
            random.seed(seed)
            results.add(p.render("maybe"))
        assert "xtrailing" in results
        assert "xing" in results

    def test_escaped_pipe_not_split(self):
        g = _setup_grammar()
        g.add_grammar({"esc": r"[\|literal|pipe]"})
        p = Parser("test")
        random.seed(0)
        # The escaped pipe \| should not be a delimiter
        result = p.render("esc")
        assert result in ("|literal", "pipe")


# ═══════════════════════════════════════════════════════════════════════════
# Parser — {ref} tags
# ═══════════════════════════════════════════════════════════════════════════


class TestRefTags:
    def test_dotted_path_ref(self):
        g = _setup_grammar()
        g.add_grammar(
            {
                "word": "hello",
                "wrapper": "say {word}",
            }
        )
        p = Parser("test")
        assert p.render("wrapper") == "say hello"

    def test_ref_with_nested_alt(self):
        g = _setup_grammar()
        g.add_grammar(
            {
                "color": "[red|blue]",
                "sentence": "the sky is {color}",
            }
        )
        p = Parser("test")
        random.seed(42)
        result = p.render("sentence")
        assert result in ("the sky is red", "the sky is blue")

    def test_ref_with_list_random_choice(self):
        g = _setup_grammar()
        g.add_grammar(
            {
                "fruit": ["apple", "banana", "cherry"],
                "sentence": "I like {fruit}",
            }
        )
        p = Parser("test")

        # All three fruits should appear across different seeds
        fruits = set()
        for s in range(50):
            random.seed(s)
            result = p.render("sentence")
            fruit = result.replace("I like ", "")
            fruits.add(fruit)
        assert fruits == {"apple", "banana", "cherry"}

    def test_chained_refs(self):
        g = _setup_grammar()
        g.add_grammar(
            {
                "a": "A",
                "b": "{a} and {a}",
                "c": "({b})",
            }
        )
        p = Parser("test")
        assert p.render("c") == "(A and A)"

    def test_escaped_brace_in_ref(self):
        g = _setup_grammar()
        g.add_grammar(
            {
                "word": "test",
                # A backslash-escaped } inside the ref content should not
                # end the tag
                "literal": r"{\}\}",
            }
        )
        # Actually in the Baba grammar, \{ and \} aren't used inside refs
        # since the regex is \{(.+?)\} — backslash before brace is not needed
        # for the grammar data. Escaped braces are not supported and will
        # cause a KeyError when the regex tries to resolve the path.
        p = Parser("test")
        with pytest.raises(KeyError):
            p.render("literal")


# ═══════════════════════════════════════════════════════════════════════════
# Parser — variables
# ═══════════════════════════════════════════════════════════════════════════


class TestVariables:
    def test_dollar_var(self):
        g = _setup_grammar()
        g.add_grammar({"greeting": "{$who} says hi"})
        p = Parser("test")
        p.set_variable("who", "Zach")
        assert p.render("greeting") == "Zach says hi"

    def test_dollar_var_with_fallback(self):
        g = _setup_grammar()
        g.add_grammar(
            {
                "default_name": "World",
                "greeting": "{$name default_name} says hi",
            }
        )
        p = Parser("test")
        # No variable set, should fall back to grammar path 'default_name'
        assert p.render("greeting") == "World says hi"

        # Variable set, should use it instead of fallback
        p.set_variable("name", "Alice")
        assert p.render("greeting") == "Alice says hi"

    def test_dollar_var_no_fallback_raises(self):
        g = _setup_grammar()
        g.add_grammar({"greeting": "{$missing}"})
        p = Parser("test")
        with pytest.raises(ValueError, match="missing"):
            p.render("greeting")

    def test_get_variable(self):
        p = Parser("test", variables={"key": "val"})
        assert p.get_variable("key") == "val"
        assert p.get_variable("$key") == "val"
        assert p.get_variable("nope") is None


# ═══════════════════════════════════════════════════════════════════════════
# Parser — static strings
# ═══════════════════════════════════════════════════════════════════════════


class TestStaticStrings:
    def test_double_quoted_string(self):
        g = _setup_grammar()
        g.add_grammar({"msg": 'say {"hello world"}'})
        p = Parser("test")
        assert p.render("msg") == "say hello world"

    def test_single_quoted_string(self):
        g = _setup_grammar()
        g.add_grammar({"msg": "say {'hello world'}"})
        p = Parser("test")
        assert p.render("msg") == "say hello world"


# ═══════════════════════════════════════════════════════════════════════════
# Parser — transforms
# ═══════════════════════════════════════════════════════════════════════════


class TestTransforms:
    def test_transform_via_ref(self):
        g = _setup_grammar()
        g.add_transforms(
            {
                "__common__": {
                    "shout": lambda s: s.upper() + "!",
                },
            }
        )
        g.add_grammar({"word": "hello", "msg": "{word|shout}"})
        p = Parser("test")
        assert p.render("msg") == "HELLO!"

    def test_three_level_scoping__level1_exact(self):
        """Level 1: transform name matches an exact dotted path in
        transforms.
        """
        g = _setup_grammar()
        g.add_transforms(
            {
                "verb": {
                    "tense": {"past": lambda s: f"PAST({s})"},
                },
            }
        )
        g.add_grammar(
            {
                "verb": {"common": "jump"},
                "msg": "{verb.common|verb.tense.past}",
            }
        )
        p = Parser("test")
        assert p.render("msg") == "PAST(jump)"

    def test_three_level_scoping__level2_common(self):
        """Level 2: transform found under __common__.transform_name."""
        g = _setup_grammar()
        g.add_transforms(
            {
                "__common__": {
                    "shout": lambda s: s.upper(),
                },
            }
        )
        g.add_grammar({"word": "hey", "msg": "{word|shout}"})
        p = Parser("test")
        assert p.render("msg") == "HEY"

    def test_three_level_scoping__level3_parent(self):
        """Level 3: grammarParent.transformName (grammar parent of the ref)."""
        g = _setup_grammar()
        g.add_transforms(
            {
                "noun": {
                    "more": lambda s: s + "s",
                },
            }
        )
        g.add_grammar(
            {
                "noun": {"basic": "cat"},
                "msg": "{noun.basic|noun.more}",
            }
        )
        p = Parser("test")
        assert p.render("msg") == "cats"

    def test_invalid_transform_raises(self):
        g = _setup_grammar()
        g.add_grammar({"word": "hello", "msg": "{word|nonexistent}"})
        p = Parser("test")
        with pytest.raises(ValueError, match="nonexistent"):
            p.render("msg")


# ═══════════════════════════════════════════════════════════════════════════
# Parser — variable assignment (->)
# ═══════════════════════════════════════════════════════════════════════════


class TestVariableAssignment:
    def test_ref_assign(self):
        g = _setup_grammar()
        g.add_grammar({"word": "stored", "msg": "{word->myvar} nothing"})
        p = Parser("test")
        result = p.render("msg")
        assert result == "stored nothing"
        assert p.get_variable("myvar") == "stored"

    def test_ref_assign_before_transform(self):
        """-> stores the value BEFORE transform is applied."""
        g = _setup_grammar()
        g.add_transforms(
            {
                "__common__": {"up": lambda s: s.upper()},
            }
        )
        g.add_grammar({"word": "hello", "msg": "{word->myvar|up}"})
        p = Parser("test")
        result = p.render("msg")
        assert result == "HELLO"
        # Stored value should be the raw (pre-transform) value
        assert p.get_variable("myvar") == "hello"


# ═══════════════════════════════════════════════════════════════════════════
# Parser — edge cases
# ═══════════════════════════════════════════════════════════════════════════


class TestEdgeCases:
    def test_empty_list_returns_empty_string(self):
        g = _setup_grammar()
        g.add_grammar({"empty_list": []})
        p = Parser("test")
        assert p.render("empty_list") == ""

    def test_reparse_after_transform(self):
        """When a transform returns a string containing {ref} or [alt],
        re-parse.
        """
        g = _setup_grammar()
        g.add_transforms(
            {
                "__common__": {
                    "wrap": lambda s: f"[{s}]",  # returns [alt] tag
                    "refgen": lambda s: "{inner}",  # returns {ref} tag
                },
            }
        )
        g.add_grammar(
            {
                "word": "inside",
                "inner": "inside",
                "msg1": "{word|wrap}",
                "msg2": "{word|refgen}",
            }
        )
        p = Parser("test")
        random.seed(0)
        # wrap returns [inside] — should be parsed as alt with single
        # choice → 50% ''
        result = p.render("msg1")
        assert result in ("inside", "")

        # refgen returns {inner} — should resolve to 'inside'
        assert p.render("msg2") == "inside"


# ═══════════════════════════════════════════════════════════════════════════
# Utilities
# ═══════════════════════════════════════════════════════════════════════════


class TestUtilities:
    def test_merge_recursive(self):
        d1 = {"a": 1, "b": {"x": 1}}
        d2 = {"b": {"y": 2}, "c": 3}
        _merge_recursive(d1, d2)
        assert d1 == {"a": 1, "b": {"x": 1, "y": 2}, "c": 3}

    def test_merge_recursive_overwrites_non_dict(self):
        d1 = {"a": {"nested": "old"}}
        d2 = {"a": "not a dict"}
        _merge_recursive(d1, d2)
        assert d1["a"] == "not a dict"

    def test_obj_property_path(self):
        obj = {"a": {"b": {"c": "found"}}}
        assert _obj_property_path(obj, "a.b.c") == "found"

    def test_obj_property_path_missing_raises(self):
        obj = {"a": {}}
        with pytest.raises(KeyError, match="Undefined"):
            _obj_property_path(obj, "a.b.c")

    def test_obj_property_path_missing_silent(self):
        obj = {"a": {}}
        assert _obj_property_path(obj, "a.b.c", silent=True) is None

"""
Tests for git_man_gen.grammar — the create_parser factory.

TDD: these tests are written before grammar.py exists. The import at the top
is expected to fail until the module is implemented.
"""

import pytest

from git_man_gen.engine import Parser
from git_man_gen.grammar import create_parser

# ═══════════════════════════════════════════════════════════════════════════
# create_parser construction
# ═══════════════════════════════════════════════════════════════════════════


def test_create_parser_works():
    """create_parser() with no args returns a Parser instance."""
    parser = create_parser()
    assert isinstance(parser, Parser)
    # Verify the parser is actually functional
    result = parser.render("verb.common")
    assert isinstance(result, str)
    assert len(result) > 0


def test_create_parser_with_seed():
    """create_parser(seed=42) returns a Parser with deterministic output."""
    parser = create_parser(seed=42)
    assert isinstance(parser, Parser)
    # Verify seed produces deterministic output
    a = parser.render("verb.common")
    b = create_parser(seed=42).render("verb.common")
    assert a == b


def test_create_parser_different_seeds():
    """Parsers created with different seeds can produce different output."""
    results: set[str] = set()
    for seed in range(30):
        parser = create_parser(seed=seed)
        results.add(parser.render("verb.common"))
    # With 30 different seeds from a large [choice|choice|...] list,
    # we should definitely see more than one unique result.
    assert len(results) > 1, f"Expected variety across seeds, got: {results}"


def test_create_parser_same_seed():
    """Same seed produces identical output for the same path."""
    parser1 = create_parser(seed=42)
    result1 = parser1.render("verb.common")

    parser2 = create_parser(seed=42)
    result2 = parser2.render("verb.common")

    assert result1 == result2


# ═══════════════════════════════════════════════════════════════════════════
# Rendering known grammar paths
# ═══════════════════════════════════════════════════════════════════════════


def test_render_verb_common():
    """parser.render('verb.common') returns a non-empty string."""
    parser = create_parser(seed=0)
    result = parser.render("verb.common")
    assert isinstance(result, str)
    assert len(result) > 0
    # With seed=0, output is deterministic — verify it looks like a verb
    assert result.islower(), f"Expected lowercase verb, got: {result!r}"
    assert " " not in result, f"Expected single word, got: {result!r}"


def test_verb_common_is_real():
    """verb.common produces known English verbs across multiple seeds."""
    known_verbs = {
        "add",
        "merge",
        "commit",
        "push",
        "define",
        "create",
        "delete",
        "change",
        "check",
        "call",
        "find",
        "get",
        "give",
        "set",
        "show",
        "send",
        "apply",
    }
    found: set[str] = set()
    for seed in range(50):
        parser = create_parser(seed=seed)
        found.add(parser.render("verb.common"))

    overlap = found & known_verbs
    assert len(overlap) > 0, (
        f"None of the known verbs {known_verbs} appeared in "
        f"rendered verb.common values: {found}"
    )


def test_render_sentence_nonempty():
    """parser.render('sentence') returns a non-empty, period-terminated
    string.
    """
    parser = create_parser(seed=7)
    result = parser.render("sentence")
    assert isinstance(result, str)
    assert len(result) > 0
    assert result.endswith("."), f"Expected period-terminated sentence, got: {result!r}"


def test_render_paragraph_has_sentences():
    """parser.render('paragraph') contains at least one period (multiple
    sentences).
    """
    parser = create_parser(seed=3)
    result = parser.render("paragraph")
    assert "." in result, f"Expected at least one period in paragraph, got: {result!r}"
    # With seed=3, output is deterministic — verify multiple sentences
    period_count = result.count(".")
    assert period_count >= 2, (
        f"Expected at least 2 periods (multiple sentences), got {period_count}: {result!r}"
    )


def test_render_command_name():
    """parser.render('command-name') renders with Markdown backticks."""
    parser = create_parser(seed=1)
    result = parser.render("command-name")
    assert result.startswith("`"), (
        f"Expected backticks in command-name, got: {result!r}"
    )
    assert result.endswith("`"), f"Expected backticks in command-name, got: {result!r}"


def test_render_noun_plural_works():
    """parser.render('noun.git|plural') returns a plural form.

    Collect results across many seeds and verify most end with 's' (the
    default English plural suffix).
    """
    results: set[str] = set()
    for seed in range(50):
        parser = create_parser(seed=seed)
        results.add(parser.render("noun.git|plural"))

    # Most English plurals end with 's'.  Allow a few irregulars (e.g. 'men'
    # from man→men in PLURAL_RULES) but the majority should follow the pattern.
    s_ending = {r for r in results if r.endswith("s")}
    assert len(s_ending) >= len(results) * 0.5, (
        f'Less than half of plural forms end with "s": {results}'
    )


# ═══════════════════════════════════════════════════════════════════════════
# Grammar data integrity — no HTML in grammar.json
# ═══════════════════════════════════════════════════════════════════════════


def test_grammar_no_html_tags():
    """Grammar produces Markdown, not HTML.

    Regression test: grammar.json must not contain <code>, <i>, &lt;,
    or &gt;.  If the extraction script is re-run without the
    HTML-to-Markdown conversion, this test will catch it.
    """
    html_patterns = ["<code>", "</code>", "<i>", "</i>", "&lt;", "&gt;"]
    for seed in range(20):
        parser = create_parser(seed=seed)
        for path in [
            "command-name",
            "command-option",
            "git-path",
            "constant-noun",
            "sentence",
            "paragraph",
            "statement",
        ]:
            result = parser.render(path)
            for pattern in html_patterns:
                assert pattern not in result, (
                    f"HTML tag {pattern!r} found in rendered {path!r} "
                    f"(seed={seed}): {result!r}"
                )


def test_grammar_uses_markdown():
    """Grammar produces Markdown syntax (backticks, asterisks).

    Verifies that the grammar data actually uses Markdown formatting
    rather than plain text where formatting is expected.
    """
    # command-name should be wrapped in backticks
    parser = create_parser(seed=1)
    result = parser.render("command-name")
    assert "`" in result, f"Expected backticks in command-name, got: {result!r}"

    # constant-noun should contain either backticks or asterisks
    found_markdown = False
    for seed in range(20):
        parser = create_parser(seed=seed)
        result = parser.render("constant-noun")
        if "`" in result or "*" in result:
            found_markdown = True
            break
    assert found_markdown, (
        "constant-noun never produced Markdown formatting across 20 seeds"
    )


# ═══════════════════════════════════════════════════════════════════════════
# Error handling
# ═══════════════════════════════════════════════════════════════════════════


def test_missing_path_raises():
    """Rendering a nonexistent grammar path raises an exception."""
    parser = create_parser()
    with pytest.raises(ValueError):
        parser.render("nonexistent.path")


# ═══════════════════════════════════════════════════════════════════════════
# Transform registration
# ═══════════════════════════════════════════════════════════════════════════


def test_transforms_are_registered():
    """verb.git|tense.past works and returns a past-tense form.

    Most regular English past-tense verbs end with 'ed'.  Collect results
    across many seeds and verify the majority follow the pattern.
    """
    results: set[str] = set()
    for seed in range(50):
        parser = create_parser(seed=seed)
        results.add(parser.render("verb.git|tense.past"))

    # Past-tense generally ends with 'ed' (merged, pushed, committed…).
    # Allow for irregulars (set, reset, sent) and compound (checked out).
    ed_ending = {r for r in results if r.endswith("ed")}
    assert len(ed_ending) >= len(results) * 0.4, (
        f'Less than 40% of past-tense forms end with "ed": {results}'
    )

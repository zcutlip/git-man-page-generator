"""Shared fixtures for the test suite."""

import pytest

from git_man_gen.engine import Grammar, GrammarRegistry


@pytest.fixture
def grammar_registry():
    """Clear the global GrammarRegistry before each test.

    This ensures test isolation for tests that modify global grammar state.
    """
    GrammarRegistry.clear()
    yield
    GrammarRegistry.clear()


@pytest.fixture
def test_grammar(grammar_registry):
    """Create a fresh test grammar with cleared registry.

    Usage:
        def test_something(test_grammar):
            test_grammar.add_grammar({"word": "hello"})
            ...
    """
    g = Grammar("test")
    return g

"""Tests for git_man_gen.formatter — TDD: these will fail at import time
until the module is written."""

import pytest
from git_man_gen.formatter import format_page, html_to_text


class TestHtmlToText:
    def test_html_to_text_code(self):
        assert html_to_text("<code>foo</code>") == "`foo`"

    def test_html_to_text_italic(self):
        assert html_to_text("<i>bar</i>") == "*bar*"

    def test_html_to_text_mixed(self):
        result = html_to_text("Use <code>git</code> to <i>do things</i>")
        assert result == "Use `git` to *do things*"

    def test_html_to_text_no_tags(self):
        assert html_to_text("plain text") == "plain text"

    def test_html_to_text_nested_ignored(self):
        # Any reasonable output — just don't crash.
        result = html_to_text("<code>foo <i>bar</i></code>")
        assert isinstance(result, str)


class TestFormatPage:
    def test_has_sections(self):
        out = format_page("git-foo", "Does foo things", [], [], [])
        assert "NAME" in out
        assert "SYNOPSIS" in out
        assert "DESCRIPTION" in out

    def test_name_and_desc(self):
        out = format_page("git-foo", "Does foo things", [], [], [])
        assert "git-foo" in out
        assert "Does foo things" in out

    def test_paragraphs(self):
        out = format_page("x", "y", ["para1.", "para2."], [], [])
        assert "para1." in out
        assert "para2." in out

    def test_options(self):
        out = format_page(
            "x",
            "y",
            [],
            [("verbose", "Be verbose"), ("quiet", "Be quiet")],
            [],
        )
        assert "--verbose" in out
        assert "Be verbose" in out
        assert "--quiet" in out
        assert "Be quiet" in out

    def test_options_with_existing_dashes(self):
        """Option names that already start with -- should not get doubled."""
        out = format_page(
            "x",
            "y",
            [],
            [("--inspire-activate-origin", "Do something")],
            [],
        )
        assert "--inspire-activate-origin" in out
        assert "----inspire" not in out, "Option should not have quadruple dashes"

    def test_see_also(self):
        out = format_page("x", "y", [], [], ["git-foo(1)", "git-bar(1)"])
        assert "SEE ALSO" in out
        assert "git-foo(1)" in out
        assert "git-bar(1)" in out

    def test_empty_everything(self):
        out = format_page("x", "y", [], [], [])
        assert isinstance(out, str)

    def test_description_formatted(self):
        # Description text should have HTML stripped (via html_to_text)
        out = format_page("x", "<code>foo</code> does <i>bar</i>", [], [], [])
        assert "`foo` does *bar*" in out

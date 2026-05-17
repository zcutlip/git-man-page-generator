"""Tests for git_man_gen.formatter — TDD: these will fail at import time
until the module is written."""

from git_man_gen.formatter import format_page, format_page_markdown


class TestMarkdownInput:
    """format_page receives Markdown directly from the grammar."""

    def test_code_backticks_preserved(self):
        out = format_page("x", "`foo` does bar", [], [], [])
        assert "`foo`" in out

    def test_asterisk_italics_preserved(self):
        out = format_page("x", "*italic* text", [], [], [])
        assert "*italic*" in out

    def test_mixed_markdown(self):
        out = format_page("x", "Use `git` to *do things*", [], [], [])
        assert "`git`" in out
        assert "*do things*" in out

    def test_angle_brackets_preserved(self):
        out = format_page("x", "see *<localref>*", [], [], [])
        assert "*<localref>*" in out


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
        assert "NAME" in out
        assert "SYNOPSIS" in out
        assert "DESCRIPTION" in out
        assert "x" in out

    def test_description_formatted(self):
        # Description text is Markdown from the grammar, passed through as-is.
        out = format_page("x", "`foo` does *bar*", [], [], [])
        assert "`foo` does *bar*" in out


class TestFormatPageMarkdown:
    """format_page_markdown produces proper Markdown with # headers."""

    def test_has_markdown_headers(self):
        out = format_page_markdown("git-foo", "Does foo things", [], [], [])
        assert "# git-foo(1)" in out
        assert "## NAME" in out
        assert "## SYNOPSIS" in out
        assert "## DESCRIPTION" in out

    def test_name_section(self):
        out = format_page_markdown("git-foo", "Does foo things", [], [], [])
        assert "git-foo" in out
        assert "Does foo things" in out

    def test_synopsis_section(self):
        out = format_page_markdown("git-foo", "Does foo things", [], [], [])
        assert "## SYNOPSIS" in out
        assert "git-foo" in out

    def test_description_section(self):
        out = format_page_markdown(
            "x", "y", ["First paragraph.", "Second paragraph."], [], []
        )
        assert "First paragraph." in out
        assert "Second paragraph." in out

    def test_options_section(self):
        out = format_page_markdown(
            "x",
            "y",
            [],
            [("verbose", "Be verbose"), ("quiet", "Be quiet")],
            [],
        )
        assert "## OPTIONS" in out
        assert "--verbose" in out
        assert "Be verbose" in out
        assert "--quiet" in out
        assert "Be quiet" in out

    def test_options_with_existing_dashes(self):
        """Option names that already start with -- should not get doubled."""
        out = format_page_markdown(
            "x",
            "y",
            [],
            [("--inspire-activate-origin", "Do something")],
            [],
        )
        assert "--inspire-activate-origin" in out
        assert "----inspire" not in out

    def test_see_also_section(self):
        out = format_page_markdown("x", "y", [], [], ["git-foo(1)", "git-bar(1)"])
        assert "## SEE ALSO" in out
        assert "git-foo(1)" in out
        assert "git-bar(1)" in out

    def test_empty_everything(self):
        out = format_page_markdown("x", "y", [], [], [])
        assert isinstance(out, str)
        assert "# x(1)" in out
        assert "## NAME" in out
        assert "## SYNOPSIS" in out
        assert "## DESCRIPTION" in out

    def test_markdown_backticks_preserved(self):
        out = format_page_markdown("x", "`foo` does bar", [], [], [])
        assert "`foo`" in out

    def test_markdown_asterisks_preserved(self):
        out = format_page_markdown("x", "*italic* text", [], [], [])
        assert "*italic*" in out

    def test_footer_present(self):
        out = format_page_markdown("git-foo", "Does foo things", [], [], [])
        # Footer should contain version line with Git version, date, and command
        assert "Git" in out
        assert "git-foo(1)" in out
        # Footer format: *Git X.Y.Z • YYYY-MM-DD • git-foo(1)*
        assert "*Git" in out

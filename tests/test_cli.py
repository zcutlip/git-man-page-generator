"""Tests for git_man_gen.cli — TDD: these will fail at import time
until the module is written."""

import re
from pathlib import Path

import pytest

from git_man_gen.cli import build_page, hash_seed, parse_args

# ═══════════════════════════════════════════════════════════════════════════
# hash_seed tests
# ═══════════════════════════════════════════════════════════════════════════


class TestHashSeed:
    def test_hash_seed_deterministic(self):
        """hash_seed('hello') always returns the same int."""
        a = hash_seed("hello")
        b = hash_seed("hello")
        assert a == b
        assert isinstance(a, int)

    def test_hash_seed_different_inputs(self):
        """hash_seed('hello') != hash_seed('world')."""
        assert hash_seed("hello") != hash_seed("world")

    def test_hash_seed_in_range(self):
        """hash_seed('anything') is in range 0 <= x < 2**32."""
        x = hash_seed("anything")
        assert isinstance(x, int)
        assert 0 <= x < 2**32

    def test_hash_seed_empty_string(self):
        """hash_seed('') returns a valid int without crashing."""
        x = hash_seed("")
        assert isinstance(x, int)
        assert 0 <= x < 2**32


# ═══════════════════════════════════════════════════════════════════════════
# parse_args tests
# ═══════════════════════════════════════════════════════════════════════════


class TestParseArgs:
    def test_parse_args_defaults(self):
        """parse_args([]) returns namespace with default values."""
        ns = parse_args([])
        assert ns.count == 1
        assert ns.brief is False
        assert ns.command is None
        assert ns.output_dir is None

    def test_parse_args_seed(self):
        """parse_args(['--seed', 'hello']) sets seed='hello'."""
        ns = parse_args(["--seed", "hello"])
        assert ns.seed == "hello"

    def test_parse_args_brief(self):
        """parse_args(['--brief']) sets brief=True."""
        ns = parse_args(["--brief"])
        assert ns.brief is True

    def test_parse_args_command(self):
        """parse_args(['--command', 'git-merge-branch']) sets command."""
        ns = parse_args(["--command", "git-merge-branch"])
        assert ns.command == "git-merge-branch"

    def test_parse_args_count(self):
        """parse_args(['--count', '5']) sets count=5."""
        ns = parse_args(["--count", "5"])
        assert ns.count == 5

    def test_parse_args_output_dir(self):
        """parse_args(['-o', '/tmp/out']) sets output_dir='/tmp/out'."""
        ns = parse_args(["-o", "/tmp/out"])
        assert ns.output_dir == "/tmp/out"

    def test_parse_args_name(self):
        """parse_args(['--name', 'git-my-cmd']) sets name='git-my-cmd'."""
        ns = parse_args(["--name", "git-my-cmd"])
        assert ns.name == "git-my-cmd"

    def test_parse_args_full(self):
        """All flags together in one call."""
        ns = parse_args(
            [
                "--seed",
                "hello",
                "--brief",
                "--command",
                "git-merge-branch",
                "--count",
                "5",
                "-o",
                "/tmp/out",
                "--name",
                "git-my-cmd",
            ]
        )
        assert ns.seed == "hello"
        assert ns.brief is True
        assert ns.command == "git-merge-branch"
        assert ns.count == 5
        assert ns.output_dir == "/tmp/out"
        assert ns.name == "git-my-cmd"

    def test_parse_args_invalid_count(self):
        """parse_args(['--count', 'notanumber']) raises SystemExit."""
        with pytest.raises(SystemExit):
            parse_args(["--count", "notanumber"])

    def test_parse_args_format_default(self):
        """parse_args([]) defaults to format='manpage'."""
        ns = parse_args([])
        assert ns.format == "manpage"

    def test_parse_args_format_markdown(self):
        """parse_args(['--format', 'markdown']) sets format='markdown'."""
        ns = parse_args(["--format", "markdown"])
        assert ns.format == "markdown"

    def test_parse_args_format_manpage(self):
        """parse_args(['--format', 'manpage']) sets format='manpage'."""
        ns = parse_args(["--format", "manpage"])
        assert ns.format == "manpage"


# ═══════════════════════════════════════════════════════════════════════════
# build_page tests
# ═══════════════════════════════════════════════════════════════════════════


class TestBuildPage:
    def test_build_page_returns_strings(self):
        """build_page returns a list of 1 string."""
        result = build_page("hello", "merge", "branch", None, False, 1)
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], str)

    def test_build_page_count(self):
        """build_page returns a list of 3 strings when count=3."""
        result = build_page("hello", "merge", "branch", None, False, 3)
        assert isinstance(result, list)
        assert len(result) == 3
        assert all(isinstance(s, str) for s in result)

    def test_build_page_seed_determinism(self):
        """Two calls with same args produce same output."""
        a = build_page("hello", "merge", "branch", None, False, 1)
        b = build_page("hello", "merge", "branch", None, False, 1)
        assert a == b

    def test_build_page_different_seeds(self):
        """Two calls with different seeds can produce different output.

        We test several seed pairs and verify at least one differs,
        since random generation could produce the same output by chance.
        """
        outputs = set()
        for seed in ["alpha", "beta", "gamma", "delta", "epsilon"]:
            result = build_page(seed, "merge", "branch", None, False, 1)
            outputs.add(tuple(result))
        assert len(outputs) > 1, (
            "All seeds produced identical output — "
            "different seeds should produce variation"
        )

    def test_build_page_different_commands(self):
        """Multiple pages should have different command names when verb/noun are None."""
        count = 5
        result = build_page("hello", None, None, None, False, count)
        # Extract command names from header lines
        names = set()
        for page in result:
            match = re.search(r"GIT-([A-Z0-9-]+)\(1\)", page)
            if match:
                names.add(match.group(1))
        assert len(names) == count, "All pages have the same command name"

    def test_build_page_name_override(self):
        """Output includes the overridden name in the NAME section."""
        result = build_page(
            "hello",
            "merge",
            "branch",
            "git-override",
            False,
            1,
        )
        assert "git-override" in result[0]

    def test_build_page_brief_mode(self):
        """Brief mode output is a single line with no section headers."""
        result = build_page("hello", "merge", "branch", None, True, 1)
        text = result[0]
        # No blank lines (no double-newline indicating blank line)
        assert "\n\n" not in text
        # Should not contain common section headers
        assert "NAME" not in text
        assert "SYNOPSIS" not in text
        assert "DESCRIPTION" not in text
        assert "OPTIONS" not in text

    def test_build_page_brief_format(self):
        """Brief mode output includes command name and capitalized first letter."""
        result = build_page("hello", "merge", "branch", None, True, 1)
        text = result[0]
        # Should start with command name
        assert text.startswith("git-merge-branch - ")
        # First letter after the prefix should be uppercase
        desc = text[len("git-merge-branch - ") :]
        assert desc[0].isupper()

    def test_build_page_markdown_format(self):
        """Markdown format output uses # headers."""
        result = build_page(
            "hello", "merge", "branch", None, False, 1, format="markdown"
        )
        text = result[0]
        assert "# git-merge-branch(1)" in text
        assert "## NAME" in text
        assert "## DESCRIPTION" in text

    def test_build_page_markdown_vs_manpage(self):
        """Same seed, different formats produce different output structure."""
        result_md = build_page(
            "hello", "merge", "branch", None, False, 1, format="markdown"
        )
        result_man = build_page(
            "hello", "merge", "branch", None, False, 1, format="manpage"
        )
        # Markdown should have # headers, manpage should not
        assert "# git-merge-branch(1)" in result_md[0]
        assert "# git-merge-branch(1)" not in result_man[0]


# ═══════════════════════════════════════════════════════════════════════════
# Snapshot test
# ═══════════════════════════════════════════════════════════════════════════

SNAPSHOT_DIR = Path(__file__).parent / "snapshots"


class TestSnapshot:
    def test_seed_hello_snapshot(self):
        """Full page output with seed 'hello' matches golden snapshot.

        Date lines in the footer are stripped before comparison to avoid
        flaky failures when the date changes.
        """
        import re

        result = build_page("hello", "merge", "branch", None, False, 1)
        snapshot_path = SNAPSHOT_DIR / "seed_hello.md"

        # If snapshot doesn't exist, create it (first run)
        if not snapshot_path.exists():
            SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
            snapshot_path.write_text(result[0])
            pytest.fail(f"Created snapshot file: {snapshot_path}")

        expected = snapshot_path.read_text()

        # Strip date lines (footer) before comparison to avoid flaky failures
        date_pattern = re.compile(r"\d{4}-\d{2}-\d{2}")
        result_stripped = "\n".join(
            line for line in result[0].split("\n") if not date_pattern.search(line)
        )
        expected_stripped = "\n".join(
            line for line in expected.split("\n") if not date_pattern.search(line)
        )
        assert result_stripped == expected_stripped, (
            f"Snapshot mismatch.\nGot: {result_stripped!r}\n"
            f"Expected: {expected_stripped!r}"
        )

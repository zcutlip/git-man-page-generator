import argparse
import hashlib
import os
import random
import sys

from git_man_gen.formatter import format_page, format_page_markdown
from git_man_gen.grammar import create_parser


def hash_seed(seed: str) -> int:
    """Hash a seed string to a deterministic int32."""
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    # Take first 4 bytes as big-endian unsigned int
    return int.from_bytes(digest[:4], byteorder="big")


def parse_args(argv: list[str]) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Generate git man pages")
    parser.add_argument(
        "--seed", default=None, help="Random seed for deterministic output"
    )
    parser.add_argument(
        "--brief",
        action="store_true",
        default=False,
        help="Output brief descriptions only",
    )
    parser.add_argument("--command", default=None, help="Command to generate pages for")
    parser.add_argument(
        "--count", type=int, default=1, help="Number of pages to generate"
    )
    parser.add_argument(
        "-o", "--output-dir", default=None, help="Output directory (use '-' for stdout)"
    )
    parser.add_argument("--name", default=None, help="Override the page name")
    parser.add_argument(
        "--format",
        choices=["manpage", "markdown"],
        default="manpage",
        help="Output format (default: manpage)",
    )
    return parser.parse_args(argv)


def build_page(
    seed: str,
    command_verb: str | None,
    command_noun: str | None,
    name: str | None,
    brief: bool,
    count: int,
    format: str = "manpage",
) -> list[str]:
    """Generate man page content.

    Returns a list of markdown strings, one per page.
    """
    pages = []

    for i in range(count):
        page_seed = f"{seed}-{i}"
        seed_int = hash_seed(page_seed)
        parser = create_parser(seed=seed_int)
        verb = (
            command_verb if command_verb is not None else parser.render("verb.common")
        )
        noun = command_noun if command_noun is not None else parser.render("noun.git")
        parser.set_variable("$command-verb", verb)
        parser.set_variable("$command-noun", noun)

        if brief:
            desc = parser.render("command-description")
            page_name = f"git-{verb}-{noun}"
            desc = desc[0].upper() + desc[1:] if desc else desc
            pages.append(f"{page_name} - {desc}")
        else:
            page_name = name if name is not None else f"git-{verb}-{noun}"

            description = parser.render("command-description")

            paragraphs = [
                parser.render("paragraph") for _ in range(random.randint(1, 2))
            ]

            options = []
            for _ in range(2):
                opt_name = parser.render("command-option-raw")
                opt_desc = parser.render("option-description")
                options.append((opt_name, opt_desc))

            see_also: list[str] = []

            if format == "markdown":
                page_content = format_page_markdown(
                    page_name, description, paragraphs, options, see_also
                )
            else:
                page_content = format_page(
                    page_name, description, paragraphs, options, see_also
                )
            pages.append(page_content)

    return pages


def main(argv: list[str] | None = None) -> None:
    """CLI entry point."""
    args = parse_args(argv if argv is not None else sys.argv[1:])

    # Determine seed
    if args.seed is not None:
        seed = args.seed
    else:
        seed = str(random.randrange(2**32))

    # Always print seed to stderr
    print(f"Seed: {seed}", file=sys.stderr)

    # Parse command
    if args.command is not None:
        parts = args.command.split("-")
        # Expected format: git-verb-noun (or git-verb-compound-noun)
        # Skip 'git' prefix, first part is verb, rest is noun
        if len(parts) >= 3 and parts[0] == "git":
            command_verb = parts[1]
            command_noun = "-".join(parts[2:])
        else:
            print(
                f"Error: command must be in format git-verb-noun, got: {args.command}",
                file=sys.stderr,
            )
            sys.exit(1)
    else:
        command_verb = None
        command_noun = None

    # Build pages
    pages = build_page(
        seed, command_verb, command_noun, args.name, args.brief, args.count, args.format
    )

    # Output
    if args.output_dir == "-" or (args.output_dir is None and args.count == 1):
        # Write to stdout
        for page in pages:
            print(page)
    else:
        # Write to files
        out_dir = args.output_dir if args.output_dir is not None else "."
        os.makedirs(out_dir, exist_ok=True)
        for i, page in enumerate(pages, 1):
            filepath = os.path.join(out_dir, f"page_{i}.md")
            with open(filepath, "w") as f:
                f.write(page)
            print(f"Wrote {filepath}", file=sys.stderr)

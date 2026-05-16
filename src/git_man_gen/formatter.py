"""Convert rendered Baba output into git man-page format."""

from datetime import date

from git_man_gen import __version__


def _format_header(name: str) -> str:
    """Format the man page header line."""
    upper = name.upper().replace("-", "-")  # keep hyphens
    left = f"{upper}(1)"
    center = "Git Manual"
    right = f"{upper}(1)"
    # Total width 78, center the middle text
    padding = 78 - len(left) - len(center) - len(right)
    left_pad = padding // 2
    right_pad = padding - left_pad
    return f"{left}{' ' * left_pad}{center}{' ' * right_pad}{right}"


def _format_footer(name: str) -> str:
    """Format the man page footer line."""
    upper = name.upper()
    left = f"Git {__version__}"
    center = date.today().isoformat()
    right = f"{upper}(1)"
    # Total width 78
    padding = 78 - len(left) - len(center) - len(right)
    left_pad = padding // 2
    right_pad = padding - left_pad
    return f"{left}{' ' * left_pad}{center}{' ' * right_pad}{right}"


def _wrap_text(text: str, indent: int = 7, width: int = 78) -> str:
    """Wrap text to fit within width, with given indent on each line."""
    prefix = " " * indent
    available = width - indent
    words = text.split()
    lines = []
    current = ""
    for word in words:
        if current and len(current) + 1 + len(word) <= available:
            current += " " + word
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return "\n".join(prefix + line for line in lines)


def format_page(
    name: str,
    description: str,
    paragraphs: list[str],
    options: list[tuple[str, str]],
    see_also: list[str],
) -> str:
    """Produce a git man-page style document."""
    lines: list[str] = []

    # Header
    lines.append(_format_header(name))
    lines.append("")

    # NAME
    lines.append("NAME")
    lines.append(_wrap_text(f"{name} - {description}"))
    lines.append("")

    # SYNOPSIS
    lines.append("SYNOPSIS")
    lines.append(_wrap_text(name))
    lines.append("")

    # DESCRIPTION
    lines.append("DESCRIPTION")
    if paragraphs:
        for para in paragraphs:
            lines.append(_wrap_text(para))
            lines.append("")

    # OPTIONS
    if options:
        lines.append("OPTIONS")
        for opt_name, opt_desc in options:
            clean_name = opt_name.lstrip("-")
            lines.append(f"       --{clean_name}")
            lines.append(_wrap_text(opt_desc, indent=11))
            lines.append("")

    # SEE ALSO
    if see_also:
        lines.append("SEE ALSO")
        for ref in see_also:
            lines.append(f"       {ref}")
        lines.append("")

    # GIT footer
    lines.append("GIT")
    lines.append("       Part of the git(1) suite")
    lines.append("")
    lines.append(_format_footer(name))

    return "\n".join(lines) + "\n"


def _wrap_markdown(text: str, width: int = 80) -> str:
    """Wrap Markdown text to fit within width, preserving inline formatting."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        if current and len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return "\n".join(lines)


def format_page_markdown(
    name: str,
    description: str,
    paragraphs: list[str],
    options: list[tuple[str, str]],
    see_also: list[str],
) -> str:
    """Produce a proper Markdown document with # headers.

    Looks good both as raw source in an editor and when rendered
    by a browser or Markdown viewer.
    """
    lines: list[str] = []

    # Title
    lines.append(f"# {name}(1)")
    lines.append("")

    # NAME
    lines.append("## NAME")
    lines.append("")
    lines.append(f"`{name}` - {description}")
    lines.append("")

    # SYNOPSIS
    lines.append("## SYNOPSIS")
    lines.append("")
    lines.append(f"`{name}`")
    lines.append("")

    # DESCRIPTION
    lines.append("## DESCRIPTION")
    lines.append("")
    if paragraphs:
        for para in paragraphs:
            lines.append(_wrap_markdown(para))
            lines.append("")

    # OPTIONS
    if options:
        lines.append("## OPTIONS")
        lines.append("")
        for opt_name, opt_desc in options:
            clean_name = opt_name.lstrip("-")
            lines.append(f"- `--{clean_name}`: {opt_desc}")
        lines.append("")

    # SEE ALSO
    if see_also:
        lines.append("## SEE ALSO")
        lines.append("")
        for ref in see_also:
            lines.append(f"- `{ref}`")
        lines.append("")

    # Footer
    lines.append("---")
    lines.append(f"*Git {__version__} • {date.today().isoformat()} • {name}(1)*")

    return "\n".join(lines) + "\n"

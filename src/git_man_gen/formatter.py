"""Convert rendered Baba output into clean Markdown man-page format."""

import re


def html_to_text(raw: str) -> str:
    """Convert simple HTML tags to Markdown equivalents."""
    result = re.sub(r'<code>(.*?)</code>', r'`\1`', raw, flags=re.DOTALL)
    result = re.sub(r'<i>(.*?)</i>', r'*\1*', result, flags=re.DOTALL)
    return result


def format_page(
    name: str,
    description: str,
    paragraphs: list[str],
    options: list[tuple[str, str]],
    see_also: list[str],
) -> str:
    """Produce a full Markdown man-page style document."""
    sections: list[str] = []

    # NAME
    sections.append(f"NAME\n----\n{name} - {html_to_text(description)}")

    # SYNOPSIS
    sections.append(f"SYNOPSIS\n--------\n{name}")

    # DESCRIPTION
    desc_body = "\n\n".join(paragraphs) if paragraphs else ""
    sections.append(f"DESCRIPTION\n-----------\n{desc_body}")

    # OPTIONS (skip if empty)
    if options:
        opt_lines: list[str] = []
        for opt_name, opt_desc in options:
            opt_lines.append(f"--{opt_name.lstrip('-')}")
            opt_lines.append(f"    {html_to_text(opt_desc)}")
        sections.append(f"OPTIONS\n-------\n" + "\n\n".join(opt_lines))

    # SEE ALSO (skip if empty)
    if see_also:
        sections.append(f"SEE ALSO\n--------\n" + "\n".join(see_also))

    return "\n\n".join(sections)

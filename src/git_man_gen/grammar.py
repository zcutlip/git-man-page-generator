"""
Grammar factory — creates configured Parser instances for the git-manual grammar.
"""

import json
import random
from importlib import resources

from git_man_gen.engine import Grammar, Parser
from git_man_gen.transforms import TRANSFORMS


def create_parser(seed: int | None = None) -> Parser:
    """Create a Parser pre-loaded with the git-manual grammar and transforms.

    Args:
        seed: Optional random seed for reproducible output.
              When None, uses Python's current random state.

    Returns:
        A Parser bound to the 'git-manual' grammar.
    """
    if seed is not None:
        random.seed(seed)

    # Register common transforms (accessible by name via require())
    Grammar("common").add_transforms(TRANSFORMS)

    git_manual = Grammar("git-manual", ref_tags=("{", "}"), alt_tags=("[", "]"))
    git_manual.require("common")

    with resources.files("git_man_gen.data").joinpath("grammar.json").open() as f:
        grammar_data = json.load(f)
    git_manual.add_grammar(grammar_data)

    return Parser("git-manual")

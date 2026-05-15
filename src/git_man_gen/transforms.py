"""
Word transforms — conjugation, pluralization, article prefixing.

Port of common.js and constantify from git-manual.js.
All rules are exact 1:1 ports of the JS regex patterns.
"""

import re
from functools import partial


def _replace_regexp(rules: list[tuple[str, str]], s: str) -> str:
    """Apply the first matching regex rule from a list of (pattern, replacement) pairs."""
    for pattern, replacement in rules:
        if re.search(pattern, s, re.IGNORECASE):
            return re.sub(pattern, replacement, s, count=1, flags=re.IGNORECASE)
    return s


# ---------------------------------------------------------------------------
# Rule tables (from common.js)
# ---------------------------------------------------------------------------

PAST_RULES: list[tuple[str, str]] = [
    # exceptions
    (r'^((re)?set)$', r'\1'),            # set/reset → unchanged
    (r'^(send)$', r'sent'),
    (r'^(show)$', r'shown'),
    (r'^(checkout)$', r'checked out'),
    # general rules
    (r'(.*[^aeiouy][aeiouy])([bcdfglmpstvz])$', r'\1\2\2ed'),  # CVC doubling
    (r'(.*)e$', r'\1ed'),                                 # silent-e
    (r'(.*)y$', r'\1ied'),                                # y → ied
    (r'(.*)', r'\1ed'),                                   # default -ed
]

PRESENT_RULES: list[tuple[str, str]] = [
    # exceptions
    (r'^(checkout)$', r'checks out'),
    # general rules
    (r'(.*)ex$', r'\1exes'),                               # -x → -xes
    (r'(.*)([^aeo])y$', r'\1\2ies'),                       # cons+y → -ies
    (r'(.*)([sc]h|s)$', r'\1\2es'),                        # s/sh/ch/x/z → -es
    (r'(.*)', r'\1s'),                                     # default -s
]

PRESENT_PARTICIPLE_RULES: list[tuple[str, str]] = [
    # exceptions
    (r'^(checkout)$', r'checking out'),
    # general rules
    (r'(.*[^aeiouy][aeiouy])([bcdfglmpstvz])$', r'\1\2\2ing'),  # CVC doubling
    (r'(.*)e$', r'\1ing'),                                 # silent-e
    (r'(.*)$', r'\1ing'),                                  # default -ing
]

PLURAL_RULES: list[tuple[str, str]] = [
    # exceptions
    (r'(.*)man$', r'\1men'),                               # man → men
    (r'^(womyn)$', r'wymyn'),                               # deliberate joke
    (r'^(person)$', r'people'),
    # general rules
    (r'(.*)ife$', r'\1ives'),                               # life→lives, wife→wives
    (r'(.*)ex$', r'\1ices'),                                # index→indices
    (r'(.*)([^aeiou])y$', r'\1\2ies'),                      # cons+y → -ies
    (r'(.*)([sc]h|s)$', r'\1\2es'),                         # s/sh/ch/x/z → -es
    (r'(.*)', r'\1s'),                                      # default -s
]

ADJECTIVE_ITY_RULES: list[tuple[str, str]] = [
    (r'(.*)eme$', r'\1emacy'),                              # supreme → supremacy
    (r'(.*)([ia])ble$', r'\1\2bility'),                     # able/ible → ability/ibility
    (r'(.*)([tv])e$', r'\1\2eness'),                        # -te/-ve → -teness/-veness
    (r'(.*)[aeiouy]$', r'\1ity'),                           # vowel-end → -ity
    (r'(.*)$', r'\1ity'),                                   # default -ity
]

ADJECTIVE_LY_RULES: list[tuple[str, str]] = [
    (r'(.*)ic$', r'\1ically'),                              # basic → basically
    (r'(.*)e$', r'\1ely'),                                  # silent-e → drop e, add -ely
    (r'(.*)[aeiouy]$', r'\1ly'),                            # vowel-end → drop vowel, add -ly
    (r'(.*)$', r'\1ly'),                                    # default -ly
]


# ---------------------------------------------------------------------------
# Standalone transforms (not regex-based)
# ---------------------------------------------------------------------------

def prepend_an(s: str) -> str:
    """Prefix with 'a ' or 'an ' based on first letter's vowel status."""
    if s and s[0].lower() in 'aeiou':
        return 'an ' + s
    return 'a ' + s


def uppercase_first(s: str) -> str:
    """Capitalize the first character."""
    if not s:
        return s
    return s[0].upper() + s[1:]


def constantify(s: str) -> str:
    """Uppercase and replace non-alphanumeric characters with underscores.

    Example: 'new_branch' → 'NEW_BRANCH', 'format-patch' → 'FORMAT_PATCH'
    """
    return re.sub(r'[^a-z0-9]', '_', s, flags=re.IGNORECASE).upper()


# ---------------------------------------------------------------------------
# Transform registry (nested dict matching the JS structure)
# ---------------------------------------------------------------------------

TRANSFORMS: dict = {
    '__common__': {
        'prepend-an': prepend_an,
        'uppercase-first': uppercase_first,
        'uppercase': str.upper,
        'lowercase': str.lower,
        'constantify': constantify,
    },
    'verb': {
        'tense': {
            'past': partial(_replace_regexp, PAST_RULES),
            'present': partial(_replace_regexp, PRESENT_RULES),
            'present-participle': partial(_replace_regexp, PRESENT_PARTICIPLE_RULES),
            # past_participle delegates to past tense (same rules per JS)
            'past-participle': partial(_replace_regexp, PAST_RULES),
        },
        '-ize': partial(_replace_regexp, [
            (r'(.*)[aeiouy]$', r'\1ize'),
            (r'(.*)$', r'\1ize'),
        ]),
    },
    'noun': {
        'plural': partial(_replace_regexp, PLURAL_RULES),
    },
    'adjective': {
        '-ity': partial(_replace_regexp, ADJECTIVE_ITY_RULES),
        '-ly': partial(_replace_regexp, ADJECTIVE_LY_RULES),
    },
}

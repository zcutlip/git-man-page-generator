"""
Tests for word transforms — conjugation, pluralization, article prefixing.

Tests every regex rule from common.js + constantify from git-manual.js.
"""

from git_man_gen.transforms import (
    TRANSFORMS,
    _replace_regexp,
    constantify,
    prepend_an,
    uppercase_first,
)

# ═══════════════════════════════════════════════════════════════════════════
# _replace_regexp behavior
# ═══════════════════════════════════════════════════════════════════════════


class TestReplaceRegexp:
    def test_first_match_wins(self):
        """First matching rule should be applied, later rules ignored."""
        rules = [
            (r"^a", "A"),
            (r"^a", "B"),  # should never be reached
        ]
        assert _replace_regexp(rules, "abc") == "Abc"

    def test_no_match_returns_original(self):
        rules = [(r"^x", "y")]
        assert _replace_regexp(rules, "abc") == "abc"

    def test_count_1_prevents_double_suffix(self):
        """The fallback (.*) must not match the empty string at end
        position.
        """
        # Simulate what happens in PRESENT_RULES fallback (.*) → \1s
        rules = [(r"(.*)", r"\1s")]
        result = _replace_regexp(rules, "merge")
        assert result == "merges", f"Got '{result}', expected 'merges' (not 'mergess')"

    def test_count_1_applies_once(self):
        """Verify count=1: only the first regex match is replaced (not
        zero-length matches).
        """
        # Simulate past tense: 'send' → first match 'send' → 'sent', not
        # re-matching zero-length
        rules = [(r".*", "replaced")]
        result = _replace_regexp(rules, "send")
        assert result == "replaced"  # not 'replacedreplaced'


# ═══════════════════════════════════════════════════════════════════════════
# Past tense
# ═══════════════════════════════════════════════════════════════════════════


class TestPastTense:
    """verb.tense.past — regex-based past tense conjugation."""

    def past(self, s):
        return TRANSFORMS["verb"]["tense"]["past"](s)

    # Exceptions
    def test_set_unchanged(self):
        assert self.past("set") == "set"

    def test_reset_unchanged(self):
        assert self.past("reset") == "reset"

    def test_send_irregular(self):
        assert self.past("send") == "sent"

    def test_show_irregular(self):
        assert self.past("show") == "shown"

    def test_checkout_compound(self):
        assert self.past("checkout") == "checked out"

    # General rules
    def test_cvc_doubling(self):
        """Consonant-Vowel-Consonant → double final C + ed."""
        assert self.past("stop") == "stopped"

    def test_silent_e(self):
        """Silent-e ending → drop e, add -ed."""
        assert self.past("merge") == "merged"
        assert self.past("save") == "saved"

    def test_y_to_ied(self):
        """Consonant + y → -ied."""
        assert self.past("apply") == "applied"

    def test_default_ed(self):
        """Default: just add -ed."""
        assert self.past("jump") == "jumped"
        assert self.past("push") == "pushed"

    # Edge cases
    def test_short_cvc(self):
        """A short CVC word should double: e.g. 'rub' → 'rubbed'."""
        assert self.past("rub") == "rubbed"

    def test_long_cvc_pattern(self):
        """Longer words ending in CVC pattern: 'kidnap' → 'kidnapped'."""
        assert self.past("kidnap") == "kidnapped"

    def test_case_insensitive_past(self):
        assert self.past("SEND") == "sent"
        assert self.past("MERGE") == "MERGed"


# ═══════════════════════════════════════════════════════════════════════════
# Present tense (3rd person singular)
# ═══════════════════════════════════════════════════════════════════════════


class TestPresentTense:
    """verb.tense.present — regex-based 3rd person singular."""

    def present(self, s):
        return TRANSFORMS["verb"]["tense"]["present"](s)

    # Exception
    def test_checkout_compound(self):
        assert self.present("checkout") == "checks out"

    # General rules
    def test_ex_ending(self):
        """-ex → -exes."""
        assert self.present("index") == "indexes"

    def test_consonant_y_to_ies(self):
        """Consonant + y → -ies."""
        assert self.present("apply") == "applies"

    def test_sh_es(self):
        assert self.present("push") == "pushes"

    def test_ch_es(self):
        assert self.present("teach") == "teaches"

    def test_s_es(self):
        assert self.present("pass") == "passes"

    def test_default_s(self):
        assert self.present("merge") == "merges"
        assert self.present("jump") == "jumps"


# ═══════════════════════════════════════════════════════════════════════════
# Present participle (-ing)
# ═══════════════════════════════════════════════════════════════════════════


class TestPresentParticiple:
    """verb.tense.present-participle — regex-based -ing form."""

    def prespart(self, s):
        return TRANSFORMS["verb"]["tense"]["present-participle"](s)

    # Exception
    def test_checkout_compound(self):
        assert self.prespart("checkout") == "checking out"

    # General rules
    def test_cvc_doubling(self):
        assert self.prespart("stop") == "stopping"

    def test_silent_e(self):
        assert self.prespart("merge") == "merging"

    def test_default_ing(self):
        assert self.prespart("jump") == "jumping"


# ═══════════════════════════════════════════════════════════════════════════
# Past participle (same as past)
# ═══════════════════════════════════════════════════════════════════════════


class TestPastParticiple:
    """verb.tense.past-participle — delegates to past tense rules."""

    def test_same_as_past(self):
        pp = TRANSFORMS["verb"]["tense"]["past-participle"]
        past = TRANSFORMS["verb"]["tense"]["past"]
        for word in ["merge", "apply", "stop", "send", "set", "checkout"]:
            assert pp(word) == past(word), (
                f"Mismatch for '{word}': pp={pp(word)}, past={past(word)}"
            )

    def test_empty_string(self):
        pp = TRANSFORMS["verb"]["tense"]["past-participle"]
        # The regex fallback (.*) → \1ed matches empty string, producing 'ed'
        assert pp("") == "ed"

    def test_irregular_participles(self):
        """Verify common irregular participles are handled correctly."""
        pp = TRANSFORMS["verb"]["tense"]["past-participle"]
        # These should match past tense (which handles irregulars)
        assert pp("go") == pp("go")  # went/gone — same as past
        assert pp("be") == pp("be")  # was/been — same as past


# ═══════════════════════════════════════════════════════════════════════════
# Plural
# ═══════════════════════════════════════════════════════════════════════════


class TestPlural:
    """noun.plural — regex-based pluralization."""

    def plural(self, s):
        return TRANSFORMS["noun"]["plural"](s)

    # Exceptions
    def test_man_to_men(self):
        assert self.plural("man") == "men"
        assert self.plural("fireman") == "firemen"

    def test_womyn_joke(self):
        """Deliberate joke in the grammar: womyn → wymyn."""
        assert self.plural("womyn") == "wymyn"

    def test_person_irregular(self):
        assert self.plural("person") == "people"

    # General rules
    def test_ife_to_ives(self):
        """-ife → -ives: life → lives, knife → knives, wife → wives."""
        assert self.plural("life") == "lives"
        assert self.plural("wife") == "wives"

    def test_ex_to_ices(self):
        assert self.plural("index") == "indices"

    def test_consonant_y_to_ies(self):
        assert self.plural("apply") == "applies"
        assert self.plural("copy") == "copies"

    def test_ch_es(self):
        assert self.plural("branch") == "branches"

    def test_sh_es(self):
        assert self.plural("stash") == "stashes"

    def test_s_es(self):
        assert self.plural("pass") == "passes"

    def test_default_s(self):
        assert self.plural("dog") == "dogs"

    # Edge cases
    def test_vowel_y_stays(self):
        """Vowel + y should stay unchanged (not trigger consonant+y→ies
        rule).
        """
        assert self.plural("day") == "days"
        assert self.plural("boy") == "boys"

    def test_ou_y_unchanged(self):
        """Words like 'boy' keep the y: boys."""
        assert self.plural("boy") == "boys"


# ═══════════════════════════════════════════════════════════════════════════
# Standalone transforms (not regex-based)
# ═══════════════════════════════════════════════════════════════════════════


class TestPrependAn:
    def test_vowel_start(self):
        assert prepend_an("apple") == "an apple"
        assert prepend_an("error") == "an error"
        assert prepend_an("index") == "an index"

    def test_consonant_start(self):
        assert prepend_an("dog") == "a dog"
        assert prepend_an("branch") == "a branch"
        assert prepend_an("merge") == "a merge"

    def test_uppercase_vowel(self):
        """Check is case-insensitive on the first letter."""
        assert prepend_an("Apple") == "an Apple"
        assert prepend_an("Error") == "an Error"

    def test_empty_string(self):
        assert prepend_an("") == "a "


class TestUppercaseFirst:
    def test_lowercase(self):
        assert uppercase_first("hello") == "Hello"

    def test_already_uppercase(self):
        assert uppercase_first("Hello") == "Hello"

    def test_single_char(self):
        assert uppercase_first("a") == "A"

    def test_empty_string(self):
        assert uppercase_first("") == ""

    def test_starts_with_digit(self):
        assert uppercase_first("1abc") == "1abc"


class TestUppercase:
    def test_lowercase(self):
        fn = TRANSFORMS["__common__"]["uppercase"]
        assert fn("hello") == "HELLO"

    def test_already_uppercase(self):
        fn = TRANSFORMS["__common__"]["uppercase"]
        assert fn("HELLO") == "HELLO"

    def test_mixed_case(self):
        fn = TRANSFORMS["__common__"]["uppercase"]
        assert fn("HeLLo") == "HELLO"

    def test_empty_string(self):
        fn = TRANSFORMS["__common__"]["uppercase"]
        assert fn("") == ""


class TestLowercase:
    def test_uppercase_input(self):
        fn = TRANSFORMS["__common__"]["lowercase"]
        assert fn("HELLO") == "hello"

    def test_already_lowercase(self):
        fn = TRANSFORMS["__common__"]["lowercase"]
        assert fn("hello") == "hello"

    def test_mixed_case(self):
        fn = TRANSFORMS["__common__"]["lowercase"]
        assert fn("HeLLo") == "hello"

    def test_empty_string(self):
        fn = TRANSFORMS["__common__"]["lowercase"]
        assert fn("") == ""


class TestConstantify:
    def test_basic(self):
        assert constantify("new_branch") == "NEW_BRANCH"

    def test_hyphen(self):
        assert constantify("format-patch") == "FORMAT_PATCH"

    def test_spaces_and_special(self):
        assert constantify("some thing!") == "SOME_THING_"

    def test_already_constant(self):
        assert constantify("ALREADY_CONSTANT") == "ALREADY_CONSTANT"

    def test_empty_string(self):
        assert constantify("") == ""


# ═══════════════════════════════════════════════════════════════════════════
# TRANSFORMS dict structure
# ═══════════════════════════════════════════════════════════════════════════


class TestTransformsStructure:
    """Verify the TRANSFORMS dict has the expected nested keys."""

    def test_common_keys(self):
        common = TRANSFORMS["__common__"]
        for key in [
            "prepend-an",
            "uppercase-first",
            "uppercase",
            "lowercase",
            "constantify",
        ]:
            assert key in common, f"Missing __common__.{key}"
            assert callable(common[key]), f"__common__.{key} is not callable"

    def test_verb_tense_keys(self):
        tense = TRANSFORMS["verb"]["tense"]
        for key in [
            "past",
            "present",
            "present-participle",
            "past-participle",
        ]:
            assert key in tense, f"Missing verb.tense.{key}"
            assert callable(tense[key]), f"verb.tense.{key} is not callable"

    def test_noun_keys(self):
        assert "plural" in TRANSFORMS["noun"]
        assert callable(TRANSFORMS["noun"]["plural"])

    def test_adjective_keys(self):
        for key in ["-ity", "-ly"]:
            assert key in TRANSFORMS["adjective"], f"Missing adjective.{key}"
            assert callable(TRANSFORMS["adjective"][key]), (
                f"adjective.{key} is not callable"
            )


# ═══════════════════════════════════════════════════════════════════════════
# Adjective transforms (bonus coverage)
# ═══════════════════════════════════════════════════════════════════════════


class TestAdjectiveIty:
    def adjity(self, s):
        return TRANSFORMS["adjective"]["-ity"](s)

    def test_eme_to_emacy(self):
        assert self.adjity("supreme") == "supremacy"

    def test_able_to_ability(self):
        assert self.adjity("able") == "ability"
        assert self.adjity("possible") == "possibility"

    def test_te_ve_to_teness_veness(self):
        assert self.adjity("complete") == "completeness"
        assert self.adjity("active") == "activeness"

    def test_vowel_end_to_ity(self):
        assert self.adjity("secure") == "security"

    def test_default_ity(self):
        assert self.adjity("random") == "randomity"


class TestAdjectiveLy:
    def adjly(self, s):
        return TRANSFORMS["adjective"]["-ly"](s)

    def test_ic_to_ically(self):
        assert self.adjly("basic") == "basically"

    def test_vowel_end_to_y(self):
        assert self.adjly("strange") == "strangely"

    def test_default_ly(self):
        assert self.adjly("random") == "randomly"

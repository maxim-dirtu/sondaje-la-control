"""Tests for the excluded-words scan (sondaje.wording, T-051)."""

import pytest

from sondaje import wording


@pytest.fixture(scope="module")
def excluded() -> wording.ExcludedWords:
    return wording.load()


def _found(excluded: wording.ExcludedWords, text: str, **kwargs: object) -> list[str]:
    return [h.found for h in excluded.scan(text, **kwargs)]  # type: ignore[arg-type]


def test_stems_words_and_phrases_match_whole_romanian_words(excluded) -> None:
    assert _found(excluded, "Sondajul a fost Manipulat.") == ["Manipulat"]
    assert _found(excluded, "institutul minte") == ["minte"]
    assert _found(excluded, "Aducem aminte; cu 3 zile înainte de vot.") == []
    assert _found(excluded, "sondaje la\n comandă") == ["la\n comandă"]
    assert _found(excluded, "comandat de un partid") == []
    # A diacritic is a letter: "înșelător" is one word, found by its stem.
    assert _found(excluded, "un rezultat înșelător") == ["înșelător"]


def test_languages_placeholders_and_tags(excluded) -> None:
    assert _found(excluded, "a false start", langs=("en",)) == []
    assert _found(excluded, "un sondaj fals", langs=("ro",)) == ["fals"]
    assert _found(excluded, "the worst house", langs=("ro",)) == []
    assert _found(excluded, "{fake} a pus {party}", placeholders=True) == []
    assert _found(excluded, '<span title="fake">ok</span>', html=True) == []


def test_cedilla_letters_are_reported_with_the_comma_below_form(excluded) -> None:
    hits = excluded.scan("Bucureşti, ţară")
    assert [(h.found, h.rule.use) for h in hits] == [("ş", "ș"), ("ţ", "ț")]
    assert excluded.scan("București, țară") == []


def test_the_file_is_checked_when_read() -> None:
    with pytest.raises(ValueError, match="lowercase"):
        wording.parse(
            'version = 1\n[[term]]\npattern = "Fake"\nmatch = "stem"\nlang = "en"\n'
            'category = "deception"\nreason = "x"\n'
        )
    with pytest.raises(ValueError, match="codepoint"):
        wording.parse(
            'version = 1\n[[character]]\nchar = "ş"\ncodepoint = "U+0219"\nuse = "ș"\n'
            'reason = "x"\n'
        )

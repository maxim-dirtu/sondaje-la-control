"""Excluded words and characters for public text (ADR-0003; docs/ux/copy-guidelines.md §6).

The list lives in ``excluded_words.toml`` next to this module, in one place for the site tests,
the pre-launch scan (T-054) and the CI scans of generated text (T-050, T-055). This module only
reads the file and finds matches; it has no word of its own.

Usage::

    from sondaje import wording

    hits = wording.load().scan(text)            # Romanian and English terms, and characters
    assert not hits, wording.describe(hits)
"""

import re
import tomllib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

MATCHES = ("stem", "word", "phrase")
LANGS = ("ro", "en", "any")
CATEGORIES = ("intent", "deception", "judgement")
LETTER = r"[^\W\d_]"
"""A letter of any alphabet, so that Romanian diacritics count as word characters."""
ALNUM = r"[^\W_]"
"""A letter or a digit: a term glued to a digit (inside a SHA-256 hash or an ID) is not a word
(T-070: ``…2bad349b…`` in a document hash on ``/surse/``)."""
PLACEHOLDER = re.compile(r"\{[^{}]*\}")
TAG = re.compile(r"<[^>]+>")
QUOTED = re.compile(
    r"<cite\b[^>]*>.*?</cite>"
    r"|<blockquote\b[^>]*\bclass=\"[^\"]*\breply-text\b[^\"]*\"[^>]*>.*?</blockquote>",
    re.IGNORECASE | re.DOTALL,
)
"""Third-party text quoted as published is not our copy, so an HTML scan leaves it out
(copy-guidelines §6): a document title, marked ``<cite>``, and a pollster's reply on its card,
quoted verbatim in ``<blockquote class="reply-text">`` (T-053 slot spec, T-052)."""


@dataclass(frozen=True)
class Term:
    pattern: str
    match: str
    lang: str
    category: str
    reason: str

    def regex(self) -> re.Pattern[str]:
        words = [re.escape(w) for w in self.pattern.split(" ")]
        body = r"\s+".join(words)
        tail = f"{LETTER}*+(?!\\d)" if self.match == "stem" else f"(?!{ALNUM})"
        return re.compile(f"(?<!{ALNUM}){body}{tail}", re.IGNORECASE)


@dataclass(frozen=True)
class Character:
    char: str
    codepoint: str
    use: str
    reason: str


@dataclass(frozen=True)
class Hit:
    """One match: the excluded term or character, the text found and where."""

    rule: Term | Character
    found: str
    start: int

    def __str__(self) -> str:
        if isinstance(self.rule, Character):
            return (
                f"{self.found!r} ({self.rule.codepoint}) at {self.start}: "
                f"use {self.rule.use!r}. {self.rule.reason}"
            )
        return f"{self.found!r} at {self.start} ({self.rule.category}): {self.rule.reason}"


class ExcludedWords:
    def __init__(
        self, terms: list[Term], characters: list[Character], allowed: list[Term] | None = None
    ) -> None:
        self.terms = terms
        self.characters = characters
        self.allowed = allowed or []
        self._compiled = [(term, term.regex()) for term in terms]
        self._allowed = [term.regex() for term in self.allowed]

    def scan(
        self,
        text: str,
        langs: tuple[str, ...] = ("ro", "en"),
        *,
        html: bool = False,
        placeholders: bool = False,
    ) -> list[Hit]:
        """Every excluded term (of ``langs`` and ``any``) and character in ``text``.

        ``html=True`` removes ``<cite>`` elements (quoted third-party text) and then the tags;
        ``placeholders=True`` removes ``{name}`` placeholders first (locale strings), since they
        are code identifiers, not copy. A term inside an allowed phrase is not reported.
        """
        if html:
            text = TAG.sub(" ", QUOTED.sub(" ", text))
        if placeholders:
            text = PLACEHOLDER.sub(" ", text)
        spans = [m.span() for regex in self._allowed for m in regex.finditer(text)]
        hits = [
            Hit(term, m.group(0), m.start())
            for term, regex in self._compiled
            if term.lang == "any" or term.lang in langs
            for m in regex.finditer(text)
            if not any(a <= m.start() and m.end() <= b for a, b in spans)
        ]
        hits += [
            Hit(char, char.char, i)
            for char in self.characters
            for i in (m.start() for m in re.finditer(re.escape(char.char), text))
        ]
        return sorted(hits, key=lambda h: h.start)


def describe(hits: list[Hit]) -> str:
    return "\n".join(str(h) for h in hits)


def parse(text: str) -> ExcludedWords:
    """Read and check the TOML of ``excluded_words.toml``."""
    raw = tomllib.loads(text)
    if raw.get("version") != 1:
        raise ValueError("excluded words: unsupported version")
    terms = []
    for item in raw.get("term", []):
        term = Term(**item)
        if term.match not in MATCHES or term.lang not in LANGS:
            raise ValueError(f"excluded words: bad match or lang in {item}")
        if term.category not in CATEGORIES:
            raise ValueError(f"excluded words: bad category in {item}")
        if term.pattern != term.pattern.lower() or not re.fullmatch(
            rf"{LETTER}+( {LETTER}+)*", term.pattern
        ):
            raise ValueError(f"excluded words: pattern must be lowercase words: {item}")
        if (" " in term.pattern) != (term.match == "phrase"):
            raise ValueError(f"excluded words: only a phrase has several words: {item}")
        terms.append(term)
    characters = [Character(**item) for item in raw.get("character", [])]
    for char in characters:
        if len(char.char) != 1 or f"U+{ord(char.char):04X}" != char.codepoint:
            raise ValueError(f"excluded words: char and codepoint differ: {char}")
    allowed = []
    for item in raw.get("allowed", []):
        pattern = item["pattern"]
        if pattern != pattern.lower() or not re.fullmatch(rf"{LETTER}+( {LETTER}+)*", pattern):
            raise ValueError(f"excluded words: pattern must be lowercase words: {item}")
        allowed.append(Term(pattern, "phrase", "any", "intent", item["reason"]))
    return ExcludedWords(terms, characters, allowed)


def load(path: Path | None = None) -> ExcludedWords:
    """The project list (``src/sondaje/excluded_words.toml``), or the file at ``path``."""
    if path is not None:
        return parse(path.read_text(encoding="utf-8"))
    return parse(resources.files("sondaje").joinpath("excluded_words.toml").read_text("utf-8"))

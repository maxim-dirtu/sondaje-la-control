"""The share-image renderer (T-055, ADR-0019 D5 and D6): layout checks, determinism, cache."""

import hashlib
import re
from pathlib import Path

import pytest

from sondaje.site import og

REPO_ROOT = Path(__file__).resolve().parents[1]

FIXTURE = og.Preview(
    kind="Constatare",
    state="Rezultat preliminar",
    headlines=("Institutul Alfa a pus constant Partidul A mai sus decât rezultatul oficial",),
    baseline="Față de rezultatul oficial (AEP/BEC, în țară)",
    footer="Date la 29 nov. 2099 · Metodologie: M-3.5",
    url="https://sondaje.example/constatari/alfa/pa/parl-2099-cd/campanie/",
    number="+3,1",
    unit="p.p.",
    c1="interval de 90%: +1,2 … +4,8 p.p.",
    visual=og.Bar(3.1, "← sub rezultat", "peste rezultat →", low=1.2, high=4.8),
)
"""Fictitious values (sharing.md: no example figure is a real result)."""
FIXTURE_SHA256 = "bc3601e26896ccecb51e62c539ae0946a003443135b1e61d0e8e66cddb338266"
"""The bytes of the fixture image with resvg-py 0.5.0 and the committed fonts. The ADR-0019 D5
spike found them identical on Windows and Linux; this test runs in both CI jobs. A change of
the fonts, of resvg-py or of the layout changes it: update it in the same commit."""


def test_fixture_image_bytes_are_pinned() -> None:
    png = og.rasterise(og.preview_svg(FIXTURE, "Sondaje la Control"))
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert hashlib.sha256(png).hexdigest() == FIXTURE_SHA256


def test_rendering_is_deterministic_and_the_cache_returns_the_same_bytes(tmp_path: Path) -> None:
    svg = og.preview_svg(FIXTURE, "Sondaje la Control")
    assert svg == og.preview_svg(FIXTURE, "Sondaje la Control")
    cache = tmp_path / "cache"
    first = og.render_images([(tmp_path / "a" / "og.png", svg)], cache)
    second = og.render_images([(tmp_path / "b" / "og.png", svg)], cache)
    assert (first.rendered, first.cached, second.rendered, second.cached) == (1, 0, 0, 1)
    fresh = og.rasterise(svg)
    assert (tmp_path / "a" / "og.png").read_bytes() == fresh
    assert (tmp_path / "b" / "og.png").read_bytes() == fresh
    assert len(fresh) <= og.MAX_BYTES


def test_a_headline_that_does_not_fit_fails_instead_of_being_cut() -> None:
    long = "Un titlu " * 30
    with pytest.raises(og.FitError, match="no headline fits"):
        og.preview_svg(
            og.Preview(**{**FIXTURE.__dict__, "headlines": (long,)}), "Sondaje la Control"
        )
    lines, _ = og.headline_lines((long, "Un titlu scurt"))
    assert lines == ["Un titlu scurt"]


LONG_HEADLINE = (
    "Cu puține sondaje, AtlasIntel pare să fi pus Călin Georgescu mai jos decât rezultatul, "
    "la Prez. 2024, turul 1 (anulat)"
)
"""The headline that made the build fail once T-070 brought the annulled round in."""


def test_a_long_headline_takes_three_lines_and_keeps_every_word() -> None:
    lines, size, _ = og.headline_layout((LONG_HEADLINE,))
    assert len(lines) == 3 and size == 48  # the minimum size of sharing.md §8.2
    assert " ".join(lines) == LONG_HEADLINE  # nothing cut: the hedge and "(anulat)" stay
    preview = og.Preview(
        **{
            **FIXTURE.__dict__,
            "state": "Rezultat preliminar \u00b7 puține sondaje",
            "headlines": (LONG_HEADLINE,),
            "number": "\u22124,2",
            "c1": "interval de 90%: \u22126,0 … \u22122,4 p.p.",
            "visual": og.Bar(-4.2, "← sub rezultat", "peste rezultat →", low=-6.0, high=-2.4),
            "low_certainty": True,
        }
    )
    svg = og.preview_svg(preview, "Sondaje la Control")
    for text in ("(anulat)", "Cu puține sondaje,", preview.c1, preview.state):
        assert text in svg
    assert og.rasterise(svg) == og.rasterise(og.preview_svg(preview, "Sondaje la Control"))
    # Two-line headlines keep their layout (and the pinned bytes above).
    assert og.headline_layout(FIXTURE.headlines)[0] == og.headline_lines(FIXTURE.headlines)[0]


def test_only_the_printed_url_is_shortened() -> None:
    url = "https://sondaje-la-control.pages.dev/constatari/atlasintel/george-simion/pres-2025-r1/campanie/"
    printed = og.url_line(url)
    assert printed.startswith("sondaje-la-control.pages.dev/constatari/")
    assert printed.endswith("/\u2026/") and og.text_width(printed, og.BAND_SIZE) <= og.CONTENT
    assert og.url_line("https://sondaje.example/alegeri/pres-2025-r1/") == (
        "sondaje.example/alegeri/pres-2025-r1/"
    )


def test_romanian_letters_and_symbols_have_glyphs() -> None:
    text = "ȘșȚțĂăÂâÎî ≈ … \u2212 „ ” ← → · \u2013"
    for family, weight in og.FONT_FILES:
        assert og.missing_glyphs(text, family, weight) == []


def test_colours_match_the_design_tokens() -> None:
    tokens = (REPO_ROOT / "docs" / "ux" / "mockups" / "tokens.css").read_text(encoding="utf-8")
    values = dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{6})", tokens))
    assert {k: values[k].lower() for k in og.COLOURS} == og.COLOURS

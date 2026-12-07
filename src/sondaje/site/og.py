"""Share images: SVG written in Python, rasterised with resvg (ADR-0019 D5, D6; T-055).

A preview image (``og.png``, 1200 x 630 px, sharing.md §8) is described by a :class:`Preview`: the
texts and one visual, all taken from ``build/`` by :mod:`sondaje.site.previews`. This module
only lays them out and draws them; it computes no metric.

- **SVG first.** :func:`preview_svg` writes the image as SVG with the layout of sharing.md §8.1
  (top bar with the C2 state label, a serif headline of at most two lines, one visual with its
  uncertainty line C1, and the caveat band with C3, C4 and C5) and the minimum text sizes of
  §8.2. T-056 builds its export images (``chart.png``, ``chart.svg``) on the same
  :class:`Canvas`, fonts and :func:`rasterise`.
- **Fonts.** Only the committed files of ``fonts/`` are used (``skip_system_fonts=True``), so
  no system font can change the output; fontTools measures text widths to wrap the headline.
  A headline that does not fit two lines fails the build (:class:`FitError`): it is never
  truncated (ADR-0019 D5). Family names with a digit are quoted (``'Source Serif 4'``).
- **Deterministic bytes.** The SVG text is built from fixed-precision numbers, and the PNG is
  a pure function of the SVG, the resvg version and the font files. :func:`renderer_id` names
  the last two, so the content-addressed cache of :func:`render_images` can skip an image
  whose SVG has not changed; ``tests/test_og.py`` pins the hash of a fixture image.
"""

import concurrent.futures
import hashlib
import os
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from functools import cache
from importlib import metadata, resources
from pathlib import Path
from xml.sax.saxutils import escape

import resvg_py
from fontTools.ttLib import TTFont

WIDTH, HEIGHT = 1200, 630
"""The Open Graph size (sharing.md §4.3, §8)."""
MAX_BYTES = 300_000
"""``og.png`` limit (sharing.md §14 point 3: WhatsApp drops larger previews)."""
MARGIN = 56

# --- sizes (sharing.md §8.2: minimum on the canvas) -----------------------------------------------
NUMBER_SIZE = 132
"""Big number (minimum 120)."""
MIN_NUMBER_SIZE = 120
HEADLINE_SIZES: tuple[int, ...] = (52, 48)
"""Serif headline: tried in this order; 48 is the minimum."""
STATE_SIZE = 36
"""C2 state label and the C1 uncertainty line (minimum 36)."""
BAND_SIZE = 34
"""Caveat band, C3 to C5 (minimum 34)."""
LABEL_SIZE = 32
"""The axis words of a bar."""
ROW_SIZE = 30
"""Row labels of the small grid and of the dot rows (house names), and their values."""
ROW_PITCH = 36
"""Up to four rows fit between the headline and the C1 line."""
MAX_HEADLINE_LINES = 2

# --- colours of docs/ux/mockups/tokens.css (a test compares them with the file) -------------------
COLOURS: dict[str, str] = {
    "--color-surface": "#ffffff",
    "--color-surface-sunken": "#eef0f3",
    "--color-border": "#dde1e6",
    "--color-border-strong": "#b8bfc8",
    "--color-gridline": "#e9ecef",
    "--color-text": "#1a1f29",
    "--color-text-muted": "#4e5866",
    "--color-text-subtle": "#5f6875",
    "--color-over": "#2e6db4",
    "--color-over-strong": "#1f5594",
    "--color-under": "#c8651b",
    "--color-under-strong": "#9a4a0e",
    "--color-market": "#8a939f",
    "--color-hatch": "#c5cbd3",
    "--color-notice-bg": "#fff4cc",
    "--color-notice-text": "#6b5300",
    "--color-notice-border": "#e8d27a",
    "--heat-over-2": "#bcd3ec",
    "--heat-over-3": "#7fa9d8",
    "--heat-over-5": "#1f5594",
    "--heat-under-2": "#f2c9a6",
    "--heat-under-3": "#e59b5e",
    "--heat-under-5": "#93450b",
}
C = COLOURS
HEAT_FILL: dict[str, str] = {
    "o1": C["--heat-over-2"],
    "o2": C["--heat-over-3"],
    "o3": C["--heat-over-5"],
    "u1": C["--heat-under-2"],
    "u2": C["--heat-under-3"],
    "u3": C["--heat-under-5"],
}
"""Grid cells by direction and step (the three steps of the site's heatmap, T-033)."""

# --- fonts ----------------------------------------------------------------------------------------
SANS, SERIF = "sans", "serif"
FONT_FILES: dict[tuple[str, int], str] = {
    (SANS, 400): "Inter-Regular.ttf",
    (SANS, 600): "Inter-SemiBold.ttf",
    (SANS, 700): "Inter-Bold.ttf",
    (SERIF, 400): "SourceSerif4-Regular.ttf",
}
FAMILY: dict[str, str] = {SANS: "Inter", SERIF: "'Source Serif 4'"}


class FitError(ValueError):
    """A text does not fit its place in the image; the build fails rather than truncate it."""


def font_dir() -> Path:
    return Path(str(resources.files("sondaje.site").joinpath("fonts")))


def font_paths() -> list[str]:
    folder = font_dir()
    return [str(folder / name) for name in sorted(set(FONT_FILES.values()))]


@cache
def renderer_id() -> str:
    """The resvg-py version and the SHA-256 of every font file: with the SVG, the PNG's key."""
    digest = hashlib.sha256()
    for path in font_paths():
        digest.update(Path(path).read_bytes())
    return f"resvg-py {metadata.version('resvg-py')}; fonts {digest.hexdigest()[:16]}"


@cache
def _font(family: str, weight: int) -> tuple[dict[int, int], int]:
    """(advance width per code point, units per em) of one committed font file."""
    font = TTFont(str(font_dir() / FONT_FILES[(family, weight)]), lazy=True)
    hmtx = font["hmtx"]
    cmap = font.getBestCmap()
    advances = {cp: hmtx[name][0] for cp, name in cmap.items()}
    return advances, font["head"].unitsPerEm


def text_width(text: str, size: float, family: str = SANS, weight: int = 400) -> float:
    """Advance width of ``text`` in pixels (no kerning, so never smaller than the drawn text)."""
    advances, upem = _font(family, weight)
    missing = advances.get(ord("?"), upem // 2)
    return sum(advances.get(ord(ch), missing) for ch in text) * size / upem


def missing_glyphs(text: str, family: str = SANS, weight: int = 400) -> list[str]:
    advances, _ = _font(family, weight)
    return sorted({ch for ch in text if ch.strip() and ord(ch) not in advances})


def wrap(
    text: str, size: float, width: float, *, family: str = SANS, weight: int = 400, lines: int = 2
) -> list[str] | None:
    """Greedy word wrap into at most ``lines`` lines of ``width`` px; None if it does not fit."""
    out: list[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}" if current else word
        if text_width(trial, size, family, weight) <= width:
            current = trial
            continue
        if not current or text_width(word, size, family, weight) > width:
            return None
        out.append(current)
        current = word
    if current:
        out.append(current)
    return out if len(out) <= lines else None


# --- the preview model ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Bar:
    """One value on a diverging axis around the reference (zero), with its interval if any.

    ``style``: ``clear`` (solid bar, the 90% interval is on one side of zero), ``ns`` (hollow
    bar, "≈"), ``noci`` (hatched bar, no interval: none is drawn).
    """

    value: float
    under: str
    over: str
    low: float | None = None
    high: float | None = None
    style: str = "clear"
    short: tuple[str, str] = ("", "")
    """Shorter axis words ("← sub", "peste →") for when a wide number leaves little room."""


@dataclass(frozen=True)
class Badge:
    """The grade badge (a letter, or a hatched dash for no grade yet) and up to three lines
    next to it; ``letter=None`` draws no badge (grade previews withheld)."""

    letter: str | None
    lines: tuple[str, ...]


@dataclass(frozen=True)
class Rows:
    """One row per house: a label, its values on a 0..``extent`` axis, and the value text.

    One value per row (an election page) draws a dot; several (a comparison, one per
    election) draw the dots joined by their range.
    """

    rows: tuple[tuple[str, tuple[float, ...], str], ...]
    extent: float
    more: str = ""


@dataclass(frozen=True)
class Grid:
    """A small heatmap: rows of cell states (``o1``..``o3``, ``u1``..``u3``, ``ns``, ``noci``,
    ``na``), at most 4 x 6, with the count of what was left out."""

    rows: tuple[tuple[str, tuple[str, ...]], ...]
    more: str = ""


@dataclass(frozen=True)
class Lines:
    """A few plain lines (counts per election)."""

    lines: tuple[str, ...]


@dataclass(frozen=True)
class Hatched:
    """Insufficient data: a hatched area, no number, the reason in words (§8.4)."""

    reason: str


Visual = Bar | Badge | Rows | Grid | Lines | Hatched


@dataclass(frozen=True)
class Preview:
    """Everything one ``og.png`` shows (sharing.md §7, §8)."""

    kind: str
    """Item type after the brand ("Constatare")."""
    state: str
    """C2: the preliminary or provisional label, top right."""
    headlines: tuple[str, ...]
    """Headline candidates, longest first: the first that fits two lines is drawn."""
    baseline: str
    """C3: what the number is measured against."""
    footer: str
    """C4 and the C5 methodology mark: "Date la … · Metodologie: M-…"."""
    url: str
    """C5: the absolute URL of the page (printed without the scheme)."""
    number: str = ""
    unit: str = ""
    number_style: str = "clear"
    """``clear``, ``ns`` (muted, after "≈"), ``noci`` (ink, no interval)."""
    c1: str = ""
    """C1: the interval, or the "no interval" state."""
    visual: Visual | None = None
    low_certainty: bool = False
    """Dashed state label and a dashed outline on the visual (§8.4)."""
    generic: bool = False

    def text_lines(self) -> list[str]:
        """The text drawn into the image, one logical line per unit a reader sees together.

        The number and its uncertainty line form one unit (C1 sits next to the number), so the
        wording scan checks them together, as it checks a sentence.
        """
        lines = [self.kind, self.state, self.headlines[0] if self.headlines else ""]
        if self.number or self.c1:
            lines.append(" ".join(p for p in (self.number, self.unit, self.c1) if p))
        visual = self.visual
        if isinstance(visual, Bar):
            lines += [visual.under, visual.over, *visual.short]
        elif isinstance(visual, Badge):
            lines += list(visual.lines)
        elif isinstance(visual, Rows):
            lines += [f"{label} {text}" for label, _, text in visual.rows]
            lines += [visual.more] if visual.more else []
        elif isinstance(visual, Grid):
            lines += [label for label, _ in visual.rows]
            lines += [visual.more] if visual.more else []
        elif isinstance(visual, Lines):
            lines += list(visual.lines)
        elif isinstance(visual, Hatched):
            lines.append(visual.reason)
        lines += [self.baseline, self.footer, printed_url(self.url)]
        return [line for line in lines if line]


def printed_url(url: str) -> str:
    return url.split("://", 1)[-1]


# --- SVG ------------------------------------------------------------------------------------------


def _n(value: float) -> str:
    """Fixed precision, so the same layout always gives the same SVG text."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def _attrs(attrs: dict[str, str]) -> str:
    return "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())


@dataclass
class Canvas:
    """A minimal SVG writer; every coordinate goes through :func:`_n`."""

    width: int = WIDTH
    height: int = HEIGHT
    parts: list[str] = field(default_factory=list)
    defs: list[str] = field(default_factory=list)

    def rect(self, x: float, y: float, w: float, h: float, fill: str, **attrs: str) -> None:
        self.parts.append(
            f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" '
            f'fill="{fill}"{_attrs(attrs)}/>'
        )

    def line(
        self, x1: float, y1: float, x2: float, y2: float, stroke: str, width: float, **attrs: str
    ) -> None:
        self.parts.append(
            f'<line x1="{_n(x1)}" y1="{_n(y1)}" x2="{_n(x2)}" y2="{_n(y2)}" stroke="{stroke}" '
            f'stroke-width="{_n(width)}"{_attrs(attrs)}/>'
        )

    def circle(self, cx: float, cy: float, r: float, fill: str, **attrs: str) -> None:
        self.parts.append(
            f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="{_n(r)}" fill="{fill}"{_attrs(attrs)}/>'
        )

    def path(self, d: str, fill: str, **attrs: str) -> None:
        self.parts.append(f'<path d="{d}" fill="{fill}"{_attrs(attrs)}/>')

    def text(
        self,
        x: float,
        y: float,
        text: str,
        size: float,
        *,
        fill: str = C["--color-text"],
        family: str = SANS,
        weight: int = 400,
        anchor: str = "start",
        underline: bool = False,
    ) -> None:
        attrs = f' text-anchor="{anchor}"' if anchor != "start" else ""
        if underline:
            attrs += ' text-decoration="underline"'
        self.parts.append(
            f'<text x="{_n(x)}" y="{_n(y)}" font-family="{FAMILY[family]}" font-size="{_n(size)}" '
            f'font-weight="{weight}" fill="{fill}"{attrs}>{escape(text)}</text>'
        )

    def hatch(self) -> str:
        """The "insufficient data" hatching (visual-language: ``--color-hatch``)."""
        if not self.defs:
            self.defs.append(
                '<pattern id="hatch" width="16" height="16" patternUnits="userSpaceOnUse" '
                'patternTransform="rotate(45)">'
                f'<rect width="16" height="16" fill="{C["--color-surface"]}"/>'
                f'<line x1="0" y1="0" x2="0" y2="16" stroke="{C["--color-hatch"]}" '
                'stroke-width="6"/></pattern>'
            )
        return "url(#hatch)"

    def svg(self, title: str = "") -> str:
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" '
            f'height="{self.height}" viewBox="0 0 {self.width} {self.height}">'
        )
        body = [f"<title>{escape(title)}</title>"] if title else []
        if self.defs:
            body.append(f"<defs>{''.join(self.defs)}</defs>")
        return "\n".join([head, *body, *self.parts, "</svg>"]) + "\n"


# --- layout of a preview (sharing.md §8.1) --------------------------------------------------------

CONTENT = WIDTH - 2 * MARGIN
TOP_Y = 40
HEADLINE_TOP = 118
MAIN_TOP = 262
COMPACT_TOP = 290
"""Top of the main area under a three-line headline; its visuals are then shorter."""
C1_BASELINE = 452
BAND_TOP = 474
BAND_LINE = 42


def fit_line(
    text: str, width: float, sizes: Sequence[float], *, family: str = SANS, weight: int = 400
) -> float:
    """The largest of ``sizes`` at which ``text`` fits ``width``; :class:`FitError` if none."""
    for size in sizes:
        if text_width(text, size, family, weight) <= width:
            return size
    raise FitError(f"does not fit {width:.0f} px at {sizes[-1]} px: {text!r}")


def url_line(url: str, width: float = CONTENT) -> str:
    """The printed URL; a path too long for the band keeps its start and ends in "…/".

    Only the printed URL is shortened (sharing.md §7 C5 prints "sondaje.example/constatari/alfa/
    pa/…"); ``og:url`` and the image's alt text carry the full address.
    """
    text = printed_url(url)
    if text_width(text, BAND_SIZE) <= width:
        return text
    parts = text.rstrip("/").split("/")
    while len(parts) > 1:
        parts.pop()
        short = "/".join(parts) + "/\u2026/"
        if text_width(short, BAND_SIZE) <= width:
            return short
    raise FitError(f"the URL host does not fit the band: {text!r}")


def _brand(canvas: Canvas, brand: str, kind: str, right: float) -> None:
    y = TOP_Y + 28
    canvas.parts.append(
        f'<g transform="translate({MARGIN} {TOP_Y + 9}) scale(1.9)" fill="none" '
        f'stroke="{C["--color-text"]}"><circle cx="10" cy="10" r="8.5" stroke-width="1.5"/>'
        f'<circle cx="10" cy="10" r="4" stroke-width="1"/>'
        f'<circle cx="13" cy="8" r="2" fill="{C["--color-text"]}" stroke="none"/></g>'
    )
    x = MARGIN + 52
    canvas.text(x, y + 11, brand, 30, weight=700)
    x += text_width(brand, 30, SANS, 700)
    if x > right:
        raise FitError(f"the brand does not fit next to the state label: {brand!r}")
    label = f"\u00b7 {kind}"
    gap = text_width(" ", 30)
    # The item type is left out when a long state label needs the room (§8.1: C2 first).
    if kind and x + gap + text_width(label, 30) <= right:
        canvas.text(x + gap, y + 11, label, 30, fill=C["--color-text-subtle"])


def _state(canvas: Canvas, text: str, low: bool) -> float:
    """The C2 pill, right-aligned; returns its left edge."""
    width = text_width(text, STATE_SIZE, SANS, 600) + 48
    left = WIDTH - MARGIN - width
    if left < MARGIN + 380:
        raise FitError(f"the state label does not fit the top bar: {text!r}")
    attrs = {"stroke": C["--color-notice-border"], "stroke_width": "2", "rx": "28"}
    if low:
        attrs["stroke_dasharray"] = "10 7"
    canvas.rect(left, TOP_Y, width, 58, C["--color-notice-bg"], **attrs)
    canvas.text(left + 24, TOP_Y + 41, text, STATE_SIZE, fill=C["--color-notice-text"], weight=600)
    return left


HEADLINE_LAYOUTS: tuple[tuple[int, int, float], ...] = ((2, 52, 1.18), (2, 48, 1.18))
"""(lines, size, line height) tried in order for each headline candidate (sharing.md §8.2)."""
HEADLINE_FALLBACKS: tuple[tuple[int, int, float], ...] = (
    (3, 48, 1.12),
    (3, 44, 1.12),
    (3, 40, 1.12),
)
"""Tried only when no candidate fits two lines (T-055 fix after T-070): three lines at the
minimum size, then, as a last resort, below it, so that a long fact is never cut and never
fails the build. The main area moves down and gets compact (:data:`COMPACT_TOP`)."""


def headline_layout(
    candidates: Sequence[str], layouts: Sequence[tuple[int, int, float]] | None = None
) -> tuple[list[str], int, float]:
    """(lines, size, pitch) of the first candidate that fits, two lines first.

    Every candidate is tried in two lines (52, then 48 px) before any takes three lines, so a
    shorter form of the same facts beats a longer layout; :class:`FitError` only past three
    lines at 40 px.
    """
    groups = [layouts] if layouts is not None else [HEADLINE_LAYOUTS, HEADLINE_FALLBACKS]
    for group in groups:
        for text in candidates:
            for n, size, height in group:
                lines = wrap(text, size, CONTENT, family=SERIF, lines=n)
                if lines:
                    return lines, size, size * height
    raise FitError(f"no headline fits {MAX_HEADLINE_LINES + 1} lines: {candidates[0]!r}")


def headline_lines(
    candidates: Sequence[str], size_options: Sequence[int] = HEADLINE_SIZES
) -> tuple[list[str], int]:
    """(lines, size) of the first candidate that fits two lines; :class:`FitError` if none."""
    lines, size, _ = headline_layout(
        candidates, [(MAX_HEADLINE_LINES, s, 1.18) for s in size_options]
    )
    return lines, size


def _headline(canvas: Canvas, candidates: Sequence[str]) -> int:
    """Draw the headline; returns its number of lines."""
    lines, size, pitch = headline_layout(candidates)
    for i, line in enumerate(lines):
        canvas.text(MARGIN, HEADLINE_TOP + size * 0.92 + i * pitch, line, size, family=SERIF)
    return len(lines)


def _band(canvas: Canvas, preview: Preview) -> None:
    canvas.rect(0, BAND_TOP, WIDTH, HEIGHT - BAND_TOP, C["--color-surface-sunken"])
    canvas.line(0, BAND_TOP + 1, WIDTH, BAND_TOP + 1, C["--color-text"], 2)
    y = BAND_TOP + 46
    rows = [
        (preview.baseline, C["--color-text"], 600, False),
        (preview.footer, C["--color-text-muted"], 400, False),
        (url_line(preview.url), C["--color-text"], 400, True),
    ]
    for text, fill, weight, underline in rows:
        if not text:
            continue
        fit_line(text, CONTENT, (BAND_SIZE,), weight=weight)
        canvas.text(MARGIN, y, text, BAND_SIZE, fill=fill, weight=weight, underline=underline)
        y += BAND_LINE


def _number(canvas: Canvas, preview: Preview, top: float = MAIN_TOP) -> float:
    """The big number at the left of the main area; returns its right edge."""
    if not preview.number:
        return MARGIN
    weight = 600 if preview.number_style == "ns" else 700
    fill = C["--color-text-subtle"] if preview.number_style == "ns" else C["--color-text"]
    compact = top > MAIN_TOP
    y = top + (100 if compact else 118)
    size = NUMBER_SIZE
    if compact or text_width(preview.number, size, SANS, weight) > 420:
        size = MIN_NUMBER_SIZE
    canvas.text(MARGIN, y, preview.number, size, fill=fill, weight=weight)
    right = MARGIN + text_width(preview.number, size, SANS, weight)
    if preview.unit:
        canvas.text(right + 10, y, preview.unit, 48, fill=fill, weight=600)
        right += 10 + text_width(preview.unit, 48, SANS, 600)
    return right


def _c1(canvas: Canvas, text: str) -> None:
    if text:
        size = fit_line(text, CONTENT, (STATE_SIZE,))
        canvas.text(MARGIN, C1_BASELINE, text, size, fill=C["--color-text-muted"])


def _outline(canvas: Canvas, x: float, y: float, w: float, h: float) -> None:
    """Dashed outline of the visual: low certainty (§8.4)."""
    canvas.rect(
        x,
        y,
        w,
        h,
        "none",
        stroke=C["--color-border-strong"],
        stroke_width="3",
        stroke_dasharray="12 8",
        rx="10",
    )


def _bar(
    canvas: Canvas, bar: Bar, left: float, low_certainty: bool, main_top: float = MAIN_TOP
) -> None:
    right = WIDTH - MARGIN
    compact = main_top > MAIN_TOP
    # (words, bar centre, bar half-height, whisker cap, reference line) below the top
    words_dy, centre_dy, half, cap, ref = (30, 72, 18, 15, 28) if compact else (40, 96, 22, 18, 36)
    top = main_top + (2 if compact else 4)
    bottom = top + centre_dy + ref + (6 if compact else 14)
    if low_certainty:
        pad = 6 if compact else 10
        _outline(canvas, left - 16, top - pad, right - left + 16, bottom - top + 2 * pad)
    centre = (left + right) / 2
    values = [abs(v) for v in (bar.value, bar.low, bar.high) if v is not None]
    extent = max(5.0, float(int(max(values, default=0.0)) + 1))
    scale = (right - left) / 2 / extent

    def x(v: float) -> float:
        return centre + max(-extent, min(extent, v)) * scale

    words_y = top + words_dy
    room = (right - left) / 2 - 14
    under, over = bar.under, bar.over
    if max(text_width(w, LABEL_SIZE, SANS, 600) for w in (under, over)) > room and all(bar.short):
        under, over = bar.short
    for word in (under, over):
        if text_width(word, LABEL_SIZE, SANS, 600) > room:
            raise FitError(f"axis word too long: {word!r}")
    canvas.text(
        centre - 14,
        words_y,
        under,
        LABEL_SIZE,
        fill=C["--color-under-strong"],
        weight=600,
        anchor="end",
    )
    canvas.text(centre + 14, words_y, over, LABEL_SIZE, fill=C["--color-over-strong"], weight=600)
    cy = top + centre_dy
    canvas.line(left, cy, right, cy, C["--color-gridline"], 3)
    x0, x1 = sorted((x(0), x(bar.value)))
    colour = C["--color-over"] if bar.value > 0 else C["--color-under"]
    width = max(x1 - x0, 2)
    if bar.style == "clear":
        canvas.rect(x0, cy - half, width, 2 * half, colour, rx="4")
    elif bar.style == "ns":
        canvas.rect(
            x0, cy - half, width, 2 * half, C["--color-surface"], stroke=colour, stroke_width="5"
        )
    else:
        canvas.rect(
            x0,
            cy - half,
            width,
            2 * half,
            canvas.hatch(),
            stroke=C["--color-market"],
            stroke_width="3",
        )
    if bar.low is not None and bar.high is not None:
        ink = C["--color-text"] if bar.style == "clear" else C["--color-text-muted"]
        dash = {"stroke_dasharray": "14 8"} if bar.style == "ns" else {}
        lo, hi = x(bar.low), x(bar.high)
        canvas.parts.append('<g class="ci90">')
        canvas.line(lo, cy, hi, cy, ink, 6, **dash)
        canvas.line(lo, cy - cap, lo, cy + cap, ink, 6)
        canvas.line(hi, cy - cap, hi, cy + cap, ink, 6)
        canvas.parts.append("</g>")
    canvas.line(centre, cy - ref, centre, cy + ref, C["--color-text"], 4)


def _badge(canvas: Canvas, badge: Badge, top: float = MAIN_TOP) -> None:
    compact = top > MAIN_TOP
    size, x, y = (126 if compact else 136), MARGIN, top + 4
    if badge.letter:
        canvas.rect(
            x, y, size, size, C["--color-surface-sunken"],
            stroke=C["--color-text"], stroke_width="4", rx="18",
        )  # fmt: skip
        canvas.text(x + size / 2, y + size - 32, badge.letter, 100, weight=700, anchor="middle")
    elif badge.letter is not None:
        canvas.rect(
            x, y, size, size, canvas.hatch(),
            stroke=C["--color-text-subtle"], stroke_width="4", stroke_dasharray="12 8", rx="18",
        )  # fmt: skip
        canvas.rect(x + 38, y + 50, 60, 36, C["--color-surface"], rx="6")
        canvas.text(x + size / 2, y + 82, "\u2013", 56, weight=700, anchor="middle")
    left = x + size + 32 if badge.letter is not None else MARGIN
    width = WIDTH - MARGIN - left
    for i, text in enumerate(badge.lines[:3]):
        weight = 600 if i == 0 else 400
        size_ = fit_line(text, width, (STATE_SIZE,), weight=weight)
        fill = C["--color-text"] if i < 2 else C["--color-text-muted"]
        canvas.text(
            left,
            y + 34 + i * (44 if compact else 48) + (0 if compact else 2),
            text,
            size_,
            fill=fill,
            weight=weight,
        )


SHAPES = ("circle", "square", "triangle", "diamond")


def _shape(canvas: Canvas, shape: str, cx: float, cy: float, r: float, fill: str) -> None:
    if shape == "circle":
        canvas.circle(cx, cy, r, fill)
    elif shape == "square":
        canvas.rect(cx - r, cy - r, 2 * r, 2 * r, fill)
    elif shape == "triangle":
        canvas.path(
            f"M{_n(cx)} {_n(cy - r)} L{_n(cx + r)} {_n(cy + r)} L{_n(cx - r)} {_n(cy + r)} Z", fill
        )
    else:
        canvas.path(
            f"M{_n(cx)} {_n(cy - r)} L{_n(cx + r)} {_n(cy)} L{_n(cx)} {_n(cy + r)} "
            f"L{_n(cx - r)} {_n(cy)} Z",
            fill,
        )


def _rows(canvas: Canvas, rows: Rows, low_certainty: bool, main_top: float = MAIN_TOP) -> None:
    for label, _, _ in rows.rows:
        if text_width(label, ROW_SIZE) > 300:
            raise FitError(f"row label too long: {label!r}")
    label_w = max((text_width(label, ROW_SIZE) for label, _, _ in rows.rows), default=0)
    label_w = min(max(label_w, 120), 300)
    value_w = max((text_width(text, ROW_SIZE) for _, _, text in rows.rows), default=0)
    left = MARGIN + label_w + 28
    right = WIDTH - MARGIN - value_w - 28
    top = main_top + 2
    pitch = ROW_PITCH if main_top == MAIN_TOP else 32
    if low_certainty:
        _outline(canvas, MARGIN - 16, top - 10, CONTENT + 32, pitch * len(rows.rows) + 14)
    scale = (right - left) / rows.extent
    canvas.line(left, top, left, top + pitch * len(rows.rows), C["--color-text"], 4)
    for i, (label, values, text) in enumerate(rows.rows):
        cy = top + pitch * i + pitch / 2
        canvas.text(MARGIN, cy + 10, label, ROW_SIZE)
        canvas.line(left, cy, right, cy, C["--color-gridline"], 3)
        xs = [left + min(max(v, 0.0), rows.extent) * scale for v in values]
        if len(xs) > 1:
            canvas.line(min(xs), cy, max(xs), cy, C["--color-market"], 8, stroke_linecap="round")
        for x in xs:
            _shape(canvas, SHAPES[i % len(SHAPES)], x, cy, 12, C["--color-text"])
        canvas.text(
            WIDTH - MARGIN, cy + 10, text, ROW_SIZE, fill=C["--color-text-muted"], anchor="end"
        )
    if rows.more:
        canvas.text(
            WIDTH - MARGIN,
            C1_BASELINE,
            rows.more,
            28,
            fill=C["--color-text-subtle"],
            anchor="end",
        )


def _grid(
    canvas: Canvas, grid: Grid, left: float, low_certainty: bool, main_top: float = MAIN_TOP
) -> None:
    label_w = max((text_width(label, ROW_SIZE) for label, _ in grid.rows), default=0)
    if label_w > 300:
        raise FitError("grid row label too long")
    x0 = left + label_w + 24
    cols = max((len(cells) for _, cells in grid.rows), default=0)
    width = WIDTH - MARGIN - x0
    cell_w = min(96, (width - 6 * max(cols - 1, 0)) / max(cols, 1))
    compact = main_top > MAIN_TOP
    pitch, cell_h, top = (32, 26, main_top + 2) if compact else (ROW_PITCH, 30, main_top + 4)
    if low_certainty:
        _outline(
            canvas, left - 12, top - 8, WIDTH - MARGIN - left + 12, pitch * len(grid.rows) + 10
        )
    for i, (label, cells) in enumerate(grid.rows):
        y = top + i * pitch
        canvas.text(left, y + 25, label, ROW_SIZE)
        for j, state in enumerate(cells):
            x = x0 + j * (cell_w + 6)
            if state in HEAT_FILL:
                canvas.rect(x, y, cell_w, cell_h, HEAT_FILL[state], rx="4")
            elif state == "ns":
                canvas.rect(
                    x, y, cell_w, cell_h, C["--color-surface"],
                    stroke=C["--color-border-strong"], stroke_width="2", rx="4",
                )  # fmt: skip
                canvas.text(
                    x + cell_w / 2, y + 25, "\u2248", 28, fill=C["--color-text-muted"],
                    anchor="middle",
                )  # fmt: skip
            elif state == "noci":
                canvas.rect(
                    x, y, cell_w, cell_h, C["--color-surface-sunken"],
                    stroke=C["--color-border"], stroke_width="2", rx="4",
                )  # fmt: skip
            else:
                canvas.rect(x, y, cell_w, cell_h, canvas.hatch(), rx="4")
    if grid.more:
        canvas.text(
            WIDTH - MARGIN,
            C1_BASELINE,
            grid.more,
            28,
            fill=C["--color-text-subtle"],
            anchor="end",
        )


def _lines(canvas: Canvas, lines: Lines, left: float, main_top: float = MAIN_TOP) -> None:
    width = WIDTH - MARGIN - left
    for i, text in enumerate(lines.lines[:3]):
        fit_line(text, width, (BAND_SIZE,))
        canvas.text(left, main_top + 44 + i * 48, text, BAND_SIZE)


def _hatched(canvas: Canvas, hatched: Hatched, main_top: float = MAIN_TOP) -> None:
    top = main_top + 4
    height = 150 if main_top == MAIN_TOP else 126
    canvas.rect(
        MARGIN, top, CONTENT, height, canvas.hatch(),
        stroke=C["--color-hatch"], stroke_width="2", rx="10",
    )  # fmt: skip
    size = STATE_SIZE + 2
    lines = wrap(hatched.reason, size, CONTENT - 80, weight=600, lines=2)
    if lines is None:
        raise FitError(f"the reason does not fit two lines: {hatched.reason!r}")
    widest = max(text_width(line, size, SANS, 600) for line in lines)
    box_h = 56 * len(lines) + 12
    y = top + (height - box_h) / 2
    canvas.rect(WIDTH / 2 - widest / 2 - 24, y, widest + 48, box_h, C["--color-surface"], rx="8")
    for i, line in enumerate(lines):
        canvas.text(WIDTH / 2, y + 48 + i * 56, line, size, weight=600, anchor="middle")


def preview_svg(preview: Preview, brand: str) -> str:
    """The SVG of one ``og.png``; :class:`FitError` if a text does not fit its place."""
    canvas = Canvas()
    canvas.rect(0, 0, WIDTH, HEIGHT, C["--color-surface"])
    for line in preview.text_lines():
        missing = missing_glyphs(line)
        if missing:
            raise FitError(f"no glyph for {missing} in {line!r}")
    state_left = _state(canvas, preview.state, preview.low_certainty)
    _brand(canvas, brand, preview.kind, state_left - 24)
    if preview.generic:
        lines, size = headline_lines(preview.headlines, (72, 64))
        for i, line in enumerate(lines):
            canvas.text(MARGIN, 196 + i * size * 1.16, line, size, family=SERIF)
        if isinstance(preview.visual, Lines):
            for i, text in enumerate(preview.visual.lines[:2]):
                fit_line(text, CONTENT, (STATE_SIZE,))
                canvas.text(MARGIN, 390 + i * 48, text, STATE_SIZE, fill=C["--color-text-muted"])
        _band(canvas, preview)
        return canvas.svg(preview.headlines[0])
    top = COMPACT_TOP if _headline(canvas, preview.headlines) > MAX_HEADLINE_LINES else MAIN_TOP
    visual = preview.visual
    if isinstance(visual, Hatched):
        _hatched(canvas, visual, top)
    elif isinstance(visual, Badge):
        _badge(canvas, visual, top)
    elif isinstance(visual, Rows):
        _rows(canvas, visual, preview.low_certainty, top)
    else:
        right = _number(canvas, preview, top)
        left = right + 56 if preview.number else MARGIN
        if isinstance(visual, Bar):
            _bar(canvas, visual, left, preview.low_certainty, top)
        elif isinstance(visual, Grid):
            _grid(canvas, visual, left, preview.low_certainty, top)
        elif isinstance(visual, Lines):
            _lines(canvas, visual, left, top)
    _c1(canvas, preview.c1)
    _band(canvas, preview)
    return canvas.svg(preview.headlines[0])


# --- rasterising, the cache and the pool ----------------------------------------------------------


def rasterise(svg: str) -> bytes:
    """PNG bytes of ``svg``, drawn with the committed fonts only."""
    png = resvg_py.svg_to_bytes(svg_string=svg, skip_system_fonts=True, font_files=font_paths())
    return bytes(png)


def image_key(svg: str) -> str:
    return hashlib.sha256(f"{renderer_id()}\n{svg}".encode()).hexdigest()


@dataclass
class RenderStats:
    images: int = 0
    rendered: int = 0
    cached: int = 0
    largest: int = 0
    total_bytes: int = 0


POOL_FROM = 24
"""Render in a process pool from this many new images on (below it, the start-up costs more)."""


def render_images(
    jobs: Iterable[tuple[Path, str]], cache_dir: Path | None = None, workers: int | None = None
) -> RenderStats:
    """Write the PNG of each ``(path, svg)``; reuse the cached PNG of an identical SVG.

    The cache is content-addressed (:func:`image_key`: the SVG, the resvg version and the
    fonts), so a cached image has the same bytes as a fresh one. New images are rendered in a
    process pool when there are enough of them to pay for it.
    """
    stats = RenderStats()
    todo: dict[str, str] = {}
    targets: list[tuple[Path, str]] = []
    cached: set[str] = set()
    for path, svg in jobs:
        key = image_key(svg)
        targets.append((path, key))
        if cache_dir is not None and (cache_dir / f"{key}.png").is_file():
            cached.add(key)
        elif key not in todo:
            todo[key] = svg
    count = workers or min(8, os.cpu_count() or 1)
    if len(todo) >= POOL_FROM and count > 1:
        with concurrent.futures.ProcessPoolExecutor(max_workers=count) as pool:
            pngs = pool.map(rasterise, todo.values(), chunksize=4)
            rendered = dict(zip(todo, pngs, strict=True))
    else:
        rendered = {key: rasterise(svg) for key, svg in todo.items()}
    if cache_dir is not None and rendered:
        cache_dir.mkdir(parents=True, exist_ok=True)
        for key, png in rendered.items():
            (cache_dir / f"{key}.png").write_bytes(png)
    stats.rendered, stats.cached = len(rendered), len(cached)
    for path, key in targets:
        if key in rendered:
            png = rendered[key]
        else:
            assert cache_dir is not None
            png = (cache_dir / f"{key}.png").read_bytes()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(png)
        stats.images += 1
        stats.largest = max(stats.largest, len(png))
        stats.total_bytes += len(png)
    return stats

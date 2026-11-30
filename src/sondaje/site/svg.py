"""Inline SVG charts (visual-language.md §5), drawn from values read from ``build/``.

The functions here only place given values on a scale; they compute no metric. Every chart has
``role="img"``, a ``<title>`` and a ``<desc>`` with the numbers, and the same values are in a
table next to it.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from markupsafe import Markup, escape


def _f(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def nice_extent(values: Sequence[float], minimum: float = 5.0, step: float = 5.0) -> float:
    """The smallest multiple of ``step`` (at least ``minimum``) that holds every value."""
    finite = [abs(v) for v in values if v is not None and math.isfinite(v)]
    top = max(finite, default=0.0)
    return max(minimum, math.ceil(top / step) * step)


NARROW_WIDTH = 360
"""Width, in SVG units, of the phone variant of a chart: text stays legible at 375 px."""


def responsive(wide: Markup, narrow: Markup) -> Markup:
    """A wide chart for tablets and desktops and a narrow one for phones (components.css
    ``.only-wide`` / ``.only-narrow``, switched at 40rem)."""
    return Markup(f'<div class="only-wide">{wide}</div><div class="only-narrow">{narrow}</div>')


@dataclass(frozen=True)
class BarRow:
    label: str
    value: float | None
    value_text: str
    swatch: str | None = None
    low: float | None = None
    high: float | None = None
    fill: str = "clear"
    """``clear``: solid bar, the interval excludes zero; ``ns``: hollow bar, it does not;
    ``noci``: light bar, no confidence interval is available yet; ``neutral``: light grey bar
    for a signed value that is not a direction of deviation (closer to / further from the
    result than the other houses), so it never takes the over/under colours (visual-language
    §3.1, §3.2)."""
    whisker: str = "solid"
    """``solid``: 90% interval; ``dashed``: 90% interval from few polls; ``dotted``: the range
    across the sensitivity grid (not a confidence interval)."""


def diverging_bars(
    rows: Sequence[BarRow],
    *,
    title: str,
    desc: str,
    under_label: str,
    over_label: str,
    axis_label: str,
    extent: float | None = None,
    css_id: str = "db",
    width: int = 520,
    label_width: int = 120,
) -> Markup:
    """Diverging bar chart: left = underestimates, right = overestimates, whisker = interval."""
    label_w, value_w, row_h, top = label_width, 70, 30, 30
    plot_l, plot_r = label_w, width - value_w
    centre = (plot_l + plot_r) / 2
    if extent is None:
        extent = nice_extent([v for r in rows for v in (r.value, r.low, r.high) if v is not None])
    scale = (plot_r - plot_l) / 2 / extent

    def x(v: float) -> float:
        return centre + max(-extent, min(extent, v)) * scale

    height = top + row_h * len(rows) + 44
    bottom = top + row_h * len(rows)
    neutral = bool(rows) and all(r.fill == "neutral" for r in rows)
    under_cls, over_cls = ("t-strong", "t-strong") if neutral else ("t-under", "t-over")
    parts = [
        f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" '
        f'aria-labelledby="{css_id}-t {css_id}-d">',
        f'<title id="{css_id}-t">{escape(title)}</title>',
        f'<desc id="{css_id}-d">{escape(desc)}</desc>',
        f'<text x="{_f(centre - 10)}" y="16" text-anchor="end" class="{under_cls}">'
        f"{escape(under_label)}</text>",
        f'<text x="{_f(centre + 10)}" y="16" class="{over_cls}">{escape(over_label)}</text>',
    ]
    step = 5.0 if extent > 10 else (2.0 if extent <= 6 else 5.0)
    tick = step
    while tick <= extent + 1e-9:
        for v in (-tick, tick):
            parts.append(
                f'<line class="grid" x1="{_f(x(v))}" y1="{top}" x2="{_f(x(v))}" y2="{bottom}"/>'
            )
            label = f"+{_f(v)}" if v > 0 else f"\u2212{_f(-v)}"
            parts.append(
                f'<text x="{_f(x(v))}" y="{bottom + 16}" text-anchor="middle">{label}</text>'
            )
        tick += step
    for i, row in enumerate(rows):
        y = top + i * row_h + 10
        mid = y + 7
        if row.swatch:
            parts.append(
                f'<rect x="0" y="{y + 2}" width="10" height="10" rx="2" class="swatch" '
                f'style="fill:{escape(row.swatch)}"/>'
            )
        parts.append(f'<text x="16" y="{y + 11}" class="t-label">{escape(row.label)}</text>')
        if row.value is None:
            parts.append(
                f'<text x="{_f(centre)}" y="{y + 11}" text-anchor="middle" class="t-ns">'
                f"{escape(row.value_text)}</text>"
            )
            continue
        x0, x1 = sorted((centre, x(row.value)))
        if row.fill == "neutral":
            kind = "db-neutral"
        elif row.value > 0:
            kind = "db-over"
        else:
            kind = "db-under"
        state = {"clear": "", "ns": " is-ns", "noci": " is-noci", "neutral": ""}[row.fill]
        parts.append(
            f'<rect class="{kind}{state}" x="{_f(x0)}" y="{y}" width="{_f(max(x1 - x0, 1))}" '
            f'height="14" rx="2"/>'
        )
        if row.low is not None and row.high is not None:
            dash = {
                "solid": "",
                "dashed": ' stroke-dasharray="4 3"',
                "dotted": ' stroke-dasharray="1.5 2.5"',
            }[row.whisker]
            lo, hi = x(row.low), x(row.high)
            parts.append(
                f'<line class="whisker" x1="{_f(lo)}" y1="{mid}" x2="{_f(hi)}" y2="{mid}"{dash}/>'
            )
            for edge, raw in ((lo, row.low), (hi, row.high)):
                if abs(raw) <= extent:
                    parts.append(
                        f'<line class="whisker" x1="{_f(edge)}" y1="{mid - 5}" '
                        f'x2="{_f(edge)}" y2="{mid + 5}"/>'
                    )
        if row.fill == "neutral":
            cls = "t-strong"
        elif row.fill == "ns":
            cls = "t-ns"
        else:
            cls = "t-over" if row.value > 0 else "t-under"
        parts.append(
            f'<text x="{plot_r + 10}" y="{y + 11}" class="{cls}">{escape(row.value_text)}</text>'
        )
    parts.append(
        f'<line class="zero" x1="{_f(centre)}" y1="{top - 4}" x2="{_f(centre)}" y2="{bottom}"/>'
    )
    parts.append(
        f'<text x="{_f(centre)}" y="{bottom + 16}" text-anchor="middle" class="t-strong">0</text>'
    )
    parts.append(
        f'<text x="{_f(centre)}" y="{bottom + 36}" text-anchor="middle">{escape(axis_label)}</text>'
    )
    parts.append("</svg>")
    return Markup("".join(parts))


SHAPES: tuple[str, ...] = ("circle", "square", "triangle", "diamond", "cross")


def shape(kind: str, cx: float, cy: float, r: float, css: str) -> str:
    if kind == "circle":
        return f'<circle class="{css}" cx="{_f(cx)}" cy="{_f(cy)}" r="{_f(r)}"/>'
    if kind == "square":
        return (
            f'<rect class="{css}" x="{_f(cx - r)}" y="{_f(cy - r)}" '
            f'width="{_f(2 * r)}" height="{_f(2 * r)}"/>'
        )
    if kind == "triangle":
        pts = " ".join(
            f"{_f(px)},{_f(py)}"
            for px, py in ((cx, cy - r * 1.2), (cx - r * 1.1, cy + r), (cx + r * 1.1, cy + r))
        )
        return f'<polygon class="{css}" points="{pts}"/>'
    if kind == "diamond":
        d = r * 1.3
        pts = " ".join(
            f"{_f(px)},{_f(py)}"
            for px, py in ((cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy))
        )
        return f'<polygon class="{css}" points="{pts}"/>'
    return (
        f'<path class="{css} mark-cross" d="M{_f(cx - r)},{_f(cy - r)} L{_f(cx + r)},{_f(cy + r)} '
        f'M{_f(cx - r)},{_f(cy + r)} L{_f(cx + r)},{_f(cy - r)}"/>'
    )


def legend_shape(kind: str, css: str = "im-dot") -> Markup:
    return Markup(
        f'<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">'
        f"{shape(kind, 8, 8, 5, css)}</svg>"
    )


@dataclass(frozen=True)
class TargetMark:
    house_index: int
    error: float
    low: float | None
    high: float | None
    within_moe: bool
    """Hollow mark: the error lies inside the poll's sampling interval (M-4.1)."""
    unverified: bool = False


@dataclass(frozen=True)
class TargetRow:
    label: str
    sublabel: str
    swatch: str | None
    marks: Sequence[TargetMark] = field(default_factory=tuple)


def target_plot(
    rows: Sequence[TargetRow],
    *,
    house_count: int,
    title: str,
    desc: str,
    under_label: str,
    over_label: str,
    axis_label: str,
    css_id: str = "tp",
) -> Markup:
    """One row per entity; the centre line is the result; bands at ±1, ±3 and ±5 pp."""
    width, label_w, row_h, top = 680, 200, 26 + 12 * max(house_count, 1), 30
    plot_l, plot_r = label_w, width - 20
    centre = (plot_l + plot_r) / 2
    values = [v for r in rows for m in r.marks for v in (m.error, m.low, m.high) if v is not None]
    extent = nice_extent(values, minimum=5.0, step=5.0)
    scale = (plot_r - plot_l) / 2 / extent

    def x(v: float) -> float:
        return centre + max(-extent, min(extent, v)) * scale

    bottom = top + row_h * len(rows)
    height = bottom + 44
    parts = [
        f'<svg class="chart chart--target" viewBox="0 0 {width} {height}" role="img" '
        f'aria-labelledby="{css_id}-t {css_id}-d">',
        f'<title id="{css_id}-t">{escape(title)}</title>',
        f'<desc id="{css_id}-d">{escape(desc)}</desc>',
        f'<text x="{_f(centre - 10)}" y="16" text-anchor="end" class="t-under">'
        f"{escape(under_label)}</text>",
        f'<text x="{_f(centre + 10)}" y="16" class="t-over">{escape(over_label)}</text>',
    ]
    for band, css in ((5, "band-5"), (3, "band-3"), (1, "band-1")):
        if band <= extent:
            parts.append(
                f'<rect class="{css}" x="{_f(x(-band))}" y="{top}" '
                f'width="{_f(x(band) - x(-band))}" height="{bottom - top}"/>'
            )
    tick = 5.0
    while tick <= extent + 1e-9:
        for v in (-tick, tick):
            label = f"+{_f(v)}" if v > 0 else f"\u2212{_f(-v)}"
            parts.append(
                f'<text x="{_f(x(v))}" y="{bottom + 16}" text-anchor="middle">{label}</text>'
            )
        tick += 5.0
    for i, row in enumerate(rows):
        y0 = top + i * row_h
        if i:
            parts.append(f'<line class="grid" x1="0" y1="{y0}" x2="{width}" y2="{y0}"/>')
        if row.swatch:
            parts.append(
                f'<rect x="0" y="{y0 + 8}" width="10" height="10" rx="2" class="swatch" '
                f'style="fill:{escape(row.swatch)}"/>'
            )
        parts.append(f'<text x="16" y="{y0 + 17}" class="t-label">{escape(row.label)}</text>')
        parts.append(f'<text x="16" y="{y0 + 33}">{escape(row.sublabel)}</text>')
        for mark in row.marks:
            cy = y0 + 14 + 12 * mark.house_index
            if mark.low is not None and mark.high is not None:
                parts.append(
                    f'<line class="im-whisker" x1="{_f(x(mark.low))}" y1="{cy}" '
                    f'x2="{_f(x(mark.high))}" y2="{cy}"/>'
                )
            css = "im-dot is-ns" if mark.within_moe else "im-dot"
            if mark.unverified:
                css += " is-unverified"
            kind = SHAPES[mark.house_index % len(SHAPES)]
            parts.append(shape(kind, x(mark.error), cy, 4.5, css))
    parts.append(
        f'<line class="zero" x1="{_f(centre)}" y1="{top - 4}" x2="{_f(centre)}" y2="{bottom}"/>'
    )
    parts.append(
        f'<text x="{_f(centre)}" y="{bottom + 16}" text-anchor="middle" class="t-strong">0</text>'
    )
    parts.append(
        f'<text x="{_f(centre)}" y="{bottom + 36}" text-anchor="middle">{escape(axis_label)}</text>'
    )
    parts.append("</svg>")
    return Markup("".join(parts))


@dataclass(frozen=True)
class TimelinePoint:
    days_before: float
    value: float
    reference: float | None = None
    """The other houses' market at the poll's date (M-3.2), when the poll is evaluated."""
    unverified: bool = False
    excluded: bool = False
    """Published on or after election day (M-1.7): shown, not used."""


def timeline(
    points: Sequence[TimelinePoint],
    market: Sequence[Sequence[tuple[float, float]]],
    *,
    result: float | None,
    campaign_days: int,
    window_days: int,
    title: str,
    desc: str,
    window_label: str,
    result_label: str,
    axis_label: str,
    connect: bool,
    css_id: str = "tl",
) -> Markup:
    """One house, one entity, one election: polls, the other houses' market, the result."""
    width, height, left, right, top, bottom = 680, 300, 44, 600, 28, 252
    values = [p.value for p in points] + [p.reference for p in points if p.reference is not None]
    values += [v for curve in market for _, v in curve]
    if result is not None:
        values.append(result)
    lo = math.floor((min(values, default=0.0) - 2) / 5) * 5
    hi = math.ceil((max(values, default=10.0) + 2) / 5) * 5
    lo = max(lo, 0)
    span_days = max(campaign_days, 1)

    def x(days: float) -> float:
        days = max(min(days, span_days), -2)
        return left + (span_days - days) / span_days * (right - left)

    def y(v: float) -> float:
        return bottom - (v - lo) / max(hi - lo, 1) * (bottom - top)

    parts = [
        f'<svg class="chart chart--timeline" viewBox="0 0 {width} {height + 20}" role="img" '
        f'aria-labelledby="{css_id}-t {css_id}-d">',
        f'<title id="{css_id}-t">{escape(title)}</title>',
        f'<desc id="{css_id}-d">{escape(desc)}</desc>',
        f'<rect class="window-band" x="{_f(x(window_days))}" y="{top}" '
        f'width="{_f(x(0) - x(window_days))}" height="{bottom - top}"/>',
        f'<text x="{_f((x(window_days) + x(0)) / 2)}" y="{top - 8}" text-anchor="middle" '
        f'class="t-small">{escape(window_label)}</text>',
    ]
    tick = lo
    while tick <= hi:
        parts.append(
            f'<line class="grid" x1="{left}" y1="{_f(y(tick))}" x2="{right}" y2="{_f(y(tick))}"/>'
        )
        parts.append(f'<text x="{left - 6}" y="{_f(y(tick) + 4)}" text-anchor="end">{tick}%</text>')
        tick += 5
    for days in range(0, span_days + 1, 30):
        parts.append(
            f'<text x="{_f(x(days))}" y="{bottom + 16}" text-anchor="middle">{days}</text>'
        )
    parts.append(
        f'<text x="{_f((left + right) / 2)}" y="{bottom + 36}" text-anchor="middle">'
        f"{escape(axis_label)}</text>"
    )
    for curve in market:
        if len(curve) > 1:
            pts = " ".join(f"{_f(x(d))},{_f(y(v))}" for d, v in curve)
            parts.append(f'<polyline class="market-line" points="{pts}"/>')
    for p in points:
        if p.reference is None or p.excluded:
            continue
        css = "gap-over" if p.value > p.reference else "gap-under"
        parts.append(
            f'<line class="{css}" x1="{_f(x(p.days_before))}" y1="{_f(y(p.reference))}" '
            f'x2="{_f(x(p.days_before))}" y2="{_f(y(p.value))}"/>'
        )
        parts.append(
            f'<circle class="im-market" cx="{_f(x(p.days_before))}" '
            f'cy="{_f(y(p.reference))}" r="3.5"/>'
        )
    used = sorted((p for p in points if not p.excluded), key=lambda p: -p.days_before)
    if connect and len(used) > 1:
        pts = " ".join(f"{_f(x(p.days_before))},{_f(y(p.value))}" for p in used)
        parts.append(f'<polyline class="house-line" points="{pts}"/>')
    for p in points:
        cx, cy = x(p.days_before), y(p.value)
        if p.excluded:
            parts.append(shape("cross", cx, cy, 4.5, "mark-excluded"))
            continue
        css = "im-dot is-unverified" if p.unverified else "im-dot"
        parts.append(shape("circle", cx, cy, 4.5, css))
    if result is not None:
        parts.append(
            f'<line class="result-tick" x1="{_f(x(0) - 8)}" y1="{_f(y(result))}" '
            f'x2="{_f(x(0) + 8)}" y2="{_f(y(result))}"/>'
        )
        parts.append(
            f'<text x="{_f(x(0) + 12)}" y="{_f(y(result) + 4)}" class="t-strong">'
            f"{escape(result_label)}</text>"
        )
    parts.append(f'<line class="axis" x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}"/>')
    parts.append("</svg>")
    return Markup("".join(parts))


@dataclass(frozen=True)
class MagnitudeRow:
    label: str
    value: float
    value_text: str
    sublabel: str = ""
    shape: str | None = None
    """The house's mark on the target plot of the same page, drawn at the end of the bar."""
    unverified: bool = False


def magnitude_bars(
    rows: Sequence[MagnitudeRow],
    *,
    title: str,
    desc: str,
    axis_label: str,
    extent: float | None = None,
    css_id: str = "mb",
    width: int = 520,
    label_width: int = 120,
) -> Markup:
    """Bars from zero for an unsigned value (mean error against the result, M-2.8).

    The bars are light: the pipeline gives no interval for these values yet.
    """
    label_w, value_w, top = label_width, 72, 8
    row_h = 36 if any(r.sublabel for r in rows) else 28
    plot_l, plot_r = label_w, width - value_w
    if extent is None:
        extent = nice_extent([r.value for r in rows])
    scale = (plot_r - plot_l) / extent

    def x(v: float) -> float:
        return plot_l + max(0.0, min(extent, v)) * scale

    bottom = top + row_h * len(rows)
    height = bottom + 40
    parts = [
        f'<svg class="chart chart--magnitude" viewBox="0 0 {width} {height}" role="img" '
        f'aria-labelledby="{css_id}-t {css_id}-d">',
        f'<title id="{css_id}-t">{escape(title)}</title>',
        f'<desc id="{css_id}-d">{escape(desc)}</desc>',
    ]
    step = 5.0 if extent > 10 else (1.0 if extent <= 4 else 2.0)
    tick = 0.0
    while tick <= extent + 1e-9:
        parts.append(
            f'<line class="grid" x1="{_f(x(tick))}" y1="{top}" x2="{_f(x(tick))}" y2="{bottom}"/>'
        )
        parts.append(
            f'<text x="{_f(x(tick))}" y="{bottom + 16}" text-anchor="middle">{_f(tick)}</text>'
        )
        tick += step
    for i, row in enumerate(rows):
        y = top + i * row_h + 6
        parts.append(f'<text x="0" y="{y + 11}" class="t-label">{escape(row.label)}</text>')
        if row.sublabel:
            parts.append(f'<text x="0" y="{y + 25}" class="t-small">{escape(row.sublabel)}</text>')
        x1 = x(row.value)
        parts.append(
            f'<rect class="mag-bar" x="{_f(plot_l)}" y="{y}" width="{_f(max(x1 - plot_l, 1))}" '
            f'height="16" rx="2"/>'
        )
        if row.shape:
            css = "im-dot is-unverified" if row.unverified else "im-dot"
            parts.append(shape(row.shape, x1, y + 8, 5, css))
        parts.append(
            f'<text x="{plot_r + 10}" y="{y + 12}" class="t-strong">{escape(row.value_text)}</text>'
        )
    parts.append(
        f'<line class="axis" x1="{_f(plot_l)}" y1="{top - 2}" x2="{_f(plot_l)}" y2="{bottom}"/>'
    )
    parts.append(
        f'<text x="{_f((plot_l + plot_r) / 2)}" y="{bottom + 34}" text-anchor="middle">'
        f"{escape(axis_label)}</text>"
    )
    parts.append("</svg>")
    return Markup("".join(parts))


@dataclass(frozen=True)
class UnitCell:
    css: str
    """Heat class (``h-o2``…), ``is-ns``, ``is-insufficient``; ``is-low`` may be appended."""
    title: str


@dataclass(frozen=True)
class UnitGroup:
    label: str
    rows: Sequence[tuple[str, Sequence[UnitCell]]]
    """(house label, its cells in the entity order of the election)."""


def unit_grid(
    groups: Sequence[UnitGroup],
    *,
    title: str,
    desc: str,
    css_id: str = "ug",
    label_width: int = 86,
    cell: int = 15,
    gap: int = 3,
) -> Markup:
    """A mini heatmap per election, without numbers: one square per house and entity.

    The squares use the heatmap encoding (colour only when the interval excludes zero), so the
    share of coloured squares is visible at a glance.
    """
    pitch = cell + gap
    cols = max((len(c) for g in groups for _, c in g.rows), default=1)
    width = label_width + cols * pitch
    parts: list[str] = []
    y = 0
    for group in groups:
        y += 14
        parts.append(f'<text x="0" y="{y}" class="t-label">{escape(group.label)}</text>')
        y += 6
        for house, cells in group.rows:
            parts.append(f'<text x="0" y="{y + cell - 3}" class="t-small">{escape(house)}</text>')
            for j, c in enumerate(cells):
                parts.append(
                    f'<rect class="unit {escape(c.css)}" x="{label_width + j * pitch}" y="{y}" '
                    f'width="{cell}" height="{cell}" rx="2"><title>{escape(c.title)}</title></rect>'
                )
            y += pitch
        y += 8
    head = (
        f'<svg class="chart chart--units" viewBox="0 0 {width} {y}" role="img" '
        f'aria-labelledby="{css_id}-t {css_id}-d">'
        f'<title id="{css_id}-t">{escape(title)}</title>'
        f'<desc id="{css_id}-d">{escape(desc)}</desc>'
    )
    return Markup(head + "".join(parts) + "</svg>")


@dataclass(frozen=True)
class DotRow:
    label: str
    value: float
    value_text: str
    below: bool
    """The value is below the threshold: a filled dot; otherwise a hollow one."""


def threshold_dots(
    rows: Sequence[DotRow],
    *,
    threshold: float,
    threshold_label: str,
    title: str,
    desc: str,
    axis_label: str,
    css_id: str = "td",
    width: int = 520,
    label_width: int = 150,
) -> Markup:
    """Values on a 0 to 1 scale (q-values of M-4.5) against a threshold line."""
    value_w, row_h, top = 56, 26, 24
    plot_l, plot_r = label_width, width - value_w

    def x(v: float) -> float:
        return plot_l + max(0.0, min(1.0, v)) * (plot_r - plot_l)

    bottom = top + row_h * len(rows)
    parts = [
        f'<svg class="chart chart--dots" viewBox="0 0 {width} {bottom + 40}" role="img" '
        f'aria-labelledby="{css_id}-t {css_id}-d">',
        f'<title id="{css_id}-t">{escape(title)}</title>',
        f'<desc id="{css_id}-d">{escape(desc)}</desc>',
        f'<rect class="threshold-band" x="{_f(plot_l)}" y="{top}" '
        f'width="{_f(x(threshold) - plot_l)}" height="{bottom - top}"/>',
        f'<line class="zero" x1="{_f(x(threshold))}" y1="{top - 6}" x2="{_f(x(threshold))}" '
        f'y2="{bottom}"/>',
        f'<text x="{_f(x(threshold) + 4)}" y="{top - 8}" class="t-strong">'
        f"{escape(threshold_label)}</text>",
    ]
    for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
        parts.append(
            f'<line class="grid" x1="{_f(x(tick))}" y1="{top}" x2="{_f(x(tick))}" y2="{bottom}"/>'
        )
        label = f"{tick:.2f}".rstrip("0").rstrip(".").replace(".", ",")
        parts.append(
            f'<text x="{_f(x(tick))}" y="{bottom + 16}" text-anchor="middle">{label}</text>'
        )
    for i, row in enumerate(rows):
        cy = top + i * row_h + row_h / 2
        parts.append(f'<text x="0" y="{_f(cy + 4)}" class="t-label">{escape(row.label)}</text>')
        css = "im-dot" if row.below else "im-dot is-ns"
        parts.append(shape("circle", x(row.value), cy, 5.5, css))
        parts.append(
            f'<text x="{plot_r + 10}" y="{_f(cy + 4)}" class="t-strong">'
            f"{escape(row.value_text)}</text>"
        )
    parts.append(
        f'<text x="{_f((plot_l + plot_r) / 2)}" y="{bottom + 34}" text-anchor="middle">'
        f"{escape(axis_label)}</text>"
    )
    parts.append("</svg>")
    return Markup("".join(parts))


# --- T-035: polls against the result over time ------------------------------------------------


@dataclass(frozen=True)
class DeviationPoint:
    """One poll of one house for one party: its signed deviation from the result (M-3.5)."""

    days_before: float
    value: float
    house_index: int
    side: str
    """``above``, ``below``, ``close`` (inside the close band) or ``unbanded`` (no band in
    build/): a display category, never a new figure."""
    final: bool = False
    unverified: bool = False
    label: str = ""


def deviation_over_time(
    points: Sequence[DeviationPoint],
    *,
    band: float | None,
    extent: float,
    days: int,
    title: str,
    desc: str,
    zero_label: str,
    band_label: str,
    axis_label: str,
    css_id: str = "dv",
    width: int = 340,
    height: int = 210,
) -> Markup:
    """One party at one election: every house's polls as deviations from the result.

    The horizontal line at 0 is the official result; the grey band around it is the M-3.5
    "close" band (when build/ has one); the x axis runs from ``days`` before the vote to the
    vote. Each house keeps its shape (as on the target plot); a house's polls are joined by a
    thin line and its final poll is drawn larger.
    """
    left, right, top, bottom = 40, width - 10, 12, height - 34
    span = max(days, 1)

    def x(d: float) -> float:
        d = max(min(d, span), 0)
        return left + (span - d) / span * (right - left)

    def y(v: float) -> float:
        v = max(-extent, min(extent, v))
        return top + (extent - v) / (2 * extent) * (bottom - top)

    parts = [
        f'<svg class="chart chart--deviation" viewBox="0 0 {width} {height}" role="img" '
        f'aria-labelledby="{css_id}-t {css_id}-d">',
        f'<title id="{css_id}-t">{escape(title)}</title>',
        f'<desc id="{css_id}-d">{escape(desc)}</desc>',
    ]
    if band is not None and band > 0:
        parts.append(
            f'<rect class="close-band" x="{left}" y="{_f(y(band))}" width="{right - left}" '
            f'height="{_f(y(-band) - y(band))}"><title>{escape(band_label)}</title></rect>'
        )
    step = 5.0 if extent <= 20 else 10.0
    tick = step
    while tick <= extent + 1e-9:
        for v in (-tick, tick):
            label = f"+{_f(v)}" if v > 0 else f"\u2212{_f(-v)}"
            parts.append(
                f'<line class="grid" x1="{left}" y1="{_f(y(v))}" x2="{right}" y2="{_f(y(v))}"/>'
            )
            parts.append(
                f'<text x="{left - 4}" y="{_f(y(v) + 4)}" text-anchor="end">{label}</text>'
            )
        tick += step
    for d in range(0, span + 1, 30):
        parts.append(f'<text x="{_f(x(d))}" y="{bottom + 15}" text-anchor="middle">{d}</text>')
    parts.append(
        f'<text x="{_f((left + right) / 2)}" y="{bottom + 30}" text-anchor="middle">'
        f"{escape(axis_label)}</text>"
    )
    parts.append(
        f'<line class="zero" x1="{left}" y1="{_f(y(0))}" x2="{right}" y2="{_f(y(0))}"/>'
        f'<text x="{left - 4}" y="{_f(y(0) + 4)}" text-anchor="end" class="t-strong">'
        f"{escape(zero_label)}</text>"
    )
    for h in sorted({p.house_index for p in points}):
        line = sorted((p for p in points if p.house_index == h), key=lambda p: -p.days_before)
        if len(line) > 1:
            pts = " ".join(f"{_f(x(p.days_before))},{_f(y(p.value))}" for p in line)
            parts.append(f'<polyline class="dv-line" points="{pts}"/>')
    for p in sorted(points, key=lambda p: p.final):
        css = f"dv-dot dv-{p.side}"
        if p.final:
            css += " is-final"
        if p.unverified:
            css += " is-unverified"
        kind = SHAPES[p.house_index % len(SHAPES)]
        mark = shape(kind, x(p.days_before), y(p.value), 5.5 if p.final else 4.0, css)
        if p.label:
            tag = mark[1:].split(" ", 1)[0]
            mark = mark[:-2] + f"><title>{escape(p.label)}</title></{tag}>"
        parts.append(mark)
    parts.append(f'<line class="axis" x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}"/>')
    parts.append("</svg>")
    return Markup("".join(parts))

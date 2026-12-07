"""View models of the prototype pages, built from :class:`~sondaje.site.data.SiteData`.

Every number shown is a value of a ``build/`` table, formatted for the Romanian UI. The code
here selects, sorts, counts and formats rows; it computes no metric. The few display rules
(which bar is solid, which cell is coloured, when the equal-weight value is shown) compare a
pipeline value with a threshold and are listed below with their source.
"""

import datetime as dt
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from markupsafe import Markup, escape

from sondaje.site import routes, svg
from sondaje.site.behaviour_view import BehaviourViews
from sondaje.site.data import ALL_ELECTIONS, OTHERS, SiteData
from sondaje.site.fmt import Locale
from sondaje.site.modes import SiteConfig
from sondaje.site.previews import PreviewViews
from sondaje.site.public_pages import PublicPages
from sondaje.site.replies_view import ReplyViews
from sondaje.site.result_first import ResultFirst
from sondaje.site.sources import (
    ROLE_CROSS_CHECK,
    ROLE_INVENTORY,
    ROLE_NOTES,
    ROLE_PRIMARY,
    ROLE_RESULTS,
    SourceIndex,
)
from sondaje.site.trust_view import TrustViews

# --- Display rules (thresholds applied to pipeline values, never metrics) --------------------

EQUAL_WEIGHT_SHOW_PP = 2.0
"""Show the equal-weight house effect next to the recency-weighted one when they differ by
more than this (owner decision 2026-11-28, T-025; T-030 fix 10)."""
ALPHA = 0.05
"""Level below which a q-value of the cross-election tests counts as a clear deviation
(M-4.5, the wording of docs/reports/first-analysis.md section 6)."""
Z_95 = 1.96
"""Half-width, in standard errors, of a poll's 95% sampling band (M-4.1; the report counts
errors with |z| > 1.96)."""
HEAT_STEPS: tuple[float, ...] = (2.0, 5.0)
"""Heatmap colour steps by absolute value, in pp: under 2, 2 to 5, 5 and over (T-033, three
steps per side instead of five; visual-language.md §5)."""
HEAT_RAMP: tuple[int, ...] = (2, 3, 5)
"""The step of the T-031 ramp (``--heat-over-N`` / ``--heat-under-N``) used for each of the
three steps, so the steps stay far apart in lightness."""
MIN_POLLS_LINE = 3
"""Below this many polls, the timeline shows dots only (storyboard §5)."""
ANNULLED = "annulled"
"""Registry ``status`` of an annulled round (ADR-0020): its name says so, and its page carries
the notice."""


@dataclass
class Page:
    route: str
    template: str
    nav: str
    title: str
    context: dict[str, Any] = field(default_factory=dict)
    file: str | None = None
    """Output file relative to the site root, when it is not ``<route>/index.html`` (404)."""
    sitemap: bool = True
    """A canonical page of the site: listed in ``sitemap.xml`` and in the route ledger."""
    share: Any = None
    """The page's :class:`~sondaje.site.previews.Share`: ``og:*`` text and ``og.png`` (T-055)."""


def _present(value: Any) -> bool:
    return not Locale.is_missing(value)


def _f(value: Any) -> float | None:
    return float(value) if _present(value) else None


class SourceLinks:
    """Per-page collector of the source buttons (↗) and their popovers (T-030 fix 9)."""

    def __init__(self, index: SourceIndex, t: Locale) -> None:
        self._index = index
        self._t = t
        self._polls: dict[str, None] = {}
        self._results: dict[str, None] = {}

    def _button(self, target: str, label: str) -> Markup:
        return Markup(
            f'<button type="button" class="src-btn" popovertarget="{escape(target)}" '
            f'aria-label="{escape(label)}" title="{escape(label)}">\u2197</button>'
        )

    def poll(self, poll_id: str) -> Markup:
        if not self._index.has_poll(poll_id):
            return Markup("")
        self._polls[poll_id] = None
        return self._button(f"pop-{poll_id}", self._t("popover.open_label"))

    def result(self, election_id: str) -> Markup:
        self._results[election_id] = None
        return self._button(f"pop-result-{election_id}", self._t("popover.results_link"))

    def verification_tag(self, poll_id: str) -> Markup:
        if not self._index.has_poll(poll_id) or self._index.poll(poll_id).verified:
            return Markup("")
        t = self._t
        return Markup(
            f'<span class="tag tag--reduced" title="{escape(t("verification.reduced_long"))}">'
            f"{escape(t('verification.reduced'))}</span>"
        )

    def _documents(self, documents: Iterable[Any]) -> str:
        t = self._t
        roles = {
            ROLE_PRIMARY: "popover.role_primary",
            ROLE_INVENTORY: "popover.role_inventory",
            ROLE_NOTES: "popover.role_notes",
            ROLE_RESULTS: "popover.role_results",
            ROLE_CROSS_CHECK: "popover.role_cross_check",
        }
        items = []
        for doc in documents:
            links = [
                f'<a href="{escape(doc.source_url)}" target="_blank" rel="noopener noreferrer">'
                f"{escape(t('popover.original'))} \u2197</a>"
            ]
            if doc.archive_url:
                links.append(
                    f'<a href="{escape(doc.archive_url)}" target="_blank" '
                    f'rel="noopener noreferrer">{escape(t("popover.archive"))} \u2197</a>'
                )
            else:
                links.append(f'<span class="subtle">{escape(t("popover.no_archive"))}</span>')
            meta = " · ".join(
                v
                for v in (
                    f"<cite>{escape(doc.title)}</cite>" if doc.title else "",
                    escape(t.date(doc.published_date)) if doc.published_date else "",
                )
                if v
            )
            items.append(
                f'<li><p class="popover__role">{escape(t(roles[doc.role]))}</p>'
                f"<p>{' · '.join(links)}</p>"
                + (f'<p class="subtle">{meta}</p>' if meta else "")
                + f'<p class="subtle mono" title="{escape(t("popover.hash"))}">'
                f"{escape(t('popover.hash'))}: {escape(doc.sha256[:16])}…</p>"
                f'<p><a href="{routes.source_document(doc.document_id)}">'
                f"{escape(doc.document_id)}</a></p></li>"
            )
        return "".join(items)

    def popovers(self) -> Markup:
        t = self._t
        out = []
        for poll_id in self._polls:
            sources = self._index.poll(poll_id)
            level = (
                t("verification.full_long") if sources.verified else t("verification.reduced_long")
            )
            source_type = (
                t(f"verification.source_type_{sources.source_type}")
                if t.has(f"verification.source_type_{sources.source_type}")
                else sources.source_type
            )
            out.append(
                f'<div id="pop-{escape(poll_id)}" popover class="popover">'
                f'<p class="popover__title">{escape(t("popover.title_poll"))}</p>'
                f'<p class="mono subtle">{escape(poll_id)}</p>'
                f"<p><strong>{escape(t('popover.level'))}:</strong> {escape(level)} "
                f'<span class="subtle">({escape(source_type)})</span></p>'
                f'<ul class="popover__docs">{self._documents(sources.documents)}</ul>'
                f'<p><a href="{routes.SOURCES}">{escape(t("popover.sources_page"))}</a> · '
                f'<button type="button" class="link-btn" popovertarget="pop-{escape(poll_id)}" '
                f'popovertargetaction="hide">{escape(t("popover.close"))}</button></p></div>'
            )
        for election_id in self._results:
            sources = self._index.result(election_id)
            out.append(
                f'<div id="pop-result-{escape(election_id)}" popover class="popover">'
                f'<p class="popover__title">{escape(t("popover.title_result"))}</p>'
                f"<p><strong>{escape(t('popover.level'))}:</strong> "
                f"{escape(t('verification.source_type_official'))}</p>"
                f'<ul class="popover__docs">{self._documents(sources.documents)}</ul>'
                f'<p><a href="{routes.SOURCES}">{escape(t("popover.sources_page"))}</a> · '
                f'<button type="button" class="link-btn" '
                f'popovertarget="pop-result-{escape(election_id)}" popovertargetaction="hide">'
                f"{escape(t('popover.close'))}</button></p></div>"
            )
        return Markup("".join(out))


class SiteBuilder(ResultFirst, TrustViews, BehaviourViews, ReplyViews, PublicPages, PreviewViews):
    """Builds the view model of every page of the prototype."""

    def __init__(
        self,
        data: SiteData,
        locale: Locale,
        *,
        generated: dt.date | None = None,
        fixtures: bool = False,
        config: SiteConfig | None = None,
    ) -> None:
        self.data = data
        self.t = locale
        self.config = config or SiteConfig(generated=generated or dt.date.today())
        self.generated = self.config.generated
        self.fixtures = fixtures
        self.index = SourceIndex(
            data.canonical_polls,
            data.poll_manifests,
            data.inventories,
            data.results,
            data.election_manifests,
        )

    # --- labels -------------------------------------------------------------------------------

    def election_label(self, election_id: str) -> str:
        row = self.data.registry.election_row(election_id)
        year = str(row["election_date"])[:4]
        kind = row["election_type"]
        key = f"election_names.{kind}" if self.t.has(f"election_names.{kind}") else None
        if key is None:
            return self.t("election_names.other", name=row["name"])
        if str(row.get("status", "")) == ANNULLED and self.t.has(f"{key}_annulled"):
            key = f"{key}_annulled"
        return self.t(key, year=year, round=row["round"])

    def annulled_caveat(self, election_id: str) -> str:
        """The short notice of an annulled round (ADR-0020) on a page of one of its findings."""
        row = self.data.registry.election_row(election_id)
        return self.t("caveat_band.annulled") if str(row.get("status", "")) == ANNULLED else ""

    def entity_label(self, entity_id: str) -> str:
        if entity_id == OTHERS:
            return self.t("common.others")
        row = self.data.registry.entity_row(entity_id)
        return entity_id if row is None else str(row["short_name"] or row["name"])

    def entity_colour(self, entity_id: str) -> str | None:
        row = self.data.registry.entity_row(entity_id)
        return None if row is None or not row["color"] else str(row["color"])

    def house_label(self, pollster_id: str) -> str:
        return self.data.registry.pollster_name(pollster_id)

    def days(self, n: Any) -> str:
        return self.t.count(int(float(n)), "common.days_one", "common.days_many")

    def polls_count(self, n: int) -> str:
        return self.t.count(n, "common.polls_one", "common.polls_many")

    def houses_count(self, n: int) -> str:
        return self.t.count(n, "common.houses_one", "common.houses_many")

    def window(self) -> str:
        return self.days(self.data.config.window_days)

    def join(self, items: list[str]) -> str:
        if len(items) <= 1:
            return "".join(items)
        return self.t("common.list_sep").join(items[:-1]) + self.t("common.list_and") + items[-1]

    def pp(self, value: Any, digits: int = 2) -> str:
        return self.t.signed(value, digits)

    # --- shared page parts --------------------------------------------------------------------

    def base_context(self, links: SourceLinks) -> dict[str, Any]:
        data, t, config = self.data, self.t, self.config
        retrieved = max((v for v in data.canonical_polls.get("retrieved_at", []) if v), default="")
        return {
            "t": t,
            "routes": routes,
            "links": links,
            "fixtures": self.fixtures,
            "public": config.public,
            "mode": config.mode,
            "noindex": False,
            "generated": t.date(self.generated.isoformat()),
            "data_date": t.date(config.data_date) if config.data_date else "",
            "data_version": config.data_version,
            "asset_version": config.data_version or self.generated.isoformat(),
            "licences": {
                "code": routes.repository_file("LICENSE"),
                "data": routes.repository_file("LICENSE-DATA"),
            },
            "footer": t(
                "site.footer",
                polls=len(data.polls),
                retrieved=t.date(retrieved) if retrieved else t("common.na"),
            ),
            "preliminary": t(
                "preliminary.body",
                elections=len(data.election_ids),
                houses=len(data.pollster_ids),
            ),
            "heat_steps": self.heat_legend(),
            "nav_items": [
                ("pollsters", routes.POLLSTERS),
                ("elections", routes.ELECTIONS),
                ("heatmap", routes.heatmap(routes.DEFAULT_MEASURE)),
                ("sources", routes.SOURCES),
                ("methodology", routes.METHODOLOGY),
            ],
        }

    def poll_status(self, poll: pd.Series) -> str:
        t = self.t
        if poll["published_after_vote"]:
            return t("after_vote.notice")
        if not poll["eligible"]:
            reason = str(poll["exclusion_reason"])
            key = f"exclusion.{reason}"
            return t(key) if t.has(key) else t("exclusion.other", reason=reason)
        if poll["final_poll"]:
            return t("poll_status.final")
        if poll["in_window"]:
            return t("poll_status.in_window", window=self.window())
        if float(poll["days_before"]) <= self.data.config.campaign_days:
            return t("poll_status.campaign")
        return t("poll_status.outside")

    def poll_rows(self, polls: pd.DataFrame, links: SourceLinks) -> list[dict[str, Any]]:
        t = self.t
        out = []
        polls = polls.sort_values(
            ["election_date", "fieldwork_end", "poll_id"], na_position="first"
        )
        for _, poll in polls.iterrows():
            out.append(
                {
                    "poll_id": poll["poll_id"],
                    "house": self.house_label(poll["pollster_id"]),
                    "house_route": routes.pollster(poll["pollster_id"]),
                    "election": self.election_label(poll["election_id"]),
                    "fieldwork": t(
                        "common.date_range",
                        start=t.date(poll["fieldwork_start"]),
                        end=t.date(poll["fieldwork_end"]),
                    ),
                    "published": t.date(poll["published_date"]),
                    "days": self.days(poll["days_before"])
                    if _present(poll["days_before"])
                    else t("common.na"),
                    "status": self.poll_status(poll),
                    "after_vote": bool(poll["published_after_vote"]),
                    "final": bool(poll["final_poll"]),
                    "scenario": "" if poll["headline"] else str(poll.get("scenario", "") or ""),
                    "src": links.poll(poll["poll_id"]),
                    "verification": links.verification_tag(poll["poll_id"]),
                }
            )
        return out

    def last_eligible(self, election_id: str, pollster_id: str) -> str:
        polls = self.data.polls
        eligible = polls[
            (polls["election_id"] == election_id)
            & (polls["pollster_id"] == pollster_id)
            & polls["eligible"]
        ]
        if eligible.empty:
            return self.t("states.no_eligible")
        return self.t("states.last_eligible", days=self.days(eligible["days_before"].min()))

    def equal_weight_note(
        self, election_id: str, pollster_id: str, entity_id: str, he: Any
    ) -> tuple[str, str]:
        """The equal-weight he, when it differs from the recency-weighted one by > 2 pp."""
        equal = self.data.house_effects_equal
        row = equal[
            (equal["election_id"] == election_id)
            & (equal["pollster_id"] == pollster_id)
            & (equal["entity_id"] == entity_id)
        ]
        if row.empty or not _present(he) or not _present(row.iloc[0]["he"]):
            return "", ""
        value = float(row.iloc[0]["he"])
        if abs(value - float(he)) <= EQUAL_WEIGHT_SHOW_PP:
            return "", ""
        return (
            self.t("states.equal_weight", value=self.pp(value)),
            self.t(
                "states.equal_weight_long",
                value=self.pp(value),
                threshold=self.t.number(EQUAL_WEIGHT_SHOW_PP, 0),
            ),
        )

    def he_range(self, election_id: str, pollster_id: str, entity_id: str) -> pd.Series | None:
        table = self.data.he_stability
        row = table[
            (table["election_id"] == election_id)
            & (table["pollster_id"] == pollster_id)
            & (table["entity_id"] == entity_id)
        ]
        return None if row.empty else row.iloc[0]

    def che_stability(self, election_id: str, pollster_id: str, entity_id: str) -> pd.Series | None:
        table = self.data.che_stability
        row = table[
            (table["election_id"] == election_id)
            & (table["pollster_id"] == pollster_id)
            & (table["entity_id"] == entity_id)
        ]
        return None if row.empty else row.iloc[0]

    @staticmethod
    def ci_clear(low: Any, high: Any) -> bool:
        """The 90% interval lies on one side of zero (visual-language.md §6)."""
        return _present(low) and _present(high) and (float(low) > 0 or float(high) < 0)

    def final_poll(self, election_id: str, pollster_id: str) -> pd.Series | None:
        table = self.data.final_polls
        row = table[(table["election_id"] == election_id) & (table["pollster_id"] == pollster_id)]
        return None if row.empty else row.iloc[0]

    def z_row(self, poll_id: str, entity_id: str) -> pd.Series | None:
        table = self.data.z_scores
        row = table[(table["poll_id"] == poll_id) & (table["entity_id"] == entity_id)]
        return None if row.empty else row.iloc[0]

    # --- visual summaries (T-033) ---------------------------------------------------------------

    def election_short(self, election_id: str) -> str:
        row = self.data.registry.election_row(election_id)
        key = f"election_short.{row['election_type']}"
        if not self.t.has(key):
            return self.election_label(election_id)
        if str(row.get("status", "")) == ANNULLED and self.t.has(f"{key}_annulled"):
            key = f"{key}_annulled"
        return self.t(key, year=str(row["election_date"])[:4], round=row["round"])

    def campaign_cells(
        self, election_id: str | None = None, pollster_id: str | None = None
    ) -> pd.DataFrame:
        """Campaign house effects that have a value, for a party or candidate (not "others").

        The rows that the counts of clear campaign deviations are taken over, on every screen.
        """
        effects = self.data.campaign_effects
        mask = (
            (effects["entity_id"] != OTHERS)
            & (effects["status"] != "no_reference")
            & effects["che"].notna()
        )
        if election_id is not None:
            mask &= effects["election_id"] == election_id
        if pollster_id is not None:
            mask &= effects["pollster_id"] == pollster_id
        cells = effects[mask]
        clear = [
            self.ci_clear(low, high)
            for low, high in zip(cells["ci90_low"], cells["ci90_high"], strict=True)
        ]
        return cells.assign(clear=clear)

    def largest_clear(self, cells: pd.DataFrame) -> pd.Series | None:
        """The clear campaign deviation with the largest magnitude, preferring ``ok`` rows."""
        clear = cells[cells["clear"]]
        if clear.empty:
            return None
        ok = clear[clear["status"] == "ok"]
        pool = ok if not ok.empty else clear
        return pool.loc[pool["che"].abs().idxmax()]

    def accuracy_rows(self, election_id: str) -> list[tuple[pd.Series, int]]:
        """Final polls of an election by mean error on the common set (M-2.8), ascending.

        The second item is the house's position in :meth:`SiteData.baseline_rankings`, which
        gives its mark on the target plot.
        """
        ranks = self.data.baseline_rankings(election_id)
        indexed = [(row, i) for i, (_, row) in enumerate(ranks.iterrows())]
        return sorted(indexed, key=lambda item: (float(item[0]["mae_common"]), item[1]))

    def accuracy_extent(self) -> float:
        values = self.data.rankings.loc[
            self.data.rankings["election_id"] != ALL_ELECTIONS, "mae_common"
        ].dropna()
        return svg.nice_extent(list(values), minimum=5.0, step=5.0)

    def accuracy_chart(
        self,
        election_id: str,
        *,
        css_id: str,
        extent: float | None = None,
        compact: bool = False,
        shapes: bool = True,
    ) -> Markup | None:
        """The houses' mean error against the result on the common set of one election."""
        t = self.t
        rows = self.accuracy_rows(election_id)
        if not rows:
            return None
        bars = []
        for rank, index in rows:
            bars.append(
                svg.MagnitudeRow(
                    label=self.house_label(rank["pollster_id"]),
                    value=float(rank["mae_common"]),
                    value_text=f"{t.number(rank['mae_common'], 2)} {t('common.pp')}",
                    sublabel=""
                    if compact
                    else t("accuracy.sublabel", days=self.days(rank["days_before"])),
                    shape=svg.SHAPES[index % len(svg.SHAPES)] if shapes and not compact else None,
                    unverified=self.data.verified(rank["poll_id"]) is False,
                )
            )
        k = int(rows[0][0]["k_common"])
        kwargs = {
            "title": f"{t('accuracy.title')} · {self.election_label(election_id)}",
            "desc": "; ".join(f"{b.label}: {b.value_text}" for b in bars),
            "axis_label": t("accuracy.axis", k=k),
            "extent": extent,
        }
        if compact:
            return svg.magnitude_bars(bars, css_id=css_id, width=340, label_width=92, **kwargs)
        return svg.responsive(
            svg.magnitude_bars(bars, css_id=css_id, width=560, label_width=120, **kwargs),
            svg.magnitude_bars(
                bars, css_id=f"{css_id}-n", width=svg.NARROW_WIDTH, label_width=96, **kwargs
            ),
        )

    def ra_summary(self, pollster_id: str) -> dict[str, Any]:
        """Per election: the final poll's mean error minus the other houses' median (M-2.6)."""
        t, data = self.t, self.data
        ra = data.relative_accuracy[data.relative_accuracy["pollster_id"] == pollster_id]
        items = []
        for election_id in data.election_ids:
            row = ra[ra["election_id"] == election_id]
            if row.empty or not _present(row.iloc[0]["ra"]):
                continue
            items.append((election_id, float(row.iloc[0]["ra"])))
        closer = [e for e, v in items if v < 0]
        further = [e for e, v in items if v > 0]
        chart = None
        if items:
            bars = [
                svg.BarRow(
                    label=self.election_short(e),
                    value=v,
                    value_text=f"{self.pp(v)} {t('common.pp')}",
                    fill="neutral",
                )
                for e, v in items
            ]
            kwargs = {
                "title": f"{t('pollster.ra_chart_title')} · {self.house_label(pollster_id)}",
                "desc": "; ".join(f"{b.label}: {b.value_text}" for b in bars),
                "under_label": f"\u2190 {t('pollster.ra_closer')}",
                "over_label": f"{t('pollster.ra_further')} \u2192",
                "axis_label": t("pollster.ra_axis"),
            }
            chart = svg.responsive(
                svg.diverging_bars(bars, css_id="ra", width=560, label_width=150, **kwargs),
                svg.diverging_bars(
                    bars, css_id="ra-n", width=svg.NARROW_WIDTH, label_width=124, **kwargs
                ),
            )
        return {"items": items, "closer": closer, "further": further, "chart": chart}

    def headline(self, pollster_id: str) -> dict[str, Any]:
        """The big number and the one-line conclusion that open a pollster card (ADR-0010).

        The number counts elections, so no party is named and no value is averaged across
        elections (owner decision 2026-11-28).
        """
        t = self.t
        name = self.house_label(pollster_id)
        summary = self.ra_summary(pollster_id)
        n = len(summary["items"])
        grade = self.grade_state(pollster_id)
        if n == 0:
            return {
                "number": t("common.na"),
                "number_label": t("pollster.headline_label"),
                "text": t("pollster.headline_none", name=name),
                "meta": t("pollster.headline_none_meta"),
                "tags": ["na", "nograde"],
                "chart": None,
            }
        closer = len(summary["closer"])
        if n == 1:
            key = "pollster.headline_one_closer" if closer else "pollster.headline_one_further"
        elif closer == n:
            key = "pollster.headline_all"
        elif closer == 0:
            key = "pollster.headline_zero"
        else:
            key = "pollster.headline_some"
        tags = ["noci"]
        if grade["certainty"] == "low":
            tags.append("low")
        if grade["state"] == "unrated":
            tags.append("nograde")
        return {
            "number": t("pollster.headline_number", closer=closer, n=n),
            "number_label": t("pollster.headline_label"),
            "text": t(key, name=name, closer=closer, n=n),
            "meta": t(
                "pollster.headline_meta",
                certainty=grade["certainty_label"],
                n=t.count(n, "common.elections_one", "common.elections_many"),
            ),
            "tags": tags,
            "chart": summary["chart"],
        }

    # --- pages ----------------------------------------------------------------------------------

    def pages(self) -> Iterator[Page]:
        data = self.data
        yield self.home()
        yield self.leaderboard()
        for pollster_id in data.pollster_ids:
            yield self.pollster(pollster_id)
        yield self.elections_index()
        for election_id in data.election_ids:
            yield self.election(election_id)
        yield self.redirect(routes.HOUSE_EFFECTS, routes.heatmap(routes.DEFAULT_MEASURE))
        for measure in routes.MEASURES:
            yield self.pooled_bias() if measure == "final" else self.heatmap_pooled(measure)
            for election_id in data.election_ids:
                yield self.heatmap(election_id, measure)
        for _, row in data.campaign_effects.iterrows():
            yield self.timeline(row["election_id"], row["pollster_id"], row["entity_id"])
        for _, row in data.house_effects.iterrows():
            yield self.final_finding(row["election_id"], row["pollster_id"], row["entity_id"])
        yield from self.pooled_findings()
        yield self.compare_picker()
        for houses in self.comparison_sets():
            yield self.compare_page(houses)
        yield self.methodology()
        yield self.sources()
        yield self.journalists()

    def _page(
        self, route: str, template: str, nav: str, title: str, links: SourceLinks, **context: Any
    ) -> Page:
        ctx = self.base_context(links)
        ctx.update(context)
        ctx["page_title"] = title
        ctx["nav"] = nav
        ctx["route"] = route
        ctx["canonical"] = self.config.absolute(route)
        ctx["attribution"] = self.t(
            "reuse.attribution_text",
            brand=self.t("site.brand"),
            title=title,
            date=ctx["data_date"] or ctx["generated"],
            url=ctx["canonical"],
        )
        # T-055: the page's preview; its og:* tags and share control are public mode only.
        share = self.share(route, title)
        ctx["og_share"] = share
        ctx["share_control"] = share if self.config.public and share.shareable else None
        ctx["og_image"] = f"{self.config.absolute(share.image_route)}?v={ctx['asset_version']}"
        ctx["data_date_iso"] = self.config.data_date
        return Page(route, template, nav, title, ctx, share=share)

    def redirect(self, route: str, target: str) -> Page:
        """A static redirect (sharing.md §4.1: ``/efecte-de-casa/`` -> the default measure)."""
        links = SourceLinks(self.index, self.t)
        page = self._page(
            route, "redirect.html.j2", "", self.t("nav.heatmap"), links, target=target
        )
        page.sitemap = False
        return page

    def home(self) -> Page:
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        screens = [
            ("pollsters", routes.POLLSTERS),
            ("elections", routes.ELECTIONS),
            ("heatmap", routes.heatmap(routes.DEFAULT_MEASURE)),
            ("methodology", routes.METHODOLOGY),
            ("sources", routes.SOURCES),
        ]
        findings = [
            self.kf_common(),
            self.kf_verdicts(),
            self.kf_largest_constant(),
            self.kf_accuracy(),
        ]
        common, verdicts = findings[0], findings[1]
        conclusion = t(
            "home.conclusion",
            elections=len(data.election_ids),
            houses=len(data.pollster_ids),
        )
        if verdicts.get("n"):
            conclusion += " " + t("home.conclusion_verdicts", k=verdicts["k"], n=verdicts["n"])
        if common.get("shared"):
            conclusion += " " + t("home.conclusion_common", n=common["shared"])
        canonical = data.canonical_polls
        verified = int((canonical["verified"].str.lower() == "true").sum())
        return self._page(
            routes.HOME,
            "home.html.j2",
            "home",
            t("home.title"),
            links,
            conclusion=conclusion,
            conclusion_meta=t("home.conclusion_meta", elections=len(data.election_ids)),
            stats=[
                (t("home.stat_elections"), len(data.election_ids), ""),
                (t("home.stat_houses"), len(data.pollster_ids), ""),
                (t("home.stat_polls"), len(data.polls), ""),
                (
                    t("home.stat_verified"),
                    verified,
                    t("pollster.of", total=len(canonical)),
                ),
            ],
            findings=findings,
            screens=[
                {"title": t(f"nav.{key}"), "desc": t(f"home.{key}_desc"), "route": route}
                for key, route in screens
            ],
        )

    def _finding(self, topic: str, **values: Any) -> dict[str, Any]:
        base = {
            "topic": self.t(f"home.kf_{topic}_topic"),
            "number": self.t("common.na"),
            "number_label": "",
            "text": "",
            "meta": "",
            "tags": [],
            "chart": None,
            "charts": [],
            "route": routes.HOME,
            "link": "",
            "wide": False,
        }
        base.update(values)
        return base

    def kf_accuracy(self) -> dict[str, Any]:
        """Key finding 1: how far the final polls were from the result, election by election."""
        t, data = self.t, self.data
        ranks = data.rankings[
            (data.rankings["election_id"] != ALL_ELECTIONS) & data.rankings["mae_common"].notna()
        ]
        if ranks.empty:
            return self._finding(
                "accuracy",
                text=t("home.kf_accuracy_none"),
                tags=["na"],
                route=routes.POLLSTERS,
                link=t("home.kf_accuracy_link"),
                range=t("common.na"),
            )
        low = ranks.loc[ranks["mae_common"].idxmin()]
        high = ranks.loc[ranks["mae_common"].idxmax()]
        value_range = t(
            "home.kf_accuracy_number",
            low=t.number(low["mae_common"], 2),
            high=t.number(high["mae_common"], 2),
        )
        extent = self.accuracy_extent()
        charts = []
        for election_id in data.election_ids:
            chart = self.accuracy_chart(
                election_id, css_id=f"kf-acc-{election_id}", extent=extent, compact=True
            )
            if chart is not None:
                charts.append(
                    {
                        "label": self.election_label(election_id),
                        "route": routes.election(election_id),
                        "chart": chart,
                    }
                )
        return self._finding(
            "accuracy",
            number=value_range,
            number_label=t("home.kf_accuracy_unit"),
            text=t("home.kf_accuracy_text", elections=len(charts), range=value_range),
            meta=t("home.kf_accuracy_meta"),
            tags=["noci"],
            charts=charts,
            route=routes.POLLSTERS,
            link=t("home.kf_accuracy_link"),
            wide=True,
            range=value_range,
        )

    def campaign_css(self, row: pd.Series) -> str:
        """Heat class of a campaign house effect: coloured only when the 90% interval excludes
        zero (visual-language.md §6); dashed when it rests on fewer than 3 evaluated polls."""
        if row["status"] == "no_reference" or not _present(row["che"]):
            return "is-insufficient"
        clear = self.ci_clear(row["ci90_low"], row["ci90_high"])
        css = self.heat_class(float(row["che"])) if clear else "is-ns"
        return f"{css} is-low" if row["status"] == "few_polls" else css

    # Pollster index: the leaderboard, per election (fix 11) ----------------------------------

    def leaderboard(self) -> Page:
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        cards = [
            {
                "name": self.house_label(pid),
                "route": routes.pollster(pid),
                "coverage": t(
                    "pollsters.final_in",
                    n=data.elections_with_final_poll(pid) or 0,
                    total=len(data.election_ids),
                ),
                "grade": self.grade_state(pid),
            }
            for pid in data.pollster_ids
        ]
        blocks = []
        for election_id in data.election_ids:
            ranks = data.baseline_rankings(election_id)
            rows = []
            for _, rank in ranks.iterrows():
                pid = rank["pollster_id"]
                final = self.final_poll(election_id, pid)
                rows.append(
                    {
                        "place": int(rank["rank_ra"])
                        if _present(rank["rank_ra"])
                        else t("common.na"),
                        "house": self.house_label(pid),
                        "route": routes.pollster(pid),
                        "days": self.days(rank["days_before"]),
                        "date": t.date(final["fieldwork_end"]) if final is not None else "",
                        "scope": t(f"scope.{final['target_scope']}") if final is not None else "",
                        "src": links.poll(rank["poll_id"]),
                        "verification": links.verification_tag(rank["poll_id"]),
                        "mae": t.number(rank["mae"], 2),
                        "k": int(rank["k"]),
                        "mae_common": t.number(rank["mae_common"], 2),
                        "k_common": int(rank["k_common"]),
                        "ra": self.pp(rank["ra"]),
                        "b": t.number(rank["b"], 3),
                        "grade": self.grade_state(pid),
                    }
                )
            without = [
                {
                    "house": self.house_label(pid),
                    "route": routes.pollster(pid),
                    "reason": self.last_eligible(election_id, pid),
                    "grade": self.grade_state(pid),
                }
                for pid in data.pollster_ids
                if pid not in set(ranks["pollster_id"])
            ]
            if len(ranks) > 1:
                best = ranks.loc[ranks["mae_common"].idxmin()]
                worst = ranks.loc[ranks["mae_common"].idxmax()]
                finding = t(
                    "leaderboard.election_finding",
                    best=self.house_label(best["pollster_id"]),
                    best_mae=t.number(best["mae_common"], 2),
                    worst=self.house_label(worst["pollster_id"]),
                    worst_mae=t.number(worst["mae_common"], 2),
                )
            else:
                finding = t("leaderboard.election_finding_single")
            stability = data.rank_stability[
                (data.rank_stability["election_id"] == election_id)
                & (data.rank_stability["metric"] == "ra")
            ]
            if stability.empty or bool(stability.iloc[0]["stable"]):
                stable_text = t("leaderboard.stable")
            else:
                stable_text = t("leaderboard.unstable", changed=stability.iloc[0]["changed_by"])
            blocks.append(
                {
                    "election_id": election_id,
                    "label": self.election_label(election_id),
                    "route": routes.election(election_id),
                    "date": t.date(data.registry.election_row(election_id)["election_date"]),
                    "finding": finding,
                    "stability": stable_text,
                    "houses": t("leaderboard.houses_compared", n=self.houses_count(len(ranks))),
                    "rows": rows,
                    "without": without,
                    "two_houses": len(ranks) == 2,
                    "chart": self.accuracy_chart(
                        election_id, css_id=f"acc-{election_id}", shapes=False
                    ),
                }
            )
        closest = []
        for election_id in data.election_ids:
            ranks = data.baseline_rankings(election_id)
            if len(ranks) > 1:
                best = ranks.loc[ranks["mae_common"].idxmin()]
                closest.append(
                    t(
                        "leaderboard.closest_item",
                        election=self.election_short(election_id),
                        house=self.house_label(best["pollster_id"]),
                        mae=t.number(best["mae_common"], 2),
                    )
                )
        conclusion = (
            t("leaderboard.conclusion", items=self.join(closest))
            if closest
            else t("leaderboard.conclusion_none")
        )
        return self._page(
            routes.POLLSTERS,
            "leaderboard.html.j2",
            "pollsters",
            t("leaderboard.title"),
            links,
            conclusion=conclusion,
            finding=t(
                "leaderboard.finding",
                elections=sum(1 for e in data.election_ids if data.config.in_graded(e)),
            ),
            cards=cards,
            blocks=blocks,
            overview=self.grade_overview(),
            compare_route=routes.COMPARE,
        )

    def _lead(self, pollster_id: str) -> str:
        """The second line of the balanced summary of a pollster card (ADR-0010; T-030 fix 2):
        campaign deviations and cross-election tests, without naming a party. The first line is
        :meth:`headline`."""
        t, data = self.t, self.data
        tests = data.tests[data.tests["pollster_id"] == pollster_id]
        tested = tests[tests["status"] == "tested"]
        clear = tested[(tested["t_q"] < ALPHA) | (tested["sign_q"] < ALPHA)]
        alpha = t.number(ALPHA, 2)
        effects = self.campaign_cells(pollster_id=pollster_id)
        campaign_clear = int(effects["clear"].sum())
        if campaign_clear:
            campaign = t("pollster.lead_campaign_clear", clear=campaign_clear, total=len(effects))
        else:
            campaign = t("pollster.lead_campaign_none", total=len(effects))
        if not clear.empty:
            across = t("pollster.lead_clear", n=len(clear), alpha=alpha)
        elif not tested.empty:
            across = t(
                "pollster.lead_no_clear",
                tested=t("pollster.lead_tested", n=len(tested), alpha=alpha),
            )
        else:
            across = t("pollster.lead_no_clear", tested=t("pollster.lead_untested"))
        return f"{campaign} {across} {t('pollster.lead_details')}"

    def _final_section(
        self, election_id: str, pollster_id: str, links: SourceLinks
    ) -> dict[str, Any]:
        t, data = self.t, self.data
        he = data.house_effects[
            (data.house_effects["election_id"] == election_id)
            & (data.house_effects["pollster_id"] == pollster_id)
        ]
        if he.empty:
            return {}
        order = {e: i for i, e in enumerate(data.entity_order(election_id))}
        he = he.assign(_o=he["entity_id"].map(order)).sort_values("_o")
        bars, rows = [], []
        for _, row in he.iterrows():
            entity = row["entity_id"]
            stab = self.he_range(election_id, pollster_id, entity)
            low = _f(stab["min"]) if stab is not None else None
            high = _f(stab["max"]) if stab is not None else None
            bars.append(
                svg.BarRow(
                    label=self.entity_label(entity),
                    swatch=self.entity_colour(entity),
                    value=_f(row["he"]),
                    value_text=self.pp(row["he"]),
                    low=low,
                    high=high,
                    fill="noci",
                    whisker="dotted",
                )
            )
            z = self.z_row(row["poll_id"], entity)
            rows.append(
                {
                    "entity": self.entity_label(entity),
                    "swatch": self.entity_colour(entity),
                    "entity_id": entity,
                    "he": self.pp(row["he"]),
                    "he_class": "over" if row["he"] > 0 else "under",
                    "range": t.interval(low, high, 2) if low is not None else t("common.na"),
                    "unstable": (
                        t("states.sign_unstable", where=stab["opposite_sign_in"])
                        if stab is not None and bool(stab["unstable"])
                        else ""
                    ),
                    "equal": self.equal_weight_note(election_id, pollster_id, entity, row["he"])[0],
                    "equal_long": self.equal_weight_note(
                        election_id, pollster_id, entity, row["he"]
                    )[1],
                    "se": t.number(z["se"], 2) if z is not None else t("common.na"),
                    "finding": routes.finding(pollster_id, entity, election_id, "final"),
                }
            )
        poll_id = he.iloc[0]["poll_id"]
        desc = "; ".join(f"{b.label}: {b.value_text}" for b in bars)
        chart = svg.diverging_bars(
            bars,
            title=f"{t('pollster.final_chart_title')} · {self.election_label(election_id)}",
            desc=desc,
            under_label=f"\u2190 {t('heatmap.legend_under')}",
            over_label=f"{t('heatmap.legend_over')} \u2192",
            axis_label=t("pollster.axis"),
            css_id=f"he-{election_id}",
        )
        verified = data.verified(poll_id)
        return {
            "chart": chart,
            "rows": rows,
            "poll_id": poll_id,
            "src": links.poll(poll_id),
            "verification": links.verification_tag(poll_id),
            "unverified_note": (
                t("verification.in_figure", polls=poll_id) if verified is False else ""
            ),
            "two_houses": bool((he["n_ref_houses"] == 1).all()),
            "days": self.days(he.iloc[0]["days_before"]),
        }

    def _campaign_section(self, election_id: str, pollster_id: str) -> dict[str, Any]:
        t, data = self.t, self.data
        effects = data.campaign_effects[
            (data.campaign_effects["election_id"] == election_id)
            & (data.campaign_effects["pollster_id"] == pollster_id)
        ]
        if effects.empty:
            return {}
        order = {e: i for i, e in enumerate(data.entity_order(election_id))}
        effects = effects.assign(_o=effects["entity_id"].map(order)).sort_values("_o")
        bars, rows = [], {}
        for _, row in effects.iterrows():
            entity = row["entity_id"]
            status = row["status"]
            clear = self.ci_clear(row["ci90_low"], row["ci90_high"])
            if status == "no_reference" or not _present(row["che"]):
                bars.append(
                    svg.BarRow(
                        label=self.entity_label(entity),
                        swatch=self.entity_colour(entity),
                        value=None,
                        value_text=t("states.no_reference"),
                    )
                )
            else:
                text = self.t.signed(row["che"], 1)
                bars.append(
                    svg.BarRow(
                        label=self.entity_label(entity),
                        swatch=self.entity_colour(entity),
                        value=float(row["che"]),
                        value_text=text if clear else f"\u2248 {text}",
                        low=_f(row["ci90_low"]),
                        high=_f(row["ci90_high"]),
                        fill="clear" if clear else "ns",
                        whisker="dashed" if status == "few_polls" else "solid",
                    )
                )
            stab = self.che_stability(election_id, pollster_id, entity)
            rows[entity] = {
                "che": self.t.signed(row["che"], 1)
                if _present(row["che"])
                else t("states.no_reference"),
                "ci": t.interval(row["ci90_low"], row["ci90_high"]),
                "clear": clear,
                "che_class": ("over" if row["che"] > 0 else "under") if clear else "subtle",
                "polls": f"{int(row['n_evaluated'])} / {int(row['n_polls'])}",
                "few": status == "few_polls",
                "status": status,
                "unstable": (
                    t("states.sign_unstable", where=stab["opposite_sign_in"])
                    if stab is not None and bool(stab["unstable"])
                    else ""
                ),
                "timeline": routes.finding(pollster_id, entity, election_id, "campaign"),
            }
        desc = "; ".join(f"{b.label}: {b.value_text}" for b in bars)
        chart = svg.diverging_bars(
            bars,
            title=f"{t('pollster.campaign_chart_title')} · {self.election_label(election_id)}",
            desc=desc,
            under_label=f"\u2190 {t('heatmap.legend_under')}",
            over_label=f"{t('heatmap.legend_over')} \u2192",
            axis_label=t("pollster.axis"),
            css_id=f"che-{election_id}",
        )
        return {"chart": chart, "rows": rows}

    def pollster(self, pollster_id: str) -> Page:
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        name = self.house_label(pollster_id)
        lead_meta = self._lead(pollster_id)
        polls = data.polls[data.polls["pollster_id"] == pollster_id]
        canonical = data.canonical_polls[data.canonical_polls["pollster_id"] == pollster_id]
        coverage = data.coverage[data.coverage["pollster_id"] == pollster_id]

        which, finals, campaign_only = [], [], []
        sections = []
        for election_id in data.election_ids:
            label = self.election_label(election_id)
            cov = coverage[coverage["election_id"] == election_id]
            has_final = not cov.empty and _present(cov.iloc[0]["final_days_before"])
            has_campaign = not data.campaign_effects[
                (data.campaign_effects["election_id"] == election_id)
                & (data.campaign_effects["pollster_id"] == pollster_id)
            ].empty
            if has_final:
                status = t("pollster.which_final_campaign")
                finals.append(label)
            elif has_campaign:
                status = t("pollster.which_campaign_only", window=self.window())
                campaign_only.append(label)
            else:
                status = t("pollster.which_none")
            which.append(
                {
                    "election": label,
                    "route": routes.election(election_id),
                    "status": status,
                    "final": has_final,
                }
            )
            if polls[polls["election_id"] == election_id].empty:
                continue
            final = self._final_section(election_id, pollster_id, links)
            campaign = self._campaign_section(election_id, pollster_id)
            entities = data.entity_order(election_id)
            final_rows = {r["entity_id"]: r for r in final.get("rows", [])}
            table = []
            for entity in entities:
                f_row = final_rows.get(entity)
                c_row = campaign.get("rows", {}).get(entity)
                if f_row is None and c_row is None:
                    continue
                table.append(
                    {
                        "entity": self.entity_label(entity),
                        "swatch": self.entity_colour(entity),
                        "final": f_row,
                        "campaign": c_row,
                    }
                )
            sections.append(
                {
                    "election_id": election_id,
                    "label": label,
                    "route": routes.election(election_id),
                    "heatmap": routes.heatmap("final", election_id),
                    "campaigns": routes.heatmap("campaign", election_id),
                    "final": final,
                    "campaign": campaign,
                    "table": table,
                    "no_final": "" if final else self.last_eligible(election_id, pollster_id),
                }
            )
        campaign_note = (
            t(
                "pollster.campaign_house_note",
                name=name,
                finals=self.join(finals),
                campaign=self.join(campaign_only),
            )
            if campaign_only and finals
            else ""
        )
        tests = data.tests[data.tests["pollster_id"] == pollster_id]
        test_rows = []
        for _, row in tests.sort_values(["status", "lean_id"], ascending=[False, True]).iterrows():
            tested = row["status"] == "tested"
            test_rows.append(
                {
                    "entity": self.entity_label(row["lean_id"]),
                    "via": ", ".join(self.entity_label(e) for e in str(row["entities"]).split(";")),
                    "n": int(row["n_elections"]),
                    "mean": self.pp(row["mean_he"]),
                    "t": f"{t.number(row['t_p'], 3)} / {t.number(row['t_q'], 3)}" if tested else "",
                    "sign": (
                        f"{t.number(row['sign_p'], 3)} / {t.number(row['sign_q'], 3)}"
                        if tested
                        else ""
                    ),
                    "tested": tested,
                    "two_house": str(row["two_house_elections"])
                    if _present(row["two_house_elections"])
                    else "",
                }
            )
        verified_count = int((canonical["verified"].str.lower() == "true").sum())
        return self._page(
            routes.pollster(pollster_id),
            "pollster.html.j2",
            "pollsters",
            name,
            links,
            name=name,
            rf_headline=self.rf_headline(pollster_id),
            rf_sections=self.rf_sections(pollster_id, links),
            window=self.window(),
            headline=self.headline(pollster_id),
            lead_meta=lead_meta,
            grade_info=self.grade_state(pollster_id),
            grade_block=self.grade_block(pollster_id),
            reply=self.reply_section(pollster_id),
            reply_line=self.reply_line(pollster_id),
            compare_with=self.compare_with(pollster_id),
            bias_rows=self.house_bias_rows(pollster_id),
            bias_converged=self.bias_converged(),
            pooled_route=routes.heatmap("final"),
            behaviour=self.behaviour_section(pollster_id),
            behaviour_stat=self.behaviour_stat(pollster_id),
            which=which,
            campaign_note=campaign_note,
            stats={
                "polls": len(polls),
                "elections": data.elections_with_final_poll(pollster_id) or 0,
                "total": len(data.election_ids),
                "verified": verified_count,
                "canonical": len(canonical),
                "transparency": self.transparency_value(pollster_id),
            },
            sections=sections,
            tests=test_rows,
            poll_rows=self.poll_rows(polls, links),
            campaign_days=self.days(data.config.campaign_days),
        )

    # Elections -----------------------------------------------------------------------------

    def elections_index(self) -> Page:
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        extent = self.accuracy_extent()
        items = []
        counts = []
        for e in data.election_ids:
            n = len(data.baseline_rankings(e))
            counts.append(n)
            items.append(
                {
                    "label": self.election_label(e),
                    "route": routes.election(e),
                    "date": t.date(data.registry.election_row(e)["election_date"]),
                    "houses": self.houses_count(n),
                    "chart": self.accuracy_chart(e, css_id=f"idx-{e}", extent=extent, compact=True),
                }
            )
        dates = [str(data.registry.election_row(e)["election_date"]) for e in data.election_ids]
        if dates:
            conclusion = t(
                "elections.conclusion",
                n=len(dates),
                first=t.date(min(dates)),
                last=t.date(max(dates)),
                low=min(counts),
                high=max(counts),
            )
        else:
            conclusion = t("elections.conclusion_none")
        return self._page(
            routes.ELECTIONS,
            "elections.html.j2",
            "elections",
            t("elections.title"),
            links,
            conclusion=conclusion,
            items=items,
        )

    def election(self, election_id: str) -> Page:
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        label = self.election_label(election_id)
        ranks = data.baseline_rankings(election_id)
        houses = list(ranks["pollster_id"])
        if len(ranks) > 1:
            low = ranks.loc[ranks["mae_common"].idxmin()]
            high = ranks.loc[ranks["mae_common"].idxmax()]
            finding = t(
                "election.finding",
                low=t.number(low["mae_common"], 2),
                low_house=self.house_label(low["pollster_id"]),
                high=t.number(high["mae_common"], 2),
                high_house=self.house_label(high["pollster_id"]),
            )
        elif len(ranks) == 1:
            only = ranks.iloc[0]
            finding = t(
                "election.finding_single",
                house=self.house_label(only["pollster_id"]),
                mae=t.number(only["mae_common"], 2),
            )
        else:
            finding = t("election.finding_none")
        finding_meta = (
            t("election.finding_meta", n=self.houses_count(len(ranks)), window=self.window())
            if len(ranks)
            else ""
        )

        he = data.house_effects[data.house_effects["election_id"] == election_id]
        finals = data.final_polls[data.final_polls["election_id"] == election_id]
        scope_of = dict(zip(finals["poll_id"], finals["target_scope"], strict=True))
        entities = [e for e in data.entity_order(election_id) if e in set(he["entity_id"])]
        scopes = sorted({scope_of.get(p, "domestic") for p in he["poll_id"]})
        results = []
        target_rows = []
        data_rows = []
        for entity in entities:
            ent = he[he["entity_id"] == entity]
            by_scope: dict[str, float] = {}
            for _, row in ent.iterrows():
                by_scope.setdefault(scope_of.get(row["poll_id"], "domestic"), float(row["r"]))
            results.append(
                {
                    "entity": self.entity_label(entity),
                    "swatch": self.entity_colour(entity),
                    "values": [
                        t.pct(by_scope[s], 1) if s in by_scope else t("common.na") for s in scopes
                    ],
                }
            )
            marks = []
            cells = []
            for i, pid in enumerate(houses):
                row = ent[ent["pollster_id"] == pid]
                if row.empty:
                    cells.append(None)
                    continue
                row = row.iloc[0]
                z = self.z_row(row["poll_id"], entity)
                se = _f(z["se"]) if z is not None else None
                zval = _f(z["z"]) if z is not None else None
                marks.append(
                    svg.TargetMark(
                        house_index=i,
                        error=float(row["e"]),
                        low=float(row["e"]) - Z_95 * se if se is not None else None,
                        high=float(row["e"]) + Z_95 * se if se is not None else None,
                        within_moe=zval is not None and abs(zval) <= Z_95,
                        unverified=data.verified(row["poll_id"]) is False,
                    )
                )
                cells.append(
                    {
                        "share": t.pct(row["s"], 1),
                        "error": self.pp(row["e"]),
                        "error_class": "over" if row["e"] > 0 else "under",
                        "se": t.number(se, 2) if se is not None else t("common.na"),
                        "src": links.poll(row["poll_id"]),
                    }
                )
            result_bits = [
                f"{t(f'election.scope_{s}')} {t.pct(by_scope[s], 1)}"
                for s in scopes
                if s in by_scope
            ]
            target_rows.append(
                svg.TargetRow(
                    label=self.entity_label(entity),
                    sublabel=t("election.result_label", value=" · ".join(result_bits)),
                    swatch=self.entity_colour(entity),
                    marks=marks,
                )
            )
            data_rows.append(
                {
                    "entity": self.entity_label(entity),
                    "swatch": self.entity_colour(entity),
                    "cells": cells,
                }
            )
        chart = None
        if target_rows:
            desc = "; ".join(
                f"{row['entity']}: "
                + ", ".join(
                    f"{self.house_label(pid)} {cell['error']}"
                    for pid, cell in zip(houses, row["cells"], strict=True)
                    if cell
                )
                for row in data_rows
            )
            chart = svg.target_plot(
                target_rows,
                house_count=len(houses),
                title=f"{t('election.target_title')} · {label}",
                desc=desc,
                under_label=f"\u2190 {t('election.axis_under')}",
                over_label=f"{t('election.axis_over')} \u2192",
                axis_label=t("election.axis"),
            )
        house_rows = []
        for i, (_, rank) in enumerate(ranks.iterrows()):
            final = self.final_poll(election_id, rank["pollster_id"])
            house_rows.append(
                {
                    "house": self.house_label(rank["pollster_id"]),
                    "route": routes.pollster(rank["pollster_id"]),
                    "shape": svg.legend_shape(svg.SHAPES[i % len(svg.SHAPES)]),
                    "date": t.date(final["fieldwork_end"]) if final is not None else "",
                    "days": self.days(rank["days_before"]),
                    "scope": t(f"scope.{final['target_scope']}") if final is not None else "",
                    "mae_common": t.number(rank["mae_common"], 2),
                    "ra": self.pp(rank["ra"]),
                    "src": links.poll(rank["poll_id"]),
                    "verification": links.verification_tag(rank["poll_id"]),
                }
            )
        without = [
            {
                "house": self.house_label(pid),
                "route": routes.pollster(pid),
                "reason": self.last_eligible(election_id, pid),
            }
            for pid in data.pollster_ids
            if pid not in houses
            and not data.polls[
                (data.polls["election_id"] == election_id) & (data.polls["pollster_id"] == pid)
            ].empty
        ]
        polls = data.polls[data.polls["election_id"] == election_id]
        rf_conclusion, rf_tags = self.common_conclusion(election_id)
        return self._page(
            routes.election(election_id),
            "election.html.j2",
            "elections",
            label,
            links,
            election_id=election_id,
            label=label,
            # ADR-0020: an annulled round is descriptive only, with the notice on its page.
            annulled_notice=t("election.annulled_notice")
            if str(data.registry.election_row(election_id).get("status", "")) == ANNULLED
            else "",
            rf_conclusion=rf_conclusion,
            rf_tags=rf_tags,
            rf_meta=t("election.rf_meta", min=self.acc_min_houses()),
            panels=self.deviation_panels(election_id),
            campaign_days=self.days(data.config.campaign_days),
            date=t(
                "election.date",
                date=t.date(data.registry.election_row(election_id)["election_date"]),
            ),
            finding=finding,
            finding_meta=finding_meta,
            accuracy_chart=self.accuracy_chart(election_id, css_id="acc"),
            scopes=[t(f"election.scope_{s}") for s in scopes],
            results=results,
            result_src=links.result(election_id),
            chart=chart,
            house_rows=house_rows,
            house_names=[self.house_label(p) for p in houses],
            data_rows=data_rows,
            without=without,
            thin_market=t("election.thin_market", n=self.houses_count(len(houses))),
            poll_rows=self.poll_rows(polls, links),
            elections=[
                (self.election_label(e), routes.election(e), e == election_id)
                for e in data.election_ids
            ],
            heatmap=routes.heatmap("final", election_id),
            campaigns=routes.heatmap("campaign", election_id),
        )

    # Heatmap -------------------------------------------------------------------------------

    def heatmap_pooled(self, measure: str) -> Page:
        """``/efecte-de-casa/campanie/``: no pooled value for the campaign (T-045 Decision 5).

        The M-4.4 model uses the final poll of each (house, election), not the campaign, so the
        page says so, points to the M-3.5 verdicts, and shows the heatmap of each election one
        below the other without combining them. The ``final`` measure has its pooled page
        (:meth:`pooled_bias`).
        """
        links = SourceLinks(self.index, self.t)
        t = self.t
        grids = []
        for election_id in self.data.election_ids:
            grid = self._heat_grid(election_id, measure)
            grid.update(
                label=self.election_label(election_id),
                route=routes.heatmap(measure, election_id),
                election_route=routes.election(election_id),
                election_id=election_id,
            )
            grids.append(grid)
        return self._page(
            routes.heatmap(measure),
            "heatmaps.html.j2",
            "heatmap",
            t("heatmap.title"),
            links,
            grids=grids,
            view=measure,
            conclusion=t(f"heatmap.pooled_conclusion_{measure}", n=len(grids)),
            views=self._views(measure, None),
        )

    def pooled_bias(self) -> Page:
        """``/efecte-de-casa/finale/``: the pooled ``m̄`` of M-4.4 per (house, entity), as stored
        in ``build/bayes/bias.csv`` (T-040), with ``b`` and ``gamma`` as context (T-045 Decision 4).
        """
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        summary = self.pooled_bias_summary()
        converged = self.bias_converged()
        return self._page(
            routes.heatmap("final"),
            "pooled.html.j2",
            "heatmap",
            t("pooled.title"),
            links,
            summary=summary,
            converged=converged,
            grid=self.pooled_bias_grid() if converged else None,
            gamma_rows=self.election_miss_rows() if converged else [],
            views=self._views("final", None),
            elections=[
                (self.election_label(e), routes.heatmap("final", e)) for e in data.election_ids
            ],
        )

    def _views(self, view: str, election_id: str | None) -> list[tuple[str, str, bool]]:
        """The segmented control: the campaign view (the default) first."""
        t = self.t
        return [
            (
                t("heatmap.view_campaign"),
                routes.heatmap("campaign", election_id),
                view == "campaign",
            ),
            (t("heatmap.view_final"), routes.heatmap("final", election_id), view == "final"),
        ]

    @staticmethod
    def heat_step(value: float) -> int:
        """1, 2 or 3: the step of ``|value|`` against :data:`HEAT_STEPS`."""
        magnitude = abs(value)
        return 1 + sum(magnitude >= step for step in HEAT_STEPS)

    @classmethod
    def heat_class(cls, value: float) -> str:
        """``h-o5``: a clear deviation of 5 pp or more above the other houses, and so on."""
        return f"h-{'o' if value > 0 else 'u'}{HEAT_RAMP[cls.heat_step(value) - 1]}"

    def heat_legend(self) -> dict[str, str]:
        """Labels of the three colour steps, from :data:`HEAT_STEPS`."""
        t = self.t
        low, high = (t.number(v, 0) for v in HEAT_STEPS)
        return {
            "low": t("heatmap.step_low", value=low),
            "mid": t("heatmap.step_mid", low=low, high=high),
            "high": t("heatmap.step_high", value=high),
        }

    def _heat_grid(self, election_id: str, view: str) -> dict[str, Any]:
        """Rows, cells and the one-line conclusion of the heatmap of one election."""
        t, data = self.t, self.data
        label = self.election_label(election_id)
        rows = []
        if view == "campaign":
            table = data.campaign_effects[data.campaign_effects["election_id"] == election_id]
        else:
            table = data.house_effects[data.house_effects["election_id"] == election_id]
        entities = [e for e in data.entity_order(election_id) if e in set(table["entity_id"])]
        for pid in data.pollster_ids:
            sub = table[table["pollster_id"] == pid]
            if sub.empty:
                rows.append(
                    {
                        "house": self.house_label(pid),
                        "route": routes.pollster(pid),
                        "cells": None,
                        "reason": self.last_eligible(election_id, pid)
                        if view == "final"
                        else t("states.no_reference"),
                        "two_houses": False,
                    }
                )
                continue
            cells = []
            two_houses = False
            for entity in entities:
                match = sub[sub["entity_id"] == entity]
                title_base = {"house": self.house_label(pid), "entity": self.entity_label(entity)}
                if match.empty:
                    cells.append(
                        {
                            "css": "is-insufficient",
                            "value": t("common.na"),
                            "small": "",
                            "title": "",
                            "href": "",
                            "extra": "",
                            "extra_long": "",
                        }
                    )
                    continue
                row = match.iloc[0]
                if view == "campaign":
                    css = self.campaign_css(row)
                    href = routes.finding(pid, entity, election_id, "campaign")
                    if css == "is-insufficient":
                        cells.append(
                            {
                                "css": css,
                                "value": t("states.no_reference"),
                                "small": "",
                                "title": "",
                                "extra": "",
                                "extra_long": "",
                                "href": href,
                            }
                        )
                        continue
                    clear = self.ci_clear(row["ci90_low"], row["ci90_high"])
                    text = t.signed(float(row["che"]), 1)
                    cells.append(
                        {
                            "css": css,
                            "value": text if clear else f"\u2248 {text}",
                            "small": t.interval(row["ci90_low"], row["ci90_high"]),
                            "title": t("heatmap.cell_title", value=text, **title_base),
                            "href": href,
                            "extra": "",
                            "extra_long": "",
                        }
                    )
                else:
                    two_houses = two_houses or int(row["n_ref_houses"]) == 1
                    stab = self.he_range(election_id, pid, entity)
                    small = (
                        t(
                            "states.grid_range_short",
                            low=self.pp(stab["min"]),
                            high=self.pp(stab["max"]),
                        )
                        if stab is not None
                        else ""
                    )
                    equal, equal_long = self.equal_weight_note(election_id, pid, entity, row["he"])
                    text = self.pp(row["he"])
                    cells.append(
                        {
                            "css": "is-noci",
                            "value": text,
                            "small": small,
                            "extra": equal,
                            "extra_long": equal_long,
                            "title": t("heatmap.cell_title", value=text, **title_base),
                            "href": routes.finding(pid, entity, election_id, "final"),
                        }
                    )
            rows.append(
                {
                    "house": self.house_label(pid),
                    "route": routes.pollster(pid),
                    "cells": cells,
                    "two_houses": two_houses,
                }
            )
        if view == "campaign":
            cells_df = self.campaign_cells(election_id)
            clear = cells_df[cells_df["clear"]]
            few = int((clear["status"] == "few_polls").sum())
            top = self.largest_clear(cells_df)
            if top is not None:
                finding = t(
                    "heatmap.finding_campaign",
                    election=label,
                    clear=len(clear),
                    total=len(cells_df),
                    house=self.house_label(top["pollster_id"]),
                    entity=self.entity_label(top["entity_id"]),
                    value=t.signed(top["che"], 1),
                    interval=t.interval(top["ci90_low"], top["ci90_high"]),
                )
            elif not cells_df.empty:
                finding = t("heatmap.finding_campaign_none", election=label, total=len(cells_df))
            else:
                finding = t("heatmap.finding_campaign_empty", election=label)
            meta = t("heatmap.meta_campaign")
            if few:
                meta = f"{meta} {t('heatmap.meta_campaign_few', few=few, clear=len(clear))}"
            tags = ["ci", "few"] if few else ["ci"]
            caption = t("heatmap.caption_campaign")
            n_houses = len(set(table["pollster_id"]))
        else:
            values = table[(table["entity_id"] != OTHERS) & table["he"].notna()]
            if values.empty:
                finding = t("heatmap.finding_final_none", election=label)
            else:
                top = values.loc[values["he"].abs().idxmax()]
                finding = t(
                    "heatmap.finding_final",
                    election=label,
                    house=self.house_label(top["pollster_id"]),
                    entity=self.entity_label(top["entity_id"]),
                    value=self.pp(top["he"]),
                )
            meta = t("heatmap.meta_final")
            tags = ["noci"]
            caption = t("heatmap.caption_final")
            n_houses = len(data.baseline_rankings(election_id))
        return {
            "entities": [
                {"label": self.entity_label(e), "swatch": self.entity_colour(e)} for e in entities
            ],
            "rows": rows,
            "finding": finding,
            "meta": meta,
            "tags": tags,
            "caption": caption,
            "thin_market": t("heatmap.thin_market", n=max(n_houses - 1, 0)),
        }

    def heatmap(self, election_id: str, view: str) -> Page:
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        label = self.election_label(election_id)
        return self._page(
            routes.heatmap(view, election_id),
            "heatmap.html.j2",
            "heatmap",
            f"{t('heatmap.title')} · {label}",
            links,
            label=label,
            annulled_notice=self.annulled_caveat(election_id),
            view=view,
            views=self._views(view, election_id),
            elections=[
                (self.election_label(e), routes.heatmap(view, e), e == election_id)
                for e in data.election_ids
            ],
            grid=self._heat_grid(election_id, view),
            election_route=routes.election(election_id),
        )

    # Findings ------------------------------------------------------------------------------

    def timeline(self, election_id: str, pollster_id: str, entity_id: str) -> Page:
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        house = self.house_label(pollster_id)
        entity = self.entity_label(entity_id)
        label = self.election_label(election_id)
        effect = data.campaign_effects[
            (data.campaign_effects["election_id"] == election_id)
            & (data.campaign_effects["pollster_id"] == pollster_id)
            & (data.campaign_effects["entity_id"] == entity_id)
        ].iloc[0]
        camp = data.campaign[
            (data.campaign["election_id"] == election_id)
            & (data.campaign["pollster_id"] == pollster_id)
            & (data.campaign["entity_id"] == entity_id)
        ].sort_values("days_before", ascending=False)
        devs = data.deviations[
            (data.deviations["election_id"] == election_id)
            & (data.deviations["pollster_id"] == pollster_id)
            & (data.deviations["entity_id"] == entity_id)
        ]
        dev_of = {r["poll_id"]: r for _, r in devs.iterrows()}
        points, table = [], []
        for _, row in camp.iterrows():
            dev = dev_of.get(row["poll_id"])
            evaluated = dev is not None and str(dev["evaluated"]) == "True"
            reference = float(dev["market_loho"]) if evaluated else None
            unverified = data.verified(row["poll_id"]) is False
            points.append(
                svg.TimelinePoint(
                    days_before=float(row["days_before"]),
                    value=float(row["y"]),
                    reference=reference,
                    unverified=unverified,
                )
            )
            table.append(
                {
                    "end": t.date(row["fieldwork_end"]),
                    "days": self.days(row["days_before"]),
                    "value": t.pct_points(row["y"], 1),
                    "src": links.poll(row["poll_id"]),
                    "verification": links.verification_tag(row["poll_id"]),
                    "reference": t.pct_points(reference, 1)
                    if reference is not None
                    else t("common.na"),
                    "deviation": t.signed(dev["deviation"], 1) if evaluated else t("common.na"),
                    "status": "" if evaluated else t("timeline.not_evaluated"),
                    "after_vote": False,
                }
            )
        rows = data.rows
        after = rows[
            (rows["election_id"] == election_id)
            & (rows["pollster_id"] == pollster_id)
            & (rows["entity_id"] == entity_id)
            & rows["published_after_vote"]
        ]
        for _, row in after.iterrows():
            share = float(row["s"]) * 100
            points.append(
                svg.TimelinePoint(days_before=float(row["days_before"]), value=share, excluded=True)
            )
            table.append(
                {
                    "end": t.date(row["fieldwork_end"]),
                    "days": self.days(row["days_before"]),
                    "value": t.pct(row["s"], 1),
                    "src": links.poll(row["poll_id"]),
                    "verification": links.verification_tag(row["poll_id"]),
                    "reference": t("common.na"),
                    "deviation": t("common.na"),
                    "status": t("after_vote.notice"),
                    "after_vote": True,
                }
            )
        market = data.market[
            (data.market["election_id"] == election_id) & (data.market["entity_id"] == entity_id)
        ]
        curves = [
            [(float(d), float(v)) for d, v in zip(g["days_before"], g["market"], strict=True)]
            for _, g in market.sort_values("days_before", ascending=False).groupby("regime")
        ]
        result = None
        if entity_id != OTHERS:
            own = rows[
                (rows["election_id"] == election_id)
                & (rows["pollster_id"] == pollster_id)
                & (rows["entity_id"] == entity_id)
                & rows["eligible"]
            ].sort_values("days_before")
            if not own.empty and _present(own.iloc[0]["r"]):
                result = float(own.iloc[0]["r"]) * 100
        n_points = sum(1 for p in points if not p.excluded)
        window = self.window()
        chart = svg.timeline(
            points,
            curves,
            result=result,
            campaign_days=data.config.campaign_days,
            window_days=data.config.window_days,
            title=f"{house} · {entity} · {label}",
            desc="; ".join(f"{r['end']}: {r['value']}" for r in table),
            window_label=t("timeline.window_label", window=window),
            result_label=t("timeline.result_label", value=t.pct_points(result, 1))
            if result is not None
            else "",
            axis_label=t("timeline.axis"),
            connect=n_points >= MIN_POLLS_LINE,
        )
        status = effect["status"]
        clear = self.ci_clear(effect["ci90_low"], effect["ci90_high"])
        evaluated_n = int(effect["n_evaluated"])
        if status == "no_reference" or not _present(effect["che"]):
            finding = t("timeline.finding_none", house=house, entity=entity)
        elif clear:
            finding = t(
                "timeline.finding_clear",
                house=house,
                entity=entity,
                value=t.number(abs(float(effect["che"])), 1),
                direction=t("timeline.direction_over")
                if effect["che"] > 0
                else t("timeline.direction_under"),
            )
        else:
            finding = t(
                "timeline.finding_ns", house=house, entity=entity, value=t.signed(effect["che"], 1)
            )
        if status == "few_polls":
            finding = t("timeline.finding_low_prefix", n=self.polls_count(evaluated_n)) + finding
        others = data.campaign[
            (data.campaign["election_id"] == election_id)
            & (data.campaign["entity_id"] == entity_id)
            & (data.campaign["pollster_id"] != pollster_id)
        ]
        unverified_ref = sum(1 for p in set(others["poll_id"]) if data.verified(p) is False)
        final_he = data.house_effects[
            (data.house_effects["election_id"] == election_id)
            & (data.house_effects["pollster_id"] == pollster_id)
            & (data.house_effects["entity_id"] == entity_id)
        ]
        order = {e: i for i, e in enumerate(data.entity_order(election_id))}
        sub = data.campaign_effects[
            (data.campaign_effects["election_id"] == election_id)
            & (data.campaign_effects["pollster_id"] == pollster_id)
        ]
        sub = sub.assign(_o=sub["entity_id"].map(order)).sort_values("_o")
        same_entity = data.campaign_effects[
            (data.campaign_effects["election_id"] == election_id)
            & (data.campaign_effects["entity_id"] == entity_id)
        ]
        return self._page(
            routes.finding(pollster_id, entity_id, election_id, "campaign"),
            "timeline.html.j2",
            "heatmap",
            f"{house} · {entity} · {label}",
            links,
            house=house,
            house_route=routes.pollster(pollster_id),
            entity=entity,
            swatch=self.entity_colour(entity_id),
            label=label,
            annulled_notice=self.annulled_caveat(election_id),
            election_route=routes.election(election_id),
            heatmap_route=routes.heatmap("campaign", election_id),
            final_route=(
                routes.finding(pollster_id, entity_id, election_id, "final")
                if not final_he.empty
                else ""
            ),
            finding=finding,
            meta=t(
                "timeline.meta",
                low=t.signed(effect["ci90_low"], 1),
                high=t.signed(effect["ci90_high"], 1),
                polls=self.polls_count(int(effect["n_polls"])),
                evaluated=evaluated_n,
            )
            if _present(effect["che"])
            else "",
            chart=chart,
            dots_only=n_points < MIN_POLLS_LINE,
            convergence=self.convergence_block(election_id, pollster_id, entity_id),
            herding=self.herding_block(election_id, pollster_id, entity_id),
            che=t.signed(effect["che"], 1) if _present(effect["che"]) else t("states.no_reference"),
            ci=t.interval(effect["ci90_low"], effect["ci90_high"]),
            verdict=self.result_verdict(election_id, pollster_id, entity_id),
            final_he=self.pp(final_he.iloc[0]["he"])
            if not final_he.empty
            else t("states.no_final_poll"),
            n_polls=self.polls_count(int(effect["n_polls"])),
            few=status == "few_polls",
            tags=(
                ["na"]
                if status == "no_reference" or not _present(effect["che"])
                else (["ci", "few"] if status == "few_polls" else ["ci"])
            ),
            unverified_ref=(
                t("verification.in_market", n=self.polls_count(unverified_ref))
                if unverified_ref
                else ""
            ),
            table=table,
            window=window,
            other_entities=[
                (
                    self.entity_label(e),
                    routes.finding(pollster_id, e, election_id, "campaign"),
                    e == entity_id,
                )
                for e in sub["entity_id"]
            ],
            other_houses=[
                (
                    self.house_label(p),
                    routes.finding(p, entity_id, election_id, "campaign"),
                    p == pollster_id,
                )
                for p in same_entity["pollster_id"]
            ],
        )

    def final_finding(self, election_id: str, pollster_id: str, entity_id: str) -> Page:
        """One house, one entity, one election, final polls (M-2.5)."""
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        house = self.house_label(pollster_id)
        entity = self.entity_label(entity_id)
        label = self.election_label(election_id)
        he = data.house_effects
        row = he[
            (he["election_id"] == election_id)
            & (he["pollster_id"] == pollster_id)
            & (he["entity_id"] == entity_id)
        ].iloc[0]
        stab = self.he_range(election_id, pollster_id, entity_id)
        z = self.z_row(row["poll_id"], entity_id)
        equal, equal_long = self.equal_weight_note(election_id, pollster_id, entity_id, row["he"])
        value = float(row["he"])
        bar = svg.BarRow(
            label=entity,
            swatch=self.entity_colour(entity_id),
            value=value,
            value_text=self.pp(value),
            low=_f(stab["min"]) if stab is not None else None,
            high=_f(stab["max"]) if stab is not None else None,
            fill="noci",
            whisker="dotted",
        )
        chart = svg.diverging_bars(
            [bar],
            title=f"{house} · {entity} · {label}",
            desc=f"{entity}: {bar.value_text}",
            under_label=f"\u2190 {t('heatmap.legend_under')}",
            over_label=f"{t('heatmap.legend_over')} \u2192",
            axis_label=t("pollster.axis"),
            css_id="finding",
        )
        direction = t("timeline.direction_over") if value > 0 else t("timeline.direction_under")
        campaign = data.campaign_effects[
            (data.campaign_effects["election_id"] == election_id)
            & (data.campaign_effects["pollster_id"] == pollster_id)
            & (data.campaign_effects["entity_id"] == entity_id)
        ]
        same_entity = he[(he["election_id"] == election_id) & (he["entity_id"] == entity_id)]
        order = {e: i for i, e in enumerate(data.entity_order(election_id))}
        sub = he[(he["election_id"] == election_id) & (he["pollster_id"] == pollster_id)]
        sub = sub.assign(_o=sub["entity_id"].map(order)).sort_values("_o")
        return self._page(
            routes.finding(pollster_id, entity_id, election_id, "final"),
            "finding.html.j2",
            "heatmap",
            f"{house} · {entity} · {label}",
            links,
            house=house,
            house_route=routes.pollster(pollster_id),
            entity=entity,
            swatch=self.entity_colour(entity_id),
            label=label,
            annulled_notice=self.annulled_caveat(election_id),
            election_route=routes.election(election_id),
            heatmap_route=routes.heatmap("final", election_id),
            campaign_route=(
                routes.finding(pollster_id, entity_id, election_id, "campaign")
                if not campaign.empty
                else ""
            ),
            finding=t(
                "finding.headline",
                house=house,
                entity=entity,
                value=t.number(abs(value), 2),
                direction=direction,
            ),
            meta=Markup(
                escape(
                    t(
                        "finding.meta",
                        days=self.days(row["days_before"]),
                        low=self.pp(stab["min"]) if stab is not None else t("common.na"),
                        high=self.pp(stab["max"]) if stab is not None else t("common.na"),
                    )
                )
            )
            + Markup(" ")
            + links.poll(row["poll_id"])
            + Markup(" ")
            + links.verification_tag(row["poll_id"]),
            chart=chart,
            he=self.pp(value),
            convergence=self.convergence_block(election_id, pollster_id, entity_id),
            range=t.interval(stab["min"], stab["max"], 2) if stab is not None else t("common.na"),
            unstable=(
                t("states.sign_unstable", where=stab["opposite_sign_in"])
                if stab is not None and bool(stab["unstable"])
                else ""
            ),
            equal=equal,
            equal_long=equal_long,
            share=t.pct(row["s"], 1),
            result=t.pct(row["r"], 1),
            error=self.pp(row["e"]),
            market_e=self.pp(row["market_e"]),
            se=t.number(z["se"], 2) if z is not None else t("common.na"),
            src=links.poll(row["poll_id"]),
            verification=links.verification_tag(row["poll_id"]),
            result_src=links.result(election_id),
            two_houses=int(row["n_ref_houses"]) == 1,
            n_ref=self.houses_count(int(row["n_ref_houses"])),
            other_entities=[
                (
                    self.entity_label(e),
                    routes.finding(pollster_id, e, election_id, "final"),
                    e == entity_id,
                )
                for e in sub["entity_id"]
            ],
            other_houses=[
                (
                    self.house_label(p),
                    routes.finding(p, entity_id, election_id, "final"),
                    p == pollster_id,
                )
                for p in same_entity["pollster_id"]
            ],
        )

    # Methodology and sources ---------------------------------------------------------------

    def methodology(self) -> Page:
        links = SourceLinks(self.index, self.t)
        t, data = self.t, self.data
        example = ""
        for election_id in data.election_ids:
            ranks = data.baseline_rankings(election_id)
            if ranks.empty:
                continue
            first = ranks.iloc[0]
            he = data.house_effects[
                (data.house_effects["poll_id"] == first["poll_id"])
                & (data.house_effects["entity_id"] != OTHERS)
            ]
            if he.empty:
                continue
            row = he.iloc[0]
            example = (
                Markup(
                    escape(
                        t(
                            "methodology.s_error_example",
                            election=self.election_label(election_id),
                            house=self.house_label(first["pollster_id"]),
                            entity=self.entity_label(row["entity_id"]),
                            poll=t.pct(row["s"], 1),
                            result=t.pct(row["r"], 1),
                            error=self.pp(row["e"]),
                        )
                    )
                )
                + links.poll(row["poll_id"])
                + links.result(election_id)
            )
            break
        window = self.window()
        setting = self.acc_setting
        n_elections = len(data.election_ids)
        graded_elections = [e for e in data.election_ids if data.config.in_graded(e)]
        # ADR-0020: the page says once which elections count for the grade, when not all do.
        body_keys = (
            {"s_elections": "s_elections_body_split"}
            if len(graded_elections) < (n_elections)
            else {}
        )
        campaign_days = self.days(data.config.campaign_days)
        # (part, [(anchor or None, key, M-IDs, values)]): one section per number the site
        # shows; the anchor defaults to the first M-ID, the other M-IDs get an anchor too.
        parts: list[tuple[str, list[tuple[str | None, str, list[str], dict[str, Any]]]]] = [
            (
                "part_result",
                [
                    (None, "s_base", ["M-1.1", "M-1.2", "M-1.4", "M-1.5"], {}),
                    (None, "s_error", ["M-2.1", "M-2.2", "M-2.8"], {"window": window}),
                    (None, "s_window", ["M-1.3"], {"window": window}),
                    (None, "s_logodds", ["M-2.4"], {}),
                    (
                        None,
                        "s_verdict",
                        ["M-3.5"],
                        {
                            "days": campaign_days,
                            "half_life": self.days(float(setting("half_life_days") or 0)),
                            "min": self.acc_min_polls(),
                            "share": t.pct(setting("consistency_min") or None, 0),
                            "ref_n": t.number(setting("close_ref_n") or None, 0),
                            "band_min": t.number(setting("close_band_min_pp") or None, 0),
                        },
                    ),
                    ("tabel", "s_grid", ["M-3.5"], {}),
                    ("greseala-comuna", "s_common", ["M-3.5"], {"houses": self.acc_min_houses()}),
                    (None, "s_model", ["M-4.4"], {"elections": n_elections}),
                ],
            ),
            (
                "part_peers",
                [
                    (
                        None,
                        "s_compare",
                        ["M-2.5", "M-2.6"],
                        {"threshold": t.number(EQUAL_WEIGHT_SHOW_PP, 0)},
                    ),
                    (None, "s_campaign", ["M-3.1", "M-3.2"], {"days": campaign_days}),
                    (
                        None,
                        "s_convergence",
                        ["M-3.3"],
                        {
                            "window": self.days(self.convergence_setting("window_days") or 0),
                            "min": self.convergence_setting("min_early_polls"),
                            "c1": t.number(self.convergence_setting("c1") or None, 0),
                            "c2": t.number(self.convergence_setting("c2") or None, 2),
                        },
                    ),
                    (
                        None,
                        "s_herding",
                        ["M-3.4"],
                        {
                            "flag": t.number(self.herding_setting("herding_flag") or None, 2),
                            "min": self.herding_setting("herding_min_polls"),
                        },
                    ),
                ],
            ),
            (
                "part_grade",
                [
                    (None, "s_components", ["M-5.1", "M-5.4"], self.weight_values()),
                    (None, "s_grade", ["M-5.2"], self.grade_rule_values()),
                    (None, "s_transparency", ["M-5.3"], {}),
                    (
                        None,
                        "s_conventions",
                        ["M-5.5"],
                        {
                            "half_life": t.number(
                                float(self.trust_setting("recency_half_life_years") or "nan"), 0
                            )
                        },
                    ),
                    (
                        "alegeri",
                        "s_elections",
                        ["M-1.6"],
                        {
                            "n": n_elections,
                            "elections": self.join(
                                [self.election_label(e) for e in data.election_ids]
                            ),
                            "graded": self.join([self.election_label(e) for e in graded_elections]),
                        },
                    ),
                ],
            ),
            (
                "part_certainty",
                [
                    (None, "s_sure", ["M-4"], {"elections": n_elections}),
                    (None, "s_sampling", ["M-4.1"], {"deff": t.number(data.config.deff, 1)}),
                    (
                        None,
                        "s_tests",
                        ["M-4.2", "M-4.3", "M-4.5"],
                        {"alpha": t.number(ALPHA, 2)},
                    ),
                    ("sensibilitate", "s_sensitivity", ["parameters"], {}),
                    ("not-available", "s_unavailable", [], {}),
                ],
            ),
            (
                "part_data",
                [
                    ("verification", "s_verification", [], {}),
                    (None, "s_after_vote", ["M-1.7"], {}),
                    ("data", "s_data", [], {}),
                ],
            ),
        ]
        used: set[str] = set()
        groups = []
        for part, sections in parts:
            items = []
            for anchor, key, m_ids, values in sections:
                anchor = anchor or routes.methodology_anchor(m_ids[0])
                extra = [
                    routes.methodology_anchor(m)
                    for m in m_ids
                    if m.startswith("M-") and routes.methodology_anchor(m) not in used | {anchor}
                ]
                used |= {anchor, *extra}
                items.append(
                    {
                        "anchor": anchor,
                        "extra_anchors": extra,
                        "key": key,
                        "title": t(f"methodology.{key}_title", **values),
                        "body": t(f"methodology.{body_keys.get(key, key + '_body')}", **values),
                        "limits": t(f"methodology.{key}_limits", **values),
                        "specs": [
                            (
                                m if m.startswith("M-") else t("methodology.spec_parameters"),
                                routes.methodology_spec(m),
                            )
                            for m in m_ids
                        ],
                        "example": example if key == "s_error" else "",
                    }
                )
            groups.append({"title": t(f"methodology.{part}"), "sections": items})
        summary = [
            t(f"methodology.summary_{i}", window=window, days=campaign_days, elections=n_elections)
            for i in range(1, 7)
        ]
        return self._page(
            routes.METHODOLOGY,
            "methodology.html.j2",
            "methodology",
            t("methodology.title"),
            links,
            parts=groups,
            summary=summary,
            spec_url=routes.SPEC_URL,
        )

    def sources(self) -> Page:
        links = SourceLinks(self.index, self.t)
        t = self.t
        groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
        entries = self.index.documents()
        for entry in entries:
            if entry.owner_kind == "pollster":
                key = ("pollster", entry.owner_id)
            else:
                key = ("election", entry.owner_id)
            doc = entry.document
            groups.setdefault(key, []).append(
                {
                    "anchor": routes.document_anchor(doc.document_id),
                    "document_id": doc.document_id,
                    "title": doc.title,
                    "date": t.date(doc.published_date) if doc.published_date else "",
                    "format": doc.format,
                    "source_url": doc.source_url,
                    "archive_url": doc.archive_url,
                    "sha256": doc.sha256,
                    "role": t(f"popover.role_{doc.role}") if entry.owner_kind == "election" else "",
                    "inventory": [
                        (self.election_label(s.election_id) if s.election_id else "")
                        + (": " if s.election_id else "")
                        + (
                            t(f"inventory_status.{s.status}")
                            if t.has(f"inventory_status.{s.status}")
                            else s.status
                        )
                        + (f" ({s.exclusion_reason})" if s.exclusion_reason else "")
                        for s in entry.inventory
                    ],
                    "polls": [
                        {
                            "poll_id": p,
                            "route": f"{routes.pollster(self.index.poll(p).pollster_id)}#poll-{p}",
                        }
                        for p in entry.polls
                    ],
                }
            )
        ordered = []
        for (kind, owner), docs in groups.items():
            title = (
                t("sources.group_pollster", name=self.house_label(owner))
                if kind == "pollster"
                else t("sources.group_election", election=self.election_label(owner))
            )
            ordered.append({"title": title, "docs": docs, "kind": kind})
        canonical = self.data.canonical_polls
        verified = int((canonical["verified"].str.lower() == "true").sum())
        return self._page(
            routes.SOURCES,
            "sources.html.j2",
            "sources",
            t("sources.title"),
            links,
            lead=t("sources.lead", n=len(entries), verified=verified, polls=len(canonical)),
            groups=ordered,
        )

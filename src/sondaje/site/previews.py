"""Share previews: the preview contract per metric, ``og:*`` metadata and ``og.png`` (T-055).

For every page, :meth:`PreviewViews.share` returns a :class:`Share`: the ``og:title``,
``og:description``, the optional caption of the share control, and the :class:`~sondaje.site.og.
Preview` drawn into ``og.png``. Every value comes from the same ``build/`` row as the page
(ADR-0013 point 4); nothing here computes a metric. Shareable pages (sharing.md §4.1) get their
own image in their directory; the other pages share the generic image ``/og.png`` (§8.6).

**The preview contract** (sharing.md §8.3). Leads follow ADR-0016: the official result first,
the other houses only as labelled context. A number carries its 90% interval where ``build/``
has one, otherwise the approved "no interval" state; a sensitivity range is never drawn and is
only named in a description with the T-051 wording that says it is not an interval.

The contract table is in sharing.md §8.3 (one row per page type; each :class:`Share` carries
its row as a :class:`Contract`). In short:

- result first: the pollster card (M-3.5 verdicts, the M-5.2 grade), the election and the
  comparison (M-2.8 final-poll errors, no interval), the campaign finding (M-3.5 verdict, 90%
  interval), the final-poll finding (M-2.1 error, no interval) and the pooled finding and grid
  (M-4.4 ``m``, 90% credible interval);
- the other houses, labelled "context": the campaign heatmaps (M-3.2, 90% interval) and the
  one-election final heatmaps (M-2.5, no interval, cells not coloured).
"""

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from sondaje.site import og, routes, svg
from sondaje.site.data import ALL_ELECTIONS, OTHERS
from sondaje.site.result_first import CONSTANT, EVALUATED, _f, _parts, _present
from sondaje.site.trust_view import ESTIMATED, FEW_UNITS

if TYPE_CHECKING:
    from sondaje.site.pages import SiteBuilder

RESULT = "official result"
RESULT_ALL = "official result, mean over elections"
PEERS = "other houses (context)"
NONE = "none"
INTERVAL = "90% interval"
CREDIBLE = "90% credible interval"
NO_INTERVAL = "no interval yet"
GENERIC_IMAGE = "/og.png"
"""The generic preview (§8.6): the home page's directory, linked by every other page."""
IMAGE_NAME = "og.png"
MAX_ROWS = 4
MAX_COLS = 6
"""A grid in a preview shows at most 4 x 6 cells (sharing.md §8.3); the rest is counted."""


@dataclass(frozen=True)
class Contract:
    """One row of the preview contract (sharing.md §8.3)."""

    metric: str
    reference: str
    scope: str
    uncertainty: str


@dataclass(frozen=True)
class Share:
    route: str
    title: str
    description: str
    image: og.Preview
    contract: Contract
    caption: str = ""
    shareable: bool = True

    @property
    def image_route(self) -> str:
        return f"{self.route}{IMAGE_NAME}" if self.shareable else GENERIC_IMAGE

    @property
    def alt(self) -> str:
        """``og:image:alt``: the headline, the number with C1, C2, C3 and C4 (§8.5)."""
        image = self.image
        number = " ".join(p for p in (image.number, image.unit) if p)
        parts = [image.headlines[0], f"{number}, {image.c1}" if number else image.c1, image.state]
        if isinstance(image.visual, og.Badge):
            parts += list(image.visual.lines[:2])
        if isinstance(image.visual, og.Hatched):
            parts.append(image.visual.reason)
        parts += [image.baseline, image.footer.split(" \u00b7 ")[0]]
        return ". ".join(p.rstrip(".") for p in parts if p) + "."

    def scan_text(self) -> str:
        """Every generated text of this preview, one line per unit (``sondaje wording-scan``)."""
        lines = [self.title, self.description, self.caption, self.alt, *self.image.text_lines()]
        return "\n".join(line for line in lines if line) + "\n"


def parse(route: str) -> tuple[str, tuple[str, ...]] | None:
    """(kind, IDs) of a shareable route (sharing.md §4.1), or None for any other page."""
    parts = [p for p in route.split("/") if p]
    if not parts or not route.endswith("/"):
        return None
    head, rest = f"/{parts[0]}/", parts[1:]
    measures = {v: k for k, v in routes.MEASURE_KEYWORDS.items()}
    if head == routes.POLLSTERS and len(rest) == 1:
        return "pollster", (rest[0],)
    if head == routes.ELECTIONS and len(rest) == 1:
        return "election", (rest[0],)
    if head == routes.HOUSE_EFFECTS and 1 <= len(rest) <= 2 and rest[0] in measures:
        return "heatmap", (measures[rest[0]], *rest[1:])
    if head == routes.COMPARE and routes.MIN_COMPARE <= len(rest) <= routes.MAX_COMPARE:
        return "compare", tuple(rest)
    if head == routes.FINDINGS and len(rest) == 4 and rest[3] in measures:
        pid, entity, scope, measure = rest
        entity = OTHERS if entity == routes.OTHERS_KEYWORD else entity
        scope = routes.SCOPE_ALL if scope == routes.SCOPE_ALL_KEYWORD else scope
        return "finding", (pid, entity, scope, measures[measure])
    return None


class PreviewViews:
    """Mixin of :class:`~sondaje.site.pages.SiteBuilder`: one :class:`Share` per page."""

    grade_previews: bool = True
    """False withholds the grade from the card preview (T-054 may decide so at launch); the
    card image then shows no badge and the description no grade."""

    # --- shared parts ---------------------------------------------------------------------------

    def _data_date(self: "SiteBuilder") -> str:
        config = self.config
        return self.t.date(config.data_date or self.generated.isoformat())

    def _footer(self: "SiteBuilder", *m_ids: str) -> str:
        return self.t("preview.footer", date=self._data_date(), m_ids=", ".join(m_ids))

    def _date_sentence(self: "SiteBuilder") -> str:
        return self.t("caveat_band.data_date", date=self._data_date()) + "."

    def _scope_text(self: "SiteBuilder", scopes: set[str]) -> str:
        scopes = {s for s in scopes if s}
        if len(scopes) == 1:
            return self.t(f"election.scope_{scopes.pop()}")
        if scopes:
            return self.t("preview.scope_mixed")
        return self.t("election.scope_domestic")

    def _baseline(self: "SiteBuilder", scopes: set[str], election_id: str | None = None) -> str:
        """C3 against the result; for an annulled round, against the official vote count
        (ADR-0020), in the short form that fits the band."""
        if election_id is not None and self.annulled_caveat(election_id):
            return self.t("preview.og_baseline_annulled")
        return self.t("caveat_band.baseline_result", scope=self._scope_text(scopes))

    def _with_annulled(self: "SiteBuilder", text: str, election_id: str) -> str:
        """``text`` and, for an annulled round, the caveat-band notice (T-051, ADR-0020)."""
        notice = self.annulled_caveat(election_id)
        return f"{text} {notice}" if notice else text

    def _scope_key(self: "SiteBuilder", scopes: set[str]) -> str:
        scopes = {s for s in scopes if s}
        return scopes.pop() if len(scopes) == 1 else ("mixed" if scopes else "")

    def _summary_scopes(self: "SiteBuilder", **filters: str) -> set[str]:
        table = self.data.house_summary
        for column, value in filters.items():
            table = table[table[column] == value]
        return {s for v in table["target_scopes"] for s in _parts(v)}

    def _final_scopes(self: "SiteBuilder", poll_ids: list[str]) -> set[str]:
        finals = self.data.final_polls
        return set(finals.loc[finals["poll_id"].isin(poll_ids), "target_scope"].dropna())

    def _side(self: "SiteBuilder", value: float, key: str = "preview.side") -> str:
        return self.t(f"{key}_{'above' if value > 0 else 'below'}")

    def _bar(self: "SiteBuilder", value: float, low: Any, high: Any, style: str) -> og.Bar:
        return og.Bar(
            value=value,
            low=_f(low),
            high=_f(high),
            style=style,
            under=self.t("preview.og_axis_under"),
            over=self.t("preview.og_axis_over"),
            short=(self.t("preview.og_axis_under_short"), self.t("preview.og_axis_over_short")),
        )

    def _interval(self: "SiteBuilder", low: Any, high: Any) -> str:
        t = self.t
        return t("caveat_band.interval", low=t.signed(low, 1), high=t.signed(high, 1))

    def _image(self: "SiteBuilder", route: str, **fields: Any) -> og.Preview:
        return og.Preview(url=self.config.absolute(route), **fields)

    def _elections(self: "SiteBuilder", n: int) -> str:
        return self.t.count(n, "common.elections_one", "common.elections_many")

    # --- dispatch -------------------------------------------------------------------------------

    def share(self: "SiteBuilder", route: str, title: str) -> Share:
        """The preview of the page at ``route``: its own for a shareable page, else generic."""
        parsed = parse(route)
        result = None
        if parsed is not None:
            kind, ids = parsed
            result = getattr(self, f"_share_{kind}")(route, *ids)
        return result or self.generic_share(route, title)

    def use_generic_share(self: "SiteBuilder", page: Any) -> None:
        """Give ``page`` the generic preview and no share control (a notice page)."""
        share = self.generic_share(page.route, page.title)
        page.share = share
        page.context["og_share"] = share
        page.context["share_control"] = None
        page.context["og_image"] = (
            f"{self.config.absolute(share.image_route)}?v={page.context['asset_version']}"
        )

    def generic_share(self: "SiteBuilder", route: str, title: str) -> Share:
        t = self.t
        n = len(self.data.election_ids)
        image = og.Preview(
            kind="",
            state=t("preview.state_many"),
            headlines=(t("preview.generic_title"),),
            baseline="",
            footer=t("caveat_band.data_date", date=self._data_date()),
            url=self.config.absolute(routes.HOME),
            visual=og.Lines((t("preview.og_generic_line"), t("preview.og_generic_count", n=n))),
            generic=True,
        )
        return Share(
            route=route,
            title=t("preview.generic_title") if route == routes.HOME else title,
            description=t("preview.generic_description", n=n, date=self._data_date()),
            image=image,
            contract=Contract("", NONE, "", NONE),
            shareable=False,
        )

    # --- pollster card --------------------------------------------------------------------------

    def grade_line(self: "SiteBuilder", pollster_id: str) -> tuple[str, str]:
        """(the image line, the description sentence) of the card's grade (Decision 1).

        A letter only with "provizorie" and its certainty in the same line; a house without a
        grade says so with the number of elections; "" when grade previews are withheld.
        """
        t = self.t
        if not self.grade_previews:
            return "", ""
        grade = self.grade_state(pollster_id)
        n = self._elections(grade["n"])
        if grade["state"] == "graded" and grade["certainty_label"]:
            certainty = t("caveat_band.certainty", certainty=grade["certainty_label"], n=n)
            return (
                f"{grade['label']} \u00b7 {grade['certainty_label']}",
                t("preview.pollster_grade", grade=grade["label"], certainty=certainty),
            )
        if self.score_row(pollster_id) is not None and grade["label"] == t("states.no_grade"):
            line = t("caveat_band.no_grade", n=n)
            return line, f"{line}."
        return grade["label"], f"{grade['label']}."

    def _share_pollster(self: "SiteBuilder", route: str, pollster_id: str) -> Share | None:
        t, data = self.t, self.data
        if pollster_id not in data.pollster_ids:
            return None
        house = self.house_label(pollster_id)
        verdicts = data.verdicts[data.verdicts["pollster_id"] == pollster_id]
        counts = verdicts["verdict"].value_counts()
        n = int(sum(counts.get(v, 0) for v in EVALUATED))
        k = int(sum(counts.get(v, 0) for v in CONSTANT))
        grade = self.grade_state(pollster_id)
        image_grade, grade_sentence = self.grade_line(pollster_id)
        finals = data.rankings[
            (data.rankings["pollster_id"] == pollster_id)
            & (data.rankings["election_id"] != ALL_ELECTIONS)
        ]["mae_common"].dropna()
        elections = len(self.accuracy_elections(pollster_id)) or len(
            set(data.polls.loc[data.polls["pollster_id"] == pollster_id, "election_id"])
        )
        with_final = self._elections(len(finals))
        lines = [
            image_grade or t("preview.og_card_elections", n=with_final),
            t("preview.og_card_verdicts", k=k, n=n) if n else t("preview.og_card_verdicts_none"),
            t("preview.og_card_elections", n=with_final)
            if image_grade and grade["state"] == "graded"
            else "",
        ]
        if not self.grade_previews:
            letter = None
        else:
            letter = grade["letter"] if grade["state"] == "graded" else ""
        description = [
            t("preview.pollster_verdicts", k=k, n=n, house=house)
            if n
            else t("preview.pollster_verdicts_none", house=house)
        ]
        if len(finals) > 1:
            description.append(
                t(
                    "preview.pollster_final_range",
                    low=t.number(finals.min(), 2),
                    high=t.number(finals.max(), 2),
                )
            )
        elif len(finals) == 1:
            description.append(t("preview.pollster_final_one", value=t.number(finals.iloc[0], 2)))
        description += [grade_sentence, self._date_sentence()]
        scopes = self._summary_scopes(pollster_id=pollster_id)
        image = self._image(
            route,
            kind=t("preview.kind_pollster"),
            state=t("preview.state_many"),
            headlines=(t("preview.pollster_title", house=house),),
            baseline=self._baseline(scopes),
            footer=self._footer("M-3.5", "M-5.2"),
            c1=t("preview.og_card_c1") if n else "",
            visual=og.Badge(letter=letter, lines=tuple(x for x in lines if x)),
            low_certainty=grade["certainty"] == "low",
        )
        return Share(
            route=route,
            title=t("preview.pollster_title", house=house),
            description=" ".join(p for p in description if p),
            image=image,
            contract=Contract(
                "M-3.5 verdicts counted; M-5.2 grade",
                RESULT,
                self._scope_key(scopes),
                f"{INTERVAL} per verdict; grade with its certainty",
            ),
            caption=t("caption.pollster", house=house, n=elections),
        )

    # --- election -------------------------------------------------------------------------------

    def _common_sentence(self: "SiteBuilder", election_id: str) -> str:
        t = self.t
        items = self.common_items(election_id)
        shared = [i for i in items if i["shared"]]
        if shared:
            top = max(shared, key=lambda i: abs(i["value"] or 0))
            row = self.common_row(election_id, top["entity_id"])
            return t(
                "preview.metric_common_miss",
                election=self.election_label(election_id),
                party=top["entity"],
                side=self._side(top["value"]),
                value=t.number(abs(top["value"]), 1),
                low=t.signed(row["ci90_low"], 1),
                high=t.signed(row["ci90_high"], 1),
            )
        evaluated = [i for i in items if i["verdict"] != "insufficient_data"]
        if evaluated:
            return t("election.rf_conclusion_none", n=len(evaluated))
        return t("election.rf_conclusion_na", min=self.acc_min_houses())

    def _share_election(self: "SiteBuilder", route: str, election_id: str) -> Share | None:
        t, data = self.t, self.data
        if election_id not in data.election_ids:
            return None
        label = self.election_label(election_id)
        ranks = data.baseline_rankings(election_id)
        ranks = ranks[ranks["mae_common"].notna()]
        ordered = sorted(ranks.iterrows(), key=lambda r: self.house_label(r[1]["pollster_id"]))
        rows = tuple(
            (
                self.house_label(r["pollster_id"]),
                (float(r["mae_common"]),),
                t.number(r["mae_common"], 2),
            )
            for _, r in ordered
        )
        extent = svg.nice_extent([v for _, vs, _ in rows for v in vs], minimum=5.0, step=5.0)
        date = self._data_date()
        common = self._common_sentence(election_id)
        if len(rows) > 1:
            description = t(
                "preview.election_description",
                k=len(rows),
                window=self.window(),
                low=t.number(ranks["mae_common"].min(), 2),
                high=t.number(ranks["mae_common"].max(), 2),
                common=common,
                date=date,
            )
        elif rows:
            description = t(
                "preview.election_description_one",
                window=self.window(),
                house=rows[0][0],
                value=rows[0][2],
                date=date,
            )
        else:
            description = t("preview.election_description_none", window=self.window(), date=date)
        scopes = self._final_scopes(list(ranks["poll_id"]))
        more = t("preview.og_more", n=len(rows) - MAX_ROWS) if len(rows) > MAX_ROWS else ""
        image = self._image(
            route,
            kind=t("preview.kind_election"),
            state=t("preview.state_many"),
            headlines=(
                t("preview.election_title", election=label),
                t("preview.election_title", election=self.election_short(election_id)),
            ),
            baseline=self._baseline(scopes, election_id),
            footer=self._footer("M-2.2", "M-2.8"),
            c1=t("preview.og_c1_errors") if rows else "",
            visual=og.Rows(rows[:MAX_ROWS], extent, more)
            if rows
            else og.Hatched(t("election.finding_none")),
        )
        return Share(
            route=route,
            title=t("preview.election_title", election=label),
            description=self._with_annulled(description, election_id),
            image=image,
            contract=Contract(
                "M-2.8 mean error of each final poll (common set)",
                RESULT,
                self._scope_key(scopes),
                NO_INTERVAL,
            ),
            caption=t("caption.election", election=label),
        )

    # --- heatmaps -------------------------------------------------------------------------------

    def _heat_state(self: "SiteBuilder", value: Any, low: Any, high: Any) -> str:
        if _f(value) is None:
            return "na"
        if not self.ci_clear(low, high):
            return "ns"
        return f"{'o' if float(value) > 0 else 'u'}{self.heat_step(float(value))}"

    def _grid(
        self: "SiteBuilder", rows: list[tuple[str, list[str]]], n_cols: int
    ) -> tuple[og.Grid, int]:
        """The first 4 x 6 cells; the number of rows and columns left out is counted."""
        hidden = max(len(rows) - MAX_ROWS, 0) + max(n_cols - MAX_COLS, 0)
        grid = og.Grid(
            tuple((label, tuple(cells[:MAX_COLS])) for label, cells in rows[:MAX_ROWS]),
            self.t("preview.og_more", n=hidden) if hidden else "",
        )
        return grid, hidden

    def _share_heatmap(
        self: "SiteBuilder", route: str, measure: str, election_id: str | None = None
    ) -> Share | None:
        t, data = self.t, self.data
        if election_id is not None and election_id not in data.election_ids:
            return None
        date = self._data_date()
        title = t("preview.heatmap_title")
        caption = t("caption.heatmap")
        if measure == "campaign":
            effects = data.campaign_effects
            ids = [election_id] if election_id else data.election_ids
            counts = []
            for e in ids:
                cells = self.campaign_cells(e)
                counts.append((e, int(cells["clear"].sum()), len(cells)))
            k, n = sum(c[1] for c in counts), sum(c[2] for c in counts)
            if election_id:
                sub = effects[(effects["election_id"] == election_id)]
                entities = [
                    e
                    for e in data.entity_order(election_id)
                    if e in set(sub["entity_id"]) and e != OTHERS
                ]
                rows = []
                for pid in data.pollster_ids:
                    mine = sub[sub["pollster_id"] == pid].set_index("entity_id")
                    if mine.empty:
                        continue
                    rows.append(
                        (
                            self.house_label(pid),
                            [
                                self._heat_state(
                                    mine.at[e, "che"],
                                    mine.at[e, "ci90_low"],
                                    mine.at[e, "ci90_high"],
                                )
                                if e in mine.index and mine.at[e, "status"] != "no_reference"
                                else "na"
                                for e in entities
                            ],
                        )
                    )
                visual, _ = self._grid(rows, len(entities))
                headlines = (
                    t("preview.og_heatmap_campaign", election=self.election_label(election_id)),
                    t("preview.og_heatmap_campaign", election=self.election_short(election_id)),
                )
                title = f"{title} \u00b7 {self.election_label(election_id)}"
            else:
                lines = [
                    t("preview.og_heatmap_count", election=self.election_short(e), k=ki, n=ni)
                    for e, ki, ni in counts
                ]
                if len(lines) > 3:
                    lines = [*lines[:2], t("preview.og_more", n=len(lines) - 2)]
                visual = og.Lines(tuple(lines))
                headlines = (t("preview.og_heatmap_all"),)
            image = self._image(
                route,
                kind=t("preview.kind_heatmap"),
                state=t("preview.state_many"),
                headlines=headlines,
                baseline=t("preview.og_baseline_peers_campaign"),
                footer=self._footer("M-3.2"),
                number=str(k),
                unit=t("preview.og_unit_of", n=n),
                c1=t("preview.og_c1_heatmap"),
                visual=visual,
            )
            return Share(
                route=route,
                title=title,
                description=self._with_annulled(
                    t("preview.heatmap_description", k=k, n=n, date=date), election_id
                )
                if election_id
                else t("preview.heatmap_description", k=k, n=n, date=date),
                image=image,
                contract=Contract("M-3.2 campaign house effect", PEERS, "", INTERVAL),
                caption=caption,
            )
        if election_id:
            he = data.house_effects[data.house_effects["election_id"] == election_id]
            entities = [
                e
                for e in data.entity_order(election_id)
                if e in set(he["entity_id"]) and e != OTHERS
            ]
            rows = []
            for pid in data.pollster_ids:
                mine = he[he["pollster_id"] == pid].set_index("entity_id")
                if mine.empty:
                    continue
                rows.append(
                    (
                        self.house_label(pid),
                        [
                            "noci" if e in mine.index and _present(mine.at[e, "he"]) else "na"
                            for e in entities
                        ],
                    )
                )
            visual, _ = self._grid(rows, len(entities))
            values = he[(he["entity_id"] != OTHERS) & he["he"].notna()]
            label = self.election_label(election_id)
            k_ref = max(len(data.baseline_rankings(election_id)) - 1, 1)
            image = self._image(
                route,
                kind=t("preview.kind_heatmap"),
                state=t("preview.state_many"),
                headlines=(
                    t("preview.heatmap_final_title", election=label),
                    t("preview.heatmap_final_title", election=self.election_short(election_id)),
                ),
                baseline=t("caveat_band.baseline_peers_final", k=k_ref),
                footer=self._footer("M-2.5"),
                c1=t("preview.og_c1_noci_cells"),
                visual=visual,
            )
            return Share(
                route=route,
                title=t("preview.heatmap_final_title", election=label),
                description=self._with_annulled(
                    t("preview.heatmap_final_description", n=len(values), date=date), election_id
                ),
                image=image,
                contract=Contract("M-2.5 final-poll house effect", PEERS, "", NO_INTERVAL),
                caption=caption,
            )
        if not self.bias_converged():
            return None
        bias = data.bias
        estimated = bias[bias["status"].isin(ESTIMATED) & bias["m_mean"].notna()]
        k = sum(
            self.ci_clear(lo, hi)
            for lo, hi in zip(estimated["m_ci90_low"], estimated["m_ci90_high"], strict=True)
        )
        counts = bias.groupby("lean_id")["pollster_id"].nunique()
        units = bias.groupby("lean_id")["n_units"].max()
        leans = sorted(
            counts.index, key=lambda e: (-counts[e], -units[e], self.entity_label(str(e)))
        )
        rows = []
        for pid in data.pollster_ids:
            mine = bias[bias["pollster_id"] == pid].set_index("lean_id")
            if mine.empty:
                continue
            cells = []
            for lean in leans:
                if lean not in mine.index or mine.at[lean, "status"] not in ESTIMATED:
                    cells.append("na")
                    continue
                cells.append(
                    self._heat_state(
                        mine.at[lean, "m_mean"],
                        mine.at[lean, "m_ci90_low"],
                        mine.at[lean, "m_ci90_high"],
                    )
                )
            rows.append((self.house_label(pid), cells))
        visual, _ = self._grid(rows, len(leans))
        n_elections = len(data.election_ids)
        image = self._image(
            route,
            kind=t("preview.kind_heatmap"),
            state=t("preview.state_many"),
            headlines=(t("preview.og_pooled_heatmap"), t("preview.pooled_title")),
            baseline=t("caveat_band.baseline_result_all", n=n_elections),
            footer=self._footer("M-4.4"),
            number=str(k),
            unit=t("preview.og_unit_of", n=len(estimated)),
            c1=t("preview.og_c1_heatmap"),
            visual=visual,
        )
        return Share(
            route=route,
            title=t("preview.pooled_title"),
            description=t("preview.pooled_description", k=k, n=len(estimated), date=date),
            image=image,
            contract=Contract("M-4.4 pooled m", RESULT_ALL, "pooled", CREDIBLE),
            caption=t("caption.pooled"),
        )

    # --- comparison -----------------------------------------------------------------------------

    def _share_compare(self: "SiteBuilder", route: str, *houses: str) -> Share | None:
        t, data = self.t, self.data
        if any(p not in data.pollster_ids for p in houses):
            return None
        names = self.join([self.house_label(p) for p in houses])
        ranks = data.rankings[
            data.rankings["pollster_id"].isin(houses)
            & (data.rankings["election_id"] != ALL_ELECTIONS)
            & data.rankings["mae_common"].notna()
        ]
        rows = []
        for pid in houses:
            mine = ranks[ranks["pollster_id"] == pid]
            order = {e: i for i, e in enumerate(data.election_ids)}
            values = [
                float(v)
                for _, v in sorted(
                    zip(mine["election_id"], mine["mae_common"], strict=True),
                    key=lambda item: order.get(item[0], 0),
                )
            ]
            if not values:
                text = t("preview.og_no_final")
            elif len(values) == 1:
                text = t.number(values[0], 2)
            else:
                text = f"{t.number(min(values), 2)}\u2013{t.number(max(values), 2)}"
            rows.append((self.house_label(pid), tuple(values), text))
        extent = svg.nice_extent([v for _, vs, _ in rows for v in vs], minimum=5.0, step=5.0)
        scopes = self._final_scopes(list(ranks["poll_id"]))
        image = self._image(
            route,
            kind=t("preview.kind_compare"),
            state=t("preview.state_many"),
            headlines=(t("preview.compare_title", houses=names),),
            baseline=self._baseline(scopes),
            footer=self._footer("M-2.2", "M-2.8"),
            c1=t("preview.og_c1_compare"),
            visual=og.Rows(tuple(rows), extent),
        )
        return Share(
            route=route,
            title=t("preview.compare_title", houses=names),
            description=t("preview.compare_description", date=self._data_date()),
            image=image,
            contract=Contract(
                "M-2.8 mean error of each final poll, per election",
                RESULT,
                self._scope_key(scopes),
                NO_INTERVAL,
            ),
            caption=t("caption.compare", houses=names),
        )

    # --- single findings ------------------------------------------------------------------------

    def result_verdict(
        self: "SiteBuilder", election_id: str, pollster_id: str, entity_id: str
    ) -> str:
        """The M-3.5 verdict of one finding against the result, with its 90% interval: the
        line the campaign finding page shows, and its preview leads with (ADR-0016)."""
        t = self.t
        if entity_id == OTHERS:
            return t("grid.side_others")
        row = self.verdict_row(election_id, pollster_id, entity_id)
        if row is None:
            return ""
        verdict = str(row["verdict"])
        if verdict not in EVALUATED:
            return self.verdict_text(row)
        return t(
            "timeline.verdict_value",
            label=t(f"verdict.label_{verdict}"),
            value=t.signed(row["mean_w"], 1),
            low=t.signed(row["ci90_low"], 1),
            high=t.signed(row["ci90_high"], 1),
        )

    def _share_finding(
        self: "SiteBuilder", route: str, pollster_id: str, entity_id: str, scope: str, measure: str
    ) -> Share | None:
        if scope == routes.SCOPE_ALL:
            return self._share_pooled(route, pollster_id, entity_id) if measure == "final" else None
        if measure == "campaign":
            return self._share_campaign(route, scope, pollster_id, entity_id)
        return self._share_final(route, scope, pollster_id, entity_id)

    def _finding_names(self: "SiteBuilder", pollster_id: str, entity_id: str) -> dict[str, str]:
        return {"house": self.house_label(pollster_id), "party": self.entity_label(entity_id)}

    def _share_campaign(
        self: "SiteBuilder", route: str, election_id: str, pollster_id: str, entity_id: str
    ) -> Share:
        t = self.t
        names = self._finding_names(pollster_id, entity_id)
        label = self.election_label(election_id)
        short = self.election_short(election_id)
        title = f"{names['house']} \u00b7 {names['party']} \u00b7 {label}"
        row = self.verdict_row(election_id, pollster_id, entity_id)
        verdict = str(row["verdict"]) if row is not None else ""
        scopes = self._summary_scopes(
            election_id=election_id, pollster_id=pollster_id, entity_id=entity_id
        )
        base = {
            "kind": t("preview.kind_finding"),
            "baseline": self._baseline(scopes, election_id),
            "footer": self._footer("M-3.5"),
        }
        status = self._with_annulled(
            t("preview.finding_status", date=self._data_date()), election_id
        )
        contract = Contract("M-3.5 verdict (mean_w)", RESULT, self._scope_key(scopes), INTERVAL)
        if verdict not in EVALUATED or _f(row["mean_w"]) is None:
            reason = self.result_verdict(election_id, pollster_id, entity_id) or t(
                "verdict.label_insufficient_data"
            )
            image = self._image(
                route,
                state=t("caveat_band.preliminary"),
                headlines=(t("preview.og_insufficient", election=short, **names),),
                visual=og.Hatched(reason),
                **base,
            )
            why = reason.split(": ", 1)[-1]
            return Share(
                route=route,
                title=title,
                description=" ".join(
                    (
                        t("preview.metric_verdict_insufficient", election=label, why=why, **names),
                        status,
                    )
                ),
                image=image,
                contract=Contract(contract.metric, RESULT, contract.scope, NONE),
                caption=t("caption.finding_insufficient", election=label, **names),
            )
        mean = float(row["mean_w"])
        clear = self.ci_clear(row["ci90_low"], row["ci90_high"])
        few = "few_polls" in _parts(row["notice"])
        value = t.signed(mean, 1)
        interval = {"low": t.signed(row["ci90_low"], 1), "high": t.signed(row["ci90_high"], 1)}
        side = self._side(mean)
        if verdict in CONSTANT:
            keys = ("og_verdict_low",) if few else ("og_verdict", "og_verdict_short")
            headlines = tuple(t(f"preview.{k}", election=short, side=side, **names) for k in keys)
            metric = t("preview.metric_verdict", side=side, value=value, **interval, **names)
        elif verdict == "close":
            headlines = (t("preview.og_verdict_close", election=short, **names),)
            metric = t("preview.metric_verdict_close", value=value, **interval, **names)
        else:
            headlines = (t("preview.og_verdict_unclear", election=short, **names),)
            metric = t("preview.metric_verdict_unclear", value=value, **interval, **names)
        context = ""
        effect = self.data.campaign_effects
        effect = effect[
            (effect["election_id"] == election_id)
            & (effect["pollster_id"] == pollster_id)
            & (effect["entity_id"] == entity_id)
        ]
        if not effect.empty and _present(effect.iloc[0]["che"]):
            che = effect.iloc[0]
            if self.ci_clear(che["ci90_low"], che["ci90_high"]):
                context = t(
                    "preview.metric_peers_campaign",
                    value=t.signed(che["che"], 1),
                    low=t.signed(che["ci90_low"], 1),
                    high=t.signed(che["ci90_high"], 1),
                    **names,
                )
            else:
                context = t(
                    "preview.metric_peers_campaign_ns", value=t.signed(che["che"], 1), **names
                )
        image = self._image(
            route,
            state=t("preview.state_few_polls") if few else t("caveat_band.preliminary"),
            low_certainty=few,
            headlines=headlines,
            number=value if clear else f"\u2248 {value}",
            unit=t("common.pp"),
            number_style="clear" if clear else "ns",
            c1=self._interval(row["ci90_low"], row["ci90_high"]),
            visual=self._bar(mean, row["ci90_low"], row["ci90_high"], "clear" if clear else "ns"),
            **base,
        )
        caption_key = "caption.finding" if clear else "caption.finding_ns"
        return Share(
            route=route,
            title=title,
            description=" ".join(p for p in (metric, context, status) if p),
            image=image,
            contract=contract,
            caption=t(caption_key, election=label, value=value, **interval, **names),
        )

    def _share_final(
        self: "SiteBuilder", route: str, election_id: str, pollster_id: str, entity_id: str
    ) -> Share | None:
        t, data = self.t, self.data
        he = data.house_effects
        match = he[
            (he["election_id"] == election_id)
            & (he["pollster_id"] == pollster_id)
            & (he["entity_id"] == entity_id)
        ]
        if match.empty:
            return None
        row = match.iloc[0]
        names = self._finding_names(pollster_id, entity_id)
        label = self.election_label(election_id)
        short = self.election_short(election_id)
        error = float(row["e"])
        value = self.pp(error)
        side = self._side(error, "preview.pooled_side")
        scopes = self._final_scopes([str(row["poll_id"])])
        stab = self.he_range(election_id, pollster_id, entity_id)
        context = ""
        if stab is not None and _present(row["he"]):
            context = t(
                "preview.metric_peers_final",
                value=self.pp(row["he"]),
                low=self.pp(stab["min"]),
                high=self.pp(stab["max"]),
                **names,
            )
        image = self._image(
            route,
            kind=t("preview.kind_finding"),
            state=t("caveat_band.preliminary"),
            headlines=(
                t("preview.og_final_party", election=short, side=side, **names),
                t("preview.og_final_party_short", election=short, side=side, **names),
            ),
            baseline=self._baseline(scopes, election_id),
            footer=self._footer("M-2.1", "M-1.3"),
            number=value,
            unit=t("common.pp"),
            number_style="noci",
            c1=t("caveat_band.no_interval"),
            visual=self._bar(error, None, None, "noci"),
        )
        description = [
            t("preview.metric_final_party", value=value, **names),
            context,
            self._with_annulled(t("preview.finding_status", date=self._data_date()), election_id),
        ]
        return Share(
            route=route,
            title=f"{names['house']} \u00b7 {names['party']} \u00b7 {label}",
            description=" ".join(p for p in description if p),
            image=image,
            contract=Contract(
                "M-2.1 signed error of the final poll", RESULT, self._scope_key(scopes), NO_INTERVAL
            ),
            caption=t("caption.finding_noci", election=label, value=value, **names),
        )

    def _share_pooled(
        self: "SiteBuilder", route: str, pollster_id: str, lean_id: str
    ) -> Share | None:
        t, data = self.t, self.data
        bias = data.bias
        match = bias[(bias["pollster_id"] == pollster_id) & (bias["lean_id"] == lean_id)]
        if match.empty or not self.bias_converged():
            return None
        row = match.iloc[0]
        house = self.house_label(pollster_id)
        party = self.lean_label(lean_id, str(row["entities"]))
        title = f"{house} \u00b7 {party} \u00b7 {t('pooled.title')}"
        n = int(row["n_units"])
        status = t("preview.finding_status", date=self._data_date())
        if any(self.annulled_caveat(e) for e in _parts(row["elections"])):
            status = f"{status} {t('pooled_finding.annulled')}"
        if n == 1:
            elections = _parts(row["elections"])
            finals = data.final_polls
            scopes = set(
                finals.loc[
                    (finals["pollster_id"] == pollster_id) & finals["election_id"].isin(elections),
                    "target_scope",
                ].dropna()
            )
            baseline = self._baseline(scopes, elections[0] if elections else None)
        else:
            baseline = t("caveat_band.baseline_result_all", n=n)
        base = {
            "kind": t("preview.kind_finding"),
            "baseline": baseline,
            "footer": self._footer("M-4.4"),
        }
        estimated = str(row["status"]) in ESTIMATED and _f(row["m_mean"]) is not None
        if not estimated:
            reason = self.reason_text(row["reason"]) or self.reason_text(row["status"])
            image = self._image(
                route,
                state=t("caveat_band.preliminary"),
                headlines=(
                    t("preview.og_pooled_none", house=house, party=party),
                    t("preview.og_pooled_none", house=house, party=self.entity_label(lean_id)),
                ),
                visual=og.Hatched(reason),
                **base,
            )
            sentence = t("preview.metric_pooled_none", house=house, party=party, reason=reason)
            return Share(
                route=route,
                title=title,
                description=f"{sentence} {status}",
                image=image,
                contract=Contract("M-4.4 pooled m", RESULT_ALL, "pooled", NONE),
                caption=sentence,
            )
        m = float(row["m_mean"])
        clear = self.ci_clear(row["m_ci90_low"], row["m_ci90_high"])
        few = str(row["status"]) == FEW_UNITS
        side_key, p = self.side_probability(row)
        side = t(f"preview.pooled_side_{side_key}")
        values = {
            "n": n,
            "house": house,
            "party": party,
            "value": t.number(abs(m), 1),
            "low": t.signed(row["m_ci90_low"], 1),
            "high": t.signed(row["m_ci90_high"], 1),
        }
        if clear:
            metric = t("preview.metric_pooled", side=side, p=t.number(p, 2), **values)
            key = "og_pooled_one" if n == 1 else "og_pooled"
            caption = t("caption.finding_all", **{**values, "value": self.pp(m, 1)})
        else:
            metric = t("preview.metric_pooled_ns", **{**values, "value": self.pp(m, 1)})
            key = "og_pooled_one_ns" if n == 1 else "og_pooled_ns"
            caption = t("caption.finding_all_ns", **values)
        number = self.pp(m, 1)
        short_party = self.entity_label(lean_id)
        image = self._image(
            route,
            state=t("preview.state_one_election") if few else t("caveat_band.preliminary"),
            low_certainty=few,
            headlines=(
                t(f"preview.{key}", side=side, **values),
                t(f"preview.{key}", side=side, **{**values, "party": short_party}),
                *(
                    ()
                    if clear
                    else (t("preview.og_pooled_ns_short", **{**values, "party": short_party}),)
                ),
            ),
            number=number if clear else f"\u2248 {number}",
            unit=t("common.pp"),
            number_style="clear" if clear else "ns",
            c1=self._interval(row["m_ci90_low"], row["m_ci90_high"]),
            visual=self._bar(m, row["m_ci90_low"], row["m_ci90_high"], "clear" if clear else "ns"),
            **base,
        )
        return Share(
            route=route,
            title=title,
            description=f"{metric} {status}",
            image=image,
            contract=Contract("M-4.4 pooled m", RESULT_ALL, "pooled", CREDIBLE),
            caption=caption,
        )


def image_jobs(shares: list[Share], output: Path, brand: str) -> list[tuple[Path, str]]:
    """(path, SVG) of every image to write: one per shareable page, and the generic one."""
    jobs = []
    generic = None
    for share in shares:
        if share.shareable:
            path = output / share.route.strip("/") / IMAGE_NAME
            jobs.append((path, og.preview_svg(share.image, brand)))
        elif generic is None or share.route == routes.HOME:
            generic = share
    if generic is not None:
        jobs.append((output / IMAGE_NAME, og.preview_svg(generic.image, brand)))
    return jobs

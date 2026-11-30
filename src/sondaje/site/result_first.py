"""Result-first view models (T-035, ADR-0016): every poll against the official result.

The tables come from ``build/campaign_accuracy/`` (METHODOLOGY M-3.5, ``sondaje
campaign-accuracy``): ``poll_deviations`` (one row per poll and party, the signed deviation
``e`` from the result), ``house_summary`` and ``verdicts`` (one row per house, election and
party), ``common_miss`` (one row per election and party) and ``settings``. Nothing here
computes a metric: the code selects, sorts and counts rows, formats their values and colours
them by a stored category. The display rules are:

- A grid cell is **close** when ``|e| <= band`` (edges included, as the "close" rule of
  M-3.5), **above** when ``e`` is beyond the band on the plus side, **below** on the minus
  side. ``band`` is the stored M-3.5 band of the house's unit (``house_summary.band``) or,
  when that unit has none, the band of the common miss for the same election and party
  (``common_miss.band``, the same rule at the final polls' result share). With no band in
  ``build/``, the value is shown without a colour (``unbanded``): a missing band is never
  drawn as "close".
- A poll that does not enter the summary (row ``status`` other than ``ok``, for example a
  different ballot) keeps its value but no colour; a missing ``e`` is hatched with no number.
- Alternative scenarios (``not_headline``) are left out of the grid; their number is shown.
- The mean row and the verdict lines are coloured by the stored ``verdict``.
"""

from typing import TYPE_CHECKING, Any

import pandas as pd
from markupsafe import Markup

from sondaje.site import routes, svg
from sondaje.site.data import OTHERS

if TYPE_CHECKING:
    from sondaje.site.pages import SiteBuilder, SourceLinks

CONSTANT: tuple[str, ...] = ("constant_above", "constant_below")
EVALUATED: tuple[str, ...] = ("constant_above", "constant_below", "close", "unclear")
VERDICT_CSS: dict[str, str] = {
    "constant_above": "v-above",
    "constant_below": "v-below",
    "close": "v-close",
    "unclear": "v-unclear",
    "insufficient_data": "is-insufficient",
}
"""Colour class of each M-3.5 verdict (ADR-0016 categories)."""
SHARED: tuple[str, ...] = ("all_above", "all_below")
COMMON_CSS: dict[str, str] = {
    "all_above": "v-above",
    "all_below": "v-below",
    "close": "v-close",
    "mixed": "v-unclear",
    "unclear": "v-unclear",
    "insufficient_data": "is-insufficient",
}
SIDE_CSS: dict[str, str] = {
    "above": "g-above",
    "below": "g-below",
    "close": "g-close",
    "unbanded": "g-unbanded",
    "excluded": "g-excluded",
    "others": "g-excluded",
    "missing": "is-insufficient",
}
"""Colour class of a grid cell for each display side. The common "others" bucket gets no
colour: it gets no verdict either, because its content differs between houses (M-3.5)."""
NOT_HEADLINE = "not_headline"
OK = "ok"
SOFT_VERDICT_PP = 3.0
"""Below this ``|mean_w|`` (pp), a constant verdict uses the softer "a little above / below the
result" wording (locale keys ``verdict.constant_*_soft``; owner decision 2026-11-30, T-035). A
wording rule only: the verdict category comes from build/ unchanged."""


def _present(value: Any) -> bool:
    if value is None:
        return False
    try:
        return not pd.isna(value)
    except (TypeError, ValueError):
        return value != ""


def _f(value: Any) -> float | None:
    return float(value) if _present(value) and value != "" else None


def _parts(value: Any) -> list[str]:
    return [p for p in str(value).split(";") if p] if _present(value) else []


def side(e: Any, status: str, band: float | None) -> str:
    """Display side of one poll's deviation (module docstring)."""
    value = _f(e)
    if value is None:
        return "missing"
    if status != OK:
        return "excluded"
    if band is None:
        return "unbanded"
    if abs(value) <= band:
        return "close"
    return "above" if value > 0 else "below"


class ResultFirst:
    """Mixin of :class:`~sondaje.site.pages.SiteBuilder` for the result-first screens."""

    # --- lookups --------------------------------------------------------------------------------

    def acc_setting(self: "SiteBuilder", name: str) -> str:
        return self.data.accuracy_settings.get(name, "")

    def acc_min_polls(self: "SiteBuilder") -> int:
        return int(float(self.acc_setting("accuracy_min_polls") or 0))

    def acc_min_houses(self: "SiteBuilder") -> int:
        return int(float(self.acc_setting("common_min_houses") or 0))

    def summary_row(
        self: "SiteBuilder", election_id: str, pollster_id: str, entity_id: str
    ) -> pd.Series | None:
        table = self.data.house_summary
        row = table[
            (table["election_id"] == election_id)
            & (table["pollster_id"] == pollster_id)
            & (table["entity_id"] == entity_id)
        ]
        return None if row.empty else row.iloc[0]

    def verdict_row(
        self: "SiteBuilder", election_id: str, pollster_id: str, entity_id: str
    ) -> pd.Series | None:
        table = self.data.verdicts
        row = table[
            (table["election_id"] == election_id)
            & (table["pollster_id"] == pollster_id)
            & (table["entity_id"] == entity_id)
        ]
        return None if row.empty else row.iloc[0]

    def common_row(self: "SiteBuilder", election_id: str, entity_id: str) -> pd.Series | None:
        table = self.data.common_miss
        row = table[(table["election_id"] == election_id) & (table["entity_id"] == entity_id)]
        return None if row.empty else row.iloc[0]

    def close_band(
        self: "SiteBuilder", election_id: str, pollster_id: str, entity_id: str
    ) -> float | None:
        """The stored M-3.5 band of the unit, else of the common miss (module docstring)."""
        row = self.summary_row(election_id, pollster_id, entity_id)
        band = _f(row["band"]) if row is not None else None
        if band is None:
            common = self.common_row(election_id, entity_id)
            band = _f(common["band"]) if common is not None else None
        return band

    def accuracy_entities(self: "SiteBuilder", election_id: str, frame: pd.DataFrame) -> list[str]:
        """Entities of ``frame`` with a deviation, in the display order of the election."""
        present = list(dict.fromkeys(frame.loc[frame["e"].notna(), "entity_id"]))
        order = [e for e in self.data.entity_order(election_id) if e in present]
        rest = [e for e in present if e not in order and e != OTHERS]
        out = [e for e in order if e != OTHERS] + rest
        return [*out, OTHERS] if OTHERS in present else out

    def accuracy_elections(self: "SiteBuilder", pollster_id: str | None = None) -> list[str]:
        table = self.data.poll_deviations
        if pollster_id is not None:
            table = table[table["pollster_id"] == pollster_id]
        present = set(table["election_id"])
        return [e for e in self.data.election_ids if e in present]

    # --- wording --------------------------------------------------------------------------------

    def verdict_text(self: "SiteBuilder", row: pd.Series) -> str:
        """One verdict line in the ADR-0016 wording, with its magnitude or its reason."""
        t = self.t
        verdict = str(row["verdict"])
        party = self.entity_label(row["entity_id"])
        value = t.signed(row["mean_w"], 1)
        reasons = _parts(row["reason"])
        if verdict in CONSTANT:
            mean = _f(row["mean_w"])
            soft = mean is not None and abs(mean) < SOFT_VERDICT_PP
            key = f"verdict.{verdict}_soft" if soft else f"verdict.{verdict}"
            return t(key, party=party, value=value)
        if verdict == "close":
            return t(f"verdict.{verdict}", party=party, value=value)
        if verdict == "unclear":
            why = next(
                (
                    t(f"verdict.why_{r}")
                    for r in ("mixed_directions", "final_poll_other_side", "interval_crosses_band")
                    if r in reasons
                ),
                t("verdict.why_interval_includes_zero"),
            )
            return t("verdict.unclear", value=value, why=why)
        why_key = next(
            (
                r
                for r in ("entity_not_named", "no_final_poll", "final_poll_not_used")
                if r in reasons
            ),
            "below_min_polls",
        )
        n_used = int(_f(row["n_used"]) or 0)
        why = t(
            f"verdict.why_{why_key}",
            n=self.polls_count(n_used),
            min=self.acc_min_polls(),
            window=self.window(),
        )
        return t("verdict.insufficient_data", why=why)

    def common_text(self: "SiteBuilder", row: pd.Series) -> str:
        t = self.t
        verdict = str(row["common_verdict"])
        party = self.entity_label(row["entity_id"])
        mean = _f(row["mean_final_e"])
        if verdict in SHARED:
            return t(
                f"common_miss.{verdict}",
                party=party,
                value=t.number(abs(mean) if mean is not None else None, 1),
            )
        if verdict in ("close", "unclear"):
            return t(f"common_miss.{verdict}", value=t.signed(mean, 1))
        if verdict == "mixed":
            return t("common_miss.mixed")
        return t(
            "common_miss.insufficient_data",
            n=self.houses_count(int(_f(row["n_houses"]) or 0)),
            min=self.acc_min_houses(),
        )

    # --- pollster page --------------------------------------------------------------------------

    def poll_grid(
        self: "SiteBuilder", election_id: str, pollster_id: str, links: "SourceLinks"
    ) -> dict[str, Any] | None:
        """Every poll of one house at one election against the result, party by party."""
        t, data = self.t, self.data
        table = data.poll_deviations
        rows = table[(table["election_id"] == election_id) & (table["pollster_id"] == pollster_id)]
        if rows.empty:
            return None
        scenario = rows.groupby("poll_id")["reason"].apply(
            lambda r: all(NOT_HEADLINE in _parts(v) for v in r)
        )
        hidden = [p for p, s in scenario.items() if s]
        rows = rows[~rows["poll_id"].isin(hidden)]
        entities = self.accuracy_entities(election_id, rows)
        bands = {e: self.close_band(election_id, pollster_id, e) for e in entities}
        polls = rows.drop_duplicates("poll_id").assign(
            _when=lambda f: f["fieldwork_end"].fillna(f["published_date"])
        )
        polls = polls.sort_values(["_when", "poll_id"], na_position="first")
        grid_rows = []
        any_total = False
        for _, poll in polls.iterrows():
            sub = rows[rows["poll_id"] == poll["poll_id"]].set_index("entity_id")
            statuses = set(sub["status"])
            used = OK in statuses
            reasons = [
                r
                for v in sub["reason"]
                for r in _parts(v)
                if r not in ("entity_not_named", NOT_HEADLINE)
            ]
            note = ""
            if not used and reasons:
                key = f"grid.reason_{reasons[0]}"
                note = t(key) if t.has(key) else t("grid.reason_other", reason=reasons[0])
            total = str(poll["target_scope"]) == "total"
            any_total |= total
            cells = []
            for entity in entities:
                if entity not in sub.index:
                    cells.append({"css": SIDE_CSS["missing"], "text": t("common.na"), "title": ""})
                    continue
                cell = sub.loc[entity]
                s = side(cell["e"], str(cell["status"]), bands[entity])
                if entity == OTHERS and s != "missing":
                    s = "others"
                text = t.signed(cell["e"], 1) if s != "missing" else t("common.na")
                cells.append(
                    {
                        "css": SIDE_CSS[s],
                        "text": text,
                        "title": f"{self.entity_label(entity)}: {t(f'grid.side_{s}')}",
                    }
                )
            when = poll["fieldwork_end"] if _present(poll["fieldwork_end"]) else None
            grid_rows.append(
                {
                    "date": t.date(when if when else poll["published_date"]),
                    "days": t("accuracy.sublabel", days=self.days(poll["days_before"]))
                    if _present(poll["days_before"])
                    else "",
                    "final": bool(poll["final_poll"]),
                    "used": used,
                    "note": note,
                    "total": total,
                    "src": links.poll(poll["poll_id"]),
                    "verification": links.verification_tag(poll["poll_id"]),
                    "cells": cells,
                }
            )
        mean = []
        for entity in entities:
            summary = self.summary_row(election_id, pollster_id, entity)
            verdict = self.verdict_row(election_id, pollster_id, entity)
            value = _f(summary["mean_w"]) if summary is not None else None
            if value is None:
                mean.append({"css": "is-insufficient", "text": t("common.na"), "title": ""})
                continue
            css = VERDICT_CSS.get(str(verdict["verdict"]), "") if verdict is not None else ""
            mean.append(
                {
                    "css": css or SIDE_CSS["others"],
                    "text": t.signed(value, 1),
                    "title": self.entity_label(entity),
                }
            )
        return {
            "entities": [
                {"label": self.entity_label(e), "swatch": self.entity_colour(e)} for e in entities
            ],
            "rows": grid_rows,
            "mean": mean,
            "hidden": t.count(len(hidden), "grid.scenarios_one", "grid.scenarios_many")
            if hidden
            else "",
            "any_total": any_total,
        }

    def verdict_lines(self: "SiteBuilder", election_id: str, pollster_id: str) -> dict[str, Any]:
        """One line per party with a verdict; the parties the house never named, in one line."""
        t, table = self.t, self.data.verdicts
        rows = table[(table["election_id"] == election_id) & (table["pollster_id"] == pollster_id)]
        order = {e: i for i, e in enumerate(self.data.entity_order(election_id))}
        rows = rows.assign(_o=rows["entity_id"].map(order).fillna(len(order)))
        rows = rows.sort_values(["_o", "entity_id"])
        out, not_named = [], []
        for _, row in rows.iterrows():
            verdict = str(row["verdict"])
            if verdict == "insufficient_data" and "entity_not_named" in _parts(row["reason"]):
                not_named.append(self.entity_label(row["entity_id"]))
                continue
            notices = _parts(row["notice"])
            tags = [t("states.few_polls")] if "few_polls" in notices else []
            out.append(
                {
                    "entity": self.entity_label(row["entity_id"]),
                    "verdict": verdict,
                    "label": t(f"verdict.label_{verdict}"),
                    "css": VERDICT_CSS.get(verdict, ""),
                    "text": self.verdict_text(row),
                    "tags": tags,
                    "mirror": "two_candidate_mirror" in notices,
                }
            )
        return {
            "items": out,
            "not_named": t("verdict.not_named", parties=self.join(not_named)) if not_named else "",
            "mirror": any(v["mirror"] for v in out),
        }

    def final_poll_block(
        self: "SiteBuilder", election_id: str, pollster_id: str, links: "SourceLinks"
    ) -> dict[str, Any] | None:
        """The house's final poll (M-1.3) against the result, party by party."""
        t, data = self.t, self.data
        table = data.house_summary
        rows = table[
            (table["election_id"] == election_id)
            & (table["pollster_id"] == pollster_id)
            & table["final_poll_id"].notna()
        ]
        if rows.empty:
            return None
        poll_id = str(rows.iloc[0]["final_poll_id"])
        entities = [
            e
            for e in self.accuracy_entities(election_id, rows.rename(columns={"final_e": "e"}))
            if e != OTHERS
        ]
        bars = []
        for entity in entities:
            row = rows[rows["entity_id"] == entity].iloc[0]
            value = _f(row["final_e"])
            if value is None:
                continue
            s = side(value, OK, self.close_band(election_id, pollster_id, entity))
            text = t.signed(value, 1)
            bars.append(
                svg.BarRow(
                    label=self.entity_label(entity),
                    swatch=self.entity_colour(entity),
                    value=value,
                    value_text=f"\u2248 {text}" if s == "close" else text,
                    fill={"close": "ns", "unbanded": "noci"}.get(s, "clear"),
                )
            )
        if not bars:
            return None
        poll = data.poll_deviations[data.poll_deviations["poll_id"] == poll_id]
        when = poll.iloc[0]["fieldwork_end"] if not poll.empty else None
        days = poll.iloc[0]["days_before"] if not poll.empty else None
        kwargs = {
            "title": f"{t('final.title')} · {self.house_label(pollster_id)} · "
            f"{self.election_label(election_id)}",
            "desc": "; ".join(f"{b.label}: {b.value_text}" for b in bars),
            "under_label": f"\u2190 {t('grid.side_below')}",
            "over_label": f"{t('grid.side_above')} \u2192",
            "axis_label": t("final.axis"),
        }
        chart = svg.responsive(
            svg.diverging_bars(bars, css_id=f"fin-{election_id}", width=560, **kwargs),
            svg.diverging_bars(
                bars,
                css_id=f"fin-{election_id}-n",
                width=svg.NARROW_WIDTH,
                label_width=100,
                **kwargs,
            ),
        )
        return {
            "when": t(
                "final.when",
                date=t.date(when) if _present(when) else t("common.na"),
                days=self.days(days) if _present(days) else t("common.na"),
            ),
            "src": links.poll(poll_id),
            "verification": links.verification_tag(poll_id),
            "chart": chart,
        }

    def rf_headline(self: "SiteBuilder", pollster_id: str) -> dict[str, Any]:
        """The big number and one line that open a pollster card (ADR-0016, ADR-0010 amended):
        how many of the house's party verdicts are a constant deviation from the result."""
        t = self.t
        name = self.house_label(pollster_id)
        table = self.data.verdicts
        rows = table[table["pollster_id"] == pollster_id]
        counts = rows["verdict"].value_counts()
        n = int(sum(counts.get(v, 0) for v in EVALUATED))
        k = int(sum(counts.get(v, 0) for v in CONSTANT))
        insufficient = int(counts.get("insufficient_data", 0))
        grade = self.grade_state(pollster_id)
        tags = ["ci"]
        if rows["notice"].map(lambda v: "few_polls" in _parts(v)).any():
            tags.append("few")
        if grade["certainty"] == "low":
            tags.append("low")
        if grade["state"] == "unrated":
            tags.append("nograde")
        meta = (
            t("pollster.rf_meta", n=insufficient, min=self.acc_min_polls()) if insufficient else ""
        )
        if n == 0:
            return {
                "number": t("common.na"),
                "number_label": t("pollster.rf_label"),
                "text": t("pollster.rf_text_none", name=name, min=self.acc_min_polls()),
                "meta": meta,
                "tags": ["na", *tags[1:]],
            }
        return {
            "number": t("pollster.rf_number", k=k, n=n),
            "number_label": t("pollster.rf_label"),
            "text": t(
                "pollster.rf_text",
                name=name,
                k=k,
                n=n,
                close=int(counts.get("close", 0)),
                unclear=int(counts.get("unclear", 0)),
            ),
            "meta": meta,
            "tags": tags,
        }

    def rf_sections(self: "SiteBuilder", pollster_id: str, links: "SourceLinks") -> list[dict]:
        sections = []
        for election_id in self.accuracy_elections(pollster_id):
            sections.append(
                {
                    "election_id": election_id,
                    "label": self.election_label(election_id),
                    "route": routes.election(election_id),
                    "grid": self.poll_grid(election_id, pollster_id, links),
                    "verdicts": self.verdict_lines(election_id, pollster_id),
                    "final": self.final_poll_block(election_id, pollster_id, links),
                }
            )
        return sections

    # --- election page --------------------------------------------------------------------------

    def common_items(self: "SiteBuilder", election_id: str) -> list[dict[str, Any]]:
        table = self.data.common_miss
        rows = table[table["election_id"] == election_id]
        order = {e: i for i, e in enumerate(self.data.entity_order(election_id))}
        rows = rows.assign(_o=rows["entity_id"].map(order).fillna(len(order)))
        out = []
        for _, row in rows.sort_values(["_o", "entity_id"]).iterrows():
            verdict = str(row["common_verdict"])
            out.append(
                {
                    "entity_id": row["entity_id"],
                    "entity": self.entity_label(row["entity_id"]),
                    "swatch": self.entity_colour(row["entity_id"]),
                    "verdict": verdict,
                    "shared": verdict in SHARED,
                    "css": COMMON_CSS.get(verdict, ""),
                    "text": self.common_text(row),
                    "value": _f(row["mean_final_e"]),
                }
            )
        return out

    def common_conclusion(self: "SiteBuilder", election_id: str) -> tuple[str, list[str]]:
        """The one-line conclusion of an election page: the common miss (ADR-0016)."""
        t = self.t
        items = self.common_items(election_id)
        shared = [i for i in items if i["shared"]]
        evaluated = [i for i in items if i["verdict"] != "insufficient_data"]
        if shared:
            top = max(shared, key=lambda i: abs(i["value"] or 0))
            text = top["text"][:1].upper() + top["text"][1:]
            rest = [i["entity"] for i in shared if i is not top]
            if rest:
                text = t("election.rf_conclusion_more", first=text, others=self.join(rest))
            return text, ["ci", "low"]
        if evaluated:
            return t("election.rf_conclusion_none", n=len(evaluated)), ["ci", "low"]
        return t("election.rf_conclusion_na", min=self.acc_min_houses()), ["na"]

    def deviation_panels(self: "SiteBuilder", election_id: str) -> dict[str, Any] | None:
        """Every house's polls against the result over time, one small chart per party."""
        t, data = self.t, self.data
        table = data.poll_deviations
        rows = table[(table["election_id"] == election_id) & (table["status"] == OK)]
        rows = rows[rows["entity_id"] != OTHERS]
        if rows.empty:
            return None
        houses = [p for p in data.pollster_ids if p in set(rows["pollster_id"])]
        extent = svg.nice_extent(list(rows["e"].dropna()), minimum=5.0, step=5.0)
        days = max(
            int(data.config.campaign_days),
            int(svg.nice_extent(list(rows["days_before"].dropna()), minimum=30.0, step=30.0)),
        )
        commons = {i["entity_id"]: i for i in self.common_items(election_id)}
        panels = []
        for entity in self.accuracy_entities(election_id, rows):
            sub = rows[rows["entity_id"] == entity]
            common = self.common_row(election_id, entity)
            band = _f(common["band"]) if common is not None else None
            points = []
            for _, row in sub.iterrows():
                house = self.house_label(row["pollster_id"])
                own_band = self.close_band(election_id, row["pollster_id"], entity)
                s = side(row["e"], OK, own_band)
                points.append(
                    svg.DeviationPoint(
                        days_before=float(row["days_before"]),
                        value=float(row["e"]),
                        house_index=houses.index(row["pollster_id"]),
                        side=s,
                        final=bool(row["final_poll"]),
                        unverified=data.verified(row["poll_id"]) is False,
                        label=f"{house}, {t.date(row['fieldwork_end'])}: "
                        f"{t.signed(row['e'], 1)} {t('common.pp')}",
                    )
                )
            label = self.entity_label(entity)
            chart = svg.deviation_over_time(
                points,
                band=band,
                extent=extent,
                days=days,
                title=f"{label} · {self.election_label(election_id)}",
                desc="; ".join(p.label for p in points),
                zero_label=t("timeline_rf.zero"),
                band_label=t("timeline_rf.band"),
                axis_label=t("timeline_rf.axis"),
                css_id=f"dv-{election_id}-{entity}",
            )
            item = commons.get(entity)
            panels.append(
                {
                    "entity": label,
                    "swatch": self.entity_colour(entity),
                    "chart": chart,
                    "common": item["text"] if item else "",
                    "css": item["css"] if item else "",
                }
            )
        return {
            "panels": panels,
            "houses": [
                {
                    "house": self.house_label(p),
                    "route": routes.pollster(p),
                    "shape": svg.legend_shape(svg.SHAPES[i % len(svg.SHAPES)], "dv-dot dv-key"),
                }
                for i, p in enumerate(houses)
            ],
        }

    # --- home page ------------------------------------------------------------------------------

    def kf_common(self: "SiteBuilder") -> dict[str, Any]:
        """Key finding: the parties on which every house missed on the same side (ADR-0016)."""
        t, data = self.t, self.data
        table = data.common_miss
        evaluated = table[table["common_verdict"] != "insufficient_data"]
        shared = table[table["common_verdict"].isin(SHARED)]
        meta = t("home.kf_common_meta", min=self.acc_min_houses())
        if evaluated.empty:
            return self._finding(
                "common",
                text=t("home.kf_common_na", min=self.acc_min_houses()),
                tags=["na"],
                meta=meta,
                route=routes.ELECTIONS,
                link=t("home.kf_common_link"),
            )
        if shared.empty:
            return self._finding(
                "common",
                number=t("home.kf_common_number", k=0, n=len(evaluated)),
                number_label=t("home.kf_common_unit"),
                text=t("home.kf_common_none"),
                tags=["ci", "low"],
                meta=meta,
                route=routes.ELECTIONS,
                link=t("home.kf_common_link"),
            )
        order = {e: i for i, e in enumerate(data.election_ids)}
        shared = shared.assign(
            _o=shared["election_id"].map(order), _a=shared["mean_final_e"].abs()
        ).sort_values(["_o", "_a"], ascending=[True, False])
        top = shared.loc[shared["mean_final_e"].abs().idxmax()]
        bars = [
            svg.BarRow(
                label=f"{self.entity_label(r['entity_id'])} · "
                f"{self.election_short(r['election_id'])}",
                swatch=self.entity_colour(r["entity_id"]),
                value=float(r["mean_final_e"]),
                value_text=t.signed(r["mean_final_e"], 1),
                low=_f(r["ci90_low"]),
                high=_f(r["ci90_high"]),
            )
            for _, r in shared.iterrows()
        ]
        kwargs = {
            "title": t("home.kf_common_chart_title"),
            "desc": "; ".join(f"{b.label}: {b.value_text}" for b in bars),
            "under_label": f"\u2190 {t('grid.side_below')}",
            "over_label": f"{t('grid.side_above')} \u2192",
            "axis_label": t("final.axis"),
        }
        chart = svg.responsive(
            svg.diverging_bars(bars, css_id="kf-common", width=560, label_width=200, **kwargs),
            svg.diverging_bars(
                bars, css_id="kf-common-n", width=svg.NARROW_WIDTH, label_width=150, **kwargs
            ),
        )
        text = t(
            "home.kf_common_text",
            election=self.election_label(top["election_id"]),
            what=self.common_text(top),
        )
        return self._finding(
            "common",
            number=t("home.kf_common_number", k=len(shared), n=len(evaluated)),
            number_label=t("home.kf_common_unit"),
            text=text,
            meta=meta,
            tags=["ci", "low"],
            chart=chart,
            route=routes.election(top["election_id"]),
            link=t("home.kf_common_link"),
            wide=True,
            shared=len(shared),
        )

    def verdict_units(self: "SiteBuilder") -> Markup | None:
        t, data = self.t, self.data
        groups = []
        for election_id in data.election_ids:
            table = data.verdicts[data.verdicts["election_id"] == election_id]
            if table.empty:
                continue
            entities = [
                e for e in data.entity_order(election_id) if e in set(table["entity_id"])
            ] + sorted(set(table["entity_id"]) - set(data.entity_order(election_id)))
            rows = []
            for pid in data.pollster_ids:
                sub = table[table["pollster_id"] == pid]
                if sub.empty:
                    continue
                house = self.house_label(pid)
                by_entity = {r["entity_id"]: r for _, r in sub.iterrows()}
                cells = []
                for entity in entities:
                    label = f"{house} · {self.entity_label(entity)}"
                    row = by_entity.get(entity)
                    if row is None:
                        cells.append(svg.UnitCell("is-insufficient", f"{label}: {t('common.na')}"))
                        continue
                    verdict = str(row["verdict"])
                    cells.append(
                        svg.UnitCell(
                            VERDICT_CSS.get(verdict, "is-insufficient"),
                            f"{label}: {self.verdict_text(row)}",
                        )
                    )
                rows.append((house, cells))
            if rows:
                groups.append(svg.UnitGroup(self.election_short(election_id), rows))
        if not groups:
            return None
        return svg.unit_grid(
            groups,
            title=t("home.kf_verdicts_chart_title"),
            desc=t("home.kf_verdicts_chart_desc"),
            css_id="kf-verdicts",
        )

    def kf_verdicts(self: "SiteBuilder") -> dict[str, Any]:
        """Key finding: how many house-party verdicts are a constant deviation from the result."""
        t = self.t
        table = self.data.verdicts
        counts = table["verdict"].value_counts()
        n = int(sum(counts.get(v, 0) for v in EVALUATED))
        k = int(sum(counts.get(v, 0) for v in CONSTANT))
        insufficient = int(counts.get("insufficient_data", 0))
        if n == 0:
            return self._finding(
                "verdicts",
                text=t("home.kf_verdicts_none", min=self.acc_min_polls()),
                tags=["na"],
                route=routes.POLLSTERS,
                link=t("home.kf_verdicts_link"),
                k=0,
                n=0,
            )
        tags = ["ci", "low"]
        if table["notice"].map(lambda v: "few_polls" in _parts(v)).any():
            tags.insert(1, "few")
        return self._finding(
            "verdicts",
            number=t("home.kf_verdicts_number", k=k, n=n),
            number_label=t("home.kf_verdicts_unit"),
            text=t(
                "home.kf_verdicts_text",
                k=k,
                n=n,
                close=int(counts.get("close", 0)),
                unclear=int(counts.get("unclear", 0)),
            ),
            meta=t("home.kf_verdicts_meta", i=insufficient, min=self.acc_min_polls()),
            tags=tags,
            chart=self.verdict_units(),
            route=routes.POLLSTERS,
            link=t("home.kf_verdicts_link"),
            k=k,
            n=n,
        )

    def kf_largest_constant(self: "SiteBuilder") -> dict[str, Any]:
        """Key finding: the constant deviation with the largest magnitude, with its polls."""
        t, data = self.t, self.data
        table = data.verdicts[data.verdicts["verdict"].isin(CONSTANT)]
        if table.empty:
            return self._finding(
                "largest",
                text=t("home.kf_largest_none"),
                tags=["na"],
                route=routes.POLLSTERS,
                link=t("home.kf_largest_link"),
            )
        row = table.loc[table["mean_w"].abs().idxmax()]
        election_id, pollster_id, entity_id = (
            row["election_id"],
            row["pollster_id"],
            row["entity_id"],
        )
        polls = data.poll_deviations[
            (data.poll_deviations["election_id"] == election_id)
            & (data.poll_deviations["pollster_id"] == pollster_id)
            & (data.poll_deviations["entity_id"] == entity_id)
            & (data.poll_deviations["status"] == OK)
        ]
        band = self.close_band(election_id, pollster_id, entity_id)
        house = self.house_label(pollster_id)
        points = [
            svg.DeviationPoint(
                days_before=float(p["days_before"]),
                value=float(p["e"]),
                house_index=0,
                side=side(p["e"], OK, band),
                final=bool(p["final_poll"]),
                unverified=data.verified(p["poll_id"]) is False,
                label=f"{house}, {t.date(p['fieldwork_end'])}: {t.signed(p['e'], 1)} "
                f"{t('common.pp')}",
            )
            for _, p in polls.iterrows()
        ]
        chart = None
        if points:
            chart = svg.deviation_over_time(
                points,
                band=band,
                extent=svg.nice_extent([p.value for p in points], minimum=5.0, step=5.0),
                days=int(data.config.campaign_days),
                title=f"{house} · {self.entity_label(entity_id)} · "
                f"{self.election_label(election_id)}",
                desc="; ".join(p.label for p in points),
                zero_label=t("timeline_rf.zero"),
                band_label=t("timeline_rf.band"),
                axis_label=t("timeline_rf.axis"),
                css_id="kf-largest",
            )
        tags = ["ci"]
        if "few_polls" in _parts(row["notice"]):
            tags.append("few")
        return self._finding(
            "largest",
            number=f"{t.signed(row['mean_w'], 1)} {t('common.pp')}",
            number_label=t("home.kf_largest_unit"),
            text=t(
                "home.kf_largest_text",
                house=house,
                what=self.verdict_text(row),
                election=self.election_label(election_id),
            ),
            meta=t(
                "home.kf_largest_meta",
                n=self.polls_count(int(_f(row["n_used"]) or 0)),
                interval=t.interval(row["ci90_low"], row["ci90_high"]),
            ),
            tags=tags,
            chart=chart,
            route=f"{routes.pollster(pollster_id)}#{election_id}",
            link=t("home.kf_largest_link"),
        )

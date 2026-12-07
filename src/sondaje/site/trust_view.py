"""Grade and pooled-bias view models (T-045): ``build/trust/`` and ``build/bayes/``, read as stored.

The tables come from ``sondaje trust`` (METHODOLOGY M-5.1 to M-5.5, T-043; schema in the
:mod:`sondaje.metrics.trust` docstring) and ``sondaje bayes`` (M-4.4, T-040; schema in
:mod:`sondaje.stats.bayes`). Nothing here computes a metric or classifies: the grade, the
certainty, ``provisional``, the percentiles, the points, every status and reason are shown as
stored. The code selects, joins, sorts and counts rows, and formats their values. The display
rules are:

- A grade letter is never shown without "provizorie" (when ``provisional`` is stored true)
  and its stored certainty level; every block that shows one carries ``data-grade`` and
  ``data-share="off"`` (grades are internal: ADR-0007, ADR-0010, owner decision OI-2).
- A house without a grade shows the stored ``grade_status`` (``no_grade_yet``,
  ``insufficient_data``) with its stored reason, never a letter.
- A pooled ``m̄`` cell is coloured only when its stored 90% interval excludes zero (as the
  campaign heatmap, visual-language.md §6); ``few_units`` (one election) draws a dashed
  outline. A row with no estimate (``insufficient_data``, ``not_converged``) shows
  "indisponibil" with its stored reason, never a number.
- ``P(sign)`` is the stored probability of the side of the stored mean (``p_m_positive`` when
  ``m_mean`` > 0, else ``p_m_negative``), as M-5.1b reads it.
"""

from typing import TYPE_CHECKING, Any

import pandas as pd

from sondaje.site import routes
from sondaje.site.result_first import _f, _parts, _present

if TYPE_CHECKING:
    from sondaje.site.pages import SiteBuilder

GRADED = "graded"
NO_GRADE_YET = "no_grade_yet"
ESTIMATED: tuple[str, ...] = ("ok", "few_units")
"""``bias.csv`` statuses that carry an estimate (M-4.4); every other status has none."""
FEW_UNITS = "few_units"
COMPONENTS: tuple[str, ...] = (
    "relative_accuracy",
    "systematic_bias",
    "transparency",
    "behaviour",
    "track_record",
)
"""The M-5.1 components, in the order of the METHODOLOGY table (``sondaje.metrics.trust``)."""
SIGNED_COMPONENTS: frozenset[str] = frozenset({"relative_accuracy"})
"""Components whose raw value has a sign (``ra``, M-2.6); the others are magnitudes."""
VERDICT_COUNTS: tuple[str, ...] = (
    "constant_above",
    "constant_below",
    "close",
    "unclear",
    "insufficient_data",
)
LIST_CODES: frozenset[str] = frozenset({"accuracy_election", "affiliation"})
"""Explanation codes stored once per election or relation, shown as one line listing them."""


def _true(value: Any) -> bool:
    return str(value).strip().lower() == "true"


class TrustViews:
    """Mixin of :class:`~sondaje.site.pages.SiteBuilder` for the grade and the pooled bias."""

    # --- lookups --------------------------------------------------------------------------------

    def trust_setting(self: "SiteBuilder", name: str) -> str:
        return self.data.trust_settings.get(name, "")

    def min_grade_elections(self: "SiteBuilder") -> int:
        return int(float(self.trust_setting("min_elections_for_grade") or 0))

    def weight_values(self: "SiteBuilder") -> dict[str, str]:
        """The stored M-5.1 weights (``settings.csv``), for the methodology page."""
        return {c: self.t.pct(self.trust_setting(f"weight_{c}") or None, 0) for c in COMPONENTS}

    def grade_rule_values(self: "SiteBuilder") -> dict[str, str]:
        """The stored M-5.2 thresholds (``settings.csv``), for the methodology page."""
        t = self.t
        values = {
            k: t.number(self.trust_setting(k) or None, 0)
            for k in (
                "n0",
                "grade_A_min",
                "grade_B_min",
                "grade_C_min",
                "grade_D_min",
                "certainty_medium_from",
                "certainty_high_from",
                "provisional_max_elections",
            )
        }
        values["min"] = str(self.min_grade_elections())
        return values

    def score_row(self: "SiteBuilder", pollster_id: str) -> pd.Series | None:
        table = self.data.trust_scores
        row = table[table["pollster_id"] == pollster_id]
        return None if row.empty else row.iloc[0]

    def component_row(
        self: "SiteBuilder", pollster_id: str, component: str, part: str | None = None
    ) -> pd.Series | None:
        table = self.data.trust_components
        rows = table[(table["pollster_id"] == pollster_id) & (table["component"] == component)]
        if part is None:
            rows = rows[rows["level"] == "component"]
        else:
            rows = rows[(rows["level"] == "part") & (rows["part"].astype(str) == part)]
        return None if rows.empty else rows.iloc[0]

    def component_parts(self: "SiteBuilder", pollster_id: str, component: str) -> pd.DataFrame:
        table = self.data.trust_components
        return table[
            (table["pollster_id"] == pollster_id)
            & (table["component"] == component)
            & (table["level"] == "part")
        ]

    def reason_text(self: "SiteBuilder", reason: Any) -> str:
        """Stored reason codes (``code`` or ``code:detail``, ``;``-separated) in words."""
        t = self.t
        texts = []
        for item in _parts(reason):
            code, _, detail = item.partition(":")
            key = f"reason.{code}"
            if t.has(key):
                text = t(key, min=self.min_grade_elections())
                texts.append(f"{text} ({detail})" if detail else text)
            else:
                texts.append(t("reason.unknown", code=item))
        return "; ".join(texts)

    # --- the grade badge ------------------------------------------------------------------------

    def grade_state(self: "SiteBuilder", pollster_id: str) -> dict[str, Any]:
        """The stored grade of ``scores.csv`` (M-5.2, ADR-0010), with its stored certainty."""
        t = self.t
        row = self.score_row(pollster_id)
        name = self.house_label(pollster_id)
        public = self.config.public
        base = {
            "letter": "",
            # Pre-launch mode only: the "uz intern" tag (ADR-0019 D4); public mode drops it (Q4).
            "internal": "" if public else t("grade.internal"),
            "internal_long": "" if public else t("grade.internal_long"),
            "callout_title": t("grade.public_title") if public else t("grade.internal_title"),
            "callout_body": t("grade.public_long") if public else t("grade.internal_long"),
            "provisional": False,
            "certainty": "",
            "certainty_label": "",
            "n": 0,
            "sensitivity": "",
        }
        if row is None:
            return {
                **base,
                "state": "unrated",
                "label": t("grade.missing"),
                "short": t("grade.missing"),
                "reason": t("grade.missing_reason", name=name),
            }
        certainty = str(row["certainty"]) if _present(row["certainty"]) else ""
        n = int(row["n_elections"])
        base.update(
            certainty=certainty,
            certainty_label=t(f"states.certainty_{certainty}") if certainty else "",
            n=n,
            provisional=_true(row["provisional"]),
            sensitivity=self.sensitivity_text(pollster_id)
            if str(row["grade_status"]) == GRADED
            else "",
        )
        status = str(row["grade_status"])
        if status == GRADED and _present(row["grade"]):
            grade = str(row["grade"])
            suffix = "" if base["provisional"] else "_final"
            return {
                **base,
                "state": "graded",
                "letter": grade,
                "label": t(f"grade.label{suffix}", grade=grade),
                "short": t(f"grade.short{suffix}", grade=grade),
                "reason": t(
                    "grade.reason_graded",
                    score=t.number(row["score"], 2),
                    max=t.number(row["max_score"], 0),
                    n=t.count(n, "common.elections_one", "common.elections_many"),
                ),
            }
        if status == NO_GRADE_YET:
            return {
                **base,
                "state": "unrated",
                "label": t("states.no_grade"),
                "short": t("states.no_grade"),
                "reason": t(
                    "states.no_grade_reason", name=name, n=n, min=self.min_grade_elections()
                ),
            }
        return {
            **base,
            "state": "unrated",
            "label": t("grade.insufficient"),
            "short": t("grade.insufficient"),
            "reason": t("grade.insufficient_reason", reason=self.reason_text(row["reason"])),
        }

    def sensitivity_text(self: "SiteBuilder", pollster_id: str) -> str:
        """Counts of the grades of ``sensitivity.csv`` (variants fixed in the T-043 Log)."""
        t = self.t
        table = self.data.trust_sensitivity
        rows = table[table["pollster_id"] == pollster_id]
        if rows.empty:
            return ""
        counts: dict[str, int] = {}
        for _, row in rows.iterrows():
            key = str(row["grade"]) if _present(row["grade"]) else ""
            counts[key] = counts.get(key, 0) + 1
        items = [
            t("grade.sensitivity_item", grade=k, k=v) if k else t("grade.sensitivity_none", k=v)
            for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        ]
        return t("grade.sensitivity", n=len(rows), items=self.join(items))

    # --- components and explanation ---------------------------------------------------------------

    def raw_text(self: "SiteBuilder", component: str, unit: Any, raw: Any) -> str:
        t = self.t
        if not _present(raw):
            return t("common.na")
        unit = str(unit)
        if unit == "pp":
            value = self.pp(raw) if component in SIGNED_COMPONENTS else t.number(raw, 2)
            return t("component.unit_pp", value=value)
        if unit == "percent_of_items":
            return t("component.unit_percent_of_items", value=t.pct_points(raw, 0))
        if unit in ("percent_of_polls", "rate") and component != "behaviour":
            return t.pct_points(raw, 0)
        if unit in ("penalty", "rate"):
            return t("component.unit_penalty", value=t.number(raw, 2))
        if unit == "elections":
            return t.count(int(float(raw)), "common.elections_one", "common.elections_many")
        return t.number(raw, 2)

    def status_text(self: "SiteBuilder", status: Any, reason: Any) -> str:
        t = self.t
        status = str(status)
        if status == "ok":
            return ""
        key = f"component.status_{status}"
        if not t.has(key):
            return t("reason.unknown", code=status)
        return t(key, reason=self.reason_text(reason), min=self.min_grade_elections())

    def part_items(self: "SiteBuilder", pollster_id: str, component: str) -> list[str]:
        """The parts of one component, in words (the stored part rows)."""
        t = self.t
        parts = self.component_parts(pollster_id, component)
        items = []
        if component == "systematic_bias":
            ok = parts[parts["status"] == "ok"]
            if not ok.empty:
                top = ok.loc[ok["raw_value"].astype(float).idxmax()]
                items.append(
                    t(
                        "component.part_bias",
                        entity=self.entity_label(str(top["part"])),
                        value=t.number(top["raw_value"], 2),
                        n=len(ok),
                    )
                )
            return items
        for _, part in parts.iterrows():
            name = str(part["part"])
            if component == "relative_accuracy":
                label = self.election_short(name)
            elif t.has(f"component.part_{name}"):
                label = t(f"component.part_{name}")
            else:
                label = name
            status = self.status_text(part["status"], part["reason"])
            value = status or self.raw_text(component, part["unit"], part["raw_value"])
            items.append(t("component.part_item", label=label, value=value))
        return items

    def component_table(self: "SiteBuilder", pollster_id: str) -> list[dict[str, Any]]:
        """One row per M-5.1 component: raw value, percentile, weight, points, status."""
        t = self.t
        rows = []
        for component in COMPONENTS:
            row = self.component_row(pollster_id, component)
            if row is None:
                continue
            has_pct = _present(row["percentile"])
            rows.append(
                {
                    "label": t(f"component.{component}"),
                    "method": str(row["method"]),
                    "desc": t(f"component.{component}_desc"),
                    "value": self.raw_text(component, row["unit"], row["raw_value"]),
                    "direction": t(f"component.{row['direction']}"),
                    "percentile": t(
                        "component.percentile_value",
                        pct=t.number(row["percentile"], 0),
                        pool=int(float(row["pool_size"])),
                    )
                    if has_pct
                    else t("common.na"),
                    "weight": t.pct(row["weight"], 0),
                    "points": t.number(row["points"], 1) if _present(row["points"]) else "",
                    "status": self.status_text(row["status"], row["reason"]),
                    "parts": self.part_items(pollster_id, component),
                }
            )
        return rows

    def transparency_value(self: "SiteBuilder", pollster_id: str) -> str:
        """The stored M-5.3 share (component ``transparency``), or "indisponibil" + reason."""
        t = self.t
        row = self.component_row(pollster_id, "transparency")
        if row is None:
            return ""
        if not _present(row["raw_value"]):
            return self.status_text(row["status"], row["reason"]) or t("common.not_available")
        return t.pct_points(row["raw_value"], 0)

    def explanation(self: "SiteBuilder", pollster_id: str) -> list[dict[str, Any]]:
        """``explanations.csv`` of one house in Romanian: one line per stored code, in order.

        Lines whose details are in another stored table (the bias driver, the largest
        single-election miss, the campaign verdicts, the affiliations) are filled from it.
        """
        table = self.data.trust_explanations
        rows = table[table["pollster_id"] == pollster_id]
        lines: list[dict[str, Any]] = []
        seen: set[str] = set()
        for _, row in rows.iterrows():
            kind, code = str(row["kind"]), str(row["code"])
            if code in LIST_CODES and code in seen:
                continue
            seen.add(code)
            text = self._explain(pollster_id, kind, code, row)
            if text:
                lines.append({"kind": kind, "code": code, "text": text})
        return lines

    def _component_words(self: "SiteBuilder", component: Any) -> dict[str, str]:
        component = str(component)
        return {
            "component": self.t(f"component.{component}"),
            "method": self.t(f"component.{component}_method"),
        }

    def _explain(self: "SiteBuilder", pid: str, kind: str, code: str, row: pd.Series) -> str:
        t = self.t
        score = self.score_row(pid)
        if kind == "summary":
            return self._summary(pid, code, score)
        if kind in ("strongest_component", "weakest_component"):
            comp = self.component_row(pid, code)
            if comp is None:
                return ""
            return t(
                f"explain.{kind}",
                **self._component_words(code),
                pct=t.number(comp["percentile"], 0),
                pool=int(float(comp["pool_size"])),
                raw=self.raw_text(code, comp["unit"], comp["raw_value"]),
                weight=t.pct(comp["weight"], 0),
            )
        if kind == "missing_input":
            return t(
                "explain.missing_input",
                **self._component_words(row["component"]),
                reason=self.reason_text(code),
            )
        if code == "not_rated_value":
            comp = self.component_row(pid, str(row["component"]))
            if comp is None:
                return ""
            return t(
                "explain.not_rated_value",
                **self._component_words(row["component"]),
                raw=self.raw_text(str(row["component"]), comp["unit"], comp["raw_value"]),
                min=self.min_grade_elections(),
            )
        if code == "max_score" and score is not None:
            n = int(score["n_elections"])
            n0 = int(float(self.trust_setting("n0") or 0))
            key = (
                "explain.max_score"
                if float(score["max_score"]) < float(self.trust_setting("grade_A_min") or 0)
                else "explain.max_score_open"
            )
            return t(
                key,
                n=t.count(n, "common.elections_one", "common.elections_many"),
                n_value=n,
                n0=n0,
                max=t.number(score["max_score"], 0),
            )
        if code == "provisional":
            max_n = self.trust_setting("provisional_max_elections")
            scores = self.data.trust_scores
            if scores["n_elections"].astype(float).max() <= float(max_n or 0):
                return t("explain.provisional", max_n=max_n)
            # T-070: a house above max_n stays provisional while the weights are unvalidated.
            n = int(score["n_elections"]) if score is not None else 0
            return t(
                "explain.provisional_unvalidated",
                n=t.count(n, "common.elections_one", "common.elections_many"),
            )
        if code == "few_houses" and score is not None:
            return t("explain.few_houses", pool=int(float(score["pool_size"])))
        if code == "unverified_polls":
            return t("explain.unverified_polls", n=int(float(row["value"])))
        if code == "penalty_not_in_basis":
            check = str(row["value"])
            return t(
                "explain.penalty_not_in_basis",
                check=t(f"component.part_{check}") if t.has(f"component.part_{check}") else check,
            )
        if code == "accuracy_election":
            return self._accuracy_line(pid)
        if code == "bias_driver":
            return self._bias_driver_line(pid)
        if code == "largest_election_miss":
            return self._largest_miss_line(pid)
        if code == "campaign_verdicts":
            return self._verdicts_line(pid)
        if code in ("convergence_flag", "herding_flag"):
            kind_name = code.removesuffix("_flag")
            part = self.component_row(pid, "behaviour", kind_name)
            scored = (
                t("explain.flag_scored")
                if part is not None and str(part["status"]) == "ok"
                else t(
                    "explain.flag_not_scored",
                    reason=self.reason_text(part["reason"]) if part is not None else "",
                )
            )
            return t(
                f"explain.{code}", election=self.election_label(str(row["value"])), scored=scored
            )
        if code == "party_commissioned":
            part = self.component_row(pid, "behaviour", "party_commissioned")
            share = t.pct(part["raw_value"], 0) if part is not None else t("common.na")
            return t("explain.party_commissioned", n=int(float(row["value"])), share=share)
        if code == "affiliation":
            return self._affiliation_lines(pid)
        key = f"explain.{code}"
        return t(key) if t.has(key) else ""

    def _summary(self: "SiteBuilder", pid: str, code: str, score: pd.Series | None) -> str:
        t = self.t
        if score is None:
            return ""
        n = int(score["n_elections"])
        elections = t.count(n, "common.elections_one", "common.elections_many")
        certainty = (
            t(f"states.certainty_{score['certainty']}") if _present(score["certainty"]) else ""
        )
        if code == GRADED:
            key = "explain.graded" if _true(score["provisional"]) else "explain.graded_final"
            return t(
                key,
                grade=score["grade"],
                score=t.number(score["score"], 2),
                max=t.number(score["max_score"], 0),
                n=elections,
                certainty=certainty,
                pool=int(float(score["pool_size"])),
            )
        if code == NO_GRADE_YET:
            return t(
                "explain.no_grade_yet",
                name=self.house_label(pid),
                n=elections,
                min=self.min_grade_elections(),
                certainty=certainty,
            )
        missing = [
            t(f"component.{c}")
            for c in COMPONENTS
            if (r := self.component_row(pid, c)) is not None and str(r["status"]) != "ok"
        ]
        return t("explain.insufficient_data", what=self.join(missing))

    def _accuracy_line(self: "SiteBuilder", pid: str) -> str:
        t = self.t
        parts = self.component_parts(pid, "relative_accuracy")
        items = [
            t(
                "explain.accuracy_item",
                election=self.election_short(str(p["part"])),
                value=self.pp(p["raw_value"]),
            )
            for _, p in parts.iterrows()
            if _present(p["raw_value"])
        ]
        return t("explain.accuracy_election", items=self.join(items)) if items else ""

    def bias_driver(self: "SiteBuilder", pid: str) -> pd.Series | None:
        """The ``bias.csv`` row of the entity behind the stored M-5.1b raw value (its max part)."""
        parts = self.component_parts(pid, "systematic_bias")
        parts = parts[parts["raw_value"].notna()]
        if parts.empty:
            return None
        lean = str(parts.loc[parts["raw_value"].astype(float).idxmax(), "part"])
        bias = self.data.bias
        row = bias[(bias["pollster_id"] == pid) & (bias["lean_id"] == lean)]
        return None if row.empty else row.iloc[0]

    def side_probability(
        self: "SiteBuilder", row: pd.Series, prefix: str = "p_m_"
    ) -> tuple[str, float | None]:
        """(side key, stored probability of the side of the stored mean)."""
        mean = _f(row["m_mean"] if prefix == "p_m_" else row["b_mean"])
        if mean is None:
            return "", None
        if mean > 0:
            return "above", _f(row[f"{prefix}positive"])
        return "below", _f(row[f"{prefix}negative"])

    def _bias_driver_line(self: "SiteBuilder", pid: str) -> str:
        t = self.t
        row = self.bias_driver(pid)
        if row is None or _f(row["m_mean"]) is None:
            return ""
        side, p = self.side_probability(row)
        b = (
            t("explain.b_value", value=self.pp(row["b_mean"], 1))
            if _f(row["b_mean"]) is not None
            else t("explain.b_none", reason=self.reason_text(row["b_status"]))
        )
        return t(
            "explain.bias_driver",
            entity=self.lean_label(str(row["lean_id"]), str(row["entities"])),
            n=t.count(int(row["n_units"]), "common.elections_one", "common.elections_many"),
            m=self.pp(row["m_mean"], 1),
            interval=t.interval(row["m_ci90_low"], row["m_ci90_high"]),
            side=t(f"pooled.side_{side}"),
            p=t.number(p, 2),
            b=b,
        )

    def _largest_miss_line(self: "SiteBuilder", pid: str) -> str:
        t = self.t
        table = self.data.house_election_error
        rows = table[(table["pollster_id"] == pid) & table["m_mean"].notna()]
        if rows.empty:
            return ""
        row = rows.loc[rows["m_mean"].abs().idxmax()]
        return t(
            "explain.largest_election_miss",
            entity=self.entity_label(str(row["entity_id"])),
            election=self.election_short(str(row["election_id"])),
            m=self.pp(row["m_mean"], 1),
            interval=t.interval(row["m_ci90_low"], row["m_ci90_high"]),
            e=self.pp(row["e"], 1),
            gamma=self.pp(row["gamma_mean"], 1),
        )

    def _verdicts_line(self: "SiteBuilder", pid: str) -> str:
        verdicts = self.data.verdicts
        counts = verdicts.loc[verdicts["pollster_id"] == pid, "verdict"].value_counts()
        if counts.empty:
            return ""
        return self.t(
            "explain.campaign_verdicts", **{k: int(counts.get(k, 0)) for k in VERDICT_COUNTS}
        )

    def _affiliation_lines(self: "SiteBuilder", pid: str) -> str:
        t = self.t
        table = self.data.affiliations
        if table.empty:
            return ""
        rows = table[table["pollster_id"] == pid]
        items = []
        for _, row in rows.iterrows():
            relation = str(row["relation"])
            items.append(
                t(
                    "explain.affiliation_item",
                    relation=t(f"explain.relation_{relation}")
                    if t.has(f"explain.relation_{relation}")
                    else relation,
                    counterpart=row["counterpart_name"],
                    since=t("explain.affiliation_since", start=t.date(row["period_start"]))
                    if row["period_start"]
                    else "",
                )
            )
        return t("explain.affiliation", items="; ".join(items)) if items else ""

    def grade_block(self: "SiteBuilder", pollster_id: str) -> dict[str, Any]:
        """The card's "provisional grade" section: badge, explanation, components."""
        return {
            "grade": self.grade_state(pollster_id),
            "lines": self.explanation(pollster_id),
            "components": self.component_table(pollster_id),
            "has_score": self.score_row(pollster_id) is not None,
        }

    def grade_overview(self: "SiteBuilder") -> dict[str, Any]:
        """T-045 Decision 1: houses with a grade by stored score, then the others (unranked)."""
        t = self.t
        scores = self.data.trust_scores
        graded = scores[(scores["grade_status"] == GRADED) & scores["score"].notna()]
        graded = graded.sort_values(["score", "pollster_id"], ascending=[False, True])
        others = scores[~scores.index.isin(graded.index)].sort_values("pollster_id")
        rows = []
        for place, (_, row) in enumerate(graded.iterrows(), start=1):
            rows.append(self._overview_row(row, str(place)))
        for _, row in others.iterrows():
            rows.append(self._overview_row(row, t("leaderboard.not_ranked")))
        pool = int(float(graded["pool_size"].iloc[0])) if not graded.empty else 0
        return {"rows": rows, "pool": pool, "has_grades": not graded.empty}

    def _overview_row(self: "SiteBuilder", row: pd.Series, place: str) -> dict[str, Any]:
        t = self.t
        pid = str(row["pollster_id"])
        return {
            "place": place,
            "house": self.house_label(pid),
            "route": routes.pollster(pid),
            "grade": self.grade_state(pid),
            "score": t(
                "leaderboard.score_value",
                score=t.number(row["score"], 2),
                max=t.number(row["max_score"], 0),
            )
            if _present(row["score"])
            else t("common.na"),
            "n": int(row["n_elections"]),
            "components": self.component_table(pid),
        }

    # --- the pooled bias (M-4.4) ----------------------------------------------------------------

    def lean_label(self: "SiteBuilder", lean_id: str, entities: str = "") -> str:
        """The entity of a ``bias.csv`` row, with the candidates it pools (M-4.5)."""
        label = self.entity_label(lean_id)
        others = [e for e in _parts(entities) if e != lean_id]
        if not others:
            return label
        return self.t(
            "pooled.via", label=label, entities=", ".join(self.entity_label(e) for e in others)
        )

    def bias_converged(self: "SiteBuilder") -> bool:
        return _true(self.data.bayes_diagnostics.get("converged", "False"))

    def bias_cell(self: "SiteBuilder", row: pd.Series | None, house: str = "") -> dict[str, Any]:
        t = self.t
        empty = {"small": "", "extra": "", "extra_long": "", "href": "", "p": "", "b": ""}
        if row is None:
            return {
                **empty,
                "css": "is-insufficient",
                "value": t("common.na"),
                "title": t("pooled.cell_none"),
            }
        # Every bias.csv row has its pooled single-finding page (sharing.md §4.1, T-052).
        empty["href"] = routes.finding(
            str(row["pollster_id"]), str(row["lean_id"]), routes.SCOPE_ALL, "final"
        )
        status = str(row["status"])
        if status not in ESTIMATED or _f(row["m_mean"]) is None:
            reason = self.reason_text(row["reason"]) or self.reason_text(status)
            return {
                **empty,
                "css": "is-insufficient",
                "value": t("common.not_available_short"),
                "small": reason,
                "title": reason,
            }
        clear = self.ci_clear(row["m_ci90_low"], row["m_ci90_high"])
        m = float(row["m_mean"])
        css = self.heat_class(m) if clear else "is-ns"
        if status == FEW_UNITS:
            css += " is-low"
        text = self.pp(m, 1)
        side, p = self.side_probability(row)
        b = (
            t("pooled.cell_b", value=self.pp(row["b_mean"], 1))
            if _f(row["b_mean"]) is not None
            else t("pooled.cell_b_na")
        )
        interval = t.interval(row["m_ci90_low"], row["m_ci90_high"])
        return {
            **empty,
            "css": css,
            "value": text if clear else f"\u2248 {text}",
            "small": interval,
            "p": t("pooled.cell_p", side=t(f"pooled.side_{side}"), p=t.number(p, 2)),
            "b": b,
            "title": t(
                "pooled.cell_title",
                house=house,
                entity=self.lean_label(str(row["lean_id"]), str(row["entities"])),
                value=text,
                interval=interval,
                b=b,
            ),
            "clear": clear,
            "few": status == FEW_UNITS,
        }

    def pooled_bias_grid(self: "SiteBuilder") -> dict[str, Any]:
        """House x entity grid of the stored ``m_mean`` (``bias.csv``) for the pooled page."""
        t = self.t
        bias = self.data.bias
        counts = bias.groupby("lean_id")["pollster_id"].nunique()
        units = bias.groupby("lean_id")["n_units"].max()
        leans = sorted(
            counts.index, key=lambda e: (-counts[e], -units[e], self.entity_label(str(e)))
        )
        entities = []
        for lean in leans:
            pooled = ";".join(
                sorted(
                    {p for v in bias.loc[bias["lean_id"] == lean, "entities"] for p in _parts(v)}
                )
            )
            others = [e for e in _parts(pooled) if e != lean]
            entities.append(
                {
                    "label": self.entity_label(str(lean)),
                    "swatch": self.entity_colour(str(lean)),
                    "via": ", ".join(self.entity_label(e) for e in others),
                }
            )
        rows = []
        for pid in self.data.pollster_ids:
            sub = bias[bias["pollster_id"] == pid]
            house = self.house_label(pid)
            if sub.empty:
                rows.append(
                    {
                        "house": house,
                        "route": routes.pollster(pid),
                        "cells": None,
                        "reason": t("pooled.no_rows"),
                    }
                )
                continue
            cells = []
            for lean in leans:
                match = sub[sub["lean_id"] == lean]
                cells.append(self.bias_cell(None if match.empty else match.iloc[0], house))
            rows.append({"house": house, "route": routes.pollster(pid), "cells": cells})
        return {"entities": entities, "rows": rows}

    def pooled_bias_summary(self: "SiteBuilder") -> dict[str, Any]:
        """Conclusion of the pooled page: rows whose stored interval excludes zero, the largest."""
        t = self.t
        bias = self.data.bias
        estimated = bias[bias["status"].isin(ESTIMATED) & bias["m_mean"].notna()]
        clear = estimated[
            [
                self.ci_clear(lo, hi)
                for lo, hi in zip(estimated["m_ci90_low"], estimated["m_ci90_high"], strict=True)
            ]
        ]
        few = int((estimated["status"] == FEW_UNITS).sum())
        if estimated.empty:
            text = t("pooled.conclusion_empty")
        elif clear.empty:
            text = t("pooled.conclusion_none", total=len(estimated))
        else:
            top = clear.loc[clear["m_mean"].abs().idxmax()]
            text = t(
                "pooled.conclusion",
                clear=len(clear),
                total=len(estimated),
                house=self.house_label(str(top["pollster_id"])),
                entity=self.lean_label(str(top["lean_id"]), str(top["entities"])),
                value=self.pp(top["m_mean"], 1),
                interval=t.interval(top["m_ci90_low"], top["m_ci90_high"]),
            )
        tags = ["ci", "low"] + (["few"] if few else [])
        meta = t(
            "pooled.meta",
            few=t.count(few, "common.pairs_one", "common.pairs_many"),
            elections=len(self.data.election_ids),
        )
        return {"text": text, "meta": meta, "tags": tags}

    def election_miss_rows(self: "SiteBuilder") -> list[dict[str, Any]]:
        """``election_miss.csv`` (gamma, the miss all houses share), by election and entity."""
        t = self.t
        table = self.data.election_miss
        order = {e: i for i, e in enumerate(self.data.election_ids)}
        table = table.assign(_o=table["election_id"].map(order)).sort_values(["_o", "lean_id"])
        rows = []
        for _, row in table.iterrows():
            estimated = str(row["status"]) in ESTIMATED and _f(row["gamma_mean"]) is not None
            rows.append(
                {
                    "election": self.election_short(str(row["election_id"])),
                    "entity": self.entity_label(str(row["entity_id"])),
                    "gamma": self.pp(row["gamma_mean"], 1)
                    if estimated
                    else t("common.not_available_short"),
                    "interval": t.interval(row["gamma_ci90_low"], row["gamma_ci90_high"])
                    if estimated
                    else self.reason_text(row["reason"]),
                    "houses": int(row["n_houses"]),
                    "note": t("pooled.only_house")
                    if "no_peer_in_election" in _parts(row["notices"])
                    else "",
                }
            )
        return rows

    def house_bias_rows(self: "SiteBuilder", pollster_id: str) -> list[dict[str, Any]]:
        """The card's pooled ``m̄`` table: one row per entity of ``bias.csv``, largest |m̄| first."""
        t = self.t
        bias = self.data.bias
        rows = bias[bias["pollster_id"] == pollster_id]
        rows = rows.assign(_abs=rows["m_mean"].abs()).sort_values(
            ["_abs", "lean_id"], ascending=[False, True], na_position="last"
        )
        out = []
        for _, row in rows.iterrows():
            cell = self.bias_cell(row)
            b_ok = _f(row["b_mean"]) is not None
            out.append(
                {
                    "entity": self.lean_label(str(row["lean_id"]), str(row["entities"])),
                    "swatch": self.entity_colour(str(row["lean_id"])),
                    "n": int(row["n_units"]),
                    "cell": cell,
                    "b": self.pp(row["b_mean"], 1) if b_ok else t("common.not_available_short"),
                    "b_interval": t.interval(row["b_ci90_low"], row["b_ci90_high"])
                    if b_ok
                    else self.reason_text(row["b_status"]),
                    "few": str(row["status"]) == FEW_UNITS,
                }
            )
        return out

"""Herding and convergence view models (T-046): ``build/herding/`` and ``build/convergence/``.

The tables come from ``sondaje herding`` (METHODOLOGY M-3.4, T-041) and ``sondaje convergence``
(M-3.3, T-042). Nothing here computes or classifies: the ratio, its interval, the flag, the
status and the stored reason are shown as stored; the code selects, joins, counts and formats
rows. The display rules are:

- A flag describes a pattern in the polls and never says why (ADR-0003). Next to every
  convergence flag, in the same block, stand the D-7 caveat (with 3 or 4 houses the reference
  market is thin, and one house's convergence moves the others' market) and the note that the
  thresholds ``c1`` and ``c2`` are not validated.
- Every block starts from its limits: the number of elections and of houses that have enough
  polls for the check at all (a house count of 1 at the time of writing).
- A unit without an estimate (``insufficient_data``) shows "date insuficiente" with its stored
  reason, never a value, a zero or an average. A unit that the table does not hold says so too.
- The "others" bucket (T-042 Q-4) stays in the convergence block, with the reason that it does
  not enter the grade; the herding table does not evaluate it, and the block says so.
"""

from collections import Counter
from typing import TYPE_CHECKING, Any

import pandas as pd

from sondaje.site import routes
from sondaje.site.data import OTHERS
from sondaje.site.result_first import _parts, _present

if TYPE_CHECKING:
    from sondaje.site.pages import SiteBuilder

OK = "ok"
FLAG = "flag"
NONE = "none"
NA = "na"
TAG_CLASS: dict[str, str] = {FLAG: "tag--flag", NONE: "", NA: "tag--na"}


def _true(value: Any) -> bool:
    return str(value).strip().lower() == "true"


def _houses(value: Any) -> list[str]:
    return [h for h in str(value).replace(";", ",").split(",") if h and h != "nan"]


class BehaviourViews:
    """Mixin of :class:`~sondaje.site.pages.SiteBuilder` for the herding and convergence flags."""

    # --- lookups --------------------------------------------------------------------------------

    def herding_setting(self: "SiteBuilder", name: str) -> str:
        return self.data.herding_settings.get(name, "")

    def convergence_setting(self: "SiteBuilder", name: str) -> str:
        return self.data.convergence_settings.get(name, "")

    def _unit(
        self: "SiteBuilder", table: pd.DataFrame, election_id: str, pollster_id: str, entity_id: str
    ) -> pd.Series | None:
        rows = table[
            (table["election_id"] == election_id)
            & (table["pollster_id"] == pollster_id)
            & (table["entity_id"] == entity_id)
        ]
        return None if rows.empty else rows.iloc[0]

    def herding_row(
        self: "SiteBuilder", election_id: str, pollster_id: str, entity_id: str
    ) -> pd.Series | None:
        return self._unit(self.data.herding_ratios, election_id, pollster_id, entity_id)

    def convergence_row(
        self: "SiteBuilder", election_id: str, pollster_id: str, entity_id: str
    ) -> pd.Series | None:
        return self._unit(self.data.convergence_flags, election_id, pollster_id, entity_id)

    def evaluable_houses(self: "SiteBuilder", table: pd.DataFrame) -> int:
        """Houses with at least one unit evaluated (``status`` ``ok``) in ``table``."""
        return int(table.loc[table["status"] == OK, "pollster_id"].nunique())

    def behaviour_limits(self: "SiteBuilder", kind: str | None = None) -> str:
        """The limits a block starts from: elections, and the houses the check can evaluate
        (``kind`` is ``convergence`` or ``herding``; without it, both, for the pollster page)."""
        t, data = self.t, self.data
        elections = t.count(len(data.election_ids), "common.elections_one", "common.elections_many")
        conv = self.evaluable_houses(data.convergence_flags)
        herd = self.evaluable_houses(data.herding_ratios)
        if kind is None:
            return t("behaviour.limits", elections=elections, conv=conv, herd=herd)
        return t(
            f"behaviour.limits_{kind}",
            elections=elections,
            houses=conv if kind == "convergence" else herd,
        )

    def ratio_interval(self: "SiteBuilder", low: Any, high: Any) -> str:
        """An interval of a ratio: unsigned, two decimals."""
        t = self.t
        if t.is_missing(low) or t.is_missing(high):
            return t("common.na")
        return t("common.interval", low=t.number(low, 2), high=t.number(high, 2))

    def two_candidates(self: "SiteBuilder", election_id: str) -> bool:
        """A round with two candidates: their deviations are mirror images (M-2.8)."""
        sets = self.data.comparison_sets
        row = sets[sets["election_id"] == election_id]
        return not row.empty and int(float(row.iloc[0]["k_common"])) == 2

    # --- stored reasons in words ----------------------------------------------------------------

    def behaviour_reason(self: "SiteBuilder", reason: Any) -> str:
        """Stored reason codes (``;``-separated) in words; an unknown code is shown as stored."""
        t = self.t
        texts = []
        for code in _parts(reason):
            key = f"behaviour.reason_{code}"
            if t.has(key):
                texts.append(
                    t(
                        key,
                        window=self.days(self.convergence_setting("window_days") or 0),
                        early_min=self.convergence_setting("min_early_polls"),
                        herding_min=self.herding_setting("herding_min_polls"),
                    )
                )
            else:
                texts.append(t("behaviour.reason_unknown", code=code))
        return "; ".join(texts) if texts else t("behaviour.reason_none_stored")

    def reason_summary(self: "SiteBuilder", units: pd.DataFrame) -> str:
        """How many units lack an estimate for each stored reason code, most frequent first."""
        t = self.t
        counts: Counter[str] = Counter()
        for reason in units["reason"]:
            counts.update(set(_parts(reason)) or {""})
        ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return "; ".join(
            t(
                "behaviour.reason_count",
                reason=self.behaviour_reason(code),
                n=n,
            )
            for code, n in ordered
        )

    def reference_houses(self: "SiteBuilder", value: Any) -> str:
        names = [self.house_label(h) for h in _houses(value)]
        return self.join(names) if names else self.t("common.na")

    # --- one block ------------------------------------------------------------------------------

    def _block(self: "SiteBuilder", kind: str, state: str, **values: Any) -> dict[str, Any]:
        t = self.t
        method = "M-3.3" if kind == "convergence" else "M-3.4"
        return {
            "kind": kind,
            "id": f"behaviour-{kind}",
            "state": state,
            "title": t(f"behaviour.{kind}_title"),
            "method": method,
            "method_route": routes.methodology(method),
            "link_label": t(
                "behaviour.link_conv" if kind == "convergence" else "behaviour.link_herd"
            ),
            "tag": t(f"behaviour.tag_{state}"),
            "tag_class": TAG_CLASS[state],
            "limits": self.behaviour_limits(kind),
            "headline": "",
            "facts": [],
            "notes": [],
            **values,
        }

    def convergence_block(
        self: "SiteBuilder", election_id: str, pollster_id: str, entity_id: str
    ) -> dict[str, Any]:
        """The stored M-3.3 flag of one (election, house, entity), with its D-7 caveat."""
        t = self.t
        row = self.convergence_row(election_id, pollster_id, entity_id)
        if row is None:
            return self._block(
                "convergence",
                NA,
                headline=t("behaviour.na_line", reason=self.behaviour_reason("no_row")),
            )
        if str(row["status"]) != OK:
            return self._block(
                "convergence",
                NA,
                headline=t("behaviour.na_line", reason=self.behaviour_reason(row["reason"])),
                notes=self._convergence_scope_notes(election_id, entity_id),
            )
        house = self.house_label(pollster_id)
        entity = self.entity_label(entity_id)
        flagged = _true(row["flag"])
        early = t.signed(row["che_early"], 1)
        interval = t.interval(row["che_early_ci90_low"], row["che_early_ci90_high"], 1)
        final = t.signed(row["he_final_vs_market"], 1)
        window = self.days(self.convergence_setting("window_days") or 0)
        headline = t(
            "behaviour.conv_flag" if flagged else "behaviour.conv_none",
            house=house,
            entity=entity,
            early=early,
            interval=interval,
            final=final,
        )
        facts = [
            (
                t("behaviour.fact_early_polls"),
                t(
                    "behaviour.fact_early_polls_value",
                    n=int(float(row["n_early"])),
                    window=window,
                ),
            ),
            (t("behaviour.fact_early"), f"{early} {t('common.pp')} ({interval})"),
            (
                t("behaviour.fact_final"),
                t(
                    "behaviour.fact_final_value",
                    value=final,
                    days=self.days(row["final_days_before"]),
                )
                if _present(row["final_days_before"])
                else f"{final} {t('common.pp')}",
            ),
            (t("behaviour.fact_ratio"), t.number(row["ratio"], 2)),
            (t("behaviour.fact_p_constant"), t.number(row["p_flag_if_constant"], 3)),
        ]
        refs = [
            self.reference_houses(row["early_ref_houses"]),
            self.reference_houses(row["final_ref_houses"]),
        ]
        notes = [
            t(
                "behaviour.conv_rule",
                c1=t.number(self.convergence_setting("c1") or None, 0),
                c2=t.number(self.convergence_setting("c2") or None, 2),
            ),
            t(
                "behaviour.conv_mirror",
                n=len(_houses(row["early_ref_houses"])),
                early=refs[0],
                final=refs[1],
            ),
            *self._convergence_scope_notes(election_id, entity_id),
        ]
        return self._block(
            "convergence",
            FLAG if flagged else NONE,
            headline=headline,
            facts=facts,
            notes=notes,
        )

    def _convergence_scope_notes(
        self: "SiteBuilder", election_id: str, entity_id: str
    ) -> list[str]:
        t = self.t
        notes = []
        if entity_id == OTHERS:
            notes.append(t("behaviour.conv_others"))
        elif self.two_candidates(election_id):
            notes.append(t("behaviour.conv_two"))
        return notes

    def herding_block(
        self: "SiteBuilder", election_id: str, pollster_id: str, entity_id: str
    ) -> dict[str, Any]:
        """The stored M-3.4 ratio of one (election, house, entity), with its interval and notes."""
        t = self.t
        if entity_id == OTHERS:
            return self._block(
                "herding",
                NA,
                headline=t("behaviour.na_line", reason=self.behaviour_reason("others_herding")),
            )
        row = self.herding_row(election_id, pollster_id, entity_id)
        if row is None:
            return self._block(
                "herding",
                NA,
                headline=t("behaviour.na_line", reason=self.behaviour_reason("no_row")),
            )
        if str(row["status"]) != OK:
            return self._block(
                "herding",
                NA,
                headline=t("behaviour.na_line", reason=self.behaviour_reason(row["reason"])),
            )
        flagged = _true(row["flag"])
        threshold = t.number(self.herding_setting("herding_flag") or None, 2)
        interval = self.ratio_interval(row["ci90_low"], row["ci90_high"])
        headline = t(
            "behaviour.herd_flag" if flagged else "behaviour.herd_none",
            house=self.house_label(pollster_id),
            entity=self.entity_label(entity_id),
            ratio=t.number(row["ratio"], 2),
            threshold=threshold,
            interval=interval,
        )
        facts = [
            (
                t("behaviour.fact_polls_used"),
                t(
                    "behaviour.fact_polls_used_value",
                    used=int(float(row["n_used"])),
                    total=int(float(row["n_polls"])),
                ),
            ),
            (t("behaviour.fact_herd_ratio"), f"{t.number(row['ratio'], 2)} ({interval})"),
            (t("behaviour.fact_p_low"), t.number(row["p_low"], 3)),
        ]
        notes = []
        if flagged:
            notes.append(t("behaviour.herd_flag_note"))
        for code in _parts(row["notice"]):
            key = f"behaviour.notice_{code}"
            if t.has(key):
                notes.append(t(key, min=self.herding_setting("herding_min_polls")))
        sample_size = (
            int(float(row["n_method_sample_size"])) if _present(row["n_method_sample_size"]) else 0
        )
        if sample_size:
            notes.append(t("behaviour.notice_sample_size", n=sample_size))
        return self._block(
            "herding", FLAG if flagged else NONE, headline=headline, facts=facts, notes=notes
        )

    # --- the pollster page ----------------------------------------------------------------------

    def _short_convergence(
        self: "SiteBuilder", row: pd.Series | None, entity_id: str = ""
    ) -> dict[str, str]:
        t = self.t
        if row is None or str(row["status"]) != OK:
            reason = "no_row" if row is None else row["reason"]
            return {
                "state": NA,
                "tag": t("behaviour.tag_na"),
                "text": self.behaviour_reason(reason),
            }
        flagged = _true(row["flag"])
        return {
            "state": FLAG if flagged else NONE,
            "tag": t("behaviour.tag_flag" if flagged else "behaviour.tag_none"),
            "text": t(
                "behaviour.short_conv",
                early=t.signed(row["che_early"], 1),
                final=t.signed(row["he_final_vs_market"], 1),
            ),
        }

    def _short_herding(
        self: "SiteBuilder", row: pd.Series | None, entity_id: str = ""
    ) -> dict[str, str]:
        t = self.t
        if row is None or str(row["status"]) != OK:
            reason = "others_herding" if entity_id == OTHERS else "no_row"
            if row is not None:
                reason = row["reason"]
            return {
                "state": NA,
                "tag": t("behaviour.tag_na"),
                "text": self.behaviour_reason(reason),
            }
        flagged = _true(row["flag"])
        return {
            "state": FLAG if flagged else NONE,
            "tag": t("behaviour.tag_flag" if flagged else "behaviour.tag_none"),
            "text": t(
                "behaviour.short_herd",
                ratio=t.number(row["ratio"], 2),
                interval=self.ratio_interval(row["ci90_low"], row["ci90_high"]),
            ),
        }

    def behaviour_summary(self: "SiteBuilder", pollster_id: str) -> dict[str, int]:
        """Units of one house: evaluated and flagged, for each check (the stat of the card)."""
        data = self.data
        out = {}
        for key, table in (("conv", data.convergence_flags), ("herd", data.herding_ratios)):
            mine = table[table["pollster_id"] == pollster_id]
            ok = mine[mine["status"] == OK]
            out[f"{key}_total"] = len(mine)
            out[f"{key}_ok"] = len(ok)
            out[f"{key}_flags"] = int(ok["flag"].map(_true).sum())
        return out

    def behaviour_section(self: "SiteBuilder", pollster_id: str) -> dict[str, Any]:
        """The "behaviour in the campaign" block of a pollster page: per election, the evaluated
        units with their flags and, for the others, the count and the stored reasons."""
        t, data = self.t, self.data
        elections = []
        for election_id in data.election_ids:
            conv = data.convergence_flags[
                (data.convergence_flags["election_id"] == election_id)
                & (data.convergence_flags["pollster_id"] == pollster_id)
            ]
            herd = data.herding_ratios[
                (data.herding_ratios["election_id"] == election_id)
                & (data.herding_ratios["pollster_id"] == pollster_id)
            ]
            if conv.empty and herd.empty:
                continue
            conv_ok, herd_ok = conv[conv["status"] == OK], herd[herd["status"] == OK]
            order = {e: i for i, e in enumerate(data.entity_order(election_id))}
            entities = sorted(
                set(conv_ok["entity_id"]) | set(herd_ok["entity_id"]),
                key=lambda e: order.get(e, len(order)),
            )
            rows = []
            for entity in entities:
                conv_row = self.convergence_row(election_id, pollster_id, entity)
                herd_row = self.herding_row(election_id, pollster_id, entity)
                rows.append(
                    {
                        "entity": self.entity_label(entity),
                        "swatch": self.entity_colour(entity),
                        "route": routes.finding(pollster_id, entity, election_id, "campaign"),
                        "convergence": self._short_convergence(conv_row, entity),
                        "herding": self._short_herding(herd_row, entity),
                        "others": entity == OTHERS,
                    }
                )
            conv_none = conv[conv["status"] != OK]
            herd_none = herd[herd["status"] != OK]
            insufficient = []
            if len(conv_none):
                insufficient.append(
                    t(
                        "behaviour.insufficient_conv",
                        n=len(conv_none),
                        reasons=self.reason_summary(conv_none),
                    )
                )
            if len(herd_none):
                insufficient.append(
                    t(
                        "behaviour.insufficient_herd",
                        n=len(herd_none),
                        reasons=self.reason_summary(herd_none),
                    )
                )
            elections.append(
                {
                    "election_id": election_id,
                    "label": self.election_label(election_id),
                    "route": routes.election(election_id),
                    "counts": t(
                        "behaviour.counts",
                        conv_ok=len(conv_ok),
                        conv_total=len(conv),
                        conv_flags=int(conv_ok["flag"].map(_true).sum()),
                        herd_ok=len(herd_ok),
                        herd_total=len(herd),
                        herd_flags=int(herd_ok["flag"].map(_true).sum()),
                    ),
                    "rows": rows,
                    "none": t("behaviour.no_evaluable"),
                    "insufficient": insufficient,
                    "others_note": t("behaviour.conv_others")
                    if any(r["others"] and r["convergence"]["state"] != NA for r in rows)
                    else "",
                    "two_note": t("behaviour.conv_two")
                    if len(conv_ok) and self.two_candidates(election_id)
                    else "",
                    "caveat": t("behaviour.conv_mirror_general") if len(conv_ok) else "",
                }
            )
        evaluated = self.behaviour_summary(pollster_id)
        any_conv = evaluated["conv_ok"] > 0
        return {
            "title": t("behaviour.pollster_title"),
            "lead": t("behaviour.pollster_lead"),
            "limits": self.behaviour_limits(),
            "elections": elections,
            "empty": t("behaviour.pollster_empty") if not elections else "",
            "rule": (
                t(
                    "behaviour.conv_rule",
                    c1=t.number(self.convergence_setting("c1") or None, 0),
                    c2=t.number(self.convergence_setting("c2") or None, 2),
                )
                if any_conv
                else ""
            ),
        }

    def behaviour_stat(self: "SiteBuilder", pollster_id: str) -> dict[str, Any]:
        """The "patterns in the campaign" stat of the card: flags among the evaluated units."""
        t = self.t
        s = self.behaviour_summary(pollster_id)
        evaluated = s["conv_ok"] + s["herd_ok"]
        if not evaluated:
            return {"state": NA, "text": t("behaviour.tag_na"), "small": ""}
        return {
            "state": OK,
            "text": t("behaviour.stat_value", flags=s["conv_flags"] + s["herd_flags"], n=evaluated),
            "small": t("behaviour.stat_unit"),
        }

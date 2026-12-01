"""Campaign accuracy against the official result (METHODOLOGY M-3.5, ADR-0016).

The **primary** campaign-long view: every poll of the campaign is compared with the
official result, not with the other houses (M-2.5 and M-3.2 stay as secondary context).
A poll fielded months before the vote measures the opinion of that moment, so the summary
weights recent polls more and the verdict asks for a **consistent direction**.

Four tables, plus the settings (T-034; the schema is in the task file):

- :func:`poll_deviations`, one row per (poll, entity): the signed deviation
  ``e = 100·(s - r)`` (M-2.1) on the comparison basis of M-1.4, its sampling error (M-4.1),
  ``z``, the recency weight ``w = 2^(-days_before / half_life_days)``, and a status; and,
  for the rows that count, the side of the result (``above``, ``below``, ``close``) with the
  band it was measured against (:func:`poll_sides`, T-036).
- :func:`house_summaries`, one row per (election, house, entity): the recency-weighted mean
  deviation and its uncertainty, the direction shares, the final poll and the jump.
- :func:`common_miss`, one row per (election, named entity): the mean deviation of the houses'
  final polls, and whether they all fell on the same side of the result.
- :func:`verdicts`, one row per (election, house, named entity): ``constant_above``,
  ``constant_below``, ``close``, ``unclear`` or ``insufficient_data`` (:func:`verdict`).

Input is the output of :func:`sondaje.prep.prepare`; no M-1 rule is recomputed. The signed
error comes from :func:`sondaje.metrics.errors.signed_error` (M-2.1), the sampling error from
:func:`sondaje.stats.significance.sampling_se` (M-4.1), and the ballot regimes from
:func:`sondaje.metrics.market.ballot_regimes` (M-3.1). Nothing is imputed: a value that
cannot be computed stays empty and the row carries a ``reason``.

Wording is neutral (ADR-0003): a verdict describes where the polls fell relative to the
result; it says nothing about a motive.
"""

import argparse
import io
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from sondaje.config import MethodologyConfig
from sondaje.metrics.errors import signed_error
from sondaje.metrics.market import FINAL_BALLOT, MarketConfig, ballot_regimes
from sondaje.prep import (
    N_SAMPLE,
    NOT_HEADLINE,
    OTHERS,
    Prepared,
    PrepError,
    prepare,
)
from sondaje.stats.significance import sampling_se

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

# --- Status, verdict and reason codes -------------------------------------------------------

STATUS_OK = "ok"
STATUS_EXCLUDED = "excluded"
STATUS_INSUFFICIENT = "insufficient_data"

CONSTANT_ABOVE = "constant_above"
CONSTANT_BELOW = "constant_below"
CLOSE = "close"
UNCLEAR = "unclear"
INSUFFICIENT = STATUS_INSUFFICIENT
VERDICTS: tuple[str, ...] = (CONSTANT_ABOVE, CONSTANT_BELOW, CLOSE, UNCLEAR, INSUFFICIENT)
"""House verdict categories (ADR-0016 point 3)."""

ALL_ABOVE = "all_above"
ALL_BELOW = "all_below"
MIXED = "mixed"
COMMON_VERDICTS: tuple[str, ...] = (ALL_ABOVE, ALL_BELOW, CLOSE, MIXED, UNCLEAR, INSUFFICIENT)
"""Common-miss categories."""

# Per poll row: excluded by a rule.
OUTSIDE_CAMPAIGN = "outside_campaign_window"
DIFFERENT_BALLOT = "different_ballot"
EXCLUDED_REASONS: tuple[str, ...] = (NOT_HEADLINE, OUTSIDE_CAMPAIGN, DIFFERENT_BALLOT)
# Per poll row: insufficient data.
ENTITY_NOT_NAMED = "entity_not_named"
NO_SAMPLE_SIZE = "no_sample_size"
RESULT_SHARE_0_OR_1 = "result_share_0_or_1"
# Per unit.
BELOW_MIN_POLLS = "below_min_polls"
NO_FINAL_POLL = "no_final_poll"
FINAL_POLL_NOT_USED = "final_poll_not_used"
BELOW_MIN_HOUSES = "below_min_houses"
# Verdict reasons.
INTERVAL_INSIDE_BAND = "interval_inside_band"
INTERVAL_ABOVE_ZERO = "interval_above_zero"
INTERVAL_BELOW_ZERO = "interval_below_zero"
FINAL_POLL_ABOVE = "final_poll_above"
FINAL_POLL_BELOW = "final_poll_below"
CONSISTENT_ABOVE = "consistent_above"
CONSISTENT_BELOW = "consistent_below"
INTERVAL_INCLUDES_ZERO = "interval_includes_zero"
INTERVAL_CROSSES_BAND = "interval_crosses_band"
FINAL_POLL_OTHER_SIDE = "final_poll_other_side"
MIXED_DIRECTIONS = "mixed_directions"
ALL_HOUSES_ABOVE = "all_houses_above"
ALL_HOUSES_BELOW = "all_houses_below"
HOUSES_ON_BOTH_SIDES = "houses_on_both_sides"
# Notices.
FEW_POLLS = "few_polls"
NO_EARLIER_POLLS = "no_earlier_polls"
TWO_CANDIDATE_MIRROR = "two_candidate_mirror"
N_METHOD_SAMPLE_SIZE = "n_method_sample_size"
MIXED_SCOPES = "mixed_target_scopes"

# Per poll row: the side of the result (T-036).
SIDE_ABOVE = "above"
SIDE_BELOW = "below"
SIDE_CLOSE = CLOSE
SIDES: tuple[str, ...] = (SIDE_ABOVE, SIDE_BELOW, SIDE_CLOSE)
"""Values of ``poll_deviations.side`` (empty when the row is not classified)."""
BAND_UNIT = "unit"
BAND_COMMON = "common_miss"
"""Values of ``poll_deviations.band_source``: the band of the house's unit, else the band of
the common miss of the same election and entity."""

REGIME_CHOICES: tuple[str, ...] = (FINAL_BALLOT, "all")
"""Values of :attr:`CampaignAccuracyConfig.regimes`."""

EDGE_TOLERANCE = 1e-9
"""Tolerance (pp) of the band edges: an interval end on the edge is inside the band."""

# --- Columns --------------------------------------------------------------------------------

POLL_COLUMNS: tuple[str, ...] = (
    "election_id",
    "pollster_id",
    "poll_id",
    "unit_id",
    "entity_id",
    "is_others",
    "fieldwork_end",
    "published_date",
    "days_before",
    "target_scope",
    "regime",
    "final_poll",
    "s",
    "r",
    "e",
    "n",
    "n_method",
    "se",
    "z",
    "weight",
    "status",
    "reason",
    "side",
    "band",
    "band_source",
)
"""Columns of ``build/campaign_accuracy/poll_deviations.csv``."""

SUMMARY_COLUMNS: tuple[str, ...] = (
    "election_id",
    "pollster_id",
    "unit_id",
    "entity_id",
    "is_others",
    "target_scopes",
    "n_polls",
    "n_used",
    "n_above",
    "n_below",
    "first_days_before",
    "last_days_before",
    "final_poll_id",
    "final_days_before",
    "final_e",
    "final_se",
    "n_eff",
    "mean_e",
    "mean_w",
    "se_sampling",
    "se_spread",
    "se",
    "ci90_low",
    "ci90_high",
    "share_above_w",
    "share_below_w",
    "n_earlier",
    "trend_before",
    "trend_before_se",
    "jump",
    "jump_se",
    "r_mean",
    "band",
    "status",
    "reason",
    "notice",
)
"""Columns of ``build/campaign_accuracy/house_summary.csv``."""

_ESTIMATE_COLUMNS: tuple[str, ...] = (
    "n_eff",
    "mean_e",
    "mean_w",
    "se_sampling",
    "se_spread",
    "se",
    "ci90_low",
    "ci90_high",
    "share_above_w",
    "share_below_w",
    "trend_before",
    "trend_before_se",
    "jump",
    "jump_se",
    "r_mean",
    "band",
)

COMMON_COLUMNS: tuple[str, ...] = (
    "election_id",
    "entity_id",
    "n_houses_final",
    "n_houses",
    "houses",
    "n_above",
    "n_below",
    "mean_final_e",
    "se",
    "ci90_low",
    "ci90_high",
    "min_final_e",
    "max_final_e",
    "r_mean",
    "band",
    "common_verdict",
    "shared_miss",
    "status",
    "reason",
    "notice",
)
"""Columns of ``build/campaign_accuracy/common_miss.csv``."""

VERDICT_COLUMNS: tuple[str, ...] = (
    "election_id",
    "pollster_id",
    "unit_id",
    "entity_id",
    "verdict",
    "reason",
    "notice",
    "n_used",
    "mean_w",
    "ci90_low",
    "ci90_high",
    "band",
    "share_above_w",
    "share_below_w",
    "final_e",
    "common_verdict",
)
"""Columns of ``build/campaign_accuracy/verdicts.csv``."""

SETTINGS_COLUMNS: tuple[str, ...] = ("parameter", "value", "section", "note")
"""Columns of ``build/campaign_accuracy/settings.csv``."""

OUTPUT_FILES: tuple[str, ...] = (
    "poll_deviations.csv",
    "house_summary.csv",
    "common_miss.csv",
    "verdicts.csv",
    "settings.csv",
)

NOTE = (
    "Every poll is compared with the official result (domestic for polls of residents, total "
    "where the poll includes the diaspora). A verdict describes where a house's polls fell "
    "relative to the result over the campaign, recent polls weighing more; it says nothing "
    "about a motive. A poll months before the vote measures the opinion of that moment, so "
    "one early deviation is not by itself an error. With few polls per house most units are "
    "insufficient_data, and the common miss rests on 3 to 4 houses."
)


@dataclass(frozen=True)
class CampaignAccuracyConfig:
    """The tunable parameters of METHODOLOGY M-3.5 (T-034 decisions D-1 … D-8).

    ``campaign_days`` (M-3.2), ``window_days`` (M-1.3, through the final poll) and ``deff``
    (M-4.1) are read from the :class:`~sondaje.config.MethodologyConfig` of the prepared
    bundle; ``regime_min_dropped`` (M-3.1) from :class:`~sondaje.metrics.market.MarketConfig`.
    """

    half_life_days: float = 28.0
    """D-1: a poll this many days older weighs half as much."""
    min_polls: int = 3
    """D-4: used polls needed for an evaluated unit (``accuracy_min_polls`` in M-3.5)."""
    consistency_min: float = 0.75
    """D-2: weighted share of the polls on one side needed for ``constant_*``."""
    interval_z: float = 1.645
    """Normal quantile of the reported interval and of the band (90%, as in M-3.2, M-4.4)."""
    close_ref_n: float = 1000.0
    """D-3: sample size of the reference poll whose margin of error is the "close" band."""
    close_band_min_pp: float = 1.0
    """D-3: smallest half-width of the "close" band, in pp (rounding of published shares)."""
    common_min_houses: int = 3
    """D-6: houses needed for the common miss."""
    regimes: str = FINAL_BALLOT
    """D-8: ballot regimes (M-3.1) that enter the summary (``accuracy_regimes`` in M-3.5):
    ``final_ballot`` or ``all``."""

    def __post_init__(self) -> None:
        if self.half_life_days <= 0:
            raise ValueError("half_life_days must be > 0")
        if self.min_polls < 1:
            raise ValueError("min_polls must be >= 1")
        if not 0.5 < self.consistency_min <= 1:
            raise ValueError("consistency_min must be in (0.5, 1]")
        if self.interval_z <= 0:
            raise ValueError("interval_z must be > 0")
        if self.close_ref_n <= 0:
            raise ValueError("close_ref_n must be > 0")
        if self.close_band_min_pp < 0:
            raise ValueError("close_band_min_pp must be >= 0")
        if self.common_min_houses < 1:
            raise ValueError("common_min_houses must be >= 1")
        if self.regimes not in REGIME_CHOICES:
            raise ValueError(f"regimes must be one of {REGIME_CHOICES}")


@dataclass(frozen=True)
class CampaignAccuracy:
    """The output of :func:`analyze`: the five tables of ``build/campaign_accuracy/``."""

    polls: pd.DataFrame
    summary: pd.DataFrame
    common: pd.DataFrame
    verdicts: pd.DataFrame
    settings: pd.DataFrame
    config: CampaignAccuracyConfig


# --- Formulas -------------------------------------------------------------------------------


def recency_weight(days_before: float, half_life_days: float) -> float:
    """``w = 2^(-days_before / half_life_days)`` (METHODOLOGY M-3.5, T-034 D-1).

    ``NaN`` when ``days_before`` is unknown.
    """
    if days_before is None or pd.isna(days_before):
        return math.nan
    return float(2.0 ** (-float(days_before) / half_life_days))


def close_band(r: float, deff: float, config: CampaignAccuracyConfig) -> float:
    """Half-width of the "close" band in pp (METHODOLOGY M-3.5, T-034 D-3).

    ``max(close_band_min_pp, z · 100 · sqrt(r(1-r) · deff / close_ref_n))``: the margin of
    error of one reference poll of ``close_ref_n`` respondents at the result share ``r``.
    """
    margin = config.interval_z * 100.0 * math.sqrt(r * (1.0 - r) * deff / config.close_ref_n)
    return max(config.close_band_min_pp, margin)


@dataclass(frozen=True)
class WeightedMean:
    """The recency-weighted mean deviation of M-3.5 and its uncertainty (all in pp)."""

    mean_w: float
    se_sampling: float
    se_spread: float
    se: float
    n_eff: float


def weighted_mean(e: np.ndarray, se: np.ndarray, w: np.ndarray) -> WeightedMean:
    """``mean_w = Σwe/Σw`` with ``se = max(se_sampling, se_spread)`` (METHODOLOGY M-3.5).

    ``se_sampling = sqrt(Σ w² SE²) / Σw`` (each poll's M-4.1 sampling error);
    ``se_spread = sqrt(m/(m-1) · Σ w² (e - mean_w)²) / Σw`` for ``m ≥ 2`` polls (``NaN``
    for one poll), which with equal weights is the standard deviation over ``√m``;
    ``n_eff = (Σw)² / Σw²``.
    """
    e, se, w = (np.asarray(x, dtype=float) for x in (e, se, w))
    m = len(e)
    if m == 0:
        raise ValueError("no polls")
    total = w.sum()
    mean_w = float((w * e).sum() / total)
    se_sampling = float(math.sqrt(float((w**2 * se**2).sum())) / total)
    se_spread = math.nan
    if m >= 2:
        se_spread = float(math.sqrt(m / (m - 1) * float((w**2 * (e - mean_w) ** 2).sum())) / total)
    combined = se_sampling if math.isnan(se_spread) else max(se_sampling, se_spread)
    return WeightedMean(mean_w, se_sampling, se_spread, combined, float(total**2 / (w**2).sum()))


def verdict(
    ci_low: float,
    ci_high: float,
    band: float,
    final_e: float,
    share_above_w: float,
    share_below_w: float,
    config: CampaignAccuracyConfig,
) -> tuple[str, list[str]]:
    """The M-3.5 verdict of an evaluated unit, with the conditions that decided it.

    First match wins (METHODOLOGY M-3.5, T-034 D-2, D-3):

    1. ``close``: the interval lies inside ``[-band, +band]`` (edges included).
    2. ``constant_above``: ``ci_low > 0``, ``final_e > 0`` and
       ``share_above_w >= consistency_min``; ``constant_below`` is the mirror image.
    3. ``unclear``: otherwise; the reasons list the conditions not met.
    """
    if ci_low >= -band - EDGE_TOLERANCE and ci_high <= band + EDGE_TOLERANCE:
        return CLOSE, [INTERVAL_INSIDE_BAND]
    if ci_low > 0 and final_e > 0 and share_above_w >= config.consistency_min:
        return CONSTANT_ABOVE, [INTERVAL_ABOVE_ZERO, FINAL_POLL_ABOVE, CONSISTENT_ABOVE]
    if ci_high < 0 and final_e < 0 and share_below_w >= config.consistency_min:
        return CONSTANT_BELOW, [INTERVAL_BELOW_ZERO, FINAL_POLL_BELOW, CONSISTENT_BELOW]
    reasons = []
    if ci_low < band and ci_high > -band:
        reasons.append(INTERVAL_CROSSES_BAND)
    if ci_low <= 0 <= ci_high:
        reasons.append(INTERVAL_INCLUDES_ZERO)
    side = (ci_low + ci_high) / 2.0
    if side * final_e <= 0:
        reasons.append(FINAL_POLL_OTHER_SIDE)
    share = share_above_w if side > 0 else share_below_w if side < 0 else 0.0
    if share < config.consistency_min:
        reasons.append(MIXED_DIRECTIONS)
    return UNCLEAR, reasons


def poll_side(e: float, band: float) -> str:
    """The side of the result one poll's deviation falls on (METHODOLOGY M-3.5, T-036).

    ``close`` when ``|e| <= band`` (edges included, as the "close" rule of the verdict),
    otherwise ``above`` or ``below`` by the sign of ``e``. Empty when ``e`` or ``band`` is
    missing: a value without a band is never "close".
    """
    if e is None or band is None or pd.isna(e) or pd.isna(band):
        return ""
    if abs(float(e)) <= float(band) + EDGE_TOLERANCE:
        return SIDE_CLOSE
    return SIDE_ABOVE if e > 0 else SIDE_BELOW


def common_verdict(
    ci_low: float, ci_high: float, band: float, n_above: int, n_below: int, n_houses: int
) -> tuple[str, list[str]]:
    """The M-3.5 common-miss category of an evaluated (election, entity).

    First match wins: ``close`` (the interval inside the band); ``all_above`` /
    ``all_below`` (every house on that side and the interval excludes 0); ``mixed`` (houses
    on both sides); ``unclear``.
    """
    if ci_low >= -band - EDGE_TOLERANCE and ci_high <= band + EDGE_TOLERANCE:
        return CLOSE, [INTERVAL_INSIDE_BAND]
    if n_above == n_houses and ci_low > 0:
        return ALL_ABOVE, [ALL_HOUSES_ABOVE, INTERVAL_ABOVE_ZERO]
    if n_below == n_houses and ci_high < 0:
        return ALL_BELOW, [ALL_HOUSES_BELOW, INTERVAL_BELOW_ZERO]
    if n_above > 0 and n_below > 0:
        return MIXED, [HOUSES_ON_BOTH_SIDES]
    return UNCLEAR, [INTERVAL_INCLUDES_ZERO]


# --- Tables ---------------------------------------------------------------------------------


def _codes(*groups: list[str]) -> str:
    seen: list[str] = []
    for group in groups:
        for code in group:
            if code and code not in seen:
                seen.append(code)
    return ";".join(seen)


def _election_entities(rows: pd.DataFrame) -> dict[str, list[str]]:
    """Named entities compared by at least one eligible poll of each election (M-1.2)."""
    eligible = rows[rows["eligible"].astype(bool) & (rows["entity_id"] != OTHERS)]
    return {
        str(election): sorted(group["entity_id"].unique())
        for election, group in eligible.groupby("election_id", sort=True)
    }


def _two_candidate_elections(rows: pd.DataFrame, entities: dict[str, list[str]]) -> set[str]:
    """Elections compared on exactly two candidates and no "others" (M-2.8 mirror images)."""
    eligible = rows[rows["eligible"].astype(bool)]
    with_others = set(eligible.loc[eligible["entity_id"] == OTHERS, "election_id"])
    return {e for e, named in entities.items() if len(named) == 2 and e not in with_others}


def poll_deviations(
    prepared: Prepared,
    config: CampaignAccuracyConfig | None = None,
    market_config: MarketConfig | None = None,
) -> pd.DataFrame:
    """The signed deviation of every poll from the official result (METHODOLOGY M-3.5).

    One row per poll recorded (any status) and per entity of its election (the named entities
    some eligible poll compares, plus the poll's own "others"). ``e = 100·(s - r)`` (M-2.1) on
    the poll's comparison basis (M-1.4, ``r`` from the prepared rows) is given for every
    eligible poll that names the entity; ``se`` (M-4.1) and ``z`` when ``n`` is known;
    ``weight`` is :func:`recency_weight`. ``status`` is ``ok`` for the rows that enter the
    house summary, ``excluded`` (a rule leaves the poll out) or ``insufficient_data``.
    """
    config = config or CampaignAccuracyConfig()
    market_config = market_config or MarketConfig()
    methodology = prepared.config
    rows, polls = prepared.rows, prepared.polls
    regimes = ballot_regimes(prepared.adjustments, market_config)
    entities = _election_entities(rows)
    by_poll = {str(p): g.set_index("entity_id") for p, g in rows.groupby("poll_id", sort=False)}
    result_share = {
        (str(e), str(scope), str(j)): float(r)
        for e, scope, j, r in rows[["election_id", "target_scope", "entity_id", "r"]]
        .drop_duplicates()
        .itertuples(index=False)
    }
    records: list[dict[str, object]] = []
    for poll in polls.itertuples(index=False):
        poll_id, election_id = str(poll.poll_id), str(poll.election_id)
        own = by_poll.get(poll_id)
        named = [] if own is None else [str(j) for j in own.index]
        universe = list(entities.get(election_id, []))
        universe += [j for j in named if j not in universe and j != OTHERS]
        if OTHERS in named:
            universe.append(OTHERS)
        if not universe:
            universe = [""]  # no entity to compare: one row keeps the poll listed
        regime = regimes.get(poll_id, FINAL_BALLOT)
        days = poll.days_before
        reasons = []
        if pd.notna(poll.exclusion_reason):
            reasons = [code for code in str(poll.exclusion_reason).split(";") if code]
        if pd.notna(days) and int(days) > methodology.campaign_days:
            reasons.append(OUTSIDE_CAMPAIGN)
        if config.regimes == FINAL_BALLOT and regime != FINAL_BALLOT:
            reasons.append(DIFFERENT_BALLOT)
        eligible = bool(poll.eligible)
        n = float(poll.n) if pd.notna(poll.n) else math.nan
        for entity in sorted(universe):
            row_reasons = list(reasons)
            s = r = e = se = z = weight = math.nan
            if entity in named:
                assert own is not None
                s, r = float(own.at[entity, "s"]), float(own.at[entity, "r"])
            else:
                r = result_share.get((election_id, str(poll.target_scope), entity), math.nan)
                if own is not None:
                    row_reasons.append(ENTITY_NOT_NAMED)
            if eligible and entity in named:
                e = float(signed_error(pd.Series([s]), pd.Series([r])).iloc[0])
                weight = recency_weight(days, config.half_life_days)
                if math.isnan(n):
                    row_reasons.append(NO_SAMPLE_SIZE)
                elif r <= 0.0 or r >= 1.0:
                    row_reasons.append(RESULT_SHARE_0_OR_1)
                else:
                    se = float(
                        sampling_se(pd.Series([r]), pd.Series([n]), methodology.deff).iloc[0]
                    )
                    z = e / se
            if not row_reasons:
                status = STATUS_OK
            elif any(code in EXCLUDED_REASONS for code in row_reasons):
                status = STATUS_EXCLUDED
            else:
                status = STATUS_INSUFFICIENT
            records.append(
                {
                    "election_id": election_id,
                    "pollster_id": poll.pollster_id,
                    "poll_id": poll_id,
                    "unit_id": poll.unit_id,
                    "entity_id": entity,
                    "is_others": entity == OTHERS,
                    "fieldwork_end": poll.fieldwork_end,
                    "published_date": poll.published_date,
                    "days_before": days,
                    "target_scope": poll.target_scope,
                    "regime": regime,
                    "final_poll": bool(poll.final_poll),
                    "s": s,
                    "r": r,
                    "e": e,
                    "n": n,
                    "n_method": poll.n_method,
                    "se": se,
                    "z": z,
                    "weight": weight,
                    "status": status,
                    "reason": _codes(row_reasons),
                    "side": "",
                    "band": math.nan,
                    "band_source": "",
                }
            )
    frame = pd.DataFrame.from_records(records, columns=list(POLL_COLUMNS))
    frame["days_before"] = frame["days_before"].astype("Int64")
    frame = frame.sort_values(
        ["election_id", "pollster_id", "fieldwork_end", "poll_id", "entity_id"], kind="stable"
    )
    return frame.reset_index(drop=True)


def _unit_record(
    key: tuple[str, str, str],
    unit: pd.DataFrame,
    n_polls: int,
    final_poll_id: str | None,
    two_candidate: bool,
    deff: float,
    config: CampaignAccuracyConfig,
) -> dict[str, object]:
    election_id, house, entity = key
    used = unit[unit["status"] == STATUS_OK]
    record: dict[str, object] = dict.fromkeys(SUMMARY_COLUMNS, math.nan)
    record.update(
        election_id=election_id,
        pollster_id=house,
        unit_id=f"{house}:{election_id}",
        entity_id=entity,
        is_others=entity == OTHERS,
        target_scopes=";".join(sorted(used["target_scope"].astype(str).unique())),
        n_polls=n_polls,
        n_used=len(used),
        n_above=int((used["e"] > 0).sum()),
        n_below=int((used["e"] < 0).sum()),
        first_days_before=used["days_before"].max() if len(used) else pd.NA,
        last_days_before=used["days_before"].min() if len(used) else pd.NA,
        final_poll_id=final_poll_id or "",
        final_days_before=pd.NA,
        n_earlier=pd.NA,
        status=STATUS_INSUFFICIENT,
        reason="",
        notice="",
    )
    final = unit[unit["poll_id"] == final_poll_id] if final_poll_id else unit.iloc[0:0]
    final_ok = len(final) == 1 and final["status"].iloc[0] == STATUS_OK
    if len(final) == 1:
        record["final_days_before"] = final["days_before"].iloc[0]
        record["final_e"] = float(final["e"].iloc[0])
        record["final_se"] = float(final["se"].iloc[0])
    reasons: list[str] = []
    if used.empty and unit["s"].isna().all():
        reasons.append(ENTITY_NOT_NAMED)
    elif len(used) < config.min_polls:
        reasons.append(BELOW_MIN_POLLS)
    if not final_poll_id:
        reasons.append(NO_FINAL_POLL)
    elif not final_ok and ENTITY_NOT_NAMED not in reasons:
        reasons.append(FINAL_POLL_NOT_USED)
    notices: list[str] = []
    if two_candidate and entity != OTHERS:
        notices.append(TWO_CANDIDATE_MIRROR)
    if (used["n_method"] == N_SAMPLE).any():
        notices.append(N_METHOD_SAMPLE_SIZE)
    if used["target_scope"].nunique() > 1:
        notices.append(MIXED_SCOPES)
    if reasons:
        record.update(reason=_codes(reasons), notice=_codes(notices))
        return record

    e = used["e"].to_numpy(dtype=float)
    se = used["se"].to_numpy(dtype=float)
    w = used["weight"].to_numpy(dtype=float)
    stats = weighted_mean(e, se, w)
    r_mean = float(used["r"].mean())
    above, below = e > 0, e < 0
    record.update(
        n_eff=stats.n_eff,
        mean_e=float(e.mean()),
        mean_w=stats.mean_w,
        se_sampling=stats.se_sampling,
        se_spread=stats.se_spread,
        se=stats.se,
        ci90_low=stats.mean_w - config.interval_z * stats.se,
        ci90_high=stats.mean_w + config.interval_z * stats.se,
        share_above_w=float(w[above].sum() / w.sum()),
        share_below_w=float(w[below].sum() / w.sum()),
        r_mean=r_mean,
        band=close_band(r_mean, deff, config),
        status=STATUS_OK,
    )
    earlier = used[used["poll_id"] != final_poll_id]
    record["n_earlier"] = len(earlier)
    if earlier.empty:
        notices.append(NO_EARLIER_POLLS)
    else:
        trend = weighted_mean(
            earlier["e"].to_numpy(dtype=float),
            earlier["se"].to_numpy(dtype=float),
            earlier["weight"].to_numpy(dtype=float),
        )
        final_e, final_se = float(final["e"].iloc[0]), float(final["se"].iloc[0])
        record.update(
            trend_before=trend.mean_w,
            trend_before_se=trend.se_sampling,
            jump=final_e - trend.mean_w,
            jump_se=math.sqrt(final_se**2 + trend.se_sampling**2),
        )
    if len(used) == config.min_polls:
        notices.insert(0, FEW_POLLS)
    record["notice"] = _codes(notices)
    return record


def house_summaries(
    deviations: pd.DataFrame,
    prepared: Prepared,
    config: CampaignAccuracyConfig | None = None,
) -> pd.DataFrame:
    """The M-3.5 summary of every (election, house, entity), from :func:`poll_deviations`.

    One row per house with at least one poll in the election and per entity of
    :func:`poll_deviations` (named entities and "others"). Evaluated units (``status = ok``)
    have at least ``min_polls`` used polls and a used final poll (M-1.3, T-034 D-4); their
    recency-weighted mean and interval come from :func:`weighted_mean`, the band from
    :func:`close_band`, and the jump is ``final_e - trend_before`` (D-5). Other units are
    ``insufficient_data`` with every estimate empty (D-9).
    """
    config = config or CampaignAccuracyConfig()
    polls = prepared.polls
    deff = prepared.config.deff
    entities = _election_entities(prepared.rows)
    two_candidate = _two_candidate_elections(prepared.rows, entities)
    finals = {
        (str(e), str(h)): str(p)
        for e, h, p in polls.loc[
            polls["final_poll"], ["election_id", "pollster_id", "poll_id"]
        ].itertuples(index=False)
    }
    n_polls = polls.groupby(["election_id", "pollster_id"]).size()
    records: list[dict[str, object]] = []
    groups = {
        (str(e), str(h), str(j)): g
        for (e, h, j), g in deviations.groupby(["election_id", "pollster_id", "entity_id"])
    }
    for (election_id, house), count in n_polls.items():
        election_id, house = str(election_id), str(house)
        universe = [*entities.get(election_id, []), OTHERS]
        for entity in universe:
            unit = groups.get((election_id, house, entity), deviations.iloc[0:0])
            records.append(
                _unit_record(
                    (election_id, house, entity),
                    unit,
                    int(count),
                    finals.get((election_id, house)),
                    election_id in two_candidate,
                    deff,
                    config,
                )
            )
    frame = pd.DataFrame.from_records(records, columns=list(SUMMARY_COLUMNS))
    for column in (
        "n_polls",
        "n_used",
        "n_above",
        "n_below",
        "first_days_before",
        "last_days_before",
        "final_days_before",
        "n_earlier",
    ):
        frame[column] = frame[column].astype("Int64")
    for column in (*_ESTIMATE_COLUMNS, "final_e", "final_se"):
        frame[column] = frame[column].astype(float)
    return frame.sort_values(["election_id", "pollster_id", "entity_id"]).reset_index(drop=True)


def common_miss(
    deviations: pd.DataFrame,
    prepared: Prepared,
    config: CampaignAccuracyConfig | None = None,
) -> pd.DataFrame:
    """The miss all houses share, per election and named entity (METHODOLOGY M-3.5, D-6).

    The houses whose final poll (M-1.3) has a used row for the entity, one weight per house:
    ``mean_final_e = (1/H) Σ final_e``, ``se = sqrt(Σ final_se²) / H`` (sampling only). With
    fewer than ``common_min_houses`` houses the row is ``insufficient_data``. "Others" is left
    out: its content differs between houses.
    """
    config = config or CampaignAccuracyConfig()
    polls = prepared.polls
    deff = prepared.config.deff
    entities = _election_entities(prepared.rows)
    two_candidate = _two_candidate_elections(prepared.rows, entities)
    final_ids = set(polls.loc[polls["final_poll"], "poll_id"])
    houses_final = polls[polls["final_poll"]].groupby("election_id")["pollster_id"].nunique()
    finals = deviations[deviations["poll_id"].isin(final_ids)]
    records: list[dict[str, object]] = []
    for election_id in sorted(entities):
        for entity in entities[election_id]:
            rows = finals[
                (finals["election_id"] == election_id)
                & (finals["entity_id"] == entity)
                & (finals["status"] == STATUS_OK)
            ].sort_values("pollster_id")
            e = rows["e"].to_numpy(dtype=float)
            h = len(rows)
            record: dict[str, object] = dict.fromkeys(COMMON_COLUMNS, math.nan)
            notices = []
            if election_id in two_candidate:
                notices.append(TWO_CANDIDATE_MIRROR)
            if (rows["n_method"] == N_SAMPLE).any():
                notices.append(N_METHOD_SAMPLE_SIZE)
            record.update(
                election_id=election_id,
                entity_id=entity,
                n_houses_final=int(houses_final.get(election_id, 0)),
                n_houses=h,
                houses=";".join(rows["pollster_id"].astype(str)),
                n_above=int((e > 0).sum()),
                n_below=int((e < 0).sum()),
                common_verdict=INSUFFICIENT,
                shared_miss=pd.NA,
                status=STATUS_INSUFFICIENT,
                reason=BELOW_MIN_HOUSES,
                notice=_codes(notices),
            )
            records.append(record)
            if h < config.common_min_houses:
                continue
            mean = float(e.mean())
            se = math.sqrt(float((rows["se"].to_numpy(dtype=float) ** 2).sum())) / h
            low, high = mean - config.interval_z * se, mean + config.interval_z * se
            r_mean = float(rows["r"].mean())
            band = close_band(r_mean, deff, config)
            category, reasons = common_verdict(
                low, high, band, int(record["n_above"]), int(record["n_below"]), h
            )
            record.update(
                mean_final_e=mean,
                se=se,
                ci90_low=low,
                ci90_high=high,
                min_final_e=float(e.min()),
                max_final_e=float(e.max()),
                r_mean=r_mean,
                band=band,
                common_verdict=category,
                shared_miss=category in (ALL_ABOVE, ALL_BELOW),
                status=STATUS_OK,
                reason=_codes(reasons),
            )
    frame = pd.DataFrame.from_records(records, columns=list(COMMON_COLUMNS))
    for column in ("n_houses_final", "n_houses", "n_above", "n_below"):
        frame[column] = frame[column].astype("Int64")
    frame["shared_miss"] = frame["shared_miss"].astype("boolean")
    return frame


def poll_sides(
    deviations: pd.DataFrame, summary: pd.DataFrame, common: pd.DataFrame
) -> pd.DataFrame:
    """``deviations`` with the stored per-poll category ``side``, ``band``, ``band_source``.

    Implements METHODOLOGY M-3.5 (per-poll side, T-036). A row is classified only when it
    counts (``status = ok``), names a party (not "others") and has a deviation ``e``. Its band
    is the "close" band of the house's unit (``house_summary.band``, ``band_source = unit``)
    or, when the unit has none (an ``insufficient_data`` unit), the band of the common miss of
    the same election and entity (``common_miss.band``, ``band_source = common_miss``); with
    neither, ``band`` and ``side`` stay empty. ``side`` is :func:`poll_side`. Rows that do not
    count keep their ``e`` with every one of the three columns empty.
    """
    unit_band = {
        (str(e), str(h), str(j)): float(b)
        for e, h, j, b in summary[["election_id", "pollster_id", "entity_id", "band"]]
        .dropna(subset=["band"])
        .itertuples(index=False)
    }
    common_band = {
        (str(e), str(j)): float(b)
        for e, j, b in common[["election_id", "entity_id", "band"]]
        .dropna(subset=["band"])
        .itertuples(index=False)
    }
    frame = deviations.copy()
    sides, bands, sources = [], [], []
    for row in frame.itertuples(index=False):
        side, band, source = "", math.nan, ""
        if row.status == STATUS_OK and not row.is_others and pd.notna(row.e):
            election_id, entity = str(row.election_id), str(row.entity_id)
            key = (election_id, str(row.pollster_id), entity)
            if key in unit_band:
                band, source = unit_band[key], BAND_UNIT
            elif (election_id, entity) in common_band:
                band, source = common_band[(election_id, entity)], BAND_COMMON
            side = poll_side(row.e, band)
        sides.append(side)
        bands.append(band)
        sources.append(source)
    frame["side"] = sides
    frame["band"] = pd.Series(bands, index=frame.index, dtype=float)
    frame["band_source"] = sources
    return frame


def verdicts(
    summary: pd.DataFrame,
    common: pd.DataFrame,
    config: CampaignAccuracyConfig | None = None,
) -> pd.DataFrame:
    """The M-3.5 verdict of every (election, house, named entity) (:func:`verdict`).

    "Others" gets no verdict (T-034 D-7). A unit that is not evaluated is
    ``insufficient_data`` with the summary's reason. ``common_verdict`` is the election-entity
    common miss, joined as context (ADR-0016).
    """
    config = config or CampaignAccuracyConfig()
    named = summary[~summary["is_others"].astype(bool)].copy()
    categories, reasons = [], []
    for row in named.itertuples(index=False):
        if row.status != STATUS_OK:
            categories.append(INSUFFICIENT)
            reasons.append(row.reason)
            continue
        category, why = verdict(
            float(row.ci90_low),
            float(row.ci90_high),
            float(row.band),
            float(row.final_e),
            float(row.share_above_w),
            float(row.share_below_w),
            config,
        )
        categories.append(category)
        reasons.append(_codes(why))
    named["verdict"] = categories
    named["reason"] = reasons
    context = common.set_index(["election_id", "entity_id"])["common_verdict"]
    keys = list(zip(named["election_id"], named["entity_id"], strict=True))
    named["common_verdict"] = [context.get(key, INSUFFICIENT) for key in keys]
    return named[list(VERDICT_COLUMNS)].reset_index(drop=True)


def settings_table(
    config: CampaignAccuracyConfig, methodology: MethodologyConfig, market_config: MarketConfig
) -> pd.DataFrame:
    """The parameters and choices of a run, one row each (``settings.csv``)."""
    rows = [
        ("half_life_days", config.half_life_days, "M-3.5", "recency weight 2^(-days/half_life)"),
        ("accuracy_min_polls", config.min_polls, "M-3.5", "used polls for a verdict"),
        ("consistency_min", config.consistency_min, "M-3.5", "weighted share on one side"),
        ("interval_z", config.interval_z, "M-3.5", "90% interval and band quantile"),
        ("close_ref_n", config.close_ref_n, "M-3.5", "reference poll size of the close band"),
        ("close_band_min_pp", config.close_band_min_pp, "M-3.5", "smallest close band, pp"),
        ("common_min_houses", config.common_min_houses, "M-3.5", "houses for the common miss"),
        ("accuracy_regimes", config.regimes, "M-3.5", "ballot regimes in the summary (M-3.1)"),
        ("se", "max(se_sampling, se_spread)", "M-3.5", "uncertainty of the weighted mean"),
        ("common_miss_input", "final_polls_equal_house_weight", "M-3.5", "one weight per house"),
        ("others", "no_verdict", "M-3.5", "'others' is summarized but gets no verdict"),
        ("deff", methodology.deff, "M-4.1", "design effect of the sampling error"),
        ("campaign_days", methodology.campaign_days, "M-3.2", "campaign window, days before E"),
        ("window_days", methodology.window_days, "M-1.3", "window of the final poll"),
        ("result_scope", methodology.result_scope, "M-1.4", "comparison basis"),
        ("small_party_threshold", methodology.small_party_threshold, "M-1.2", "comparison set"),
        ("regime_min_dropped", market_config.regime_min_dropped, "M-3.1", "ballot regimes, pp"),
    ]
    return pd.DataFrame.from_records(rows, columns=list(SETTINGS_COLUMNS))


def analyze(
    prepared: Prepared,
    config: CampaignAccuracyConfig | None = None,
    market_config: MarketConfig | None = None,
) -> CampaignAccuracy:
    """M-3.5 on a prepared bundle: the five tables of ``build/campaign_accuracy/``."""
    config = config or CampaignAccuracyConfig()
    market_config = market_config or MarketConfig()
    deviations = poll_deviations(prepared, config, market_config)
    summary = house_summaries(deviations, prepared, config)
    common = common_miss(deviations, prepared, config)
    return CampaignAccuracy(
        polls=poll_sides(deviations, summary, common),
        summary=summary,
        common=common,
        verdicts=verdicts(summary, common, config),
        settings=settings_table(config, prepared.config, market_config),
        config=config,
    )


# --- Summary and CLI ------------------------------------------------------------------------


def _fmt(value: object, spec: str = "+.1f") -> str:
    return "-" if value is None or pd.isna(value) else format(value, spec)


def summarize(result: CampaignAccuracy) -> str:
    """A plain-text overview: the verdict counts, the evaluated verdicts and the common miss."""
    out = io.StringIO()
    config = result.config
    out.write(
        "Campaign accuracy against the official result (METHODOLOGY M-3.5).\n"
        f"Recency half-life {config.half_life_days:g} days; verdict needs {config.min_polls} "
        f"polls and a final poll; consistency {config.consistency_min:g}.\n"
    )
    out.write(NOTE + "\n\n")
    polls = result.polls
    out.write(
        f"{polls['poll_id'].nunique()} polls, {len(polls)} poll-entity rows: "
        + ", ".join(f"{k} {v}" for k, v in polls["status"].value_counts().sort_index().items())
        + "\n\n"
    )
    found = result.verdicts[result.verdicts["verdict"] != INSUFFICIENT]
    if found.empty:
        out.write("(no unit has enough polls for a verdict)\n")
    else:
        table = pd.DataFrame(
            {
                "election_id": found["election_id"],
                "pollster_id": found["pollster_id"],
                "entity_id": found["entity_id"],
                "verdict": found["verdict"],
                "polls": found["n_used"],
                "mean_w": [_fmt(v) for v in found["mean_w"]],
                "ci90": [
                    f"[{_fmt(lo)}, {_fmt(hi)}]"
                    for lo, hi in zip(found["ci90_low"], found["ci90_high"], strict=True)
                ],
                "band": [_fmt(v, ".1f") for v in found["band"]],
                "final_e": [_fmt(v) for v in found["final_e"]],
            }
        )
        out.write("Verdicts (pp):\n" + table.to_string(index=False) + "\n\n")
    counts = result.verdicts["verdict"].value_counts()
    out.write(
        "Verdict counts: "
        + ", ".join(f"{name} {int(counts.get(name, 0))}" for name in VERDICTS)
        + "\n\n"
    )
    common = result.common[result.common["status"] == STATUS_OK]
    if not common.empty:
        table = pd.DataFrame(
            {
                "election_id": common["election_id"],
                "entity_id": common["entity_id"],
                "houses": common["n_houses"],
                "above/below": [
                    f"{a}/{b}" for a, b in zip(common["n_above"], common["n_below"], strict=True)
                ],
                "mean_final_e": [_fmt(v) for v in common["mean_final_e"]],
                "common_verdict": common["common_verdict"],
            }
        )
        out.write("Common miss (final polls, pp):\n" + table.to_string(index=False) + "\n")
    return out.getvalue()


def write_outputs(result: CampaignAccuracy, output: Path) -> list[Path]:
    """Write the five CSV files of :data:`OUTPUT_FILES` to ``output``."""
    output.mkdir(parents=True, exist_ok=True)
    frames = (result.polls, result.summary, result.common, result.verdicts, result.settings)
    written = []
    for name, frame in zip(OUTPUT_FILES, frames, strict=True):
        path = output / name
        frame.to_csv(path, index=False, lineterminator="\n", date_format="%Y-%m-%d")
        written.append(path)
    return written


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "campaign-accuracy",
        help="Campaign accuracy against the official result (METHODOLOGY M-3.5).",
        description=(
            "Prepare data/ (METHODOLOGY M-1), compare every campaign poll with the official "
            "result, summarize each (house, election, entity) with recent polls weighing more, "
            "give a verdict (constant_above, constant_below, close, unclear, "
            "insufficient_data) and the miss all houses share (M-3.5). Writes "
            + ", ".join(OUTPUT_FILES)
            + " to the output directory."
        ),
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build") / "campaign_accuracy",
        help="output directory (default: build/campaign_accuracy)",
    )
    parser.add_argument(
        "--regimes",
        choices=REGIME_CHOICES,
        default=FINAL_BALLOT,
        help="ballot regimes that enter the summary (default: final_ballot; sensitivity: all)",
    )
    parser.add_argument(
        "--half-life-days",
        type=float,
        default=CampaignAccuracyConfig.half_life_days,
        help="recency half-life in days (default: 28; sensitivity option)",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(errors="backslashreplace")
    try:
        prepared = prepare(args.data_dir)
        config = CampaignAccuracyConfig(half_life_days=args.half_life_days, regimes=args.regimes)
    except (PrepError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    result = analyze(prepared, config)
    out.write(summarize(result))
    write_outputs(result, args.output)
    out.write(f"wrote {', '.join(OUTPUT_FILES)} to {args.output}\n")
    return 0

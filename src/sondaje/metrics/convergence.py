"""Convergence flag and its calibration grid (METHODOLOGY M-3.3).

Implements METHODOLOGY M-3.3: for every (house, entity, election), the flag is raised when the
house's campaign house effect over the **early campaign** is large and the gap to the market
closes sharply in the **final window**::

    |che_early| >= c1   and   |he_final_vs_market| <= c2 * |che_early|

with ``c1`` (pp) and ``c2`` read from :class:`~sondaje.config.MethodologyConfig`. The choices
M-3.3 leaves open are made here and logged in the T-042 task file:

- ``che_early`` is the M-3.2 campaign house effect (formula, leave-one-house-out market,
  standard error and 90% interval unchanged) restricted to the house's campaign polls that end
  **more than** ``window_days`` (M-1.3, default 28) days before the vote. The reference market
  is the full M-3.1 market of the other houses, so every early deviation is the one in the
  M-3.2 deviations table. It needs ``min_polls`` (M-3.2, default 3) evaluated polls.
- ``he_final_vs_market`` is, by default, the M-3.2 deviation of the house's **final poll**
  (M-1.3, M-1.7) from the same leave-one-house-out market, at its fieldwork end: the same
  reference as ``che_early``. Two other measures are sensitivity options of the grid: the
  mean deviation of the house's polls inside the final window (``final_window_mean``) and the
  M-2.5 final-poll house effect against the result (``m25_he``).
- The rule is symmetric, as M-3.3 writes it: a final deviation on the other side of the market
  also counts when it is within ``c2 * |che_early|``. Both comparisons are inclusive (``>=``,
  ``<=``), with a tolerance of :data:`EDGE_TOLERANCE` pp for floating-point rounding.
- The flag also requires the 90% interval of ``che_early`` to exclude 0
  (``early_excludes_zero``; owner decision 2026-11-30, ``require_early_interval = True``), so
  that a noisy early estimate cannot raise it. The rule without this condition is a
  sensitivity option of the grid (``require_early_interval = False``).
- ``che_early`` pools the ballot regimes (M-3.1), as M-3.2 does; ``early_regimes =
  "final_ballot"`` keeps only the early polls of the final ballot (a sensitivity option).

A unit is ``insufficient_data`` (empty ``flag``) when ``che_early`` is not defined with enough
polls, or when the final quantity is missing (for example a house without a final poll in the
election). Nothing is imputed. ``flag = False`` only when both quantities exist and the rule is
not met.

There is no ground truth for convergence, so the thresholds cannot be fitted: the calibration
(:func:`calibration_grid`) reports the flag counts and the units whose flag changes over a
documented grid of ``c1``, ``c2`` and the window choices, and keeps the defaults. It also reports,
per unit, ``p_flag_if_constant``: the probability that the final poll's sampling noise alone
would raise the flag if the house's deviation had stayed at ``che_early`` until the vote.

The flag is **descriptive** (ADR-0003). A house can move towards the market because opinion
moved, because the market itself moved, or because the house changed its method; the flag
describes the pattern (an early deviation that narrowed near the vote), never a motive.

The input is the output of :func:`sondaje.prep.prepare`; every M-1, M-2 and M-3 quantity comes
from the public functions of :mod:`sondaje.metrics.market`, :mod:`sondaje.metrics.errors` and
:mod:`sondaje.metrics.relative`. Shares, deviations and standard errors are in pp.
"""

import argparse
import io
import math
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import NormalDist
from typing import TYPE_CHECKING

import pandas as pd

from sondaje.metrics.errors import compute_errors
from sondaje.metrics.market import (
    EFFECT_COLUMNS,
    FINAL_BALLOT,
    STATUS_OK,
    MarketConfig,
    campaign_house_effects,
    campaign_rows,
)
from sondaje.metrics.relative import compute_relative
from sondaje.prep import OTHERS, Prepared, PrepError, prepare
from sondaje.stats.significance import PRELIMINARY_MAX_ELECTIONS

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

FINAL_POLL = "final_poll"
FINAL_WINDOW_MEAN = "final_window_mean"
M25_HE = "m25_he"
FINAL_MEASURES: tuple[str, ...] = (FINAL_POLL, FINAL_WINDOW_MEAN, M25_HE)
"""Values of :attr:`ConvergenceConfig.final_measure`; ``final_poll`` is the default."""
EARLY_REGIMES: tuple[str, ...] = ("all", FINAL_BALLOT)
"""Values of :attr:`ConvergenceConfig.early_regimes`: every ballot regime, as in M-3.2
(default), or the polls of the final ballot only (sensitivity option)."""

STATUS_INSUFFICIENT = "insufficient_data"

NO_EARLY_POLLS = "no_early_polls"
"""The house has no campaign poll of the entity before the final window."""
NO_REFERENCE = "no_reference"
"""None of the house's early polls has a market of the other houses (M-3.2)."""
FEW_POLLS = "few_polls"
"""Fewer than ``min_early_polls`` evaluated early polls (M-3.2 ``min_polls``)."""
NO_FINAL_POLL = "no_final_poll"
"""The house has no final poll in the election (M-1.3, M-1.7)."""
FINAL_LACKS_ENTITY = "final_poll_lacks_entity"
"""The house's final poll does not report the entity as a campaign row."""
FINAL_NO_REFERENCE = "final_no_reference"
"""No market of the other houses at the date of the house's final-window poll(s)."""
NO_M25_HE = "no_m25_he"
"""No M-2.5 house effect (entity outside the common comparison set, "others", or no other
house with a final poll)."""

EDGE_TOLERANCE = 1e-9
"""pp: tolerance on both comparisons of the rule, so that values equal to a threshold up to
floating-point rounding are inside the flag, as M-3.3 writes (``>=``, ``<=``)."""

C1_GRID: tuple[float, ...] = (1.0, 2.0, 3.0, 4.0)
"""``c1`` values of the calibration grid, in pp (1 pp: the rounding of most published polls;
4 pp: about the final-poll MAE of the MVP houses)."""
C2_GRID: tuple[float, ...] = (0.2, 0.33, 0.5)
"""``c2`` values of the calibration grid (the gap narrows by at least 80%, 67%, 50%)."""
WINDOW_GRID: tuple[int, ...] = (21, 35)
"""``window_days`` variations of the grid (as in the T-025 sensitivity analysis)."""
MIN_EARLY_GRID: tuple[int, ...] = (2,)
"""``min_early_polls`` variations of the grid."""

QUANTITY_COLUMNS: tuple[str, ...] = (
    "election_id",
    "pollster_id",
    "entity_id",
    "n_early_polls",
    "n_early",
    "che_early",
    "che_early_se",
    "che_early_ci90_low",
    "che_early_ci90_high",
    "early_ref_houses",
    "final_poll_id",
    "final_days_before",
    "final_reports_entity",
    "final_poll_evaluated",
    "final_poll_deviation",
    "final_poll_se",
    "final_ref_houses",
    "n_final_polls",
    "n_final",
    "final_window_mean",
    "final_window_se",
    "he_m25",
)
"""Columns of :func:`convergence_quantities`."""

FLAG_COLUMNS: tuple[str, ...] = (
    "election_id",
    "pollster_id",
    "entity_id",
    "n_early_polls",
    "n_early",
    "che_early",
    "che_early_se",
    "che_early_ci90_low",
    "che_early_ci90_high",
    "early_excludes_zero",
    "early_ref_houses",
    "final_poll_id",
    "final_days_before",
    "n_final",
    "final_measure",
    "he_final_vs_market",
    "he_final_se",
    "final_ref_houses",
    "final_window_mean",
    "he_m25",
    "ratio",
    "shift",
    "p_flag_if_constant",
    "c1",
    "c2",
    "flag",
    "status",
    "reason",
    "preliminary",
)
"""Columns of :attr:`Convergence.flags` (``build/convergence/flags.csv``)."""

GRID_COLUMNS: tuple[str, ...] = (
    "variation_id",
    "parameter",
    "value",
    "c1",
    "c2",
    "window_days",
    "final_measure",
    "min_early_polls",
    "require_early_interval",
    "early_regimes",
    "n_units",
    "n_evaluable",
    "n_flagged",
    "expected_if_constant",
    "flagged_units",
    "added_vs_baseline",
    "removed_vs_baseline",
    "evaluable_changed",
)
"""Columns of :func:`calibration_grid` (``build/convergence/calibration_grid.csv``)."""

SETTING_COLUMNS: tuple[str, ...] = ("parameter", "value", "section", "note")
"""Columns of :func:`settings_table` (``build/convergence/settings.csv``)."""

NOTE = (
    "Descriptive only (ADR-0003): a flag says that the house's early-campaign deviation from "
    "the other houses' market was large and that its final poll was much closer to that "
    "market. It does not say why: opinion may have moved, the market may have moved, or the "
    "house may have changed its method. With few houses, the market of one house is the "
    "average of the others, so a large early deviation of one house that narrows also moves "
    "the market the other houses are compared with (see early_ref_houses, final_ref_houses). "
    "The thresholds c1 and c2 are METHODOLOGY defaults and "
    "are not validated: there is no ground truth for convergence."
)


@dataclass(frozen=True)
class ConvergenceConfig:
    """The choices of T-042 that M-3.3 leaves open (``c1``, ``c2`` and ``window_days`` are
    read from :class:`~sondaje.config.MethodologyConfig`)."""

    final_measure: str = FINAL_POLL
    """``final_poll`` (default): the M-3.2 deviation of the final poll; ``final_window_mean``:
    the mean M-3.2 deviation of the house's final-window polls; ``m25_he``: the M-2.5 house
    effect of the final poll (against the result)."""
    min_early_polls: int | None = None
    """Evaluated early polls needed for ``che_early``; ``None`` uses ``MarketConfig.min_polls``
    (M-3.2, default 3)."""
    require_early_interval: bool = True
    """Also require the 90% interval of ``che_early`` to exclude 0 (default, owner decision
    2026-11-30); ``False`` is the relaxed rule of M-3.3 as first written (sensitivity option)."""
    early_regimes: str = "all"
    """Ballot regimes (M-3.1) of the early polls: ``all`` (default, as M-3.2 pools them) or
    ``final_ballot`` (sensitivity option)."""

    def __post_init__(self) -> None:
        if self.final_measure not in FINAL_MEASURES:
            raise ValueError(f"final_measure must be one of {FINAL_MEASURES}")
        if self.early_regimes not in EARLY_REGIMES:
            raise ValueError(f"early_regimes must be one of {EARLY_REGIMES}")
        if self.min_early_polls is not None and self.min_early_polls < 1:
            raise ValueError("min_early_polls must be >= 1")


@dataclass(frozen=True)
class Convergence:
    """The output of :func:`compute_convergence` (see :data:`FLAG_COLUMNS`).

    ``flags``, one row per (house, entity, election) with at least one campaign poll:
        ``n_early_polls`` and ``n_early``: the house's early polls of the entity (fieldwork
        ending more than ``window_days`` before the vote) and how many of them have a market
        of the other houses; ``che_early``, its ``che_early_se`` and 90% interval
        (``che_early_ci90_low``, ``che_early_ci90_high``), as in M-3.2;
        ``early_excludes_zero``, whether that interval excludes 0; ``early_ref_houses``, the
        other houses whose polls make up the market at the early polls' dates;
        ``final_poll_id`` and ``final_days_before``, the house's final poll (M-1.3);
        ``n_final``, the house's evaluated polls of the entity in the final window;
        ``final_measure`` and ``he_final_vs_market``, the final quantity of the rule, with its
        sampling standard error ``he_final_se`` (empty for ``m25_he``); ``final_ref_houses``,
        the other houses that make up the market at the final poll's date;
        ``final_window_mean`` and ``he_m25``, the other two final measures, for comparison;
        ``ratio`` = ``|he_final_vs_market| / |che_early|``; ``shift`` =
        ``he_final_vs_market - che_early``;
        ``p_flag_if_constant``, the probability that sampling noise alone raises the flag if
        the house's deviation stayed at ``che_early`` (see :func:`flag_probability_if_constant`);
        ``c1``, ``c2``, the thresholds used; ``flag`` (empty when ``status`` is
        ``insufficient_data``); ``reason``, ``;``-separated reasons for ``insufficient_data``;
        ``preliminary``, true when the data has 3 elections or fewer.
    """

    flags: pd.DataFrame
    quantities: pd.DataFrame
    c1: float
    c2: float
    window_days: int
    campaign_days: int
    min_early_polls: int
    config: ConvergenceConfig
    market: MarketConfig
    n_elections: int


# --- The rule -------------------------------------------------------------------------------


def convergence_flag(che_early: float, he_final: float, c1: float, c2: float) -> bool:
    """The M-3.3 rule: ``|che_early| >= c1`` and ``|he_final| <= c2 * |che_early|``.

    Implements METHODOLOGY M-3.3. Both comparisons include the edge (up to
    :data:`EDGE_TOLERANCE` pp). Both values must be finite.
    """
    early = abs(che_early)
    return early >= c1 - EDGE_TOLERANCE and abs(he_final) <= c2 * early + EDGE_TOLERANCE


_NORMAL = NormalDist()


def flag_probability_if_constant(che_early: float, se_final: float, c1: float, c2: float) -> float:
    """Probability of the flag if the house's deviation had stayed at ``che_early``.

    A calibration diagnostic for M-3.3 (T-042): the final quantity is taken as
    ``N(che_early, se_final²)``, its sampling distribution around an unchanged deviation, and
    the result is ``P(|final| <= c2·|che_early|)`` when ``|che_early| >= c1`` (0 otherwise).
    ``NaN`` without a finite positive ``se_final``. It ignores the uncertainty of ``che_early``
    and, where ``n`` is overstated (M-1.1 OI-5), understates ``se_final``.
    """
    if not (math.isfinite(che_early) and math.isfinite(se_final)) or se_final <= 0:
        return math.nan
    early = abs(che_early)
    if early < c1 - EDGE_TOLERANCE:
        return 0.0
    band = c2 * early + EDGE_TOLERANCE
    return _NORMAL.cdf((band - early) / se_final) - _NORMAL.cdf((-band - early) / se_final)


# --- Quantities -----------------------------------------------------------------------------


def _own_subset_effects(
    campaign: pd.DataFrame, keep_own: pd.Series, market: MarketConfig
) -> pd.DataFrame:
    """M-3.2 effects of each house on a subset of its own polls, against the full market of
    the other houses (their polls are never filtered)."""
    frames = []
    for house in sorted(campaign["pollster_id"].unique()):
        table = campaign[(campaign["pollster_id"] != house) | keep_own]
        if not (table["pollster_id"] == house).any():
            continue
        effects = campaign_house_effects(table.reset_index(drop=True), market)
        frames.append(effects[effects["pollster_id"] == house])
    if not frames:
        return pd.DataFrame(columns=list(EFFECT_COLUMNS))
    return pd.concat(frames, ignore_index=True)


def final_polls(prepared: Prepared) -> pd.DataFrame:
    """The final poll of each (house, election) as marked by :func:`sondaje.prep.prepare`
    (M-1.3, M-1.7): ``pollster_id``, ``election_id``, ``final_poll_id``, ``final_days_before``."""
    polls = prepared.polls[prepared.polls["final_poll"].astype(bool)]
    return pd.DataFrame(
        {
            "pollster_id": polls["pollster_id"].astype(str),
            "election_id": polls["election_id"].astype(str),
            "final_poll_id": polls["poll_id"].astype(str),
            "final_days_before": polls["days_before"].astype(int),
        }
    ).reset_index(drop=True)


def m25_house_effects(prepared: Prepared) -> pd.DataFrame:
    """The M-2.5 house effect ``he`` of each final poll, per (house, election, named entity).

    The common "others" of M-2.8 is left out: its content differs from the "others" of M-3.
    """
    relative = compute_relative(compute_errors(prepared))
    effects = relative.house_effects
    effects = effects[effects["entity_id"] != OTHERS]
    return effects[["pollster_id", "election_id", "entity_id", "he"]].rename(
        columns={"he": "he_m25"}
    )


def convergence_quantities(
    campaign: pd.DataFrame,
    finals: pd.DataFrame,
    window_days: int,
    market: MarketConfig | None = None,
    he_m25: pd.DataFrame | None = None,
    *,
    early_regimes: str = "all",
) -> pd.DataFrame:
    """The inputs of the M-3.3 rule per (house, entity, election) (see :data:`QUANTITY_COLUMNS`).

    Implements the quantities of METHODOLOGY M-3.3 as defined in T-042. ``campaign`` is the
    M-3 input (:func:`sondaje.metrics.market.campaign_rows`); ``finals`` the final polls
    (:func:`final_polls`); ``he_m25`` the optional M-2.5 house effects
    (:func:`m25_house_effects`).

    - ``che_early`` and its interval: :func:`~sondaje.metrics.market.campaign_house_effects`
      on the house's polls with ``days_before > window_days`` (with ``early_regimes =
      "final_ballot"``, only those of the final ballot), against the market of every poll of
      the other houses.
    - ``final_poll_deviation`` and ``final_poll_se``: the same function on the house's final
      poll alone, so the value is that poll's M-3.2 deviation and the error its sampling
      error.
    - ``final_window_mean`` and ``final_window_se``: the same on the house's polls with
      ``days_before <= window_days``; ``n_final`` counts the evaluated ones.

    Missing values stay empty; nothing is imputed.
    """
    market = market or MarketConfig()
    keys = ["pollster_id", "election_id", "entity_id"]
    if campaign.empty:
        return pd.DataFrame(columns=list(QUANTITY_COLUMNS))
    units = campaign[keys].drop_duplicates().reset_index(drop=True)
    days = campaign["days_before"].astype(int)
    is_early = days > window_days
    if early_regimes == FINAL_BALLOT:
        is_early &= campaign["regime"] == FINAL_BALLOT
    early = _own_subset_effects(campaign, is_early, market)
    final_ids = set(finals["final_poll_id"])
    final = _own_subset_effects(campaign, campaign["poll_id"].isin(final_ids), market)
    window = _own_subset_effects(campaign, days <= window_days, market)

    early = early[
        [*keys, "n_polls", "n_evaluated", "che", "se", "ci90_low", "ci90_high", "ref_houses"]
    ]
    early = early.rename(
        columns={
            "n_polls": "n_early_polls",
            "n_evaluated": "n_early",
            "che": "che_early",
            "se": "che_early_se",
            "ci90_low": "che_early_ci90_low",
            "ci90_high": "che_early_ci90_high",
            "ref_houses": "early_ref_houses",
        }
    )
    final = final[[*keys, "n_evaluated", "che", "se", "ref_houses"]].rename(
        columns={
            "n_evaluated": "final_poll_evaluated",
            "che": "final_poll_deviation",
            "se": "final_poll_se",
            "ref_houses": "final_ref_houses",
        }
    )
    final["final_reports_entity"] = True
    window = window[[*keys, "n_polls", "n_evaluated", "che", "se"]].rename(
        columns={
            "n_polls": "n_final_polls",
            "n_evaluated": "n_final",
            "che": "final_window_mean",
            "se": "final_window_se",
        }
    )
    out = units.merge(early, on=keys, how="left")
    out = out.merge(finals, on=["pollster_id", "election_id"], how="left")
    out = out.merge(final, on=keys, how="left").merge(window, on=keys, how="left")
    if he_m25 is not None and not he_m25.empty:
        out = out.merge(he_m25, on=keys, how="left")
    else:
        out["he_m25"] = math.nan
    for column in ("n_early_polls", "n_early", "n_final_polls", "n_final"):
        out[column] = out[column].fillna(0).astype(int)
    for column in ("early_ref_houses", "final_ref_houses"):
        out[column] = out[column].fillna("").astype(str)
    out["final_poll_evaluated"] = out["final_poll_evaluated"].fillna(0).astype(int) > 0
    out["final_reports_entity"] = out["final_reports_entity"].astype("boolean").fillna(False)
    out["final_reports_entity"] = out["final_reports_entity"].astype(bool)
    out["final_days_before"] = out["final_days_before"].astype("Int64")
    out = out.sort_values(["election_id", "pollster_id", "entity_id"]).reset_index(drop=True)
    return out[list(QUANTITY_COLUMNS)]


# --- Flags ----------------------------------------------------------------------------------


def _final_value(row: pd.Series, measure: str) -> tuple[float, float, list[str]]:
    """The final quantity of the chosen measure, its standard error, and missing reasons."""
    if pd.isna(row["final_poll_id"]):
        return math.nan, math.nan, [NO_FINAL_POLL]
    if measure == FINAL_POLL:
        if not row["final_reports_entity"]:
            return math.nan, math.nan, [FINAL_LACKS_ENTITY]
        if not row["final_poll_evaluated"]:
            return math.nan, math.nan, [FINAL_NO_REFERENCE]
        return float(row["final_poll_deviation"]), float(row["final_poll_se"]), []
    if measure == FINAL_WINDOW_MEAN:
        if row["n_final"] == 0:
            return math.nan, math.nan, [FINAL_NO_REFERENCE]
        return float(row["final_window_mean"]), float(row["final_window_se"]), []
    if pd.isna(row["he_m25"]):
        return math.nan, math.nan, [NO_M25_HE]
    return float(row["he_m25"]), math.nan, []


def _early_reasons(row: pd.Series, min_early_polls: int) -> list[str]:
    if row["n_early_polls"] == 0:
        return [NO_EARLY_POLLS]
    if row["n_early"] == 0:
        return [NO_REFERENCE]
    if row["n_early"] < min_early_polls:
        return [FEW_POLLS]
    return []


def apply_rule(
    quantities: pd.DataFrame,
    c1: float,
    c2: float,
    config: ConvergenceConfig | None = None,
    *,
    min_early_polls: int = 3,
    n_elections: int = 0,
) -> pd.DataFrame:
    """The M-3.3 flag for every unit of :func:`convergence_quantities` (:data:`FLAG_COLUMNS`).

    Implements METHODOLOGY M-3.3 with :func:`convergence_flag`. ``status`` is ``ok`` when
    ``che_early`` rests on at least ``min_early_polls`` evaluated polls and the final quantity
    of ``config.final_measure`` exists; otherwise ``insufficient_data`` with an empty ``flag``
    and the reasons in ``reason``. ``preliminary`` is true with ``n_elections`` <= 3.
    """
    config = config or ConvergenceConfig()
    records: list[dict[str, object]] = []
    for _, row in quantities.iterrows():
        che = float(row["che_early"]) if pd.notna(row["che_early"]) else math.nan
        final, final_se, final_missing = _final_value(row, config.final_measure)
        reasons = _early_reasons(row, min_early_polls) + final_missing
        low, high = row["che_early_ci90_low"], row["che_early_ci90_high"]
        excludes_zero = bool(low > 0 or high < 0) if pd.notna(low) and pd.notna(high) else pd.NA
        both = math.isfinite(che) and math.isfinite(final)
        flag: object = pd.NA
        p_constant = math.nan
        if not reasons:
            flag = convergence_flag(che, final, c1, c2)
            if config.final_measure != M25_HE:
                p_constant = flag_probability_if_constant(che, final_se, c1, c2)
            if config.require_early_interval and excludes_zero is not True:
                flag = False
                p_constant = 0.0 if config.final_measure != M25_HE else math.nan
        records.append(
            {
                "election_id": row["election_id"],
                "pollster_id": row["pollster_id"],
                "entity_id": row["entity_id"],
                "n_early_polls": int(row["n_early_polls"]),
                "n_early": int(row["n_early"]),
                "che_early": che,
                "che_early_se": row["che_early_se"],
                "che_early_ci90_low": low,
                "che_early_ci90_high": high,
                "early_excludes_zero": excludes_zero,
                "early_ref_houses": row["early_ref_houses"],
                "final_poll_id": row["final_poll_id"] if pd.notna(row["final_poll_id"]) else "",
                "final_days_before": row["final_days_before"],
                "n_final": int(row["n_final"]),
                "final_measure": config.final_measure,
                "he_final_vs_market": final,
                "he_final_se": final_se,
                "final_ref_houses": row["final_ref_houses"],
                "final_window_mean": row["final_window_mean"],
                "he_m25": row["he_m25"],
                "ratio": abs(final) / abs(che) if both and che != 0 else math.nan,
                "shift": final - che if both else math.nan,
                "p_flag_if_constant": p_constant,
                "c1": c1,
                "c2": c2,
                "flag": flag,
                "status": STATUS_OK if not reasons else STATUS_INSUFFICIENT,
                "reason": ";".join(reasons),
                "preliminary": n_elections <= PRELIMINARY_MAX_ELECTIONS,
            }
        )
    frame = pd.DataFrame.from_records(records, columns=list(FLAG_COLUMNS))
    frame["flag"] = frame["flag"].astype("boolean")
    frame["early_excludes_zero"] = frame["early_excludes_zero"].astype("boolean")
    frame["final_days_before"] = frame["final_days_before"].astype("Int64")
    frame["preliminary"] = frame["preliminary"].astype(bool)
    return frame


def compute_convergence(
    prepared: Prepared,
    market: MarketConfig | None = None,
    config: ConvergenceConfig | None = None,
    *,
    quantities: pd.DataFrame | None = None,
) -> Convergence:
    """The M-3.3 convergence flag on a prepared bundle (METHODOLOGY M-3.3).

    ``c1``, ``c2`` and ``window_days`` come from ``prepared.config``; ``min_early_polls``
    from ``config`` or, by default, ``market.min_polls`` (M-3.2). ``quantities`` can be passed
    to reuse :func:`convergence_quantities` computed on the same bundle.
    """
    market = market or MarketConfig()
    config = config or ConvergenceConfig()
    methodology = prepared.config
    campaign = campaign_rows(prepared, market)
    if quantities is None:
        he_m25 = m25_house_effects(prepared) if not prepared.polls.empty else None
        quantities = convergence_quantities(
            campaign,
            final_polls(prepared),
            methodology.window_days,
            market,
            he_m25,
            early_regimes=config.early_regimes,
        )
    min_early = config.min_early_polls or market.min_polls
    n_elections = int(campaign["election_id"].nunique())
    flags = apply_rule(
        quantities,
        methodology.c1,
        methodology.c2,
        config,
        min_early_polls=min_early,
        n_elections=n_elections,
    )
    return Convergence(
        flags=flags,
        quantities=quantities,
        c1=methodology.c1,
        c2=methodology.c2,
        window_days=methodology.window_days,
        campaign_days=methodology.campaign_days,
        min_early_polls=min_early,
        config=config,
        market=market,
        n_elections=n_elections,
    )


# --- Calibration grid -----------------------------------------------------------------------


@dataclass(frozen=True)
class Variation:
    """One point of the calibration grid."""

    variation_id: str
    parameter: str
    value: str
    c1: float
    c2: float
    window_days: int
    final_measure: str = FINAL_POLL
    min_early_polls: int | None = None
    require_early_interval: bool = True
    early_regimes: str = "all"


def grid_variations(c1: float, c2: float, window_days: int) -> tuple[Variation, ...]:
    """The calibration grid: every (``c1``, ``c2``) of :data:`C1_GRID` by :data:`C2_GRID`
    (defaults kept for the rest), then one change at a time from the defaults for the window
    and the definitions T-042 chose. The first variation is the baseline."""
    variations = [Variation("baseline", "defaults", "METHODOLOGY defaults", c1, c2, window_days)]
    for v1 in C1_GRID:
        for v2 in C2_GRID:
            if math.isclose(v1, c1) and math.isclose(v2, c2):
                continue
            variations.append(
                Variation(
                    f"c1-{v1:g}_c2-{v2:g}", "c1, c2", f"{v1:g} pp, {v2:g}", v1, v2, window_days
                )
            )
    for days in WINDOW_GRID:
        if days != window_days:
            variations.append(
                Variation(f"window-{days}", "window_days (M-1.3)", str(days), c1, c2, days)
            )
    for measure in FINAL_MEASURES[1:]:
        variations.append(
            Variation(f"final-{measure}", "final_measure", measure, c1, c2, window_days, measure)
        )
    for minimum in MIN_EARLY_GRID:
        variations.append(
            Variation(
                f"min-early-{minimum}",
                "min_early_polls (M-3.2 min_polls)",
                str(minimum),
                c1,
                c2,
                window_days,
                min_early_polls=minimum,
            )
        )
    variations.append(
        Variation(
            "no-early-interval",
            "require_early_interval",
            "false (interval of che_early not required to exclude 0)",
            c1,
            c2,
            window_days,
            require_early_interval=False,
        )
    )
    variations.append(
        Variation(
            "early-final-ballot",
            "early_regimes (M-3.1 ballot regimes)",
            "early polls of the final ballot only",
            c1,
            c2,
            window_days,
            early_regimes=FINAL_BALLOT,
        )
    )
    return tuple(variations)


def _unit_label(row: pd.Series) -> str:
    return f"{row['election_id']}/{row['pollster_id']}/{row['entity_id']}"


def _labels(flags: pd.DataFrame, mask: pd.Series) -> set[str]:
    return {_unit_label(row) for _, row in flags[mask].iterrows()}


def _joined(labels: set[str]) -> str:
    return ";".join(sorted(labels))


def calibration_grid(
    prepared: Prepared,
    market: MarketConfig | None = None,
    *,
    prepare_window: Callable[[int], Prepared] | None = None,
    variations: Sequence[Variation] | None = None,
) -> pd.DataFrame:
    """Flag counts and the units whose flag changes over the grid (METHODOLOGY M-3.3, T-042).

    No threshold is fitted: there is no ground truth for convergence. Each variation is
    compared with the baseline (the first one): ``added_vs_baseline`` / ``removed_vs_baseline``
    list the units flagged only in the variation / only in the baseline, ``evaluable_changed``
    the units whose status differs. ``expected_if_constant`` is the sum of
    ``p_flag_if_constant`` over the evaluable units. ``prepare_window(days)`` re-prepares the
    data with another ``window_days`` (M-1.3 final poll); without it, window variations are
    skipped.
    """
    market = market or MarketConfig()
    methodology = prepared.config
    variations = variations or grid_variations(
        methodology.c1, methodology.c2, methodology.window_days
    )
    bundles: dict[int, Prepared] = {methodology.window_days: prepared}
    cached: dict[tuple[int, str], pd.DataFrame] = {}
    records: list[dict[str, object]] = []
    baseline: pd.DataFrame | None = None
    for variation in variations:
        days = variation.window_days
        if days not in bundles:
            if prepare_window is None:
                continue
            bundles[days] = prepare_window(days)
        bundle = bundles[days]
        bundle = replace(bundle, config=replace(bundle.config, c1=variation.c1, c2=variation.c2))
        config = ConvergenceConfig(
            final_measure=variation.final_measure,
            min_early_polls=variation.min_early_polls,
            require_early_interval=variation.require_early_interval,
            early_regimes=variation.early_regimes,
        )
        key = (days, variation.early_regimes)
        result = compute_convergence(bundle, market, config, quantities=cached.get(key))
        cached[key] = result.quantities
        flags = result.flags
        flagged = _labels(flags, flags["flag"].fillna(False).astype(bool))
        evaluable = _labels(flags, flags["status"] == STATUS_OK)
        if baseline is None:
            baseline = flags
        base_flagged = _labels(baseline, baseline["flag"].fillna(False).astype(bool))
        base_evaluable = _labels(baseline, baseline["status"] == STATUS_OK)
        p = flags.loc[flags["status"] == STATUS_OK, "p_flag_if_constant"].astype(float)
        records.append(
            {
                "variation_id": variation.variation_id,
                "parameter": variation.parameter,
                "value": variation.value,
                "c1": variation.c1,
                "c2": variation.c2,
                "window_days": days,
                "final_measure": variation.final_measure,
                "min_early_polls": result.min_early_polls,
                "require_early_interval": variation.require_early_interval,
                "early_regimes": variation.early_regimes,
                "n_units": len(flags),
                "n_evaluable": len(evaluable),
                "n_flagged": len(flagged),
                "expected_if_constant": float(p.sum()) if p.notna().any() else math.nan,
                "flagged_units": _joined(flagged),
                "added_vs_baseline": _joined(flagged - base_flagged),
                "removed_vs_baseline": _joined(base_flagged - flagged),
                "evaluable_changed": _joined(evaluable ^ base_evaluable),
            }
        )
    return pd.DataFrame.from_records(records, columns=list(GRID_COLUMNS))


def settings_table(result: Convergence) -> pd.DataFrame:
    """The parameters of a run, one row each (``build/convergence/settings.csv``)."""
    market = result.market
    rows = [
        ("method", "METHODOLOGY M-3.3", "M-3.3", "convergence flag (T-042)"),
        ("c1", f"{result.c1:g}", "M-3.3", "pp; METHODOLOGY default, not validated"),
        ("c2", f"{result.c2:g}", "M-3.3", "METHODOLOGY default, not validated"),
        (
            "window_days",
            str(result.window_days),
            "M-1.3",
            "early campaign: days_before > window_days; final poll inside the window",
        ),
        ("campaign_days", str(result.campaign_days), "M-3.2", "start of the early campaign"),
        ("min_early_polls", str(result.min_early_polls), "M-3.2", "evaluated early polls"),
        ("final_measure", result.config.final_measure, "M-3.3", "quantity he_final_vs_market"),
        (
            "require_early_interval",
            str(result.config.require_early_interval).lower(),
            "M-3.3",
            "90% interval of che_early must exclude 0",
        ),
        ("early_regimes", result.config.early_regimes, "M-3.1", "ballot regimes of early polls"),
        ("interval_z", f"{market.interval_z:g}", "M-3.2", "90% interval"),
        ("bandwidth_days", f"{market.bandwidth_days:g}", "M-3.1", "market smoother"),
        ("max_gap_days", f"{market.max_gap_days:g}", "M-3.1", "market support"),
        ("max_extrapolation_days", f"{market.max_extrapolation_days:g}", "M-3.1", ""),
        ("regime_min_dropped", f"{market.regime_min_dropped:g}", "M-3.1", "pp"),
        ("include_others", str(market.include_others).lower(), "M-3.1", ""),
        ("scope_pooling", market.scope_pooling, "M-3.1", ""),
        ("edge_tolerance", f"{EDGE_TOLERANCE:g}", "M-3.3", "pp, on both comparisons"),
        ("c1_grid", ";".join(f"{v:g}" for v in C1_GRID), "M-3.3", "calibration grid, pp"),
        ("c2_grid", ";".join(f"{v:g}" for v in C2_GRID), "M-3.3", "calibration grid"),
        ("window_grid", ";".join(str(v) for v in WINDOW_GRID), "M-1.3", "calibration grid"),
        ("n_elections", str(result.n_elections), "", "elections with campaign polls"),
        (
            "preliminary",
            str(result.n_elections <= PRELIMINARY_MAX_ELECTIONS).lower(),
            "",
            f"{PRELIMINARY_MAX_ELECTIONS} elections or fewer",
        ),
    ]
    return pd.DataFrame(rows, columns=list(SETTING_COLUMNS))


# --- Summary and CLI ------------------------------------------------------------------------


def _fmt(value: object, spec: str = "+.1f") -> str:
    if value is None or value is pd.NA:
        return "-"
    number = float(value)  # type: ignore[arg-type]
    return "-" if math.isnan(number) else format(number, spec)


def summarize(result: Convergence, grid: pd.DataFrame | None = None) -> str:
    """A plain-text summary: the evaluable units, the insufficient ones by reason, the grid."""
    flags = result.flags
    out = io.StringIO()
    out.write(
        "Convergence flag (METHODOLOGY M-3.3): |che_early| >= c1 and |he_final_vs_market| <= "
        f"c2 * |che_early|, c1 = {result.c1:g} pp, c2 = {result.c2:g}. che_early: campaign "
        f"polls more than {result.window_days} days before the vote, at least "
        f"{result.min_early_polls} evaluated (M-3.2); he_final_vs_market: "
        f"{result.config.final_measure}. Deviations in pp from the other houses' market.\n"
    )
    out.write(NOTE + "\n\n")
    if flags.empty:
        out.write("(no campaign polls)\n")
        return out.getvalue()
    ok = flags[flags["status"] == STATUS_OK]
    out.write(f"{len(flags)} units, {len(ok)} evaluable, {int(ok['flag'].sum())} flagged.\n\n")
    if not ok.empty:
        table = pd.DataFrame(
            {
                "election": ok["election_id"],
                "house": ok["pollster_id"],
                "entity": ok["entity_id"],
                "che_early": ok["che_early"].map(_fmt),
                "ci90": [
                    f"[{low:+.1f}, {high:+.1f}]"
                    for low, high in zip(
                        ok["che_early_ci90_low"], ok["che_early_ci90_high"], strict=True
                    )
                ],
                "n_early": ok["n_early"],
                "final": ok["he_final_vs_market"].map(_fmt),
                "ratio": ok["ratio"].map(lambda v: _fmt(v, ".2f")),
                "p_if_const": ok["p_flag_if_constant"].map(lambda v: _fmt(v, ".2f")),
                "flag": ok["flag"].astype(bool),
            }
        )
        out.write(table.to_string(index=False) + "\n\n")
    insufficient = flags[flags["status"] != STATUS_OK]
    if not insufficient.empty:
        counts = insufficient["reason"].value_counts().sort_index()
        out.write(f"insufficient_data ({len(insufficient)}), by reason:\n")
        for reason, count in counts.items():
            out.write(f"  {reason}: {count}\n")
        out.write("\n")
    if grid is not None and not grid.empty:
        out.write("Calibration grid (no threshold is fitted; defaults kept):\n")
        columns = ["variation_id", "n_evaluable", "n_flagged", "expected_if_constant"]
        shown = grid[columns].assign(
            expected_if_constant=grid["expected_if_constant"].map(lambda v: _fmt(v, ".2f"))
        )
        out.write(shown.to_string(index=False) + "\n")
    return out.getvalue()


def write_outputs(result: Convergence, grid: pd.DataFrame, output: Path) -> list[Path]:
    """Write ``flags.csv``, ``calibration_grid.csv`` and ``settings.csv`` to ``output``."""
    output.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, frame in (
        ("flags", result.flags),
        ("calibration_grid", grid),
        ("settings", settings_table(result)),
    ):
        path = output / f"{name}.csv"
        frame.to_csv(path, index=False, lineterminator="\n")
        paths.append(path)
    return paths


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "convergence",
        help="Convergence flag and its calibration grid (METHODOLOGY M-3.3).",
        description=(
            "Prepare data/ (METHODOLOGY M-1), compute each house's early-campaign house effect "
            "and the deviation of its final poll from the other houses' market (M-3.2), and "
            "flag the (house, entity, election) units where a large early deviation narrowed "
            "near the vote (M-3.3). Also compute the flag over a grid of c1, c2 and window "
            "choices. Writes flags.csv, calibration_grid.csv and settings.csv."
        ),
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build/convergence"),
        help="output directory (default: build/convergence)",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(errors="backslashreplace")
    try:
        prepared = prepare(args.data_dir)
        result = compute_convergence(prepared)
        grid = calibration_grid(
            prepared,
            prepare_window=lambda days: prepare(
                args.data_dir, replace(prepared.config, window_days=days)
            ),
        )
    except (PrepError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    out.write(summarize(result, grid))
    paths = write_outputs(result, grid, args.output)
    out.write(f"\nwrote {', '.join(p.name for p in paths)} to {args.output}\n")
    return 0

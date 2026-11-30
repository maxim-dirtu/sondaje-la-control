"""Herding: polls more stable than sampling and the market allow (METHODOLOGY M-3.4).

For one house ``h``, entity ``j`` and election ``E`` (a *unit*), M-3.4 compares the observed
variance of the house's campaign poll shares with the variance that sampling and the movement
of the market allow::

    ratio = var_observed / var_expected,   var_expected = var_sampling + var_market

A ratio well below 1 (``ratio < herding_flag``, default 0.5) is a **statistical pattern**: the
house's polls vary less than sampling theory and the other houses' trend lead one to expect.
It can come from weighting to fixed targets, from smoothing, or from a stable electorate in
the house's sample; it says nothing about a motive (ADR-0003). A ratio above 1 means the polls
vary more than expected (for example, when the house's deviation from the market changes over
the campaign).

Conventions (T-041, decisions D-1 … D-6 in the task Log):

- **Polls (D-1).** The M-3.2 campaign polls (:func:`sondaje.metrics.market.campaign_rows`:
  eligible under M-1.3 OI-3/OI-4 and M-1.7, fieldwork ending at most ``campaign_days`` before
  election day) of the house that report ``j``. "Others" (M-1.2) is left out (D-6). Elections
  are never pooled, and each presidential round is its own election (M-1.5, M-1.6).
- **Market (D-2).** The M-3.1 market fitted **without the house's polls**
  (leave-one-house-out, as in M-3.2), evaluated at the house's poll dates in each poll's own
  ballot regime: these are the ``market_loho`` values of M-3.2. A poll is used only where that
  market is defined (``n_no_reference`` counts the others) and where its ``n`` is known
  (``n_no_sample_size``).
- **Variances (D-3).** Sample variances (``ddof = 1``) of the shares ``y = 100·s`` (pp) and
  of the market values, both taken **within ballot regime** (M-3.1) and pooled:
  ``Σ_r Σ_{i∈r} (x_i - x̄_r)² / df`` with ``df = n_used - n_regimes``. With one regime this is
  the ordinary sample variance. The markets of two regimes are fitted separately, on
  different reference houses, so a level gap between regimes is not a trend.
  Under the sampling model ``y_i = market(t_i) + δ_h + ε_i``, with independent ``ε_i`` of
  variance ``v_i``, ``E[var_observed] = var_market + var_sampling`` exactly, where
  ``var_sampling = Σ_r (1 - 1/m_r) Σ_{i∈r} v_i / df`` (the mean of ``v_i`` with one regime),
  ``v_i = 100²·s(1-s)/n·deff`` (M-4.1, ``n`` from M-1.1 OI-5).
- **Market noise (D-2).** The leave-one-house-out market is itself an estimate: it carries
  the sampling noise of the other houses' polls, which would inflate ``var_market`` and pull
  the ratio down. Its expected contribution (``var_market_noise``, from the smoother's linear
  operator and the reference polls' ``v``) is subtracted: ``var_market =
  max(var_market_raw - var_market_noise, 0)``.
- **Uncertainty (D-5).** Under the sampling model ``df · ratio`` is approximately
  ``χ²(df)`` when the true ratio is 1. ``p_low = P(χ²(df) ≤ df·ratio)`` is the one-sided
  p-value for "less variation than expected", ``q_low`` its Benjamini-Hochberg q-value over
  the evaluated units of the run (M-4.5), and ``ci90_low``/``ci90_high`` the 90% interval of
  the true ratio. A trend term makes the null distribution narrower than ``χ²``, so ``p_low``
  is conservative. The flag is the M-3.4 rule (``ratio < herding_flag``); the interval is
  reported next to it, not folded in.
- **Minimum (insufficient data).** ``df + 1 ≥ herding_min_polls`` (M-3.4 minimum, default 5;
  with one regime: at least 5 polls used). A unit below the minimum, with no ``n`` for any
  of its polls (``no_sample_size``), or with ``var_expected ≤ 0`` has ``status =
  insufficient_data`` and every value empty: "not evaluated" is not "no herding". A unit at
  the minimum carries the notice ``few_polls``.

``var_deviation`` and ``ratio_deviation`` are a descriptive complement, **not** the M-3.4
ratio: the within-regime variance of the deviations from the market (``y - market``, the
M-3.2 deviations) over its expected value under the sampling model (``var_sampling +
var_market_noise``). A low ``ratio`` with a high ``ratio_deviation`` means the house's polls
moved less than the market, not that they stayed close to it.
"""

import argparse
import io
import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd
from scipy import stats

from sondaje.config import MethodologyConfig
from sondaje.metrics.market import (
    CAMPAIGN_COLUMNS,
    MarketConfig,
    _fit,
    _operator,
    _times,
    campaign_rows,
)
from sondaje.prep import N_EXPRESSED, N_SAMPLE, N_SCALED, OTHERS, Prepared, PrepError, prepare
from sondaje.stats.significance import bh_qvalues

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

STATUS_OK = "ok"
STATUS_INSUFFICIENT = "insufficient_data"

REASON_FEW_POLLS = "below_min_polls"
"""Fewer usable polls than ``herding_min_polls`` (after one per extra ballot regime)."""
REASON_NO_SAMPLE_SIZE = "no_sample_size"
"""No poll of the unit with a market reference has a known ``n``."""
REASON_NO_EXPECTED_VARIANCE = "no_positive_expected_variance"
"""``var_expected ≤ 0``: the ratio is not defined."""

NOTICE_FEW_POLLS = "few_polls"
"""The unit has exactly the minimum number of polls: the ratio is very noisy."""
NOTICE_MARKET_NOISE_UNKNOWN = "market_noise_unknown"
"""A reference poll has no ``n``: ``var_market_noise`` is unknown and not subtracted."""

INTERVAL_LEVEL = 0.90
"""Level of the reported interval of the ratio (90%, as in M-3.2 and M-4.4)."""

N_METHODS: tuple[str, ...] = (N_EXPRESSED, N_SCALED, N_SAMPLE)
"""``n_method`` values (M-1.1 OI-5) counted over the polls used."""

HERDING_INPUT_COLUMNS: tuple[str, ...] = (*CAMPAIGN_COLUMNS, "n_method")
"""Columns of :func:`herding_input`: the M-3 campaign rows plus the poll's ``n_method``."""

RATIO_COLUMNS: tuple[str, ...] = (
    "election_id",
    "pollster_id",
    "entity_id",
    "n_polls",
    "n_used",
    "n_no_reference",
    "n_no_sample_size",
    "n_regimes",
    "df",
    *(f"n_method_{method}" for method in N_METHODS),
    "var_observed",
    "var_expected",
    "var_sampling",
    "var_market",
    "var_market_raw",
    "var_market_noise",
    "ratio",
    "ci90_low",
    "ci90_high",
    "p_low",
    "q_low",
    "flag",
    "var_deviation",
    "ratio_deviation",
    "status",
    "reason",
    "notice",
)
"""Columns of :attr:`Herding.ratios`; variances are in pp²."""

_VALUE_COLUMNS: tuple[str, ...] = (
    "var_observed",
    "var_expected",
    "var_sampling",
    "var_market",
    "var_market_raw",
    "var_market_noise",
    "ratio",
    "ci90_low",
    "ci90_high",
    "p_low",
    "q_low",
    "var_deviation",
    "ratio_deviation",
)

SETTINGS_COLUMNS: tuple[str, ...] = ("parameter", "value", "section", "note")
"""Columns of :attr:`Herding.settings`."""

NOTE = (
    "A ratio well below 1 is a statistical pattern: the house's polls varied less than "
    "sampling (with the design effect) and the movement of the other houses' market average "
    "lead one to expect. It can come from weighting to fixed targets, smoothing, or a stable "
    "electorate, and says nothing about a motive. With few polls the ratio is very uncertain "
    "(see the 90% interval). Where only the total sample size is published "
    "(n_method = sample_size), n is overstated, so the expected variance is understated and "
    "the ratio is biased upward."
)


@dataclass(frozen=True)
class Herding:
    """The herding ratios of METHODOLOGY M-3.4.

    ``ratios``, one row per (election, house, entity) with at least one campaign poll
    (:data:`RATIO_COLUMNS`):
        ``n_polls``, the house's campaign polls that report the entity; ``n_used``, those
        with a leave-one-house-out market and a known ``n``; ``n_no_reference`` and
        ``n_no_sample_size``, the others; ``n_regimes``, the ballot regimes of the polls used;
        ``df = n_used - n_regimes``; ``n_method_*``, the polls used by ``n_method``;
        ``var_observed``, ``var_expected = var_sampling + var_market``,
        ``var_market = max(var_market_raw - var_market_noise, 0)`` (pp²); ``ratio``;
        ``ci90_low``/``ci90_high``, ``p_low``, ``q_low`` (see the module docstring); ``flag``:
        ``ratio < herding_flag``; ``var_deviation`` and ``ratio_deviation``, the descriptive
        complement; ``status`` (``ok`` or ``insufficient_data``), ``reason`` and ``notice``.
        For ``insufficient_data`` units every value column and ``flag`` are empty.
    ``settings``: the parameters used (:data:`SETTINGS_COLUMNS`).
    """

    ratios: pd.DataFrame
    settings: pd.DataFrame
    config: MethodologyConfig
    market_config: MarketConfig


# --- Input ----------------------------------------------------------------------------------


def herding_input(prepared: Prepared, market_config: MarketConfig | None = None) -> pd.DataFrame:
    """The M-3.4 input: the M-3.2 campaign rows without "others", with each poll's ``n_method``.

    Implements the poll selection of METHODOLOGY M-3.4 (T-041 D-1, D-6): the rows of
    :func:`sondaje.metrics.market.campaign_rows` (eligible polls, M-1.3 OI-3/OI-4 and M-1.7,
    inside the M-3.2 campaign window), "others" (M-1.2) left out.
    """
    market_config = replace(market_config or MarketConfig(), include_others=False)
    campaign = campaign_rows(prepared, market_config)
    methods = prepared.polls.set_index("poll_id")["n_method"]
    campaign["n_method"] = campaign["poll_id"].map(methods).astype(object)
    return campaign[list(HERDING_INPUT_COLUMNS)].reset_index(drop=True)


# --- Ratios ---------------------------------------------------------------------------------


@dataclass
class _Terms:
    """Within-regime sums of one unit (see :func:`_unit_terms`)."""

    n_used: int = 0
    n_regimes: int = 0
    ss_observed: float = 0.0
    ss_market: float = 0.0
    ss_deviation: float = 0.0
    sampling: float = 0.0
    noise: float = 0.0


def _unit_terms(
    own: pd.DataFrame,
    groups: dict[tuple[str, str, str], pd.DataFrame],
    market_config: MarketConfig,
) -> tuple[_Terms, int, int, list[str]]:
    """Sums of squares, sampling and market-noise terms of one (house, entity, election).

    ``groups`` holds the campaign rows of every (election, regime, entity). Returns the terms,
    the counts of polls without a market reference and without ``n``, and the ``n_method`` of
    each poll used.
    """
    terms = _Terms()
    no_reference = no_sample_size = 0
    methods: list[str] = []
    house = own["pollster_id"].iloc[0]
    for regime, polls in own.groupby("regime", sort=True):
        group = groups[(polls["election_id"].iloc[0], regime, polls["entity_id"].iloc[0])]
        reference = group[group["pollster_id"] != house]
        if reference.empty:
            no_reference += len(polls)
            continue
        fit = _fit(
            _times(reference["days_before"]), reference["pollster_id"].to_numpy(), market_config
        )
        ref_y = reference["y"].to_numpy(dtype=float)
        ref_var = reference["var"].to_numpy(dtype=float)
        rows: list[np.ndarray] = []
        y: list[float] = []
        var: list[float] = []
        for poll in polls.itertuples(index=False):
            found = _operator(fit, -float(poll.days_before), market_config)
            if found is None:
                no_reference += 1
                continue
            if math.isnan(float(poll.var)):
                no_sample_size += 1
                continue
            rows.append(found[0])
            y.append(float(poll.y))
            var.append(float(poll.var))
            methods.append(str(getattr(poll, "n_method", "")))
        m = len(rows)
        if m == 0:
            continue
        operator = np.vstack(rows)
        market = operator @ ref_y
        observed = np.asarray(y)
        terms.n_used += m
        terms.n_regimes += 1
        terms.ss_observed += float(((observed - observed.mean()) ** 2).sum())
        terms.ss_market += float(((market - market.mean()) ** 2).sum())
        deviation = observed - market
        terms.ss_deviation += float(((deviation - deviation.mean()) ** 2).sum())
        terms.sampling += (1.0 - 1.0 / m) * float(np.sum(var))
        # E[Σ (η_i - η̄)²] for the market noise η = L·ε_ref: tr(C·L·Σ·Lᵀ), C the centering matrix.
        involved = np.any(operator != 0.0, axis=0)
        if np.isnan(ref_var[involved]).any():
            terms.noise = math.nan
        else:
            cov = (operator[:, involved] * ref_var[involved]) @ operator[:, involved].T
            terms.noise += float(np.trace(cov) - cov.sum() / m)
    return terms, no_reference, no_sample_size, methods


def herding_ratios(
    campaign: pd.DataFrame,
    config: MethodologyConfig | None = None,
    market_config: MarketConfig | None = None,
) -> pd.DataFrame:
    """The M-3.4 variance ratio of every (election, house, entity), with its flag.

    Implements METHODOLOGY M-3.4 with the T-041 conventions of the module docstring.
    ``campaign`` has the :data:`CAMPAIGN_COLUMNS` (and optionally ``n_method``), as returned
    by :func:`herding_input`; "others" rows, if any, are ignored. The flag threshold
    (``herding_flag``) and the minimum (``herding_min_polls``) come from ``config``; the
    market's smoother parameters from ``market_config``.
    """
    config = config or MethodologyConfig()
    market_config = market_config or MarketConfig()
    campaign = campaign[campaign["entity_id"] != OTHERS]
    lower, upper = (1.0 - INTERVAL_LEVEL) / 2.0, (1.0 + INTERVAL_LEVEL) / 2.0
    records: list[dict[str, object]] = []
    groups = {
        (str(key[0]), str(key[1]), str(key[2])): group
        for key, group in campaign.groupby(["election_id", "regime", "entity_id"], sort=False)
    }
    for (election_id, house, entity_id), own in campaign.groupby(
        ["election_id", "pollster_id", "entity_id"], sort=True
    ):
        terms, no_reference, no_sample_size, methods = _unit_terms(own, groups, market_config)
        df = terms.n_used - terms.n_regimes
        record: dict[str, object] = {
            "election_id": election_id,
            "pollster_id": house,
            "entity_id": entity_id,
            "n_polls": len(own),
            "n_used": terms.n_used,
            "n_no_reference": no_reference,
            "n_no_sample_size": no_sample_size,
            "n_regimes": terms.n_regimes,
            "df": df,
            **{f"n_method_{method}": methods.count(method) for method in N_METHODS},
            **dict.fromkeys(_VALUE_COLUMNS, math.nan),
            "flag": pd.NA,
            "status": STATUS_INSUFFICIENT,
            "reason": "",
            "notice": "",
        }
        records.append(record)
        if terms.n_used == 0 and no_sample_size > 0:
            record["reason"] = REASON_NO_SAMPLE_SIZE
            continue
        if df + 1 < config.herding_min_polls:
            record["reason"] = REASON_FEW_POLLS
            continue
        noise_known = not math.isnan(terms.noise)
        var_market_raw = terms.ss_market / df
        var_market_noise = terms.noise / df if noise_known else math.nan
        var_market = max(var_market_raw - var_market_noise, 0.0) if noise_known else var_market_raw
        var_sampling = terms.sampling / df
        var_expected = var_sampling + var_market
        if not var_expected > 0:
            record["reason"] = REASON_NO_EXPECTED_VARIANCE
            continue
        var_observed = terms.ss_observed / df
        ratio = var_observed / var_expected
        var_deviation = terms.ss_deviation / df
        deviation_expected = var_sampling + var_market_noise
        notices = []
        if df + 1 == config.herding_min_polls:
            notices.append(NOTICE_FEW_POLLS)
        if not noise_known:
            notices.append(NOTICE_MARKET_NOISE_UNKNOWN)
        record.update(
            var_observed=var_observed,
            var_expected=var_expected,
            var_sampling=var_sampling,
            var_market=var_market,
            var_market_raw=var_market_raw,
            var_market_noise=var_market_noise,
            ratio=ratio,
            ci90_low=df * ratio / stats.chi2.ppf(upper, df),
            ci90_high=df * ratio / stats.chi2.ppf(lower, df),
            p_low=float(stats.chi2.cdf(df * ratio, df)),
            flag=bool(ratio < config.herding_flag),
            var_deviation=var_deviation,
            ratio_deviation=(
                var_deviation / deviation_expected
                if noise_known and deviation_expected > 0
                else math.nan
            ),
            status=STATUS_OK,
            notice=";".join(notices),
        )
    frame = pd.DataFrame.from_records(records, columns=list(RATIO_COLUMNS))
    frame["flag"] = frame["flag"].astype("boolean")
    frame["q_low"] = bh_qvalues(frame["p_low"])
    return frame


def settings_table(config: MethodologyConfig, market_config: MarketConfig) -> pd.DataFrame:
    """The parameters a run of :func:`herding_ratios` used, one row each."""
    rows = [
        ("herding_flag", config.herding_flag, "M-3.4", "flag: ratio below this value"),
        (
            "herding_min_polls",
            config.herding_min_polls,
            "M-3.4",
            "minimum polls used (one fewer per extra ballot regime)",
        ),
        ("interval_level", INTERVAL_LEVEL, "M-3.4", "chi-square interval of the ratio"),
        ("deff", config.deff, "M-4.1", "design effect of the sampling variance"),
        ("campaign_days", config.campaign_days, "M-3.2", "campaign window, days before E"),
        ("market", "leave_one_house_out", "M-3.2", "market of the other houses, per regime"),
        ("variance", "within_regime_ddof1", "M-3.4", "df = n_used - n_regimes"),
        ("others", "excluded", "M-1.2", "the 'others' bucket is not evaluated"),
        ("bandwidth_days", market_config.bandwidth_days, "M-3.1", "kernel standard deviation"),
        ("max_gap_days", market_config.max_gap_days, "M-3.1", "market support"),
        ("max_extrapolation_days", market_config.max_extrapolation_days, "M-3.1", ""),
        ("regime_min_dropped", market_config.regime_min_dropped, "M-3.1", "ballot regimes, pp"),
        ("scope_pooling", market_config.scope_pooling, "M-3.1", "target scopes in M-3"),
    ]
    return pd.DataFrame.from_records(rows, columns=list(SETTINGS_COLUMNS))


def analyze(prepared: Prepared, market_config: MarketConfig | None = None) -> Herding:
    """M-3.4 on a prepared bundle; the parameters come from ``prepared.config``."""
    market_config = market_config or MarketConfig()
    campaign = herding_input(prepared, market_config)
    return Herding(
        ratios=herding_ratios(campaign, prepared.config, market_config),
        settings=settings_table(prepared.config, market_config),
        config=prepared.config,
        market_config=market_config,
    )


# --- Summary and CLI ------------------------------------------------------------------------


def _fmt(value: object, spec: str = ".2f") -> str:
    return "-" if value is None or pd.isna(value) else format(value, spec)


def summarize(result: Herding) -> str:
    """A plain-text table of the evaluated units and a count of the others."""
    ratios = result.ratios
    out = io.StringIO()
    out.write(
        "Herding (METHODOLOGY M-3.4): observed variance of a house's campaign polls over the\n"
        "variance expected from sampling and the movement of the other houses' market average.\n"
        f"Flag: ratio < {result.config.herding_flag:g}; minimum {result.config.herding_min_polls} "
        "polls.\n"
    )
    out.write(NOTE + "\n\n")
    evaluated = ratios[ratios["status"] == STATUS_OK]
    if evaluated.empty:
        out.write("(no unit has enough polls)\n")
    else:
        table = pd.DataFrame(
            {
                "election_id": evaluated["election_id"],
                "entity_id": evaluated["entity_id"],
                "pollster_id": evaluated["pollster_id"],
                "polls": [
                    f"{u}/{n}"
                    for u, n in zip(evaluated["n_used"], evaluated["n_polls"], strict=True)
                ],
                "df": evaluated["df"],
                "ratio": [_fmt(v) for v in evaluated["ratio"]],
                "ci90": [
                    f"[{_fmt(lo)}, {_fmt(hi)}]"
                    for lo, hi in zip(evaluated["ci90_low"], evaluated["ci90_high"], strict=True)
                ],
                "p_low": [_fmt(v, ".3f") for v in evaluated["p_low"]],
                "flag": evaluated["flag"].astype(object),
                "notice": evaluated["notice"],
            }
        )
        for election_id, group in table.groupby("election_id", sort=True):
            out.write(f"{election_id}\n")
            out.write(group.drop(columns="election_id").to_string(index=False) + "\n\n")
    insufficient = ratios[ratios["status"] == STATUS_INSUFFICIENT]
    out.write(
        f"{len(evaluated)} of {len(ratios)} (house, entity, election) units evaluated, "
        f"{int(evaluated['flag'].fillna(False).sum())} flagged; {len(insufficient)} "
        "insufficient_data"
    )
    if not insufficient.empty:
        counts = insufficient["reason"].value_counts().sort_index()
        out.write(" (" + ", ".join(f"{reason}: {n}" for reason, n in counts.items()) + ")")
    out.write(".\n")
    return out.getvalue()


def write_outputs(result: Herding, output: Path) -> list[Path]:
    """Write ``ratios.csv`` and ``settings.csv`` to ``output``."""
    output.mkdir(parents=True, exist_ok=True)
    written = []
    for name, frame in (("ratios", result.ratios), ("settings", result.settings)):
        path = output / f"{name}.csv"
        frame.to_csv(path, index=False, lineterminator="\n")
        written.append(path)
    return written


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "herding",
        help="Herding: variance ratio of each house's campaign polls (METHODOLOGY M-3.4).",
        description=(
            "Prepare data/ (METHODOLOGY M-1), and for every (house, entity, election) compare "
            "the variance of the house's campaign polls with the variance expected from "
            "sampling and the other houses' market average (M-3.4). Writes ratios.csv and "
            "settings.csv to the output directory."
        ),
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build") / "herding",
        help="output directory (default: build/herding)",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(errors="backslashreplace")
    try:
        prepared = prepare(args.data_dir)
    except PrepError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    result = analyze(prepared)
    out.write(summarize(result))
    write_outputs(result, args.output)
    out.write(f"wrote ratios.csv, settings.csv to {args.output}\n")
    return 0

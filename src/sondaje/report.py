"""First analysis report and parameter sensitivity (T-025, T-046; METHODOLOGY M-1 to M-5).

One command, ``sondaje report``, prepares the data, computes every metric, and repeats the
computation for each variation of :func:`sensitivity_grid` (one parameter at a time from the
defaults, not a full factorial). It also runs the M-3.5 grid of the campaign verdicts
(:mod:`sondaje.metrics.accuracy_sensitivity`, T-036) for section 8, and the Phase 4 results
(bias model, herding, convergence, trust score) for sections 9 to 12
(:mod:`sondaje.report_phase4`, T-046). It writes long-form CSV tables and a Markdown summary to
``build/report/`` and, with ``--summary``, the Markdown summary to a second path (the committed
``docs/reports/first-analysis.md``).

This module computes **no metric itself**: every number comes from the public functions of
:mod:`sondaje.prep` (M-1), :mod:`sondaje.metrics.errors` (M-2.1 to M-2.4),
:mod:`sondaje.metrics.relative` (M-2.5, M-2.6, M-2.8), :mod:`sondaje.metrics.market` (M-3.1,
M-3.2), :mod:`sondaje.metrics.herding` (M-3.4) and :mod:`sondaje.stats.significance` (M-4.1 to
M-4.3), called with the parameters of each variation. The report only ranks, compares, and
formats their outputs.

Instability rules (documented in the report, :data:`RULES`):

- A **ranking** (the houses of one election, or the cross-election mean, ordered by one metric)
  is *unstable* when, in at least one variation, two houses present in both the baseline and
  the variation appear in the other order.
- A **sign** (of a house effect ``he`` or ``che``) is *unstable* when, across the variations
  where it is defined, it is above ``+SIGN_DEAD_BAND`` pp in at least one and below
  ``-SIGN_DEAD_BAND`` pp in at least one.
- A **cross-election test** is *unstable* when its status (tested or not) or the sign of its
  mean house effect changes in at least one variation.

Wording is neutral (ADR-0003): the report describes systematic deviations, statistical leans,
and house effects; it never states or implies a motive.
"""

import argparse
import io
import math
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from sondaje.config import DEFAULT_SHARE_BASE_PRIORITY, MethodologyConfig
from sondaje.metrics.accuracy_sensitivity import (
    CampaignSensitivity,
    CampaignVariation,
)
from sondaje.metrics.accuracy_sensitivity import (
    render_markdown as render_campaign_sensitivity,
)
from sondaje.metrics.accuracy_sensitivity import (
    run_grid as run_campaign_grid,
)
from sondaje.metrics.errors import ErrorMetrics, compute_errors
from sondaje.metrics.herding import RATIO_COLUMNS as HERDING_COLUMNS
from sondaje.metrics.herding import STATUS_OK as HERDING_OK
from sondaje.metrics.herding import herding_input, herding_ratios
from sondaje.metrics.market import (
    STATUS_FEW_POLLS,
    STATUS_NO_REFERENCE,
    MarketConfig,
    campaign_house_effects,
    campaign_rows,
    house_deviations,
)
from sondaje.metrics.relative import RelativeMetrics, compute_relative
from sondaje.prep import OTHERS, Prepared, PrepError, prepare
from sondaje.stats.significance import (
    MIN_ELECTIONS,
    PRELIMINARY_MAX_ELECTIONS,
    STATUS_TESTED,
    TWO_HOUSE_NOTE,
    Z_BAND,
    Z_OK,
    Significance,
    compute_significance,
)

if TYPE_CHECKING:
    from sondaje.cli import Subparsers
    from sondaje.report_phase4 import Phase4

BASELINE = "baseline"
"""``variation_id`` of the run at the default parameters."""
ALL_ELECTIONS = "all"
"""``election_id`` of the cross-election rows of :attr:`Report.rankings`."""
SIGN_DEAD_BAND = 0.5
"""pp: a house effect within ±0.5 pp has no sign for the stability rule (half of the 1 pp to
which most polls are published)."""
EARLY_FINAL_DAYS = 21
"""Final polls fielded more than this many days before election day are the "early final
polls" of the CURS option (the window before ADR-0012)."""
ZERO_FLOOR = 0.005
"""``zero_floor`` of the sensitivity run (M-2.7): a share published as 0 means below 0.5% for
a poll published to whole percent, so 0.5% is the largest value it can stand for."""
RANK_METRICS: tuple[tuple[str, str], ...] = (
    ("ra", "relative accuracy RA (M-2.6)"),
    ("mae", "MAE on the poll's own comparison set (M-2.2)"),
    ("b", "log-odds accuracy B (M-2.4)"),
)
"""Metrics the houses are ranked by (lower is closer to the result)."""

BANNED_WORDS: tuple[str, ...] = ("manipulat", "rigged", "fake", "intentional", "on purpose")
"""Words the report must never contain (ADR-0003)."""
BANNED_JUDGEMENTS: tuple[str, ...] = ("worst", "unreliable", "suspicious")
"""Judgements of a house that a description of a pattern never makes (T-046); checked on the
report text, not on code identifiers."""
HERDING_TOLERANCE = 1e-9
"""Change of a herding ratio below which two runs count as equal."""

RULES: tuple[str, ...] = (
    "**Ranking.** The houses of an election (or of the cross-election mean) are ordered by "
    "one metric, lowest first. The ranking is *unstable* when at least one variation puts two "
    "houses that are present in both runs in the other order. A house that drops out of a "
    "variation (for example, no final poll inside a 21-day window) does not by itself make "
    "the ranking unstable.",
    f"**Sign.** A house effect (`he`, M-2.5; `che`, M-3.2) above +{SIGN_DEAD_BAND:g} pp is "
    f"positive, below -{SIGN_DEAD_BAND:g} pp negative, and in between near zero (half of the "
    "1 pp to which most polls are published). The sign is *unstable* when at least one "
    "variation gives a positive value and at least one a negative value. The common "
    '"others" is left out of this rule, because its content changes with the parameters '
    "(M-1.2, M-2.8).",
    "**Test.** A cross-election test (M-4.2, M-4.3) is *unstable* when, in at least one "
    "variation, it is no longer tested (fewer than 3 elections) or its mean house effect "
    "changes sign under the rule above.",
    "**Herding.** A herding ratio (M-3.4) is *unstable* when, in at least one variation, its "
    "unit is evaluated that was not evaluated in the baseline (or the reverse), or its flag "
    "(`ratio` below `herding_flag`) differs from the baseline. A unit that is not evaluated "
    "has no ratio, and no unit is given a value to fill the gap.",
)

RANKING_COLUMNS: tuple[str, ...] = (
    "variation_id",
    "election_id",
    "pollster_id",
    "poll_id",
    "days_before",
    "n_elections",
    "k",
    "mae",
    "k_common",
    "mae_common",
    "ra",
    "b",
    "b_undefined",
    "rank_ra",
    "rank_mae",
    "rank_b",
)
"""Columns of :attr:`Report.rankings`."""

HERDING_STABILITY_COLUMNS: tuple[str, ...] = (
    "variation_id",
    "n_units",
    "n_evaluated",
    "n_flagged",
    "min_ratio",
    "evaluated_added",
    "evaluated_dropped",
    "flag_added",
    "flag_removed",
    "max_abs_d_ratio",
    "d_ratio_at",
    "changed",
)
"""Columns of :attr:`Report.herding_stability`."""


@dataclass(frozen=True)
class Variation:
    """One run of the sensitivity grid: every parameter at its default except one.

    ``methodology`` and ``market`` are passed to :func:`prepare` and to the M-3 functions;
    ``zero_floor`` to :func:`compute_errors`; ``weighting`` to :func:`compute_relative` and
    :func:`compute_significance`; ``attribution`` and ``rounds`` to
    :func:`compute_significance`. ``max_final_days`` drops the final polls fielded more than
    that many days before election day from the comparisons between houses. ``affects`` says
    which outputs the parameter can change.
    """

    variation_id: str
    parameter: str
    value: str
    affects: str
    methodology: MethodologyConfig = field(default_factory=MethodologyConfig)
    market: MarketConfig = field(default_factory=MarketConfig)
    zero_floor: float | None = None
    weighting: str = "recency"
    max_final_days: int | None = None
    attribution: str = "nominated"
    rounds: str = "separate"


def sensitivity_grid() -> tuple[Variation, ...]:
    """The baseline and the one-at-a-time variations of T-025 (see the task's Scope)."""
    m = MethodologyConfig()
    k = MarketConfig()
    alt_bases = ("all_respondents", "expressed_option", *DEFAULT_SHARE_BASE_PRIORITY[2:])
    every = "M-2, M-3, M-4"
    return (
        Variation(BASELINE, "defaults", "METHODOLOGY defaults", every),
        Variation("window-21", "window_days (M-1.3)", "21", "M-2, M-4", replace(m, window_days=21)),
        Variation("window-35", "window_days (M-1.3)", "35", "M-2, M-4", replace(m, window_days=35)),
        Variation("tau-5", "tau (M-1.3)", "5", "M-2.5, M-4", replace(m, tau=5.0)),
        Variation("tau-10", "tau (M-1.3)", "10", "M-2.5, M-4", replace(m, tau=10.0)),
        Variation(
            "threshold-0.5",
            "small_party_threshold (M-1.2)",
            "0.5%",
            every,
            replace(m, small_party_threshold=0.005),
        ),
        Variation(
            "threshold-2",
            "small_party_threshold (M-1.2)",
            "2%",
            every,
            replace(m, small_party_threshold=0.02),
        ),
        Variation("lt-0", "lt_fraction (M-1.1)", "0", every, replace(m, lt_fraction=0.0)),
        Variation("lt-1", "lt_fraction (M-1.1)", "1", every, replace(m, lt_fraction=1.0)),
        Variation(
            "share-base-all-first",
            "share_base_priority (M-1.1)",
            "all_respondents first",
            every,
            replace(m, share_base_priority=alt_bases),
        ),
        Variation(
            "zero-floor-0.005", "zero_floor (M-2.7)", f"{ZERO_FLOOR:g}", "B only", zero_floor=0.005
        ),
        Variation("weighting-equal", "weighting (M-2.8)", "equal", "M-2.5, M-4", weighting="equal"),
        Variation(
            "bandwidth-7", "bandwidth_days (M-3.1)", "7", "M-3", market=replace(k, bandwidth_days=7)
        ),
        Variation(
            "bandwidth-21",
            "bandwidth_days (M-3.1)",
            "21",
            "M-3",
            market=replace(k, bandwidth_days=21),
        ),
        Variation(
            "max-gap-14", "max_gap_days (M-3.1)", "14", "M-3", market=replace(k, max_gap_days=14)
        ),
        Variation(
            "max-gap-42", "max_gap_days (M-3.1)", "42", "M-3", market=replace(k, max_gap_days=42)
        ),
        Variation(
            "regime-5",
            "regime_min_dropped (M-3.1)",
            "5 pp",
            "M-3",
            market=replace(k, regime_min_dropped=5),
        ),
        Variation(
            "regime-20",
            "regime_min_dropped (M-3.1)",
            "20 pp",
            "M-3",
            market=replace(k, regime_min_dropped=20),
        ),
        Variation(
            "regime-off",
            "regime_min_dropped (M-3.1)",
            "no regimes (one curve)",
            "M-3",
            market=replace(k, regime_min_dropped=math.inf),
        ),
        Variation(
            "others-out-m3",
            '"others" in M-3 (T-023 D-3)',
            "left out",
            "M-3",
            market=replace(k, include_others=False),
        ),
        Variation(
            "result-domestic",
            "result scope (M-1.4, T-023 D-4)",
            "every poll vs. the domestic result",
            "M-2, M-4",
            replace(m, result_scope="domestic"),
        ),
        Variation(
            "campaign-domestic-only",
            "campaign scope (M-3.1, T-023 D-4)",
            "total-scope polls left out of M-3",
            "M-3",
            market=replace(k, scope_pooling="domestic_only"),
        ),
        Variation(
            "early-finals-excluded",
            f"final polls > {EARLY_FINAL_DAYS} days out (CURS)",
            "excluded from M-2.5/M-2.6",
            "M-2, M-4",
            max_final_days=EARLY_FINAL_DAYS,
        ),
        Variation(
            "rounds-combined",
            "presidential rounds (M-1.6)",
            "one unit (averaged)",
            "M-4 only",
            rounds="combined",
        ),
        Variation(
            "attribution-party",
            "candidate attribution (M-4.2)",
            "single supporting party (nominated or endorsed)",
            "M-4 only",
            attribution="party",
        ),
        Variation(
            "attribution-entity",
            "candidate attribution (M-4.2)",
            "entity (no attribution)",
            "M-4 only",
            attribution="entity",
        ),
        Variation("deff-1", "deff (M-4.1)", "1.0", "M-3, M-4", replace(m, deff=1.0)),
        Variation("deff-2", "deff (M-4.1)", "2.0", "M-3, M-4", replace(m, deff=2.0)),
        Variation(
            "herding-min-polls-3",
            "herding_min_polls (M-3.4)",
            "3",
            "M-3.4",
            replace(m, herding_min_polls=3),
        ),
        Variation(
            "herding-min-polls-8",
            "herding_min_polls (M-3.4)",
            "8",
            "M-3.4",
            replace(m, herding_min_polls=8),
        ),
        Variation(
            "campaign-days-60", "campaign_days (M-3.2)", "60", "M-3", replace(m, campaign_days=60)
        ),
        Variation(
            "campaign-days-180",
            "campaign_days (M-3.2)",
            "180",
            "M-3",
            replace(m, campaign_days=180),
        ),
    )


@dataclass(frozen=True)
class Run:
    """The outputs of one variation."""

    variation: Variation
    prepared: Prepared
    metrics: ErrorMetrics
    relative: RelativeMetrics
    significance: Significance
    effects: pd.DataFrame
    """M-3.2 campaign house effects (:func:`campaign_house_effects`)."""
    herding: pd.DataFrame
    """M-3.4 herding ratios (:func:`herding_ratios`), one row per (election, house, entity)."""


@dataclass(frozen=True)
class Report:
    """Every table of the report (long form, one ``variation_id`` per run)."""

    variations: pd.DataFrame
    rankings: pd.DataFrame
    house_effects: pd.DataFrame
    campaign_effects: pd.DataFrame
    tests: pd.DataFrame
    herding: pd.DataFrame
    rank_stability: pd.DataFrame
    he_stability: pd.DataFrame
    che_stability: pd.DataFrame
    test_stability: pd.DataFrame
    herding_stability: pd.DataFrame
    effect_sizes: pd.DataFrame
    time_matched: pd.DataFrame
    coverage: pd.DataFrame
    inventory: pd.DataFrame
    baseline: Run
    pollster_names: dict[str, str]
    markdown: str = ""
    campaign: CampaignSensitivity | None = None
    """The M-3.5 sensitivity of the campaign verdicts (T-036), rendered as section 8."""
    phase4: "Phase4 | None" = None
    """The bias model, herding, convergence and trust score (T-046), sections 9 to 12."""

    def tables(self) -> dict[str, pd.DataFrame]:
        """The CSV tables written to the output directory, by file stem."""
        return {
            "variations": self.variations,
            "rankings": self.rankings,
            "house_effects": self.house_effects,
            "campaign_effects": self.campaign_effects,
            "tests": self.tests,
            "herding": self.herding,
            "rank_stability": self.rank_stability,
            "he_stability": self.he_stability,
            "che_stability": self.che_stability,
            "test_stability": self.test_stability,
            "herding_stability": self.herding_stability,
            "effect_sizes": self.effect_sizes,
            "time_matched": self.time_matched,
            "coverage": self.coverage,
            "inventory": self.inventory,
        }


# --- Running the grid -----------------------------------------------------------------------


def without_early_finals(metrics: ErrorMetrics, max_days: int) -> ErrorMetrics:
    """``metrics`` with the final polls fielded more than ``max_days`` before the vote no
    longer marked final, so that their house drops out of M-2.5/M-2.6 in that election."""
    entities, polls = metrics.entities.copy(), metrics.polls.copy()
    for frame in (entities, polls):
        early = frame["final_poll"] & (frame["days_before"].astype(float) > max_days)
        frame.loc[early, "final_poll"] = False
    return ErrorMetrics(entities, polls)


class _Runner:
    """Runs variations, reusing the prepared data and M-3 results of equal configurations."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self._prepared: dict[str, Prepared] = {}
        self._effects: dict[tuple[str, str], pd.DataFrame] = {}
        self._herding: dict[tuple[str, str], pd.DataFrame] = {}

    def prepared(self, config: MethodologyConfig) -> Prepared:
        key = repr(config)
        if key not in self._prepared:
            self._prepared[key] = prepare(self.data_dir, config)
        return self._prepared[key]

    def effects(self, prepared: Prepared, config: MarketConfig) -> pd.DataFrame:
        key = (repr(prepared.config), repr(config))
        if key not in self._effects:
            self._effects[key] = campaign_house_effects(campaign_rows(prepared, config), config)
        return self._effects[key]

    def herding(self, prepared: Prepared, config: MarketConfig) -> pd.DataFrame:
        key = (repr(prepared.config), repr(config))
        if key not in self._herding:
            self._herding[key] = herding_ratios(
                herding_input(prepared, config), prepared.config, config
            )
        return self._herding[key]

    def run(self, variation: Variation) -> Run:
        prepared = self.prepared(variation.methodology)
        metrics = compute_errors(prepared, variation.zero_floor)
        if variation.max_final_days is not None:
            metrics = without_early_finals(metrics, variation.max_final_days)
        significance = compute_significance(
            metrics,
            prepared.config,
            weighting=variation.weighting,
            attribution=variation.attribution,
            rounds=variation.rounds,
            nominations=prepared.nominations,
        )
        return Run(
            variation=variation,
            prepared=prepared,
            metrics=metrics,
            relative=compute_relative(metrics, variation.weighting),
            significance=significance,
            effects=self.effects(prepared, variation.market),
            herding=self.herding(prepared, variation.market),
        )


# --- Tables ---------------------------------------------------------------------------------


def _rankings(run: Run) -> pd.DataFrame:
    ra = run.relative.relative_accuracy[
        ["election_id", "pollster_id", "poll_id", "days_before", "k_common", "mae_common", "ra"]
    ]
    finals = run.metrics.final_polls[["poll_id", "k", "mae", "b", "b_undefined"]]
    table = ra.merge(finals, on="poll_id", how="left")
    table["n_elections"] = 1
    overall = table.groupby("pollster_id", sort=True).agg(
        n_elections=("election_id", "size"),
        mae=("mae", "mean"),
        mae_common=("mae_common", "mean"),
        ra=("ra", "mean"),
        b=("b", "mean"),
    )
    overall = overall.reset_index().assign(election_id=ALL_ELECTIONS)
    table = pd.concat([table, overall], ignore_index=True)
    for metric, _ in RANK_METRICS:
        table[f"rank_{metric}"] = table.groupby("election_id")[metric].rank(method="min")
    table["variation_id"] = run.variation.variation_id
    for column in RANKING_COLUMNS:
        if column not in table.columns:
            table[column] = pd.NA
    return table[list(RANKING_COLUMNS)]


def _house_effects(run: Run) -> pd.DataFrame:
    he = run.relative.house_effects
    out = he[["election_id", "pollster_id", "entity_id", "e", "n_ref_houses", "market_e", "he"]]
    return out.assign(variation_id=run.variation.variation_id)


def _campaign_effects(run: Run) -> pd.DataFrame:
    columns = ["election_id", "pollster_id", "entity_id", "che", "se", "ci90_low", "ci90_high"]
    columns += ["n_polls", "n_evaluated", "status"]
    return run.effects[columns].assign(variation_id=run.variation.variation_id)


def _tests(run: Run) -> pd.DataFrame:
    return run.significance.tests.assign(
        variation_id=run.variation.variation_id,
        attribution=run.variation.attribution,
        rounds=run.variation.rounds,
    )


def _herding(run: Run) -> pd.DataFrame:
    return run.herding.assign(variation_id=run.variation.variation_id)[
        ["variation_id", *HERDING_COLUMNS]
    ]


def _unit_key(frame: pd.DataFrame) -> pd.Series:
    return frame["election_id"] + "/" + frame["pollster_id"] + "/" + frame["entity_id"]


def herding_stability(herding: pd.DataFrame) -> pd.DataFrame:
    """Per variation: how many units are evaluated and flagged, and what differs from baseline.

    Implements the herding rule of :data:`RULES`. ``herding`` is the long table of
    :func:`_herding` (``variation_id`` and the M-3.4 columns). ``evaluated_added`` /
    ``evaluated_dropped`` list the units evaluated only in the variation / only in the
    baseline, ``flag_added`` / ``flag_removed`` those flagged only there, and
    ``max_abs_d_ratio`` the largest change of the ratio of a unit evaluated in both
    (``d_ratio_at``). ``changed`` is true when anything differs from the baseline.
    """
    table = herding.assign(unit=_unit_key(herding))
    evaluated = table[table["status"] == HERDING_OK]

    def flagged(rows: pd.DataFrame) -> set[str]:
        return set(rows.loc[rows["flag"].fillna(False).astype(bool), "unit"])

    base = evaluated[evaluated["variation_id"] == BASELINE]
    base_units, base_flagged = set(base["unit"]), flagged(base)
    base_ratio = base.set_index("unit")["ratio"].astype(float)
    records = []
    for variation, rows in table.groupby("variation_id", sort=False):
        ok = rows[rows["status"] == HERDING_OK]
        units, flags = set(ok["unit"]), flagged(ok)
        delta = (ok.set_index("unit")["ratio"].astype(float) - base_ratio).dropna()
        largest = float(delta.abs().max()) if not delta.empty else 0.0
        where = str(delta.abs().idxmax()) if largest > HERDING_TOLERANCE else ""
        added, dropped = sorted(units - base_units), sorted(base_units - units)
        flag_added, flag_removed = sorted(flags - base_flagged), sorted(base_flagged - flags)
        records.append(
            {
                "variation_id": variation,
                "n_units": len(rows),
                "n_evaluated": len(ok),
                "n_flagged": len(flags),
                "min_ratio": float(ok["ratio"].astype(float).min()) if len(ok) else math.nan,
                "evaluated_added": ";".join(added),
                "evaluated_dropped": ";".join(dropped),
                "flag_added": ";".join(flag_added),
                "flag_removed": ";".join(flag_removed),
                "max_abs_d_ratio": largest,
                "d_ratio_at": where,
                "changed": bool(added or dropped or flag_added or flag_removed)
                or largest > HERDING_TOLERANCE,
            }
        )
    return pd.DataFrame.from_records(records, columns=list(HERDING_STABILITY_COLUMNS))


def _order(frame: pd.DataFrame, metric: str, houses: Iterable[str] | None = None) -> list[str]:
    rows = frame.dropna(subset=[metric])
    if houses is not None:
        rows = rows[rows["pollster_id"].isin(set(houses))]
    ordered = sorted(
        zip(rows[metric].astype(float), rows["pollster_id"], strict=True),
        key=lambda pair: (round(pair[0], 9), pair[1]),
    )
    return [house for _, house in ordered]


def rank_stability(rankings: pd.DataFrame) -> pd.DataFrame:
    """Per (election or ``all``, metric): the baseline order and the variations that change it.

    Implements the ranking rule of :data:`RULES`: only houses present in both runs are
    compared, so a house that drops out of a variation does not by itself change the order.
    """
    records = []
    base = rankings[rankings["variation_id"] == BASELINE]
    elections = [e for e in sorted(set(base["election_id"])) if e != ALL_ELECTIONS]
    for election in [*elections, ALL_ELECTIONS]:
        base_rows = base[base["election_id"] == election]
        others = rankings[
            (rankings["election_id"] == election) & (rankings["variation_id"] != BASELINE)
        ]
        for metric, label in RANK_METRICS:
            base_order = _order(base_rows, metric)
            if len(base_order) < 2:
                continue
            changes = []
            for variation_id, rows in others.groupby("variation_id", sort=False):
                order = _order(rows, metric)
                common = set(base_order) & set(order)
                if len(common) < 2:
                    continue
                if _order(base_rows, metric, common) != _order(rows, metric, common):
                    changes.append(f"{variation_id}: {' < '.join(order)}")
            records.append(
                {
                    "election_id": election,
                    "metric": metric,
                    "metric_label": label,
                    "baseline_order": " < ".join(base_order),
                    "stable": not changes,
                    "changed_by": " | ".join(changes),
                }
            )
    return pd.DataFrame.from_records(
        records,
        columns=["election_id", "metric", "metric_label", "baseline_order", "stable", "changed_by"],
    )


def _sign(value: float) -> int:
    if value > SIGN_DEAD_BAND:
        return 1
    if value < -SIGN_DEAD_BAND:
        return -1
    return 0


def sign_stability(frame: pd.DataFrame, value: str) -> pd.DataFrame:
    """Per (election, house, entity) present in the baseline: the sign rule of :data:`RULES`.

    ``frame`` is a long table with ``variation_id``, ``election_id``, ``pollster_id``,
    ``entity_id`` and the column ``value``. The common "others" is left out.
    """
    keys = ["election_id", "pollster_id", "entity_id"]
    rows = frame[(frame["entity_id"] != OTHERS) & frame[value].notna()]
    base = rows[rows["variation_id"] == BASELINE].set_index(keys)[value]
    records = []
    for key, group in rows.groupby(keys, sort=True):
        if key not in base.index:
            continue
        baseline = float(base.loc[key])
        values = group[value].astype(float)
        signs = {_sign(v) for v in values}
        reference = 1 if baseline >= 0 else -1
        flipped = [
            f"{vid} ({v:+.2f})"
            for vid, v in zip(group["variation_id"], values, strict=True)
            if _sign(v) == -reference
        ]
        records.append(
            {
                "election_id": key[0],
                "pollster_id": key[1],
                "entity_id": key[2],
                "baseline": baseline,
                "min": float(values.min()),
                "max": float(values.max()),
                "n_variations": len(values),
                "unstable": {1, -1} <= signs,
                "opposite_sign_in": "; ".join(flipped),
            }
        )
    columns = [*keys, "baseline", "min", "max", "n_variations", "unstable", "opposite_sign_in"]
    return pd.DataFrame.from_records(records, columns=columns)


def cross_test_stability(tests: pd.DataFrame) -> pd.DataFrame:
    """Per (house, entity) tested in the baseline or in any variation: the test rule."""
    keys = ["pollster_id", "lean_id"]
    tested = tests[tests["status"] == STATUS_TESTED]
    base = tests[tests["variation_id"] == BASELINE].set_index(keys)
    records = []
    variations = list(dict.fromkeys(tests["variation_id"]))
    for key in sorted(set(map(tuple, tested[keys].to_numpy()))):
        rows = tests[(tests["pollster_id"] == key[0]) & (tests["lean_id"] == key[1])]
        by_variation = rows.set_index("variation_id")
        base_row = base.loc[key] if key in base.index else None
        base_tested = base_row is not None and base_row["status"] == STATUS_TESTED
        base_sign = _sign(float(base_row["mean_he"])) if base_row is not None else 0
        changed = []
        for variation_id in variations:
            if variation_id == BASELINE:
                continue
            if variation_id not in by_variation.index:
                if base_tested:
                    changed.append(f"{variation_id}: no house effect")
                continue
            row = by_variation.loc[variation_id]
            is_tested = row["status"] == STATUS_TESTED
            sign = _sign(float(row["mean_he"]))
            if is_tested != base_tested:
                state = "tested" if is_tested else f"{int(row['n_elections'])} election(s)"
                changed.append(f"{variation_id}: {state}")
            elif base_sign and sign == -base_sign:
                changed.append(f"{variation_id}: mean he {float(row['mean_he']):+.2f}")
        flagged = rows[(rows["status"] == STATUS_TESTED) & rows["two_house_elections"].ne("")]
        two_house = [
            f"{vid}: {elections.replace(';', ', ')}"
            for vid, elections in zip(
                flagged["variation_id"], flagged["two_house_elections"], strict=True
            )
        ]
        records.append(
            {
                "pollster_id": key[0],
                "lean_id": key[1],
                "baseline_status": "-" if base_row is None else base_row["status"],
                "baseline_mean_he": math.nan if base_row is None else float(base_row["mean_he"]),
                "baseline_t_p": math.nan if base_row is None else float(base_row["t_p"]),
                "baseline_t_q": math.nan if base_row is None else float(base_row["t_q"]),
                "unstable": bool(changed),
                "changed_by": " | ".join(changed),
                "two_house_in": " | ".join(two_house),
            }
        )
    columns = [*keys, "baseline_status", "baseline_mean_he", "baseline_t_p", "baseline_t_q"]
    return pd.DataFrame.from_records(
        records, columns=[*columns, "unstable", "changed_by", "two_house_in"]
    )


def effect_sizes(report_tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Per variation, the largest change from the baseline of ``RA``, ``MAE``, ``he``, ``che``.

    ``report_tables`` holds ``rankings``, ``house_effects`` and ``campaign_effects`` (long
    form). Rows are matched on (election, house) or (election, house, entity); the common
    "others" is left out. ``houses_dropped`` lists the (election, house) pairs of the baseline
    without a final poll in the variation.
    """
    rankings = report_tables["rankings"]
    rankings = rankings[rankings["election_id"] != ALL_ELECTIONS]
    he = report_tables["house_effects"]
    he = he[he["entity_id"] != OTHERS]
    che = report_tables["campaign_effects"]
    che = che[che["entity_id"] != OTHERS]

    def largest(frame: pd.DataFrame, keys: list[str], value: str, variation: str) -> tuple:
        base = frame[frame["variation_id"] == BASELINE].set_index(keys)[value]
        other = frame[frame["variation_id"] == variation].set_index(keys)[value]
        delta = (other - base.reindex(other.index)).astype(float).dropna()
        if delta.empty:
            return math.nan, ""
        where = delta.abs().idxmax()
        if abs(float(delta.loc[where])) < 1e-9:
            return 0.0, ""
        label = where if isinstance(where, str) else "/".join(str(part) for part in where)
        return float(abs(delta.loc[where])), label

    records = []
    for variation in dict.fromkeys(rankings["variation_id"]):
        if variation == BASELINE:
            continue
        pair = ["election_id", "pollster_id"]
        triple = [*pair, "entity_id"]
        ra, ra_at = largest(rankings, pair, "ra", variation)
        mae, mae_at = largest(rankings, pair, "mae", variation)
        b, b_at = largest(rankings, pair, "b", variation)
        he_max, he_at = largest(he, triple, "he", variation)
        che_max, che_at = largest(che, triple, "che", variation)
        base_pairs = set(
            map(tuple, rankings.loc[rankings["variation_id"] == BASELINE, pair].values)
        )
        var_pairs = set(
            map(tuple, rankings.loc[rankings["variation_id"] == variation, pair].values)
        )
        dropped = sorted(base_pairs - var_pairs)
        records.append(
            {
                "variation_id": variation,
                "max_abs_d_ra": ra,
                "d_ra_at": ra_at,
                "max_abs_d_mae": mae,
                "d_mae_at": mae_at,
                "max_abs_d_b": b,
                "d_b_at": b_at,
                "max_abs_d_he": he_max,
                "d_he_at": he_at,
                "max_abs_d_che": che_max,
                "d_che_at": che_at,
                "houses_dropped": "; ".join(f"{h} ({e})" for e, h in dropped),
            }
        )
    return pd.DataFrame.from_records(records)


def time_matched_effects(run: Run) -> pd.DataFrame:
    """The final poll of each house against the other houses' campaign market at its own date.

    The "same-period" option for final polls fielded long before the vote (T-022 Follow-ups):
    the M-3.2 deviation of the final poll from the leave-one-house-out market (M-3.1) at its
    fieldwork end (:func:`house_deviations`), next to its M-2.5 house effect ``he``.
    """
    prepared = run.prepared
    config = run.variation.market
    deviations = house_deviations(campaign_rows(prepared, config), config)
    finals = set(prepared.polls.loc[prepared.polls["final_poll"], "poll_id"])
    rows = deviations[deviations["poll_id"].isin(finals)]
    keys = ["election_id", "pollster_id", "entity_id"]
    he = run.relative.house_effects[[*keys, "he"]]
    out = rows[[*keys, "poll_id", "days_before", "market_loho", "deviation", "evaluated"]]
    out = out.merge(he, on=keys, how="left")
    out = out[out["he"].notna() | out["deviation"].notna()]
    return out.sort_values(keys).reset_index(drop=True)


def _coverage(data_dir: Path, prepared: Prepared) -> tuple[pd.DataFrame, pd.DataFrame]:
    provenance = []
    inventory = []
    for path in sorted((data_dir / "polls").glob("*/polls.csv")):
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        provenance.append(frame[["poll_id", "verified"]])
    for path in sorted((data_dir / "polls").glob("*/inventory.csv")):
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        frame["pollster_id"] = path.parent.name
        # Rows of registered elections outside the analysis scope are left out (T-061); rows
        # without an election (excluded publications) stay.
        in_scope = frame["election_id"].map(prepared.config.in_analysis)
        inventory.append(frame[frame["election_id"].eq("") | in_scope])
    verified = (
        pd.concat(provenance, ignore_index=True)
        if provenance
        else pd.DataFrame(columns=["poll_id", "verified"])
    )
    polls = prepared.polls.merge(verified, on="poll_id", how="left")
    polls["is_verified"] = polls["verified"].eq("true")
    finals = polls[polls["final_poll"]].set_index(["election_id", "pollster_id"])
    coverage = (
        polls.groupby(["election_id", "pollster_id"], sort=True)
        .agg(
            polls=("poll_id", "size"),
            verified=("is_verified", "sum"),
            eligible=("eligible", "sum"),
            in_window=("in_window", "sum"),
        )
        .reset_index()
    )
    keys = list(zip(coverage["election_id"], coverage["pollster_id"], strict=True))
    coverage["final_days_before"] = [
        finals.loc[key, "days_before"] if key in finals.index else pd.NA for key in keys
    ]
    coverage["final_target_scope"] = [
        finals.loc[key, "target_scope"] if key in finals.index else "" for key in keys
    ]
    coverage["final_verified"] = [
        bool(finals.loc[key, "is_verified"]) if key in finals.index else pd.NA for key in keys
    ]
    if inventory:
        found = pd.concat(inventory, ignore_index=True)
        counts = (
            found.groupby(["election_id", "pollster_id", "status"]).size().unstack(fill_value=0)
        )
        for status in ("verified", "excluded"):
            if status not in counts.columns:
                counts[status] = 0
        pending = [c for c in counts.columns if c not in ("verified", "excluded")]
        table = pd.DataFrame(
            {
                "found": counts.sum(axis=1),
                "verified": counts["verified"],
                "excluded": counts["excluded"],
                "pending": counts[pending].sum(axis=1) if pending else 0,
            }
        ).reset_index()
    else:
        table = pd.DataFrame(
            columns=["election_id", "pollster_id", "found", "verified", "excluded", "pending"]
        )
    return coverage, table


def _pollster_names(data_dir: Path) -> dict[str, str]:
    path = data_dir / "registry" / "pollsters.csv"
    if not path.exists():
        return {}
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    return dict(zip(frame["pollster_id"], frame["short_name"], strict=True))


def build_report(
    data_dir: Path,
    grid: Sequence[Variation] | None = None,
    campaign_grid: Sequence[CampaignVariation] | None = None,
    *,
    phase4: bool = True,
    build_dir: Path | None = None,
) -> Report:
    """Run the baseline and every variation of ``grid`` (default :func:`sensitivity_grid`),
    and the M-3.5 grid ``campaign_grid`` (default
    :func:`~sondaje.metrics.accuracy_sensitivity.campaign_grid`).

    With ``phase4`` (default), also compute the bias model, herding, convergence and trust score
    of sections 9 to 12 at the defaults (:func:`sondaje.report_phase4.compute_phase4`).
    ``build_dir`` is where ``bayes --sensitivity`` wrote its prior-sensitivity table, if it did;
    without it that table is not part of the report.
    """
    grid = tuple(grid) if grid is not None else sensitivity_grid()
    if not grid or grid[0].variation_id != BASELINE:
        raise ValueError(f"the grid must start with the {BASELINE!r} variation")
    runner = _Runner(data_dir)
    runs = [runner.run(variation) for variation in grid]
    sensitivity = run_campaign_grid(runner.prepared, campaign_grid)
    baseline = runs[0]
    variations = pd.DataFrame(
        [
            {
                "variation_id": v.variation_id,
                "parameter": v.parameter,
                "value": v.value,
                "affects": v.affects,
            }
            for v in grid
        ]
    )
    rankings = pd.concat([_rankings(run) for run in runs], ignore_index=True)
    house_effects = pd.concat([_house_effects(run) for run in runs], ignore_index=True)
    campaign = pd.concat([_campaign_effects(run) for run in runs], ignore_index=True)
    tests = pd.concat([_tests(run) for run in runs], ignore_index=True)
    herding = pd.concat([_herding(run) for run in runs], ignore_index=True)
    defined = campaign[campaign["status"] != STATUS_NO_REFERENCE]
    coverage, inventory = _coverage(data_dir, baseline.prepared)
    detail = None
    if phase4:
        from sondaje.report_phase4 import compute_phase4

        detail = compute_phase4(
            baseline,
            data_dir,
            build_dir,
            lambda days: runner.prepared(replace(baseline.prepared.config, window_days=days)),
        )
    report = Report(
        variations=variations,
        rankings=rankings,
        house_effects=house_effects,
        campaign_effects=campaign,
        tests=tests,
        herding=herding,
        rank_stability=rank_stability(rankings),
        he_stability=sign_stability(house_effects, "he"),
        che_stability=sign_stability(defined, "che"),
        test_stability=cross_test_stability(tests),
        herding_stability=herding_stability(herding),
        effect_sizes=effect_sizes(
            {"rankings": rankings, "house_effects": house_effects, "campaign_effects": campaign}
        ),
        time_matched=time_matched_effects(baseline),
        coverage=coverage,
        inventory=inventory,
        baseline=baseline,
        pollster_names=_pollster_names(data_dir),
        campaign=sensitivity,
        phase4=detail,
    )
    return replace(report, markdown=render_markdown(report))


# --- Markdown -------------------------------------------------------------------------------


def _cell(value: object, spec: str = "") -> str:
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return "-"
    if spec and isinstance(value, (int, float)):
        return format(value, spec)
    return str(value).replace("|", "\\|")


def _md_table(frame: pd.DataFrame, formats: dict[str, str] | None = None) -> str:
    formats = formats or {}
    header = "| " + " | ".join(str(c) for c in frame.columns) + " |"
    rule = "|" + "|".join("---" for _ in frame.columns) + "|"
    lines = [header, rule]
    for row in frame.itertuples(index=False):
        cells = [
            _cell(value, formats.get(column, ""))
            for column, value in zip(frame.columns, row, strict=True)
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def _pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "-"


def _pivot(
    frame: pd.DataFrame, value: str, fmt: Callable[[pd.DataFrame], str], entities: list[str]
) -> pd.DataFrame:
    present = set(frame["entity_id"])
    houses = sorted(set(frame["pollster_id"]))
    cells = pd.DataFrame({"house": houses})
    for entity in entities:
        if entity in present:
            cells[entity] = [
                fmt(frame[(frame["pollster_id"] == house) & (frame["entity_id"] == entity)])
                for house in houses
            ]
    return cells.rename(columns={OTHERS: "others"})


def _entities_in_order(frame: pd.DataFrame) -> list[str]:
    named = frame[frame["entity_id"] != OTHERS]
    if "r" in named.columns:
        order = named.groupby("entity_id")["r"].mean().sort_values(ascending=False).index
    else:
        order = sorted(set(named["entity_id"]))
    entities = list(order)
    if (frame["entity_id"] == OTHERS).any():
        entities.append(OTHERS)
    return entities


def _limitations(report: Report) -> list[str]:
    run = report.baseline
    polls = run.prepared.polls
    sets = run.relative.comparison_sets
    coverage = report.coverage
    elections = list(sets["election_id"])
    houses = sorted(set(polls["pollster_id"]))
    n_polls = len(polls)
    n_verified = int(coverage["verified"].sum())
    eligible = polls[polls["eligible"]]
    finals = polls[polls["final_poll"]]
    n_sample = int((eligible["n_method"] == "sample_size").sum())
    per_election = ", ".join(
        f"`{row.election_id}` {row.n_houses}" for row in sets.itertuples(index=False)
    )
    unverified = coverage.groupby("pollster_id")[["polls", "verified"]].sum()
    unverified_text = ", ".join(
        f"{house} {int(row.verified)}/{int(row.polls)}" for house, row in unverified.iterrows()
    )
    pending = int(report.inventory["pending"].sum()) if not report.inventory.empty else 0
    tests = run.significance.tests
    n_tested = int((tests["status"] == STATUS_TESTED).sum())
    two_house = sets[sets["n_houses"] == 2]["election_id"].tolist()
    head_to_head = sets[sets["k_common"] == 2]["election_id"].tolist()
    annulled = sorted(set(polls.loc[polls["election_status"] == "annulled", "election_id"]))
    lines = [
        f"**Sample of elections.** {len(elections)} elections ({', '.join(elections)}). Each "
        "round of a presidential election counts as a separate unit (M-1.6, owner decision "
        "2026-11-28), although two rounds of one election are two weeks apart and polled by "
        "the same houses, so their errors are unlikely to be independent.",
        f"**Houses.** {len(houses)} pollsters ({', '.join(houses)}; ADR-0012). Houses with a "
        f"final poll per election: {per_election}. A house effect is measured against the other "
        "houses of the dataset only (M-2.8, I-013), so it is relative to 1 to 3 other houses, "
        "not to the whole industry.",
        f"**Data coverage.** {n_polls} polls recorded, {len(eligible)} eligible for the "
        f"metrics, {int(polls['in_window'].sum())} inside the {run.prepared.config.window_days}"
        f"-day accuracy window, {len(finals)} final polls (one per house and election). "
        f"{pending} publication(s) in the inventories are not yet processed. Coverage per "
        "house and election is in section 2.",
        f"**Verified polls.** {n_verified} of {n_polls} polls ({_pct(n_verified, n_polls)}) "
        f"are marked `verified` against the original publication; by house: {unverified_text}. "
        "Unverified values come from media reports of the poll and may contain transcription "
        "or reporting differences.",
        f"**Sample sizes.** {n_sample} of {len(eligible)} eligible polls publish only the total "
        "sample size (`n_method = sample_size`), which overstates the number of respondents "
        "behind the vote shares: their sampling errors are understated and their z-scores "
        "overstated (M-1.1 OI-5, M-4.1).",
        f"**Significance is preliminary** ([ADR-0007](../decisions/0007-mvp-scope.md)). Each "
        f"(house, election) is one unit (M-1.6), so no house has more than {len(elections)} "
        f"units; {n_tested} of {len(tests)} (house, entity) combinations reach the "
        f"{MIN_ELECTIONS} units a test needs. With {PRELIMINARY_MAX_ELECTIONS} units a "
        "two-sided sign test cannot give a p-value below 0.25, and a t-test has 2 degrees of "
        "freedom. Benjamini-Hochberg q-values are shown next to the p-values.",
    ]
    if annulled:
        lines.append(
            f"**Annulled round** ({', '.join(annulled)}; registry status `annulled`): the "
            "Constitutional Court annulled the whole 2024 presidential electoral process "
            "(decision no. 32 of 6 December 2024). Its polls are compared with the official "
            "count of the votes cast, as for any round, and it is in every descriptive section; "
            "it is in no input of the trust score of section 12 (`graded_elections`, "
            "[ADR-0020](../decisions/0020-annulled-election-in-analysis.md)), whose variant G1 "
            "grades it. A house's error on it is a deviation from the count, not a finding "
            "about the annulment."
        )
    if two_house:
        lines.append(
            f"**Two-house elections** ({', '.join(two_house)}): {TWO_HOUSE_NOTE} They stay in "
            "the tests and are flagged (owner decision 2026-11-28)."
        )
    if head_to_head:
        lines.append(
            f"**Two-candidate rounds** ({', '.join(head_to_head)}): the two candidates' errors, "
            "and so their house effects, are mirror images of each other."
        )
    lines.append(
        "**Descriptive results.** Rankings and house effects describe systematic deviations "
        "of published polls from the result and from the other houses. A difference between "
        "houses can be sampling noise, and none of the figures says anything about a motive "
        "([ADR-0003](../decisions/0003-neutral-language.md))."
    )
    if report.phase4 is not None:
        herding = report.phase4.herding.ratios
        convergence = report.phase4.convergence.flags
        h_ok = herding[herding["status"] == "ok"]
        c_ok = convergence[convergence["status"] == "ok"]
        lines.append(
            f"**Phase 4 (sections 9 to 12).** The bias model, herding, convergence and the "
            f"trust score rest on the same {len(elections)} elections and are preliminary. "
            f"Herding is evaluable for {len(h_ok)} of {len(herding)} units "
            f"({_plural_houses(h_ok)}) and convergence for {len(c_ok)} of {len(convergence)} "
            f"({_plural_houses(c_ok)}); every other unit is `insufficient_data` with its "
            "reason, and nothing is imputed. The grades of section 12 are provisional and "
            "internal ([ADR-0007](../decisions/0007-mvp-scope.md), "
            "[ADR-0010](../decisions/0010-grades-and-card-framing.md))."
        )
    return lines


def _plural_houses(frame: pd.DataFrame) -> str:
    n = frame["pollster_id"].nunique()
    return f"{n} house{'' if n == 1 else 's'}"


def _key_figures(report: Report) -> list[str]:
    run = report.baseline
    lines = []
    ra = run.relative.relative_accuracy
    for election, rows in ra.groupby("election_id", sort=True):
        if len(rows) < 2:
            continue
        ordered = rows.sort_values(["mae_common", "pollster_id"])
        best, worst = ordered.iloc[0], ordered.iloc[-1]
        lines.append(
            f"`{election}`: on the common comparison set the final poll closest to the result "
            f"was {best['pollster_id']} (MAE {best['mae_common']:.2f} pp, "
            f"{best['days_before']} days out), the furthest {worst['pollster_id']} "
            f"(MAE {worst['mae_common']:.2f} pp, {worst['days_before']} days out)."
        )
    he = run.relative.house_effects
    named = he[(he["entity_id"] != OTHERS) & he["he"].notna()]
    if not named.empty:
        top = named.loc[named["he"].abs().idxmax()]
        direction = "higher" if top["he"] > 0 else "lower"
        lines.append(
            f"Largest final-poll house effect: {top['pollster_id']} showed {top['entity_id']} "
            f"~{abs(top['he']):.1f} pp {direction} than the other houses did, relative to the "
            f"result (`{top['election_id']}`, he = {top['he']:+.2f} pp)."
        )
    stability = report.rank_stability
    ra_rows = stability[stability["metric"] == "ra"]
    lines.append(
        f"Rankings by relative accuracy: {int(ra_rows['stable'].sum())} of {len(ra_rows)} "
        "stable across the grid (per election and the cross-election mean)."
    )
    he_stab = report.he_stability
    lines.append(
        f"Final-poll house effect signs: {int(he_stab['unstable'].sum())} of {len(he_stab)} "
        "unstable across the grid; campaign house effect signs: "
        f"{int(report.che_stability['unstable'].sum())} of {len(report.che_stability)}."
    )
    tests = run.significance.tests
    tested = tests[tests["status"] == STATUS_TESTED]
    if tested.empty:
        lines.append("No (house, entity) combination reaches 3 elections: nothing is tested.")
    else:
        lines.append(
            f"{len(tested)} (house, entity) combinations tested (preliminary); smallest t-test "
            f"q-value {tested['t_q'].min():.2f}, smallest sign-test p-value "
            f"{tested['sign_p'].min():.2f} (floor 0.25 with 3 elections)."
        )
    if report.phase4 is not None:
        from sondaje.report_phase4 import key_figures

        lines.extend(key_figures(report))
    return lines


def _fmt_signed(rows: pd.Series | pd.DataFrame, column: str) -> str:
    if len(rows) == 0 or pd.isna(rows[column].iloc[0]):
        return "-"
    return f"{float(rows[column].iloc[0]):+.2f}"


def _section_coverage(report: Report) -> str:
    out = io.StringIO()
    table = report.coverage.rename(
        columns={
            "election_id": "election",
            "pollster_id": "house",
            "in_window": "in window",
            "final_days_before": "final poll: days before",
            "final_target_scope": "final poll: target",
            "final_verified": "final poll: verified",
        }
    )
    out.write(
        "Polls recorded per election and house (`polls`), of which marked `verified`, "
        "eligible for the metrics (M-1.3, M-1.7), and inside the accuracy window, with the "
        "final poll used in the comparisons between houses.\n\n"
    )
    out.write(_md_table(table))
    if not report.inventory.empty:
        out.write(
            "\nPublications found in each house's inventory: `verified` (recorded as polls), "
            "`excluded` (no voting-intention topline for the election, or a duplicate), and "
            "`pending` (found but not yet processed).\n\n"
        )
        out.write(
            _md_table(
                report.inventory.replace({"election_id": {"": "(no election)"}}).rename(
                    columns={"election_id": "election", "pollster_id": "house"}
                )
            )
        )
    names = report.pollster_names
    houses = sorted(set(report.coverage["pollster_id"]))
    legend = ", ".join(f"`{h}` = {names.get(h, h)}" for h in houses)
    out.write(f"\nHouses: {legend}.\n")
    return out.getvalue()


def _section_accuracy(report: Report) -> str:
    out = io.StringIO()
    rankings = report.rankings
    base = rankings[rankings["variation_id"] == BASELINE]
    out.write(
        "Final poll of each house (M-1.3). `MAE` is on the poll's own comparison set (M-2.2, "
        "`k` entities); `MAE common` on the common set of the election (M-2.8, `k common`); "
        "`RA` is `MAE common` minus the median of the other houses (M-2.6; negative: closer "
        "to the result than the others); `B` is the log-odds accuracy (M-2.4). Errors in pp; "
        "rank 1 is closest to the result.\n\n"
    )
    for election, rows in base[base["election_id"] != ALL_ELECTIONS].groupby(
        "election_id", sort=True
    ):
        out.write(f"**{election}**\n\n")
        rows = rows.sort_values(["rank_ra", "pollster_id"])
        table = pd.DataFrame(
            {
                "house": rows["pollster_id"],
                "days before": rows["days_before"],
                "k": rows["k"],
                "MAE": rows["mae"],
                "k common": rows["k_common"],
                "MAE common": rows["mae_common"],
                "RA": rows["ra"],
                "B": rows["b"],
                "rank RA": rows["rank_ra"],
                "rank MAE": rows["rank_mae"],
            }
        )
        formats = {"MAE": ".2f", "MAE common": ".2f", "RA": "+.2f", "B": ".3f"}
        formats.update({"rank RA": ".0f", "rank MAE": ".0f", "days before": ".0f", "k": ".0f"})
        out.write(_md_table(table, formats) + "\n")
    overall = base[base["election_id"] == ALL_ELECTIONS].sort_values(["rank_ra", "pollster_id"])
    out.write(
        "**Across elections** (unweighted mean over the elections each house covers; "
        "descriptive only, because how to aggregate `RA` across elections is still open, "
        "T-043, and a house with one election is compared on that election alone)\n\n"
    )
    table = pd.DataFrame(
        {
            "house": overall["pollster_id"],
            "elections": overall["n_elections"],
            "mean MAE": overall["mae"],
            "mean MAE common": overall["mae_common"],
            "mean RA": overall["ra"],
            "rank RA": overall["rank_ra"],
            "rank MAE": overall["rank_mae"],
        }
    )
    formats = {"mean MAE": ".2f", "mean MAE common": ".2f", "mean RA": "+.2f"}
    formats.update({"rank RA": ".0f", "rank MAE": ".0f", "elections": ".0f"})
    out.write(_md_table(table, formats))
    return out.getvalue()


def _section_house_effects(report: Report) -> str:
    out = io.StringIO()
    run = report.baseline
    he = run.relative.house_effects
    sets = run.relative.comparison_sets.set_index("election_id")
    out.write(
        "Relative house effect `he` of each final poll (M-2.5): the house's signed error minus "
        "the recency-weighted mean error of the other houses' final polls, on the common "
        "comparison set (M-2.8), in pp. Positive: the house showed the entity higher than the "
        'other houses did, relative to the result. `others` is the common "others" '
        "bucket.\n\n"
    )
    for election, rows in he.groupby("election_id", sort=True):
        spec = sets.loc[election]
        flag = ""
        if int(spec["n_houses"]) == 2:
            flag = f" — two houses: {TWO_HOUSE_NOTE}"
        out.write(f"**{election}** ({int(spec['n_houses'])} houses){flag}\n\n")
        entities = _entities_in_order(rows)
        table = _pivot(rows, "he", lambda r: _fmt_signed(r, "he"), entities)
        out.write(_md_table(table) + "\n")
        merged = str(spec["merged_entities"] or "")
        if merged:
            out.write(f'Merged into the common "others": {merged.replace(";", ", ")}.\n\n')
    return out.getvalue()


def _section_campaign(report: Report) -> str:
    out = io.StringIO()
    effects = report.baseline.effects
    out.write(
        "Campaign house effect `che` (M-3.2): the mean deviation of a house's campaign polls "
        "(up to 120 days before the vote) from the market average of the other houses at the "
        "same dates, in pp, with its 90% interval. `*`: fewer than 3 evaluated polls "
        "(`few_polls`); `-`: no other house polled at the same time.\n\n"
    )

    def fmt(rows: pd.DataFrame) -> str:
        if len(rows) == 0 or pd.isna(rows["che"].iloc[0]):
            return "-"
        row = rows.iloc[0]
        star = "*" if row["status"] == STATUS_FEW_POLLS else ""
        return f"{row['che']:+.1f}{star} [{row['ci90_low']:+.1f}, {row['ci90_high']:+.1f}]"

    for election, rows in effects.groupby("election_id", sort=True):
        out.write(f"**{election}**\n\n")
        entities = sorted(set(rows["entity_id"]) - {OTHERS})
        r = report.baseline.metrics.entities
        shares = r[r["election_id"] == election].groupby("entity_id")["r"].mean()
        entities = sorted(entities, key=lambda e: (-float(shares.get(e, 0.0)), e))
        if (rows["entity_id"] == OTHERS).any():
            entities.append(OTHERS)
        out.write(_md_table(_pivot(rows, "che", fmt, entities)) + "\n")
    return out.getvalue()


def _section_significance(report: Report) -> str:
    out = io.StringIO()
    result = report.baseline.significance
    z = result.z_scores
    finals = z[z["final_poll"] & (z["z_status"] == Z_OK)]
    outside = int((finals["z"].abs() > Z_BAND).sum())
    out.write(
        f"**M-4.1 sampling z-scores.** {outside} of {len(finals)} (final poll, entity) errors "
        f"lie outside the 95% sampling band (|z| > {Z_BAND}), with `deff` = {result.deff:g}. "
        "Because `n` is overstated for most polls (section 1), this count is an upper bound. "
        "Errors this large are common in election polling: they show that sampling error "
        "alone does not explain the final-poll errors, not which house deviates.\n\n"
    )
    tests = result.tests
    tested = tests[tests["status"] == STATUS_TESTED]
    out.write(
        f"**M-4.2 / M-4.3 across elections** (preliminary; entities identified by the party "
        f"that nominated the candidate; presidential rounds as separate units). {len(tested)} "
        f"of {len(tests)} (house, entity) combinations have the {MIN_ELECTIONS} elections a "
        "test needs; the others are listed as insufficient in `build/report/tests.csv`. "
        "`sign p min` is the smallest p-value the sign test can give; q is the "
        "Benjamini-Hochberg q-value over the tested combinations.\n\n"
    )
    if not tested.empty:
        table = pd.DataFrame(
            {
                "house": tested["pollster_id"],
                "entity": tested["lean_id"],
                "via": tested["entities"].str.replace(";", ", "),
                "elections": tested["n_elections"],
                "mean he": tested["mean_he"],
                "+/-": [
                    f"{p}/{m}"
                    for p, m in zip(tested["n_positive"], tested["n_negative"], strict=True)
                ],
                "sign p": tested["sign_p"],
                "sign q": tested["sign_q"],
                "sign p min": tested["sign_p_min"],
                "t": tested["t_stat"],
                "t p": tested["t_p"],
                "t q": tested["t_q"],
                "two-house": tested["two_house_elections"].replace("", "-"),
            }
        )
        formats = {"mean he": "+.2f", "t": "+.2f", "elections": ".0f"}
        formats.update(dict.fromkeys(("sign p", "sign q", "sign p min", "t p", "t q"), ".3f"))
        out.write(_md_table(table, formats))
        out.write(
            "\nA p-value or q-value above 0.05 means the house effects are consistent with "
            "sampling noise or that so few elections give the tests too little power; it is "
            "not evidence of no lean.\n"
        )
    return out.getvalue()


def _section_grid(report: Report) -> str:
    table = report.variations.rename(columns={"variation_id": "variation"})
    return (
        "One parameter at a time is changed from the defaults (not a full factorial). "
        "`affects` names the outputs the parameter can change; the others are identical to "
        "the baseline by construction.\n\n" + _md_table(table)
    )


def _section_rank_stability(report: Report) -> str:
    out = io.StringIO()
    table = report.rank_stability
    for metric, label in RANK_METRICS:
        rows = table[table["metric"] == metric]
        out.write(f"**By {label}**\n\n")
        view = pd.DataFrame(
            {
                "election": rows["election_id"],
                "baseline order (closest first)": rows["baseline_order"],
                "stable": rows["stable"].map({True: "stable", False: "**unstable**"}),
                "variations that change the order": rows["changed_by"].replace("", "-"),
            }
        )
        out.write(_md_table(view) + "\n")
    out.write(
        "**Order by variation** (closest first; `(2)`: only two houses, so the house effects "
        "are mirror images). Variations that cannot change M-2 (M-3 and M-4 only) are "
        "omitted.\n\n"
    )
    rankings = report.rankings
    affects = dict(
        zip(report.variations["variation_id"], report.variations["affects"], strict=True)
    )
    elections = [*sorted(set(rankings["election_id"]) - {ALL_ELECTIONS}), ALL_ELECTIONS]
    for metric, label in RANK_METRICS[:2]:
        records = []
        for variation, rows in rankings.groupby("variation_id", sort=False):
            if not str(affects.get(variation, "")).startswith("M-2"):
                continue
            record = {"variation": variation}
            for election in elections:
                subset = rows[rows["election_id"] == election]
                order = _order(subset, metric)
                suffix = " (2)" if election != ALL_ELECTIONS and len(subset) == 2 else ""
                record[election] = " < ".join(order) + suffix if order else "-"
            records.append(record)
        out.write(f"*{label}*\n\n")
        out.write(_md_table(pd.DataFrame.from_records(records)) + "\n")
    return out.getvalue()


def _section_effect_sizes(report: Report) -> str:
    table = report.effect_sizes
    columns: dict[str, pd.Series] = {"variation": table["variation_id"]}
    for name, value, where in (
        ("RA", "max_abs_d_ra", "d_ra_at"),
        ("MAE", "max_abs_d_mae", "d_mae_at"),
        ("B", "max_abs_d_b", "d_b_at"),
        ("he", "max_abs_d_he", "d_he_at"),
        ("che", "max_abs_d_che", "d_che_at"),
    ):
        moved = table[value].fillna(0.0) >= (0.0005 if name == "B" else 0.005)
        columns[name] = table[value]
        columns[f"{name} at"] = table[where].where(moved, "-")
    columns["houses dropped"] = table["houses_dropped"].replace("", "-")
    view = pd.DataFrame(columns)
    formats = dict.fromkeys(("RA", "MAE", "he", "che"), ".2f") | {"B": ".3f"}
    return (
        "Largest absolute change from the baseline of `RA` (M-2.6), `MAE` (M-2.2), `he` "
        "(M-2.5) and `che` (M-3.2), in pp, and of `B` (M-2.4, log-odds), and where it occurs "
        "(election/house or election/house/entity; named entities only). `0.00` means the "
        "parameter does not move that output on this data.\n\n" + _md_table(view, formats)
    )


def _section_early_finals(report: Report) -> str:
    out = io.StringIO()
    rankings = report.rankings
    finals = report.baseline.prepared.polls
    early = finals[finals["final_poll"] & (finals["days_before"].astype(float) > EARLY_FINAL_DAYS)]
    listed = ", ".join(
        f"{row.pollster_id} in `{row.election_id}` ({row.days_before} days)"
        for row in early.itertuples(index=False)
    )
    out.write(
        f"Final polls fielded more than {EARLY_FINAL_DAYS} days before the vote: "
        f"{listed or 'none'}. Such a poll carries the movement of opinion after its fieldwork "
        "in its own error (T-022 Follow-ups). Three treatments:\n\n"
        "1. **As-is** (baseline): compared like any final poll; in the other houses' "
        "reference its recency weight is small.\n"
        f"2. **Excluded** (`early-finals-excluded`): the house drops out of M-2.5/M-2.6 in that "
        f"election (the same final polls as a {EARLY_FINAL_DAYS}-day window).\n"
        "3. **Same period** (`time-matched`): each final poll is compared with the other "
        "houses' campaign market at its own fieldwork date (the M-3.2 deviation of that poll) "
        "instead of with the result. This measures a house effect, not accuracy, so it gives "
        "no ranking.\n\n"
    )
    stability = report.rank_stability
    rows = []
    for row in stability.itertuples(index=False):
        changes = [c for c in str(row.changed_by).split(" | ") if c]
        hit = [c for c in changes if c.startswith(("early-finals-excluded:", "window-21:"))]
        rows.append(
            {
                "election": row.election_id,
                "metric": row.metric,
                "as-is order": row.baseline_order,
                "excluded: order": next(
                    (
                        c.split(": ", 1)[1]
                        for c in changes
                        if c.startswith("early-finals-excluded:")
                    ),
                    _excluded_order(rankings, row.election_id, row.metric),
                ),
                "depends on the treatment": "yes" if hit else "no",
            }
        )
    out.write(_md_table(pd.DataFrame(rows)) + "\n")
    out.write(
        "`no` means that the order of the houses that remain is the same; the excluded "
        "house has no rank in that election, so its place there rests on its early poll "
        "alone.\n\n"
    )
    tm = report.time_matched
    if not tm.empty:
        out.write(
            "Final polls against the result (`he`, M-2.5) and against the other houses at the "
            "same dates (`same period`, M-3.2 deviation of the final poll), in pp; named "
            "entities only:\n\n"
        )
        view = tm[(tm["entity_id"] != OTHERS) & tm["he"].notna()]
        table = pd.DataFrame(
            {
                "election": view["election_id"],
                "house": view["pollster_id"],
                "days before": view["days_before"],
                "entity": view["entity_id"],
                "he": view["he"],
                "same period": view["deviation"],
            }
        )
        out.write(_md_table(table, {"he": "+.2f", "same period": "+.2f"}))
    return out.getvalue()


def _excluded_order(rankings: pd.DataFrame, election: str, metric: str) -> str:
    rows = rankings[
        (rankings["variation_id"] == "early-finals-excluded")
        & (rankings["election_id"] == election)
    ]
    order = _order(rows, metric)
    return " < ".join(order) if order else "-"


def _section_signs(report: Report) -> str:
    out = io.StringIO()
    for title, frame in (
        ("Final-poll house effects `he` (M-2.5)", report.he_stability),
        ("Campaign house effects `che` (M-3.2)", report.che_stability),
    ):
        unstable = frame[frame["unstable"]]
        out.write(
            f"**{title}**: {len(unstable)} of {len(frame)} (election, house, entity) signs are "
            "unstable.\n\n"
        )
        if unstable.empty:
            continue
        table = pd.DataFrame(
            {
                "election": unstable["election_id"],
                "house": unstable["pollster_id"],
                "entity": unstable["entity_id"],
                "baseline": unstable["baseline"],
                "min": unstable["min"],
                "max": unstable["max"],
                "opposite sign in": unstable["opposite_sign_in"],
            }
        )
        formats = {"baseline": "+.2f", "min": "+.2f", "max": "+.2f"}
        out.write(_md_table(table, formats) + "\n")
    return out.getvalue()


def _section_test_stability(report: Report) -> str:
    table = report.test_stability
    if table.empty:
        return "No (house, entity) combination is tested in any variation.\n"
    view = pd.DataFrame(
        {
            "house": table["pollster_id"],
            "entity": table["lean_id"],
            "baseline": table["baseline_status"],
            "mean he": table["baseline_mean_he"],
            "t p": table["baseline_t_p"],
            "t q": table["baseline_t_q"],
            "stable": table["unstable"].map({True: "**unstable**", False: "stable"}),
            "changes": table["changed_by"].replace("", "-"),
            "two-house elections in": table["two_house_in"].replace("", "-"),
        }
    )
    return _md_table(view, {"mean he": "+.2f", "t p": ".3f", "t q": ".3f"})


def render_markdown(report: Report) -> str:
    """The Markdown summary (``docs/reports/first-analysis.md``)."""
    out = io.StringIO()
    out.write("# First analysis report: pollster accuracy and house effects\n\n")
    out.write(
        "> Generated from `data/` by `uv run sondaje report --summary "
        "docs/reports/first-analysis.md` (T-025, T-046). Do not edit by hand: change the data or "
        "the code and regenerate. The methodology is "
        "[METHODOLOGY.md](../METHODOLOGY.md) (M-1 to M-5); the full tables are written to "
        "`build/report/`.\n\n"
    )
    out.write("## 1. Limitations (read first)\n\n")
    out.writelines(f"- {line}\n" for line in _limitations(report))
    out.write("\n## Key figures\n\n")
    out.writelines(f"- {line}\n" for line in _key_figures(report))
    out.write("\n## 2. Data coverage\n\n")
    out.write(_section_coverage(report))
    out.write("\n## 3. Accuracy of the final polls\n\n")
    out.write(_section_accuracy(report))
    out.write("\n## 4. House effects per party (final polls)\n\n")
    out.write(_section_house_effects(report))
    out.write("## 5. Campaign house effects\n\n")
    out.write(_section_campaign(report))
    out.write("## 6. Significance (preliminary)\n\n")
    out.write(_section_significance(report))
    out.write("\n## 7. Sensitivity analysis\n\n### 7.1 Grid\n\n")
    out.write(_section_grid(report))
    out.write("\n### 7.2 Instability rules\n\n")
    out.writelines(f"- {rule}\n" for rule in RULES)
    out.write("\n### 7.3 Size of the changes\n\n")
    out.write(_section_effect_sizes(report))
    out.write("\n### 7.4 Rankings across the grid\n\n")
    out.write(_section_rank_stability(report))
    out.write("### 7.5 Final polls fielded 24-26 days before the vote\n\n")
    out.write(_section_early_finals(report))
    out.write("\n### 7.6 Signs of the house effects across the grid\n\n")
    out.write(_section_signs(report))
    out.write("### 7.7 Cross-election tests across the grid\n\n")
    out.write(
        "Every (house, entity) tested in at least one run. Presidential rounds as one unit "
        "(`rounds-combined`) and the other attribution modes change only these tests. "
        "`two-house elections in`: runs where a tested unit had a single reference house "
        "(kept in the test and flagged).\n\n"
    )
    out.write(_section_test_stability(report))
    out.write("\n### 7.8 Herding ratios across the grid\n\n")
    from sondaje.report_phase4 import render_herding_grid

    out.write(render_herding_grid(report))
    if report.campaign is not None:
        out.write("\n## 8. Sensitivity of the campaign verdicts\n\n")
        out.write(render_campaign_sensitivity(report.campaign, level=3))
    if report.phase4 is not None:
        from sondaje.report_phase4 import (
            render_bias,
            render_convergence,
            render_herding,
            render_trust,
        )

        out.write("\n## 9. Bias model (M-4.4, preliminary)\n\n")
        out.write(render_bias(report))
        out.write("\n## 10. Herding (M-3.4)\n\n")
        out.write(render_herding(report))
        out.write("\n## 11. Convergence (M-3.3)\n\n")
        out.write(render_convergence(report))
        out.write("\n## 12. Trust score (M-5.1, provisional and internal)\n\n")
        out.write(render_trust(report))
    phase4_files = (
        " Sections 9 to 12 are computed in the same run with the defaults of "
        "`uv run sondaje bayes`, `herding`, `convergence` and `trust`; their own tables are "
        "written by those commands to `build/bayes/`, `build/herding/`, `build/convergence/` "
        "and `build/trust/`. The prior sensitivity of section 9 is read from "
        "`build/bayes/prior_sensitivity_summary.csv`, written by "
        "`uv run sondaje bayes --sensitivity`."
        if report.phase4 is not None
        else ""
    )
    out.write(
        "\n## Files\n\n`uv run sondaje report` writes, to `build/report/`: "
        + ", ".join(f"`{name}.csv`" for name in report.tables())
        + ", and this summary as `first-analysis.md`. Every CSV is in long form with a "
        "`variation_id` column where it covers the grid. The tables of section 8 are written "
        "by `uv run sondaje campaign-sensitivity` to `build/campaign_sensitivity/`."
        + phase4_files
        + "\n"
    )
    return out.getvalue()


# --- CLI ------------------------------------------------------------------------------------


def write_report(report: Report, output: Path, summary: Path | None = None) -> list[Path]:
    """Write the CSV tables and ``first-analysis.md`` to ``output``, and the summary copy."""
    output.mkdir(parents=True, exist_ok=True)
    written = []
    for name, frame in report.tables().items():
        path = output / f"{name}.csv"
        frame.to_csv(path, index=False, lineterminator="\n")
        written.append(path)
    targets = [output / "first-analysis.md"]
    if summary is not None:
        targets.append(summary)
    for path in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report.markdown, encoding="utf-8", newline="\n")
        written.append(path)
    return written


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "report",
        help="First analysis report and parameter sensitivity (T-025, T-046; M-1 to M-5).",
        description=(
            "Prepare data/, compute the accuracy metrics, house effects, campaign house effects, "
            "herding ratios and significance tests at the default parameters and for every "
            "variation of the sensitivity grid (one parameter at a time), flag unstable "
            "rankings, signs and flags, add the bias model, herding, convergence and "
            "provisional trust score at their defaults, and write the CSV tables and "
            "first-analysis.md to the output directory. With --summary, also write the "
            "Markdown summary to that path (docs/reports/first-analysis.md)."
        ),
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build") / "report",
        help="output directory (default: build/report)",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=None,
        help="also write the Markdown summary here (e.g. docs/reports/first-analysis.md)",
    )
    parser.add_argument(
        "--build-dir",
        type=Path,
        default=Path("build"),
        help="directory where 'sondaje bayes --sensitivity' wrote bayes/"
        "prior_sensitivity_summary.csv, which section 9 reads if present (default: build)",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(errors="backslashreplace")
    try:
        report = build_report(args.data_dir, build_dir=args.build_dir)
    except (PrepError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    written = write_report(report, args.output, args.summary)
    ranks = report.rank_stability
    out.write(
        f"{len(report.variations)} runs (baseline + {len(report.variations) - 1} variations); "
        f"rankings unstable: {int((~ranks['stable']).sum())} of {len(ranks)}; "
        f"he signs unstable: {int(report.he_stability['unstable'].sum())} of "
        f"{len(report.he_stability)}; che signs unstable: "
        f"{int(report.che_stability['unstable'].sum())} of {len(report.che_stability)}; "
        f"tests unstable: {int(report.test_stability['unstable'].sum())} of "
        f"{len(report.test_stability)}; herding changed in "
        f"{int(report.herding_stability['changed'].sum())} of "
        f"{len(report.herding_stability) - 1} variations.\n"
    )
    out.write(f"wrote {len(written)} files to {args.output}")
    if args.summary is not None:
        out.write(f" and {args.summary}")
    out.write("\n")
    return 0

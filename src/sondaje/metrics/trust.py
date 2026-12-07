"""Trust score v1: components, shrinkage, grade and certainty (METHODOLOGY M-5.1 to M-5.3).

Implements METHODOLOGY M-5.1 (the five components and their weights), M-5.2 (shrinkage,
certainty, grades, "no grade yet", provisional) and M-5.3 (the transparency checklist), with
the conventions of T-043 (decisions D-1 … D-11 in ``tasks/T-043-trust-score-v1.md``). The score
is anchored on the official result first (ADR-0016): the accuracy and bias components measure
each house's distance and lean **against the official result**; the comparison with the other
houses only sets the difficulty of an election (M-2.6) and the shared miss (context).

A grade describes accuracy and systematic deviation against the official result. It says
nothing about a motive (ADR-0003, ADR-0010).

Inputs (read only; no upstream metric is recomputed here)
--------------------------------------------------------
From ``build/`` (written by the commands in brackets):

- ``errors/final_polls.csv`` (``sondaje errors``): the final poll of each (house, election),
  which defines ``N``, the elections covered (D-6, ADR-0010).
- ``relative/relative_accuracy.csv`` (``sondaje relative``): M-2.6 ``ra`` per (house,
  election), the M-5.1a input (D-9); ``mae_common`` and ``ref_mae`` as context.
- ``bayes/graded/bias.csv``, ``bayes/graded/house_election_error.csv``,
  ``bayes/graded/diagnostics.csv`` (``sondaje bayes``): the result-anchored ``m`` of M-4.4
  fitted on the graded elections only, for M-5.1b (D-3); ``b`` and ``gamma`` as context. The
  same tables directly under ``bayes/`` (the fit on every analysis election) feed the
  sensitivity variant G1 only.
- ``convergence/flags.csv`` (``sondaje convergence``) and ``herding/ratios.csv``
  (``sondaje herding``): the M-3.3 and M-3.4 flags for M-5.1d (D-4).
- ``campaign_accuracy/verdicts.csv`` (``sondaje campaign-accuracy``): the M-3.5 verdicts,
  explanation context only.

Grade scope (ADR-0020, T-070): every input, from ``build/`` and from ``data/``, keeps only the
elections of ``MethodologyConfig.graded_elections`` (:func:`scoped_inputs`); an election of the
analysis scope outside it (the annulled ``pres-2024-r1``) is in the descriptive outputs of the
other commands but in no input of the score, except in the variant G1.

From ``data/``: ``registry/elections.csv`` (election days), ``registry/pollsters.csv``
(names), ``registry/entities.csv`` (entity names), ``registry/pollster_affiliations.csv``
(explanation context, D-4), and every ``polls/<pollster_id>/polls.csv`` (M-5.3 items and the
party-commissioned penalty of M-5.1d, D-5).

Components (M-5.1; direction, raw value)
---------------------------------------
- ``relative_accuracy`` (M-5.1a, 35%): recency-weighted mean of M-2.6 ``ra`` (pp) over the
  house's elections, ``w_E = 2^(-age_E / recency_half_life_years)`` with ``age_E`` in years
  to the most recent election day of the inputs (D-2). Lower is better.
- ``systematic_bias`` (M-5.1b, 30%): ``max_j |m̄_{h,j}| x P(side of m̄)`` over the house's
  (house, entity) rows of ``bias.csv`` with status ``ok`` or ``few_units`` (D-3), in pp.
  Lower is better.
- ``transparency`` (M-5.1c, 15%): the M-5.3 checklist, mean over the house's headline polls
  published before election day of the share of the 7 items published, x 100 (D-5). Higher
  is better.
- ``behaviour`` (M-5.1d, 10%): the sum of three penalty rates in [0, 1] (D-4):
  ``convergence`` and ``herding`` (share of the house's evaluated (house, election) units with
  a flag on a named entity; herding counts only when ``ci90_high < 1``) and
  ``party_commissioned`` (share of its polls with ``sponsor_type`` ``party`` or
  ``candidate``, whatever the ``sponsor_source``). A flag penalty enters only when every
  house in the pool has an evaluated unit (``behaviour_basis = common``); otherwise it is
  ``not_in_basis`` for every house and its flags are listed in the explanation. Lower is
  better.
- ``track_record`` (M-5.1e, 10%): ``N``, the elections with a final poll. Higher is better.

Each component is converted to a percentile among the houses rated (D-1): the houses with
``N ≥ min_elections_for_grade`` (3) whose component is ``ok``, by mid-rank:
``pct = 100 · (#worse + ½·#tied) / (H - 1)`` over the other ``H - 1`` houses (ties within
``tie_tolerance``). ``raw_score = Σ_c weight_c · pct_c`` (weights sum to 1, from
:class:`TrustSettings`, by default ``MethodologyConfig.trust_weights``) and
``score = (N·raw_score + N0·50) / (N + N0)`` (M-5.2). Grades A ≥ 85, B ≥ 70, C ≥ 55,
D ≥ 40, F below; no modifiers (D-7). Certainty: low for ``N < 3``, medium for
``3 ≤ N < 6``, high for ``N ≥ 6``.

Output tables (``build/trust/``)
-------------------------------
``components.csv``, one row per (house, component) (``level = component``) and per part of a
component (``level = part``: the elections of ``relative_accuracy``, the entities of
``systematic_bias``, the 7 items of ``transparency``, the 3 penalties of ``behaviour``)
(:data:`COMPONENT_COLUMNS`):

- ``pollster_id``, ``component``, ``method`` (M-5.1a … M-5.1e), ``level``, ``part``;
- ``raw_value`` and ``unit`` (``pp``, ``percent_of_items``, ``penalty``, ``elections``;
  parts: ``pp``, ``percent_of_polls``, ``rate``), ``direction``
  (``lower_is_better`` / ``higher_is_better``);
- ``percentile`` (0-100) and ``pool_size`` (houses in the percentile pool), ``weight`` (the
  M-5.1 weight), ``points = weight x percentile``; component rows only;
- ``part_weight``: the weight of a part inside its component (recency weight of an
  election, ``1/7`` per item, ``1`` per penalty in the basis, empty for entities: a max);
- ``status``: ``ok``; ``not_rated`` (the raw value of a house below
  ``min_elections_for_grade``, no percentile); ``insufficient_data`` (no value: the input is
  missing, ``reason`` says which); parts may also be ``not_in_basis`` (a behaviour penalty left
  out for every house, D-4) or ``not_evaluated`` (the house has no evaluated unit);
- ``reason``, ``inputs`` (the input values in words), ``sources`` (table and key of each
  input), ``notices``.

``scores.csv``, one row per house (:data:`SCORE_COLUMNS`): ``pollster_id``, ``short_name``,
``n_elections`` (``N``), ``elections``, ``n_elections_any_poll``, ``raw_score``, ``score``,
``max_score`` (the score with every percentile at 100: 75 at ``N = 3``), ``grade`` (A-F, empty
without a grade), ``grade_status`` (``graded``, ``no_grade_yet`` for ``N < 3``,
``insufficient_data`` when a component lacks inputs), ``provisional``, ``certainty``
(``low``, ``medium``, ``high``), ``pool_size``, ``status`` (``ok``, ``no_grade_yet``,
``insufficient_data``) and ``reason``. Without a grade, ``raw_score`` and ``score`` are empty.

``explanations.csv``, the machine-readable reasons per house (:data:`EXPLANATION_COLUMNS`):
``pollster_id``, ``order``, ``kind``, ``code``, ``component``, ``value``, ``text`` (English,
neutral, templated; the Romanian copy is T-051). Kinds and codes:

- ``summary`` (``graded``, ``no_grade_yet``, ``insufficient_data``): one line, no party named
  (ADR-0010);
- ``strongest_component`` / ``weakest_component`` (code = component): the component(s) with
  the largest positive and the largest negative contribution ``weight * (percentile - 50)`` to
  the raw score, or the note ``no_component_above_middle`` / ``no_component_below_middle``;
- ``missing_input`` (code = the ``reason`` of the component);
- ``note``: ``provisional``, ``max_score``, ``weights_not_validated``, ``few_houses``,
  ``unverified_polls``, ``bias_mainly_shared_miss``, ``penalty_not_in_basis``;
- ``context``: ``accuracy_election``, ``bias_driver``, ``largest_election_miss``,
  ``campaign_verdicts``, ``convergence_flag``, ``herding_flag``, ``party_commissioned``,
  ``affiliation``.

``settings.csv``: every parameter and choice of the run (``parameter``, ``value``,
``section``, ``note``). ``sensitivity.csv`` (:data:`SENSITIVITY_COLUMNS`): the score, grade,
``N`` and certainty of every house under the variants of :data:`SENSITIVITY_VARIANTS` (grid
fixed in the T-043 Log before the output was seen) and under the scope variant
:data:`SCOPE_VARIANT` (G1: every analysis election graded, ADR-0020), with the change against
the baseline.
"""

import argparse
import io
import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pandas as pd

from sondaje.config import DEFAULT_TRUST_WEIGHTS, MethodologyConfig

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

ACCURACY = "relative_accuracy"
BIAS = "systematic_bias"
TRANSPARENCY = "transparency"
BEHAVIOUR = "behaviour"
TRACK_RECORD = "track_record"
COMPONENTS: tuple[str, ...] = (ACCURACY, BIAS, TRANSPARENCY, BEHAVIOUR, TRACK_RECORD)
"""The M-5.1 components, in the order of the METHODOLOGY table."""

METHOD_IDS: dict[str, str] = {
    ACCURACY: "M-5.1a",
    BIAS: "M-5.1b",
    TRANSPARENCY: "M-5.1c",
    BEHAVIOUR: "M-5.1d",
    TRACK_RECORD: "M-5.1e",
}
HIGHER_IS_BETTER: dict[str, bool] = {
    ACCURACY: False,
    BIAS: False,
    TRANSPARENCY: True,
    BEHAVIOUR: False,
    TRACK_RECORD: True,
}
UNITS: dict[str, str] = {
    ACCURACY: "pp",
    BIAS: "pp",
    TRANSPARENCY: "percent_of_items",
    BEHAVIOUR: "penalty",
    TRACK_RECORD: "elections",
}
LABELS: dict[str, str] = {
    ACCURACY: "relative accuracy against the result",
    BIAS: "systematic deviation from the result",
    TRANSPARENCY: "transparency",
    BEHAVIOUR: "campaign behaviour",
    TRACK_RECORD: "track record",
}

TRANSPARENCY_ITEMS: tuple[str, ...] = (
    "sample_size",
    "fieldwork_dates",
    "mode",
    "question_wording",
    "weighting",
    "margin_of_error",
    "client",
)
"""The seven M-5.3 items, read from ``polls.csv`` as DATA_MODEL §6.11 lists them."""

CONVERGENCE = "convergence"
HERDING = "herding"
PARTY_COMMISSIONED = "party_commissioned"
PENALTIES: tuple[str, ...] = (CONVERGENCE, HERDING, PARTY_COMMISSIONED)
PARTY_SPONSOR_TYPES: frozenset[str] = frozenset({"party", "candidate"})
"""``sponsor_type`` values of a party-commissioned poll (DATA_MODEL §8, M-5.1d)."""
OTHERS = "_others"
"""The "others" bucket of M-1.2 / M-3 (no registry entity); never a behaviour flag (T-042 Q-4)."""

STATUS_OK = "ok"
STATUS_NOT_RATED = "not_rated"
STATUS_INSUFFICIENT = "insufficient_data"
STATUS_NOT_IN_BASIS = "not_in_basis"
STATUS_NOT_EVALUATED = "not_evaluated"
STATUS_NO_GRADE_YET = "no_grade_yet"
GRADED = "graded"

BIAS_MEASURES: tuple[str, ...] = ("mean_m", "mean_abs_m", "b")
"""``mean_m``: M-5.1b as written (default); ``mean_abs_m``: the mean over elections of the
per-election ``|m| x P(sign)`` (no cancellation, variant B2); ``b``: net of the common miss
(variant B3)."""
ACCURACY_MEASURES: tuple[str, ...] = ("ra", "mae_common")
BEHAVIOUR_BASES: tuple[str, ...] = ("common", "evaluated", "strict")
POOLS: tuple[str, ...] = ("rated", "all")

BUILD_INPUTS: dict[str, tuple[str, str]] = {
    "final_polls": ("errors/final_polls.csv", "sondaje errors --output build/errors"),
    "relative_accuracy": (
        "relative/relative_accuracy.csv",
        "sondaje relative --output build/relative",
    ),
    "bias": ("bayes/graded/bias.csv", "sondaje bayes"),
    "house_election_error": ("bayes/graded/house_election_error.csv", "sondaje bayes"),
    "bayes_diagnostics": ("bayes/graded/diagnostics.csv", "sondaje bayes"),
    "bias_all": ("bayes/bias.csv", "sondaje bayes"),
    "house_election_error_all": ("bayes/house_election_error.csv", "sondaje bayes"),
    "bayes_diagnostics_all": ("bayes/diagnostics.csv", "sondaje bayes"),
    "convergence": ("convergence/flags.csv", "sondaje convergence"),
    "herding": ("herding/ratios.csv", "sondaje herding"),
    "verdicts": ("campaign_accuracy/verdicts.csv", "sondaje campaign-accuracy"),
}
"""Build tables read by the command: key → (path under the build directory, command). The
M-4.4 tables come twice: the fit on ``graded_elections`` (``bayes/graded/``, the score) and the
fit on every analysis election (``*_all``, the sensitivity variant G1; ADR-0020)."""

BAYES_TABLES: tuple[str, ...] = ("bias", "house_election_error", "bayes_diagnostics")
"""The keys of the M-4.4 tables; ``<key>_all`` is the same table of the fit on every analysis
election."""
ALL_SUFFIX = "_all"

DATA_INPUTS: dict[str, str] = {
    "elections": "registry/elections.csv",
    "pollsters": "registry/pollsters.csv",
    "entities": "registry/entities.csv",
    "affiliations": "registry/pollster_affiliations.csv",
}

COMPONENT_COLUMNS: tuple[str, ...] = (
    "pollster_id",
    "component",
    "method",
    "level",
    "part",
    "raw_value",
    "unit",
    "direction",
    "percentile",
    "pool_size",
    "weight",
    "points",
    "part_weight",
    "status",
    "reason",
    "inputs",
    "sources",
    "notices",
)
SCORE_COLUMNS: tuple[str, ...] = (
    "pollster_id",
    "short_name",
    "n_elections",
    "elections",
    "n_elections_any_poll",
    "raw_score",
    "score",
    "max_score",
    "grade",
    "grade_status",
    "provisional",
    "certainty",
    "pool_size",
    "status",
    "reason",
)
EXPLANATION_COLUMNS: tuple[str, ...] = (
    "pollster_id",
    "order",
    "kind",
    "code",
    "component",
    "value",
    "text",
)
SETTINGS_COLUMNS: tuple[str, ...] = ("parameter", "value", "section", "note")
SENSITIVITY_COLUMNS: tuple[str, ...] = (
    "variant",
    "description",
    "pollster_id",
    "raw_score",
    "score",
    "grade",
    "grade_status",
    "baseline_score",
    "baseline_grade",
    "score_change",
    "grade_changed",
    "n_elections",
    "baseline_n_elections",
    "certainty",
    "baseline_certainty",
)

NOTE = (
    "Provisional trust score (METHODOLOGY M-5). A grade describes how close a house's final "
    "polls were to the official result and whether they leaned consistently to one side; it "
    "says nothing about a motive. Every grade is provisional (final polls in few elections, "
    "weights not validated out of sample), and percentiles among 3 houses move in steps of 25."
)


class TrustInputError(RuntimeError):
    """A required input table is missing or malformed."""


@dataclass(frozen=True)
class TrustSettings:
    """Parameters of the trust score (M-5.1, M-5.2) and the T-043 choices (D-1 … D-11)."""

    weights: Mapping[str, float] = field(default_factory=lambda: dict(DEFAULT_TRUST_WEIGHTS))
    """M-5.1 component weights; keys are :data:`COMPONENTS`, values sum to 1."""
    n0: int = 3
    """M-5.2 shrinkage strength (elections)."""
    grade_thresholds: tuple[tuple[str, float], ...] = (
        ("A", 85.0),
        ("B", 70.0),
        ("C", 55.0),
        ("D", 40.0),
    )
    """M-5.2: the lowest score of each grade, from the best; below the last, :attr:`fail_grade`."""
    fail_grade: str = "F"
    min_elections_for_grade: int = 3
    """M-5.2 / ADR-0010: no grade below this many elections with a final poll."""
    certainty_bounds: tuple[int, int] = (3, 6)
    """M-5.2: certainty low below the first, medium below the second, else high."""
    provisional_max_elections: int = 3
    """M-5.2: a grade on at most this many elections is provisional."""
    weights_validated: bool = False
    """M-5.4: whether the component weights were validated out of sample. Until they are, every
    grade is provisional, whatever ``N`` (T-070: the first houses with ``N`` = 4)."""
    recency_half_life_years: float | None = 4.0
    """D-2: half-life of the election weights of M-5.1a; ``None`` gives equal weights."""
    accuracy_measure: str = "ra"
    """D-9: ``ra`` (M-2.6, default) or ``mae_common`` (variant A1)."""
    bias_measure: str = "mean_m"
    """D-3: see :data:`BIAS_MEASURES`."""
    bias_min_units: int = 1
    """D-3: minimum units of a (house, entity) row in the bias max (variant B1: 2)."""
    behaviour_basis: str = "common"
    """D-4: ``common`` (default), ``evaluated`` (variant H1) or ``strict`` (variant H2)."""
    pool: str = "rated"
    """D-1: ``rated`` (houses with enough elections, default) or ``all`` (variant P1)."""
    tie_tolerance: float = 1e-9
    """D-1: raw values closer than this are tied (as M-4.5)."""

    def __post_init__(self) -> None:
        if set(self.weights) != set(COMPONENTS):
            raise ValueError(f"trust weights must have exactly the keys {COMPONENTS}")
        if any(w < 0 for w in self.weights.values()):
            raise ValueError("trust weights must be >= 0")
        if not math.isclose(sum(self.weights.values()), 1.0, abs_tol=1e-9):
            raise ValueError("trust weights must sum to 1")
        if self.n0 < 0:
            raise ValueError("n0 must be >= 0")
        bounds = [t for _, t in self.grade_thresholds]
        if bounds != sorted(bounds, reverse=True):
            raise ValueError("grade_thresholds must be in decreasing order")
        if self.min_elections_for_grade < 1:
            raise ValueError("min_elections_for_grade must be >= 1")
        if self.certainty_bounds[0] > self.certainty_bounds[1]:
            raise ValueError("certainty_bounds must be increasing")
        if self.recency_half_life_years is not None and self.recency_half_life_years <= 0:
            raise ValueError("recency_half_life_years must be > 0 or None")
        if self.accuracy_measure not in ACCURACY_MEASURES:
            raise ValueError(f"accuracy_measure must be one of {ACCURACY_MEASURES}")
        if self.bias_measure not in BIAS_MEASURES:
            raise ValueError(f"bias_measure must be one of {BIAS_MEASURES}")
        if self.bias_min_units < 1:
            raise ValueError("bias_min_units must be >= 1")
        if self.behaviour_basis not in BEHAVIOUR_BASES:
            raise ValueError(f"behaviour_basis must be one of {BEHAVIOUR_BASES}")
        if self.pool not in POOLS:
            raise ValueError(f"pool must be one of {POOLS}")

    @classmethod
    def from_config(
        cls, config: MethodologyConfig | None = None, **changes: Any
    ) -> "TrustSettings":
        """Weights and ``N0`` from the methodology configuration, other fields as given."""
        config = config or MethodologyConfig()
        return cls(weights=dict(config.trust_weights), n0=config.n0, **changes)


# --- M-5.2 rules ----------------------------------------------------------------------------


def shrink(raw: float, n: int, n0: int) -> float:
    """M-5.2: ``(N·raw + N0·50) / (N + N0)``."""
    if n + n0 == 0:
        return math.nan
    return (n * raw + n0 * 50.0) / (n + n0)


def grade_of(score: float, settings: TrustSettings) -> str:
    """M-5.2: the grade of a score (A ≥ 85, B ≥ 70, C ≥ 55, D ≥ 40, F below); no modifiers."""
    for grade, lowest in settings.grade_thresholds:
        if score >= lowest - 1e-9:
            return grade
    return settings.fail_grade


def certainty_of(n: int, settings: TrustSettings) -> str:
    """M-5.2: ``low`` for N < 3, ``medium`` for 3 ≤ N < 6, ``high`` for N ≥ 6."""
    low, high = settings.certainty_bounds
    if n < low:
        return "low"
    return "medium" if n < high else "high"


def percentiles(
    values: Mapping[str, float], higher_is_better: bool, tolerance: float = 1e-9
) -> dict[str, float]:
    """D-1: mid-rank percentile of each value among the others (0-100, ties count half).

    ``pct = 100 · (#worse + ½·#tied) / (H - 1)``. With fewer than two values there is no
    comparison and every percentile is NaN.
    """
    if len(values) < 2:
        return dict.fromkeys(values, math.nan)
    out = {}
    for key, value in values.items():
        worse = tied = 0
        for other, other_value in values.items():
            if other == key:
                continue
            if abs(other_value - value) <= tolerance:
                tied += 1
            elif (other_value < value) == higher_is_better:
                worse += 1
        out[key] = 100.0 * (worse + 0.5 * tied) / (len(values) - 1)
    return out


def election_weights(
    election_dates: Mapping[str, date], half_life_years: float | None
) -> dict[str, float]:
    """D-2: ``2^(-age / half_life)``, age in years to the most recent election day given."""
    if not election_dates:
        return {}
    reference = max(election_dates.values())
    out = {}
    for election_id, day in election_dates.items():
        if half_life_years is None:
            out[election_id] = 1.0
        else:
            age = (reference - day).days / 365.25
            out[election_id] = 2.0 ** (-age / half_life_years)
    return out


# --- Inputs ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class TrustInputs:
    """Every table the score reads, as strings (``dtype=str``, empty cells as ``""``).

    ``tables`` and ``polls`` are restricted to one set of elections (:func:`scoped_inputs`:
    ``graded_elections`` for the score); ``bayes_dir`` names the M-4.4 fit they hold, for the
    ``sources`` column. ``every_election``, when set, is the same inputs on every election of
    the analysis scope (the sensitivity variant G1, ADR-0020).
    """

    tables: Mapping[str, pd.DataFrame]
    polls: pd.DataFrame
    bayes_dir: str = "build/bayes/graded"
    every_election: "TrustInputs | None" = None

    def __getitem__(self, key: str) -> pd.DataFrame:
        return self.tables[key]


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def _restricted(
    tables: Mapping[str, pd.DataFrame],
    polls: pd.DataFrame,
    keep: Any,
    every_election: bool,
) -> TrustInputs:
    out: dict[str, pd.DataFrame] = {}
    for key, frame in tables.items():
        if key.endswith(ALL_SUFFIX):
            continue
        if key in BAYES_TABLES and every_election:
            frame = tables.get(key + ALL_SUFFIX, frame)
        if "election_id" in frame.columns:
            frame = frame[frame["election_id"].map(keep).astype(bool)]
        out[key] = frame
    return TrustInputs(
        tables=out,
        polls=polls[polls["election_id"].map(keep).astype(bool)],
        bayes_dir="build/bayes" if every_election else "build/bayes/graded",
    )


def scoped_inputs(
    tables: Mapping[str, pd.DataFrame], polls: pd.DataFrame, config: MethodologyConfig | None
) -> TrustInputs:
    """The inputs of the score, restricted to the grade scope (ADR-0020, T-070).

    Every table with an ``election_id`` (the final polls, M-2.6 ``ra``, the M-3.3 and M-3.4
    flags, the M-3.5 verdicts, the per-election ``m``, the elections registry) and the recorded
    polls keep only the elections of ``config.graded_elections`` (within
    ``config.analysis_elections``, T-061), and the M-4.4 tables are those of the fit on those
    elections (``bias`` …; ``bias_all`` … are the fit on every analysis election). The result's
    :attr:`TrustInputs.every_election` is the same on every analysis election, with the fit on
    every analysis election (variant G1)."""
    config = config or MethodologyConfig()
    graded = _restricted(tables, polls, config.in_graded, every_election=False)
    every = _restricted(tables, polls, config.in_analysis, every_election=True)
    return replace(graded, every_election=every)


def load_inputs(
    build_dir: Path, data_dir: Path, config: MethodologyConfig | None = None
) -> TrustInputs:
    """Read the build tables (:data:`BUILD_INPUTS`), the registries and every ``polls.csv``
    (within the analysis scope, :func:`scoped_inputs`)."""
    tables: dict[str, pd.DataFrame] = {}
    missing = []
    for key, (rel, command) in BUILD_INPUTS.items():
        path = build_dir / rel
        if not path.is_file():
            missing.append(f"{path} (run: uv run {command})")
            continue
        tables[key] = _read(path)
    for key, rel in DATA_INPUTS.items():
        path = data_dir / rel
        if not path.is_file():
            missing.append(str(path))
            continue
        tables[key] = _read(path)
    poll_files = sorted((data_dir / "polls").glob("*/polls.csv"))
    if not poll_files:
        missing.append(str(data_dir / "polls" / "*" / "polls.csv"))
    if missing:
        raise TrustInputError("missing input(s): " + "; ".join(missing))
    polls = pd.concat([_read(path) for path in poll_files], ignore_index=True)
    return scoped_inputs(tables, polls, config)


def _num(value: object) -> float:
    try:
        out = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return math.nan
    return out


def _true(value: object) -> bool:
    return str(value).strip().lower() == "true"


def _pp(value: float, spec: str = "+.2f") -> str:
    return "n/a" if math.isnan(value) else f"{value:{spec}} pp"


# --- Coverage and poll pool -----------------------------------------------------------------


@dataclass(frozen=True)
class Coverage:
    houses: tuple[str, ...]
    n_elections: dict[str, int]
    elections: dict[str, tuple[str, ...]]
    n_any_poll: dict[str, int]
    election_dates: dict[str, date]


def coverage(inputs: TrustInputs) -> Coverage:
    """D-6: ``N`` = elections with a final poll; houses = every house with a recorded poll."""
    finals = inputs["final_polls"]
    if "final_poll" in finals.columns:
        finals = finals[finals["final_poll"].map(_true)]
    houses = sorted(set(inputs.polls["pollster_id"]) | set(finals["pollster_id"]))
    elections = {
        h: tuple(sorted(set(finals.loc[finals["pollster_id"] == h, "election_id"]))) for h in houses
    }
    any_poll = {
        h: len(set(inputs.polls.loc[inputs.polls["pollster_id"] == h, "election_id"]))
        for h in houses
    }
    days = {
        row.election_id: date.fromisoformat(row.election_date)
        for row in inputs["elections"].itertuples()
    }
    covered = sorted(set(finals["election_id"]))
    return Coverage(
        houses=tuple(houses),
        n_elections={h: len(elections[h]) for h in houses},
        elections=elections,
        n_any_poll=any_poll,
        election_dates={e: days[e] for e in covered if e in days},
    )


def poll_pool(inputs: TrustInputs) -> pd.DataFrame:
    """D-5: headline polls published before election day (M-1.3 OI-3, M-1.7), any window."""
    polls = inputs.polls
    days = dict(
        zip(inputs["elections"]["election_id"], inputs["elections"]["election_date"], strict=True)
    )
    election_day = polls["election_id"].map(days).fillna("")
    keep = polls["headline"].map(_true) & (polls["published_date"] < election_day)
    return polls[keep].copy()


def transparency_items(polls: pd.DataFrame) -> pd.DataFrame:
    """M-5.3: one 0/1 column per item (:data:`TRANSPARENCY_ITEMS`), one row per poll.

    The client item scores only when ``sponsor_source = pollster`` (DATA_MODEL §6.11).
    """

    def filled(column: str) -> pd.Series:
        return polls[column].fillna("").str.strip() != ""

    items = pd.DataFrame(
        {
            "sample_size": filled("sample_size"),
            "fieldwork_dates": filled("fieldwork_start") & filled("fieldwork_end"),
            "mode": filled("mode"),
            "question_wording": filled("question_wording"),
            "weighting": polls["weighting_published"].map(_true),
            "margin_of_error": polls["moe_published"].map(_true),
            "client": polls["sponsor_source"].fillna("").str.strip() == "pollster",
        },
        index=polls.index,
    )
    return items.astype(float)


# --- Components -----------------------------------------------------------------------------


@dataclass
class Component:
    """The raw value of one component for one house, with its parts and provenance."""

    raw: float = math.nan
    status: str = STATUS_OK
    reason: str = ""
    inputs: str = ""
    sources: str = ""
    notices: list[str] = field(default_factory=list)
    parts: list[dict[str, object]] = field(default_factory=list)
    context: dict[str, object] = field(default_factory=dict)


def _insufficient(reason: str, sources: str = "") -> Component:
    return Component(status=STATUS_INSUFFICIENT, reason=reason, sources=sources)


def _part(
    part: str,
    raw: float,
    unit: str,
    part_weight: float = math.nan,
    status: str = STATUS_OK,
    reason: str = "",
    inputs: str = "",
    sources: str = "",
) -> dict[str, object]:
    return {
        "part": part,
        "raw_value": raw,
        "unit": unit,
        "part_weight": part_weight,
        "status": status,
        "reason": reason,
        "inputs": inputs,
        "sources": sources,
    }


def accuracy_component(
    inputs: TrustInputs, house: str, weights: Mapping[str, float], settings: TrustSettings
) -> Component:
    """M-5.1a (D-2, D-9): recency-weighted mean over elections of M-2.6 ``ra`` (pp)."""
    source = "build/relative/relative_accuracy.csv"
    table = inputs["relative_accuracy"]
    rows = table[table["pollster_id"] == house]
    if rows.empty:
        return _insufficient("no_relative_accuracy", source)
    column = settings.accuracy_measure
    parts = []
    total = weighted = 0.0
    notices = []
    for row in rows.sort_values("election_id").itertuples():
        value = _num(getattr(row, column))
        w = weights.get(row.election_id, math.nan)
        mae, ref = _num(row.mae_common), _num(row.ref_mae)
        described = (
            f"{column} {_pp(value)}; MAE {_pp(mae, '.2f')} against the result, median of the "
            f"other houses {_pp(ref, '.2f')} ({row.n_ref_houses} houses); recency weight "
            f"{w:.3f}; final poll {row.poll_id}, {row.days_before} days before"
        )
        if math.isnan(value):
            notices.append(f"no_reference_house:{row.election_id}")
            parts.append(
                _part(
                    row.election_id,
                    value,
                    "pp",
                    w,
                    STATUS_NOT_EVALUATED,
                    "no_reference_house",
                    described,
                    f"{source}: {row.unit_id}",
                )
            )
            continue
        parts.append(
            _part(
                row.election_id,
                value,
                "pp",
                w,
                inputs=described,
                sources=f"{source}: {row.unit_id}",
            )
        )
        total += w
        weighted += w * value
    if total <= 0:
        return Component(
            status=STATUS_INSUFFICIENT, reason="no_relative_accuracy", sources=source, parts=parts
        )
    raw = weighted / total
    text = "; ".join(
        f"{p['part']}: {_pp(float(p['raw_value']))} x w {float(p['part_weight']):.3f}"  # type: ignore[arg-type]
        for p in parts
        if p["status"] == STATUS_OK
    )
    return Component(
        raw=raw,
        inputs=f"weighted mean of {column}: {text}",
        sources=source,
        notices=notices,
        parts=parts,
    )


def _side_probability(mean: float, p_pos: float, p_neg: float) -> float:
    if mean > 0:
        return p_pos
    if mean < 0:
        return p_neg
    return 0.0


def bias_component(inputs: TrustInputs, house: str, settings: TrustSettings) -> Component:
    """M-5.1b (D-3): ``max_j |m̄_{h,j}| x P(side)`` from ``bias.csv`` (``m``, result-anchored).

    ``bias_measure = mean_abs_m`` (variant B2) takes, per entity, the mean over elections of
    the per-election ``|m| x P(side)``; ``b`` (variant B3) uses the peer-relative ``b``.
    """
    diagnostics = inputs["bayes_diagnostics"]
    converged = diagnostics.loc[diagnostics["name"] == "converged", "value"]
    source = f"{inputs.bayes_dir}/bias.csv"
    if converged.empty or not _true(converged.iloc[0]):
        return _insufficient("bias_model_not_converged", f"{inputs.bayes_dir}/diagnostics.csv")
    bias = inputs["bias"]
    rows = bias[bias["pollster_id"] == house]
    if rows.empty:
        return _insufficient("no_bias_rows", source)
    if (rows["status"] == "not_converged").any():
        return _insufficient("bias_model_not_converged", source)
    missing = rows.loc[rows["status"] == STATUS_INSUFFICIENT, "lean_id"]
    if not missing.empty:
        return _insufficient("bias_insufficient_data:" + ";".join(sorted(missing)), source)
    parts = []
    notices = []
    if settings.bias_measure in ("mean_m", "b"):
        b_measure = settings.bias_measure == "b"
        for row in rows.sort_values("lean_id").itertuples():
            n_units = int(_num(row.n_units))
            m = _num(row.m_mean)
            b = _num(row.b_mean)
            if b_measure:
                mean, p = b, _side_probability(b, _num(row.p_positive), _num(row.p_negative))
            else:
                mean = m
                p = _side_probability(m, _num(row.p_m_positive), _num(row.p_m_negative))
            described = (
                f"m̄ {_pp(m)} (90% [{_num(row.m_ci90_low):+.2f}, {_num(row.m_ci90_high):+.2f}]), "
                f"P(m̄>0) {_num(row.p_m_positive):.3f}; b {_pp(b)} ({row.b_status or 'ok'}); "
                f"shared part m̄-b {_pp(m - b)}; {n_units} unit(s) in {row.elections}; "
                f"status {row.status}"
            )
            key = f"{source}: {house} x {row.lean_id}"
            if n_units < settings.bias_min_units:
                parts.append(
                    _part(
                        row.lean_id,
                        math.nan,
                        "pp",
                        status=STATUS_NOT_IN_BASIS,
                        reason="below_bias_min_units",
                        inputs=described,
                        sources=key,
                    )
                )
                continue
            if math.isnan(mean):
                reason = f"b_{row.b_status}" if b_measure else "no_m"
                notices.append(f"{reason}:{row.lean_id}")
                parts.append(
                    _part(
                        row.lean_id,
                        math.nan,
                        "pp",
                        status=STATUS_NOT_EVALUATED,
                        reason=reason,
                        inputs=described,
                        sources=key,
                    )
                )
                continue
            parts.append(_part(row.lean_id, abs(mean) * p, "pp", inputs=described, sources=key))
    else:
        source = f"{inputs.bayes_dir}/house_election_error.csv"
        table = inputs["house_election_error"]
        rows_e = table[table["pollster_id"] == house]
        if (rows_e["status"] != STATUS_OK).any():
            return _insufficient("house_election_error_not_ok", source)
        for lean_id, group in rows_e.groupby("lean_id", sort=True):
            values = [
                abs(_num(r.m_mean))
                * _side_probability(_num(r.m_mean), _num(r.p_m_positive), _num(r.p_m_negative))
                for r in group.itertuples()
            ]
            described = "; ".join(
                f"{r.election_id}: m {_pp(_num(r.m_mean))}" for r in group.itertuples()
            )
            if len(values) < settings.bias_min_units:
                parts.append(
                    _part(
                        str(lean_id),
                        math.nan,
                        "pp",
                        status=STATUS_NOT_IN_BASIS,
                        reason="below_bias_min_units",
                        inputs=described,
                        sources=f"{source}: {house} x {lean_id}",
                    )
                )
                continue
            parts.append(
                _part(
                    str(lean_id),
                    sum(values) / len(values),
                    "pp",
                    inputs=described,
                    sources=f"{source}: {house} x {lean_id}",
                )
            )
    used = [p for p in parts if p["status"] == STATUS_OK]
    if not used:
        return Component(
            status=STATUS_INSUFFICIENT, reason="no_bias_entity", sources=source, parts=parts
        )
    driver = max(used, key=lambda p: float(p["raw_value"]))  # type: ignore[arg-type]
    return Component(
        raw=float(driver["raw_value"]),  # type: ignore[arg-type]
        inputs=(
            f"max over {len(used)} entities ({settings.bias_measure}); largest: {driver['part']}"
        ),
        sources=source,
        notices=notices,
        parts=parts,
        context={"driver": driver["part"]},
    )


def transparency_component(pool: pd.DataFrame, house: str) -> Component:
    """M-5.1c / M-5.3 (D-5): mean over the house's polls of the share of items published."""
    source = f"data/polls/{house}/polls.csv"
    polls = pool[pool["pollster_id"] == house]
    if polls.empty:
        return _insufficient("no_polls", source)
    items = transparency_items(polls)
    per_poll = items.mean(axis=1)
    parts = [
        _part(
            item,
            100.0 * float(items[item].mean()),
            "percent_of_polls",
            1.0 / len(TRANSPARENCY_ITEMS),
            inputs=f"{int(items[item].sum())} of {len(items)} polls",
            sources=source,
        )
        for item in TRANSPARENCY_ITEMS
    ]
    return Component(
        raw=100.0 * float(per_poll.mean()),
        inputs=f"{len(polls)} headline polls published before election day",
        sources=source,
        parts=parts,
    )


@dataclass(frozen=True)
class FlagUnits:
    """Per (house, election): evaluated units and those with a counted flag (D-4)."""

    evaluated: dict[str, set[str]]
    flagged: dict[str, dict[str, list[str]]]


def flag_units(frame: pd.DataFrame, kind: str) -> FlagUnits:
    """Evaluated and flagged (house, election) units of M-3.3 or M-3.4, "others" excluded."""
    rows = frame[(frame["status"] == STATUS_OK) & (frame["entity_id"] != OTHERS)]
    evaluated: dict[str, set[str]] = {}
    flagged: dict[str, dict[str, list[str]]] = {}
    for row in rows.itertuples():
        evaluated.setdefault(row.pollster_id, set()).add(row.election_id)
        counted = _true(row.flag)
        if kind == HERDING:
            counted = counted and _num(row.ci90_high) < 1
        if counted:
            flagged.setdefault(row.pollster_id, {}).setdefault(row.election_id, []).append(
                row.entity_id
            )
    return FlagUnits(evaluated=evaluated, flagged=flagged)


def behaviour_component(
    inputs: TrustInputs,
    pool: pd.DataFrame,
    house: str,
    basis_houses: Sequence[str],
    settings: TrustSettings,
) -> Component:
    """M-5.1d (D-4): sum of the convergence, herding and party-commissioned penalty rates."""
    parts = []
    reasons = []
    sources = {
        CONVERGENCE: "build/convergence/flags.csv",
        HERDING: "build/herding/ratios.csv",
        PARTY_COMMISSIONED: f"data/polls/{house}/polls.csv",
    }
    for kind in (CONVERGENCE, HERDING):
        units = flag_units(inputs[kind], kind)
        evaluated = units.evaluated.get(house, set())
        flagged = units.flagged.get(house, {})
        described = (
            f"{len(flagged)} flagged of {len(evaluated)} evaluated (house, election) units"
            + (
                ": "
                + "; ".join(f"{e} ({', '.join(sorted(v))})" for e, v in sorted(flagged.items()))
                if flagged
                else ""
            )
        )
        rate = len(flagged) / len(evaluated) if evaluated else math.nan
        in_basis = True
        if settings.behaviour_basis == "common":
            in_basis = all(units.evaluated.get(h) for h in basis_houses)
        if not in_basis:
            parts.append(
                _part(
                    kind,
                    rate,
                    "rate",
                    status=STATUS_NOT_IN_BASIS,
                    reason="not_evaluable_for_every_house",
                    inputs=described,
                    sources=sources[kind],
                )
            )
        elif not evaluated:
            if settings.behaviour_basis == "evaluated":
                parts.append(
                    _part(
                        kind,
                        math.nan,
                        "rate",
                        status=STATUS_NOT_EVALUATED,
                        reason="no_evaluated_unit",
                        inputs=described,
                        sources=sources[kind],
                    )
                )
            else:
                reasons.append(f"no_evaluated_unit:{kind}")
                parts.append(
                    _part(
                        kind,
                        math.nan,
                        "rate",
                        status=STATUS_INSUFFICIENT,
                        reason="no_evaluated_unit",
                        inputs=described,
                        sources=sources[kind],
                    )
                )
        else:
            parts.append(_part(kind, rate, "rate", 1.0, inputs=described, sources=sources[kind]))
    polls = pool[pool["pollster_id"] == house]
    if polls.empty:
        reasons.append(f"no_polls:{PARTY_COMMISSIONED}")
        parts.append(
            _part(
                PARTY_COMMISSIONED,
                math.nan,
                "rate",
                status=STATUS_INSUFFICIENT,
                reason="no_polls",
                sources=sources[PARTY_COMMISSIONED],
            )
        )
    else:
        commissioned = polls[polls["sponsor_type"].isin(PARTY_SPONSOR_TYPES)]
        named_by = ", ".join(
            f"{k}: {v}" for k, v in sorted(commissioned["sponsor_source"].value_counts().items())
        )
        described = (
            f"{len(commissioned)} of {len(polls)} polls with sponsor_type party or candidate"
            + (f" (named by {named_by})" if named_by else "")
        )
        parts.append(
            _part(
                PARTY_COMMISSIONED,
                len(commissioned) / len(polls),
                "rate",
                1.0,
                inputs=described,
                sources=sources[PARTY_COMMISSIONED],
            )
        )
    if reasons:
        return Component(
            status=STATUS_INSUFFICIENT,
            reason=";".join(reasons),
            sources="; ".join(sources.values()),
            parts=parts,
        )
    used = [p for p in parts if p["status"] == STATUS_OK]
    raw = sum(float(p["raw_value"]) for p in used)  # type: ignore[arg-type]
    return Component(
        raw=raw,
        inputs="sum of " + ", ".join(f"{p['part']} {float(p['raw_value']):.3f}" for p in used),  # type: ignore[arg-type]
        sources="; ".join(sources.values()),
        parts=parts,
    )


def track_record_component(cov: Coverage, house: str) -> Component:
    """M-5.1e (D-6): the number of elections with a final poll."""
    n = cov.n_elections[house]
    return Component(
        raw=float(n),
        inputs=f"final polls in {n} election(s): {', '.join(cov.elections[house]) or 'none'}",
        sources=f"build/errors/final_polls.csv: {house}",
    )


# --- The score ------------------------------------------------------------------------------


@dataclass(frozen=True)
class TrustResult:
    components: pd.DataFrame
    scores: pd.DataFrame
    explanations: pd.DataFrame
    settings: pd.DataFrame
    sensitivity: pd.DataFrame | None = None


def _rated(cov: Coverage, settings: TrustSettings) -> list[str]:
    return [h for h in cov.houses if cov.n_elections[h] >= settings.min_elections_for_grade]


def compute_components(
    inputs: TrustInputs, settings: TrustSettings
) -> tuple[
    Coverage,
    dict[str, dict[str, Component]],
    dict[str, dict[str, float]],
    dict[str, int],
    list[str],
]:
    """Raw values of every component, and their percentiles among the pool (D-1)."""
    cov = coverage(inputs)
    pool_polls = poll_pool(inputs)
    weights = election_weights(cov.election_dates, settings.recency_half_life_years)
    rated = _rated(cov, settings)
    pool_houses = rated if settings.pool == "rated" else list(cov.houses)
    basis_houses = pool_houses or list(cov.houses)
    values: dict[str, dict[str, Component]] = {}
    for house in cov.houses:
        values[house] = {
            ACCURACY: accuracy_component(inputs, house, weights, settings),
            BIAS: bias_component(inputs, house, settings),
            TRANSPARENCY: transparency_component(pool_polls, house),
            BEHAVIOUR: behaviour_component(inputs, pool_polls, house, basis_houses, settings),
            TRACK_RECORD: track_record_component(cov, house),
        }
    pct: dict[str, dict[str, float]] = {h: {} for h in cov.houses}
    pool_size: dict[str, int] = {}
    for component in COMPONENTS:
        members = {
            h: values[h][component].raw
            for h in pool_houses
            if values[h][component].status == STATUS_OK
        }
        pool_size[component] = len(members)
        result = percentiles(members, HIGHER_IS_BETTER[component], settings.tie_tolerance)
        for house, value in result.items():
            pct[house][component] = value
    return cov, values, pct, pool_size, pool_houses


def _component_rows(
    cov: Coverage,
    values: Mapping[str, Mapping[str, Component]],
    pct: Mapping[str, Mapping[str, float]],
    pool_size: Mapping[str, int],
    pool_houses: Sequence[str],
    settings: TrustSettings,
) -> pd.DataFrame:
    records = []
    for house in cov.houses:
        for component in COMPONENTS:
            value = values[house][component]
            percentile = pct[house].get(component, math.nan)
            status, reason = value.status, value.reason
            if status == STATUS_OK and house not in pool_houses:
                status, reason = STATUS_NOT_RATED, "below_min_elections"
            elif status == STATUS_OK and math.isnan(percentile):
                status, reason = STATUS_INSUFFICIENT, "pool_too_small"
            weight = settings.weights[component]
            direction = "higher_is_better" if HIGHER_IS_BETTER[component] else "lower_is_better"
            records.append(
                {
                    "pollster_id": house,
                    "component": component,
                    "method": METHOD_IDS[component],
                    "level": "component",
                    "part": "",
                    "raw_value": value.raw,
                    "unit": UNITS[component],
                    "direction": direction,
                    "percentile": percentile if status == STATUS_OK else math.nan,
                    "pool_size": pool_size[component],
                    "weight": weight,
                    "points": weight * percentile if status == STATUS_OK else math.nan,
                    "part_weight": math.nan,
                    "status": status,
                    "reason": reason,
                    "inputs": value.inputs,
                    "sources": value.sources,
                    "notices": ";".join(value.notices),
                }
            )
            for part in value.parts:
                records.append(
                    {
                        "pollster_id": house,
                        "component": component,
                        "method": METHOD_IDS[component],
                        "level": "part",
                        "direction": direction,
                        "percentile": math.nan,
                        "pool_size": math.nan,
                        "weight": math.nan,
                        "points": math.nan,
                        "notices": "",
                        **part,
                    }
                )
    return pd.DataFrame.from_records(records, columns=list(COMPONENT_COLUMNS))


def _score_rows(
    cov: Coverage, components: pd.DataFrame, inputs: TrustInputs, settings: TrustSettings
) -> pd.DataFrame:
    names = dict(
        zip(inputs["pollsters"]["pollster_id"], inputs["pollsters"]["short_name"], strict=True)
    )
    all_provisional = max(cov.n_elections.values(), default=0) <= settings.provisional_max_elections
    top = components[components["level"] == "component"]
    records = []
    for house in cov.houses:
        n = cov.n_elections[house]
        rows = top[top["pollster_id"] == house].set_index("component")
        raw = score = math.nan
        grade = ""
        if n < settings.min_elections_for_grade:
            status = grade_status = STATUS_NO_GRADE_YET
            reason = f"below_min_elections:{n}<{settings.min_elections_for_grade}"
        else:
            missing = [c for c in COMPONENTS if rows.loc[c, "status"] != STATUS_OK]
            if missing:
                status = grade_status = STATUS_INSUFFICIENT
                reason = "component_insufficient:" + ";".join(missing)
            else:
                raw = float(
                    sum(settings.weights[c] * rows.loc[c, "percentile"] for c in COMPONENTS)
                )
                score = shrink(raw, n, settings.n0)
                grade = grade_of(score, settings)
                status, grade_status, reason = STATUS_OK, GRADED, ""
        records.append(
            {
                "pollster_id": house,
                "short_name": names.get(house, house),
                "n_elections": n,
                "elections": ";".join(cov.elections[house]),
                "n_elections_any_poll": cov.n_any_poll[house],
                "raw_score": raw,
                "score": score,
                "max_score": shrink(100.0, n, settings.n0) if n else math.nan,
                "grade": grade,
                "grade_status": grade_status,
                "provisional": n <= settings.provisional_max_elections
                or all_provisional
                or not settings.weights_validated,
                "certainty": certainty_of(n, settings),
                "pool_size": int(top.loc[top["component"] == TRACK_RECORD, "pool_size"].iloc[0]),
                "status": status,
                "reason": reason,
            }
        )
    return pd.DataFrame.from_records(records, columns=list(SCORE_COLUMNS))


def settings_table(
    settings: TrustSettings, cov: Coverage, graded_elections: Sequence[str] = ()
) -> pd.DataFrame:
    """Every parameter and T-043 choice of the run, one row each."""
    weights = election_weights(cov.election_dates, settings.recency_half_life_years)
    rows: list[tuple[str, object, str, str]] = [
        (
            "graded_elections",
            ";".join(sorted(graded_elections)),
            "M-5.5",
            "ADR-0020: the elections every M-5 input uses (an annulled round is descriptive only)",
        ),
        *(
            (
                f"weight_{c}",
                settings.weights[c],
                METHOD_IDS[c],
                "M-5.1 default; not validated (M-5.4)",
            )
            for c in COMPONENTS
        ),
        ("n0", settings.n0, "M-5.2", "shrinkage strength, elections"),
        *(
            (f"grade_{g}_min", t, "M-5.2", "lowest score of the grade")
            for g, t in settings.grade_thresholds
        ),
        ("grade_modifiers", "none", "M-5.2", "T-043 D-7"),
        (
            "min_elections_for_grade",
            settings.min_elections_for_grade,
            "M-5.2",
            "ADR-0010: no grade below",
        ),
        ("certainty_medium_from", settings.certainty_bounds[0], "M-5.2", "elections"),
        ("certainty_high_from", settings.certainty_bounds[1], "M-5.2", "elections"),
        (
            "provisional_max_elections",
            settings.provisional_max_elections,
            "M-5.2",
            "grades on at most this many elections are provisional",
        ),
        (
            "weights_validated",
            settings.weights_validated,
            "M-5.4",
            "T-070: until the weights are validated out of sample, every grade is provisional",
        ),
        (
            "elections_covered",
            "final_poll",
            "M-5.1e",
            "T-043 D-6: elections with a final poll (ADR-0010)",
        ),
        ("pool", settings.pool, "M-5.1", "T-043 D-1: percentile pool"),
        ("percentile", "mid_rank", "M-5.1", "T-043 D-1: 100*(worse + tied/2)/(H-1)"),
        ("tie_tolerance", settings.tie_tolerance, "M-5.1", "T-043 D-1"),
        (
            "recency_half_life_years",
            "equal"
            if settings.recency_half_life_years is None
            else settings.recency_half_life_years,
            "M-5.1a",
            "T-043 D-2",
        ),
        (
            "recency_reference_date",
            max(cov.election_dates.values()).isoformat() if cov.election_dates else "",
            "M-5.1a",
            "most recent election day of the inputs",
        ),
        *((f"election_weight_{e}", w, "M-5.1a", "T-043 D-2") for e, w in sorted(weights.items())),
        ("accuracy_measure", settings.accuracy_measure, "M-5.1a", "T-043 D-9"),
        ("bias_measure", settings.bias_measure, "M-5.1b", "T-043 D-3: max_j |mean_E m| x P(side)"),
        ("bias_min_units", settings.bias_min_units, "M-5.1b", "T-043 D-3"),
        (
            "behaviour_basis",
            settings.behaviour_basis,
            "M-5.1d",
            "T-043 D-4: a flag penalty enters only if every pooled house was evaluated",
        ),
        (
            "behaviour_penalties",
            ";".join(PENALTIES),
            "M-5.1d",
            "rates in [0,1], summed; 'others' never counts (T-042 Q-4)",
        ),
        ("herding_penalty_rule", "flag and ci90_high < 1", "M-5.1d", "owner decision, T-041 Q3"),
        (
            "party_sponsor_types",
            ";".join(sorted(PARTY_SPONSOR_TYPES)),
            "M-5.1d",
            "any sponsor_source (DATA_MODEL 6.11)",
        ),
        (
            "affiliations",
            "context_only",
            "M-5.1d",
            "T-043 D-4: listed in explanations, not scored in v1",
        ),
        ("transparency_polls", "headline, published before election day", "M-5.3", "T-043 D-5"),
        (
            "transparency_items",
            ";".join(TRANSPARENCY_ITEMS),
            "M-5.3",
            "client scores only for sponsor_source = pollster",
        ),
        (
            "missing_components",
            "insufficient_data",
            "M-5.1",
            "T-043 D-8: no renormalisation, nothing imputed",
        ),
    ]
    return pd.DataFrame.from_records(rows, columns=list(SETTINGS_COLUMNS))


# --- Explanations ---------------------------------------------------------------------------


def _entity_label(inputs: TrustInputs, lean_id: str) -> str:
    names = dict(
        zip(inputs["entities"]["entity_id"], inputs["entities"]["short_name"], strict=True)
    )
    bias = inputs["bias"]
    entities = bias.loc[bias["lean_id"] == lean_id, "entities"]
    ids = entities.iloc[0].split(";") if not entities.empty and entities.iloc[0] else [lean_id]
    return " / ".join(names.get(e, e) for e in ids)


def _name(inputs: TrustInputs, entity_id: str) -> str:
    names = dict(
        zip(inputs["entities"]["entity_id"], inputs["entities"]["short_name"], strict=True)
    )
    return names.get(entity_id, entity_id)


def _raw_text(component: str, raw: float) -> str:
    if math.isnan(raw):
        return "n/a"
    if UNITS[component] == "pp":
        return f"{raw:+.2f} pp" if component == ACCURACY else f"{raw:.2f} pp"
    if component == TRANSPARENCY:
        return f"{raw:.0f}% of items"
    if component == BEHAVIOUR:
        return f"penalty {raw:.2f}"
    return f"{raw:.0f} elections"


def explain(
    inputs: TrustInputs,
    cov: Coverage,
    values: Mapping[str, Mapping[str, Component]],
    components: pd.DataFrame,
    scores: pd.DataFrame,
    settings: TrustSettings,
) -> pd.DataFrame:
    """Templated, neutral reasons per house (ADR-0003): what drove the grade, what is missing."""
    records: list[dict[str, object]] = []
    top = components[components["level"] == "component"]
    verdicts = inputs["verdicts"]
    hee = inputs["house_election_error"]
    affiliations = inputs["affiliations"]
    pool_polls = poll_pool(inputs)
    all_provisional = max(cov.n_elections.values(), default=0) <= settings.provisional_max_elections
    for score in scores.itertuples():
        house = score.pollster_id
        order = 0

        def add(
            kind: str,
            code: str,
            text: str,
            component: str = "",
            value: object = "",
            house: str = house,
        ) -> None:
            nonlocal order
            order += 1
            records.append(
                {
                    "pollster_id": house,
                    "order": order,
                    "kind": kind,
                    "code": code,
                    "component": component,
                    "value": value,
                    "text": text,
                }
            )

        rows = top[top["pollster_id"] == house].set_index("component")
        rated = rows[rows["status"] == STATUS_OK]
        n = int(score.n_elections)
        if score.grade_status == GRADED:
            prefix = "Provisional grade" if score.provisional else "Grade"
            add(
                "summary",
                GRADED,
                f"{prefix} {score.grade}: score {score.score:.1f} of a possible "
                f"{score.max_score:.0f}, from final polls in {n} elections (certainty "
                f"{score.certainty}). Each component is a percentile among the "
                f"{score.pool_size} houses rated against the official result.",
                value=score.grade,
            )
        elif score.grade_status == STATUS_NO_GRADE_YET:
            add(
                "summary",
                STATUS_NO_GRADE_YET,
                f"No grade yet: final polls in {n} election(s); a grade needs "
                f"{settings.min_elections_for_grade}. The findings below are shown with their "
                "uncertainty.",
            )
        else:
            missing = [c for c in COMPONENTS if rows.loc[c, "status"] != STATUS_OK]
            add(
                "summary",
                STATUS_INSUFFICIENT,
                "No score: " + ", ".join(LABELS[c] for c in missing) + " cannot be computed "
                "from the inputs listed below; no value is filled in.",
            )
        if not rated.empty:
            contribution = {
                c: settings.weights[c] * (rated.loc[c, "percentile"] - 50.0) for c in rated.index
            }
            best, worst = max(contribution.values()), min(contribution.values())
            for kind, target, present in (
                ("strongest_component", best, best > settings.tie_tolerance),
                ("weakest_component", worst, worst < -settings.tie_tolerance),
            ):
                if not present:
                    side = "above" if kind == "strongest_component" else "below"
                    add(
                        "note",
                        f"no_component_{side}_middle",
                        f"No component is {side} the middle of the houses rated (percentile 50).",
                    )
                    continue
                for c in COMPONENTS:
                    if c not in contribution or abs(contribution[c] - target) > 1e-9:
                        continue
                    pct = rated.loc[c, "percentile"]
                    add(
                        kind,
                        c,
                        f"{LABELS[c].capitalize()} ({METHOD_IDS[c]}): percentile {pct:.0f} "
                        f"among {int(rated.loc[c, 'pool_size'])} houses (raw "
                        f"{_raw_text(c, rated.loc[c, 'raw_value'])}); weight "
                        f"{settings.weights[c]:.0%}, {contribution[c]:+.1f} points of the raw "
                        "score against the middle (50).",
                        c,
                        pct,
                    )
        for c in COMPONENTS:
            if rows.loc[c, "status"] == STATUS_INSUFFICIENT:
                add(
                    "missing_input",
                    str(rows.loc[c, "reason"]),
                    f"{LABELS[c].capitalize()} ({METHOD_IDS[c]}) has no value: "
                    f"{rows.loc[c, 'reason']} (source: {rows.loc[c, 'sources']}).",
                    c,
                )
            elif rows.loc[c, "status"] == STATUS_NOT_RATED:
                add(
                    "context",
                    "not_rated_value",
                    f"{LABELS[c].capitalize()} ({METHOD_IDS[c]}): "
                    f"{_raw_text(c, rows.loc[c, 'raw_value'])}; not ranked, the house has "
                    f"fewer than {settings.min_elections_for_grade} elections.",
                    c,
                    rows.loc[c, "raw_value"],
                )
        if score.grade_status == GRADED and score.provisional:
            if all_provisional:
                text = (
                    f"Provisional: final polls in at most {settings.provisional_max_elections} "
                    "elections for every house (M-5.2, ADR-0010); more elections are needed for "
                    "a final grade."
                )
            else:
                text = (
                    f"Provisional: final polls in {n} elections, and the component weights are "
                    "not validated out of sample yet (M-5.2, M-5.4, ADR-0010); more elections "
                    "are needed for a final grade."
                )
            add("note", "provisional", text)
        if score.grade_status == GRADED:
            share = n / (n + settings.n0)
            add(
                "note",
                "max_score",
                f"With N = {n} and N0 = {settings.n0} the score keeps {share:.0%} of the "
                f"weighted percentiles and moves the rest to 50, so it is at most "
                f"{score.max_score:.0f}"
                + (" and grade A cannot be reached yet." if score.max_score < 85 else "."),
                value=score.max_score,
            )
        add(
            "note",
            "weights_not_validated",
            "The component weights are the M-5.1 defaults; they are not validated out of "
            "sample (M-5.4 needs more elections).",
        )
        if score.grade_status == GRADED and score.pool_size <= 4:
            add(
                "note",
                "few_houses",
                f"With {score.pool_size} houses rated, a percentile takes only a few values; a "
                "small difference in a raw value can move a house by 25 to 50 points.",
            )
        polls = pool_polls[pool_polls["pollster_id"] == house]
        unverified = int((~polls["verified"].map(_true).astype(bool)).sum())
        if unverified:
            add(
                "note",
                "unverified_polls",
                f"{unverified} of {len(polls)} polls are recorded with verified = false (the "
                "values come from a media report, not checked against the pollster's own "
                "publication).",
                value=unverified,
            )
        _context_accuracy(add, components, house)
        _context_bias(add, inputs, values[house][BIAS], hee, house)
        _context_verdicts(add, verdicts, house)
        _context_behaviour(add, inputs, components, house, polls)
        for row in affiliations[affiliations["pollster_id"] == house].itertuples():
            add(
                "context",
                "affiliation",
                f"Recorded {row.relation} relation with {row.counterpart_name} "
                f"({row.period_start or 'start unknown'}): {row.description} "
                f"(verified = {row.verified}; not scored in v1).",
                BEHAVIOUR,
                row.relation,
            )
    return pd.DataFrame.from_records(records, columns=list(EXPLANATION_COLUMNS))


def _context_accuracy(add: Any, components: pd.DataFrame, house: str) -> None:
    parts = components[
        (components["pollster_id"] == house)
        & (components["component"] == ACCURACY)
        & (components["level"] == "part")
    ]
    for part in parts.itertuples():
        add(
            "context", "accuracy_election", f"{part.part}: {part.inputs}.", ACCURACY, part.raw_value
        )


def _context_bias(
    add: Any, inputs: TrustInputs, value: Component, hee: pd.DataFrame, house: str
) -> None:
    driver = value.context.get("driver")
    bias = inputs["bias"]
    if driver is not None:
        row = bias[(bias["pollster_id"] == house) & (bias["lean_id"] == driver)].iloc[0]
        m, b = _num(row["m_mean"]), _num(row["b_mean"])
        side = "above" if m > 0 else "below"
        p = _num(row["p_m_positive"]) if m > 0 else _num(row["p_m_negative"])
        text = (
            f"Largest consistent deviation: {_entity_label(inputs, str(driver))}, mean over "
            f"{row['n_units']} election(s) {m:+.1f} pp against the result (90% interval "
            f"[{_num(row['m_ci90_low']):+.1f}, {_num(row['m_ci90_high']):+.1f}]); probability "
            f"that it lies {side} the result {p:.2f}."
        )
        if not math.isnan(b):
            text += (
                f" Of this, {m - b:+.1f} pp is the miss all houses shared and {b:+.1f} pp the "
                "house's own part."
            )
        add("context", "bias_driver", text, BIAS, value.raw)
        if not math.isnan(b) and abs(m - b) > abs(b):
            add(
                "note",
                "bias_mainly_shared_miss",
                "Most of this deviation is a miss that all houses shared in the same "
                "election(s), not the house's own lean.",
                BIAS,
            )
    rows = hee[hee["pollster_id"] == house]
    if not rows.empty:
        rows = rows.assign(_abs=rows["m_mean"].map(lambda v: abs(_num(v))))
        worst = rows.sort_values("_abs", ascending=False).iloc[0]
        add(
            "context",
            "largest_election_miss",
            f"Largest single-election deviation: {_name(inputs, str(worst['entity_id']))} in "
            f"{worst['election_id']}, {_num(worst['m_mean']):+.1f} pp (90% interval "
            f"[{_num(worst['m_ci90_low']):+.1f}, {_num(worst['m_ci90_high']):+.1f}]; observed "
            f"final poll {_num(worst['e']):+.1f} pp); the miss shared by all houses there was "
            f"{_num(worst['gamma_mean']):+.1f} pp.",
            BIAS,
            _num(worst["m_mean"]),
        )


def _context_verdicts(add: Any, verdicts: pd.DataFrame, house: str) -> None:
    rows = verdicts[verdicts["pollster_id"] == house]
    if rows.empty:
        return
    counts = rows["verdict"].value_counts()
    labels = (
        ("close", "close to the result"),
        ("constant_above", "constantly above"),
        ("constant_below", "constantly below"),
        ("unclear", "unclear"),
        (STATUS_INSUFFICIENT, "insufficient data"),
    )
    text = ", ".join(f"{int(counts.get(k, 0))} {label}" for k, label in labels)
    add(
        "context",
        "campaign_verdicts",
        f"Campaign polls against the result (M-3.5), per election and party: {text}.",
        ACCURACY,
        len(rows),
    )


def _context_behaviour(
    add: Any, inputs: TrustInputs, components: pd.DataFrame, house: str, polls: pd.DataFrame
) -> None:
    parts = components[
        (components["pollster_id"] == house)
        & (components["component"] == BEHAVIOUR)
        & (components["level"] == "part")
    ].set_index("part")
    for kind, method in ((CONVERGENCE, "M-3.3"), (HERDING, "M-3.4")):
        units = flag_units(inputs[kind], kind)
        for election_id, entities in sorted(units.flagged.get(house, {}).items()):
            names = ", ".join(_name(inputs, e) for e in sorted(entities))
            status = parts.loc[kind, "status"] if kind in parts.index else ""
            scored = (
                "not scored: " + str(parts.loc[kind, "reason"]) if status != STATUS_OK else "scored"
            )
            what = (
                "an early deviation from the other houses' average that narrowed near the vote"
                if kind == CONVERGENCE
                else "polls more stable than sampling and the market allow"
            )
            add(
                "context",
                f"{kind}_flag",
                f"{method} flag in {election_id} on {names}: {what} ({scored}).",
                BEHAVIOUR,
                election_id,
            )
        if kind in parts.index and parts.loc[kind, "status"] == STATUS_NOT_IN_BASIS:
            add(
                "note",
                "penalty_not_in_basis",
                f"The {kind} check ({method}) could be evaluated for only some of the houses "
                "rated, so it is left out of the behaviour component for every house "
                "(T-043 D-4).",
                BEHAVIOUR,
                kind,
            )
    commissioned = polls[polls["sponsor_type"].isin(PARTY_SPONSOR_TYPES)]
    if not commissioned.empty:
        add(
            "context",
            "party_commissioned",
            f"{len(commissioned)} of {len(polls)} polls were commissioned by a party or a "
            "candidate, as recorded (client named by: "
            + ", ".join(sorted(set(commissioned["sponsor_source"])))
            + ").",
            BEHAVIOUR,
            len(commissioned),
        )


# --- Run ------------------------------------------------------------------------------------


def compute_trust(inputs: TrustInputs, settings: TrustSettings | None = None) -> TrustResult:
    """The trust score of every house (M-5.1 to M-5.3), without the sensitivity table."""
    settings = settings or TrustSettings.from_config()
    cov, values, pct, pool_size, pool_houses = compute_components(inputs, settings)
    components = _component_rows(cov, values, pct, pool_size, pool_houses, settings)
    scores = _score_rows(cov, components, inputs, settings)
    explanations = explain(inputs, cov, values, components, scores, settings)
    return TrustResult(
        components=components,
        scores=scores,
        explanations=explanations,
        settings=settings_table(settings, cov, list(inputs["elections"]["election_id"])),
    )


SENSITIVITY_VARIANTS: tuple[tuple[str, str, dict[str, Any]], ...] = (
    ("R1", "equal election weights", {"recency_half_life_years": None}),
    ("R2", "recency half-life 2 years", {"recency_half_life_years": 2.0}),
    ("R3", "recency half-life 8 years", {"recency_half_life_years": 8.0}),
    ("A1", "accuracy = recency-weighted mae_common", {"accuracy_measure": "mae_common"}),
    ("B1", "bias over entities with >= 2 units", {"bias_min_units": 2}),
    ("B2", "bias = mean over elections of |m| x P(side)", {"bias_measure": "mean_abs_m"}),
    ("B3", "bias from b (net of the common miss)", {"bias_measure": "b"}),
    ("H1", "behaviour on evaluated units only", {"behaviour_basis": "evaluated"}),
    ("H2", "behaviour strict", {"behaviour_basis": "strict"}),
    ("P1", "pool = every house with a value", {"pool": "all"}),
    ("W1", "equal weights", {"weights": dict.fromkeys(COMPONENTS, 0.2)}),
)
"""The sensitivity grid of the T-043 Log, fixed before the output was seen."""

SCOPE_VARIANT: tuple[str, str] = (
    "G1",
    "every analysis election graded (the annulled round counts; ADR-0020)",
)
"""The scope variant of ADR-0020 (T-070): the default settings on
:attr:`TrustInputs.every_election`, i.e. ``graded_elections = analysis_elections``."""


def _sensitivity_records(
    name: str, description: str, scores: pd.DataFrame, base: pd.DataFrame
) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for row in scores.itertuples():
        known = row.pollster_id in base.index
        b_score = base.loc[row.pollster_id, "score"] if known else math.nan
        b_grade = base.loc[row.pollster_id, "grade"] if known else ""
        records.append(
            {
                "variant": name,
                "description": description,
                "pollster_id": row.pollster_id,
                "raw_score": row.raw_score,
                "score": row.score,
                "grade": row.grade,
                "grade_status": row.grade_status,
                "baseline_score": b_score,
                "baseline_grade": b_grade,
                "score_change": row.score - b_score,
                "grade_changed": (row.grade or "") != (b_grade or ""),
                "n_elections": row.n_elections,
                "baseline_n_elections": base.loc[row.pollster_id, "n_elections"] if known else "",
                "certainty": row.certainty,
                "baseline_certainty": base.loc[row.pollster_id, "certainty"] if known else "",
            }
        )
    return records


def sensitivity(
    inputs: TrustInputs, settings: TrustSettings, baseline: pd.DataFrame
) -> pd.DataFrame:
    """Score, grade, ``N`` and certainty of every house under each variant, against the
    baseline: the T-043 grid (:data:`SENSITIVITY_VARIANTS`), then, when the inputs carry
    :attr:`TrustInputs.every_election`, the scope variant :data:`SCOPE_VARIANT` (ADR-0020)."""
    base = baseline.set_index("pollster_id")
    records = []
    for name, description, changes in SENSITIVITY_VARIANTS:
        scores = compute_trust(inputs, replace(settings, **changes)).scores
        records += _sensitivity_records(name, description, scores, base)
    if inputs.every_election is not None:
        scores = compute_trust(inputs.every_election, settings).scores
        records += _sensitivity_records(*SCOPE_VARIANT, scores, base)
    return pd.DataFrame.from_records(records, columns=list(SENSITIVITY_COLUMNS))


def analyze(
    inputs: TrustInputs, settings: TrustSettings | None = None, with_sensitivity: bool = True
) -> TrustResult:
    """:func:`compute_trust` plus, optionally, the sensitivity table."""
    settings = settings or TrustSettings.from_config()
    result = compute_trust(inputs, settings)
    if not with_sensitivity:
        return result
    return replace(result, sensitivity=sensitivity(inputs, settings, result.scores))


def _fmt(value: object, spec: str = ".1f") -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)) or value == "":
        return "-"
    return format(value, spec) if isinstance(value, (int, float)) else str(value)


def summarize(result: TrustResult) -> str:
    """A plain-text table of the scores and the component percentiles."""
    out = io.StringIO()
    out.write("Trust score v1 (METHODOLOGY M-5.1 to M-5.3).\n" + NOTE + "\n\n")
    top = result.components[result.components["level"] == "component"]
    table = []
    for row in result.scores.itertuples():
        comps = top[top["pollster_id"] == row.pollster_id].set_index("component")
        table.append(
            {
                "house": row.short_name,
                "N": row.n_elections,
                **{
                    METHOD_IDS[c][-1]: _fmt(comps.loc[c, "percentile"], ".0f")
                    if comps.loc[c, "status"] == STATUS_OK
                    else comps.loc[c, "status"]
                    for c in COMPONENTS
                },
                "raw": _fmt(row.raw_score),
                "score": _fmt(row.score),
                "max": _fmt(row.max_score, ".0f"),
                "grade": row.grade or row.grade_status,
                "provisional": row.provisional,
                "certainty": row.certainty,
            }
        )
    out.write(pd.DataFrame(table).to_string(index=False) + "\n")
    out.write("Columns a-e: percentile of M-5.1a ... M-5.1e among the houses rated.\n")
    if result.sensitivity is not None:
        changed = result.sensitivity[result.sensitivity["grade_changed"]]
        out.write(
            f"Sensitivity: {result.sensitivity['variant'].nunique()} variants, {len(changed)} "
            "(variant, house) grade changes.\n"
        )
    return out.getvalue()


def write_outputs(result: TrustResult, output: Path) -> list[Path]:
    """Write the tables of ``build/trust/``."""
    output.mkdir(parents=True, exist_ok=True)
    frames = {
        "components": result.components,
        "scores": result.scores,
        "explanations": result.explanations,
        "settings": result.settings,
    }
    if result.sensitivity is not None:
        frames["sensitivity"] = result.sensitivity
    written = []
    for name, frame in frames.items():
        path = output / f"{name}.csv"
        frame.to_csv(path, index=False, lineterminator="\n")
        written.append(path)
    return written


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "trust",
        help="Trust score v1: components, provisional grade and certainty (METHODOLOGY M-5).",
        description=(
            "Read the tables of sondaje errors, relative, bayes, convergence, herding and "
            "campaign-accuracy from the build directory, and the registries and polls.csv "
            "from the data directory, and compute the M-5 trust score of every house. Writes "
            "components.csv, scores.csv, explanations.csv, settings.csv and sensitivity.csv."
        ),
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--build-dir",
        type=Path,
        default=Path("build"),
        help="directory with the upstream tables (default: build)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build") / "trust",
        help="output directory (default: build/trust)",
    )
    parser.add_argument(
        "--no-sensitivity", action="store_true", help="skip the sensitivity variants"
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(errors="backslashreplace")
    try:
        inputs = load_inputs(args.build_dir, args.data_dir)
        result = analyze(inputs, with_sensitivity=not args.no_sensitivity)
    except (TrustInputError, KeyError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    out.write(summarize(result))
    written = write_outputs(result, args.output)
    out.write(f"wrote {', '.join(p.name for p in written)} to {args.output}\n")
    return 0

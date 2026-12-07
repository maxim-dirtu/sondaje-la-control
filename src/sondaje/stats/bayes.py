"""Hierarchical Bayesian bias model (METHODOLOGY M-4.4).

The model of M-4.4, per compared entity ``j``::

    e_i         = b_{h[i],j} + gamma_{E[i],j} + eps_i
    eps_i       ~ N(0, sigma_i^2 + tau_eps^2)    sigma_i from M-4.1 (sampling error)
    b_{h,j}     ~ N(0, tau_b^2)                  house term, partially pooled
    gamma_{E,j} ~ N(0, tau_gamma^2)              miss shared by every house at election E

``tau_eps`` is the non-sampling error of a single poll (T-040 D-7); ``tau_eps = 0`` is the
model as M-4.4 first wrote it (a sensitivity option). The scales ``tau_b``, ``tau_gamma`` and
``tau_eps`` are shared by every entity and get the priors of :class:`BayesSettings`. The
primary, result-anchored output is ``m_{h,E,j} = b_{h,j} + gamma_{E,j}``, the house's expected
signed error against the official result at election ``E`` (ADR-0016, owner decision Q7), and
its mean over the house's elections; ``b`` is the house's deviation **net of the common miss**
(secondary context) and ``gamma`` the common miss itself.

Inputs are never recomputed: one unit per (house, election, entity) from the final poll of the
(house, election) (M-1.3, M-1.6), with ``e`` (M-2.1) and ``sigma_i`` (the M-4.1 ``se``) from
:func:`sondaje.stats.significance.poll_z_scores`, and the entity identity across elections of
:func:`sondaje.stats.significance.lean_units` (``attribution``, M-4.5). The common "others" is
left out. The decisions behind every choice are in the T-040 task Log.

Engine (T-040 D-3): with known ``sigma_i`` the model is linear-Gaussian. Given the scales, the
marginal likelihood of each entity's errors and the conditional posterior of its ``b`` and
``gamma`` are closed-form; the scales are integrated numerically on a grid over
``[0, tau_max]``. Every reported quantity is a linear combination of ``b`` and ``gamma``, so its
posterior is an exact mixture of normals: the mean, the equal-tailed 90% interval and the sign
probabilities carry no sampling noise and need no seed. Fit checks replace R-hat: the posterior
mass near ``tau_max`` must be small, and a grid of half the resolution must give the same
results within ``grid_tolerance``.
Wording is neutral (ADR-0003): a positive ``m`` means the house's polls are expected to put
the entity above its official result (a systematic deviation, a statistical lean); it says
nothing about a motive. With 3 elections or fewer every estimate is preliminary (ADR-0007),
and the posterior is often close to the prior: that is a result, not a failure.
"""

import argparse
import io
import math
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import numpy as np
import pandas as pd
from scipy import optimize, special

from sondaje.config import MethodologyConfig
from sondaje.metrics.errors import ErrorMetrics, MetricsInputError, compute_errors
from sondaje.prep import OTHERS, PrepError, prepare
from sondaje.stats.significance import (
    ATTRIBUTIONS,
    Z_DEGENERATE_RESULT,
    Z_NO_SAMPLE_SIZE,
    Z_OK,
    lean_units,
    poll_z_scores,
)

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

PRIOR_FAMILIES: tuple[str, ...] = ("halfnormal", "halfcauchy", "uniform")
"""Prior families of ``tau_b`` and ``tau_gamma`` (each truncated to ``[0, tau_max]``)."""

STATUS_OK = "ok"
STATUS_FEW_UNITS = "few_units"
STATUS_INSUFFICIENT = "insufficient_data"
STATUS_NOT_CONVERGED = "not_converged"
B_NOT_IDENTIFIED = "not_identified"

REASON_NO_UNITS = "below_min_units"
CHECK_EDGE_MASS = "tau_mass_near_tau_max"
CHECK_GRID = "grid_refinement_changes_results"

NOTICE_TWO_CANDIDATE = "two_candidate_mirror"
NOTICE_N_METHOD = "n_method_sample_size"
NOTICE_NO_PEER = "no_peer_in_election"
N_SAMPLE = "sample_size"

UNIT_COLUMNS: tuple[str, ...] = (
    "pollster_id",
    "election_id",
    "unit_id",
    "poll_id",
    "entity_id",
    "lean_id",
    "days_before",
    "n_method",
    "r",
    "e",
    "sigma",
    "input_status",
    "notices",
)
"""Columns of :attr:`BayesResult.units`, in order."""

BIAS_COLUMNS: tuple[str, ...] = (
    "pollster_id",
    "lean_id",
    "entities",
    "elections",
    "n_units",
    "obs_mean_e",
    "m_mean",
    "m_sd",
    "m_ci90_low",
    "m_ci90_high",
    "p_m_positive",
    "p_m_negative",
    "b_mean",
    "b_sd",
    "b_ci90_low",
    "b_ci90_high",
    "p_positive",
    "p_negative",
    "b_status",
    "status",
    "reason",
    "notices",
    "preliminary",
)
"""Columns of :attr:`BayesResult.bias` (``bias.csv``), in order."""

ELECTION_MISS_COLUMNS: tuple[str, ...] = (
    "election_id",
    "lean_id",
    "entity_id",
    "n_houses",
    "houses",
    "obs_mean_e",
    "gamma_mean",
    "gamma_sd",
    "gamma_ci90_low",
    "gamma_ci90_high",
    "p_positive",
    "p_negative",
    "m35_mean_final_e",
    "m35_common_verdict",
    "status",
    "reason",
    "notices",
)
"""Columns of :attr:`BayesResult.election_miss` (``election_miss.csv``), in order."""

HOUSE_ELECTION_COLUMNS: tuple[str, ...] = (
    "election_id",
    "pollster_id",
    "unit_id",
    "poll_id",
    "lean_id",
    "entity_id",
    "days_before",
    "n_method",
    "r",
    "e",
    "sigma",
    "m_mean",
    "m_sd",
    "m_ci90_low",
    "m_ci90_high",
    "p_m_positive",
    "p_m_negative",
    "b_mean",
    "gamma_mean",
    "status",
    "reason",
    "notices",
    "preliminary",
)
"""Columns of :attr:`BayesResult.house_election_error` (``house_election_error.csv``)."""

DIAGNOSTIC_COLUMNS: tuple[str, ...] = ("name", "value", "note")
"""Columns of :attr:`BayesResult.diagnostics` (``diagnostics.csv``)."""

SENSITIVITY_COLUMNS: tuple[str, ...] = (
    "variant",
    "pollster_id",
    "lean_id",
    "n_units",
    "m_mean",
    "m_ci90_low",
    "m_ci90_high",
    "m_excludes_0",
    "b_mean",
    "b_ci90_low",
    "b_ci90_high",
    "b_excludes_0",
    "status",
)
"""Columns of the per-row prior-sensitivity table (``prior_sensitivity.csv``)."""

SENSITIVITY_SUMMARY_COLUMNS: tuple[str, ...] = (
    "variant",
    "description",
    "converged",
    "tau_b_median",
    "tau_gamma_median",
    "tau_eps_median",
    "n_m_excludes_0",
    "n_m_changed",
    "n_b_excludes_0",
    "n_b_changed",
    "max_abs_change_m",
    "max_abs_change_b",
)
"""Columns of the prior-sensitivity summary (``prior_sensitivity_summary.csv``)."""

NOTE = (
    "m is the house's expected signed error against the official result (primary, ADR-0016); "
    "b is its deviation net of the miss all houses share (secondary context); gamma is that "
    "common miss. A positive value means the entity was placed above its result: a systematic "
    "deviation or statistical lean, never evidence of a motive. With 3 elections or fewer "
    "every estimate is preliminary and often close to the prior."
)


@dataclass(frozen=True)
class Prior:
    """A prior on a scale parameter ``tau`` (pp), truncated to ``[0, tau_max]`` (T-040 D-2)."""

    family: str = "halfnormal"
    scale: float = 5.0

    def __post_init__(self) -> None:
        if self.family not in PRIOR_FAMILIES:
            raise ValueError(f"prior family must be one of {PRIOR_FAMILIES}")
        if self.family != "uniform" and not self.scale > 0:
            raise ValueError("prior scale must be > 0")

    def log_density(self, tau: np.ndarray) -> np.ndarray:
        """The unnormalized log density at ``tau`` (normalized later on the grid)."""
        if self.family == "halfnormal":
            return -0.5 * (tau / self.scale) ** 2
        if self.family == "halfcauchy":
            return -np.log1p((tau / self.scale) ** 2)
        return np.zeros_like(tau)

    def label(self) -> str:
        return "uniform" if self.family == "uniform" else f"{self.family}({self.scale:g})"

    @classmethod
    def parse(cls, text: str) -> "Prior":
        """``halfnormal:5``, ``halfcauchy:2.5`` or ``uniform``."""
        family, _, scale = text.partition(":")
        return cls(family.strip(), float(scale) if scale else 5.0)


@dataclass(frozen=True)
class BayesSettings:
    """The tunable choices of the model (METHODOLOGY M-4.4; T-040 D-2, D-3, D-6)."""

    tau_b_prior: Prior = field(default_factory=Prior)
    tau_gamma_prior: Prior = field(default_factory=Prior)
    tau_eps_prior: Prior | None = field(default_factory=Prior)
    """Prior of the non-sampling error scale ``tau_eps`` (T-040 D-7); ``None`` fixes
    ``tau_eps = 0``, the model of M-4.4 as first written (sampling error only)."""
    tau_max: float = 30.0
    """Upper end of the grid of every scale (pp); the priors are truncated here."""
    grid_points: int = 64
    """Cells per axis of the grid of the scales (``tau = tau_max · u²``, ``u`` uniform)."""
    credible_mass: float = 0.90
    """Mass of the equal-tailed credible interval."""
    min_units: int = 1
    """Usable (house, election) units for a reported (house, entity) estimate."""
    edge_mass_max: float = 0.01
    """Largest posterior mass allowed in the top 10% of ``[0, tau_max]`` for any scale."""
    grid_tolerance: float = 0.05
    """Largest change (pp) of a reported value allowed on a grid of half the resolution."""

    def __post_init__(self) -> None:
        if not self.tau_max > 0:
            raise ValueError("tau_max must be > 0")
        if self.grid_points < 10:
            raise ValueError("grid_points must be >= 10")
        if not 0 < self.credible_mass < 1:
            raise ValueError("credible_mass must be in (0, 1)")
        if self.min_units < 1:
            raise ValueError("min_units must be >= 1")


@dataclass(frozen=True)
class BayesResult:
    """The outputs of M-4.4 (see the module docstring and :data:`BIAS_COLUMNS` …).

    ``units``: the model inputs, one row per (house, election, entity) of a final poll.
    ``bias``: one row per (house, entity): ``m`` (the mean over the house's elections of
    ``b + gamma``, primary) and ``b`` (secondary), each with posterior mean, sd, 90% interval and
    sign probabilities; ``obs_mean_e`` is the plain mean of the observed errors, for
    comparison. ``election_miss``: ``gamma`` per (election, entity). ``house_election_error``:
    ``m`` per (house, election, entity). ``diagnostics``: the posterior of the scales, the fit
    checks and the settings.
    """

    units: pd.DataFrame
    bias: pd.DataFrame
    election_miss: pd.DataFrame
    house_election_error: pd.DataFrame
    diagnostics: pd.DataFrame
    converged: bool
    settings: BayesSettings
    deff: float = 1.5
    attribution: str = "nominated"


# --- Inputs ---------------------------------------------------------------------------------


def _codes(values: Sequence[str]) -> str:
    return ";".join(dict.fromkeys(v for value in values for v in str(value).split(";") if v))


def bayes_inputs(
    z_scores: pd.DataFrame,
    nominations: pd.DataFrame | None = None,
    attribution: str = "nominated",
) -> pd.DataFrame:
    """The units of the model: final polls, named entities, ``e`` and ``sigma_i`` (M-4.4, M-1.6).

    Implements METHODOLOGY M-4.4 (inputs, T-040 D-1, D-4, D-5). ``z_scores`` is
    :attr:`Significance.z_scores` (M-4.1): ``e`` (M-2.1) and ``se`` (``sigma_i``) are taken as they
    are. Only the final poll of each (house, election) enters (M-1.3), so extra polls never add
    a unit (M-1.6); two final polls of one (house, election) raise :class:`MetricsInputError`.
    The common "others" is left out. ``lean_id`` is the entity identity across elections of
    :func:`lean_units` with ``attribution``. ``input_status`` is ``ok`` or the ``z_status`` that
    leaves ``sigma_i`` empty (``no_sample_size``, ``result_share_0_or_1``); such a unit is kept and
    shown but does not enter the model. ``notices``: ``two_candidate_mirror`` (the poll compares
    two entities only, so their errors are mirror images) and ``n_method_sample_size``
    (``sigma_i`` understated, M-1.1 OI-5).
    """
    if attribution not in ATTRIBUTIONS:
        raise ValueError(f"attribution must be one of {ATTRIBUTIONS}")
    finals = z_scores[z_scores["final_poll"].astype(bool)]
    per_unit = finals.groupby(["pollster_id", "election_id"])["poll_id"].nunique()
    if (per_unit > 1).any():
        raise MetricsInputError(
            "a (house, election) has more than one final poll: one unit per pair (M-1.6)"
        )
    k = finals.groupby("poll_id")["entity_id"].transform("size")
    rows = finals[finals["entity_id"] != OTHERS].copy()
    mirror = (k[rows.index] == 2).to_numpy()
    if rows.empty:
        return pd.DataFrame(columns=list(UNIT_COLUMNS))
    leans = lean_units(
        rows.assign(he=rows["e"].astype(float), n_ref_houses=pd.NA),
        attribution,
        nominations,
    )
    lookup = {
        (h, el, en): lean
        for h, el, en, lean in leans[["pollster_id", "election_id", "entity_id", "lean_id"]]
        .astype(str)
        .itertuples(index=False)
    }
    rows["lean_id"] = [
        lookup.get((str(h), str(el), str(en)), str(en))
        for h, el, en in zip(
            rows["pollster_id"], rows["election_id"], rows["entity_id"], strict=True
        )
    ]
    rows["sigma"] = rows["se"].astype(float)
    rows["input_status"] = rows["z_status"].where(rows["sigma"].notna(), Z_NO_SAMPLE_SIZE)
    rows.loc[rows["z_status"] == Z_DEGENERATE_RESULT, "input_status"] = Z_DEGENERATE_RESULT
    rows.loc[rows["input_status"] != Z_OK, "sigma"] = math.nan
    notices = []
    for is_mirror, method in zip(mirror, rows["n_method"], strict=True):
        codes = []
        if is_mirror:
            codes.append(NOTICE_TWO_CANDIDATE)
        if method == N_SAMPLE:
            codes.append(NOTICE_N_METHOD)
        notices.append(_codes(codes))
    rows["notices"] = notices
    rows["e"] = rows["e"].astype(float)
    rows["r"] = rows["r"].astype(float)
    rows = rows.sort_values(["lean_id", "election_id", "pollster_id"])
    return rows[list(UNIT_COLUMNS)].reset_index(drop=True)


# --- The exact posterior --------------------------------------------------------------------


@dataclass
class _Block:
    """The usable units of one entity: houses, elections, errors and variances."""

    lean_id: str
    houses: list[str]
    elections: list[str]
    h_idx: np.ndarray
    e_idx: np.ndarray
    e: np.ndarray
    var: np.ndarray

    @property
    def p(self) -> int:
        return len(self.houses) + len(self.elections)

    def design(self) -> tuple[np.ndarray, np.ndarray]:
        n = len(self.e)
        zb = np.zeros((n, len(self.houses)))
        zg = np.zeros((n, len(self.elections)))
        zb[np.arange(n), self.h_idx] = 1.0
        zg[np.arange(n), self.e_idx] = 1.0
        return zb, zg

    def b(self, house: str) -> np.ndarray:
        c = np.zeros(self.p)
        c[self.houses.index(house)] = 1.0
        return c

    def gamma(self, election: str) -> np.ndarray:
        c = np.zeros(self.p)
        c[len(self.houses) + self.elections.index(election)] = 1.0
        return c


def _blocks(units: pd.DataFrame) -> list[_Block]:
    usable = units[units["input_status"] == Z_OK]
    blocks = []
    for lean_id, rows in usable.groupby("lean_id", sort=True):
        houses = sorted(rows["pollster_id"].astype(str).unique())
        elections = sorted(rows["election_id"].astype(str).unique())
        blocks.append(
            _Block(
                lean_id=str(lean_id),
                houses=houses,
                elections=elections,
                h_idx=np.array([houses.index(str(h)) for h in rows["pollster_id"]], dtype=int),
                e_idx=np.array([elections.index(str(e)) for e in rows["election_id"]], dtype=int),
                e=rows["e"].to_numpy(dtype=float),
                var=rows["sigma"].to_numpy(dtype=float) ** 2,
            )
        )
    return blocks


class Summary(NamedTuple):
    """The posterior of one linear combination of ``b`` and ``gamma``."""

    mean: float
    sd: float
    low: float
    high: float
    p_positive: float
    p_negative: float


_EMPTY = Summary(*([math.nan] * 6))


AXES: tuple[str, ...] = ("tau_b", "tau_gamma", "tau_eps")
"""The scale parameters integrated on the grid, in grid-axis order."""
_CHUNK = 32768
"""Grid points per batched linear-algebra call (bounds the memory use)."""


@dataclass(frozen=True)
class _Axis:
    """One axis of the grid: cell midpoints, edges and widths, all in pp."""

    centers: np.ndarray
    edges: np.ndarray

    @property
    def widths(self) -> np.ndarray:
        return np.diff(self.edges)

    @classmethod
    def build(cls, points: int, tau_max: float) -> "_Axis":
        """Midpoints in ``u`` with ``tau = tau_max · u²``: denser near 0, where the mass is."""
        u_edges = np.linspace(0.0, 1.0, points + 1)
        u = (u_edges[:-1] + u_edges[1:]) / 2.0
        return cls(tau_max * u**2, tau_max * u_edges**2)

    @classmethod
    def zero(cls) -> "_Axis":
        """A single point at ``tau = 0`` (the term is switched off)."""
        return cls(np.zeros(1), np.array([0.0, 1.0]))


def _axis_prior(axis: _Axis, prior: Prior | None) -> np.ndarray:
    """Prior mass of each cell (density at the midpoint times width), normalized."""
    if prior is None:
        return np.ones(1)
    mass = np.exp(prior.log_density(axis.centers)) * axis.widths
    return mass / mass.sum()


def _covariances(block: _Block, tau2: np.ndarray) -> np.ndarray:
    """``tau_b^2 Zb Zb' + tau_gamma^2 Zg Zg' + diag(sigma^2 + tau_eps^2)`` per row of ``tau2``."""
    zb, zg = block.design()
    return (
        tau2[:, 0, None, None] * (zb @ zb.T)[None]
        + tau2[:, 1, None, None] * (zg @ zg.T)[None]
        + (block.var[None, :] + tau2[:, 2, None])[:, :, None] * np.eye(len(block.e))[None]
    )


def _log_likelihood(block: _Block, tau2: np.ndarray) -> np.ndarray:
    """``log N(e; 0, Σ(tau))`` (the errors of one entity, ``b`` and ``gamma`` integrated out)."""
    out = np.empty(len(tau2))
    n = len(block.e)
    for start in range(0, len(tau2), _CHUNK):
        part = tau2[start : start + _CHUNK]
        chol = np.linalg.cholesky(_covariances(block, part))
        rhs = np.broadcast_to(block.e[None, :, None], (len(part), n, 1))
        alpha = np.linalg.solve(chol, rhs)[..., 0]
        log_det = 2.0 * np.log(np.diagonal(chol, axis1=1, axis2=2)).sum(axis=1)
        out[start : start + len(part)] = -0.5 * (
            log_det + (alpha**2).sum(axis=1) + n * math.log(2.0 * math.pi)
        )
    return out


def _conditional_moments(block: _Block, tau2: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Mean and covariance of ``(b, gamma)`` given ``e`` and the scales, for every row of ``tau2``.

    ``mean = D Z' Sigma^-1 e`` and ``cov = D - D Z' Sigma^-1 Z D`` with ``D`` the prior variances.
    """
    zb, zg = block.design()
    z = np.hstack([zb, zg])
    d = np.hstack(
        [
            np.repeat(tau2[:, 0, None], len(block.houses), axis=1),
            np.repeat(tau2[:, 1, None], len(block.elections), axis=1),
        ]
    )
    zd = z[None] * d[:, None, :]
    rhs = np.concatenate(
        [zd, np.broadcast_to(block.e[None, :, None], (len(tau2), len(block.e), 1))], axis=2
    )
    solved = np.linalg.solve(_covariances(block, tau2), rhs)
    mean = np.einsum("knp,kn->kp", zd, solved[..., -1])
    cov = d[:, :, None] * np.eye(block.p)[None] - np.einsum("knp,knq->kpq", zd, solved[..., :-1])
    return mean, cov


@dataclass
class _Posterior:
    """Grid weights over the scales and, per entity, the conditional moments of ``b, gamma``."""

    axes: tuple[_Axis, _Axis, _Axis]
    priors: tuple[np.ndarray, np.ndarray, np.ndarray]
    weight: np.ndarray
    kept: np.ndarray
    moments: dict[str, tuple[np.ndarray, np.ndarray]]
    credible_mass: float
    tau_max: float

    def marginal(self, axis: int) -> np.ndarray:
        shape = tuple(len(a.centers) for a in self.axes)
        others = tuple(i for i in range(3) if i != axis)
        return self.weight.reshape(shape).sum(axis=others)

    def edge_mass(self, axis: int) -> float:
        """Posterior mass of a scale in the top 10% of ``[0, tau_max]``."""
        return float(self.marginal(axis)[self.axes[axis].centers > 0.9 * self.tau_max].sum())

    def summarize(self, lean_id: str, c: np.ndarray) -> Summary:
        """Mean, sd, equal-tailed interval and sign probabilities of ``cᵀ(b, gamma)`` (exact).

        Given the scales, ``cᵀ(b, gamma)`` is normal; over the grid it is a mixture of normals with
        the posterior weights of the grid points, so every value is computed from the mixture.
        """
        mean, cov = self.moments[lean_id]
        mu = mean @ c
        sd = np.sqrt(np.maximum(np.einsum("p,kpq,q->k", c, cov, c), 1e-18))
        w = self.weight[self.kept]
        w = w / w.sum()
        total = float(w @ mu)
        spread = math.sqrt(max(float(w @ (sd**2 + mu**2)) - total**2, 0.0))
        tail = (1.0 - self.credible_mass) / 2.0
        lo, hi = float((mu - 12 * sd).min()), float((mu + 12 * sd).max())

        def quantile(q: float) -> float:
            return float(
                optimize.brentq(
                    lambda x: float(w @ special.ndtr((x - mu) / sd)) - q, lo, hi, xtol=1e-7
                )
            )

        p_positive = float(w @ special.ndtr(mu / sd))
        return Summary(
            total, spread, quantile(tail), quantile(1.0 - tail), p_positive, 1.0 - p_positive
        )


def _fit(blocks: list[_Block], settings: BayesSettings, points: int) -> _Posterior:
    """The grid posterior of the scales and the conditional moments (T-040 D-3, D-7)."""
    axes = (
        _Axis.build(points, settings.tau_max),
        _Axis.build(points, settings.tau_max),
        _Axis.zero() if settings.tau_eps_prior is None else _Axis.build(points, settings.tau_max),
    )
    priors = (
        _axis_prior(axes[0], settings.tau_b_prior),
        _axis_prior(axes[1], settings.tau_gamma_prior),
        _axis_prior(axes[2], settings.tau_eps_prior),
    )
    grids = np.meshgrid(*(a.centers for a in axes), indexing="ij")
    tau2 = np.stack([g.ravel() ** 2 for g in grids], axis=1)
    with np.errstate(divide="ignore"):
        log_post = sum(np.log(p.ravel()) for p in np.meshgrid(*priors, indexing="ij"))
    for block in blocks:
        log_post = log_post + _log_likelihood(block, tau2)
    weight = np.exp(log_post - log_post.max())
    weight /= weight.sum()
    order = np.argsort(weight)[::-1]
    cumulative = np.cumsum(weight[order])
    kept = np.sort(order[: int(np.searchsorted(cumulative, 1.0 - 1e-9)) + 1])
    moments = {block.lean_id: _conditional_moments(block, tau2[kept]) for block in blocks}
    return _Posterior(
        axes=axes,
        priors=priors,
        weight=weight,
        kept=kept,
        moments=moments,
        credible_mass=settings.credible_mass,
        tau_max=settings.tau_max,
    )


def _grid_quantile(axis: _Axis, mass: np.ndarray, q: float) -> float:
    """Quantile of a density on the grid (mass spread evenly within each cell)."""
    cdf = np.concatenate([[0.0], np.cumsum(mass)])
    return float(np.interp(q, cdf, axis.edges))


# --- Tables ---------------------------------------------------------------------------------


def _summary_columns(prefix: str, s: Summary, p_names: tuple[str, str]) -> dict[str, float]:
    return {
        f"{prefix}_mean": s.mean,
        f"{prefix}_sd": s.sd,
        f"{prefix}_ci90_low": s.low,
        f"{prefix}_ci90_high": s.high,
        p_names[0]: s.p_positive,
        p_names[1]: s.p_negative,
    }


def _tables(
    units: pd.DataFrame,
    blocks: list[_Block],
    post: _Posterior | None,
    settings: BayesSettings,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    by_lean = {block.lean_id: block for block in blocks}
    usable = units[units["input_status"] == Z_OK]
    houses_in = usable.groupby(["lean_id", "election_id"])["pollster_id"].nunique().to_dict()
    units_of = usable.groupby(["pollster_id", "lean_id"]).size().to_dict()

    house_rows = []
    for row in units.itertuples(index=False):
        record = {column: getattr(row, column) for column in HOUSE_ELECTION_COLUMNS[:11]}
        notices = [row.notices]
        summary, b_mean, g_mean = _EMPTY, math.nan, math.nan
        if row.input_status != Z_OK:
            status, reason = STATUS_INSUFFICIENT, row.input_status
        else:
            status, reason = STATUS_OK, ""
            if houses_in.get((row.lean_id, row.election_id), 0) < 2:
                notices.append(NOTICE_NO_PEER)
            if post is not None:
                block = by_lean[row.lean_id]
                cb, cg = block.b(row.pollster_id), block.gamma(row.election_id)
                summary = post.summarize(row.lean_id, cb + cg)
                b_mean = post.summarize(row.lean_id, cb).mean
                g_mean = post.summarize(row.lean_id, cg).mean
        record.update(_summary_columns("m", summary, ("p_m_positive", "p_m_negative")))
        record.update(
            b_mean=b_mean,
            gamma_mean=g_mean,
            status=status,
            reason=reason,
            notices=_codes(notices),
            preliminary=status == STATUS_OK
            and units_of.get((row.pollster_id, row.lean_id), 0) <= 3,
        )
        house_rows.append(record)
    house_election = pd.DataFrame.from_records(house_rows, columns=list(HOUSE_ELECTION_COLUMNS))

    bias_rows = []
    for (house, lean_id), rows in units.groupby(["pollster_id", "lean_id"], sort=True):
        ok = rows[rows["input_status"] == Z_OK]
        n_units = len(ok)
        notices = list(rows["notices"])
        alone = [
            election for election in ok["election_id"] if houses_in.get((lean_id, election), 0) < 2
        ]
        if alone:
            notices.append(NOTICE_NO_PEER)
        record: dict[str, object] = {
            "pollster_id": house,
            "lean_id": lean_id,
            "entities": _codes(sorted(set(rows["entity_id"].astype(str)))),
            "elections": _codes(list(rows["election_id"].astype(str))),
            "n_units": n_units,
            "obs_mean_e": float(ok["e"].mean()) if n_units else math.nan,
            "notices": _codes(notices),
        }
        m_summary, b_summary = _EMPTY, _EMPTY
        if n_units < settings.min_units:
            status = STATUS_INSUFFICIENT
            reason = _codes([*rows["input_status"][rows["input_status"] != Z_OK], REASON_NO_UNITS])
            b_status = status
        else:
            status = STATUS_FEW_UNITS if n_units == 1 else STATUS_OK
            reason = ""
            identified = len(alone) < n_units
            b_status = STATUS_OK if identified else B_NOT_IDENTIFIED
            if post is not None:
                block = by_lean[str(lean_id)]
                cb = block.b(str(house))
                cm = cb + np.mean([block.gamma(str(e)) for e in ok["election_id"]], axis=0)
                m_summary = post.summarize(str(lean_id), cm)
                if identified:
                    b_summary = post.summarize(str(lean_id), cb)
        record.update(_summary_columns("m", m_summary, ("p_m_positive", "p_m_negative")))
        record.update(_summary_columns("b", b_summary, ("p_positive", "p_negative")))
        record.update(
            b_status=b_status,
            status=status,
            reason=reason,
            preliminary=status != STATUS_INSUFFICIENT and n_units <= 3,
        )
        bias_rows.append(record)
    bias = pd.DataFrame.from_records(bias_rows, columns=list(BIAS_COLUMNS))

    miss_rows = []
    for (election, lean_id), rows in usable.groupby(["election_id", "lean_id"], sort=True):
        houses = sorted(rows["pollster_id"].astype(str))
        summary = _EMPTY
        if post is not None:
            summary = post.summarize(str(lean_id), by_lean[str(lean_id)].gamma(str(election)))
        notices = list(rows["notices"])
        if len(houses) < 2:
            notices.append(NOTICE_NO_PEER)
        record = {
            "election_id": election,
            "lean_id": lean_id,
            "entity_id": _codes(sorted(set(rows["entity_id"].astype(str)))),
            "n_houses": len(houses),
            "houses": ";".join(houses),
            "obs_mean_e": float(rows["e"].mean()),
            "m35_mean_final_e": math.nan,
            "m35_common_verdict": "",
            "status": STATUS_FEW_UNITS if len(houses) < 2 else STATUS_OK,
            "reason": "",
            "notices": _codes(notices),
        }
        record.update(_summary_columns("gamma", summary, ("p_positive", "p_negative")))
        miss_rows.append(record)
    miss = pd.DataFrame.from_records(miss_rows, columns=list(ELECTION_MISS_COLUMNS))
    for frame, column in ((bias, "n_units"), (miss, "n_houses"), (house_election, "days_before")):
        frame[column] = pd.to_numeric(frame[column]).astype("Int64")
    return bias, miss, house_election


_ESTIMATES: dict[str, tuple[str, ...]] = {
    "bias": tuple(c for c in BIAS_COLUMNS if c.startswith(("m_", "b_")) and c != "b_status"),
    "miss": tuple(c for c in ELECTION_MISS_COLUMNS if c.startswith("gamma_")),
    "house": ("m_mean", "m_sd", "m_ci90_low", "m_ci90_high", "b_mean", "gamma_mean"),
}
_PROBABILITIES: dict[str, tuple[str, ...]] = {
    "bias": ("p_m_positive", "p_m_negative", "p_positive", "p_negative"),
    "miss": ("p_positive", "p_negative"),
    "house": ("p_m_positive", "p_m_negative"),
}


def _max_change(first: Sequence[pd.DataFrame], second: Sequence[pd.DataFrame]) -> float:
    largest = 0.0
    for name, a, b in zip(("bias", "miss", "house"), first, second, strict=True):
        columns = list(_ESTIMATES[name])
        diff = (a[columns].astype(float) - b[columns].astype(float)).abs().to_numpy()
        if np.isfinite(diff).any():
            largest = max(largest, float(np.nanmax(diff)))
    return largest


def _blank(frame: pd.DataFrame, name: str, reason: str) -> pd.DataFrame:
    """Every estimate of ``frame`` emptied and its status set to ``not_converged``."""
    out = frame.copy()
    estimated = out["status"] != STATUS_INSUFFICIENT
    for column in (*_ESTIMATES[name], *_PROBABILITIES[name]):
        out.loc[estimated, column] = math.nan
    out.loc[estimated, "status"] = STATUS_NOT_CONVERGED
    out.loc[estimated, "reason"] = reason
    if "b_status" in out.columns:
        out.loc[estimated, "b_status"] = STATUS_NOT_CONVERGED
    if "preliminary" in out.columns:
        out.loc[estimated, "preliminary"] = False
    return out


def _tau_rows(post: _Posterior | None, axis: int, name: str, prior: Prior | None) -> list[tuple]:
    if prior is None:
        return [(f"{name}_prior", "fixed at 0", "term switched off (M-4.4 as first written)")]
    if post is None:
        return [(f"{name}_posterior_median", math.nan, "no usable units")]
    mass = post.marginal(axis)
    grid = post.axes[axis]
    prior_mass = post.priors[axis]
    return [
        (f"{name}_prior", prior.label(), "pp, truncated to [0, tau_max]"),
        (f"{name}_prior_median", _grid_quantile(grid, prior_mass, 0.5), "pp"),
        (f"{name}_posterior_mean", float(mass @ grid.centers), "pp"),
        (f"{name}_posterior_median", _grid_quantile(grid, mass, 0.5), "pp"),
        (f"{name}_posterior_ci90_low", _grid_quantile(grid, mass, 0.05), "pp"),
        (f"{name}_posterior_ci90_high", _grid_quantile(grid, mass, 0.95), "pp"),
        (f"{name}_edge_mass", post.edge_mass(axis), "posterior mass in the top 10% of the grid"),
    ]


def estimate(
    units: pd.DataFrame,
    settings: BayesSettings | None = None,
    *,
    deff: float = 1.5,
    attribution: str = "nominated",
    common_miss: pd.DataFrame | None = None,
) -> BayesResult:
    """The posterior of M-4.4 on the units of :func:`bayes_inputs` (exact, T-040 D-3).

    Implements METHODOLOGY M-4.4. Fits the model on a ``grid_points``² grid and again on a grid
    of half the resolution; when the second fit changes a reported value by more than
    ``grid_tolerance`` pp, or when more than ``edge_mass_max`` of the posterior of a scale lies
    in the top 10% of ``[0, tau_max]``, every estimate is emptied and its row gets
    ``status = not_converged``. Status rows otherwise: ``insufficient_data`` (fewer than
    ``min_units`` usable units, empty estimates), ``few_units`` (exactly one unit: the shrunk
    estimate with its wide interval), ``ok``. ``b`` of a house that never shares an election
    with another house for the entity is not separable from ``gamma`` (``b_status =
    not_identified``, empty ``b`` columns); ``m`` is still reported. ``common_miss``, when
    given, is M-3.5's ``common_miss.csv``; its ``mean_final_e`` and ``common_verdict`` are
    joined to ``election_miss`` as the cross-check of ``gamma``.
    """
    settings = settings or BayesSettings()
    missing = [c for c in UNIT_COLUMNS if c not in units.columns]
    if missing:
        raise MetricsInputError(f"units lacks column(s) {missing}")
    if units.duplicated(["pollster_id", "election_id", "lean_id"]).any():
        raise MetricsInputError("several units for one (house, election, entity) (M-1.6)")
    blocks = _blocks(units)
    post = _fit(blocks, settings, settings.grid_points) if blocks else None
    tables = _tables(units, blocks, post, settings)
    checks: list[str] = []
    rows: list[tuple] = [
        ("engine", "exact_gaussian_grid", "closed-form given the scales; grid over the scales"),
        ("tau_max", settings.tau_max, "pp"),
        ("grid_points", settings.grid_points, "cells per axis, tau = tau_max * u^2"),
        ("credible_mass", settings.credible_mass, "equal-tailed interval"),
        ("min_units", settings.min_units, "usable (house, election) units per estimate"),
        ("deff", deff, "M-4.1 design effect behind sigma_i"),
        ("attribution", attribution, "M-4.5 entity identity across elections"),
        ("n_units", len(units[units["input_status"] == Z_OK]), "usable units"),
        ("n_units_unusable", len(units[units["input_status"] != Z_OK]), "no sigma_i"),
        ("n_entities", len(blocks), "entities (lean_id) with usable units"),
        ("n_houses", units["pollster_id"].nunique(), ""),
        ("n_elections", units["election_id"].nunique(), ""),
    ]
    for axis, name, prior in zip(
        range(3),
        AXES,
        (settings.tau_b_prior, settings.tau_gamma_prior, settings.tau_eps_prior),
        strict=True,
    ):
        rows += _tau_rows(post, axis, name, prior)
    if post is not None:
        if max(post.edge_mass(i) for i in range(3)) > settings.edge_mass_max:
            checks.append(CHECK_EDGE_MASS)
        coarse = _fit(blocks, settings, settings.grid_points // 2)
        change = _max_change(tables, _tables(units, blocks, coarse, settings))
        rows += [
            ("grid_check_points", settings.grid_points // 2, "midpoints per axis"),
            ("grid_check_max_change", change, "pp, largest change of a reported value"),
        ]
        if change > settings.grid_tolerance:
            checks.append(CHECK_GRID)
    converged = not checks
    rows += [
        ("edge_mass_max", settings.edge_mass_max, "fit check"),
        ("grid_tolerance", settings.grid_tolerance, "fit check, pp"),
        ("converged", converged, _codes(checks) or "all fit checks pass"),
    ]
    bias, miss, house_election = tables
    if not converged:
        reason = _codes(checks)
        bias = _blank(bias, "bias", reason)
        miss = _blank(miss, "miss", reason)
        house_election = _blank(house_election, "house", reason)
    if common_miss is not None and not miss.empty:
        context = common_miss.set_index(["election_id", "entity_id"])
        keys = list(zip(miss["election_id"], miss["entity_id"], strict=True))
        miss["m35_mean_final_e"] = [
            float(context["mean_final_e"].get(key, math.nan)) for key in keys
        ]
        miss["m35_common_verdict"] = [str(context["common_verdict"].get(key, "")) for key in keys]
    diagnostics = pd.DataFrame.from_records(rows, columns=list(DIAGNOSTIC_COLUMNS))
    diagnostics["value"] = diagnostics["value"].astype(str)
    return BayesResult(
        units=units,
        bias=bias,
        election_miss=miss,
        house_election_error=house_election,
        diagnostics=diagnostics,
        converged=converged,
        settings=settings,
        deff=deff,
        attribution=attribution,
    )


def compute_bayes(
    metrics: ErrorMetrics,
    config: MethodologyConfig | None = None,
    settings: BayesSettings | None = None,
    *,
    attribution: str = "nominated",
    nominations: pd.DataFrame | None = None,
    common_miss: pd.DataFrame | None = None,
    graded_only: bool = False,
) -> BayesResult:
    """M-4.4 from the T-021 error metrics: :func:`bayes_inputs`, then :func:`estimate`.

    Implements METHODOLOGY M-4.4. ``sigma_i`` is the M-4.1 ``se`` of
    :func:`sondaje.stats.significance.poll_z_scores` with ``config.deff``. With ``graded_only``
    the model is fitted on the units of the elections that count for the grades
    (``config.graded_elections``, ADR-0020): the fit whose ``m̄`` feeds M-5.1b.
    """
    config = config or MethodologyConfig()
    units = bayes_inputs(poll_z_scores(metrics, config), nominations, attribution)
    if graded_only:
        units = units[units["election_id"].map(config.in_graded)].reset_index(drop=True)
    return estimate(
        units, settings, deff=config.deff, attribution=attribution, common_miss=common_miss
    )


GRADED_SUBDIR = "graded"
"""Subdirectory of the ``bayes`` output with the fit on ``graded_elections`` only (ADR-0020):
the tables ``sondaje trust`` reads for M-5.1b."""


def needs_graded_fit(metrics: ErrorMetrics, config: MethodologyConfig) -> bool:
    """Whether a final poll of an election outside ``config.graded_elections`` enters the model
    (otherwise the graded fit is the descriptive fit)."""
    finals = metrics.final_polls
    return bool((~finals["election_id"].map(config.in_graded)).any()) if len(finals) else False


# --- Prior sensitivity (T-040 D-2) ----------------------------------------------------------

SENSITIVITY_VARIANTS: tuple[tuple[str, str, dict[str, Prior | None], float | None], ...] = (
    ("S1", "tau_b ~ halfnormal(2.5)", {"tau_b_prior": Prior("halfnormal", 2.5)}, None),
    ("S2", "tau_b ~ halfnormal(10)", {"tau_b_prior": Prior("halfnormal", 10.0)}, None),
    ("S3", "tau_gamma ~ halfnormal(2.5)", {"tau_gamma_prior": Prior("halfnormal", 2.5)}, None),
    ("S4", "tau_gamma ~ halfnormal(10)", {"tau_gamma_prior": Prior("halfnormal", 10.0)}, None),
    (
        "S5",
        "both halfcauchy(2.5)",
        {"tau_b_prior": Prior("halfcauchy", 2.5), "tau_gamma_prior": Prior("halfcauchy", 2.5)},
        None,
    ),
    (
        "S6",
        "both uniform(0, tau_max)",
        {"tau_b_prior": Prior("uniform"), "tau_gamma_prior": Prior("uniform")},
        None,
    ),
    ("S7", "deff = 1.0", {}, 1.0),
    ("S8", "deff = 2.0", {}, 2.0),
    ("S9", "tau_eps = 0 (M-4.4 as first written)", {"tau_eps_prior": None}, None),
    ("S10", "tau_eps ~ halfnormal(2.5)", {"tau_eps_prior": Prior("halfnormal", 2.5)}, None),
    ("S11", "tau_eps ~ halfnormal(10)", {"tau_eps_prior": Prior("halfnormal", 10.0)}, None),
)
"""The sensitivity grid of the T-040 Log: S1 to S8 fixed (D-2) before the output was seen;
S9 to S11 added with D-7, after the first fit showed the sampling-only misfit."""


def _excludes_zero(low: pd.Series, high: pd.Series) -> pd.Series:
    return ((low > 0) | (high < 0)).where(low.notna() & high.notna(), other=False)


def _sensitivity_rows(variant: str, bias: pd.DataFrame) -> pd.DataFrame:
    out = bias[["pollster_id", "lean_id", "n_units"]].copy()
    out.insert(0, "variant", variant)
    for column in ("m_mean", "m_ci90_low", "m_ci90_high", "b_mean", "b_ci90_low", "b_ci90_high"):
        out[column] = bias[column]
    out["m_excludes_0"] = _excludes_zero(bias["m_ci90_low"], bias["m_ci90_high"]).astype(bool)
    out["b_excludes_0"] = _excludes_zero(bias["b_ci90_low"], bias["b_ci90_high"]).astype(bool)
    out["status"] = bias["status"]
    return out[list(SENSITIVITY_COLUMNS)]


def prior_sensitivity(
    metrics: ErrorMetrics,
    config: MethodologyConfig | None = None,
    settings: BayesSettings | None = None,
    *,
    attribution: str = "nominated",
    nominations: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The baseline and every variant of :data:`SENSITIVITY_VARIANTS` (T-040 D-2).

    Implements the sensitivity run of METHODOLOGY M-4.4: one change at a time from the
    baseline. Returns the per-(house, entity) table and a per-variant summary: how many ``m``
    and ``b`` 90% intervals exclude 0, how many of those flags differ from the baseline, the
    largest change of a posterior mean, and the posterior medians of ``tau_b`` and ``tau_gamma``.
    """
    config = config or MethodologyConfig()
    settings = settings or BayesSettings()
    runs = [("baseline", "baseline (D-2)", settings, config)]
    for name, description, changes, deff in SENSITIVITY_VARIANTS:
        runs.append(
            (
                name,
                description,
                replace(settings, **changes),
                config if deff is None else replace(config, deff=deff),
            )
        )
    details, summaries = [], []
    base: pd.DataFrame | None = None
    for name, description, variant_settings, variant_config in runs:
        result = compute_bayes(
            metrics,
            variant_config,
            variant_settings,
            attribution=attribution,
            nominations=nominations,
        )
        rows = _sensitivity_rows(name, result.bias)
        if base is None:
            base = rows
        diag = result.diagnostics.set_index("name")["value"]
        summaries.append(
            {
                "variant": name,
                "description": description,
                "converged": result.converged,
                "tau_b_median": float(diag.get("tau_b_posterior_median", math.nan)),
                "tau_gamma_median": float(diag.get("tau_gamma_posterior_median", math.nan)),
                "tau_eps_median": float(diag.get("tau_eps_posterior_median", 0.0)),
                "n_m_excludes_0": int(rows["m_excludes_0"].sum()),
                "n_m_changed": int((rows["m_excludes_0"] != base["m_excludes_0"]).sum()),
                "n_b_excludes_0": int(rows["b_excludes_0"].sum()),
                "n_b_changed": int((rows["b_excludes_0"] != base["b_excludes_0"]).sum()),
                "max_abs_change_m": float((rows["m_mean"] - base["m_mean"]).abs().max()),
                "max_abs_change_b": float((rows["b_mean"] - base["b_mean"]).abs().max()),
            }
        )
        details.append(rows)
    detail = pd.concat(details, ignore_index=True)
    return detail, pd.DataFrame.from_records(summaries, columns=list(SENSITIVITY_SUMMARY_COLUMNS))


# --- Summary and CLI ------------------------------------------------------------------------


def _fmt(value: object, spec: str = "+.1f") -> str:
    return "-" if value is None or pd.isna(value) else format(value, spec)


def _interval(low: object, high: object) -> str:
    return "-" if pd.isna(low) else f"[{_fmt(low)}, {_fmt(high)}]"


def summarize(result: BayesResult) -> str:
    """A plain-text report: the scales, then ``m`` and ``b`` per (house, entity)."""
    out = io.StringIO()
    out.write(f"Hierarchical Bayesian bias model (METHODOLOGY M-4.4). {NOTE}\n\n")
    diag = result.diagnostics.set_index("name")["value"]
    s = result.settings
    eps = "0 (off)" if s.tau_eps_prior is None else s.tau_eps_prior.label()
    out.write(
        f"Priors: tau_b ~ {s.tau_b_prior.label()}, tau_gamma ~ {s.tau_gamma_prior.label()}, "
        f"tau_eps ~ {eps}, truncated to [0, {s.tau_max:g}] pp; deff = {result.deff:g}; "
        f"entities identified by {result.attribution}; {diag.get('n_units', '0')} units "
        "(final polls, M-1.6).\n"
    )
    for name in AXES:
        if f"{name}_posterior_mean" in diag:
            out.write(
                f"{name}: posterior median {float(diag[f'{name}_posterior_median']):.2f} pp, "
                f"90% [{float(diag[f'{name}_posterior_ci90_low']):.2f}, "
                f"{float(diag[f'{name}_posterior_ci90_high']):.2f}] "
                f"(prior median {float(diag[f'{name}_prior_median']):.2f})\n"
            )
    out.write(
        f"Fit checks: {diag.get('converged', '-')} ({result.diagnostics.iloc[-1]['note']})\n\n"
    )
    bias = result.bias
    if bias.empty:
        out.write("No units.\n")
        return out.getvalue()
    table = pd.DataFrame(
        {
            "house": bias["pollster_id"],
            "entity": bias["lean_id"],
            "units": bias["n_units"],
            "obs_e": bias["obs_mean_e"].map(_fmt),
            "m": bias["m_mean"].map(_fmt),
            "m_90%": [
                _interval(a, b)
                for a, b in zip(bias["m_ci90_low"], bias["m_ci90_high"], strict=True)
            ],
            "P(m>0)": bias["p_m_positive"].map(lambda v: _fmt(v, ".2f")),
            "b": bias["b_mean"].map(_fmt),
            "b_90%": [
                _interval(a, b)
                for a, b in zip(bias["b_ci90_low"], bias["b_ci90_high"], strict=True)
            ],
            "P(b>0)": bias["p_positive"].map(lambda v: _fmt(v, ".2f")),
            "status": bias["status"],
        }
    )
    out.write(table.to_string(index=False) + "\n")
    return out.getvalue()


def write_outputs(result: BayesResult, output: Path) -> list[Path]:
    """Write ``bias.csv``, ``election_miss.csv``, ``house_election_error.csv``,
    ``diagnostics.csv`` and ``units.csv`` to ``output``."""
    output.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, frame in (
        ("bias.csv", result.bias),
        ("election_miss.csv", result.election_miss),
        ("house_election_error.csv", result.house_election_error),
        ("diagnostics.csv", result.diagnostics),
        ("units.csv", result.units),
    ):
        path = output / name
        frame.to_csv(path, index=False)
        paths.append(path)
    return paths


def _optional_prior(text: str) -> Prior | None:
    return None if text.strip().lower() in ("off", "none", "0") else Prior.parse(text)


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "bayes",
        help="Hierarchical Bayesian bias model (METHODOLOGY M-4.4).",
        description=(
            "Fit the M-4.4 model on the final poll of each (house, election): the house's "
            "expected error against the official result m = b + gamma (primary), the house term "
            "b net of the common miss, and the common miss gamma, each with a 90% credible "
            "interval and sign probabilities. Writes bias.csv, election_miss.csv, "
            "house_election_error.csv, diagnostics.csv and units.csv, and the same tables of "
            "the fit on the graded elections only (graded_elections, ADR-0020) under graded/, "
            "which sondaje trust reads; with --sensitivity also "
            "prior_sensitivity.csv and prior_sensitivity_summary.csv."
        ),
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build/bayes"),
        help="directory for the CSV outputs (default: build/bayes)",
    )
    parser.add_argument(
        "--tau-b-prior",
        type=Prior.parse,
        default=Prior(),
        help="prior of tau_b: halfnormal:<scale>, halfcauchy:<scale> or uniform "
        "(default: halfnormal:5)",
    )
    parser.add_argument(
        "--tau-gamma-prior",
        type=Prior.parse,
        default=Prior(),
        help="prior of tau_gamma, same format (default: halfnormal:5)",
    )
    parser.add_argument(
        "--tau-eps-prior",
        type=_optional_prior,
        default=Prior(),
        help="prior of the non-sampling error scale tau_eps, same format, or 'off' for "
        "tau_eps = 0 (sampling error only) (default: halfnormal:5)",
    )
    parser.add_argument(
        "--attribution",
        choices=ATTRIBUTIONS,
        default="nominated",
        help="entity identity across elections, as in 'sondaje significance' (default: nominated)",
    )
    parser.add_argument(
        "--sensitivity",
        action="store_true",
        help="also run the sensitivity grid of the T-040 Log (S1 to S11)",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    from sondaje.metrics.accuracy_campaign import analyze

    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(errors="backslashreplace")
    settings = BayesSettings(
        tau_b_prior=args.tau_b_prior,
        tau_gamma_prior=args.tau_gamma_prior,
        tau_eps_prior=args.tau_eps_prior,
    )
    try:
        prepared = prepare(args.data_dir)
        metrics = compute_errors(prepared)
        result = compute_bayes(
            metrics,
            prepared.config,
            settings,
            attribution=args.attribution,
            nominations=prepared.nominations,
            common_miss=analyze(prepared).common,
        )
        graded = result
        if needs_graded_fit(metrics, prepared.config):
            graded = compute_bayes(
                metrics,
                prepared.config,
                settings,
                attribution=args.attribution,
                nominations=prepared.nominations,
                common_miss=analyze(prepared).common,
                graded_only=True,
            )
        sensitivity = None
        if args.sensitivity:
            sensitivity = prior_sensitivity(
                metrics,
                prepared.config,
                settings,
                attribution=args.attribution,
                nominations=prepared.nominations,
            )
    except (PrepError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    out.write(summarize(result))
    paths = write_outputs(result, args.output)
    paths += write_outputs(graded, args.output / GRADED_SUBDIR)
    if graded is not result:
        out.write(
            f"\nGraded fit (graded_elections only, ADR-0020; read by sondaje trust): "
            f"{len(graded.bias)} (house, entity) rows, converged {graded.converged}.\n"
        )
    if sensitivity is not None:
        detail, summary = sensitivity
        detail.to_csv(args.output / "prior_sensitivity.csv", index=False)
        summary.to_csv(args.output / "prior_sensitivity_summary.csv", index=False)
        paths += [
            args.output / "prior_sensitivity.csv",
            args.output / "prior_sensitivity_summary.csv",
        ]
        out.write("\nPrior sensitivity (T-040 D-2):\n")
        out.write(summary.to_string(index=False, float_format=lambda v: f"{v:.2f}") + "\n")
    out.write(f"\nwrote {len(paths)} CSV files to {args.output}\n")
    return 0

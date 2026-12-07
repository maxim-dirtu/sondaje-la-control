"""Tunable methodology parameters (METHODOLOGY.md, "Tunable parameters" and M-1).

One frozen object, :class:`MethodologyConfig`, holds every parameter that the
methodology marks as tunable, with the documented defaults. Analysis code takes a
config argument instead of hard-coding numbers, so that the sensitivity analysis
(T-025) can vary them.
"""

from dataclasses import dataclass, field

from sondaje.schema import SHARE_BASES

DEFAULT_SHARE_BASE_PRIORITY: tuple[str, ...] = (
    "expressed_option",
    "all_respondents",
    "likely_voters",
    "other_subset",
)
"""M-1.1 (OI-1): the share base used when a poll publishes several, first match wins."""

RESULT_SCOPES: tuple[str, ...] = ("as_published", "domestic")
"""M-1.4: which result a poll is compared with. ``as_published`` (default): the poll's own
``target_scope``; ``domestic``: the domestic result for every poll (T-025 sensitivity)."""

DEFAULT_TRUST_WEIGHTS: dict[str, float] = {
    "relative_accuracy": 0.35,
    "systematic_bias": 0.30,
    "transparency": 0.15,
    "behaviour": 0.10,
    "track_record": 0.10,
}
"""M-5.1 default component weights (M-5.1a…M-5.1e)."""

MVP_ELECTIONS: tuple[str, ...] = ("parl-2024-cd", "pres-2025-r1", "pres-2025-r2")
"""The elections of the MVP analysis (ADR-0007)."""

ANALYSIS_ELECTIONS: tuple[str, ...] = (*MVP_ELECTIONS, "ep-2024", "pres-2024-r1")
"""The elections of the analysis: the MVP and the 2024 backfill (T-061, T-070)."""

GRADED_ELECTIONS: tuple[str, ...] = (*MVP_ELECTIONS, "ep-2024")
"""The elections the grades use (ADR-0020, T-070): :data:`ANALYSIS_ELECTIONS` without the
annulled round ``pres-2024-r1``, which is descriptive only."""

DEFAULT_ANALYSIS_ELECTIONS: tuple[str, ...] | None = ANALYSIS_ELECTIONS
"""Default of :attr:`MethodologyConfig.analysis_elections` (T-061), read when a config is
created. ``None`` means every registered election; the test suite uses it for its fictitious
elections (``tests/conftest.py``)."""

DEFAULT_GRADED_ELECTIONS: tuple[str, ...] | None = GRADED_ELECTIONS
"""Default of :attr:`MethodologyConfig.graded_elections` (T-070), read when a config is
created. ``None`` means every election of the analysis scope (the test suite's default)."""


def _default_analysis_elections() -> tuple[str, ...] | None:
    return DEFAULT_ANALYSIS_ELECTIONS


def _default_graded_elections() -> tuple[str, ...] | None:
    return DEFAULT_GRADED_ELECTIONS


@dataclass(frozen=True)
class MethodologyConfig:
    """Every tunable parameter of METHODOLOGY.md, with its default.

    Shares and thresholds are fractions in [0, 1]; ``c1`` is in percentage points.
    """

    window_days: int = 28
    """M-1.3: accuracy window, in days between ``fieldwork_end`` and election day."""
    tau: float = 7.0
    """M-1.3: recency-weight time constant, in days."""
    small_party_threshold: float = 0.01
    """M-1.2: result share below which a contestant is merged into "others"."""
    share_base_priority: tuple[str, ...] = DEFAULT_SHARE_BASE_PRIORITY
    """M-1.1 (OI-1): order in which share bases are chosen."""
    lt_fraction: float = 0.5
    """M-1.1 (OI-2): a value published as "<x" enters the normalization as ``x * lt_fraction``."""
    result_scope: str = "as_published"
    """M-1.4: compare each poll with the result of its own ``target_scope`` (``as_published``)
    or with the domestic result (``domestic``, a sensitivity option); see :data:`RESULT_SCOPES`."""
    campaign_days: int = 120
    """M-3.2: campaign window, in days before election day."""
    deff: float = 1.5
    """M-4.1: design effect."""
    c1: float = 2.0
    """M-3.3: early-campaign house effect threshold, in percentage points."""
    c2: float = 0.33
    """M-3.3: closing ratio for the convergence flag."""
    herding_flag: float = 0.5
    """M-3.4: variance ratio below which herding is flagged."""
    herding_min_polls: int = 5
    """M-3.4: minimum number of polls of a (house, entity, election) for a variance ratio
    (T-041: polls used, minus one per extra ballot regime; see :mod:`sondaje.metrics.herding`)."""
    n0: int = 3
    """M-5.2: shrinkage prior strength (number of elections)."""
    trust_weights: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_TRUST_WEIGHTS))
    """M-5.1: component weights of the trust score."""
    analysis_elections: tuple[str, ...] | None = field(default_factory=_default_analysis_elections)
    """Analysis scope (T-061): the registered elections that the metrics, the report and the
    site use; default :data:`ANALYSIS_ELECTIONS`; ``None`` = every registered election. Elections
    in ``data/`` outside it (results or inventory rows collected ahead of their polls) are left
    out of every output; ``sondaje validate`` still checks them."""
    graded_elections: tuple[str, ...] | None = field(default_factory=_default_graded_elections)
    """Grade scope (ADR-0020, T-070): the elections of :attr:`analysis_elections` that the
    trust score (M-5) uses; default :data:`GRADED_ELECTIONS`; ``None`` = every election of the
    analysis scope. Only its intersection with the analysis scope counts (:meth:`in_graded`).
    An election outside it enters every descriptive metric but no M-5 input."""

    def in_analysis(self, election_id: str) -> bool:
        """Whether ``election_id`` is in the analysis scope (:attr:`analysis_elections`)."""
        return self.analysis_elections is None or election_id in self.analysis_elections

    def in_graded(self, election_id: str) -> bool:
        """Whether ``election_id`` counts for the grades: in the analysis scope and in
        :attr:`graded_elections`."""
        return self.in_analysis(election_id) and (
            self.graded_elections is None or election_id in self.graded_elections
        )

    def __post_init__(self) -> None:
        if self.window_days < 0:
            raise ValueError("window_days must be >= 0")
        if self.campaign_days < 0:
            raise ValueError("campaign_days must be >= 0")
        if self.tau <= 0:
            raise ValueError("tau must be > 0")
        if self.herding_flag <= 0:
            raise ValueError("herding_flag must be > 0")
        if self.herding_min_polls < 2:
            raise ValueError("herding_min_polls must be >= 2")
        if not 0 <= self.small_party_threshold < 1:
            raise ValueError("small_party_threshold must be in [0, 1)")
        if not 0 <= self.lt_fraction <= 1:
            raise ValueError("lt_fraction must be in [0, 1]")
        if self.result_scope not in RESULT_SCOPES:
            raise ValueError(f"result_scope must be one of {RESULT_SCOPES}")
        unknown = [base for base in self.share_base_priority if base not in SHARE_BASES]
        if unknown:
            raise ValueError(f"unknown share base(s) in share_base_priority: {unknown}")
        if len(set(self.share_base_priority)) != len(self.share_base_priority):
            raise ValueError("share_base_priority has duplicates")
        if not self.share_base_priority:
            raise ValueError("share_base_priority is empty")
        if self.analysis_elections is not None and not self.analysis_elections:
            raise ValueError("analysis_elections is empty")
        if self.graded_elections is not None and not self.graded_elections:
            raise ValueError("graded_elections is empty")

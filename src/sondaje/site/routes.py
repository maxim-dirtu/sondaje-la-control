"""URL scheme of the prototype: ``docs/ux/sharing.md`` Part A with the keywords of ADR-0015.

Every page is keyed by registry IDs (``pollster_id``, ``election_id``, ``entity_id``) and the
closed vocabularies ``measure`` and ``scope`` (ADR-0013 point 1). Path keywords are Romanian,
ASCII, lowercase and hyphenated (ADR-0015); the measure and scope identifiers used in code and
in ``build/`` stay English (``final``, ``campaign``, ``all``) and are mapped to their path
keywords here only. Every route is a directory with an ``index.html``. All routes are built
here, one function per row of sharing.md §6.
"""

import re
from pathlib import PurePosixPath

HOME = "/"
POLLSTERS = "/institute/"
ELECTIONS = "/alegeri/"
HOUSE_EFFECTS = "/efecte-de-casa/"
COMPARE = "/comparatie/"
FINDINGS = "/constatari/"
METHODOLOGY = "/metodologie/"
SOURCES = "/surse/"
JOURNALISTS = "/pentru-jurnalisti/"
CORRECTIONS_ANCHOR = "corecturi"
"""Section of ``/pentru-jurnalisti/`` on corrections and the right of reply (T-053, T-057)."""
CHANGES_ANCHOR = "modificari"
"""Section of ``/pentru-jurnalisti/`` with the public changelog (T-057 Decision 2; no new route
keyword, ADR-0015)."""
JOURNALIST_ANCHORS: tuple[str, ...] = (
    "despre",
    "citare",
    "licenta",
    "cifre",
    "exemple",
    "date",
    CORRECTIONS_ANCHOR,
    CHANGES_ANCHOR,
    "contact",
)
"""The sections of ``/pentru-jurnalisti/``, in page order (sharing.md §12)."""
REPLY_ANCHOR = "replica"
"""Section "the house's reply" (``grade.reply_link``) of a pollster card (T-053 slot spec)."""

MEASURES: tuple[str, ...] = ("final", "campaign")
"""``final``: final polls (M-1.3, M-1.7, M-2.5); ``campaign``: whole campaign (M-3.1, M-3.2)."""
MEASURE_KEYWORDS: dict[str, str] = {"final": "finale", "campaign": "campanie"}
"""Path keyword of each measure (ADR-0015 point 3)."""
DEFAULT_MEASURE = "campaign"
"""``/efecte-de-casa/`` redirects to the campaign heatmap, the only view with an interval so far
(owner decision 2026-11-29, ADR-0015 point 4)."""
SCOPE_ALL = "all"
"""Pooled across every election a house covers (sharing.md §3.2); path keyword ``toate``."""
SCOPE_ALL_KEYWORD = "toate"

ENGLISH_KEYWORDS: tuple[str, ...] = (
    "pollsters",
    "elections",
    "house-effects",
    "compare",
    "findings",
    "methodology",
    "sources",
    "journalists",
    "final",
    "campaign",
    "all",
)
"""The T-032 keywords replaced by ADR-0015; no generated link may contain one as a segment."""

_SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
OTHERS = "_others"
"""The common "others" bucket of ``build/`` (M-2.8): not a registry ID and not a slug."""
OTHERS_KEYWORD = "altii"
"""Its path segment (T-052; sharing.md §2 allows only slugs). Reserved: no entity may use it."""


def _slug(value: str, kind: str, pattern: re.Pattern[str] = _SLUG) -> str:
    if not pattern.match(value):
        raise ValueError(f"not a valid {kind}: {value!r}")
    return value


def _entity(entity_id: str) -> str:
    if entity_id == OTHERS:
        return OTHERS_KEYWORD
    if entity_id == OTHERS_KEYWORD:
        raise ValueError(f"entity_id {entity_id!r} is reserved for the 'others' bucket")
    return _slug(entity_id, "entity_id")


def _measure(measure: str) -> str:
    if measure not in MEASURES:
        raise ValueError(f"unknown measure: {measure!r}")
    return MEASURE_KEYWORDS[measure]


def _scope(scope: str) -> str:
    return SCOPE_ALL_KEYWORD if scope == SCOPE_ALL else _slug(scope, "scope")


def pollster(pollster_id: str) -> str:
    return f"{POLLSTERS}{_slug(pollster_id, 'pollster_id')}/"


def election(election_id: str) -> str:
    return f"{ELECTIONS}{_slug(election_id, 'election_id')}/"


def heatmap(measure: str = DEFAULT_MEASURE, election_id: str | None = None) -> str:
    route = f"{HOUSE_EFFECTS}{_measure(measure)}/"
    return route if election_id is None else f"{route}{_slug(election_id, 'election_id')}/"


def finding(pollster_id: str, entity_id: str, scope: str, measure: str) -> str:
    """One house, one entity, one election (or ``all``), one measure (sharing.md §4.1)."""
    return (
        f"{FINDINGS}{_slug(pollster_id, 'pollster_id')}/"
        f"{_entity(entity_id)}/{_scope(scope)}/{_measure(measure)}/"
    )


MIN_COMPARE = 2
MAX_COMPARE = 4


def compare(*pollster_ids: str) -> str:
    """``/comparatie/{p1}/{p2}[/{p3}[/{p4}]]/``: unique IDs in ascending ASCII order (§5)."""
    ids = [_slug(p, "pollster_id") for p in pollster_ids]
    if len(set(ids)) != len(ids):
        raise ValueError(f"duplicate pollster_id in a comparison: {ids}")
    if not MIN_COMPARE <= len(ids) <= MAX_COMPARE:
        raise ValueError(f"a comparison has {MIN_COMPARE} to {MAX_COMPARE} pollsters: {ids}")
    return f"{COMPARE}{'/'.join(sorted(ids))}/"


def methodology(m_id: str | None = None) -> str:
    """``M-2.5`` -> ``/metodologie/#m-2-5``; other anchors are used as given."""
    if m_id is None:
        return METHODOLOGY
    return f"{METHODOLOGY}#{methodology_anchor(m_id)}"


def methodology_anchor(m_id: str) -> str:
    return m_id.lower().replace(".", "-")


REPOSITORY_URL = "https://github.com/maxim-dirtu/sondaje-la-control"
SPEC_URL = f"{REPOSITORY_URL}/blob/main/docs/METHODOLOGY.md"
"""The full specification (English) in the public repository; the methodology page links each of
its sections to the exact heading there."""
SPEC_HEADINGS: dict[str, str] = {
    "M-1.1": "m-11-normalization-to-valid-votes",
    "M-1.2": "m-12-comparison-set",
    "M-1.3": "m-13-accuracy-window-and-recency-weight",
    "M-1.4": "m-14-domestic-vs-total-result",
    "M-1.5": "m-15-alliances-withdrawals-rounds",
    "M-1.6": "m-16-independence-unit",
    "M-1.7": "m-17-publication-timing",
    "M-2.1": "m-21-signed-error",
    "M-2.2": "m-22-mean-absolute-error",
    "M-2.4": "m-24-log-odds-accuracy-arzheimer--evans-2014",
    "M-2.5": "m-25-relative-house-effect-final-polls",
    "M-2.6": "m-26-relative-accuracy",
    "M-2.8": "m-28-comparisons-between-houses-t-022",
    "M-3.1": "m-31-market-average",
    "M-3.2": "m-32-campaign-house-effect",
    "M-3.3": "m-33-convergence-flag",
    "M-3.4": "m-34-herding",
    "M-3.5": "m-35-campaign-accuracy-against-the-result",
    "M-4": "m-4-statistical-significance",
    "M-4.1": "m-41-single-poll-sampling-error",
    "M-4.2": "m-42-sign-test-across-elections",
    "M-4.3": "m-43-t-test-on-house-effects",
    "M-4.4": "m-44-hierarchical-bayesian-model-target-model",
    "M-4.5": "m-45-conventions-of-the-frequentist-tests-t-024-t-025",
    "M-5.1": "m-51-components",
    "M-5.2": "m-52-shrinkage-and-certainty",
    "M-5.3": "m-53-transparency-checklist",
    "M-5.4": "m-54-weight-calibration",
    "M-5.5": "m-55-conventions-of-the-trust-score-t-043",
    "parameters": "tunable-parameters",
}
"""GitHub heading anchors of docs/METHODOLOGY.md, keyed by section ID (a test checks each one
against the headings, so a renamed heading fails the tests)."""


def methodology_spec(m_id: str) -> str:
    """``M-3.5`` -> the URL of that section of METHODOLOGY.md in the public repository."""
    return f"{SPEC_URL}#{SPEC_HEADINGS[m_id]}"


def repository_file(path: str) -> str:
    """A file of the public repository on ``main`` (the licence files, RIGHT_OF_REPLY.md)."""
    return f"{REPOSITORY_URL}/blob/main/{path}"


def repository_tree(ref: str = "main", path: str = "") -> str:
    """A directory of the public repository at ``ref`` (a branch or a commit)."""
    return f"{REPOSITORY_URL}/tree/{ref}" + (f"/{path}" if path else "")


ISSUES_URL = f"{REPOSITORY_URL}/issues"
"""The contact route of the site (T-057 Decision 3; owner decision on PR #64)."""
NEW_ISSUE_URL = f"{ISSUES_URL}/new"


def source_document(document_id: str) -> str:
    return f"{SOURCES}#{document_anchor(document_id)}"


def document_anchor(document_id: str) -> str:
    return f"doc-{document_id}"


def output_path(route: str) -> PurePosixPath:
    """The file, relative to the site root, that serves ``route``."""
    if not route.startswith("/") or not route.endswith("/"):
        raise ValueError(f"routes start and end with '/': {route!r}")
    return PurePosixPath(route.strip("/")) / "index.html"

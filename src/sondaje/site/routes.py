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
_ENTITY = re.compile(r"^_?[a-z0-9]+(-[a-z0-9]+)*$")
"""Entity IDs of build/ also include the common "others" bucket ``_others`` (M-2.8)."""


def _slug(value: str, kind: str, pattern: re.Pattern[str] = _SLUG) -> str:
    if not pattern.match(value):
        raise ValueError(f"not a valid {kind}: {value!r}")
    return value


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
        f"{_slug(entity_id, 'entity_id', _ENTITY)}/{_scope(scope)}/{_measure(measure)}/"
    )


def methodology(m_id: str | None = None) -> str:
    """``M-2.5`` -> ``/metodologie/#m-2-5``; other anchors are used as given."""
    if m_id is None:
        return METHODOLOGY
    return f"{METHODOLOGY}#{methodology_anchor(m_id)}"


def methodology_anchor(m_id: str) -> str:
    return m_id.lower().replace(".", "-")


def source_document(document_id: str) -> str:
    return f"{SOURCES}#{document_anchor(document_id)}"


def document_anchor(document_id: str) -> str:
    return f"doc-{document_id}"


def output_path(route: str) -> PurePosixPath:
    """The file, relative to the site root, that serves ``route``."""
    if not route.startswith("/") or not route.endswith("/"):
        raise ValueError(f"routes start and end with '/': {route!r}")
    return PurePosixPath(route.strip("/")) / "index.html"

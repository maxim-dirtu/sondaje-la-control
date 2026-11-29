"""URL scheme of the prototype (ADR-0013 point 1): every page is keyed by registry IDs.

All routes are built here, so that aligning them with the scheme published by T-032
(``docs/ux/sharing.md``) is a change to this module only. Every route is a directory with an
``index.html``, so the URLs have no file extension.
"""

from pathlib import PurePosixPath

HOME = "/"
LEADERBOARD = "/clasament/"
POLLSTERS = "/institute/"
ELECTIONS = "/alegeri/"
HEATMAPS = "/harta/"
CAMPAIGNS = "/campanii/"
METHODOLOGY = "/cum-masuram/"
SOURCES = "/surse/"

HEATMAP_VIEWS: dict[str, str] = {"campaign": "", "final": "finale"}
"""Views of the heatmap and their path segment: the whole campaign (M-3.2) is the default
route, the final polls (M-2.5) a sub-route."""


def pollster(pollster_id: str) -> str:
    return f"{POLLSTERS}{pollster_id}/"


def election(election_id: str) -> str:
    return f"{ELECTIONS}{election_id}/"


def heatmap(election_id: str, view: str = "campaign") -> str:
    if view not in HEATMAP_VIEWS:
        raise ValueError(f"unknown heatmap view: {view}")
    segment = HEATMAP_VIEWS[view]
    base = f"{HEATMAPS}{election_id}/"
    return f"{base}{segment}/" if segment else base


def campaign(election_id: str, pollster_id: str | None = None, entity_id: str | None = None) -> str:
    route = f"{CAMPAIGNS}{election_id}/"
    if pollster_id is None:
        return route
    route += f"{pollster_id}/"
    return route if entity_id is None else f"{route}{entity_id}/"


def methodology(anchor: str | None = None) -> str:
    return METHODOLOGY if anchor is None else f"{METHODOLOGY}#{anchor}"


def source_document(document_id: str) -> str:
    return f"{SOURCES}#{document_anchor(document_id)}"


def document_anchor(document_id: str) -> str:
    return f"doc-{document_id}"


def output_path(route: str) -> PurePosixPath:
    """The file, relative to the site root, that serves ``route``."""
    if not route.startswith("/") or not route.endswith("/"):
        raise ValueError(f"routes start and end with '/': {route!r}")
    return PurePosixPath(route.strip("/")) / "index.html"

"""The ledger of published routes (sharing.md §2: a URL that was published keeps answering).

``published_routes.txt`` (next to this module, in git) lists every canonical page route that a
public deploy has put online, one per line, sorted, append-only. Every build reads it: a ledger
route that the current ``build/`` no longer produces (an item withdrawn, or corrected away) gets
a short notice page instead of a 404, and the route is never reused.

The ledger is written by ``sondaje site --record-routes`` and committed with the release. A
public build refuses to run when one of its canonical routes is not in the ledger, so that a
route cannot go public without being recorded (the deploy then fails before the upload; record
the routes, commit, and deploy again).
"""

from collections.abc import Iterable
from pathlib import Path

LEDGER_NAME = "published_routes.txt"
DEFAULT_PATH = Path("src") / "sondaje" / "site" / LEDGER_NAME
"""Relative to the repository root, like the other defaults of ``sondaje site``."""
HEADER = (
    "# Routes published by a public deploy of the site (T-052, sharing.md §2). Append-only:\n"
    "# a route is never removed. Written by `sondaje site --record-routes`; see\n"
    "# src/sondaje/site/ledger.py.\n"
)


def read(path: Path) -> list[str]:
    if not path.is_file():
        return []
    routes = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            routes.append(line)
    return routes


def record(path: Path, routes: Iterable[str]) -> list[str]:
    """Add ``routes`` to the ledger at ``path``; return the routes that were not in it."""
    existing = read(path)
    new = sorted(set(routes) - set(existing))
    if new:
        lines = sorted({*existing, *new})
        path.write_text(HEADER + "".join(f"{r}\n" for r in lines), encoding="utf-8", newline="\n")
    return new


def retired(ledger: Iterable[str], built: Iterable[str]) -> list[str]:
    """Ledger routes that the current build does not produce."""
    current = set(built)
    return sorted(r for r in set(ledger) if r not in current)


def unrecorded(ledger: Iterable[str], built: Iterable[str]) -> list[str]:
    """Routes of the current build that the ledger does not list yet."""
    known = set(ledger)
    return sorted(r for r in set(built) if r not in known)

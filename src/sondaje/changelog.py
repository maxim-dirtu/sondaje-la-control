"""The public changelog of data and method versions (T-057; DATA_MODEL.md §12, ADR-0019 D9).

There are no versioned paths: every page carries ``data_date`` and ``data_version``, and
``data/changelog/changelog.csv`` lists what changed between the published versions, each entry
with the first public ``data_version`` that carries it. ``/pentru-jurnalisti/#modificari``
shows the list. An entry whose ``published_date`` and ``data_version`` are still empty is
*pending*: it goes online with the next public deploy, and the coordinator fills both columns
once that deploy is live (the entry cannot name the commit that contains it).

The file is our own record, not analysis data: no metric reads it, and ``data_date`` leaves it
out (:mod:`sondaje.replies.version`), so recording an entry does not move the data date.
"""

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from sondaje.schema import CHANGES, Location

DIRECTORY = str(Location.CHANGELOG)
PAGES_SEPARATOR = ";"
PAGE_RE = re.compile(r"^/(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*(?:#[a-z0-9]+(?:-[a-z0-9]+)*)?$")
"""A root-relative route of the site (sharing.md §2: slug segments, trailing slash), optionally
with a fragment (``/metodologie/#m-3-5``)."""

ACKNOWLEDGE_DAYS = 7
"""We answer a report of an error in our data within this many calendar days (T-057
Decision 1; the corrections policy on ``/pentru-jurnalisti/#corecturi``)."""
CORRECTION_DAYS = 14
"""A confirmed error is corrected and listed in the changelog within this many calendar days of
the confirmation, unless the correction changes a house's findings materially: then the house's
right-of-reply period comes first (RIGHT_OF_REPLY.md §8)."""


@dataclass(frozen=True)
class Change:
    """One row of ``changelog.csv``, as stored."""

    change_id: str
    published_date: str
    data_version: str
    change_type: str
    summary: str
    pages: tuple[str, ...]

    @property
    def pending(self) -> bool:
        return not self.published_date


def path(data_dir: Path) -> Path:
    return data_dir / DIRECTORY / CHANGES.filename


def split_pages(value: str) -> tuple[str, ...]:
    return tuple(p.strip() for p in value.split(PAGES_SEPARATOR) if p.strip())


def load(data_dir: Path) -> list[Change]:
    """Every entry in file order; an absent file is an empty changelog."""
    file = path(data_dir)
    if not file.is_file():
        return []
    with file.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is not None and tuple(reader.fieldnames) != CHANGES.header:
            raise ValueError(
                f"{file.as_posix()}: header differs from DATA_MODEL.md §{CHANGES.section}"
            )
        return [
            Change(
                change_id=row["change_id"],
                published_date=row["published_date"],
                data_version=row["data_version"],
                change_type=row["change_type"],
                summary=row["summary"],
                pages=split_pages(row["pages"]),
            )
            for row in reader
        ]

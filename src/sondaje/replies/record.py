"""Read and append the right-of-reply record (``data/replies/``, DATA_MODEL.md §11)."""

import csv
import datetime as dt
import io
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from sondaje.replies.findings import Finding, group_rows
from sondaje.schema import NOTIFIED_FINDINGS, REPLIES, Table

DIRECTORY = "replies"
TEXTS = "texts"
WAITING_STATUS = "open"


@dataclass
class Record:
    """Both record files, as lists of string rows in file order."""

    data_dir: Path
    notices: list[dict[str, str]] = field(default_factory=list)
    findings: list[dict[str, str]] = field(default_factory=list)

    @property
    def directory(self) -> Path:
        return self.data_dir / DIRECTORY

    def notices_of(self, pollster_id: str) -> list[dict[str, str]]:
        """The house's notices, oldest first (by ``notice_date``, then ``notice_id``)."""
        rows = [r for r in self.notices if r["pollster_id"] == pollster_id]
        return sorted(rows, key=lambda r: (r["notice_date"], r["notice_id"]))

    def last_notice(self, pollster_id: str) -> dict[str, str] | None:
        rows = self.notices_of(pollster_id)
        return rows[-1] if rows else None

    def notice(self, notice_id: str) -> dict[str, str]:
        for row in self.notices:
            if row["notice_id"] == notice_id:
                return row
        raise KeyError(f"notice {notice_id!r} is not in data/replies/replies.csv")

    def snapshot(self, notice_id: str) -> list[Finding]:
        return group_rows(r for r in self.findings if r["notice_id"] == notice_id).get(
            notice_id, []
        )

    def pollsters(self) -> set[str]:
        return {r["pollster_id"] for r in self.notices}

    def text_path(self, notice_id: str, answer: bool = False) -> Path:
        """``texts/<notice_id>.txt`` (the house's words) or ``texts/<notice_id>.answer.txt``."""
        name = f"{notice_id}.answer.txt" if answer else f"{notice_id}.txt"
        return self.directory / TEXTS / name


def _read(path: Path, table: Table) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is not None and tuple(reader.fieldnames) != table.header:
            raise ValueError(
                f"{path.as_posix()}: header differs from DATA_MODEL.md §{table.section}"
            )
        return list(reader)


def load(data_dir: Path) -> Record:
    directory = data_dir / DIRECTORY
    return Record(
        data_dir=data_dir,
        notices=_read(directory / REPLIES.filename, REPLIES),
        findings=_read(directory / NOTIFIED_FINDINGS.filename, NOTIFIED_FINDINGS),
    )


def _lines(rows: Iterable[Mapping[str, str]], table: Table) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    for row in rows:
        writer.writerow([row.get(column, "") for column in table.header])
    return buffer.getvalue()


def append(path: Path, table: Table, rows: Iterable[Mapping[str, str]]) -> None:
    """Append rows at the end (both files are append-only, DATA_MODEL.md §2.2), header if new."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "" if path.is_file() else ",".join(table.header) + "\n"
    with path.open("a", encoding="utf-8", newline="") as handle:
        handle.write(text + _lines(rows, table))


def notice_row(
    *,
    notice_id: str,
    pollster_id: str,
    kind: str,
    data_version: str,
    notice_date: dt.date,
    deadline: dt.date,
    source_url: str,
) -> dict[str, str]:
    """A new notice: the period is open, no reply yet (DATA_MODEL.md §11.2)."""
    return {
        "notice_id": notice_id,
        "pollster_id": pollster_id,
        "notice_kind": kind,
        "data_version": data_version,
        "notice_date": notice_date.isoformat(),
        "deadline": deadline.isoformat(),
        "status": WAITING_STATUS,
        "source_url": source_url,
        "source_type": "other",
        "retrieved_at": notice_date.isoformat(),
        "verified": "true",
        "notes": "Notice sent by the owner by email; the correspondence is kept privately.",
    }


def finding_rows(notice_id: str, pollster_id: str, findings: Iterable[Finding]) -> list[dict]:
    return [
        {
            "notice_id": notice_id,
            "pollster_id": pollster_id,
            "kind": f.kind,
            "key": f.key,
            "value": f.value,
        }
        for f in findings
    ]

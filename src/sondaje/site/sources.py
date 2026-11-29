"""Source links of every poll value and official result (I-019, T-030 fix 9).

Links are generated from the canonical provenance files, never typed by hand:

- a poll's documents are its ``polls.document_id`` (the document its values were taken from),
  the documents of the inventory rows that point to the same ``poll_id`` (for example the first
  publication of the same values), and the documents of the same directory that its ``notes``
  cite by ID (for example the article that gives the fieldwork dates of a broadcast graphic);
- each document's original URL (``source_url``), archived copy (``archive_url``) and hash come
  from ``archive_manifest.csv``;
- an official result links the ``source_url`` of ``results.csv`` and the election's
  ``archive_manifest.csv``.
"""

import re
from collections import defaultdict
from dataclasses import dataclass

import pandas as pd

ROLE_PRIMARY = "primary"
ROLE_INVENTORY = "inventory"
ROLE_NOTES = "notes"
ROLE_RESULTS = "results"
ROLE_CROSS_CHECK = "cross_check"

_DOC_ID = re.compile(r"\b([a-z0-9]+(?:-[a-z0-9]+)*-doc-\d+)\b")


@dataclass(frozen=True)
class SourceDocument:
    document_id: str
    title: str
    published_date: str
    format: str
    source_url: str
    archive_url: str
    sha256: str
    source_type: str
    retrieved_at: str
    role: str


@dataclass(frozen=True)
class PollSources:
    poll_id: str
    pollster_id: str
    verified: bool
    source_type: str
    documents: tuple[SourceDocument, ...]


@dataclass(frozen=True)
class ResultSources:
    election_id: str
    source_urls: tuple[str, ...]
    documents: tuple[SourceDocument, ...]


@dataclass(frozen=True)
class InventoryStatus:
    election_id: str
    status: str
    exclusion_reason: str


@dataclass(frozen=True)
class DocumentEntry:
    """One archived document on the sources page."""

    owner_kind: str  # "pollster" or "election"
    owner_id: str
    document: SourceDocument
    inventory: tuple[InventoryStatus, ...]
    polls: tuple[str, ...]


def _document(row: pd.Series, role: str) -> SourceDocument:
    return SourceDocument(
        document_id=row["document_id"],
        title=row.get("title", ""),
        published_date=row.get("published_date", ""),
        format=row.get("format", ""),
        source_url=row.get("source_url", ""),
        archive_url=row.get("archive_url", ""),
        sha256=row.get("sha256", ""),
        source_type=row.get("source_type", ""),
        retrieved_at=row.get("retrieved_at", ""),
        role=role,
    )


class SourceIndex:
    """Lookup of source documents for polls and official results."""

    def __init__(
        self,
        canonical_polls: pd.DataFrame,
        poll_manifests: pd.DataFrame,
        inventories: pd.DataFrame,
        results: pd.DataFrame,
        election_manifests: pd.DataFrame,
    ) -> None:
        self._polls = {row["poll_id"]: row for _, row in canonical_polls.iterrows()}
        self._manifest = {row["document_id"]: row for _, row in poll_manifests.iterrows()}
        self._inventories = inventories
        self._results = results
        self._election_manifests = election_manifests
        self._poll_cache: dict[str, PollSources] = {}

    def has_poll(self, poll_id: str) -> bool:
        return poll_id in self._polls

    def poll(self, poll_id: str) -> PollSources:
        """Every document behind a poll, the primary one first."""
        if poll_id in self._poll_cache:
            return self._poll_cache[poll_id]
        row = self._polls.get(poll_id)
        if row is None:
            raise KeyError(f"unknown poll_id {poll_id!r}")
        ordered: dict[str, str] = {}
        primary = row["document_id"]
        if primary:
            ordered[primary] = ROLE_PRIMARY
        inventory = self._inventories
        if not inventory.empty:
            linked = inventory[(inventory["poll_id"] == poll_id) & (inventory["document_id"] != "")]
            for document_id in linked["document_id"]:
                ordered.setdefault(document_id, ROLE_INVENTORY)
        prefix = f"{row['pollster_id']}-doc-"
        for document_id in _DOC_ID.findall(row.get("notes", "")):
            if document_id.startswith(prefix) and document_id in self._manifest:
                ordered.setdefault(document_id, ROLE_NOTES)
        documents = tuple(
            _document(self._manifest[doc], role)
            for doc, role in ordered.items()
            if doc in self._manifest
        )
        sources = PollSources(
            poll_id=poll_id,
            pollster_id=row["pollster_id"],
            verified=row["verified"].lower() == "true",
            source_type=row["source_type"],
            documents=documents,
        )
        self._poll_cache[poll_id] = sources
        return sources

    def result(self, election_id: str) -> ResultSources:
        """The official sources of an election's results (AEP/BEC)."""
        results = self._results
        urls: list[str] = []
        if not results.empty:
            for url in results.loc[results["election_id"] == election_id, "source_url"]:
                if url and url not in urls:
                    urls.append(url)
        manifests = self._election_manifests
        documents: list[SourceDocument] = []
        if not manifests.empty:
            rows = manifests[manifests["election_id"] == election_id]
            for _, row in rows.iterrows():
                role = ROLE_RESULTS if row["source_url"] in urls else ROLE_CROSS_CHECK
                documents.append(_document(row, role))
        documents.sort(key=lambda d: (d.role != ROLE_RESULTS, d.document_id))
        return ResultSources(election_id, tuple(urls), tuple(documents))

    def documents(self) -> list[DocumentEntry]:
        """Every archived document, with its inventory status and the polls it feeds."""
        fed: dict[str, list[str]] = defaultdict(list)
        for poll_id in self._polls:
            for document in self.poll(poll_id).documents:
                fed[document.document_id].append(poll_id)
        entries: list[DocumentEntry] = []
        inventory = self._inventories
        for document_id, row in sorted(self._manifest.items()):
            statuses: tuple[InventoryStatus, ...] = ()
            if not inventory.empty:
                rows = inventory[inventory["document_id"] == document_id]
                statuses = tuple(
                    InventoryStatus(r["election_id"], r["status"], r["exclusion_reason"])
                    for _, r in rows.iterrows()
                )
            entries.append(
                DocumentEntry(
                    owner_kind="pollster",
                    owner_id=row.get("pollster_id", "") or document_id.split("-doc-")[0],
                    document=_document(row, ROLE_PRIMARY),
                    inventory=statuses,
                    polls=tuple(sorted(fed.get(document_id, []))),
                )
            )
        manifests = self._election_manifests
        if not manifests.empty:
            for election_id in sorted(set(manifests["election_id"])):
                for document in self.result(election_id).documents:
                    entries.append(DocumentEntry("election", election_id, document, (), ()))
        return entries

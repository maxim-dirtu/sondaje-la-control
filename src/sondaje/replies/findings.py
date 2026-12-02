"""What a house was notified about, and what changed since (docs/RIGHT_OF_REPLY.md §7 and §8).

A *snapshot* is the list of a house's findings in ``build/`` that a reader sees on its card:
the provisional grade and its state, the certainty, the score, the elections analysed, the
campaign verdicts (M-3.5), the two flags (M-3.3, M-3.4) and the direction of the pooled
deviation (M-4.4 ``m̄``). Each finding is one ``(kind, key, value)`` row; a finding that does not
exist (no grade, no score) has no row. The snapshot of each notice is stored in
``data/replies/notified_findings.csv`` (DATA_MODEL.md §11.3).

:func:`compare` lists the differences between the last notified snapshot and a new build, and
marks each one *material* (a new notice is needed before publication) or *minor* (listed only),
by the rules of RIGHT_OF_REPLY.md §8.
"""

import csv
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

SCORES = Path("trust") / "scores.csv"
VERDICTS = Path("campaign_accuracy") / "verdicts.csv"
CONVERGENCE = Path("convergence") / "flags.csv"
HERDING = Path("herding") / "ratios.csv"
BIAS = Path("bayes") / "bias.csv"
TRUST_SETTINGS = Path("trust") / "settings.csv"
BUILD_FILES = (SCORES, VERDICTS, CONVERGENCE, HERDING, BIAS)
"""The ``build/`` tables a snapshot reads; ``sondaje pipeline`` writes all of them."""

GRADE_KINDS = ("grade", "grade_status", "provisional", "certainty")
NO_VERDICT = (None, "insufficient_data")
DIRECTIONS = ("above", "below")
FINAL_POLL = "final_poll"
POLLS_ONLY = "polls_only"

CATEGORY = {
    "grade": "grade",
    "grade_status": "grade",
    "provisional": "grade",
    "certainty": "grade",
    "score": "grade",
    "n_elections": "elections",
    "election": "elections",
    "verdict": "verdicts",
    "flag_convergence": "flags",
    "flag_herding": "flags",
    "pooled_bias": "pooled_bias",
}
"""The part of the card each kind belongs to; the update letter names the parts that changed."""


class MissingBuildFile(FileNotFoundError):
    """A ``build/`` table that a snapshot needs is missing (run ``sondaje pipeline`` first)."""


@dataclass(frozen=True, order=True)
class Finding:
    kind: str
    key: str
    value: str


@dataclass(frozen=True)
class Change:
    """One difference between the notified snapshot and the new build."""

    pollster_id: str
    kind: str
    key: str
    old: str | None
    new: str | None
    material: bool

    @property
    def category(self) -> str:
        return CATEGORY[self.kind]

    def describe(self) -> str:
        level = "MATERIAL" if self.material else "minor"
        where = f" {self.key}" if self.key else ""
        old = "(none)" if self.old is None else self.old
        new = "(none)" if self.new is None else self.new
        return f"{level:8} {self.kind}{where}: {old} -> {new}"


def _read(build_dir: Path, relative: Path) -> list[dict[str, str]]:
    path = build_dir / relative
    if not path.is_file():
        raise MissingBuildFile(f"{path.as_posix()} is missing; run 'uv run sondaje pipeline' first")
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _flag(row: Mapping[str, str]) -> str:
    if row["status"] != "ok":
        return row["status"]
    return row["flag"].strip().lower()


def _direction(row: Mapping[str, str]) -> str:
    """``above`` / ``below`` when the 90% interval of ``m̄`` excludes zero, else ``zero``."""
    if row["status"] != "ok":
        return row["status"]
    low, high = float(row["m_ci90_low"]), float(row["m_ci90_high"])
    if low > 0:
        return "above"
    if high < 0:
        return "below"
    return "zero"


def build_snapshots(build_dir: Path) -> dict[str, list[Finding]]:
    """The snapshot of every house that has a row in ``build/trust/scores.csv``."""
    tables = {relative: _read(build_dir, relative) for relative in BUILD_FILES}
    findings: dict[str, set[Finding]] = {}
    for row in tables[SCORES]:
        house: set[Finding] = set()
        house.add(Finding("grade_status", "", row["grade_status"]))
        house.add(Finding("provisional", "", row["provisional"].strip().lower()))
        house.add(Finding("n_elections", "", row["n_elections"]))
        for kind in ("grade", "certainty", "score"):
            if row[kind]:
                house.add(Finding(kind, "", row[kind]))
        for election_id in filter(None, row["elections"].split(";")):
            house.add(Finding("election", election_id, FINAL_POLL))
        findings[row["pollster_id"]] = house

    def add(pollster_id: str, finding: Finding) -> None:
        if pollster_id in findings:
            findings[pollster_id].add(finding)

    final = {(p, f.key) for p, fs in findings.items() for f in fs if f.kind == "election"}
    for row in tables[VERDICTS]:
        pollster_id, election_id = row["pollster_id"], row["election_id"]
        if (pollster_id, election_id) not in final:
            add(pollster_id, Finding("election", election_id, POLLS_ONLY))
        add(pollster_id, Finding("verdict", f"{election_id}/{row['entity_id']}", row["verdict"]))
    for relative, kind in ((CONVERGENCE, "flag_convergence"), (HERDING, "flag_herding")):
        for row in tables[relative]:
            key = f"{row['election_id']}/{row['entity_id']}"
            add(row["pollster_id"], Finding(kind, key, _flag(row)))
    for row in tables[BIAS]:
        add(row["pollster_id"], Finding("pooled_bias", row["lean_id"], _direction(row)))
    return {pollster_id: sorted(house) for pollster_id, house in sorted(findings.items())}


def min_grade_elections(build_dir: Path) -> int:
    """``min_elections_for_grade`` of ``build/trust/settings.csv`` (M-5.2)."""
    for row in _read(build_dir, TRUST_SETTINGS):
        if row["parameter"] == "min_elections_for_grade":
            return int(float(row["value"]))
    raise MissingBuildFile("build/trust/settings.csv has no min_elections_for_grade")


def is_material(kind: str, old: str | None, new: str | None) -> bool:
    """RIGHT_OF_REPLY.md §8: which differences need a new notice before publication.

    Material: any change of the grade, its state, its provisional label or its certainty; an
    election added, removed or gaining or losing its final poll; a campaign verdict that
    appears, disappears or changes (``insufficient_data`` and no row both mean "no verdict");
    a flag that is raised or cleared; a pooled deviation whose interval starts or stops
    excluding zero, or changes side. Minor: the score alone (its grade unchanged), and changes
    between "not evaluable" states.
    """
    if old == new:
        return False
    if kind in GRADE_KINDS or kind in ("election", "n_elections"):
        return True
    if kind == "verdict":
        return not (old in NO_VERDICT and new in NO_VERDICT)
    if kind in ("flag_convergence", "flag_herding"):
        return "true" in (old, new)
    if kind == "pooled_bias":
        return old in DIRECTIONS or new in DIRECTIONS
    return False


def compare(pollster_id: str, old: Iterable[Finding], new: Iterable[Finding]) -> list[Change]:
    """Every difference between two snapshots of one house, material ones first."""
    before = {(f.kind, f.key): f.value for f in old}
    after = {(f.kind, f.key): f.value for f in new}
    changes = [
        Change(pollster_id, kind, key, before.get((kind, key)), after.get((kind, key)), False)
        for kind, key in sorted(before.keys() | after.keys())
        if before.get((kind, key)) != after.get((kind, key))
    ]
    changes = [
        Change(c.pollster_id, c.kind, c.key, c.old, c.new, is_material(c.kind, c.old, c.new))
        for c in changes
    ]
    return sorted(changes, key=lambda c: (not c.material, c.kind, c.key))


def group_rows(rows: Iterable[Mapping[str, str]]) -> dict[str, list[Finding]]:
    """``notified_findings.csv`` rows grouped by ``notice_id``."""
    grouped: dict[str, list[Finding]] = defaultdict(list)
    for row in rows:
        grouped[row["notice_id"]].append(Finding(row["kind"], row["key"], row["value"]))
    return {notice: sorted(findings) for notice, findings in grouped.items()}

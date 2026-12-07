"""Shared helpers for the validation tests: copies of the fixture data directories."""

import contextlib
import csv
import datetime as dt
import io
import shutil
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, NamedTuple

import pytest

from sondaje import config as config_module
from sondaje.pipeline import run_pipeline
from sondaje.report import Report
from sondaje.validation import Issue, ValidationConfig, validate

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
FIXTURE_REFERENCE_DATE = dt.date(2099, 12, 31)
"""The fictitious fixtures are dated 2099 (DATA_MODEL.md §10); R-11 needs a later 'today'."""


class DataDir:
    """A writable copy of a fixture data directory, with small CSV editing helpers.

    Row positions are file line numbers, as in validation messages (header = 1).
    """

    def __init__(self, root: Path) -> None:
        self.root = root

    def path(self, rel: str) -> Path:
        return self.root / rel

    def read_bytes(self, rel: str) -> bytes:
        return self.path(rel).read_bytes()

    def write_bytes(self, rel: str, content: bytes) -> None:
        self.path(rel).parent.mkdir(parents=True, exist_ok=True)
        self.path(rel).write_bytes(content)

    def remove(self, rel: str) -> None:
        self.path(rel).unlink()

    def read(self, rel: str) -> tuple[list[str], list[list[str]]]:
        text = self.read_bytes(rel).decode("utf-8")
        records = list(csv.reader(io.StringIO(text, newline="")))
        return records[0], records[1:]

    def write(self, rel: str, header: list[str], rows: list[list[str]]) -> None:
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
        self.write_bytes(rel, buffer.getvalue().encode("utf-8"))

    def update(self, rel: str, line: int, **changes: str) -> None:
        header, rows = self.read(rel)
        row = rows[line - 2]
        for column, value in changes.items():
            row[header.index(column)] = value
        self.write(rel, header, rows)

    def append_copy(self, rel: str, line: int, **changes: str) -> None:
        header, rows = self.read(rel)
        row = list(rows[line - 2])
        for column, value in changes.items():
            row[header.index(column)] = value
        self.write(rel, header, [*rows, row])

    def delete(self, rel: str, *lines: int) -> None:
        header, rows = self.read(rel)
        drop = {line - 2 for line in lines}
        self.write(rel, header, [row for i, row in enumerate(rows) if i not in drop])

    def replace_value(self, rel: str, column: str, old: str, new: str) -> None:
        header, rows = self.read(rel)
        index = header.index(column)
        for row in rows:
            if row[index] == old:
                row[index] = new
        self.write(rel, header, rows)

    def issues(self, reference_date: dt.date = FIXTURE_REFERENCE_DATE) -> list[Issue]:
        return validate(self.root, ValidationConfig(reference_date=reference_date))


type DataDirFactory = Callable[[str], DataDir]


class RealPipeline(NamedTuple):
    build_dir: Path
    """The tables of the whole pipeline run on the real ``data/``."""
    report: Report
    """The :class:`Report` that the pipeline's ``report`` step built (same run, same tables)."""


@pytest.fixture(scope="session")
def real_pipeline(tmp_path_factory: pytest.TempPathFactory) -> RealPipeline:
    """Run ``sondaje pipeline`` once on the real data, for every module that needs its tables.

    Read-only: tests that change a table work on a copy. The report built by the ``report`` step
    is kept, so that no test builds it a second time.
    """
    from sondaje import report as report_module

    built: list[Report] = []
    original = report_module.build_report

    def capture(*args: Any, **kwargs: Any) -> Report:
        built.append(original(*args, **kwargs))
        return built[-1]

    build_dir = tmp_path_factory.mktemp("pipeline")
    with pytest.MonkeyPatch.context() as patch, real_scope():
        patch.setattr(report_module, "build_report", capture)
        run_pipeline(REPO_ROOT / "data", build_dir)
    assert len(built) == 1
    return RealPipeline(build_dir, built[0])


@contextlib.contextmanager
def real_scope() -> Iterator[None]:
    """The real default analysis and grade scopes (:data:`sondaje.config.ANALYSIS_ELECTIONS`,
    T-061; :data:`sondaje.config.GRADED_ELECTIONS`, T-070), for code that runs on the real
    ``data/``."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            config_module, "DEFAULT_ANALYSIS_ELECTIONS", config_module.ANALYSIS_ELECTIONS
        )
        patch.setattr(config_module, "DEFAULT_GRADED_ELECTIONS", config_module.GRADED_ELECTIONS)
        yield


@pytest.fixture(scope="session", autouse=True)
def _fixture_scope() -> Iterator[None]:
    """Fictitious data (2099 elections, synthetic IDs) is analysed and graded whole: for the test
    session the default analysis and grade scopes are every registered election (T-061, T-070).
    Code on the real ``data/`` restores the real defaults with :func:`real_scope`
    (``real_pipeline``, the tests that use it, and the tests marked ``real_scope``)."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(config_module, "DEFAULT_ANALYSIS_ELECTIONS", None)
        patch.setattr(config_module, "DEFAULT_GRADED_ELECTIONS", None)
        yield


@pytest.fixture(autouse=True)
def _real_data_scope(request: pytest.FixtureRequest) -> Iterator[None]:
    if "real_pipeline" in request.fixturenames or request.node.get_closest_marker("real_scope"):
        with real_scope():
            yield
    else:
        yield


@pytest.fixture
def fixture_copy(tmp_path: Path) -> DataDirFactory:
    """Return a factory that copies ``tests/fixtures/<name>/`` into a temporary directory."""

    def make(name: str) -> DataDir:
        target = tmp_path / name
        shutil.copytree(FIXTURES / name, target)
        return DataDir(target)

    return make

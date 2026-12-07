"""The public changelog (T-057; DATA_MODEL.md §12, ADR-0019 D9) and its rules R-95…R-99."""

import re

import pytest

from conftest import REPO_ROOT, DataDir, DataDirFactory
from sondaje import changelog
from sondaje.schema import CHANGELOG_TABLES, CHANGES
from test_schema import documented_columns, documented_values, section

FILE = "changelog/changelog.csv"
VERSION = "2099-06-01.abcdef1"
SOURCE = "https://github.com/maxim-dirtu/sondaje-la-control/pull/1"


def _entry(change_id: str, change_type: str, published: str = "", version: str = "", **kw):
    return [
        change_id,
        published,
        version,
        change_type,
        kw.get("summary", "Date noi: sondajele finale ale unei alegeri."),
        kw.get("pages", "/alegeri/parl-2099-cd/;/metodologie/#m-3-5"),
        SOURCE,
        "other",
        "2099-06-02",
        "true",
        "Test entry.",
    ]


@pytest.fixture
def logged(fixture_copy: DataDirFactory) -> DataDir:
    """The §10 example with a published launch entry and a pending update."""
    data = fixture_copy("example")
    data.write(
        FILE,
        list(CHANGES.header),
        [
            _entry("launch", "launch", "2099-06-02", VERSION, pages="/"),
            _entry("2099-07-update", "update"),
        ],
    )
    return data


def changelog_rules(data: DataDir) -> set[tuple[str, str]]:
    return {(i.rule, i.severity.value) for i in data.issues() if "/changelog/" in i.path}


def test_a_valid_changelog_has_no_issue(logged: DataDir) -> None:
    assert changelog_rules(logged) == set()
    changes = changelog.load(logged.root)
    assert [c.change_id for c in changes] == ["launch", "2099-07-update"]
    assert not changes[0].pending and changes[1].pending
    assert changes[1].pages == ("/alegeri/parl-2099-cd/", "/metodologie/#m-3-5")


def _set(line: int, **changes: str):
    return lambda d: d.update(FILE, line, **changes)


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (_set(3, published_date="2099-07-01"), {("R-95", "error")}),
        (_set(2, data_version=f"{VERSION}-dirty"), {("R-95", "error")}),
        (_set(2, data_version="2099-06-09.abcdef1"), {("R-95", "error")}),
        (_set(2, published_date="2100-01-02"), {("R-95", "error")}),
        (_set(3, summary="Sondajul a fost manipulat."), {("R-96", "error")}),
        (_set(3, summary="Corectură: o dată greşită."), {("R-96", "error")}),
        (_set(3, pages="alegeri/parl-2099-cd/"), {("R-97", "error")}),
        (_set(3, pages="/Alegeri/"), {("R-97", "error")}),
        (_set(3, pages="/alegeri/;/alegeri/"), {("R-97", "error")}),
        (_set(3, change_type="launch"), {("R-98", "error")}),
        (
            lambda d: d.append_copy(FILE, 2, change_id="2099-08-fix", change_type="correction"),
            {("R-99", "warning")},
        ),
        (lambda d: d.append_copy(FILE, 3), {("R-04", "error")}),
    ],
)
def test_changelog_rules_fail_on_one_mutation(logged: DataDir, mutate, expected) -> None:
    mutate(logged)
    assert changelog_rules(logged) == expected


def test_changelog_schema_matches_data_model() -> None:
    for table in CHANGELOG_TABLES:
        rows = documented_columns(table)
        assert [row[0].strip("`") for row in rows] == list(table.header), table.name
        for row, column in zip(rows, table.columns, strict=True):
            assert (row[1], row[2]) == (column.type.value, column.required.value), column.name
            if column.values:
                assert documented_values(row[3]) == set(column.values), column.name
    block = re.search(r"```text\n(.*?)```", section("12.1"), flags=re.S)
    assert block
    assert block.group(1).split() == [f"changelog/{CHANGES.filename}", ",".join(CHANGES.header)]


def test_the_committed_changelog_opens_with_the_launch_entry() -> None:
    """T-057 writes the launch entry; T-059 fills its date and version after the deploy."""
    changes = changelog.load(REPO_ROOT / "data")
    assert changes and changes[0].change_type == "launch"
    assert all(changelog.PAGE_RE.match(p) for c in changes for p in c.pages)

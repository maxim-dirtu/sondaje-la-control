"""The right-of-reply record and checks (T-053; docs/RIGHT_OF_REPLY.md, DATA_MODEL.md §11).

Unit tests use a small hand-written build for the fictitious house ``exemplar`` of the
DATA_MODEL §10 example; one test reads the real pipeline output (four houses).
"""

import csv
import datetime as dt
import os
import re
import subprocess
import tomllib
from importlib import resources
from pathlib import Path

import pytest

from conftest import REPO_ROOT, DataDir, DataDirFactory, RealPipeline
from sondaje import replies, wording
from sondaje.cli import main
from sondaje.replies import command, findings
from sondaje.replies.findings import Finding, compare, is_material
from sondaje.replies.letters import Letters, Notice, strings_of
from sondaje.replies.version import data_version
from sondaje.schema import NOTIFIED_FINDINGS, REPLY_TABLES
from test_schema import documented_columns, documented_values, section

HOUSE = "exemplar"
SENT = dt.date(2099, 6, 1)
NOTICE = f"{HOUSE}-20990601"
VERSION = "2099-05-30.abcdef1"
PREVIEW = "https://prelaunch.example.pages.dev"
NOTICES = "replies/replies.csv"
SNAPSHOTS = "replies/notified_findings.csv"
TEXT = f"replies/texts/{NOTICE}.txt"
ANSWER = f"replies/texts/{NOTICE}.answer.txt"


def _write(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def fake_build(
    root: Path,
    *,
    grade: str = "C",
    certainty: str = "medium",
    score: str = "66.25",
    elections: str = "parl-2099-cd;pres-2099-r1;pres-2099-r2",
    verdict: str = "constant_above",
    flag: str = "False",
    bias: tuple[str, str] = ("-0.5", "2.0"),
) -> Path:
    """The ``build/`` tables a snapshot reads, for one house, with the given findings."""
    status = "graded" if grade else "no_grade_yet"
    n = str(len(elections.split(";")))
    columns = "pollster_id,n_elections,elections,score,grade,grade_status,provisional,certainty"
    _write(
        root / "trust/scores.csv",
        columns.split(","),
        [[HOUSE, n, elections, score, grade, status, "True", certainty]],
    )
    _write(root / "trust/settings.csv", ["parameter", "value"], [["min_elections_for_grade", "3"]])
    _write(
        root / "campaign_accuracy/verdicts.csv",
        ["election_id", "pollster_id", "entity_id", "verdict"],
        [["parl-2099-cd", HOUSE, "pa", verdict], ["parl-2099-cd", HOUSE, "pb", "close"]],
    )
    for relative in ("convergence/flags.csv", "herding/ratios.csv"):
        _write(
            root / relative,
            ["election_id", "pollster_id", "entity_id", "flag", "status"],
            [["parl-2099-cd", HOUSE, "pa", flag, "ok"]],
        )
    _write(
        root / "bayes/bias.csv",
        ["pollster_id", "lean_id", "m_ci90_low", "m_ci90_high", "status"],
        [[HOUSE, "pa", *bias, "ok"]],
    )
    return root


def reviewed_letters() -> Letters:
    text = resources.files("sondaje.replies").joinpath("letters_ro.toml").read_text("utf-8")
    strings = tomllib.loads(text)
    strings["review"]["status"] = "passed"
    strings["review"]["reviewed_digest"] = Letters(strings).texts_digest()
    return Letters(strings)


def record_notice(data: Path, build: Path, sent: dt.date = SENT, **kwargs: str) -> None:
    letters = reviewed_letters()
    prepared = command.prepare(
        build_dir=build,
        data_dir=data,
        preview_url=PREVIEW,
        brand="Sondaje la Control",
        notice_date=sent,
        version=VERSION,
        letters=letters,
        **kwargs,
    )
    command.record_notices(prepared, data, letters)


@pytest.fixture
def notified(fixture_copy: DataDirFactory, tmp_path: Path) -> tuple[DataDir, Path]:
    """The §10 example with one notice to ``exemplar``, replied with a published statement."""
    data = fixture_copy("example")
    build = fake_build(tmp_path / "build")
    record_notice(data.root, build)
    data.update(
        NOTICES,
        2,
        status="replied",
        reply_date="2099-06-05",
        reply_types="statement",
        published="true",
        acknowledged_date="2099-06-06",
    )
    data.write_bytes(TEXT, "Mulțumim pentru rezultate. Vom analiza metoda.\n".encode())
    return data, build


def reply_rules(data: DataDir) -> set[tuple[str, str]]:
    """(rule, severity) of every issue in ``replies/`` or of a §11 rule."""
    return {
        (i.rule, i.severity.value)
        for i in data.issues()
        if int(i.rule.split("-")[1]) >= 110 or "/replies/" in i.path
    }


# --- the comparison ------------------------------------------------------------------------------


def test_a_changed_grade_is_reported_as_material(tmp_path: Path) -> None:
    before = findings.build_snapshots(fake_build(tmp_path / "a"))[HOUSE]
    after = findings.build_snapshots(fake_build(tmp_path / "b", grade="B", score="71.0"))[HOUSE]
    changes = compare(HOUSE, before, after)
    assert [(c.kind, c.old, c.new, c.material) for c in changes] == [
        ("grade", "C", "B", True),
        ("score", "66.25", "71.0", False),
    ]
    assert changes[0].describe() == "MATERIAL grade: C -> B"


@pytest.mark.parametrize(
    ("kind", "old", "new", "material"),
    [
        ("certainty", "medium", "high", True),
        ("grade", "C", None, True),
        ("grade_status", "no_grade_yet", "graded", True),
        ("score", "66.25", "64.1", False),
        ("election", None, "polls_only", True),
        ("election", "polls_only", "final_poll", True),
        ("verdict", "insufficient_data", None, False),
        ("verdict", None, "close", True),
        ("verdict", "close", "constant_above", True),
        ("flag_convergence", "false", "insufficient_data", False),
        ("flag_herding", "false", "true", True),
        ("pooled_bias", "zero", "few_units", False),
        ("pooled_bias", "zero", "above", True),
        ("pooled_bias", "below", "above", True),
    ],
)
def test_material_changes_follow_the_procedure(
    kind: str, old: str | None, new: str | None, material: bool
) -> None:
    """RIGHT_OF_REPLY.md §8: the categories that need a new notice."""
    assert is_material(kind, old, new) is material


def test_snapshot_reads_every_finding_of_the_card(tmp_path: Path) -> None:
    snapshot = findings.build_snapshots(fake_build(tmp_path, bias=("0.4", "2.0")))[HOUSE]
    assert Finding("grade", "", "C") in snapshot
    assert Finding("provisional", "", "true") in snapshot
    assert Finding("election", "pres-2099-r1", "final_poll") in snapshot
    assert Finding("verdict", "parl-2099-cd/pa", "constant_above") in snapshot
    assert Finding("flag_herding", "parl-2099-cd/pa", "false") in snapshot
    assert Finding("pooled_bias", "pa", "above") in snapshot
    no_grade = findings.build_snapshots(fake_build(tmp_path / "n", grade="", score=""))[HOUSE]
    assert not {f.kind for f in no_grade} & {"grade", "score"}


def test_missing_build_table_names_the_file(tmp_path: Path) -> None:
    build = fake_build(tmp_path)
    (build / "herding/ratios.csv").unlink()
    with pytest.raises(findings.MissingBuildFile, match=r"herding/ratios\.csv"):
        findings.build_snapshots(build)


def test_real_build_snapshots_every_named_house(real_pipeline: RealPipeline) -> None:
    snapshots = findings.build_snapshots(real_pipeline.build_dir)
    assert set(snapshots) == {"atlasintel", "curs", "sociopol", "verifield"}
    kinds = {f.kind for f in snapshots["verifield"]}
    assert (
        "grade" not in kinds
        and Finding("grade_status", "", "no_grade_yet") in snapshots["verifield"]
    )
    for house, snapshot in snapshots.items():
        assert compare(house, snapshot, snapshot) == []


# --- reply-check and reply-notice ----------------------------------------------------------------


def test_reply_check_exits_1_on_a_grade_change(
    notified: tuple[DataDir, Path], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data, _ = notified
    changed = fake_build(tmp_path / "changed", grade="B")
    argv = ["reply-check", "--build-dir", str(changed), "--data-dir", str(data.root)]
    assert main([*argv, "--date", "2099-07-01"]) == 1
    out = capsys.readouterr().out
    assert "MATERIAL grade: C -> B" in out and "1 house(s) failing" in out


def test_publication_waits_for_the_deadline(notified: tuple[DataDir, Path]) -> None:
    data, build = notified
    on_deadline = command.check(build, data.root, SENT + dt.timedelta(days=14), publication=True)
    assert on_deadline[0].problems == [f"the period of {NOTICE} is open until 2099-06-15"]
    after = command.check(build, data.root, SENT + dt.timedelta(days=15), publication=True)
    assert after[0].problems == [] and after[0].changes == []


def test_publication_needs_a_notice(fixture_copy: DataDirFactory, tmp_path: Path) -> None:
    data = fixture_copy("example")
    build = fake_build(tmp_path)
    assert command.check(build, data.root, SENT)[0].problems == []
    assert command.check(build, data.root, SENT, publication=True)[0].problems


def test_update_notice_names_what_changed(notified: tuple[DataDir, Path], tmp_path: Path) -> None:
    data, _ = notified
    changed = fake_build(tmp_path / "changed", grade="B", verdict="close")
    later = dt.date(2099, 7, 1)
    with pytest.raises(command.ReplyError, match="use --kind update"):
        record_notice(data.root, changed, later, kind="initial")
    record_notice(data.root, changed, later)
    rows = {r["notice_id"]: r for r in csv.DictReader(data.path(NOTICES).open(encoding="utf-8"))}
    assert rows[f"{HOUSE}-20990701"]["notice_kind"] == "update"
    letter = command.render(
        "notification",
        f"{HOUSE}-20990701",
        data_dir=data.root,
        build_dir=changed,
        preview_url=PREVIEW,
        brand="Sondaje la Control",
        letters=reviewed_letters(),
    )
    assert "1 iun. 2099" in letter.body
    assert "nota provizorie (litera, certitudinea sau existența ei) și verdictele" in letter.body
    assert (
        command.check(changed, data.root, dt.date(2099, 7, 20), publication=True)[0].problems == []
    )
    with pytest.raises(command.ReplyError, match="no material change"):
        record_notice(data.root, changed, dt.date(2099, 8, 1))


def test_recording_needs_reviewed_letters_and_a_clean_build(
    fixture_copy: DataDirFactory, tmp_path: Path
) -> None:
    data = fixture_copy("example")
    build = fake_build(tmp_path)
    kwargs = {
        "build_dir": build,
        "data_dir": data.root,
        "preview_url": PREVIEW,
        "brand": "Sondaje la Control",
        "notice_date": SENT,
    }
    unreviewed = reviewed_letters()
    unreviewed.strings["review"]["status"] = "pending"
    prepared = command.prepare(**kwargs, version=VERSION, letters=unreviewed)
    with pytest.raises(command.ReplyError, match="T-054 stage 1"):
        command.record_notices(prepared, data.root, unreviewed)
    changed = reviewed_letters()
    changed.strings["reminder"]["subject"] += "!"
    with pytest.raises(command.ReplyError, match="changed after the review"):
        command.record_notices(prepared, data.root, changed)
    dirty = command.prepare(**kwargs, version=f"{VERSION}-dirty", letters=reviewed_letters())
    with pytest.raises(command.ReplyError, match="clean, committed build"):
        command.record_notices(dirty, data.root, reviewed_letters())
    assert not data.path(NOTICES).exists()


def test_data_version_follows_adr_0019() -> None:
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}\.[0-9a-f]{7}(-dirty)?", data_version(REPO_ROOT))


def test_recording_a_notice_does_not_move_the_data_date(tmp_path: Path) -> None:
    """``data_date`` leaves out ``data/replies/`` (RIGHT_OF_REPLY.md §7) and the public changelog
    ``data/changelog/`` (DATA_MODEL.md §12, T-057)."""

    def git(*args: str, date: str | None = None) -> None:
        env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date} if date else None
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, env=env)

    git("init", "-q")
    for name, value in (("user.email", "t@example.org"), ("user.name", "t")):
        git("config", name, value)
    for path, date in (
        ("data/polls.csv", "2099-05-01T12:00:00"),
        ("data/replies/r.csv", None),
        ("data/changelog/changelog.csv", "2099-06-03T12:00:00"),
    ):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("x\n", encoding="utf-8")
        git("add", path)
        git("commit", "-q", "-m", path, date=date or "2099-06-02T12:00:00")
    version = data_version(tmp_path)
    assert version.startswith("2099-05-01.") and not version.endswith("-dirty")


# --- validation (DATA_MODEL.md §11.5) ------------------------------------------------------------


def test_recorded_notice_validates(notified: tuple[DataDir, Path]) -> None:
    data, _ = notified
    assert reply_rules(data) == set()
    header, rows = data.read(SNAPSHOTS)
    assert header == list(NOTIFIED_FINDINGS.header)
    assert {r[2] for r in rows} >= {"grade", "certainty", "verdict", "pooled_bias"}


def _set(rel: str, **changes: str):
    return lambda d: d.update(rel, 2, **changes)


LONG_TEXT = ("cuvânt " * (replies.MAX_STATEMENT_WORDS + 1)).strip() + "\n"


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (
            _set(NOTICES, notice_id="exemplar-20990602"),
            {("R-110", "error"), ("R-115", "error"), ("R-117", "error")},
        ),
        (_set(NOTICES, deadline="2099-06-10"), {("R-111", "error")}),
        (
            _set(NOTICES, deadline="2099-06-18", notes=""),
            {("R-111", "warning"), ("R-13", "warning")},
        ),
        (_set(NOTICES, reply_date=""), {("R-112", "error")}),
        (
            _set(NOTICES, status="open"),
            {("R-112", "error"), ("R-117", "error"), ("R-119", "warning")},
        ),
        (
            _set(NOTICES, status="no_reply", reply_date="", reply_types="", published=""),
            {("R-112", "error"), ("R-117", "error")},
        ),
        (_set(NOTICES, reminder_date="2099-06-20"), {("R-113", "error")}),
        (_set(NOTICES, acknowledged_date="2099-06-04"), {("R-113", "error")}),
        (_set(NOTICES, data_version=f"{VERSION}-dirty"), {("R-114", "error")}),
        (lambda d: d.delete(SNAPSHOTS, *range(2, 40)), {("R-115", "error")}),
        (_set(SNAPSHOTS, notice_id="exemplar-20990608"), {("R-115", "error")}),
        (_set(SNAPSHOTS, key="x"), {("R-116", "error")}),
        (lambda d: d.remove(TEXT), {("R-117", "error")}),
        (lambda d: d.write_bytes(TEXT, LONG_TEXT.encode()), {("R-117", "error")}),
        (lambda d: d.write_bytes(TEXT, b"Text\r\n"), {("R-117", "error")}),
        (
            lambda d: d.write_bytes(ANSWER, "Răspunsul nostru: sondajul nu este fals.\n".encode()),
            {("R-118", "error"), ("R-118", "warning")},
        ),
    ],
)
def test_reply_rules_fail_on_one_mutation(notified: tuple[DataDir, Path], mutate, expected) -> None:
    data, _ = notified
    mutate(data)
    assert reply_rules(data) == expected


def test_record_schema_matches_data_model() -> None:
    for table in REPLY_TABLES:
        rows = documented_columns(table)
        assert [row[0].strip("`") for row in rows] == list(table.header), table.name
        for row, column in zip(rows, table.columns, strict=True):
            assert (row[1], row[2]) == (column.type.value, column.required.value), column.name
            if column.values:
                assert documented_values(row[3]) == set(column.values), column.name
            assert ("FK →" in row[3]) == (column.references is not None), column.name
    block = re.search(r"```text\n(.*?)```", section("11.1"), flags=re.S)
    assert block
    expected = [(f"replies/{t.filename}", ",".join(t.header)) for t in REPLY_TABLES]
    assert block.group(1).split() == [token for pair in expected for token in pair]


def test_committed_record_holds_only_headers() -> None:
    """Until the owner sends the notices, the real record is empty."""
    for table in REPLY_TABLES:
        content = (REPO_ROOT / "data" / "replies" / table.filename).read_text(encoding="utf-8")
        assert content == ",".join(table.header) + "\n"


# --- the letters ---------------------------------------------------------------------------------


def test_letters_use_neutral_language_and_comma_below() -> None:
    text = resources.files("sondaje.replies").joinpath("letters_ro.toml").read_text("utf-8")
    strings = strings_of(tomllib.loads(text))
    hits = wording.load().scan("\n".join(strings), placeholders=True)
    assert not hits, wording.describe(hits)


def test_letters_are_marked_for_the_t054_review() -> None:
    """A passed review holds only for the texts it reviewed (``reviewed_digest``)."""
    letters = Letters.load()
    review = letters.strings["review"]
    assert review["status"] in ("pending", "passed")
    assert "T-054 stage 1" in resources.files("sondaje.replies").joinpath(
        "letters_ro.toml"
    ).read_text("utf-8")
    if review["status"] == "passed":
        assert letters.reviewed, "a letter text changed after T-054 stage 1: review it again"
        assert re.fullmatch(r"[0-9a-f]{7,40}", review["reviewed_commit"])


def test_every_letter_renders_without_a_missing_placeholder() -> None:
    letters = Letters.load()
    notice = Notice(
        pollster_id=HOUSE,
        pollster="Exemplar",
        kind="initial",
        data_version=VERSION,
        notice_date=SENT,
        deadline=replies.default_deadline(SENT),
        preview_url=PREVIEW,
        brand="Sondaje la Control",
    )
    graded = [Finding("grade", "", "C"), Finding("grade_status", "", "graded")]
    graded += [Finding("provisional", "", "true"), Finding("certainty", "", "medium")]
    first = letters.notification(notice, graded, 3)
    assert "Notă provizorie C, certitudine medie." in first.body
    assert "15 iun. 2099" in first.body and "300 de cuvinte" in first.body
    assert "/tree/abcdef1/data/polls/exemplar" in first.body
    assert "/blob/abcdef1/docs/METHODOLOGY.md" in first.body
    assert "Exemplar nu are deocamdată o notă" in letters.notification(notice, [], 3).body
    update = Notice(**{**notice.__dict__, "kind": "update", "previous_notice_date": SENT})
    assert "alegerile analizate" in letters.notification(update, graded, 3, ["elections"]).body
    assert "15 iun. 2099" in letters.reminder(notice).subject
    every_type = ["data_correction", "methodological_objection", "statement"]
    ack = letters.acknowledgement(notice, dt.date(2099, 6, 5), every_type, statement_words=400)
    assert "15 iun. 2099" in ack.body and "400 de cuvinte" in ack.body
    with pytest.raises(ValueError, match="no_comment"):
        letters.acknowledgement(notice, dt.date(2099, 6, 5), [*every_type, "no_comment"])
    late = letters.acknowledgement(notice, dt.date(2099, 6, 20), ["statement"], 20)
    assert "după 15 iun. 2099" in late.body
    assert "în cel mult 7 zile de la primire" in late.body
    assert "în cel mult 7 zile de la primire" in first.body
    assert "3 zile lucrătoare" in first.body and "3 zile lucrătoare" in late.body
    assert "primită până la 15 iun. 2099 inclusiv" in first.body
    for letter in (first, ack, late):
        assert "{" not in letter.text()


def test_reply_code_holds_no_romanian_text() -> None:
    """Copy-guidelines §1: Romanian only in the letters and locale files."""
    diacritics = re.compile("[ăâîșțĂÂÎȘȚ]")
    folder = Path(replies.__file__).parent
    for path in folder.glob("*.py"):
        assert not diacritics.search(path.read_text(encoding="utf-8")), path.name

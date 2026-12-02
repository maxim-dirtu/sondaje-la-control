"""The pre-launch wording scan (T-054 point a; ``sondaje wording-scan``)."""

import datetime as dt
from pathlib import Path

import pytest

from conftest import REPO_ROOT, RealPipeline
from sondaje.cli import main
from sondaje.wording_scan import Checker, LetterSettings, Text, letter_texts

SENT = dt.date(2026, 12, 3)


@pytest.mark.parametrize(
    ("text", "check"),
    [
        ("Pe scurt: Notă C, certitudine medie.", "grade"),
        ("Pe scurt: Notă provizorie C.", "grade"),
        ("A pus PSD mai sus cu +2,5 p.p. decât rezultatul.", "uncertainty"),
        ("Scrieți-ne la contact@example.ro.", "contact"),
        ("Sunați la 0722 123 456.", "contact"),
        ("Pagina {pollster}", "unfilled"),
        ("Nota: None", "unfilled"),
        ("Declarația depășește limita de 300 de.", "linker"),
        ("Sondajele au fost manipulate.", "excluded"),
    ],
)
def test_scan_reports_each_problem(text: str, check: str) -> None:
    assert [issue.check for issue in Checker().check(Text("t", text))] == [check]


def test_scan_accepts_labelled_text() -> None:
    clean = (
        "Pe scurt: Notă provizorie C, certitudine medie.\n"
        "Abaterea: +2,5 p.p. (interval de 90%: +1,2 … +4,8 p.p.).\n"
        "Limita este de 300 de cuvinte; un singur sondaj, 21 de sondaje.\n"
    )
    assert Checker().check(Text("t", clean)) == []


def test_real_letters_pass_the_scan(real_pipeline: RealPipeline, tmp_path: Path) -> None:
    """Every letter variant, filled in for every house of the real build, passes the scan."""
    settings = LetterSettings(
        real_pipeline.build_dir, REPO_ROOT / "data", SENT, "2026-12-02.abc1234"
    )
    texts = list(letter_texts(settings))
    houses = {t.source.split("/")[0] for t in texts if not t.placeholders}
    assert houses == {"atlasintel", "curs", "sociopol", "verifield"}
    assert len([t for t in texts if not t.placeholders]) == 7 * len(houses)
    issues = Checker().run(texts)
    assert not issues, "\n".join(str(i) for i in issues)
    args = ["wording-scan", "--build-dir", str(real_pipeline.build_dir), "--date", str(SENT)]
    args += ["--data-dir", str(REPO_ROOT / "data")]
    args += ["--data-version", "2026-12-02.abc1234", "--out", str(tmp_path)]
    assert main(args) == 0
    assert (tmp_path / "curs" / "acknowledgement-late-long.txt").is_file()

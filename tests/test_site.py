"""Tests for the prototype dashboard (sondaje.site, T-030).

The site computes no metric, so the tests check that it shows the pipeline values unchanged,
that the source links come from the provenance files, the display rules of the 12 fixes of
the task, and the neutral wording. Unit tests use small hand-built tables; the integration
tests run the pipeline and the site on the real data once per session.
"""

import datetime as dt
import re
from pathlib import Path

import pandas as pd
import pytest

from sondaje.cli import main
from sondaje.report import BANNED_WORDS
from sondaje.site import routes
from sondaje.site.build import build_site
from sondaje.site.data import load_site_data, run_pipeline
from sondaje.site.fmt import Locale
from sondaje.site.pages import EQUAL_WEIGHT_SHOW_PP, SiteBuilder
from sondaje.site.sources import ROLE_INVENTORY, ROLE_NOTES, ROLE_PRIMARY, SourceIndex

REPO_ROOT = Path(__file__).resolve().parents[1]
SITE_SRC = REPO_ROOT / "src" / "sondaje" / "site"
BANNED_RO = ("manipul", "măslu", "trucat", "fals", "favoriz", "minte ")

# --- routes ---------------------------------------------------------------------------------


def test_routes_follow_the_t032_scheme() -> None:
    """docs/ux/sharing.md §6 (T-032): registry IDs and the closed vocabularies only."""
    assert routes.pollster("curs") == "/pollsters/curs/"
    assert routes.election("pres-2025-r2") == "/elections/pres-2025-r2/"
    assert routes.heatmap() == "/house-effects/final/"
    assert routes.heatmap("campaign") == "/house-effects/campaign/"
    assert routes.heatmap("final", "parl-2024-cd") == "/house-effects/final/parl-2024-cd/"
    assert routes.finding("sociopol", "victor-ponta", "pres-2025-r1", "campaign") == (
        "/findings/sociopol/victor-ponta/pres-2025-r1/campaign/"
    )
    assert routes.finding("curs", "_others", "parl-2024-cd", "final") == (
        "/findings/curs/_others/parl-2024-cd/final/"
    )
    assert routes.methodology("M-2.5") == "/methodology/#m-2-5"
    assert routes.source_document("curs-doc-001") == "/sources/#doc-curs-doc-001"
    assert str(routes.output_path("/pollsters/curs/")) == "pollsters/curs/index.html"
    assert str(routes.output_path("/")) == "index.html"


def test_routes_reject_unknown_measures_and_non_slugs() -> None:
    with pytest.raises(ValueError, match="measure"):
        routes.heatmap("everything")
    with pytest.raises(ValueError, match="pollster_id"):
        routes.pollster("CURS")
    with pytest.raises(ValueError, match="scope"):
        routes.finding("curs", "psd", "All", "final")
    with pytest.raises(ValueError, match="start and end"):
        routes.output_path("pollsters/curs")


# --- formatting -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def ro() -> Locale:
    return Locale.load("ro")


def test_numbers_use_the_romanian_conventions(ro: Locale) -> None:
    assert ro.number(3.14159, 2) == "3,14"
    assert ro.number(1234.5, 1) == "1.234,5"
    assert ro.signed(3.1) == "+3,1"
    assert ro.signed(-2.94) == "\u22122,9"
    assert ro.signed(-0.01) == "0,0"
    assert ro.signed(0.0) == "0,0"
    assert ro.pct(0.214) == "21,4%"
    assert ro.number(float("nan")) == ro("common.na")
    assert ro.interval(-1.2, 4.8) == "\u22121,2 … +4,8"


def test_counts_and_dates(ro: Locale) -> None:
    assert ro.count(1, "common.days_one", "common.days_many") == "1 zi"
    assert ro.count(3, "common.days_one", "common.days_many") == "3 zile"
    assert ro.count(28, "common.days_one", "common.days_many") == "28 de zile"
    assert ro.count(120, "common.days_one", "common.days_many") == "120 de zile"
    assert ro.count(105, "common.days_one", "common.days_many") == "105 zile"
    assert ro.date("2024-11-28") == "28 nov. 2024"


def test_missing_locale_key_fails(ro: Locale) -> None:
    with pytest.raises(KeyError, match="missing locale key"):
        ro("leaderboard.no_such_key")


def test_ui_copy_lives_in_the_locale_file_only() -> None:
    """Romanian text (with diacritics) appears only in locale/*.toml, never in code."""
    diacritics = re.compile("[ăâîșțĂÂÎȘȚ]")
    for path in [*SITE_SRC.glob("*.py"), *SITE_SRC.glob("templates/*.j2")]:
        assert not diacritics.search(path.read_text(encoding="utf-8")), path.name


def test_locale_uses_neutral_language(ro: Locale) -> None:
    text = (SITE_SRC / "locale" / "ro.toml").read_text(encoding="utf-8")
    copy = "\n".join(line for line in text.splitlines() if not line.startswith("#")).lower()
    for word in (*BANNED_WORDS, *BANNED_RO):
        assert word not in copy, word


# --- source links ---------------------------------------------------------------------------


def _manifest(*doc_ids: str) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "document_id": d,
                "title": f"Title {d}",
                "published_date": "2099-05-01",
                "format": "html",
                "archive_url": "" if d.endswith("3") else f"https://web.archive.org/{d}",
                "sha256": "ab" * 32,
                "raw_path": "",
                "source_url": f"https://example.org/{d}",
                "source_type": "media",
                "retrieved_at": "2099-06-01",
                "notes": "",
                "pollster_id": "exemplar",
            }
            for d in doc_ids
        ]
    )


@pytest.fixture
def index() -> SourceIndex:
    polls = pd.DataFrame(
        [
            {
                "poll_id": "exemplar-p1",
                "pollster_id": "exemplar",
                "document_id": "exemplar-doc-001",
                "source_type": "media",
                "verified": "false",
                "notes": "Dates from the article (exemplar-doc-003); other-doc-009 is ignored.",
            },
            {
                "poll_id": "exemplar-p2",
                "pollster_id": "exemplar",
                "document_id": "exemplar-doc-002",
                "source_type": "pollster",
                "verified": "true",
                "notes": "",
            },
        ]
    )
    inventory = pd.DataFrame(
        [
            {
                "document_id": "exemplar-doc-001",
                "poll_id": "exemplar-p1",
                "election_id": "e",
                "status": "verified",
                "exclusion_reason": "",
            },
            {
                "document_id": "exemplar-doc-004",
                "poll_id": "exemplar-p1",
                "election_id": "e",
                "status": "excluded",
                "exclusion_reason": "duplicate",
            },
            {
                "document_id": "exemplar-doc-002",
                "poll_id": "exemplar-p2",
                "election_id": "e",
                "status": "verified",
                "exclusion_reason": "",
            },
        ]
    )
    results = pd.DataFrame(
        [
            {"election_id": "e", "source_url": "https://official.example/results.json"},
            {"election_id": "e", "source_url": "https://official.example/results.json"},
        ]
    )
    election_manifest = pd.DataFrame(
        [
            {
                "document_id": "e-doc-001",
                "source_url": "https://official.example/results.json",
                "archive_url": "",
                "sha256": "cd" * 32,
                "election_id": "e",
            },
            {
                "document_id": "e-doc-002",
                "source_url": "https://official.example/pv.pdf",
                "archive_url": "",
                "sha256": "ef" * 32,
                "election_id": "e",
            },
        ]
    )
    manifest = _manifest(
        "exemplar-doc-001",
        "exemplar-doc-002",
        "exemplar-doc-003",
        "exemplar-doc-004",
        "exemplar-doc-005",
    )
    return SourceIndex(polls, manifest, inventory, results, election_manifest)


def test_poll_sources_list_every_document_primary_first(index: SourceIndex) -> None:
    sources = index.poll("exemplar-p1")
    assert not sources.verified
    assert [(d.document_id, d.role) for d in sources.documents] == [
        ("exemplar-doc-001", ROLE_PRIMARY),
        ("exemplar-doc-004", ROLE_INVENTORY),
        ("exemplar-doc-003", ROLE_NOTES),
    ]
    first = sources.documents[0]
    assert first.source_url == "https://example.org/exemplar-doc-001"
    assert first.archive_url == "https://web.archive.org/exemplar-doc-001"
    assert sources.documents[2].archive_url == ""
    assert index.poll("exemplar-p2").verified


def test_unknown_poll_has_no_sources(index: SourceIndex) -> None:
    assert not index.has_poll("nope")
    with pytest.raises(KeyError):
        index.poll("nope")


def test_result_sources_mark_the_results_document(index: SourceIndex) -> None:
    sources = index.result("e")
    assert sources.source_urls == ("https://official.example/results.json",)
    assert [(d.document_id, d.role) for d in sources.documents] == [
        ("e-doc-001", "results"),
        ("e-doc-002", "cross_check"),
    ]


def test_sources_page_lists_every_document_with_its_polls(index: SourceIndex) -> None:
    entries = {e.document.document_id: e for e in index.documents()}
    assert set(entries) >= {f"exemplar-doc-00{i}" for i in range(1, 6)} | {"e-doc-001"}
    assert entries["exemplar-doc-001"].polls == ("exemplar-p1",)
    assert entries["exemplar-doc-003"].polls == ("exemplar-p1",)
    assert entries["exemplar-doc-005"].polls == ()
    assert [s.status for s in entries["exemplar-doc-004"].inventory] == ["excluded"]
    assert entries["e-doc-001"].owner_kind == "election"


# --- the real data --------------------------------------------------------------------------


@pytest.fixture(scope="session")
def built(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    """Run the pipeline and the site once on the real data: (build dir, site dir)."""
    root = tmp_path_factory.mktemp("site")
    build_dir, site_dir = root / "build", root / "build" / "site"
    run_pipeline(REPO_ROOT / "data", build_dir)
    build_site(
        build_dir,
        REPO_ROOT / "data",
        site_dir,
        design_dir=REPO_ROOT / "docs" / "ux" / "mockups",
        generated=dt.date(2026, 11, 29),
    )
    return build_dir, site_dir


@pytest.fixture(scope="session")
def site_data(built: tuple[Path, Path]):
    return load_site_data(built[0], REPO_ROOT / "data")


def _page(site_dir: Path, route: str) -> str:
    return (site_dir / Path(*routes.output_path(route).parts)).read_text(encoding="utf-8")


def test_every_route_is_written(built: tuple[Path, Path], site_data) -> None:
    _, site_dir = built
    for route in (routes.HOME, routes.POLLSTERS, routes.METHODOLOGY, routes.SOURCES):
        assert _page(site_dir, route)
    assert "/house-effects/final/" in _page(site_dir, routes.HOUSE_EFFECTS)
    for pid in site_data.pollster_ids:
        assert _page(site_dir, routes.pollster(pid))
    for eid in site_data.election_ids:
        assert _page(site_dir, routes.election(eid))
        for measure in routes.MEASURES:
            assert _page(site_dir, routes.heatmap(measure))
            assert _page(site_dir, routes.heatmap(measure, eid))
    for table, measure in (
        (site_data.campaign_effects, "campaign"),
        (site_data.house_effects, "final"),
    ):
        for _, row in table.iterrows():
            route = routes.finding(
                row["pollster_id"], row["entity_id"], row["election_id"], measure
            )
            assert _page(site_dir, route)
    for name in ("tokens.css", "components.css", "site.css"):
        assert (site_dir / "assets" / name).exists()


def test_every_internal_link_resolves(built: tuple[Path, Path]) -> None:
    _, site_dir = built
    for path in site_dir.rglob("index.html"):
        for href in re.findall(r'href="(/[^"#]*)', path.read_text(encoding="utf-8")):
            if href.startswith("/assets/"):
                assert (site_dir / href.lstrip("/")).exists(), (path, href)
            else:
                assert (site_dir / href.lstrip("/") / "index.html").exists(), (path, href)


def test_leaderboard_shows_the_pipeline_values_per_election(built, site_data) -> None:
    _, site_dir = built
    html = _page(site_dir, routes.POLLSTERS)
    ro = Locale.load()
    for _, row in site_data.rankings.iterrows():
        if row["election_id"] == "all":
            continue
        assert ro.number(row["mae_common"], 2) in html
        assert ro.signed(row["ra"], 2) in html
    # Fix 11: no ranking across elections (a one-election mean equals its election's value).
    across = site_data.rankings[
        (site_data.rankings["election_id"] == "all") & (site_data.rankings["n_elections"] > 1)
    ]
    assert not across.empty
    for _, row in across.iterrows():
        assert ro.number(row["mae_common"], 2) not in html


def test_pages_use_neutral_language_and_no_fiction_banner(built) -> None:
    _, site_dir = built
    ro = Locale.load()
    for path in site_dir.rglob("index.html"):
        text = path.read_text(encoding="utf-8")
        lowered = re.sub(r"<[^>]+>", " ", text).lower()
        for word in (*BANNED_WORDS, *BANNED_RO):
            assert word not in lowered, (path, word)
        assert ro("site.fiction_banner") not in text, path


def test_fixture_builds_carry_the_fiction_banner(built, site_data) -> None:
    builder = SiteBuilder(site_data, Locale.load(), fixtures=True)
    assert builder.home().context["fixtures"] is True


def test_every_poll_value_has_a_source_popover(built, site_data) -> None:
    _, site_dir = built
    for path in site_dir.rglob("index.html"):
        text = path.read_text(encoding="utf-8")
        targets = set(re.findall(r'popovertarget="(pop-[^"]+)"', text))
        for target in targets:
            assert f'id="{target}" popover' in text, (path, target)


def test_poll_popover_lists_the_archived_documents(built) -> None:
    _, site_dir = built
    html = _page(site_dir, routes.pollster("sociopol"))
    # The broadcast graphic and the article that gives its fieldwork dates (two documents).
    popover = html.split('id="pop-sociopol-parl-2024-cd-20241122" popover', 1)[1].split("</div>")[0]
    assert "sociopol-doc-004" in popover
    assert "sociopol-doc-003" in popover
    assert "web.archive.org" in popover
    assert Locale.load()("verification.reduced_long") in popover


def test_post_vote_poll_is_shown_with_a_notice(built, site_data) -> None:
    _, site_dir = built
    after = site_data.polls[site_data.polls["published_after_vote"]]
    assert not after.empty
    ro = Locale.load()
    for _, poll in after.iterrows():
        html = _page(site_dir, routes.pollster(poll["pollster_id"]))
        row = html.split(f'id="poll-{poll["poll_id"]}"', 1)[1].split("</tr>")[0]
        assert ro("after_vote.tag") in row


def test_grades_follow_m52(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    for pid in site_data.pollster_ids:
        html = _page(site_dir, routes.pollster(pid))
        n = site_data.elections_with_final_poll(pid) or 0
        if n < 3:
            assert ro("states.no_grade") in html, pid
        else:
            assert ro("states.grade_pending") in html, pid


def test_campaign_house_card_says_which_elections_count(built) -> None:
    _, site_dir = built
    html = _page(site_dir, routes.pollster("verifield"))
    ro = Locale.load()
    assert ro("pollster.which_campaign_only", window="28 de zile") in html


def test_equal_weight_value_shown_only_beyond_the_threshold(built, site_data) -> None:
    builder = SiteBuilder(site_data, Locale.load())
    base = site_data.house_effects.merge(
        site_data.house_effects_equal[["election_id", "pollster_id", "entity_id", "he"]],
        on=["election_id", "pollster_id", "entity_id"],
        suffixes=("", "_equal"),
    )
    shown = 0
    for _, row in base.iterrows():
        note, _ = builder.equal_weight_note(
            row["election_id"], row["pollster_id"], row["entity_id"], row["he"]
        )
        beyond = abs(row["he_equal"] - row["he"]) > EQUAL_WEIGHT_SHOW_PP
        assert bool(note) == beyond
        shown += beyond
    assert shown > 0


def test_cli_builds_the_site(tmp_path: Path, built, capsys: pytest.CaptureFixture) -> None:
    build_dir, _ = built
    out = tmp_path / "site"
    argv = [
        "site",
        "--skip-pipeline",
        "--data-dir",
        str(REPO_ROOT / "data"),
        "--build-dir",
        str(build_dir),
        "--output",
        str(out),
        "--design-dir",
        str(REPO_ROOT / "docs" / "ux" / "mockups"),
    ]
    assert main(argv) == 0
    assert "pages" in capsys.readouterr().out
    assert (out / "index.html").exists()


def test_cli_reports_a_missing_build(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    argv = [
        "site",
        "--skip-pipeline",
        "--build-dir",
        str(tmp_path / "none"),
        "--data-dir",
        str(REPO_ROOT / "data"),
        "--output",
        str(tmp_path / "out"),
    ]
    assert main(argv) == 1
    assert "missing pipeline output" in capsys.readouterr().err

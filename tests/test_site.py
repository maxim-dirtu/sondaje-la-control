"""Tests for the prototype dashboard (sondaje.site, T-030).

The site computes no metric, so the tests check that it shows the pipeline values unchanged,
that the source links come from the provenance files, the display rules of the 12 fixes of
the task, and the neutral wording. Unit tests use small hand-built tables; the integration
tests run the pipeline and the site on the real data once per session.
"""

import dataclasses
import datetime as dt
import re
import shutil
import tomllib
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
import pytest
from markupsafe import escape

from conftest import RealPipeline, real_scope
from sondaje import wording
from sondaje.cli import main
from sondaje.site import routes
from sondaje.site.build import build_site, environment
from sondaje.site.data import PIPELINE, PipelineError, load_site_data
from sondaje.site.fmt import Locale
from sondaje.site.pages import EQUAL_WEIGHT_SHOW_PP, SiteBuilder
from sondaje.site.result_first import SOFT_VERDICT_PP, side
from sondaje.site.sources import ROLE_INVENTORY, ROLE_NOTES, ROLE_PRIMARY, SourceIndex

REPO_ROOT = Path(__file__).resolve().parents[1]
SITE_SRC = REPO_ROOT / "src" / "sondaje" / "site"
EXCLUDED = wording.load()
"""ADR-0003, T-051: the one excluded-words file (src/sondaje/excluded_words.toml). A grade or a
flag names what a number measures or a pattern in the polls, never a judgement of the house."""

# --- routes ---------------------------------------------------------------------------------


def test_routes_follow_the_t032_scheme_with_romanian_keywords() -> None:
    """docs/ux/sharing.md §6 with the ADR-0015 keywords: registry IDs and closed vocabularies."""
    assert routes.pollster("curs") == "/institute/curs/"
    assert routes.election("pres-2025-r2") == "/alegeri/pres-2025-r2/"
    assert routes.heatmap() == "/efecte-de-casa/campanie/"
    assert routes.heatmap("final") == "/efecte-de-casa/finale/"
    assert routes.heatmap("final", "parl-2024-cd") == "/efecte-de-casa/finale/parl-2024-cd/"
    assert routes.heatmap("campaign", "parl-2024-cd") == "/efecte-de-casa/campanie/parl-2024-cd/"
    assert routes.finding("sociopol", "victor-ponta", "pres-2025-r1", "campaign") == (
        "/constatari/sociopol/victor-ponta/pres-2025-r1/campanie/"
    )
    assert routes.finding("curs", "_others", "parl-2024-cd", "final") == (
        "/constatari/curs/altii/parl-2024-cd/finale/"
    )
    assert routes.finding("curs", "psd", routes.SCOPE_ALL, "final") == (
        "/constatari/curs/psd/toate/finale/"
    )
    assert routes.methodology("M-2.5") == "/metodologie/#m-2-5"
    assert routes.source_document("curs-doc-001") == "/surse/#doc-curs-doc-001"
    assert routes.POLLSTERS == "/institute/"
    assert routes.ELECTIONS == "/alegeri/"
    assert routes.HOUSE_EFFECTS == "/efecte-de-casa/"
    assert str(routes.output_path("/institute/curs/")) == "institute/curs/index.html"
    assert str(routes.output_path("/")) == "index.html"


def test_routes_reject_unknown_measures_and_non_slugs() -> None:
    with pytest.raises(ValueError, match="measure"):
        routes.heatmap("everything")
    with pytest.raises(ValueError, match="measure"):
        routes.heatmap("campanie")
    with pytest.raises(ValueError, match="pollster_id"):
        routes.pollster("CURS")
    with pytest.raises(ValueError, match="scope"):
        routes.finding("curs", "psd", "All", "final")
    with pytest.raises(ValueError, match="start and end"):
        routes.output_path("institute/curs")
    with pytest.raises(ValueError, match="reserved"):
        routes.finding("curs", routes.OTHERS_KEYWORD, "parl-2024-cd", "final")


def test_comparison_routes_are_canonical() -> None:
    """sharing.md §5: 2 to 4 unique IDs in ascending ASCII order, one per path segment."""
    assert routes.compare("sociopol", "curs") == "/comparatie/curs/sociopol/"
    assert routes.compare("verifield", "atlasintel", "curs", "sociopol") == (
        "/comparatie/atlasintel/curs/sociopol/verifield/"
    )
    for bad in (("curs",), ("curs", "curs"), ("a", "b", "c", "d", "e"), ("curs", "CURS")):
        with pytest.raises(ValueError):
            routes.compare(*bad)


def test_route_keywords_are_ascii_romanian() -> None:
    """ADR-0015: lowercase ASCII words separated by hyphens, none of the T-032 English words."""
    keywords = [
        routes.POLLSTERS,
        routes.ELECTIONS,
        routes.HOUSE_EFFECTS,
        routes.COMPARE,
        routes.FINDINGS,
        routes.METHODOLOGY,
        routes.SOURCES,
        routes.JOURNALISTS,
        *(f"/{k}/" for k in routes.MEASURE_KEYWORDS.values()),
        f"/{routes.SCOPE_ALL_KEYWORD}/",
    ]
    for keyword in keywords:
        assert re.fullmatch(r"/[a-z]+(-[a-z]+)*/", keyword), keyword
        assert keyword.strip("/") not in routes.ENGLISH_KEYWORDS, keyword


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
    assert ro.date("2025-03") == "mar. 2025"  # a stored month (affiliations, T-051 follow-up)
    # {n:de} in a locale string: "de" before the noun from 20 up (copy-guidelines §4).
    assert ro("site.footer", polls=45, retrieved="x").startswith("45 de sondaje")
    assert ro("site.footer", polls=17, retrieved="x").startswith("17 sondaje")
    assert ro("site.footer", polls=101, retrieved="x").startswith("101 sondaje")


def test_missing_locale_key_fails(ro: Locale) -> None:
    with pytest.raises(KeyError, match="missing locale key"):
        ro("leaderboard.no_such_key")


def test_ui_copy_lives_in_the_locale_file_only() -> None:
    """Romanian text (with diacritics) appears only in locale/*.toml, never in code."""
    diacritics = re.compile("[ăâîșțĂÂÎȘȚ]")
    for path in [*SITE_SRC.glob("*.py"), *SITE_SRC.glob("templates/*.j2")]:
        assert not diacritics.search(path.read_text(encoding="utf-8")), path.name


def _locale_strings(node: object) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        return [s for value in node.values() for s in _locale_strings(value)]
    if isinstance(node, list):
        return [s for value in node for s in _locale_strings(value)]
    return []


def test_locale_uses_neutral_language(ro: Locale) -> None:
    for path in sorted((SITE_SRC / "locale").glob("*.toml")):
        strings = _locale_strings(tomllib.loads(path.read_text(encoding="utf-8")))
        assert strings, path.name
        hits = EXCLUDED.scan("\n".join(strings), placeholders=True)
        assert not hits, (path.name, wording.describe(hits))
    # Every T-045 string (grade, components, reasons, explanation, pooled bias) is covered.
    for section in ("grade", "component", "reason", "explain", "pooled", "behaviour"):
        assert isinstance(ro.raw(section), dict) and ro.raw(section), section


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
def built(
    real_pipeline: RealPipeline,
) -> tuple[Path, Path]:
    """The pipeline's tables (shared) and the site built from them: (build dir, site dir)."""
    build_dir = real_pipeline.build_dir
    site_dir = build_dir / "site"
    with real_scope():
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
    with real_scope():
        return load_site_data(built[0], REPO_ROOT / "data")


def _page(site_dir: Path, route: str) -> str:
    return (site_dir / Path(*routes.output_path(route).parts)).read_text(encoding="utf-8")


def test_every_route_is_written(built: tuple[Path, Path], site_data) -> None:
    _, site_dir = built
    for route in (
        routes.HOME,
        routes.POLLSTERS,
        routes.ELECTIONS,
        routes.METHODOLOGY,
        routes.SOURCES,
    ):
        assert _page(site_dir, route)
    assert routes.heatmap("campaign") in _page(site_dir, routes.HOUSE_EFFECTS)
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
    for path in site_dir.rglob("*.html"):
        for href in re.findall(r'(?:href|src)="(/[^"#?]*)', path.read_text(encoding="utf-8")):
            if href.startswith("/assets/"):
                assert (site_dir / href.lstrip("/")).exists(), (path, href)
            else:
                assert (site_dir / href.lstrip("/") / "index.html").exists(), (path, href)


def test_methodology_links_reach_a_section(built: tuple[Path, Path]) -> None:
    """Every link to /metodologie/#… lands on an id of the methodology page (T-051)."""
    _, site_dir = built
    page = _page(site_dir, routes.METHODOLOGY)
    ids = set(re.findall(r'id="([^"]+)"', page))
    for path in site_dir.rglob("index.html"):
        text = path.read_text(encoding="utf-8")
        for anchor in re.findall(rf'href="{routes.METHODOLOGY}#([^"]+)"', text):
            assert anchor in ids, (path, anchor)
    ro = Locale.load()
    for key in ("summary_title", "part_result", "part_peers", "part_grade", "limits_label"):
        assert ro(f"methodology.{key}") in page, key


def _github_slug(heading: str) -> str:
    text = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return text.replace(" ", "-")


def test_methodology_spec_links_match_the_headings() -> None:
    """Each section of the methodology page links to an existing heading of METHODOLOGY.md."""
    spec = (REPO_ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    slugs = {_github_slug(h) for h in re.findall(r"^#{2,3} (.+)$", spec, flags=re.M)}
    for m_id, slug in routes.SPEC_HEADINGS.items():
        assert slug in slugs, (m_id, slug)
        assert routes.methodology_spec(m_id) == f"{routes.SPEC_URL}#{slug}"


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
        hits = EXCLUDED.scan(text, html=True)
        assert not hits, (path, wording.describe(hits))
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
    """The badge shows the stored grade (T-045), "fără notă încă" below 3 elections (M-5.2)."""
    _, site_dir = built
    ro = Locale.load()
    scores = site_data.trust_scores
    assert set(scores["pollster_id"]) == set(site_data.pollster_ids)
    for _, row in scores.iterrows():
        html = _page(site_dir, routes.pollster(row["pollster_id"]))
        head = html.split('class="card__head"', 1)[1].split("</article>", 1)[0]
        assert ro(f"states.certainty_{row['certainty']}") in head, row["pollster_id"]
        if row["grade_status"] == "graded":
            assert row["n_elections"] >= 3
            assert ro("grade.label", grade=row["grade"]) in head, row["pollster_id"]
        else:
            assert row["n_elections"] < 3
            assert ro("states.no_grade") in head, row["pollster_id"]
    verifield = scores.set_index("pollster_id").loc["verifield"]
    assert verifield["grade_status"] == "no_grade_yet"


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


# --- T-033: Romanian routes, conclusions, visual summaries ----------------------------------


def _pages(site_dir: Path) -> list[tuple[Path, str]]:
    return [(p, p.read_text(encoding="utf-8")) for p in sorted(site_dir.rglob("index.html"))]


def _is_redirect(text: str) -> bool:
    return 'http-equiv="refresh"' in text


def _render(page) -> str:
    return environment().get_template(page.template).render(**page.context)


def test_heatmap_default_is_the_campaign_view(built) -> None:
    """Owner decision 2026-11-29 (ADR-0015 point 4): the heatmap opens on the campaign view."""
    _, site_dir = built
    redirect = _page(site_dir, routes.HOUSE_EFFECTS)
    assert _is_redirect(redirect)
    assert 'url=/efecte-de-casa/campanie/"' in redirect
    assert routes.DEFAULT_MEASURE == "campaign"
    home = _page(site_dir, routes.HOME)
    assert 'href="/efecte-de-casa/campanie/"' in home


def test_no_english_keyword_in_any_generated_link(built) -> None:
    _, site_dir = built
    pattern = re.compile(r'(?:href=|url=)"?(/[^"#?\s]*)')
    for path, text in _pages(site_dir):
        relative = path.relative_to(site_dir).parts[:-1]
        assert not set(relative) & set(routes.ENGLISH_KEYWORDS), path
        for link in pattern.findall(text):
            segments = [s for s in link.split("/") if s]
            if segments[:1] == ["assets"]:
                continue
            assert not set(segments) & set(routes.ENGLISH_KEYWORDS), (path, link)


def test_every_screen_has_a_one_line_conclusion(built) -> None:
    _, site_dir = built
    conclusion = re.compile(r'<p class="finding finding--page takeaway">([^<]+)</p>')
    for path, text in _pages(site_dir):
        if _is_redirect(text):
            continue
        found = conclusion.findall(text)
        assert found and found[0].strip(), path


def test_conclusions_on_result_screens_state_their_uncertainty(built, site_data) -> None:
    _, site_dir = built
    screens = [routes.HOME, routes.POLLSTERS, routes.ELECTIONS, routes.heatmap("campaign")]
    screens += [routes.pollster(p) for p in site_data.pollster_ids]
    screens += [routes.election(e) for e in site_data.election_ids]
    screens += [routes.heatmap(m, e) for m in routes.MEASURES for e in site_data.election_ids]
    for route in screens:
        rest = _page(site_dir, route).split('class="page-head', 1)[1]
        meta = rest.split("takeaway__meta", 1)[1].split("</p>", 1)[0]
        assert "tag--certainty" in meta, route


def test_low_certainty_states_read_as_such(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    card = _page(site_dir, routes.pollster("verifield"))
    meta = card.split('class="headline"', 1)[1].split("takeaway__meta", 1)[1].split("</p>")[0]
    assert ro("takeaway.low") in meta and ro("takeaway.nograde") in meta
    few = site_data.campaign_effects[site_data.campaign_effects["status"] == "few_polls"].iloc[0]
    timeline = _page(
        site_dir,
        routes.finding(few["pollster_id"], few["entity_id"], few["election_id"], "campaign"),
    )
    assert 'tag--few">' in timeline
    assert ro("takeaway.low") in _page(site_dir, routes.HOME)


def test_home_shows_three_to_five_key_findings_from_build(built, site_data) -> None:
    _, site_dir = built
    html = _page(site_dir, routes.HOME)
    ro = Locale.load()
    cards = html.split('<article class="card kf')[1:]
    assert 3 <= len(cards) <= 5
    for card in cards:
        body = card.split("</article>", 1)[0]
        assert "kf__number" in body and "tag--certainty" in body
        assert re.search(r'class="kf__link"><a href="/', body), body[:200]
    per_election = site_data.rankings[site_data.rankings["election_id"] != "all"]
    assert ro.number(per_election["mae_common"].min(), 2) in html
    assert ro.number(per_election["mae_common"].max(), 2) in html
    # ADR-0016: result-anchored findings lead; the common miss is a primary finding.
    verdicts = site_data.verdicts
    constant = verdicts[verdicts["verdict"].isin(["constant_above", "constant_below"])]
    evaluated = verdicts[verdicts["verdict"] != "insufficient_data"]
    assert ro("home.kf_verdicts_number", k=len(constant), n=len(evaluated)) in html
    assert ro.signed(constant.loc[constant["mean_w"].abs().idxmax(), "mean_w"], 1) in html
    common = site_data.common_miss
    shared = common[common["shared_miss"].astype(str) == "True"]
    assert not shared.empty
    judged = common[common["common_verdict"] != "insufficient_data"]
    assert ro("home.kf_common_number", k=len(shared), n=len(judged)) in html
    top = shared.loc[shared["mean_final_e"].abs().idxmax()]
    assert ro.number(abs(top["mean_final_e"]), 1) in html
    assert cards[0].split("</article>", 1)[0].count(ro("home.kf_common_topic")) == 1


def test_every_pollster_card_opens_with_a_headline_number(built, site_data) -> None:
    """ADR-0016 (ADR-0010 amended): the card's lead counts verdicts against the result."""
    _, site_dir = built
    ro = Locale.load()
    for pid in site_data.pollster_ids:
        html = _page(site_dir, routes.pollster(pid))
        head = html.split('class="headline"', 1)[1].split("</article>", 1)[0]
        assert 'class="kf__number"' in head
        verdicts = site_data.verdicts[site_data.verdicts["pollster_id"] == pid]
        k = int(verdicts["verdict"].isin(["constant_above", "constant_below"]).sum())
        n = int((verdicts["verdict"] != "insufficient_data").sum())
        if n:
            assert ro("pollster.rf_number", k=k, n=n) in head, pid
        else:
            assert ro("takeaway.na") in head, pid
        # ADR-0010: no party or candidate in the first line.
        first_line = head.split("takeaway", 1)[1].split("</p>", 1)[0]
        for entity in site_data.registry.entities["short_name"]:
            if entity:
                assert f" {entity} " not in first_line, (pid, entity)


def test_every_election_page_has_an_accuracy_chart(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    for eid in site_data.election_ids:
        html = _page(site_dir, routes.election(eid))
        chart = html.split('class="chart chart--magnitude"', 1)[1].split("</svg>", 1)[0]
        for _, row in site_data.baseline_rankings(eid).iterrows():
            assert ro.number(row["mae_common"], 2) in chart, (eid, row["pollster_id"])


def test_figures_follow_a_changed_pipeline_value(built, site_data) -> None:
    """No hard-coded figures: change a build/ value and the pages change with it."""
    ro = Locale.load()
    rankings = site_data.rankings.copy()
    per_election = rankings[rankings["election_id"] != "all"]
    target = per_election["mae_common"].idxmax()
    election_id = rankings.loc[target, "election_id"]
    rankings.loc[target, "mae_common"] = 12.34
    effects = site_data.campaign_effects.copy()
    clear = effects[(effects["ci90_high"] < 0) & (effects["status"] == "ok")]
    cell = clear["che"].idxmin()
    effects.loc[cell, "che"] = -11.47
    cell_election = effects.loc[cell, "election_id"]
    changed = dataclasses.replace(site_data, rankings=rankings, campaign_effects=effects)
    before = SiteBuilder(site_data, ro)
    after = SiteBuilder(changed, ro)
    for page, value in (
        (lambda b: b.home(), "12,34"),
        (lambda b: b.election(election_id), "12,34"),
        (lambda b: b.heatmap(cell_election, "campaign"), "\u221211,5"),
    ):
        assert value not in _render(page(before))
        assert value in _render(page(after))


def test_result_first_figures_follow_a_changed_pipeline_value(built, site_data) -> None:
    """T-035: every number, colour category and verdict comes from build/campaign_accuracy."""
    ro = Locale.load()
    verdicts = site_data.verdicts.copy()
    constant = verdicts[verdicts["verdict"] == "constant_above"]
    target = constant["mean_w"].idxmax()
    pid, eid, entity = verdicts.loc[target, ["pollster_id", "election_id", "entity_id"]]
    verdicts.loc[target, "mean_w"] = 23.46
    summary = site_data.house_summary.copy()
    unit = (
        (summary["pollster_id"] == pid)
        & (summary["election_id"] == eid)
        & (summary["entity_id"] == entity)
    )
    summary.loc[unit, "mean_w"] = 23.46
    deviations = site_data.poll_deviations.copy()
    row = deviations[
        (deviations["pollster_id"] == pid)
        & (deviations["election_id"] == eid)
        & (deviations["entity_id"] == entity)
        & (deviations["status"] == "ok")
    ].index[0]
    deviations.loc[row, "e"] = -31.7
    common = site_data.common_miss.copy()
    shared = common[common["common_verdict"] == "all_below"]
    cm = shared["mean_final_e"].idxmin()
    common.loc[cm, "mean_final_e"] = -17.62
    cm_election = common.loc[cm, "election_id"]
    changed = dataclasses.replace(
        site_data,
        verdicts=verdicts,
        house_summary=summary,
        poll_deviations=deviations,
        common_miss=common,
    )
    before, after = SiteBuilder(site_data, ro), SiteBuilder(changed, ro)
    for page, value in (
        (lambda b: b.pollster(pid), "+23,5"),
        (lambda b: b.home(), "+23,5"),
        (lambda b: b.pollster(pid), "\u221231,7"),
        (lambda b: b.election(cm_election), "~17,6"),
        (lambda b: b.home(), "~17,6"),
    ):
        assert value not in _render(page(before))
        assert value in _render(page(after))
    # A changed verdict category changes the line and its colour.
    flipped = verdicts.copy()
    flipped.loc[target, "verdict"] = "constant_below"
    html = _render(SiteBuilder(dataclasses.replace(changed, verdicts=flipped), ro).pollster(pid))
    assert ro("verdict.line_constant_below", value="+23,5") in html


def test_constant_verdict_is_softer_below_the_threshold(built, site_data) -> None:
    """Owner decision 2026-11-30: |mean_w| < 3 p.p. reads "puțin mai sus / mai jos"."""
    ro = Locale.load()
    builder = SiteBuilder(site_data, ro)
    row = site_data.verdicts[site_data.verdicts["verdict"] == "constant_above"].iloc[0].copy()
    label = site_data.registry.entity_row(row["entity_id"])["short_name"]
    assert SOFT_VERDICT_PP == 3.0
    for verdict, value, soft in (
        ("constant_above", 2.96, True),
        ("constant_above", 3.0, False),
        ("constant_below", -2.96, True),
        ("constant_below", -3.04, False),
    ):
        row["verdict"], row["mean_w"] = verdict, value
        key = f"verdict.{verdict}_soft" if soft else f"verdict.{verdict}"
        expected = ro(key, party=label, value=ro.signed(value, 1))
        assert builder.verdict_text(row) == expected
        assert ("pu\u021bin" in expected) is soft


def test_grid_side_reads_the_stored_category() -> None:
    """T-036: the site reads poll_deviations.side; a row without one is never "close"."""
    assert side(None, "ok", "close") == "missing"
    assert side(float("nan"), "ok", "close") == "missing"
    assert side(0.4, "ok", None) == "unbanded"
    assert side(0.4, "ok", float("nan")) == "unbanded"
    assert side(0.4, "excluded", "close") == "excluded"
    assert side(2.0, "ok", "close") == "close"
    assert side(-9.0, "ok", "above") == "above"  # the stored category, not the sign of e
    assert side(2.01, "ok", "below") == "below"


def test_grid_colour_follows_a_changed_stored_side(built, site_data) -> None:
    """T-036: change a stored side in build/ and the pollster page changes with it."""
    ro = Locale.load()
    deviations = site_data.poll_deviations
    candidates = deviations[
        (deviations["status"] == "ok")
        & (deviations["side"] == "above")
        & ~deviations["is_others"].astype(bool)
    ]
    target = candidates.index[0]
    pid = deviations.loc[target, "pollster_id"]
    label = site_data.registry.entity_row(deviations.loc[target, "entity_id"])["short_name"]
    value = ro.signed(deviations.loc[target, "e"], 1)
    changed = deviations.copy()
    changed.loc[target, "side"] = "below"
    before = _render(SiteBuilder(site_data, ro).pollster(pid))
    after = _render(
        SiteBuilder(dataclasses.replace(site_data, poll_deviations=changed), ro).pollster(pid)
    )
    assert before != after
    cell = '<td class="g g-{side}" title="{title}">{value}</td>'
    above, below = (
        cell.format(side=s, title=escape(f"{label}: {ro(f'grid.side_{s}')}"), value=value)
        for s in ("above", "below")
    )
    assert after.count(below) == before.count(below) + 1
    assert after.count(above) == before.count(above) - 1


def test_site_pipeline_writes_every_step_directory(built) -> None:
    """The ``built`` fixture runs the whole T-044 pipeline: every step wrote its directory."""
    build_dir, _ = built
    assert any(step.command == "campaign-accuracy" for step in PIPELINE)
    for step in PIPELINE:
        assert any((build_dir / step.subdir).glob("*.csv")), step.subdir
    for name in ("poll_deviations", "house_summary", "common_miss", "verdicts", "settings"):
        assert (build_dir / "campaign_accuracy" / f"{name}.csv").exists()
    for name in ("components", "scores", "explanations", "settings", "sensitivity"):
        assert (build_dir / "trust" / f"{name}.csv").exists()


def test_pollster_page_leads_with_the_grid_verdicts_and_final_poll(built, site_data) -> None:
    """ADR-0016: grid of every poll, then one verdict per party, then the final poll; the
    comparison with other houses is a secondary, collapsed section."""
    _, site_dir = built
    ro = Locale.load()
    for pid in site_data.pollster_ids:
        html = _page(site_dir, routes.pollster(pid))
        grid = html.index('class="rgrid"')
        verdicts = html.index(ro("verdict.title"))
        final = html.index(f'<h3 class="chart-title section-sm">{ro("final.title")}</h3>')
        peers = html.index('<details class="disclosure" id="comparatie">')
        assert grid < verdicts < final < peers, pid
        assert html.index(ro("pollster.ra_chart_title")) > peers
        assert '<details class="disclosure" id="comparatie" open' not in html


def test_grid_shows_every_headline_poll_against_the_result(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    devs = site_data.poll_deviations
    for (pid, eid), rows in devs.groupby(["pollster_id", "election_id"]):
        html = _page(site_dir, routes.pollster(pid))
        section = html.split(f'id="{eid}"', 1)[1].split("</section>", 1)[0]
        body = section.split('class="rgrid"', 1)[1].split("<tbody>", 1)[1].split("</tbody>", 1)[0]
        scenario = rows.groupby("poll_id")["reason"].apply(
            lambda r: all("not_headline" in str(v) for v in r)
        )
        assert body.count("<tr") == int((~scenario).sum()), (pid, eid)
        assert body.count("tag--final") == int(rows.loc[rows["final_poll"], "poll_id"].nunique()), (
            pid,
            eid,
        )
        for _, row in rows[rows["status"] == "ok"].iterrows():
            assert f">{ro.signed(row['e'], 1)}</td>" in body, (pid, eid, row["poll_id"])


def test_verdict_lines_use_the_adr0016_wording(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    for _, row in site_data.verdicts.iterrows():
        html = _page(site_dir, routes.pollster(row["pollster_id"]))
        section = html.split(f'id="{row["election_id"]}"', 1)[1].split("</section>", 1)[0]
        label = site_data.registry.entity_row(row["entity_id"])["short_name"]
        verdict = row["verdict"]
        if verdict in ("constant_above", "constant_below"):
            key = verdict + ("_soft" if abs(row["mean_w"]) < SOFT_VERDICT_PP else "")
            text = ro(f"verdict.line_{key}", value=ro.signed(row["mean_w"], 1))
        elif verdict == "close":
            text = ro("verdict.close", value=ro.signed(row["mean_w"], 1))
        elif verdict == "unclear":
            text = ro("verdict.unclear", value=ro.signed(row["mean_w"], 1), why="")[:-2]
        elif "entity_not_named" in str(row["reason"]):
            text = label
        else:
            text = ro("verdict.insufficient_data", why="")[:-1]
        assert text in section, (row["pollster_id"], row["election_id"], row["entity_id"])


def test_election_page_shows_every_house_over_time_and_the_common_miss(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    devs = site_data.poll_deviations
    ok = devs[(devs["status"] == "ok") & (devs["entity_id"] != "_others")]
    for eid in site_data.election_ids:
        html = _page(site_dir, routes.election(eid))
        rows = ok[ok["election_id"] == eid]
        assert html.count('class="chart chart--deviation"') == rows["entity_id"].nunique(), eid
        legend = html.split('id="h-over-time"', 1)[1].split('class="dv-panels', 1)[0]
        for pid in rows["pollster_id"].unique():
            assert site_data.registry.pollster_name(pid) in legend, (eid, pid)
        panels = html.split('class="dv-panels', 1)[1]
        assert panels.count('class="dv-dot') == len(rows), eid
        head = html.split('class="page-head', 1)[1].split("</div>", 1)[0]
        common = site_data.common_miss[site_data.common_miss["election_id"] == eid]
        for _, row in common[common["common_verdict"].isin(["all_above", "all_below"])].iterrows():
            label = site_data.registry.entity_row(row["entity_id"])["short_name"]
            assert label in head, (eid, label)
            assert ro.number(abs(row["mean_final_e"]), 1) in html


def test_methodology_explains_the_verdict_with_the_build_settings(built, site_data) -> None:
    _, site_dir = built
    html = _page(site_dir, routes.METHODOLOGY)
    section = html.split(f'id="{routes.methodology_anchor("M-3.5")}"', 1)[1].split("</section>")[0]
    settings = site_data.accuracy_settings
    assert f"{int(float(settings['accuracy_min_polls']))} sondaje" in section
    assert f"{round(float(settings['consistency_min']) * 100)}%" in section
    assert 'id="greseala-comuna"' in html and 'id="tabel"' in html


def test_no_ranking_across_elections_on_summary_screens(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    across = site_data.rankings[
        (site_data.rankings["election_id"] == "all") & (site_data.rankings["n_elections"] > 1)
    ]
    for route in (routes.HOME, routes.POLLSTERS, routes.ELECTIONS):
        html = _page(site_dir, route)
        for _, row in across.iterrows():
            assert ro.number(row["mae_common"], 2) not in html, (route, row["pollster_id"])
            assert ro.signed(row["ra"], 2) not in html, (route, row["pollster_id"])


def test_heatmap_has_three_colour_steps_per_side() -> None:
    assert SiteBuilder.heat_class(0.4) == "h-o2"
    assert SiteBuilder.heat_class(1.99) == "h-o2"
    assert SiteBuilder.heat_class(-2.0) == "h-u3"
    assert SiteBuilder.heat_class(4.9) == "h-o3"
    assert SiteBuilder.heat_class(5.0) == "h-o5"
    assert SiteBuilder.heat_class(-12.0) == "h-u5"


def test_heatmap_colours_only_clear_campaign_cells(built, site_data) -> None:
    _, site_dir = built
    for eid in site_data.election_ids:
        html = _page(site_dir, routes.heatmap("campaign", eid))
        coloured = re.findall(r'class="heat (h-[ou]\d)[^"]*"', html)
        cells = SiteBuilder(site_data, Locale.load()).campaign_cells(eid)
        others = site_data.campaign_effects[
            (site_data.campaign_effects["election_id"] == eid)
            & (site_data.campaign_effects["entity_id"] == "_others")
        ]
        others_clear = sum(
            SiteBuilder.ci_clear(lo, hi)
            for lo, hi in zip(others["ci90_low"], others["ci90_high"], strict=True)
        )
        assert len(coloured) == int(cells["clear"].sum()) + others_clear, eid
        assert {c[-1] for c in coloured} <= {"2", "3", "5"}
        assert "heat-legend__steps" in html


def test_source_button_has_a_44px_tap_target() -> None:
    css = (SITE_SRC / "static" / "site.css").read_text(encoding="utf-8")
    rule = css.split(".src-btn::after", 1)[1].split("}", 1)[0]
    assert "width: 44px" in rule and "height: 44px" in rule
    assert "position: absolute" in rule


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


# --- T-045: grades and the pooled bias ------------------------------------------------------


class _GradeBlocks(HTMLParser):
    """Collect the text of every element that carries ``data-grade`` (nested ones included)."""

    VOID = frozenset({"br", "img", "input", "meta", "link", "hr", "wbr", "source", "col"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, int | None]] = []
        self.blocks: list[dict] = []
        self.letters_outside = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        values = dict(attrs)
        classes = (values.get("class") or "").split()
        inside = any(block is not None for _, block in self.stack)
        if {"grade__letter", "tag--grade"} & set(classes) and not inside:
            self.letters_outside += 1
        if tag in self.VOID:
            return
        index = None
        if "data-grade" in values:
            index = len(self.blocks)
            self.blocks.append(
                {"grade": values["data-grade"], "share": values.get("data-share"), "text": []}
            )
        self.stack.append((tag, index))

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data: str) -> None:
        for _, block in self.stack:
            if block is not None:
                self.blocks[block]["text"].append(data)


def test_no_grade_without_provisional_and_its_certainty(built, site_data) -> None:
    """ADR-0010, OI-2: a grade letter always comes with "provizorie" and its certainty level,
    inside a block that cannot be shared (``data-share="off"``)."""
    _, site_dir = built
    ro = Locale.load()
    assert site_data.trust_scores["provisional"].astype(str).eq("True").all()
    certainty = [ro(f"states.certainty_{c}") for c in ("low", "medium", "high")]
    letters = 0
    for path, text in _pages(site_dir):
        parser = _GradeBlocks()
        parser.feed(text)
        assert parser.letters_outside == 0, path
        for block in parser.blocks:
            assert block["share"] == "off", path
            if block["grade"] in ("A", "B", "C", "D", "F"):
                letters += 1
                body = " ".join(block["text"])
                assert ro("states.provisional") in body, (path, body[:200])
                assert any(c in body for c in certainty), (path, body[:200])
    assert letters > 0


def test_pollster_card_explains_the_stored_grade(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    for _, row in site_data.trust_scores.iterrows():
        html = _page(site_dir, routes.pollster(row["pollster_id"]))
        block = html.split('id="nota"', 1)[1].split("</section>", 1)[0]
        n = ro.count(int(row["n_elections"]), "common.elections_one", "common.elections_many")
        certainty = ro(f"states.certainty_{row['certainty']}")
        if row["grade_status"] == "graded":
            summary = ro(
                "explain.graded",
                grade=row["grade"],
                score=ro.number(row["score"], 2),
                max=ro.number(row["max_score"], 0),
                n=n,
                certainty=certainty,
                pool=int(row["pool_size"]),
            )
        else:
            summary = ro(
                "explain.no_grade_yet",
                name=row["short_name"],
                n=n,
                min=3,
                certainty=certainty,
            )
        assert summary in block, row["pollster_id"]
        assert ro("grade.internal_long") in block
        components = site_data.trust_components[
            (site_data.trust_components["pollster_id"] == row["pollster_id"])
            & (site_data.trust_components["level"] == "component")
        ]
        for _, comp in components.iterrows():
            assert ro(f"component.{comp['component']}") in block
            if comp["status"] == "ok":
                pct = ro.number(comp["percentile"], 0)
                assert ro("component.percentile_value", pct=pct, pool=3) in block


def test_grade_and_pooled_bias_follow_changed_stored_values(built, site_data) -> None:
    """The site only reads build/trust and build/bayes: change a grade, a certainty and an m."""
    ro = Locale.load()
    scores = site_data.trust_scores.copy()
    i = scores.index[scores["pollster_id"] == "atlasintel"][0]
    assert scores.loc[i, "grade"] != "B" and scores.loc[i, "certainty"] != "low"
    scores.loc[i, "grade"] = "B"
    scores.loc[i, "certainty"] = "low"
    bias = site_data.bias.copy()
    j = bias.index[(bias["pollster_id"] == "curs") & (bias["lean_id"] == "psd")][0]
    bias.loc[j, "m_mean"] = 13.57
    changed = dataclasses.replace(site_data, trust_scores=scores, bias=bias)
    before, after = SiteBuilder(site_data, ro), SiteBuilder(changed, ro)
    for page, value in (
        (lambda b: b.pollster("atlasintel"), ro("grade.label", grade="B")),
        (lambda b: b.leaderboard(), ro("grade.short", grade="B")),
        (lambda b: b.pooled_bias(), "+13,6"),
        (lambda b: b.pollster("curs"), "+13,6"),
    ):
        assert value not in _render(page(before))
        assert value in _render(page(after))
    head = _render(after.pollster("atlasintel")).split('class="card__head"', 1)[1]
    head = head.split("</article>", 1)[0]
    assert ro("states.certainty_low") in head


def test_stored_status_without_a_number_reads_unavailable(built, site_data) -> None:
    """Insufficient data shows "indisponibil" and the stored reason, never a number."""
    ro = Locale.load()
    bias = site_data.bias.copy()
    j = bias.index[(bias["pollster_id"] == "curs") & (bias["lean_id"] == "psd")][0]
    estimates = [c for c in bias.columns if c.startswith(("m_", "b_", "p_")) and c != "b_status"]
    bias.loc[j, estimates] = float("nan")
    bias["reason"] = bias["reason"].astype(object)
    bias.loc[j, ["status", "reason"]] = ["insufficient_data", "below_min_units"]
    comps = site_data.trust_components.copy()
    k = comps.index[
        (comps["pollster_id"] == "curs")
        & (comps["component"] == "transparency")
        & (comps["level"] == "component")
    ][0]
    comps.loc[k, ["raw_value", "percentile", "points"]] = float("nan")
    comps.loc[k, ["status", "reason"]] = ["insufficient_data", "no_polls"]
    scores = site_data.trust_scores.copy()
    i = scores.index[scores["pollster_id"] == "curs"][0]
    scores.loc[i, ["grade", "score", "raw_score"]] = float("nan")
    scores.loc[i, ["grade_status", "status", "reason"]] = [
        "insufficient_data",
        "insufficient_data",
        "component_insufficient:transparency",
    ]
    changed = dataclasses.replace(site_data, bias=bias, trust_components=comps, trust_scores=scores)
    builder = SiteBuilder(changed, ro)
    pooled = _render(builder.pooled_bias())
    row = pooled.split(">CURS</a></th>", 1)[1].split("</tr>", 1)[0]
    assert ro("common.not_available_short") in row
    assert ro("reason.below_min_units") in row
    card = _render(builder.pollster("curs"))
    block = card.split('id="nota"', 1)[1].split("</section>", 1)[0]
    assert ro("grade.insufficient") in block
    assert 'data-grade=""' in block and 'data-grade="F"' not in card
    assert ro("component.status_insufficient_data", reason=ro("reason.no_polls")) in block


def test_pooled_final_page_shows_every_bias_row(built, site_data) -> None:
    """Decision 4: m-bar with its interval, P(sign) and b; coloured only when clear of zero."""
    _, site_dir = built
    ro = Locale.load()
    html = _page(site_dir, routes.heatmap("final"))
    grid = html.split('class="heatmap heatmap--pooled"', 1)[1].split("</table>", 1)[0]
    bias = site_data.bias
    assert bias["status"].isin(["ok", "few_units"]).all()
    for _, row in bias.iterrows():
        house = site_data.registry.pollster_name(row["pollster_id"])
        tr = grid.split(f">{house}</a></th>", 1)[1].split("</tr>", 1)[0]
        assert ro.signed(row["m_mean"], 1) in tr
        assert ro.interval(row["m_ci90_low"], row["m_ci90_high"]) in tr
        p = row["p_m_positive"] if row["m_mean"] > 0 else row["p_m_negative"]
        assert ro.number(p, 2) in tr
        if not pd.isna(row["b_mean"]):
            assert ro("pooled.cell_b", value=ro.signed(row["b_mean"], 1)) in tr
    clear = sum(
        SiteBuilder.ci_clear(lo, hi)
        for lo, hi in zip(bias["m_ci90_low"], bias["m_ci90_high"], strict=True)
    )
    assert len(re.findall(r'class="heat h-[ou]\d', grid)) == clear
    assert ro("pooled.conclusion_none", total=len(bias)) not in html
    # Decision 5: the campaign has no pooled value; its page says why.
    campaign = _page(site_dir, routes.heatmap("campaign"))
    assert ro("heatmap.cross_election_campaign") in campaign


def test_leaderboard_lists_grades_by_stored_score_then_unranked(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    html = _page(site_dir, routes.POLLSTERS)
    graded_elections = [e for e in site_data.election_ids if site_data.config.in_graded(e)]
    assert len(graded_elections) == len(site_data.election_ids) - 1  # ADR-0020: pres-2024-r1
    assert ro("leaderboard.finding", elections=len(graded_elections)) in html
    section = html.split('id="nota"', 1)[1].split("</table>", 1)[0]
    scores = site_data.trust_scores
    graded = scores[scores["grade_status"] == "graded"].sort_values("score", ascending=False)
    places = [section.index(f">{name}</a>") for name in graded["short_name"]]
    assert places == sorted(places)
    for name in scores.loc[scores["grade_status"] != "graded", "short_name"]:
        at = section.index(f">{name}</a>")
        assert at > max(places)
        row = section[section.rfind("<tr", 0, at) :].split("</tr>", 1)[0]
        assert ro("leaderboard.not_ranked") in row
    home = _page(site_dir, routes.HOME)
    # T-046: the herding and convergence flags are shown, so the "not available yet" list is gone.
    assert 'id="h-unavailable"' not in home
    for key in ("herding", "convergence", "title"):
        assert not ro.has(f"home.unavailable_{key}")
    for key in ("grade", "model", "transparency"):
        assert not ro.has(f"home.unavailable_{key}")


def test_missing_trust_output_stops_the_build(built, tmp_path: Path) -> None:
    build_dir, _ = built
    copy = tmp_path / "build"
    shutil.copytree(build_dir, copy, ignore=shutil.ignore_patterns("site"))
    (copy / "trust" / "scores.csv").unlink()
    with pytest.raises(PipelineError, match=r"scores\.csv; run without --skip-pipeline"):
        load_site_data(copy, REPO_ROOT / "data")


# --- T-046: the herding and convergence flags -----------------------------------------------

BEHAVIOUR_STATE = re.compile(r'data-behaviour="(convergence|herding)" data-state="(flag|none|na)"')


def _states(html: str) -> dict[str, str]:
    return dict(BEHAVIOUR_STATE.findall(html))


def _block(html: str, kind: str) -> str:
    match = re.search(
        rf'<article class="behaviour[^"]*" data-behaviour="{kind}".*?</article>', html, re.S
    )
    assert match, kind
    return match.group(0)


def _stored_state(table: pd.DataFrame, election: str, pollster: str, entity: str) -> str:
    rows = table[
        (table["election_id"] == election)
        & (table["pollster_id"] == pollster)
        & (table["entity_id"] == entity)
    ]
    if rows.empty or rows.iloc[0]["status"] != "ok":
        return "na"
    return "flag" if str(rows.iloc[0]["flag"]).lower() == "true" else "none"


def test_timeline_fills_both_slots_from_the_stored_tables(built, site_data) -> None:
    """Every campaign page shows the stored convergence and herding result of its unit: the
    flag, no flag, or "date insuficiente" (the "others" bucket is not evaluated for herding)."""
    _, site_dir = built
    seen: set[str] = set()
    for _, row in site_data.campaign_effects.iterrows():
        election, pollster, entity = row["election_id"], row["pollster_id"], row["entity_id"]
        html = _page(site_dir, routes.finding(pollster, entity, election, "campaign"))
        herding = (
            "na"
            if entity == "_others"
            else _stored_state(site_data.herding_ratios, election, pollster, entity)
        )
        expected = {
            "convergence": _stored_state(site_data.convergence_flags, election, pollster, entity),
            "herding": herding,
        }
        assert _states(html) == expected, (pollster, entity, election)
        seen.update(expected.values())
    assert seen == {"flag", "none", "na"}


def test_units_without_an_estimate_show_their_stored_reason(built, site_data) -> None:
    """Never a value or a blank: "date insuficiente" and the stored reason, in words."""
    _, site_dir = built
    ro = Locale.load()
    builder = SiteBuilder(site_data, ro)
    flags = site_data.convergence_flags
    missing = flags[flags["status"] != "ok"]
    assert missing["reason"].nunique() >= 4
    campaign = set(
        zip(
            site_data.campaign_effects["election_id"],
            site_data.campaign_effects["pollster_id"],
            site_data.campaign_effects["entity_id"],
            strict=True,
        )
    )
    checked = 0
    for _, row in missing.iterrows():
        key = (row["election_id"], row["pollster_id"], row["entity_id"])
        if key not in campaign:
            continue
        html = _page(site_dir, routes.finding(key[1], key[2], key[0], "campaign"))
        block = _block(html, "convergence")
        assert 'data-state="na"' in block
        assert ro("behaviour.na_line", reason=builder.behaviour_reason(row["reason"])) in block
        assert ro("behaviour.tag_na") in block and "<dl" not in block
        checked += 1
    assert checked > 20
    ratios = site_data.herding_ratios
    short = ratios[ratios["status"] != "ok"].iloc[0]
    html = _page(
        site_dir,
        routes.finding(short["pollster_id"], short["entity_id"], short["election_id"], "campaign"),
    )
    assert ro("behaviour.reason_below_min_polls", herding_min=5) in _block(html, "herding")
    assert ro("behaviour.reason_others_herding") in _page(
        site_dir, routes.finding("sociopol", "_others", "pres-2025-r1", "campaign")
    )


def test_every_block_starts_from_its_limits(built, site_data) -> None:
    _, site_dir = built
    html = _page(site_dir, routes.finding("sociopol", "nicusor-dan", "pres-2025-r1", "campaign"))
    for kind in ("convergence", "herding"):
        block = _block(html, kind)
        assert re.search(r'</h3>\s*<p class="[^"]*behaviour__limits">Limite:', block), kind
        assert "preliminar" in block.split("</p>", 1)[0]
    pollster = _page(site_dir, routes.pollster("sociopol"))
    section = pollster.split('id="comportament"', 1)[1]
    assert re.search(r'</h2>\s*<p class="callout callout--preliminary">Limite:', section)


def test_the_others_bucket_keeps_its_flag_and_says_it_is_not_scored(built, site_data) -> None:
    """T-042 Q-4: the flag on "others" stays in the output; the page shows it with the reason it
    is not scored. Herding does not evaluate "others", and says so."""
    _, site_dir = built
    ro = Locale.load()
    html = _page(site_dir, routes.finding("sociopol", "_others", "pres-2025-r1", "campaign"))
    assert _states(html) == {"convergence": "flag", "herding": "na"}
    assert ro("behaviour.conv_others") in _block(html, "convergence")
    pollster = _page(site_dir, routes.pollster("sociopol"))
    assert ro("behaviour.conv_others") in pollster.split('id="comportament"', 1)[1]


def _flag_caveats(html: str, builder: SiteBuilder, row: pd.Series, ro: Locale) -> None:
    """The flagged block holds the D-7 caveat and the status of the thresholds."""
    block = _block(html, "convergence")
    assert 'data-state="flag"' in block
    mirror = ro(
        "behaviour.conv_mirror",
        n=len(str(row["early_ref_houses"]).split(",")),
        early=builder.reference_houses(row["early_ref_houses"]),
        final=builder.reference_houses(row["final_ref_houses"]),
    )
    assert mirror in block
    rule = ro("behaviour.conv_rule", c1="2", c2="0,33")
    assert rule in block and "nu sunt validate" in rule


def test_a_stored_flag_changes_the_pages_with_its_caveat(built, site_data) -> None:
    """The site only reads build/convergence and build/herding: raise a convergence flag and a
    herding flag in the stored tables and every page that shows them follows, with the D-7
    caveat and the status of the thresholds in the same block."""
    ro = Locale.load()
    election, house = "pres-2025-r1", "sociopol"
    flags = site_data.convergence_flags.copy()
    unit = (flags["election_id"] == election) & (flags["pollster_id"] == house)
    i = flags.index[unit & (flags["entity_id"] == "elena-lasconi")][0]
    assert str(flags.loc[i, "flag"]).lower() == "false"
    flags.loc[i, "flag"] = True
    ratios = site_data.herding_ratios.copy()
    herd = (ratios["election_id"] == election) & (ratios["pollster_id"] == house)
    k = ratios.index[herd & (ratios["entity_id"] == "victor-ponta")][0]
    ratios.loc[k, ["ratio", "ci90_low", "ci90_high"]] = [0.31, 0.12, 0.8]
    ratios.loc[k, "flag"] = True
    changed = dataclasses.replace(site_data, convergence_flags=flags, herding_ratios=ratios)
    before, after = SiteBuilder(site_data, ro), SiteBuilder(changed, ro)

    def timeline(builder: SiteBuilder, entity: str) -> str:
        return _render(builder.timeline(election, house, entity))

    def final(builder: SiteBuilder) -> str:
        return _render(builder.final_finding(election, house, "elena-lasconi"))

    assert _states(timeline(before, "elena-lasconi"))["convergence"] == "none"
    assert _states(timeline(after, "elena-lasconi"))["convergence"] == "flag"
    _flag_caveats(timeline(after, "elena-lasconi"), after, flags.loc[i], ro)
    assert _states(final(before)) == {"convergence": "none"}
    assert _states(final(after)) == {"convergence": "flag"}
    _flag_caveats(final(after), after, flags.loc[i], ro)

    assert _states(timeline(before, "victor-ponta"))["herding"] == "none"
    html = timeline(after, "victor-ponta")
    assert _states(html)["herding"] == "flag"
    block = _block(html, "herding")
    assert ro("behaviour.herd_flag_note") in block
    assert ro("common.interval", low="0,12", high="0,80") in block and "0,31" in block

    def section(builder: SiteBuilder) -> str:
        return _render(builder.pollster(house)).split('id="comportament"', 1)[1]

    def line(conv: pd.DataFrame, herding: pd.DataFrame, unit_mask) -> str:
        c, h = conv[unit_mask(conv)], herding[unit_mask(herding)]
        return ro(
            "behaviour.counts",
            conv_ok=int((c["status"] == "ok").sum()),
            conv_total=len(c),
            conv_flags=int(c["flag"].astype(str).eq("True").sum()),
            herd_ok=int((h["status"] == "ok").sum()),
            herd_total=len(h),
            herd_flags=int(h["flag"].astype(str).eq("True").sum()),
        )

    def mask(frame: pd.DataFrame) -> pd.Series:
        return (frame["election_id"] == election) & (frame["pollster_id"] == house)

    old_line = line(site_data.convergence_flags, site_data.herding_ratios, mask)
    new_line = line(flags, ratios, mask)
    assert old_line != new_line
    assert old_line in section(before) and new_line not in section(before)
    assert new_line in section(after) and old_line not in section(after)
    assert ro("behaviour.conv_mirror_general") in section(after)


def test_methodology_explains_both_flags_from_their_stored_settings(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    html = _page(site_dir, routes.METHODOLOGY)
    for anchor in ("m-3-3", "m-3-4"):
        assert f'id="{anchor}"' in html
    settings = site_data.convergence_settings
    assert (float(settings["c1"]), float(settings["c2"])) == (2.0, 0.33)
    section = html.split('id="m-3-3"', 1)[1].split("</section>", 1)[0]
    assert ro.number(settings["c2"], 2) in section and "nu sunt validate" in section
    assert (
        ro.number(site_data.herding_settings["herding_flag"], 2)
        in html.split('id="m-3-4"', 1)[1].split("</section>", 1)[0]
    )
    assert ro("methodology.s_unavailable_body") in html


def test_pollster_card_counts_the_flags_among_the_evaluated_units(built, site_data) -> None:
    _, site_dir = built
    ro = Locale.load()
    for pollster in site_data.pollster_ids:
        flags = site_data.convergence_flags
        ratios = site_data.herding_ratios
        conv = flags[(flags["pollster_id"] == pollster) & (flags["status"] == "ok")]
        herd = ratios[(ratios["pollster_id"] == pollster) & (ratios["status"] == "ok")]
        html = _page(site_dir, routes.pollster(pollster))
        stat = html.split(ro("pollster.stat_patterns"), 1)[1].split("</div>", 1)[0]
        if conv.empty and herd.empty:
            assert ro("behaviour.tag_na") in stat, pollster
        else:
            n_flags = int(conv["flag"].astype(str).eq("True").sum()) + int(
                herd["flag"].astype(str).eq("True").sum()
            )
            assert ro("behaviour.stat_value", flags=n_flags, n=len(conv) + len(herd)) in stat

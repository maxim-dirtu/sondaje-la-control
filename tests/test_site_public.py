"""Tests of the public site (T-052): the two modes, the host files, the new routes, the right of
reply on the card, the retired-route notices, the licences and the site checks.

The site is built twice from the session's real pipeline (``real_pipeline``): once in pre-launch
mode, once in public mode with a temporary route ledger. Reply states are rendered from a
temporary ``data/replies/`` record; the retired-route test removes a published item from a copy
of ``build/``.
"""

import dataclasses
import datetime as dt
import itertools
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest
from markupsafe import escape

from conftest import RealPipeline, real_scope
from sondaje.site import check, host, ledger, modes, og, previews, routes
from sondaje.site.build import build_placeholder, build_site, environment
from sondaje.site.data import load_site_data
from sondaje.site.fmt import Locale
from sondaje.site.modes import ModeError, SiteConfig
from sondaje.site.pages import SiteBuilder
from sondaje.wording_scan import Checker, LetterSettings, preview_texts

REPO_ROOT = Path(__file__).resolve().parents[1]
DESIGN = REPO_ROOT / "docs" / "ux" / "mockups"
DATA = REPO_ROOT / "data"
VERSION = "2026-12-02.abc1234"
ORIGIN = "https://sondaje.example"
RO = Locale.load()


def _config(mode: str, origin: str = modes.DEFAULT_ORIGIN) -> SiteConfig:
    return SiteConfig(
        mode=mode,
        origin=origin,
        data_date="2026-12-02",
        data_version=VERSION,
        generated=dt.date(2026, 12, 7),
    )


@pytest.fixture(scope="module")
def image_cache(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One og.png cache for the builds of this module (content-addressed, so it changes no byte)."""
    return tmp_path_factory.mktemp("og-cache")


@pytest.fixture(scope="module")
def prelaunch(
    real_pipeline: RealPipeline, tmp_path_factory: pytest.TempPathFactory, image_cache: Path
) -> Path:
    out = tmp_path_factory.mktemp("prelaunch") / "site"
    with real_scope():
        build_site(
            real_pipeline.build_dir,
            DATA,
            out,
            design_dir=DESIGN,
            config=_config(modes.PRELAUNCH),
            ledger_path=None,
            image_cache=image_cache,
        )
    return out


@pytest.fixture(scope="module")
def public(
    real_pipeline: RealPipeline, tmp_path_factory: pytest.TempPathFactory, image_cache: Path
):
    root = tmp_path_factory.mktemp("public")
    out, ledger_path = root / "site", root / "published_routes.txt"
    with real_scope():
        result = build_site(
            real_pipeline.build_dir,
            DATA,
            out,
            design_dir=DESIGN,
            config=_config(modes.PUBLIC, ORIGIN),
            ledger_path=ledger_path,
            record_routes=True,
            image_cache=image_cache,
        )
    return out, ledger_path, result


@pytest.fixture(scope="module")
def site_data(real_pipeline: RealPipeline):
    with real_scope():
        return load_site_data(real_pipeline.build_dir, DATA)


def _html(site: Path) -> list[tuple[Path, str]]:
    return [(p, p.read_text(encoding="utf-8")) for p in sorted(site.rglob("*.html"))]


def _read(site: Path, route: str) -> str:
    return (site / Path(*routes.output_path(route).parts)).read_text(encoding="utf-8")


def _redirect(text: str) -> bool:
    return 'http-equiv="refresh"' in text


# --- modes ------------------------------------------------------------------------------------


def test_prelaunch_pages_carry_noindex_the_banner_and_no_share_tags(prelaunch: Path) -> None:
    banner = RO("site.prelaunch_banner", date=RO.date("2026-12-07"))
    for path, text in _html(prelaunch):
        assert '<meta name="robots" content="noindex, nofollow">' in text, path
        assert 'property="og:' not in text and 'name="twitter:' not in text, path
        assert "data-share-control" not in text, path
        if not _redirect(text):
            assert banner in text, path
    assert not (prelaunch / "sitemap.xml").exists()
    assert (prelaunch / "robots.txt").read_text(encoding="utf-8") == "User-agent: *\nDisallow: /\n"
    assert "X-Robots-Tag: noindex, nofollow" in (prelaunch / "_headers").read_text("utf-8")


def test_public_pages_are_canonical_and_listed_in_the_sitemap(public) -> None:
    site, _, result = public
    sitemap = (site / "sitemap.xml").read_text(encoding="utf-8")
    listed = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    assert sorted(listed) == sorted(f"{ORIGIN}{r}" for r in result.canonical)
    assert routes.HOUSE_EFFECTS not in result.canonical  # a redirect page is not canonical
    for path, text in _html(site):
        if path.name != "index.html" or _redirect(text):
            continue
        route = check.route_of(site, path)
        assert f'<link rel="canonical" href="{ORIGIN}{route}">' in text, path
        assert 'name="robots"' not in text, path
        assert RO("site.prelaunch_banner", date="x").split(".")[0] not in text, path
    robots = (site / "robots.txt").read_text(encoding="utf-8")
    assert f"Sitemap: {ORIGIN}/sitemap.xml" in robots and "Allow: /" in robots
    headers = (site / "_headers").read_text(encoding="utf-8")
    assert "X-Robots-Tag: noindex, nofollow" not in headers
    assert "https://:project.pages.dev/*\n  X-Robots-Tag: noindex" in headers  # custom domain


def test_public_mode_drops_uz_intern_and_keeps_provizorie_and_certainty(
    prelaunch: Path, public, site_data
) -> None:
    """Q4 (ADR-0019 D4): "uz intern" only in pre-launch mode; every grade stays provisional
    with its certainty in both modes."""
    site, _, _ = public
    internal = RO("grade.internal")
    assert not any(internal in text for _, text in _html(site))
    assert RO("grade.public_title") in _read(site, routes.pollster("atlasintel"))
    graded = site_data.trust_scores[site_data.trust_scores["grade_status"] == "graded"]
    assert not graded.empty
    for _, row in graded.iterrows():
        for root, has_internal in ((prelaunch, True), (site, False)):
            html = _read(root, routes.pollster(row["pollster_id"]))
            head = html.split('class="card__head"', 1)[1].split("</article>", 1)[0]
            assert RO("grade.label", grade=row["grade"]) in head
            assert RO(f"states.certainty_{row['certainty']}") in head
            assert (internal in head) is has_internal
    assert internal in _read(prelaunch, routes.POLLSTERS)


def test_public_build_refuses_a_dirty_tree_or_a_shallow_clone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(modes.version_module, "data_date", lambda repo: "2026-12-02")
    monkeypatch.setattr(modes.version_module, "data_version", lambda repo: VERSION + "-dirty")
    with pytest.raises(ModeError, match="clean work tree"):
        modes.resolve(modes.PUBLIC, data_dir=DATA)
    config = modes.resolve(modes.PRELAUNCH, data_dir=DATA)
    assert config.data_version.endswith("-dirty") and not config.public
    monkeypatch.setattr(modes.version_module, "data_version", lambda repo: VERSION)
    real_git = modes._git
    monkeypatch.setattr(
        modes,
        "_git",
        lambda repo, *args: "true" if "--is-shallow-repository" in args else real_git(repo, *args),
    )
    with pytest.raises(ModeError, match="shallow"):
        modes.resolve(modes.PUBLIC, data_dir=DATA)
    with pytest.raises(ModeError, match="origin"):
        SiteConfig(origin="https://x.example/")


def test_public_build_refuses_routes_missing_from_the_ledger(
    real_pipeline: RealPipeline, tmp_path: Path
) -> None:
    with real_scope(), pytest.raises(ModeError, match="route ledger"):
        build_site(
            real_pipeline.build_dir,
            DATA,
            tmp_path / "site",
            design_dir=DESIGN,
            config=_config(modes.PUBLIC),
            ledger_path=tmp_path / "empty.txt",
        )


def test_every_page_shows_the_data_date_version_and_attribution(public) -> None:
    site, _, _ = public
    html = _read(site, routes.pollster("curs"))
    assert RO("site.data_version", version=VERSION) in html
    assert RO("site.data_date", date=RO.date("2026-12-02")) in html
    attribution = RO(
        "reuse.attribution_text",
        brand=RO("site.brand"),
        title="CURS",
        date=RO.date("2026-12-02"),
        url=f"{ORIGIN}{routes.pollster('curs')}",
    )
    assert attribution in html
    for path, text in _html(site):
        if not _redirect(text):
            assert "CC BY 4.0" in text and routes.repository_file("LICENSE") in text, path
    for name, marker in (("LICENSE", "MIT License"), ("LICENSE-DATA", "Attribution 4.0")):
        assert marker in (REPO_ROOT / name).read_text(encoding="utf-8")


# --- routes -----------------------------------------------------------------------------------


def test_pooled_single_findings_exist_and_the_pooled_cells_link_to_them(public, site_data) -> None:
    site, _, _ = public
    grid = _read(site, routes.heatmap("final"))
    for _, row in site_data.bias.iterrows():
        route = routes.finding(row["pollster_id"], row["lean_id"], routes.SCOPE_ALL, "final")
        html = _read(site, route)
        assert f'href="{route}"' in grid
        if row["status"] in ("ok", "few_units"):
            assert RO.interval(row["m_ci90_low"], row["m_ci90_high"]) in html
        else:
            assert RO("pooled_finding.none", reason="x").split(":")[0] in html
    sample = site_data.bias.iloc[0]
    errors = site_data.house_election_error
    rows = errors[
        (errors["pollster_id"] == sample["pollster_id"]) & (errors["lean_id"] == sample["lean_id"])
    ]
    html = _read(site, routes.finding(sample["pollster_id"], sample["lean_id"], "all", "final"))
    for _, err in rows.iterrows():
        assert RO.signed(err["m_mean"], 1) in html  # the per-election m (T-052 Decision 2)


def test_comparisons_cover_every_canonical_selection(public, site_data) -> None:
    site, _, _ = public
    ids = site_data.pollster_ids
    picker = _read(site, routes.COMPARE)
    n = 0
    for k in (2, 3, 4):
        for combo in itertools.combinations(sorted(ids), k):
            route = routes.compare(*combo)
            assert _read(site, route) and f'href="{route}"' in picker
            n += 1
    assert n == 11  # sharing.md §5: C(4,2) + C(4,3) + C(4,4)
    not_found = (site / "404.html").read_text(encoding="utf-8")
    assert f'data-pollsters="{" ".join(ids)}"' in not_found
    assert '<script src="/assets/404.js' in not_found
    assert (site / "assets" / "404.js").is_file()


def test_others_bucket_uses_a_slug_segment(public) -> None:
    site, _, _ = public
    for path, text in _html(site):
        assert "/_others/" not in text, path
    assert any((site / "constatari").glob(f"*/{routes.OTHERS_KEYWORD}/*/*/index.html"))


def test_host_files_follow_adr_0019_d8(public) -> None:
    site, _, _ = public
    redirects = (site / "_redirects").read_text(encoding="utf-8").splitlines()
    assert redirects[:2] == [
        "/efecte-de-casa /efecte-de-casa/campanie/ 301",
        "/efecte-de-casa/ /efecte-de-casa/campanie/ 301",
    ]
    assert f"{routes.pollster('curs').rstrip('/')} {routes.pollster('curs')} 301" in redirects
    assert len(redirects) <= host.MAX_REDIRECTS
    headers = (site / "_headers").read_text(encoding="utf-8")
    patterns = [line for line in headers.splitlines() if line and not line.startswith(" ")]
    assert len(patterns) == len(set(patterns))
    assert "default-src 'self'" in headers and "unsafe-inline" not in headers
    assert (site / "404.html").is_file()


def test_redirects_fall_back_to_the_host_for_the_largest_families() -> None:
    many = [f"{routes.FINDINGS}p/e{i}/toate/finale/" for i in range(host.MAX_REDIRECTS)]
    text = host.redirects([routes.POLLSTERS, *many])
    assert "/institute /institute/ 301" in text
    assert routes.FINDINGS not in text
    with pytest.raises(host.HostLimitError):
        host.redirects([f"/x{i}/" for i in range(host.MAX_REDIRECTS)])


def test_no_page_requests_a_third_party_resource(prelaunch: Path, public) -> None:
    """ADR-0019 D8: nothing loads from another origin, and no inline style or script."""
    for site in (prelaunch, public[0]):
        for path, text in _html(site):
            for url in re.findall(r'(?:src|srcset)="([^"]+)"', text):
                assert url.startswith("/"), (path, url)
            for url in re.findall(r'<link [^>]*href="([^"]+)"', text):
                assert url.startswith("/") or 'rel="canonical"' in text, (path, url)
            assert " style=" not in text, path
            assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", text), path
        for css in (site / "assets").glob("*.css"):
            assert not re.search(r"url\(\s*['\"]?(https?:)?//", css.read_text("utf-8")), css


def test_public_pages_use_neutral_language(public) -> None:
    """ADR-0003 on the public-mode pages too (T-054 stage 2 scans them again)."""
    from sondaje import wording

    excluded = wording.load()
    for path, text in _html(public[0]):
        hits = excluded.scan(text, html=True)
        assert not hits, (path, wording.describe(hits))


def test_site_check_passes_on_both_modes(prelaunch: Path, public) -> None:
    for site, mode, origin in (
        (prelaunch, modes.PRELAUNCH, modes.DEFAULT_ORIGIN),
        (public[0], modes.PUBLIC, ORIGIN),
    ):
        report = check.check_site(site, mode, origin)
        assert not report.issues, [str(i) for i in report.issues[:10]]
        assert report.weights["pollster"]


def test_site_check_finds_broken_pages(prelaunch: Path, tmp_path: Path) -> None:
    site = tmp_path / "site"
    shutil.copytree(prelaunch, site)
    page = site / "institute" / "index.html"
    text = page.read_text(encoding="utf-8")
    text = text.replace("<h1>", '<h1 style="color:red">', 1)
    text = text.replace(
        "</main>", '<img src="https://cdn.example/x.png"><a href="/nu/"></a></main>'
    )
    page.write_text(text, encoding="utf-8")
    report = check.check_site(site, modes.PUBLIC)
    found = {i.check for i in report.issues}
    assert {"csp", "third-party", "links", "a11y", "mode"} <= found


def test_token_contrast_meets_wcag_aa() -> None:
    tokens = (DESIGN / "tokens.css").read_text(encoding="utf-8")
    assert not list(check.check_contrast(tokens))
    assert round(check.contrast("#000000", "#ffffff"), 1) == 21.0


def test_placeholder_is_one_noindex_page(tmp_path: Path) -> None:
    result = build_placeholder(tmp_path / "ph", design_dir=DESIGN, config=_config("prelaunch"))
    index = (tmp_path / "ph" / "index.html").read_text(encoding="utf-8")
    assert RO("site.placeholder_title") in index and "noindex, nofollow" in index
    assert (tmp_path / "ph" / "404.html").read_text(encoding="utf-8") == index
    assert "Disallow: /" in (tmp_path / "ph" / "robots.txt").read_text(encoding="utf-8")
    assert len(result.pages) == 2
    with pytest.raises(ModeError):
        build_placeholder(tmp_path / "x", design_dir=DESIGN, config=_config("public"))


# --- retired routes ---------------------------------------------------------------------------


def test_a_published_route_that_leaves_build_gets_a_notice_page(
    public, real_pipeline: RealPipeline, tmp_path: Path, image_cache: Path
) -> None:
    """sharing.md §2: remove a published item (one bias.csv row) from a copy of build/; its
    route keeps answering with a notice instead of a 404, and leaves the sitemap."""
    _, ledger_path, result = public
    build_copy = tmp_path / "build"
    shutil.copytree(real_pipeline.build_dir, build_copy, ignore=shutil.ignore_patterns("site*"))
    bias = pd.read_csv(build_copy / "bayes" / "bias.csv")
    gone = bias.iloc[0]
    bias.iloc[1:].to_csv(build_copy / "bayes" / "bias.csv", index=False)
    route = routes.finding(gone["pollster_id"], gone["lean_id"], routes.SCOPE_ALL, "final")
    assert route in ledger.read(ledger_path)
    ledger_copy = tmp_path / "ledger.txt"
    shutil.copyfile(ledger_path, ledger_copy)
    with real_scope():
        rebuilt = build_site(
            build_copy,
            DATA,
            tmp_path / "site",
            design_dir=DESIGN,
            config=_config(modes.PUBLIC, ORIGIN),
            ledger_path=ledger_copy,
            image_cache=image_cache,
        )
    assert rebuilt.retired == [route]
    notice = _read(tmp_path / "site", route)
    assert RO("retired.title") in notice and 'content="noindex, nofollow"' in notice
    assert f'href="{routes.JOURNALISTS}#{routes.CHANGES_ANCHOR}"' in notice  # T-057
    # A notice gets the generic preview and no share control (T-055).
    assert f'content="{ORIGIN}/og.png?v={VERSION}"' in notice
    assert "data-share-control" not in notice
    assert route not in (tmp_path / "site" / "sitemap.xml").read_text(encoding="utf-8")
    assert ledger.read(ledger_copy) == ledger.read(ledger_path)  # append-only, untouched
    assert len(result.canonical) - 1 == len(rebuilt.canonical)


def test_the_ledger_is_append_only(tmp_path: Path) -> None:
    path = tmp_path / "routes.txt"
    assert ledger.record(path, ["/b/", "/a/"]) == ["/a/", "/b/"]
    assert ledger.record(path, ["/a/", "/c/"]) == ["/c/"]
    assert ledger.read(path) == ["/a/", "/b/", "/c/"]
    assert ledger.retired(ledger.read(path), ["/a/"]) == ["/b/", "/c/"]


# --- right of reply ---------------------------------------------------------------------------

REPLY_HEADER = (
    "notice_id,pollster_id,notice_kind,data_version,notice_date,deadline,reminder_date,status,"
    "reply_date,reply_types,published,acknowledged_date,reply_url,source_url,source_type,"
    "retrieved_at,verified,notes\n"
)
HOUSE_TEXT = "Prima linie a răspunsului.\n\nA doua linie, cu „ghilimele” și <etichete>."


def _replies(tmp_path: Path, rows: list[str], texts: dict[str, str]) -> Path:
    data_dir = tmp_path / "data"
    (data_dir / "replies" / "texts").mkdir(parents=True)
    (data_dir / "replies" / "replies.csv").write_text(
        REPLY_HEADER + "".join(r + "\n" for r in rows), encoding="utf-8"
    )
    (data_dir / "replies" / "notified_findings.csv").write_text(
        "notice_id,pollster_id,kind,key,value\n", encoding="utf-8"
    )
    for name, text in texts.items():
        (data_dir / "replies" / "texts" / name).write_text(text, encoding="utf-8")
    return data_dir


def _row(nid: str, pid: str, status: str, reply: str = "", published: str = "", **extra) -> str:
    deadline = extra.get("deadline", "2027-01-25")
    return ",".join(
        [
            nid,
            pid,
            "initial",
            VERSION,
            extra.get("notice", "2027-01-11"),
            deadline,
            "",
            status,
            reply,
            "statement" if reply else "",
            published,
            extra.get("ack", ""),
            extra.get("url", ""),
            "https://example.org/procedure",
            "other",
            "2027-01-11",
            "true",
            "",
        ]
    )


def _card(site_data, data_dir: Path, mode: str, pollster: str) -> str:
    data = dataclasses.replace(site_data, data_dir=data_dir)
    builder = SiteBuilder(data, RO, config=_config(mode))
    page = builder.pollster(pollster)
    return environment().get_template(page.template).render(**page.context)


def _section(html: str) -> str:
    if f'id="{routes.REPLY_ANCHOR}"' not in html:
        return ""
    return html.split(f'id="{routes.REPLY_ANCHOR}"', 1)[1].split("</section>", 1)[0]


def test_reply_states_render_with_the_t053_copy(site_data, tmp_path: Path) -> None:
    data_dir = _replies(
        tmp_path,
        [
            _row(
                "atlasintel-20270111",
                "atlasintel",
                "replied",
                "2027-01-20",
                "true",
                url="https://atlas.example/raspuns",
            ),
            _row("curs-20270111", "curs", "replied", "2027-01-30", "false"),
            _row("sociopol-20270111", "sociopol", "no_reply"),
            _row("verifield-20270111", "verifield", "open"),
        ],
        {"atlasintel-20270111.txt": HOUSE_TEXT},
    )
    deadline = RO.date("2027-01-25")
    atlas = _card(site_data, data_dir, modes.PUBLIC, "atlasintel")
    section = _section(atlas)
    assert (
        RO("reply.received", date=RO.date("2027-01-20"), data_date=RO.date("2026-12-02")) in section
    )
    quoted = section.split('<blockquote class="reply-text">', 1)[1].split("</blockquote>", 1)[0]
    assert quoted == str(escape(HOUSE_TEXT))  # verbatim, escaped
    assert RO("reply.house_link", name="AtlasIntel") in section
    assert RO("grade.reply_line", name="AtlasIntel") in atlas
    assert f'href="#{routes.REPLY_ANCHOR}"' in atlas
    curs = _section(_card(site_data, data_dir, modes.PUBLIC, "curs"))
    assert RO("reply.no_text", date=RO.date("2027-01-30")) in curs
    sociopol = _section(_card(site_data, data_dir, modes.PUBLIC, "sociopol"))
    assert RO("reply.no_reply", deadline=deadline) in sociopol
    open_public = _card(site_data, data_dir, modes.PUBLIC, "verifield")
    open_prelaunch = _card(site_data, data_dir, modes.PRELAUNCH, "verifield")
    assert _section(open_public) == ""  # never published while the period runs (T-054 #22)
    assert RO("reply.open", deadline=deadline) in _section(open_prelaunch)
    assert RO("grade.reply_line", name="Verifield") not in open_prelaunch  # public mode only


def test_late_reply_objection_answer_and_earlier_replies(site_data, tmp_path: Path) -> None:
    data_dir = _replies(
        tmp_path,
        [
            _row("curs-20270111", "curs", "replied", "2027-01-20", "true"),
            _row(
                "curs-20270301",
                "curs",
                "replied",
                "2027-03-20",
                "true",
                notice="2027-03-01",
                deadline="2027-03-15",
                ack="2027-03-22",
            ),
        ],
        {
            "curs-20270111.txt": "Răspuns vechi.",
            "curs-20270301.txt": "Obiecția institutului.",
            "curs-20270301.answer.txt": "Răspunsul nostru.",
        },
    )
    section = _section(_card(site_data, data_dir, modes.PUBLIC, "curs"))
    assert (
        RO("reply.received_late", date=RO.date("2027-03-20"), deadline=RO.date("2027-03-15"))
        in section
    )
    assert RO("reply.objection_title") in section
    assert RO("reply.answer_title", date=RO.date("2027-03-22")) in section
    assert "Răspunsul nostru." in section
    assert RO("reply.earlier") in section and "Răspuns vechi." in section


def test_a_house_without_a_notice_has_no_reply_section(site_data, tmp_path: Path) -> None:
    data_dir = _replies(tmp_path, [], {})
    html = _card(site_data, data_dir, modes.PUBLIC, "curs")
    assert _section(html) == ""
    assert RO("grade.reply_line", name="CURS") not in html


def test_quoted_reply_is_not_scanned_as_our_copy() -> None:
    from sondaje import wording

    html = '<p>Text.</p><blockquote class="reply-text">Sondajul nu este fals.</blockquote>'
    assert not wording.load().scan(html, html=True)
    assert wording.load().scan("<p>Sondajul nu este fals.</p>", html=True)


# --- share previews (T-055) -------------------------------------------------------------------


def _shares(site_data, mode: str = modes.PUBLIC, origin: str = ORIGIN, grades: bool = True):
    builder = SiteBuilder(site_data, RO, config=_config(mode, origin))
    builder.grade_previews = grades
    with real_scope():
        return {p.route: p.share for p in builder.pages() if p.share is not None}


def test_prelaunch_writes_the_images_but_links_none(prelaunch: Path) -> None:
    """ADR-0019 D4: the images exist for T-054 to review; no page links them or shares."""
    for path, text in _html(prelaunch):
        assert "og.png" not in text and "/assets/share.js" not in text, path
    for route in (
        routes.pollster("curs"),
        routes.heatmap("final"),
        routes.compare("curs", "sociopol"),
    ):
        assert not check.image_issues(prelaunch / route.strip("/") / previews.IMAGE_NAME)
    assert not check.image_issues(prelaunch / previews.IMAGE_NAME)


def test_public_pages_carry_the_og_tags_and_their_own_image(public) -> None:
    """sharing.md §8.5 on every public page; the shareable ones link their own og.png."""
    site, _, result = public
    shareable = 0
    for route in result.canonical:
        page = check.parse(site, site / Path(*routes.output_path(route).parts))
        for tag in check.OG_TAGS:
            assert page.meta.get(tag), (route, tag)
        assert page.meta["og:url"] == page.canonical == f"{ORIGIN}{route}"
        assert page.meta["twitter:card"] == "summary_large_image"
        if previews.parse(route) is not None:
            shareable += 1
            assert page.meta["og:image"] == f"{ORIGIN}{route}og.png?v={VERSION}"
            assert page.share_control, route
            assert not check.image_issues(site / route.strip("/") / previews.IMAGE_NAME)
        else:
            assert page.meta["og:image"] == f"{ORIGIN}/og.png?v={VERSION}"
            assert not page.share_control, route
    assert shareable == len(result.canonical) - 7  # home, 3 indexes, methodology, sources, about
    assert result.images is not None and result.images.images == shareable + 1
    assert result.images.largest <= og.MAX_BYTES


def test_every_preview_carries_the_caveat_band(site_data) -> None:
    """sharing.md §7: C1 next to every number, C2, C3, C4 and C5 on every page preview."""
    date = RO("caveat_band.data_date", date=RO.date("2026-12-02"))
    method = RO("caveat_band.method", m_id="")
    for route, share in _shares(site_data).items():
        image = share.image
        expected = route if share.shareable else routes.HOME
        assert image.state and image.url == f"{ORIGIN}{expected}", route
        assert image.footer.startswith(date), route
        if share.shareable:
            assert image.baseline and method in image.footer, route
            assert not image.number or image.c1, route


def test_pooled_previews_never_use_the_peer_baseline(site_data) -> None:
    """ADR-0016: a pooled m is a deviation from the result; the peer wording would be false."""
    peers = [
        RO("caveat_band.baseline_peers_campaign"),
        RO("preview.og_baseline_peers_campaign"),
        "celorlalte institute",
        "celelalte institute",
    ]
    pooled = [
        s
        for route, s in _shares(site_data).items()
        if f"/{routes.SCOPE_ALL_KEYWORD}/" in route or route == routes.heatmap("final")
    ]
    assert len(pooled) > 30
    for share in pooled:
        assert share.contract.reference == previews.RESULT_ALL
        assert share.image.baseline.startswith(
            RO("caveat_band.baseline_result", scope="")[:20]
        ) or share.image.baseline == RO("preview.og_baseline_annulled")
        text = share.scan_text()
        assert not any(p in text for p in peers), (share.route, text)


def test_a_metric_without_an_interval_never_shows_one(site_data) -> None:
    """Final-poll errors and house effects have no interval: the "no interval" state, no drawn
    whisker, and a sensitivity range only with the words that say it is not an interval."""
    no_interval = RO("caveat_band.no_interval")
    sensitivity = RO("preview.metric_peers_final", house="", party="", value="", low="", high="")
    sensitivity = sensitivity.split("(", 1)[1].split(":", 1)[0]  # "fără interval …; în analiza…"
    shares = [
        s for s in _shares(site_data).values() if s.contract.uncertainty == previews.NO_INTERVAL
    ]
    finals = [s for s in shares if isinstance(s.image.visual, og.Bar)]
    assert len(finals) > 40 and len(shares) > len(finals)
    for share in shares:
        image = share.image
        assert "90%" not in image.c1 and "interval de 90%" not in " ".join(image.text_lines())
        if isinstance(image.visual, og.Bar):
            assert image.visual.low is None and image.visual.high is None
            assert image.visual.style == "noci" and image.c1 == no_interval
        assert 'class="ci90"' not in og.preview_svg(image, RO("site.brand"))
        for line in share.scan_text().splitlines():
            if "sensibilitate" in line:
                assert sensitivity in line, line


def test_withheld_grade_previews_show_no_grade(site_data) -> None:
    """T-054 may withhold the grade from the card previews at launch (Decision 1)."""
    shown = _shares(site_data)[routes.pollster("atlasintel")]
    withheld = _shares(site_data, grades=False)[routes.pollster("atlasintel")]
    assert RO("grade.label", grade="C") in shown.scan_text()
    assert isinstance(withheld.image.visual, og.Badge) and withheld.image.visual.letter is None
    assert "Notă" not in withheld.scan_text()


def test_share_control_makes_no_request_on_page_load(public) -> None:
    """§11: plain links and a first-party script; no SDK, no request to another origin."""
    site = public[0]
    script = (site / "assets" / "share.js").read_text(encoding="utf-8")
    assert "http" not in script and "fetch(" not in script and "XMLHttpRequest" not in script
    html = _read(site, routes.finding("atlasintel", "george-simion", "pres-2025-r1", "campaign"))
    page = check.parse(
        site, site / "constatari/atlasintel/george-simion/pres-2025-r1/campanie/index.html"
    )
    assert [url for _, url in page.requests if check.THIRD_PARTY.match(url)] == []
    assert ("script", f"/assets/share.js?v={VERSION}") in page.requests
    for target in (
        "https://www.facebook.com/sharer/",
        "https://wa.me/?text=",
        "https://x.com/intent/post?",
    ):
        assert f'href="{target}' in html
    assert "default-src 'self'" in (site / "_headers").read_text(encoding="utf-8")


def test_images_have_the_same_bytes_when_rendered_again(public, site_data) -> None:
    """The build's og.png (from the cache or the pool) equals a fresh render of its SVG."""
    site = public[0]
    shares = _shares(site_data)
    for route in (
        routes.pollster("verifield"),
        routes.election("pres-2025-r2"),
        routes.heatmap("campaign", "parl-2024-cd"),
        routes.compare("atlasintel", "curs"),
        routes.finding("curs", "aur", "parl-2024-cd", "campaign"),
    ):
        fresh = og.rasterise(og.preview_svg(shares[route].image, RO("site.brand")))
        assert (site / route.strip("/") / previews.IMAGE_NAME).read_bytes() == fresh, route


def test_site_check_finds_share_problems(public, tmp_path: Path) -> None:
    site = tmp_path / "site"
    shutil.copytree(public[0], site)
    (site / "institute" / "curs" / "og.png").unlink()
    small = og.rasterise('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>')
    (site / "alegeri" / "pres-2025-r1" / "og.png").write_bytes(small)
    page = site / "institute" / "index.html"
    text = page.read_text(encoding="utf-8")
    text = text.replace("</main>", '<a href="/comparatie/sociopol/curs/">x</a></main>')
    text = text.replace('<meta name="twitter:card" content="summary_large_image">\n', "")
    text = text.replace(
        'property="og:title" content="', 'property="og:title" content="Manipulare: '
    )
    page.write_text(text, encoding="utf-8")
    report = check.check_site(site, modes.PUBLIC, ORIGIN)
    details = [str(i) for i in report.issues]
    assert any("/institute/curs/" in d and "og.png missing" in d for d in details), details
    assert any("10x10" in d for d in details), details
    assert any("[canonical]" in d and "/comparatie/sociopol/curs/" in d for d in details)
    assert any("no twitter:card" in d for d in details)
    assert any("[wording]" in d for d in details)


def test_site_check_finds_a_share_control_in_prelaunch(prelaunch: Path, tmp_path: Path) -> None:
    site = tmp_path / "site"
    shutil.copytree(prelaunch, site)
    page = site / "institute" / "curs" / "index.html"
    text = page.read_text(encoding="utf-8")
    page.write_text(
        text.replace("</main>", "<div data-share-control></div></main>"), encoding="utf-8"
    )
    report = check.check_site(site, modes.PRELAUNCH)
    assert [str(i) for i in report.issues] == [
        "[mode] /institute/curs/: pre-launch page with a share control"
    ]


def test_real_previews_pass_the_wording_scan(real_pipeline: RealPipeline, site_data) -> None:
    """og:title, og:description, captions and the text of every og.png (T-054 stage 2 reuses
    this source)."""
    settings = LetterSettings(real_pipeline.build_dir, DATA, dt.date(2026, 12, 7), VERSION)
    texts = list(preview_texts(settings))
    filled = [t for t in texts if not t.placeholders]
    shareable = sum(s.shareable for s in _shares(site_data).values())
    assert len(filled) == shareable + 1  # every shareable page and the generic preview
    issues = Checker().run(texts)
    assert not issues, "\n".join(str(i) for i in issues[:10])


def test_annulled_round_previews_name_it_and_carry_the_notice(site_data) -> None:
    """ADR-0020: the election name says "(anulat)", C3 names the official vote count, and the
    description carries the caveat-band notice; a long hedged headline takes three lines."""
    shares = _shares(site_data)
    routes_ = [
        routes.election("pres-2024-r1"),
        routes.heatmap("campaign", "pres-2024-r1"),
        routes.finding("atlasintel", "calin-georgescu", "pres-2024-r1", "campaign"),
        routes.finding("atlasintel", "cristian-diaconescu", "pres-2024-r1", "final"),
    ]
    for route in routes_:
        share = shares[route]
        assert "(anulat)" in share.image.headlines[0] + share.title, route
        assert RO("caveat_band.annulled") in share.description, route
        og.preview_svg(share.image, RO("site.brand"))  # never fails the build
    for route in (routes_[0], *routes_[2:]):
        assert shares[route].image.baseline == RO("preview.og_baseline_annulled"), route
    long = shares[routes_[2]].image
    lines, size, _ = og.headline_layout(long.headlines)
    assert len(lines) == 3 and size == og.HEADLINE_SIZES[-1]
    assert " ".join(lines) == long.headlines[0]
    assert long.c1.startswith("interval de 90%") and long.low_certainty

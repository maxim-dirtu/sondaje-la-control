"""The page ``/pentru-jurnalisti/`` (T-057; sharing.md §12) and its changelog section.

The page is rendered from the session's real pipeline in both modes; its internal links are
checked with the whole site by ``test_site_public.test_site_check_passes_on_both_modes``.
"""

import dataclasses
import datetime as dt
from pathlib import Path

import pytest

from conftest import RealPipeline, real_scope
from sondaje import changelog, wording
from sondaje.schema import CHANGES
from sondaje.site import modes, routes
from sondaje.site.build import environment
from sondaje.site.data import load_site_data
from sondaje.site.fmt import Locale
from sondaje.site.modes import SiteConfig
from sondaje.site.pages import SiteBuilder

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA = REPO_ROOT / "data"
VERSION = "2026-12-02.abc1234"
RO = Locale.load()


@pytest.fixture(scope="module")
def site_data(real_pipeline: RealPipeline):
    with real_scope():
        return load_site_data(real_pipeline.build_dir, DATA)


def _render(site_data, mode: str, data_dir: Path = DATA) -> str:
    config = SiteConfig(
        mode=mode, data_date="2026-12-02", data_version=VERSION, generated=dt.date(2026, 12, 7)
    )
    builder = SiteBuilder(dataclasses.replace(site_data, data_dir=data_dir), RO, config=config)
    page = builder.journalists()
    return environment().get_template(page.template).render(**page.context)


@pytest.mark.parametrize("mode", modes.MODES)
def test_the_page_covers_every_point_of_the_scope(site_data, mode: str) -> None:
    html = _render(site_data, mode)
    for anchor in routes.JOURNALIST_ANCHORS:
        assert f'id="{anchor}"' in html, anchor
    for key in (
        "journalists.cite_title",
        "journalists.licence_not_title",
        "journalists.stable_title",
        "journalists.report_title",
        "journalists.reply_title",
        "journalists.changes_title",
        "journalists.contact_title",
        "reuse.embed_later",
    ):
        assert RO(key) in html, key
    assert RO("journalists.how_correct", days=changelog.CORRECTION_DAYS) in html
    for href in (
        routes.NEW_ISSUE_URL,
        routes.ISSUES_URL,
        routes.repository_file("docs/RIGHT_OF_REPLY.md"),
        routes.repository_file("LICENSE-DATA"),
        routes.repository_tree("abc1234"),
        routes.METHODOLOGY,
    ):
        assert f'href="{href}"' in html, href
    assert 'id="modificari-launch"' in html
    assert ("data-prelaunch-note" in html) == (mode == modes.PRELAUNCH)
    assert not wording.load().scan(html, html=True)


def _changes(tmp_path: Path, rows: list[str]) -> Path:
    (tmp_path / "changelog").mkdir(parents=True)
    (tmp_path / "changelog" / CHANGES.filename).write_text(
        ",".join(CHANGES.header) + "\n" + "".join(r + "\n" for r in rows), encoding="utf-8"
    )
    return tmp_path


def _row(change_id: str, change_type: str, published: str = "", version: str = "") -> str:
    summary = f"Rezumat {change_id}."
    pages, provenance = "/institute/curs/", "u,other,d,true,"
    return f"{change_id},{published},{version},{change_type},{summary},{pages},{provenance}"


def test_changes_are_listed_newest_first_with_their_version(site_data, tmp_path: Path) -> None:
    data_dir = _changes(
        tmp_path,
        [
            _row("launch", "launch", "2027-01-30", "2027-01-28.1234567"),
            _row("2027-02-fix", "correction"),
        ],
    )
    public = _render(site_data, modes.PUBLIC, data_dir)
    table = public.split('id="modificari"', 1)[1].split("</table>", 1)[0]
    assert table.index("Rezumat 2027-02-fix.") < table.index("Rezumat launch.")
    assert RO("changelog.type_correction") in table and RO("changelog.type_launch") in table
    assert RO.date("2027-01-30") in table
    assert f'href="{routes.repository_tree("1234567")}"' in table
    # A pending entry goes online with this public build: it carries the build's own version.
    assert RO("changelog.pending_public") in table and VERSION in table
    assert 'href="/institute/curs/"' in table
    prelaunch = _render(site_data, modes.PRELAUNCH, data_dir)
    assert RO("changelog.pending") in prelaunch.split('id="modificari"', 1)[1]


def test_an_absent_changelog_shows_no_table(site_data, tmp_path: Path) -> None:
    html = _render(site_data, modes.PUBLIC, tmp_path)
    assert RO("journalists.changes_none") in html and "table--changes" not in html

"""Checks of a built site, run before every upload (ADR-0019 D3 step 5, sharing.md §14 point 11).

``uv run sondaje site-check --mode prelaunch|public`` reads ``build/site/`` and reports:

- **links:** every root-relative ``href`` and ``src`` resolves to a file of the build;
- **no third-party request:** no page or stylesheet loads anything from another origin
  (``src``, ``<link href>``, ``srcset``, CSS ``url()`` and ``@import``); links that the reader
  follows (``<a href>``) are allowed. The ``_headers`` CSP (``default-src 'self'``) enforces it on
  the host as well;
- **CSP compatibility:** no inline ``style`` attribute, no inline script, no event-handler
  attribute (ADR-0019 D8);
- **the mode:** pre-launch pages carry ``noindex, nofollow`` and the banner, no ``og:`` tag, no
  sitemap, ``robots.txt`` disallows all; public pages carry no banner and no "uz intern", a
  canonical URL on the origin, and every canonical page is in ``sitemap.xml``;
- **host limits:** files, static redirects and header rules (:mod:`sondaje.site.host`);
- **accessibility (automated part of WCAG 2.1 AA):** ``lang``, a title, one ``h1`` and no skipped
  heading level, text alternatives, link and button names, unique ids, a skip link, data tables
  with header cells, zoom not disabled, and the contrast of the colour tokens (1.4.3, 1.4.11);
- **performance budget per page type:** the HTML, CSS and script bytes a first visit downloads,
  gzip compressed as the host serves them (:data:`BUDGETS`);
- **share previews (sharing.md §14 point 11, T-055):** in public mode every page carries the
  ``og:*`` and ``twitter:card`` tags of §8.5, with ``og:url`` equal to its canonical URL and an
  ``og:image`` on the origin, keyed by ``?v=``, that exists; every shareable page has its own
  ``og.png`` (in both modes), 1200 x 630 and at most 300 KB, and, in public mode only, the share
  control; no page links to a non-canonical comparison URL (§5); the ``og:`` text passes the
  excluded-words scan (``excluded_words.toml``). In pre-launch mode there is no ``og:`` tag, no
  share control and no share script.

Nothing is sent anywhere: the checks read the files on disk.
"""

import argparse
import gzip
import re
import struct
import sys
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import TYPE_CHECKING

from sondaje import wording
from sondaje.site import host, og, previews, routes
from sondaje.site.fmt import Locale
from sondaje.site.modes import DEFAULT_MODE, DEFAULT_ORIGIN, MODES, PUBLIC, check_origin

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

BUDGETS: dict[str, int] = {
    "home": 30_000,
    "index": 30_000,
    "pollster": 50_000,
    "election": 45_000,
    "heatmap": 25_000,
    "finding": 30_000,
    "comparison": 25_000,
    "methodology": 35_000,
    "sources": 40_000,
    "other": 20_000,
}
"""Bytes a first visit downloads per page type: the gzip-compressed HTML plus the three
stylesheets (no font, image or script is loaded by the pages, except ``/assets/404.js`` on the
404 page). Each budget is about 1.5 times the largest page of its type on the MVP data
(2026-12-07), and at most 50 KB, about 1 s on a slow 3G link (400 kbit/s); T-052 Log."""
CONTRAST_TEXT = 4.5
CONTRAST_GRAPHIC = 3.0
TEXT_PAIRS: tuple[tuple[str, str], ...] = (
    *(
        (text, bg)
        for text in (
            "--color-text",
            "--color-text-muted",
            "--color-text-subtle",
            "--color-over-strong",
            "--color-under-strong",
        )
        for bg in ("--color-bg", "--color-surface", "--color-surface-sunken")
    ),
    ("--color-notice-text", "--color-notice-bg"),
    *(("--color-text", f"--heat-{side}-{n}") for side in ("over", "under") for n in (1, 2, 3)),
    *(("#ffffff", f"--heat-{side}-{n}") for side in ("over", "under") for n in (4, 5)),
)
"""Text colours on the backgrounds the design system puts them on (tokens.css)."""
GRAPHIC_PAIRS: tuple[tuple[str, str], ...] = (
    ("--color-over", "--color-surface"),
    ("--color-under", "--color-surface"),
    ("--color-market", "--color-surface"),
    ("--color-focus", "--color-surface"),
)
"""Graphic objects and the focus ring on the chart surface (WCAG 1.4.11)."""

THIRD_PARTY = re.compile(r"^(?:[a-z][a-z0-9+.-]*:)?//", re.IGNORECASE)
CSS_URL = re.compile(r"""url\(\s*['"]?([^'")]+)['"]?\s*\)|@import\s+['"]([^'"]+)['"]""")
VOID = frozenset({"br", "img", "input", "meta", "link", "hr", "wbr", "source", "col", "area"})


@dataclass(frozen=True)
class Issue:
    check: str
    where: str
    detail: str

    def __str__(self) -> str:
        return f"[{self.check}] {self.where}: {self.detail}"


@dataclass
class Page:
    """What the checks need from one HTML file."""

    path: Path
    route: str
    lang: str = ""
    title: str = ""
    robots: str = ""
    canonical: str = ""
    viewport: str = ""
    og: list[str] = field(default_factory=list)
    meta: dict[str, str] = field(default_factory=dict)
    """``og:*``, ``twitter:*``, ``article:*`` and ``description`` contents."""
    share_control: bool = False
    headings: list[int] = field(default_factory=list)
    ids: list[str] = field(default_factory=list)
    requests: list[tuple[str, str]] = field(default_factory=list)
    """(tag/attribute, URL) of every resource the page loads."""
    anchors: list[str] = field(default_factory=list)
    styles: int = 0
    inline_scripts: int = 0
    handlers: list[str] = field(default_factory=list)
    unnamed: list[str] = field(default_factory=list)
    tables_without_th: int = 0
    skip_link: bool = False
    classes: set[str] = field(default_factory=set)
    text: list[str] = field(default_factory=list)


class _Parser(HTMLParser):
    def __init__(self, page: Page) -> None:
        super().__init__(convert_charrefs=True)
        self.page = page
        self.stack: list[dict] = []
        self.in_title = False
        self.tables: list[bool] = []
        self.hidden_depth = 0

    def _named(self, tag: str, attrs: dict[str, str | None]) -> dict:
        return {"tag": tag, "attrs": attrs, "text": [], "named": bool(attrs.get("aria-label"))}

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs_list)
        page = self.page
        if attrs.get("id"):
            page.ids.append(str(attrs["id"]))
        if "data-share-control" in attrs:
            page.share_control = True
        page.classes.update((attrs.get("class") or "").split())
        if "style" in attrs:
            page.styles += 1
        page.handlers += [k for k in attrs if k.startswith("on")]
        if tag == "html":
            page.lang = attrs.get("lang") or ""
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            name = (attrs.get("name") or "").lower()
            prop = (attrs.get("property") or "").lower()
            if name == "robots":
                page.robots = attrs.get("content") or ""
            elif name == "viewport":
                page.viewport = attrs.get("content") or ""
            if prop.startswith("og:") or name.startswith("twitter:"):
                page.og.append(prop or name)
            if prop.startswith(("og:", "article:")) or name.startswith("twitter:"):
                page.meta[prop or name] = attrs.get("content") or ""
            elif name == "description":
                page.meta[name] = attrs.get("content") or ""
        elif tag == "link":
            rel = (attrs.get("rel") or "").lower().split()
            if "canonical" in rel:
                page.canonical = attrs.get("href") or ""
            elif attrs.get("href"):
                page.requests.append(("link", str(attrs["href"])))
        elif tag == "script":
            if attrs.get("src"):
                page.requests.append(("script", str(attrs["src"])))
            else:
                page.inline_scripts += 1
        elif tag in ("img", "source", "iframe", "embed", "audio", "video", "track", "object"):
            for key in ("src", "data", "poster"):
                if attrs.get(key):
                    page.requests.append((tag, str(attrs[key])))
            for item in (attrs.get("srcset") or "").split(","):
                if item.strip():
                    page.requests.append((tag, item.strip().split()[0]))
            if tag == "img" and "alt" not in attrs:
                page.unnamed.append("img without alt")
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            page.headings.append(int(tag[1]))
        elif tag == "table":
            self.tables.append(False)
        elif tag == "th" and self.tables:
            self.tables[-1] = True
        if tag == "a" and attrs.get("href"):
            href = str(attrs["href"])
            page.anchors.append(href)
            if href == "#continut":
                page.skip_link = True
        if tag not in VOID:
            entry = self._named(tag, attrs)
            if attrs.get("aria-hidden") == "true":
                self.hidden_depth += 1
                entry["hidden"] = True
            self.stack.append(entry)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "table" and self.tables and not self.tables.pop():
            self.page.tables_without_th += 1
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag:
                for entry in self.stack[i:]:
                    if entry.get("hidden"):
                        self.hidden_depth -= 1
                closed = self.stack[i]
                del self.stack[i:]
                self._check_name(closed)
                break

    def _check_name(self, entry: dict) -> None:
        if entry["tag"] not in ("a", "button", "summary"):
            return
        if entry["named"] or "".join(entry["text"]).strip():
            return
        self.page.unnamed.append(f"<{entry['tag']}> without a name")

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.page.title += data
        if self.hidden_depth:
            return
        for entry in self.stack:
            entry["text"].append(data)
        if data.strip():
            self.page.text.append(data)


def route_of(site: Path, path: Path) -> str:
    rel = path.relative_to(site).as_posix()
    if rel.endswith("index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def page_type(route: str) -> str:
    if route == routes.HOME:
        return "home"
    if route in (routes.POLLSTERS, routes.ELECTIONS, routes.COMPARE):
        return "index"
    for prefix, kind in (
        (routes.POLLSTERS, "pollster"),
        (routes.ELECTIONS, "election"),
        (routes.HOUSE_EFFECTS, "heatmap"),
        (routes.FINDINGS, "finding"),
        (routes.COMPARE, "comparison"),
        (routes.METHODOLOGY, "methodology"),
        (routes.SOURCES, "sources"),
    ):
        if route.startswith(prefix):
            return kind
    return "other"


def parse(site: Path, path: Path) -> Page:
    page = Page(path, route_of(site, path))
    _Parser(page).feed(path.read_text(encoding="utf-8"))
    return page


def _local(site: Path, url: str) -> Path | None:
    """The file that a root-relative URL resolves to, or None if it resolves to nothing."""
    target = url.split("#", 1)[0].split("?", 1)[0]
    if not target:
        return site
    file = site / target.lstrip("/")
    if target.endswith("/"):
        file = file / "index.html"
    return file if file.is_file() else None


def _tokens(css: str) -> dict[str, str]:
    root = css.split(":root", 1)[1].split("}", 1)[0] if ":root" in css else css
    values = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", root))
    resolved = {}
    for name, value in values.items():
        value = value.strip()
        for _ in range(5):
            ref = re.fullmatch(r"var\((--[\w-]+)\)", value)
            if not ref:
                break
            value = values.get(ref.group(1), value).strip()
        resolved[name] = value
    return resolved


def _luminance(hex_colour: str) -> float:
    value = hex_colour.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    channels = [int(value[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    a, b = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def check_contrast(tokens_css: str) -> Iterator[Issue]:
    tokens = _tokens(tokens_css)

    def colour(name: str) -> str:
        return name if name.startswith("#") else tokens[name]

    for pairs, minimum in ((TEXT_PAIRS, CONTRAST_TEXT), (GRAPHIC_PAIRS, CONTRAST_GRAPHIC)):
        for fg, bg in pairs:
            ratio = contrast(colour(fg), colour(bg))
            if ratio < minimum:
                yield Issue(
                    "a11y-contrast", "tokens.css", f"{fg} on {bg}: {ratio:.2f}:1 < {minimum}:1"
                )


@dataclass
class Report:
    issues: list[Issue] = field(default_factory=list)
    pages: int = 0
    weights: dict[str, list[tuple[int, str]]] = field(default_factory=lambda: defaultdict(list))
    css_bytes: int = 0

    def add(self, check: str, where: str, detail: str) -> None:
        self.issues.append(Issue(check, where, detail))

    def budget_table(self) -> list[tuple[str, int, int, int, str]]:
        """(page type, pages, median bytes, largest bytes, largest route)."""
        rows = []
        for kind in sorted(self.weights):
            sizes = sorted(self.weights[kind])
            median = sizes[len(sizes) // 2][0]
            largest, route = sizes[-1]
            rows.append((kind, len(sizes), median, largest, route))
        return rows


def _gzip_size(data: bytes) -> int:
    return len(gzip.compress(data, compresslevel=6, mtime=0))


OG_TAGS: tuple[str, ...] = (
    "description",
    "og:type",
    "og:site_name",
    "og:locale",
    "og:title",
    "og:description",
    "og:image",
    "og:image:width",
    "og:image:height",
    "og:image:alt",
    "twitter:card",
)
"""The tags of sharing.md §8.5 on every public page (``og:url`` too when it has a canonical)."""
SHARE_SCRIPT = "/assets/share.js"


def png_size(path: Path) -> tuple[int, int] | None:
    """(width, height) from a PNG's IHDR chunk, or None if the file is not a PNG."""
    head = path.read_bytes()[:24]
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def image_issues(path: Path) -> list[str]:
    """Why ``path`` is not a valid ``og.png`` (sharing.md §4.3, §14 point 3)."""
    if not path.is_file():
        return ["missing"]
    size = png_size(path)
    if size is None:
        return ["not a PNG"]
    problems = []
    if size != (og.WIDTH, og.HEIGHT):
        problems.append(f"{size[0]}x{size[1]}, not {og.WIDTH}x{og.HEIGHT}")
    weight = path.stat().st_size
    if weight > og.MAX_BYTES:
        problems.append(f"{weight} B > {og.MAX_BYTES} B")
    return problems


def non_canonical_comparison(url: str) -> bool:
    """A link to ``/comparatie/…`` whose IDs are not 2 to 4 unique slugs in ASCII order (§5)."""
    path = url.split("#", 1)[0].split("?", 1)[0]
    if "://" in path:
        path = "/" + path.split("://", 1)[1].partition("/")[2]
    if not path.startswith(routes.COMPARE) or path == routes.COMPARE:
        return False
    ids = [p for p in path[len(routes.COMPARE) :].split("/") if p]
    try:
        return routes.compare(*ids) != path
    except ValueError:
        return True


def _check_share(
    site: Path, page: Page, public: bool, origin: str, words: wording.ExcludedWords
) -> list[tuple[str, str]]:
    """The share checks of one page: (check, detail) for every problem."""
    out = []
    shareable = (
        page.path.name == "index.html"
        and previews.parse(page.route) is not None
        and "notice-page" not in page.classes
    )
    if shareable:
        for problem in image_issues(page.path.parent / previews.IMAGE_NAME):
            out.append(("og", f"og.png {problem}"))
    if not public:
        if page.share_control:
            out.append(("mode", "pre-launch page with a share control"))
        if any(url.split("?", 1)[0] == SHARE_SCRIPT for _, url in page.requests):
            out.append(("mode", "pre-launch page loads the share script"))
        return out
    for tag in OG_TAGS:
        if not page.meta.get(tag):
            out.append(("og", f"no {tag}"))
    if page.canonical and page.meta.get("og:url") != page.canonical:
        out.append(("og", f"og:url {page.meta.get('og:url')!r} != canonical {page.canonical!r}"))
    image = page.meta.get("og:image", "")
    if image:
        expected = f"{origin}{page.route}{previews.IMAGE_NAME}" if shareable else None
        local = image.removeprefix(origin) if image.startswith(f"{origin}/") else ""
        if not local or "?v=" not in image:
            out.append(("og", f"og:image {image!r} is not on the origin with ?v="))
        elif expected and image.split("?", 1)[0] != expected:
            out.append(("og", f"og:image {image!r} is not this page's og.png"))
        else:
            target = site / local.split("?", 1)[0].lstrip("/")
            for problem in image_issues(target):
                out.append(("og", f"og:image {problem}"))
    if shareable != page.share_control:
        out.append(
            (
                "og",
                "share control on a page that is not shareable"
                if page.share_control
                else "shareable page without the share control",
            )
        )
    text = "\n".join(page.meta.get(k, "") for k in ("og:title", "og:description", "og:image:alt"))
    for hit in words.scan(text):
        out.append(("wording", f"og text: {hit}"))
    return out


def check_site(site: Path, mode: str = DEFAULT_MODE, origin: str = DEFAULT_ORIGIN) -> Report:
    """Run every check on the built site in ``site``; return the issues and the page weights."""
    check_origin(origin)
    report = Report()
    t = Locale.load()
    public = mode == PUBLIC
    internal = t("grade.internal")
    if not (site / "index.html").is_file():
        report.add("build", str(site), "no index.html: build the site first")
        return report
    css_files = sorted((site / "assets").glob("*.css"))
    css_text = {p.name: p.read_text(encoding="utf-8") for p in css_files}
    report.css_bytes = sum(_gzip_size(p.read_bytes()) for p in css_files)
    for name, text in css_text.items():
        for match in CSS_URL.finditer(text):
            url = match.group(1) or match.group(2)
            if THIRD_PARTY.match(url):
                report.add("third-party", f"assets/{name}", url)
    if "tokens.css" in css_text:
        report.issues += list(check_contrast(css_text["tokens.css"]))
    pages = [parse(site, p) for p in sorted(site.rglob("*.html"))]
    words = wording.load()
    report.pages = len(pages)
    sitemap = (
        (site / "sitemap.xml").read_text(encoding="utf-8")
        if (site / "sitemap.xml").is_file()
        else ""
    )
    listed = set(re.findall(r"<loc>([^<]+)</loc>", sitemap))
    for page in pages:
        where = page.route
        redirect = page.robots and "refresh" in page.path.read_text(encoding="utf-8")[:600]
        for kind, url in page.requests:
            if THIRD_PARTY.match(url):
                report.add("third-party", where, f"<{kind}> {url}")
            elif url.startswith("/") and _local(site, url) is None:
                report.add("links", where, f"<{kind}> {url} does not resolve")
        for href in page.anchors:
            if href.startswith("/") and _local(site, href) is None:
                report.add("links", where, f"{href} does not resolve")
            if non_canonical_comparison(href):
                report.add("canonical", where, f"link to a non-canonical comparison {href}")
        if page.styles:
            report.add("csp", where, f"{page.styles} inline style attributes")
        if page.inline_scripts:
            report.add("csp", where, f"{page.inline_scripts} inline scripts")
        if page.handlers:
            report.add("csp", where, f"event handler attributes {sorted(set(page.handlers))}")
        notice = "noindex" in page.robots and public
        if redirect:
            continue
        for check, detail in _check_share(site, page, public, origin, words):
            report.add(check, where, detail)
        # --- the mode
        if not public:
            if page.robots != host.NOINDEX_ALL:
                report.add("mode", where, f"pre-launch page without robots {host.NOINDEX_ALL!r}")
            if page.og:
                report.add("mode", where, f"pre-launch page with {page.og[0]}")
        else:
            if "prototype-bar" in page.classes:
                report.add("mode", where, "public page with the pre-launch banner")
            if any(internal in text for text in page.text):
                report.add("mode", where, f"public page with {internal!r}")
            if not notice and page.path.name == "index.html":
                expected = f"{origin}{page.route}"
                if page.canonical != expected:
                    report.add("mode", where, f"canonical {page.canonical!r} != {expected!r}")
                if expected not in listed:
                    report.add("mode", where, "canonical page missing from sitemap.xml")
        if (
            page.path.name == "index.html"
            and not page.canonical
            and not notice
            and "placeholder" not in page.classes
        ):
            report.add("canonical", where, "no <link rel=canonical>")
        # --- accessibility (automated part)
        if not page.lang:
            report.add("a11y", where, "no lang on <html> (3.1.1)")
        if not page.title.strip():
            report.add("a11y", where, "empty <title> (2.4.2)")
        if page.headings.count(1) != 1:
            report.add("a11y", where, f"{page.headings.count(1)} h1 elements (1.3.1)")
        for before, after in zip(page.headings, page.headings[1:], strict=False):
            if after > before + 1:
                report.add("a11y", where, f"heading level skipped: h{before} then h{after} (1.3.1)")
                break
        duplicates = sorted({i for i in page.ids if page.ids.count(i) > 1})
        if duplicates:
            report.add("a11y", where, f"duplicate ids {duplicates[:5]} (4.1.1)")
        for problem in sorted(set(page.unnamed)):
            report.add("a11y", where, f"{problem} (1.1.1, 2.4.4, 4.1.2)")
        if page.tables_without_th:
            report.add(
                "a11y", where, f"{page.tables_without_th} tables without header cells (1.3.1)"
            )
        if "user-scalable=no" in page.viewport or "maximum-scale=1" in page.viewport:
            report.add("a11y", where, "zoom disabled (1.4.4)")
        if (
            page.path.name == "index.html"
            and not page.skip_link
            and "placeholder" not in page.classes
        ):
            report.add("a11y", where, "no skip link to #continut (2.4.1)")
        # --- weight
        scripts = [
            _local(site, url) for kind, url in page.requests if kind == "script" and url[:1] == "/"
        ]
        weight = (
            _gzip_size(page.path.read_bytes())
            + report.css_bytes
            + sum(_gzip_size(p.read_bytes()) for p in scripts if p is not None)
        )
        report.weights[page_type(page.route)].append((weight, page.route))
    for kind, sizes in report.weights.items():
        budget = BUDGETS.get(kind, BUDGETS["other"])
        for weight, route in sizes:
            if weight > budget:
                report.add("budget", route, f"{weight} B > {budget} B ({kind})")
    _check_host_files(site, public, report)
    return report


def _check_host_files(site: Path, public: bool, report: Report) -> None:
    files = sum(1 for p in site.rglob("*") if p.is_file())
    if files > host.MAX_FILES:
        report.add("host", str(site), f"{files} files > {host.MAX_FILES}")
    redirects = site / "_redirects"
    if redirects.is_file():
        lines = [
            line for line in redirects.read_text(encoding="utf-8").splitlines() if line.strip()
        ]
        if len(lines) > host.MAX_REDIRECTS:
            report.add("host", "_redirects", f"{len(lines)} rules > {host.MAX_REDIRECTS}")
        for line in lines:
            _source, target, code = line.split()
            if code != "301" or _local(site, target) is None:
                report.add("host", "_redirects", f"bad rule {line!r}")
    headers = site / "_headers"
    if not headers.is_file():
        report.add("host", "_headers", "missing")
    else:
        text = headers.read_text(encoding="utf-8")
        patterns = [line for line in text.splitlines() if line and not line.startswith(" ")]
        if len(patterns) != len(set(patterns)):
            report.add("host", "_headers", "a pattern appears twice (wrangler keeps only the last)")
        if "default-src 'self'" not in text:
            report.add("third-party", "_headers", "no Content-Security-Policy default-src 'self'")
        if "unsafe-inline" in text:
            report.add("csp", "_headers", "the CSP allows 'unsafe-inline'")
        robots_header = f"X-Robots-Tag: {host.NOINDEX_ALL}" in text
        if robots_header == public:
            report.add("mode", "_headers", "X-Robots-Tag does not match the mode")
    if not (site / "404.html").is_file():
        report.add("host", "404.html", "missing: the host would answer unknown paths with 200")
    robots_txt = (
        (site / "robots.txt").read_text(encoding="utf-8") if (site / "robots.txt").is_file() else ""
    )
    if public != ("Allow: /" in robots_txt) or (not public and "Disallow: /" not in robots_txt):
        report.add("mode", "robots.txt", "does not match the mode")
    if public != (site / "sitemap.xml").is_file():
        report.add("mode", "sitemap.xml", "present in pre-launch mode" if not public else "missing")


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "site-check",
        help="Check a built site before an upload: links, third parties, mode, a11y, budgets.",
        description=(
            "Read the built site (default build/site) and check: internal links; no request to "
            "a third party; no inline style or script (CSP); the pre-launch or public mode; host "
            "limits; the automated part of WCAG 2.1 AA; the weight budget per page type. Exit 1 "
            "on any issue (T-052, ADR-0019 D3 step 5)."
        ),
    )
    parser.add_argument("--site", type=Path, default=Path("build") / "site")
    parser.add_argument("--mode", choices=MODES, default=DEFAULT_MODE)
    parser.add_argument("--origin", default=DEFAULT_ORIGIN)
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    report = check_site(args.site, args.mode, args.origin)
    out = sys.stdout
    out.write(f"site-check: {report.pages} HTML files in {args.site} ({args.mode} mode)\n")
    out.write(f"stylesheets: {report.css_bytes} B gzip, loaded by every page\n")
    out.write("page type      pages  median B  largest B  budget B  largest page\n")
    for kind, n, median, largest, route in report.budget_table():
        budget = BUDGETS.get(kind, BUDGETS["other"])
        out.write(f"{kind:<14} {n:>5} {median:>9} {largest:>10} {budget:>9}  {route}\n")
    for issue in report.issues:
        out.write(f"{issue}\n")
    out.write(f"{len(report.issues)} issues\n")
    return 1 if report.issues else 0

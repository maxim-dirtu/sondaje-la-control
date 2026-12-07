"""Build the site from the pipeline output, in pre-launch or public mode, and serve it locally.

``uv run sondaje site`` runs the pipeline into ``build/`` and writes the site to ``build/site/``
(T-030); ``--mode prelaunch|public`` and ``--origin`` select the build of ADR-0019 D1 and D4
(:mod:`sondaje.site.modes`); ``--placeholder`` writes the one-page production placeholder that
stays online until the launch (ADR-0019 D3); ``--serve`` serves the result at
http://127.0.0.1:8000/ with the 404 page for unknown paths, as the host does.

Besides the pages, the build writes the host files of ADR-0019 D8 (``_redirects``, ``_headers``,
``404.html``, :mod:`sondaje.site.host`), ``robots.txt`` and, in public mode, ``sitemap.xml``; it
reads the route ledger (:mod:`sondaje.site.ledger`) and writes a notice page for every published
route that ``build/`` no longer produces.
"""

import argparse
import contextlib
import datetime as dt
import functools
import http.server
import shutil
import sys
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape

from sondaje.site import host, ledger, og, previews, routes
from sondaje.site.data import PipelineError, load_site_data, run_pipeline
from sondaje.site.fmt import Locale
from sondaje.site.modes import (
    DEFAULT_MODE,
    DEFAULT_ORIGIN,
    MODES,
    PRELAUNCH,
    ModeError,
    SiteConfig,
    resolve,
)
from sondaje.site.pages import Page, SiteBuilder
from sondaje.site.public_pages import NOT_FOUND_FILE

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

DESIGN_FILES: tuple[str, ...] = ("tokens.css", "components.css")
"""The T-031 design system, copied unchanged from ``docs/ux/mockups/`` (ADR-0009)."""
DEFAULT_DESIGN_DIR = Path("docs") / "ux" / "mockups"
STATIC_FILES: tuple[str, ...] = ("site.css", "404.js", "share.js")
"""Files of ``src/sondaje/site/static/`` served from ``/assets/``."""
HOST_FILES: tuple[str, ...] = ("_redirects", "_headers", "robots.txt")


@dataclass
class SiteBuild:
    """What a build wrote: every file, the canonical routes, and the notice pages."""

    output: Path
    config: SiteConfig
    pages: list[Path] = field(default_factory=list)
    canonical: list[str] = field(default_factory=list)
    retired: list[str] = field(default_factory=list)
    recorded: list[str] = field(default_factory=list)
    images: og.RenderStats | None = None

    def __len__(self) -> int:
        return len(self.pages)


def environment() -> Environment:
    env = Environment(
        loader=PackageLoader("sondaje.site", "templates"),
        autoescape=select_autoescape(["html", "j2"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return env


def page_file(page: Page) -> Path:
    """The file, relative to the site root, that serves ``page``."""
    return Path(page.file) if page.file else Path(*routes.output_path(page.route).parts)


def render_pages(pages: list[Page], output: Path) -> list[Path]:
    env = environment()
    written = []
    for page in pages:
        template = env.get_template(page.template)
        html = template.render(**page.context)
        path = output / page_file(page)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8", newline="\n")
        written.append(path)
    return written


def copy_assets(output: Path, design_dir: Path) -> None:
    assets = output / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for name in DESIGN_FILES:
        source = design_dir / name
        if not source.exists():
            raise FileNotFoundError(f"design file not found: {source} (see --design-dir)")
        shutil.copyfile(source, assets / name)
    static = resources.files("sondaje.site").joinpath("static")
    for name in STATIC_FILES:
        text = static.joinpath(name).read_text("utf-8")
        (assets / name).write_text(text, encoding="utf-8", newline="\n")


def _write(output: Path, name: str, text: str) -> None:
    (output / name).write_text(text, encoding="utf-8", newline="\n")


def _fresh(output: Path) -> None:
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)


def _check_file_count(output: Path) -> None:
    count = sum(1 for p in output.rglob("*") if p.is_file())
    if count > host.MAX_FILES:
        raise host.HostLimitError(f"{count} files; the host allows {host.MAX_FILES}")


def build_placeholder(
    output: Path, *, design_dir: Path = DEFAULT_DESIGN_DIR, config: SiteConfig | None = None
) -> SiteBuild:
    """The one-page production placeholder ("coming soon", ``noindex``) of ADR-0019 D3.

    It needs no ``build/``: every path answers with the same page (``index.html`` and
    ``404.html``), ``robots.txt`` disallows everything, and ``_headers`` is the pre-launch one.
    """
    config = config or SiteConfig()
    if config.public:
        raise ModeError("the placeholder is a pre-launch page; build it with --mode prelaunch")
    _fresh(output)
    copy_assets(output, design_dir)
    template = environment().get_template("placeholder.html.j2")
    html = template.render(t=Locale.load(), asset_version=config.data_version or "placeholder")
    written = []
    for name in ("index.html", NOT_FOUND_FILE):
        _write(output, name, html)
        written.append(output / name)
    _write(output, "_headers", host.headers(config))
    _write(output, "robots.txt", host.robots(config))
    return SiteBuild(output, config, pages=written)


def build_site(
    build_dir: Path,
    data_dir: Path,
    output: Path,
    *,
    design_dir: Path = DEFAULT_DESIGN_DIR,
    generated: dt.date | None = None,
    fixtures: bool = False,
    config: SiteConfig | None = None,
    ledger_path: Path | None = None,
    record_routes: bool = False,
    images: bool = True,
    image_cache: Path | None = None,
    grade_previews: bool = True,
) -> SiteBuild:
    """Render every page from the pipeline output in ``build_dir``; return what was written.

    ``config`` sets the mode, the origin and the data version (default: a pre-launch build
    without a data version, for tests). ``ledger_path`` is the route ledger; with
    ``record_routes`` the canonical routes of this build are added to it after the build.
    ``images`` writes the ``og.png`` of every shareable page and the generic one (in both modes:
    pre-launch pages do not link them, T-054 reviews them); ``image_cache`` reuses the PNG of an
    unchanged SVG; ``grade_previews=False`` withholds the grade from the card previews (T-055).
    """
    config = config or SiteConfig(generated=generated or dt.date.today())
    data = load_site_data(build_dir, data_dir)
    builder = SiteBuilder(data, Locale.load(), fixtures=fixtures, config=config)
    builder.grade_previews = grade_previews
    pages = list(builder.pages())
    canonical = [p.route for p in pages if p.sitemap]
    published = ledger.read(ledger_path) if ledger_path is not None else []
    if config.public and not record_routes:
        missing = ledger.unrecorded(published, canonical)
        if missing:
            raise ModeError(
                f"{len(missing)} routes of this public build are not in the route ledger "
                f"{ledger_path} (first: {missing[0]}); run `sondaje site --mode public "
                "--record-routes`, commit the ledger, and build again"
            )
    retired = ledger.retired(published, canonical)
    pages += [builder.retired(route) for route in retired]
    pages.append(builder.not_found())
    _fresh(output)
    copy_assets(output, design_dir)
    written = render_pages(pages, output)
    stats = None
    if images:
        shares = [p.share for p in pages if p.share is not None]
        jobs = previews.image_jobs(shares, output, builder.t("site.brand"))
        stats = og.render_images(jobs, image_cache)
    directories = [p.route for p in pages if p.file is None]
    _write(output, "_redirects", host.redirects(directories))
    _write(output, "_headers", host.headers(config))
    _write(output, "robots.txt", host.robots(config))
    if config.public:
        _write(output, "sitemap.xml", host.sitemap(config, canonical))
    _check_file_count(output)
    recorded = ledger.record(ledger_path, canonical) if record_routes and ledger_path else []
    return SiteBuild(output, config, written, canonical, retired, recorded, stats)


class _Handler(http.server.SimpleHTTPRequestHandler):
    """Serves ``404.html`` with status 404 for an unknown path, as the host does (D8)."""

    def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
        page = Path(self.directory) / NOT_FOUND_FILE
        if code == 404 and page.is_file():
            body = page.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)


def serve(directory: Path, host_name: str, port: int) -> None:
    handler = functools.partial(_Handler, directory=str(directory))
    with http.server.ThreadingHTTPServer((host_name, port), handler) as server:
        sys.stdout.write(f"serving {directory} at http://{host_name}:{port}/ (Ctrl+C to stop)\n")
        sys.stdout.flush()
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "site",
        help="Build the site from the pipeline output, pre-launch or public (T-030, T-052).",
        description=(
            "Run the metric commands of `sondaje pipeline` into the build directory (unless "
            "--skip-pipeline), then render the site as static HTML from their CSV output, with "
            "the host files (_redirects, _headers, 404.html, robots.txt, and sitemap.xml in "
            "public mode). The site computes no metric. --mode prelaunch (the default) builds "
            "the invitation-only preview; --mode public the launched site (ADR-0019 D4). With "
            "--serve, also serve it locally."
        ),
    )
    parser.add_argument(
        "--mode",
        choices=MODES,
        default=DEFAULT_MODE,
        help=f"build mode (default: {DEFAULT_MODE}; public refuses a dirty work tree)",
    )
    parser.add_argument(
        "--origin",
        default=DEFAULT_ORIGIN,
        help=f"public origin for canonical URLs and the sitemap (default: {DEFAULT_ORIGIN})",
    )
    parser.add_argument(
        "--placeholder",
        action="store_true",
        help="write only the one-page production placeholder (pre-launch; needs no build/)",
    )
    parser.add_argument(
        "--ledger",
        type=Path,
        default=ledger.DEFAULT_PATH,
        help=f"route ledger (default: {ledger.DEFAULT_PATH.as_posix()})",
    )
    parser.add_argument(
        "--record-routes",
        action="store_true",
        help="add the canonical routes of this build to the route ledger (commit it after)",
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--build-dir", type=Path, default=Path("build"), help="pipeline output (default: build)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build") / "site",
        help="site directory (default: build/site)",
    )
    parser.add_argument(
        "--design-dir",
        type=Path,
        default=DEFAULT_DESIGN_DIR,
        help="directory with tokens.css and components.css (default: docs/ux/mockups)",
    )
    parser.add_argument(
        "--skip-pipeline",
        action="store_true",
        help="reuse the CSV tables already in the build directory",
    )
    parser.add_argument(
        "--image-cache",
        type=Path,
        default=Path("build") / "og-cache",
        help="cache of rendered og.png images, keyed by their SVG (default: build/og-cache)",
    )
    parser.add_argument(
        "--withhold-grade-previews",
        action="store_true",
        help="leave the grade out of the pollster-card previews (T-055 Decision 1, T-054)",
    )
    parser.add_argument("--serve", action="store_true", help="serve the site after building it")
    parser.add_argument("--host", default="127.0.0.1", help="host to serve on (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to serve on (default: 8000)")
    parser.set_defaults(handler=run)


def _config(args: argparse.Namespace) -> SiteConfig:
    """The build's :class:`SiteConfig`; a pre-launch build outside git gets no data version."""
    try:
        return resolve(args.mode, args.origin, data_dir=args.data_dir)
    except ModeError as exc:
        if args.mode != PRELAUNCH:
            raise
        sys.stderr.write(f"warning: {exc}; building without a data version\n")
        return SiteConfig(mode=args.mode, origin=args.origin)


def run(args: argparse.Namespace) -> int:
    try:
        config = _config(args)
        if args.placeholder:
            if args.mode != PRELAUNCH:
                raise ModeError("--placeholder is a pre-launch page; leave --mode prelaunch")
            result = build_placeholder(args.output, design_dir=args.design_dir, config=config)
        else:
            if not args.skip_pipeline:
                sys.stdout.write(f"running the pipeline into {args.build_dir} ...\n")
                sys.stdout.flush()
                run_pipeline(args.data_dir, args.build_dir)
            result = build_site(
                args.build_dir,
                args.data_dir,
                args.output,
                design_dir=args.design_dir,
                config=config,
                ledger_path=args.ledger,
                record_routes=args.record_routes,
                image_cache=args.image_cache,
                grade_previews=not args.withhold_grade_previews,
            )
    except (PipelineError, FileNotFoundError, ValueError, KeyError) as exc:
        # og.FitError is a ValueError: a preview text that does not fit fails the build.
        sys.stderr.write(f"error: {exc}\n")
        return 1
    sys.stdout.write(
        f"wrote {len(result.pages)} pages to {args.output} ({config.mode} mode, "
        f"data_version {config.data_version}, origin {config.origin})\n"
    )
    if result.images is not None:
        stats = result.images
        sys.stdout.write(
            f"{stats.images} og.png images ({stats.rendered} rendered, {stats.cached} from the "
            f"cache; largest {stats.largest} B)\n"
        )
    if result.retired:
        sys.stdout.write(f"notice pages for {len(result.retired)} retired routes\n")
    if result.recorded:
        sys.stdout.write(f"recorded {len(result.recorded)} new routes in {args.ledger}\n")
    if args.serve:
        serve(args.output, args.host, args.port)
    return 0

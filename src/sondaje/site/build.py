"""Render the prototype to static HTML and serve it locally.

``uv run sondaje site --serve`` runs the pipeline into ``build/``, writes the site to
``build/site/`` and serves it at http://127.0.0.1:8000/ (T-030).
"""

import argparse
import contextlib
import datetime as dt
import functools
import http.server
import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape

from sondaje.site import routes
from sondaje.site.data import PipelineError, load_site_data, run_pipeline
from sondaje.site.fmt import Locale
from sondaje.site.pages import Page, SiteBuilder

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

DESIGN_FILES: tuple[str, ...] = ("tokens.css", "components.css")
"""The T-031 design system, copied unchanged from ``docs/ux/mockups/`` (ADR-0009)."""
DEFAULT_DESIGN_DIR = Path("docs") / "ux" / "mockups"


def environment() -> Environment:
    env = Environment(
        loader=PackageLoader("sondaje.site", "templates"),
        autoescape=select_autoescape(["html", "j2"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return env


def render_pages(pages: list[Page], output: Path) -> list[Path]:
    env = environment()
    written = []
    for page in pages:
        template = env.get_template(page.template)
        html = template.render(**page.context)
        path = output / Path(*routes.output_path(page.route).parts)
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
    from importlib import resources

    css = resources.files("sondaje.site").joinpath("static", "site.css").read_text("utf-8")
    (assets / "site.css").write_text(css, encoding="utf-8", newline="\n")


def build_site(
    build_dir: Path,
    data_dir: Path,
    output: Path,
    *,
    design_dir: Path = DEFAULT_DESIGN_DIR,
    generated: dt.date | None = None,
    fixtures: bool = False,
) -> list[Path]:
    """Render every page from the pipeline output in ``build_dir``; return the files written."""
    data = load_site_data(build_dir, data_dir)
    builder = SiteBuilder(data, Locale.load(), generated=generated, fixtures=fixtures)
    pages = list(builder.pages())
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    copy_assets(output, design_dir)
    return render_pages(pages, output)


def serve(directory: Path, host: str, port: int) -> None:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    with http.server.ThreadingHTTPServer((host, port), handler) as server:
        sys.stdout.write(f"serving {directory} at http://{host}:{port}/ (Ctrl+C to stop)\n")
        sys.stdout.flush()
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "site",
        help="Build the internal prototype dashboard from the pipeline output (T-030).",
        description=(
            "Run the metric commands (prep, errors, market, relative, significance, report, "
            "campaign-accuracy) into the build directory, then render the prototype dashboard as "
            "static HTML from their CSV output. The site computes no metric. With --serve, also "
            "serve it locally."
        ),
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
    parser.add_argument("--serve", action="store_true", help="serve the site after building it")
    parser.add_argument("--host", default="127.0.0.1", help="host to serve on (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="port to serve on (default: 8000)")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    try:
        if not args.skip_pipeline:
            sys.stdout.write(f"running the pipeline into {args.build_dir} ...\n")
            sys.stdout.flush()
            run_pipeline(args.data_dir, args.build_dir)
        written = build_site(args.build_dir, args.data_dir, args.output, design_dir=args.design_dir)
    except (PipelineError, FileNotFoundError, ValueError, KeyError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    sys.stdout.write(f"wrote {len(written)} pages to {args.output}\n")
    if args.serve:
        serve(args.output, args.host, args.port)
    return 0

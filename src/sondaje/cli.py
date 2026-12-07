"""Command-line interface: the ``sondaje`` console script.

Subcommands are plugged in through :data:`COMMANDS`. To add one (e.g.
``validate`` or ``ingest-results``), write a registrar in the module that owns
the feature and append it to :data:`COMMANDS`::

    def register(subparsers: Subparsers) -> None:
        parser = subparsers.add_parser("validate", help="Validate data/ files.")
        parser.add_argument("paths", nargs="*")
        parser.set_defaults(handler=run)


    def run(args: argparse.Namespace) -> int:
        ...
        return 0  # process exit code

Handlers receive the parsed arguments and return the process exit code.
"""

import argparse
from collections.abc import Callable, Sequence

from sondaje import __version__
from sondaje.ingest.archive import register as register_archive
from sondaje.ingest.double_entry import register as register_double_entry_diff
from sondaje.ingest.extract_html import register as register_extract_html
from sondaje.ingest.extract_pdf import register as register_extract_pdf
from sondaje.ingest.results import register as register_ingest_results
from sondaje.metrics.accuracy_campaign import register as register_campaign_accuracy
from sondaje.metrics.accuracy_sensitivity import register as register_campaign_sensitivity
from sondaje.metrics.convergence import register as register_convergence
from sondaje.metrics.errors import register as register_errors
from sondaje.metrics.herding import register as register_herding
from sondaje.metrics.market import register as register_market
from sondaje.metrics.relative import register as register_relative
from sondaje.metrics.trust import register as register_trust
from sondaje.pipeline import register as register_pipeline
from sondaje.prep import register as register_prep
from sondaje.replies.command import register as register_replies
from sondaje.report import register as register_report
from sondaje.site.build import register as register_site
from sondaje.site.check import register as register_site_check
from sondaje.stats.bayes import register as register_bayes
from sondaje.stats.significance import register as register_significance
from sondaje.validation.command import register as register_validate
from sondaje.wording_scan import register as register_wording_scan

type Subparsers = argparse._SubParsersAction[argparse.ArgumentParser]
type Registrar = Callable[[Subparsers], None]
type Handler = Callable[[argparse.Namespace], int]

COMMANDS: list[Registrar] = [
    register_validate,
    register_ingest_results,
    register_archive,
    register_extract_pdf,
    register_extract_html,
    register_double_entry_diff,
    register_prep,
    register_errors,
    register_market,
    register_relative,
    register_convergence,
    register_significance,
    register_bayes,
    register_herding,
    register_campaign_accuracy,
    register_campaign_sensitivity,
    register_trust,
    register_report,
    register_pipeline,
    register_site,
    register_site_check,
    register_replies,
    register_wording_scan,
]
"""Registrars for every subcommand, in the order they appear in ``--help``."""


def build_parser(commands: Sequence[Registrar] | None = None) -> argparse.ArgumentParser:
    """Build the top-level parser and register every subcommand."""
    parser = argparse.ArgumentParser(
        prog="sondaje",
        description="Toolkit for the 'Sondaje la control' pollster case study.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    registrars = COMMANDS if commands is None else commands
    if registrars:
        subparsers = parser.add_subparsers(title="commands", dest="command", metavar="<command>")
        for register in registrars:
            register(subparsers)
    return parser


def main(argv: Sequence[str] | None = None, commands: Sequence[Registrar] | None = None) -> int:
    """Run the CLI and return the process exit code.

    Without a subcommand, the help text is printed and the exit code is 0.
    """
    parser = build_parser(commands)
    args = parser.parse_args(argv)
    handler: Handler | None = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0
    return handler(args)

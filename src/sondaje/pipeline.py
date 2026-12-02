"""The pipeline runner: every metric command that writes to ``build/``, in dependency order (T-044).

``uv run sondaje pipeline`` runs :data:`PIPELINE` step by step, each with its output directory
passed explicitly, and stops at the first failure so that no one reads a stale or missing
table. ``uv run sondaje site`` runs the same list (unless ``--skip-pipeline``). There is no
other list of commands.

Order. Every metric command reads only ``data/`` and recomputes what it needs in process; the
only command that requires other commands' tables is ``trust`` (``BUILD_INPUTS`` in
``sondaje.metrics.trust``, checked by ``tests/test_pipeline.py``), so it runs after the commands
that write them. ``report`` also gets ``--build-dir``, but only to read the optional
``bayes --sensitivity`` summary (T-046), which it checks against its own baseline. The site
reads the tables of the steps that list them in ``tables`` and is built last.
"""

import argparse
import contextlib
import io
import sys
import time
import traceback
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from sondaje.cli import Subparsers


@dataclass(frozen=True)
class PipelineStep:
    command: str
    subdir: str
    """Output directory under the build directory (the name the site and ``trust`` read)."""
    tables: tuple[str, ...] = ()
    """Tables (``<name>.csv``) the site loads from the output directory."""
    reads_build: bool = False
    """The command also reads other commands' tables: it gets ``--build-dir`` (``trust``
    requires them; ``report`` reads the optional ``bayes --sensitivity`` summary)."""
    extra_args: tuple[str, ...] = ()


PIPELINE: tuple[PipelineStep, ...] = (
    PipelineStep("prep", "prep", ("polls", "rows")),
    PipelineStep("errors", "errors", ("final_polls", "entity_errors")),
    PipelineStep("relative", "relative", ("house_effects", "relative_accuracy", "comparison_sets")),
    PipelineStep("market", "m3", ("campaign", "market", "deviations", "effects")),
    PipelineStep("significance", "significance", ("z_scores", "tests")),
    PipelineStep(
        "report",
        "report",
        (
            "rankings",
            "house_effects",
            "rank_stability",
            "he_stability",
            "che_stability",
            "coverage",
            "inventory",
        ),
        reads_build=True,
    ),
    PipelineStep(
        "campaign-accuracy",
        "campaign_accuracy",
        ("poll_deviations", "house_summary", "common_miss", "verdicts", "settings"),
    ),
    PipelineStep(
        "bayes", "bayes", ("bias", "house_election_error", "election_miss", "diagnostics")
    ),
    PipelineStep("convergence", "convergence", ("flags", "settings")),
    PipelineStep("herding", "herding", ("ratios", "settings")),
    PipelineStep(
        "trust",
        "trust",
        ("scores", "components", "explanations", "settings", "sensitivity"),
        reads_build=True,
    ),
)
"""The commands that write to ``build/``, in run order, and the tables the site reads."""

SITE_STEP = PipelineStep("site", "site", reads_build=True, extra_args=("--skip-pipeline",))
"""Optional last step (``sondaje pipeline --site``); the tables already exist, so it runs none."""

NOT_IN_PIPELINE: dict[str, str] = {
    "campaign-sensitivity": "feeds only a report section that `report` regenerates on demand",
    "site": "built after the pipeline (`sondaje site`, or `sondaje pipeline --site`)",
}
"""Commands with an ``--output`` option that the pipeline deliberately does not run (the guard
test in ``tests/test_pipeline.py`` fails for any other command that writes to ``build/``)."""


class PipelineError(RuntimeError):
    pass


type Invoke = Callable[[Sequence[str]], int]


def step_argv(step: PipelineStep, data_dir: Path, build_dir: Path) -> list[str]:
    argv = [step.command, "--data-dir", str(data_dir)]
    if step.reads_build:
        argv += ["--build-dir", str(build_dir)]
    argv += ["--output", str(build_dir / step.subdir), *step.extra_args]
    return argv


def _invoke_cli(argv: Sequence[str]) -> int:
    from sondaje.cli import main

    return main(argv)


def _call(invoke: Invoke, argv: Sequence[str]) -> int:
    """Return the exit code; an exception or ``SystemExit`` (argparse) counts as a failure."""
    try:
        return invoke(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 1
    except Exception:
        sys.stderr.write(traceback.format_exc())
        return 1


def run_pipeline(
    data_dir: Path,
    build_dir: Path,
    steps: Sequence[PipelineStep] = PIPELINE,
    *,
    progress: TextIO | None = None,
    verbose: bool = False,
    invoke: Invoke | None = None,
) -> float:
    """Run ``steps`` in order with their defaults, writing to ``build_dir/<subdir>``.

    Each command's output is captured and shown only on failure (or live with ``verbose``).
    Raises :class:`PipelineError` at the first step that fails; later steps do not run. With
    ``progress``, one line per step and a final line with the total time are written there.
    ``invoke`` runs one command line and returns its exit code (default: the CLI; for tests).
    Return the total time in seconds.
    """
    invoke = invoke or _invoke_cli
    total = len(steps)
    width = len(str(total))
    started = time.perf_counter()

    def say(text: str) -> None:
        if progress is not None:
            progress.write(text)
            progress.flush()

    for number, step in enumerate(steps, start=1):
        argv = step_argv(step, data_dir, build_dir)
        label = f"[{number:>{width}}/{total}] {step.command}"
        say(f"{label} ...\n" if verbose else f"{label} ... ")
        step_started = time.perf_counter()
        sink = io.StringIO()
        if verbose:
            code = _call(invoke, argv)
        else:
            with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                code = _call(invoke, argv)
        seconds = time.perf_counter() - step_started
        if code != 0:
            say(f"FAILED, {seconds:.1f} s\n")
            raise PipelineError(f"'sondaje {' '.join(argv)}' failed:\n{sink.getvalue()}".rstrip())
        say(f"ok, {seconds:.1f} s\n")
    elapsed = time.perf_counter() - started
    say(f"pipeline: {total} steps ok, {elapsed:.1f} s in total\n")
    return elapsed


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "pipeline",
        help="Run every metric command that writes to build/, in dependency order (T-044).",
        description=(
            "Run "
            + ", ".join(step.command for step in PIPELINE)
            + " in this order, each with its default options and its output under the build "
            "directory, and stop at the first failure (its output is shown, the exit code is 1). "
            "With --site, also build the prototype into <build-dir>/site from these tables."
        ),
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--build-dir", type=Path, default=Path("build"), help="output directory (default: build)"
    )
    parser.add_argument(
        "--site", action="store_true", help="also build the site into <build-dir>/site at the end"
    )
    parser.add_argument(
        "--verbose", action="store_true", help="show the output of every command, not only failures"
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    steps = (*PIPELINE, SITE_STEP) if args.site else PIPELINE
    try:
        run_pipeline(
            args.data_dir, args.build_dir, steps, progress=sys.stdout, verbose=args.verbose
        )
    except PipelineError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    return 0

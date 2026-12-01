"""Tests for the pipeline runner (sondaje.pipeline, T-044).

The runner computes no metric: the tests check the step order and the output directories, that
a failing step stops the run, that the site and the ``pipeline`` command share one list, and
that no command writing to ``build/`` is forgotten. The run on the real data is in
``tests/test_site.py`` (the ``built`` fixture runs the same pipeline once per session).
"""

import argparse
import io
from collections.abc import Sequence
from pathlib import Path

import pytest

from sondaje import pipeline
from sondaje.cli import build_parser, main
from sondaje.metrics.trust import BUILD_INPUTS
from sondaje.pipeline import (
    NOT_IN_PIPELINE,
    PIPELINE,
    SITE_STEP,
    PipelineError,
    PipelineStep,
    run_pipeline,
    step_argv,
)

EXPECTED_ORDER = [
    ("prep", "prep"),
    ("errors", "errors"),
    ("relative", "relative"),
    ("market", "m3"),
    ("significance", "significance"),
    ("report", "report"),
    ("campaign-accuracy", "campaign_accuracy"),
    ("bayes", "bayes"),
    ("convergence", "convergence"),
    ("herding", "herding"),
    ("trust", "trust"),
]


class Recorder:
    """Stands in for the CLI: records every command line, fails on the command ``fail``."""

    def __init__(self, fail: str | None = None) -> None:
        self.fail = fail
        self.calls: list[list[str]] = []

    def __call__(self, argv: Sequence[str]) -> int:
        self.calls.append(list(argv))
        print(f"output of {argv[0]}")
        if argv[0] == self.fail:
            print("something went wrong")
            return 1
        return 0


def test_order_and_output_directories() -> None:
    assert [(s.command, s.subdir) for s in PIPELINE] == EXPECTED_ORDER


def test_each_step_passes_its_output_directory_explicitly() -> None:
    recorder = Recorder()
    run_pipeline(Path("d"), Path("b"), invoke=recorder)
    assert [c[0] for c in recorder.calls] == [c for c, _ in EXPECTED_ORDER]
    for call, (_, subdir) in zip(recorder.calls, EXPECTED_ORDER, strict=True):
        assert call[call.index("--output") + 1] == str(Path("b") / subdir)
        assert call[call.index("--data-dir") + 1] == "d"


def test_trust_runs_after_each_command_whose_tables_it_reads() -> None:
    order = [step.subdir for step in PIPELINE]
    trust = order.index("trust")
    inputs = {rel.split("/")[0] for rel, _ in BUILD_INPUTS.values()}
    assert len(inputs) == 6
    assert all(order.index(subdir) < trust for subdir in inputs)
    # the commands named in BUILD_INPUTS are the steps that write those directories
    for rel, command in BUILD_INPUTS.values():
        step = next(s for s in PIPELINE if s.subdir == rel.split("/")[0])
        assert step.command == command.split()[1]
    assert step_argv(PIPELINE[-1], Path("d"), Path("b")) == [
        "trust",
        "--data-dir",
        "d",
        "--build-dir",
        "b",
        "--output",
        str(Path("b") / "trust"),
    ]


def test_every_command_writing_to_build_is_a_step_or_explicitly_excluded() -> None:
    """A command with an ``--output`` option writes to ``build/``: a new one must be decided."""
    parser = build_parser()
    subparsers = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    writers = {
        name
        for name, sub in subparsers.choices.items()
        if any("--output" in action.option_strings for action in sub._actions)
    }
    steps = {step.command for step in PIPELINE}
    assert steps <= writers
    assert set(NOT_IN_PIPELINE) <= writers
    assert writers - steps - set(NOT_IN_PIPELINE) == set(), "decide it in sondaje/pipeline.py"
    assert steps.isdisjoint(NOT_IN_PIPELINE)


def test_a_failing_step_stops_the_run_and_shows_its_output() -> None:
    recorder = Recorder(fail="relative")
    progress = io.StringIO()
    with pytest.raises(PipelineError) as error:
        run_pipeline(Path("d"), Path("b"), invoke=recorder, progress=progress)
    assert [c[0] for c in recorder.calls] == ["prep", "errors", "relative"]
    assert "something went wrong" in str(error.value)
    assert "relative" in str(error.value)
    lines = progress.getvalue().splitlines()
    assert lines[0].startswith("[ 1/11] prep ... ok, ")
    assert lines[2].startswith("[ 3/11] relative ... FAILED, ")
    assert len(lines) == 3


def test_progress_lines_and_total_time_and_hidden_output(capsys: pytest.CaptureFixture) -> None:
    steps = (PipelineStep("a", "a"), PipelineStep("b", "b"))
    progress = io.StringIO()
    total = run_pipeline(Path("d"), Path("b"), steps, progress=progress, invoke=Recorder())
    lines = progress.getvalue().splitlines()
    assert lines[0].startswith("[1/2] a ... ok, ") and lines[0].endswith(" s")
    assert lines[1].startswith("[2/2] b ... ok, ")
    assert lines[2].startswith("pipeline: 2 steps ok, ") and lines[2].endswith(" s in total")
    assert total >= 0
    assert "output of" not in capsys.readouterr().out + progress.getvalue()


def test_verbose_shows_the_output_of_every_command(capsys: pytest.CaptureFixture) -> None:
    run_pipeline(Path("d"), Path("b"), (PipelineStep("a", "a"),), verbose=True, invoke=Recorder())
    assert "output of a" in capsys.readouterr().out


def test_an_exception_or_argparse_exit_is_a_failure() -> None:
    def raises(argv: Sequence[str]) -> int:
        raise ValueError("boom")

    def exits(argv: Sequence[str]) -> int:
        raise SystemExit(2)

    for invoke in (raises, exits):
        with pytest.raises(PipelineError):
            run_pipeline(Path("d"), Path("b"), (PipelineStep("a", "a"),), invoke=invoke)


def test_pipeline_command_runs_the_list_and_exits_1_on_failure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    recorder = Recorder()
    monkeypatch.setattr(pipeline, "_invoke_cli", recorder)
    assert main(["pipeline", "--data-dir", "d", "--build-dir", "b"]) == 0
    assert [c[0] for c in recorder.calls] == [c for c, _ in EXPECTED_ORDER]
    assert "pipeline: 11 steps ok" in capsys.readouterr().out

    failing = Recorder(fail="bayes")
    monkeypatch.setattr(pipeline, "_invoke_cli", failing)
    assert main(["pipeline"]) == 1
    captured = capsys.readouterr()
    assert [c[0] for c in failing.calls][-1] == "bayes"
    assert "something went wrong" in captured.err
    assert "pipeline:" not in captured.out


def test_site_flag_adds_a_last_step_that_reuses_the_tables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    monkeypatch.setattr(pipeline, "_invoke_cli", recorder)
    assert main(["pipeline", "--site", "--build-dir", "b"]) == 0
    assert [c[0] for c in recorder.calls] == [*(c for c, _ in EXPECTED_ORDER), "site"]
    site = recorder.calls[-1]
    assert "--skip-pipeline" in site
    assert site[site.index("--output") + 1] == str(Path("b") / "site")
    assert site[site.index("--build-dir") + 1] == "b"
    assert SITE_STEP not in PIPELINE


def test_the_site_command_runs_the_same_list(monkeypatch: pytest.MonkeyPatch) -> None:
    from sondaje.site import build, data

    assert data.PIPELINE is PIPELINE and data.run_pipeline is run_pipeline
    seen: list[tuple] = []
    monkeypatch.setattr(build, "run_pipeline", lambda *a, **k: seen.append((a, k)))
    monkeypatch.setattr(build, "build_site", lambda *a, **k: [])
    assert main(["site", "--data-dir", "d", "--build-dir", "b"]) == 0
    assert seen == [((Path("d"), Path("b")), {})]  # default steps: PIPELINE
    seen.clear()
    assert main(["site", "--skip-pipeline"]) == 0
    assert seen == []

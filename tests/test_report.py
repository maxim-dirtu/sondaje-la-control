"""Tests for the first analysis report and the sensitivity grid (sondaje.report, T-025).

The report computes no metric itself, so the tests check that it reuses the M-1 to M-4
functions unchanged at the defaults, that the grid varies one parameter at a time, the
instability rules on hand-built tables, the neutral wording, and the CLI. The data are the
fictitious 2099 data of :mod:`test_prep`; one smoke test runs on the real data.
"""

import dataclasses
import math
from pathlib import Path

import pandas as pd
import pytest

from sondaje.cli import main
from sondaje.config import MethodologyConfig
from sondaje.metrics.errors import compute_errors
from sondaje.metrics.market import MarketConfig, campaign_house_effects, campaign_rows
from sondaje.metrics.relative import compute_relative
from sondaje.prep import prepare
from sondaje.report import (
    ALL_ELECTIONS,
    BANNED_WORDS,
    BASELINE,
    RULES,
    Variation,
    build_report,
    rank_stability,
    sensitivity_grid,
    sign_stability,
    without_early_finals,
)
from sondaje.stats.significance import compute_significance
from test_prep import PARL, synthetic

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return synthetic().write(tmp_path / "data")


def small_grid() -> tuple[Variation, ...]:
    grid = {v.variation_id: v for v in sensitivity_grid()}
    return tuple(
        grid[v]
        for v in (BASELINE, "window-21", "weighting-equal", "bandwidth-7", "rounds-combined")
    )


# --- The grid -------------------------------------------------------------------------------


def _changed_fields(variation: Variation) -> list[str]:
    default = Variation("x", "", "", "")
    changed = []
    for spec in dataclasses.fields(Variation):
        if spec.name in ("variation_id", "parameter", "value", "affects"):
            continue
        value, reference = getattr(variation, spec.name), getattr(default, spec.name)
        if isinstance(value, (MethodologyConfig, MarketConfig)):
            changed += [
                f"{spec.name}.{inner.name}"
                for inner in dataclasses.fields(value)
                if getattr(value, inner.name) != getattr(reference, inner.name)
            ]
        elif value != reference:
            changed.append(spec.name)
    return changed


def test_grid_starts_at_the_defaults_and_varies_one_parameter_at_a_time() -> None:
    grid = sensitivity_grid()
    assert grid[0].variation_id == BASELINE
    assert _changed_fields(grid[0]) == []
    assert grid[0].methodology == MethodologyConfig()
    assert grid[0].market == MarketConfig()
    for variation in grid[1:]:
        assert len(_changed_fields(variation)) == 1, variation.variation_id
    ids = [v.variation_id for v in grid]
    assert len(ids) == len(set(ids))


def test_grid_covers_the_scope_of_the_task() -> None:
    changed = {tuple(_changed_fields(v)) for v in sensitivity_grid()[1:]}
    values = {
        (v.variation_id, *_changed_fields(v)): v
        for v in sensitivity_grid()[1:]
        if _changed_fields(v)
    }
    window = {v.methodology.window_days for v in values.values()} | {28}
    assert {21, 28, 35} <= window
    assert {5.0, 7.0, 10.0} <= {v.methodology.tau for v in values.values()} | {7.0}
    thresholds = {v.methodology.small_party_threshold for v in values.values()}
    assert {0.005, 0.01, 0.02} <= thresholds
    assert {0.0, 0.5, 1.0} <= {v.methodology.lt_fraction for v in values.values()}
    assert {7.0, 14.0, 21.0} <= {v.market.bandwidth_days for v in values.values()}
    for name in (
        "methodology.share_base_priority",
        "zero_floor",
        "weighting",
        "market.max_gap_days",
        "market.regime_min_dropped",
        "market.include_others",
        "methodology.result_scope",
        "market.scope_pooling",
        "max_final_days",
        "rounds",
        "attribution",
    ):
        assert (name,) in changed, name


# --- Reuse of the metric functions ----------------------------------------------------------


def test_baseline_is_the_default_pipeline(data_dir: Path) -> None:
    report = build_report(data_dir, small_grid())
    run = report.baseline
    prepared = prepare(data_dir)
    metrics = compute_errors(prepared)
    relative = compute_relative(metrics)
    pd.testing.assert_frame_equal(run.prepared.rows, prepared.rows)
    pd.testing.assert_frame_equal(run.relative.house_effects, relative.house_effects)
    pd.testing.assert_frame_equal(run.relative.relative_accuracy, relative.relative_accuracy)
    expected = compute_significance(metrics, prepared.config, nominations=prepared.nominations)
    pd.testing.assert_frame_equal(run.significance.tests, expected.tests)
    pd.testing.assert_frame_equal(
        run.effects, campaign_house_effects(campaign_rows(prepared), MarketConfig())
    )
    base = report.rankings[report.rankings["variation_id"] == BASELINE]
    parl = base[base["election_id"] == PARL].set_index("pollster_id")
    ra = relative.relative_accuracy
    ra = ra[ra["election_id"] == PARL].set_index("pollster_id")
    for house in ra.index:
        assert parl.loc[house, "ra"] == pytest.approx(ra.loc[house, "ra"])


def test_variations_pass_their_parameter(data_dir: Path) -> None:
    report = build_report(data_dir, small_grid())
    he = report.house_effects
    base = he[he["variation_id"] == BASELINE].set_index(["election_id", "pollster_id", "entity_id"])
    equal = he[he["variation_id"] == "weighting-equal"].set_index(base.index.names)
    expected = compute_relative(compute_errors(prepare(data_dir)), "equal").house_effects
    expected = expected.set_index(base.index.names)
    assert equal["he"].to_dict() == pytest.approx(expected["he"].to_dict(), nan_ok=True)
    # The parliamentary final poll fielded 18 days out (tertiar) stays inside a 21-day window.
    ranks = report.rankings
    narrow = ranks[(ranks["variation_id"] == "window-21") & (ranks["election_id"] == PARL)]
    assert "tertiar" in set(narrow["pollster_id"])
    tests = report.tests
    assert set(tests.loc[tests["variation_id"] == "rounds-combined", "rounds"]) <= {"combined"}


def test_without_early_finals_drops_the_house_from_the_comparison(data_dir: Path) -> None:
    metrics = compute_errors(prepare(data_dir))
    # Parliamentary finals: exemplar 3 days, secundar 6 days, tertiar 18 days out.
    dropped = without_early_finals(metrics, 10)
    houses = set(compute_relative(dropped).relative_accuracy["pollster_id"])
    assert "tertiar" not in houses
    assert {"exemplar", "secundar"} <= houses
    assert int(dropped.polls["final_poll"].sum()) == int(metrics.polls["final_poll"].sum()) - 1
    pd.testing.assert_frame_equal(without_early_finals(metrics, 1000).polls, metrics.polls)


# --- Instability rules ----------------------------------------------------------------------


def _ranking(variation: str, election: str, values: dict[str, float]) -> list[dict[str, object]]:
    return [
        {"variation_id": variation, "election_id": election, "pollster_id": h, "ra": v}
        | {"mae": v, "b": v}
        for h, v in values.items()
    ]


def test_rank_stability_flags_a_swap_but_not_a_dropout() -> None:
    rows = _ranking(BASELINE, "e1", {"a": -1.0, "b": 0.0, "c": 1.0})
    rows += _ranking("drop-c", "e1", {"a": -1.0, "b": 0.0})  # c drops out: stable
    rows += _ranking(BASELINE, "e2", {"a": -1.0, "b": 0.0, "c": 1.0})
    rows += _ranking("swap", "e2", {"a": 0.5, "b": 0.0, "c": 1.0})  # a and b swap: unstable
    rows += _ranking(BASELINE, ALL_ELECTIONS, {"a": -1.0, "b": 0.0, "c": 1.0})
    table = rank_stability(pd.DataFrame(rows)).set_index(["election_id", "metric"])
    assert bool(table.loc[("e1", "ra"), "stable"])
    assert not bool(table.loc[("e2", "ra"), "stable"])
    assert table.loc[("e2", "ra"), "changed_by"] == "swap: b < a < c"
    assert table.loc[("e2", "ra"), "baseline_order"] == "a < b < c"


def test_sign_stability_uses_a_dead_band() -> None:
    def rows(variation: str, he: dict[str, float]) -> list[dict[str, object]]:
        return [
            {
                "variation_id": variation,
                "election_id": "e1",
                "pollster_id": "a",
                "entity_id": entity,
                "he": value,
            }
            for entity, value in he.items()
        ]

    frame = pd.DataFrame(
        rows(BASELINE, {"x": 2.0, "y": 2.0, "z": 0.3, "_others": 3.0})
        + rows("v1", {"x": 0.4, "y": -0.6, "z": -0.6, "_others": -3.0})
        + rows("v2", {"x": 1.0, "y": 1.0, "z": 0.6})
    )
    table = sign_stability(frame, "he").set_index("entity_id")
    assert not bool(table.loc["x", "unstable"])  # +2, +0.4 (near zero), +1
    assert bool(table.loc["y", "unstable"])  # +2 and -0.6
    assert table.loc["y", "opposite_sign_in"] == "v1 (-0.60)"
    assert bool(table.loc["z", "unstable"])  # -0.6 and +0.6 around a near-zero baseline
    assert "_others" not in table.index
    assert (table.loc["y", "min"], table.loc["y", "max"]) == (-0.6, 2.0)


# --- Markdown, wording and CLI --------------------------------------------------------------


def test_markdown_states_limitations_first_and_uses_neutral_words(data_dir: Path) -> None:
    text = build_report(data_dir, small_grid()).markdown
    limitations = text.index("## 1. Limitations")
    assert limitations < text.index("## 3. Accuracy")
    for phrase in ("Verified polls", "Data coverage", "preliminary", "0.25", "Sample of elections"):
        assert phrase in text[limitations : text.index("## Key figures")], phrase
    for rule in RULES:
        assert rule in text
    assert text.index("## 7. Sensitivity") < text.index("## 8. Sensitivity of the campaign")
    assert "### Baseline verdicts across the grid" in text
    lowered = text.lower()
    for word in BANNED_WORDS:
        assert word not in lowered, word


def test_cli_writes_the_tables_and_the_summary(
    data_dir: Path, tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    out_dir = tmp_path / "build" / "report"
    summary = tmp_path / "docs" / "reports" / "first-analysis.md"
    argv = ["report", "--data-dir", str(data_dir), "--output", str(out_dir)]
    assert main([*argv, "--summary", str(summary)]) == 0
    assert "runs (baseline +" in capsys.readouterr().out
    for name in ("rankings", "house_effects", "campaign_effects", "tests", "rank_stability"):
        assert (out_dir / f"{name}.csv").exists(), name
    text = summary.read_text(encoding="utf-8")
    assert text == (out_dir / "first-analysis.md").read_text(encoding="utf-8")
    # Regenerating gives the same file (no timestamps).
    assert main([*argv, "--summary", str(summary)]) == 0
    assert summary.read_text(encoding="utf-8") == text


def test_cli_reports_errors(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert main(["report", "--data-dir", str(tmp_path / "missing")]) == 1
    assert "error" in capsys.readouterr().err


def test_build_report_needs_a_baseline(data_dir: Path) -> None:
    with pytest.raises(ValueError, match="baseline"):
        build_report(data_dir, sensitivity_grid()[1:])


def test_real_data_report_smoke() -> None:
    report = build_report(REPO_ROOT / "data")
    assert len(report.variations) == len(sensitivity_grid())
    base = report.rankings[report.rankings["variation_id"] == BASELINE]
    assert not base.empty
    assert set(report.rank_stability["metric"]) == {"ra", "mae", "b"}
    assert math.isfinite(float(base["ra"].dropna().abs().max()))
    lowered = report.markdown.lower()
    for word in BANNED_WORDS:
        assert word not in lowered, word

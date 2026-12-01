"""Tests for the sensitivity of the campaign verdicts (sondaje.metrics.accuracy_sensitivity).

The module computes no metric: the tests check that the grid varies one M-3.5 parameter at a
time, one hand-made flip and one new verdict on the synthetic campaigns of
:mod:`test_metrics_accuracy_campaign`, that the baseline reproduces ``verdicts.csv`` of
``sondaje campaign-accuracy``, the report section, and the neutral wording.
"""

import dataclasses
import math
from pathlib import Path

import pandas as pd
import pytest

from sondaje.cli import main
from sondaje.config import MethodologyConfig
from sondaje.metrics.accuracy_campaign import (
    CONSTANT_ABOVE,
    INSUFFICIENT,
    UNCLEAR,
    CampaignAccuracyConfig,
)
from sondaje.metrics.accuracy_sensitivity import (
    BASELINE,
    FLIP,
    LOST,
    NEW,
    OUTPUT_FILES,
    CampaignVariation,
    build_sensitivity,
    campaign_grid,
    classify_change,
    render_markdown,
    run_grid,
)
from sondaje.report import BANNED_WORDS
from test_metrics_accuracy_campaign import bundle, poll

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _changed(variation: CampaignVariation) -> list[str]:
    changed = []
    for obj, default in (
        (variation.config, CampaignAccuracyConfig()),
        (variation.methodology, MethodologyConfig()),
    ):
        changed += [
            f.name
            for f in dataclasses.fields(obj)
            if getattr(obj, f.name) != getattr(default, f.name)
        ]
    return changed


def test_grid_varies_one_parameter_at_a_time_over_the_task_values() -> None:
    grid = campaign_grid()
    assert grid[0].variation_id == BASELINE and _changed(grid[0]) == []
    values: dict[str, set[object]] = {}
    for variation in grid[1:]:
        changed = _changed(variation)
        assert len(changed) == 1, variation.variation_id
        name = changed[0]
        source = variation.methodology if name == "result_scope" else variation.config
        values.setdefault(name, set()).add(getattr(source, name))
    assert values == {
        "half_life_days": {14.0, 56.0, math.inf},
        "close_band_min_pp": {0.5, 2.0},
        "close_ref_n": {500.0, 2000.0},
        "consistency_min": {2.0 / 3.0, 1.0},
        "min_polls": {2, 4},
        "regimes": {"all"},
        "result_scope": {"domestic"},
    }
    assert len({v.variation_id for v in grid}) == len(grid)


def test_classify_change() -> None:
    assert classify_change(CONSTANT_ABOVE, CONSTANT_ABOVE) == ""
    assert classify_change(CONSTANT_ABOVE, UNCLEAR) == FLIP
    assert classify_change(CONSTANT_ABOVE, INSUFFICIENT) == LOST
    assert classify_change(INSUFFICIENT, UNCLEAR) == NEW


def _grid(*ids: str) -> tuple[CampaignVariation, ...]:
    by_id = {v.variation_id: v for v in campaign_grid()}
    return tuple(by_id[i] for i in (BASELINE, *ids))


def test_a_hand_made_flip_when_every_poll_must_be_on_one_side() -> None:
    # One early poll below the result carries < 25% of the weight: constant_above at the
    # default consistency 0.75, unclear when every poll must be above (consistency_min = 1).
    days_e = ((110, -3.0), (40, 4.0), (20, 4.0), (5, 4.0))
    prepared = bundle([poll("h1", d, {"alfa": e}) for d, e in days_e])
    sens = run_grid(lambda _: prepared, _grid("consistency-1", "consistency-2/3"))
    alfa = sens.verdicts[sens.verdicts["entity_id"] == "alfa"].set_index("variation_id")
    assert alfa.loc[BASELINE, "verdict"] == CONSTANT_ABOVE
    assert alfa.loc["consistency-1", "verdict"] == UNCLEAR
    assert alfa.loc["consistency-2/3", "verdict"] == CONSTANT_ABOVE
    flips = sens.changes[sens.changes["entity_id"] == "alfa"]
    assert len(flips) == 1
    row = flips.iloc[0]
    assert (row["variation_id"], row["change"]) == ("consistency-1", FLIP)
    assert (row["baseline"], row["verdict"]) == (CONSTANT_ABOVE, UNCLEAR)
    move = sens.transitions[
        (sens.transitions["variation_id"] == "consistency-1")
        & (sens.transitions["baseline"] == CONSTANT_ABOVE)
    ].iloc[0]
    assert move["verdict"] == UNCLEAR and move["n"] >= 1 and "h1/alfa" in move["units"]
    summary = sens.summary.set_index("variation_id")
    assert summary.loc["consistency-1", "n_flip"] >= 1
    assert (
        "h1/alfa (parl-2099-cd): constant_above → unclear"
        in summary.loc["consistency-1", "flipped"]
    )
    stable = sens.stability.set_index("entity_id").loc["alfa"]
    assert not stable["stable"] and stable["n_flip"] == 1
    assert stable["changed_by"] == "consistency-1: unclear"
    assert "**depends**" in render_markdown(sens)


def test_a_new_verdict_is_not_a_flip_and_insufficient_data_stays_so() -> None:
    prepared = bundle([poll("h1", d, {"alfa": 4.0}) for d in (20, 5)])
    sens = run_grid(lambda _: prepared, _grid("min-polls-2", "min-polls-4"))
    alfa = sens.changes[sens.changes["entity_id"] == "alfa"]
    assert alfa["variation_id"].tolist() == ["min-polls-2"]
    assert alfa["change"].tolist() == [NEW] and alfa["baseline"].tolist() == [INSUFFICIENT]
    summary = sens.summary.set_index("variation_id")
    assert summary.loc["min-polls-2", "n_flip"] == 0
    assert summary.loc["min-polls-2", "n_new"] >= 1
    four = sens.verdicts[sens.verdicts["variation_id"] == "min-polls-4"]
    assert (four["verdict"] == INSUFFICIENT).all()
    assert four["mean_w"].isna().all()  # nothing imputed
    row = sens.stability.set_index("entity_id").loc["alfa"]
    assert row["baseline"] == INSUFFICIENT and pd.isna(row["stable"]) and row["n_new"] == 1


def test_grid_must_start_at_the_baseline() -> None:
    with pytest.raises(ValueError, match="baseline"):
        run_grid(lambda _: bundle([poll("h1", 5)]), campaign_grid()[1:])


@pytest.mark.parametrize("data_dir", [FIXTURES / "presidential", REPO_ROOT / "data"])
def test_baseline_reproduces_verdicts_csv(data_dir: Path, tmp_path: Path) -> None:
    if not any(data_dir.glob("polls/*/polls.csv")):
        pytest.skip("no poll data")
    out = tmp_path / "ca"
    assert main(["campaign-accuracy", "--data-dir", str(data_dir), "--output", str(out)]) == 0
    expected = pd.read_csv(out / "verdicts.csv", keep_default_na=False)
    sens = build_sensitivity(data_dir, _grid("consistency-1"))
    base = sens.verdicts[sens.verdicts["variation_id"] == BASELINE].drop(columns="variation_id")
    base.to_csv(tmp_path / "base.csv", index=False, lineterminator="\n")
    got = pd.read_csv(tmp_path / "base.csv", keep_default_na=False)
    pd.testing.assert_frame_equal(got, expected[list(got.columns)])


def test_cli_writes_the_tables(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    out = tmp_path / "cs"
    data_dir = FIXTURES / "presidential"
    argv = ["campaign-sensitivity", "--data-dir", str(data_dir), "--output", str(out)]
    assert main(argv) == 0
    assert "verdicts in the baseline" in capsys.readouterr().out
    for name in OUTPUT_FILES:
        assert (out / name).is_file(), name
    variations = pd.read_csv(out / "variation_summary.csv")
    assert variations["variation_id"].tolist() == [v.variation_id for v in campaign_grid()]
    text = (out / "campaign-sensitivity.md").read_text(encoding="utf-8").lower()
    assert not [word for word in BANNED_WORDS if word in text]
    assert main(["campaign-sensitivity", "--data-dir", str(tmp_path / "missing")]) == 1

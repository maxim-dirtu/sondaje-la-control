"""Tests for the first analysis report and the sensitivity grid (sondaje.report, T-025).

The report computes no metric itself, so the tests check that it reuses the M-1 to M-4
functions unchanged at the defaults, that the grid varies one parameter at a time, the
instability rules on hand-built tables, the neutral wording, and the CLI. The data are the
fictitious 2099 data of :mod:`test_prep`; one smoke test runs on the real data.
"""

import dataclasses
import math
import re
from pathlib import Path

import pandas as pd
import pytest

from conftest import RealPipeline
from sondaje import report as report_module
from sondaje.cli import main
from sondaje.config import MethodologyConfig
from sondaje.metrics.errors import compute_errors
from sondaje.metrics.market import MarketConfig, campaign_house_effects, campaign_rows
from sondaje.metrics.relative import compute_relative
from sondaje.prep import prepare
from sondaje.report import (
    ALL_ELECTIONS,
    BANNED_JUDGEMENTS,
    BANNED_WORDS,
    BASELINE,
    RULES,
    Report,
    Variation,
    build_report,
    herding_stability,
    rank_stability,
    sensitivity_grid,
    sign_stability,
    without_early_finals,
)
from sondaje.report_phase4 import (
    PRIOR_SENSITIVITY_FILE,
    _as_strings,
    read_prior_sensitivity,
    render_bias,
)
from sondaje.stats.bayes import SENSITIVITY_SUMMARY_COLUMNS, BayesResult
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
        "methodology.deff",
        "methodology.herding_min_polls",
        "methodology.campaign_days",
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
    report = build_report(data_dir, small_grid(), phase4=False)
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
    report = build_report(data_dir, small_grid(), phase4=False)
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


def _assert_neutral(text: str) -> None:
    lowered = text.lower()
    for word in (*BANNED_WORDS, *BANNED_JUDGEMENTS):
        assert word not in lowered, word
    assert not re.search(r"\bbad\b", lowered)


def test_markdown_states_limitations_first_and_uses_neutral_words(data_dir: Path) -> None:
    text = build_report(data_dir, small_grid(), phase4=False).markdown
    limitations = text.index("## 1. Limitations")
    assert limitations < text.index("## 3. Accuracy")
    for phrase in ("Verified polls", "Data coverage", "preliminary", "0.25", "Sample of elections"):
        assert phrase in text[limitations : text.index("## Key figures")], phrase
    for rule in RULES:
        assert rule in text
    assert text.index("## 7. Sensitivity") < text.index("### 7.8 Herding")
    assert text.index("### 7.8 Herding") < text.index("## 8. Sensitivity of the campaign")
    assert "### Baseline verdicts across the grid" in text
    assert "## 9." not in text
    _assert_neutral(text)


@pytest.fixture(scope="module")
def synthetic_report(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Report]:
    """One report with the Phase 4 sections on the synthetic data, shared by the tests below."""
    data = synthetic().write(tmp_path_factory.mktemp("synthetic") / "data")
    return data, build_report(data, small_grid())


def test_phase4_on_data_without_trust_inputs_says_so(
    synthetic_report: tuple[Path, Report],
) -> None:
    # The synthetic data has no pollster affiliations registry: the score cannot be computed,
    # and the report says so instead of leaving the section out or filling it in.
    report = synthetic_report[1]
    assert report.phase4 is not None
    assert report.phase4.trust is None
    text = report.markdown
    for heading in ("## 9.", "## 10.", "## 11.", "## 12."):
        assert heading in text, heading
    trust = text[text.index("## 12.") : text.index("## Files")]
    assert "**Limits.** The trust score is not computed in this run" in trust
    _assert_neutral(text)


def test_cli_writes_the_tables_and_the_summary(
    synthetic_report: tuple[Path, Report],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    # The report is built once per module; the full build runs in the pipeline on the real data
    # (the `real_pipeline` fixture), so here the command receives the options and writes the files.
    data, report = synthetic_report
    calls: list[tuple[Path, Path | None]] = []

    def build(data_dir: Path, *, build_dir: Path | None = None) -> Report:
        calls.append((data_dir, build_dir))
        return report

    monkeypatch.setattr(report_module, "build_report", build)
    out_dir = tmp_path / "build" / "report"
    summary = tmp_path / "docs" / "reports" / "first-analysis.md"
    argv = ["report", "--data-dir", str(data), "--output", str(out_dir)]
    assert main([*argv, "--build-dir", str(tmp_path), "--summary", str(summary)]) == 0
    assert calls == [(data, tmp_path)]
    assert "runs (baseline +" in capsys.readouterr().out
    for name in (
        "rankings",
        "house_effects",
        "campaign_effects",
        "tests",
        "rank_stability",
        "herding",
        "herding_stability",
    ):
        assert (out_dir / f"{name}.csv").exists(), name
    text = summary.read_text(encoding="utf-8")
    assert text == (out_dir / "first-analysis.md").read_text(encoding="utf-8")
    assert text == report.markdown
    # Writing again gives the same file (no timestamps).
    assert main([*argv, "--summary", str(summary)]) == 0
    assert summary.read_text(encoding="utf-8") == text


def test_cli_reports_errors(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert main(["report", "--data-dir", str(tmp_path / "missing")]) == 1
    assert "error" in capsys.readouterr().err


def test_build_report_needs_a_baseline(data_dir: Path) -> None:
    with pytest.raises(ValueError, match="baseline"):
        build_report(data_dir, sensitivity_grid()[1:])


# --- Herding across the grid ----------------------------------------------------------------


def _herding_rows(variation: str, ratios: dict[str, float | None]) -> list[dict[str, object]]:
    return [
        {
            "variation_id": variation,
            "election_id": "e1",
            "pollster_id": "h",
            "entity_id": entity,
            "ratio": ratio if ratio is not None else math.nan,
            "flag": pd.NA if ratio is None else bool(ratio < 0.5),
            "status": "insufficient_data" if ratio is None else "ok",
        }
        for entity, ratio in ratios.items()
    ]


def test_herding_stability_lists_the_units_that_flip_and_the_evaluation_changes() -> None:
    rows = _herding_rows(BASELINE, {"x": 0.8, "y": 0.4, "z": None})
    rows += _herding_rows("flip", {"x": 0.45, "y": 0.4, "z": None})  # x flips on
    rows += _herding_rows("more", {"x": 0.8, "y": 0.4, "z": 1.2})  # z becomes evaluated
    rows += _herding_rows("same", {"x": 0.8, "y": 0.4, "z": None})
    rows += _herding_rows("fewer", {"x": 0.8, "y": None, "z": None})  # y loses its evaluation
    table = herding_stability(pd.DataFrame(rows)).set_index("variation_id")
    assert table.loc[BASELINE, ["n_evaluated", "n_flagged"]].tolist() == [2, 1]
    assert table.loc["flip", "flag_added"] == "e1/h/x"
    assert table.loc["flip", "n_flagged"] == 2
    assert table.loc["flip", "max_abs_d_ratio"] == pytest.approx(0.35)
    assert table.loc["more", "evaluated_added"] == "e1/h/z"
    assert table.loc["fewer", "evaluated_dropped"] == "e1/h/y"
    assert table.loc["fewer", "flag_removed"] == "e1/h/y"
    assert not bool(table.loc["same", "changed"])
    assert table.loc[["flip", "more", "fewer"], "changed"].all()


# --- Phase 4 on the real data ---------------------------------------------------------------


@pytest.fixture(scope="module")
def real_build(real_pipeline: RealPipeline) -> Path:
    """The tables of the commands that the report's Phase 4 sections repeat (shared run)."""
    return real_pipeline.build_dir


@pytest.fixture(scope="module")
def real_report(real_pipeline: RealPipeline) -> Report:
    return real_pipeline.report


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    end = text.find("\n## ", start + 1)
    return text[start : end if end != -1 else len(text)]


def test_real_data_report_smoke(real_report: Report) -> None:
    report = real_report
    assert len(report.variations) == len(sensitivity_grid())
    base = report.rankings[report.rankings["variation_id"] == BASELINE]
    assert not base.empty
    assert set(report.rank_stability["metric"]) == {"ra", "mae", "b"}
    assert math.isfinite(float(base["ra"].dropna().abs().max()))
    _assert_neutral(report.markdown)


def test_phase4_sections_state_their_limits_first(real_report: Report) -> None:
    text = real_report.markdown
    assert text.index("## 8.") < text.index("## 9.") < text.index("## 10.")
    assert text.index("## 11.") < text.index("## 12.") < text.index("## Files")
    for heading in ("## 9. ", "## 10. ", "## 11. ", "## 12. "):
        body = _section(text, heading).split("\n\n", 1)[1]
        assert body.startswith("**Limits.**"), heading
    assert "preliminary" in _section(text, "## 9. ").split("**Result.**")[0]
    for heading in ("## 10. ", "## 11. "):
        limits = _section(text, heading).split("**Result.**")[0]
        assert re.search(r"\d+ (are evaluable|reach it), in \d+ house", limits), heading
        assert "`insufficient_data`" in limits
    assert "provisional and internal" in _section(text, "## 12. ").split("\n\n")[1]
    assert "### 11.1 Calibration grid" in text
    assert "### 12.1 Sensitivity of the grades" in text
    # ADR-0020: the annulled round is named in the limits and graded only in variant G1.
    assert "**Annulled round** (pres-2024-r1" in _section(text, "## 1. ")
    assert "`pres-2024-r1` is in the descriptive sections" in _section(text, "## 12. ")
    assert "### 12.2 The annulled round graded (variant G1)" in text


def test_baseline_of_the_grid_is_the_commands_own_table(
    real_report: Report, real_build: Path
) -> None:
    p4 = real_report.phase4
    assert p4 is not None

    def stored(*parts: str) -> pd.DataFrame:
        return pd.read_csv(real_build.joinpath(*parts), dtype=str, keep_default_na=False)

    ratios = stored("herding", "ratios.csv")
    pd.testing.assert_frame_equal(_as_strings(p4.herding.ratios), ratios)
    # The baseline rows of the section 7 grid are the same table.
    baseline = real_report.herding[real_report.herding["variation_id"] == BASELINE]
    pd.testing.assert_frame_equal(_as_strings(baseline.drop(columns="variation_id")), ratios)
    pd.testing.assert_frame_equal(
        _as_strings(p4.convergence.flags), stored("convergence", "flags.csv")
    )
    pd.testing.assert_frame_equal(
        _as_strings(p4.calibration), stored("convergence", "calibration_grid.csv")
    )
    pd.testing.assert_frame_equal(_as_strings(p4.bayes.bias), stored("bayes", "bias.csv"))
    assert p4.trust is not None
    for name, frame in (
        ("scores", p4.trust.scores),
        ("components", p4.trust.components),
        ("sensitivity", p4.trust.sensitivity),
    ):
        pd.testing.assert_frame_equal(_as_strings(frame), stored("trust", f"{name}.csv"))
    # The counts in the text come from the same tables.
    evaluated = int((ratios["status"] == "ok").sum())
    assert f"{evaluated} of {len(ratios)} units evaluable" in real_report.markdown


def test_herding_is_part_of_the_section_7_grid(real_report: Report) -> None:
    long = real_report.herding
    assert set(long["variation_id"]) == set(real_report.variations["variation_id"])
    parameters = set(real_report.variations["parameter"].str.split(" ").str[0])
    assert {"deff", "bandwidth_days", "herding_min_polls", "campaign_days"} <= parameters
    grid = _section(real_report.markdown, "### 7.8 Herding").split("\n## ")[0]
    for variation in ("bandwidth-7", "deff-1", "herding-min-polls-3", "campaign-days-60"):
        assert f"| {variation} |" in grid
    assert "units evaluated only in the variation" in grid


def test_unevaluated_units_keep_their_reason_and_are_never_filled(real_report: Report) -> None:
    assert real_report.phase4 is not None
    ratios = real_report.phase4.herding.ratios
    insufficient = ratios[ratios["status"] == "insufficient_data"]
    assert len(insufficient) and insufficient["ratio"].isna().all()
    assert (insufficient["reason"] != "").all()
    text = _section(real_report.markdown, "## 10. ")
    assert f"{len(insufficient)} units are `insufficient_data`" in text
    for reason in set(insufficient["reason"]):
        assert f"`{reason}`" in text


def _baseline_summary(bayes: BayesResult) -> pd.DataFrame:
    diag = bayes.diagnostics.set_index("name")["value"]
    bias = bayes.bias
    row = {
        "variant": "baseline",
        "description": "baseline (D-2)",
        "converged": True,
        "tau_b_median": float(diag["tau_b_posterior_median"]),
        "tau_gamma_median": float(diag["tau_gamma_posterior_median"]),
        "tau_eps_median": float(diag["tau_eps_posterior_median"]),
        "n_m_excludes_0": int(((bias["m_ci90_low"] > 0) | (bias["m_ci90_high"] < 0)).sum()),
        "n_m_changed": 0,
        "n_b_excludes_0": int(((bias["b_ci90_low"] > 0) | (bias["b_ci90_high"] < 0)).sum()),
        "n_b_changed": 0,
        "max_abs_change_m": 0.0,
        "max_abs_change_b": 0.0,
    }
    s9 = row | {
        "variant": "S9",
        "description": "tau_eps = 0",
        "n_m_excludes_0": 20,
        "n_m_changed": 11,
    }
    return pd.DataFrame([row, s9], columns=list(SENSITIVITY_SUMMARY_COLUMNS))


def test_prior_sensitivity_is_read_only_when_it_matches_this_runs_baseline(
    real_report: Report, tmp_path: Path
) -> None:
    assert real_report.phase4 is not None
    bayes = real_report.phase4.bayes
    table, note = read_prior_sensitivity(tmp_path, bayes)
    assert table is None and "not part of this run" in note
    path = tmp_path / PRIOR_SENSITIVITY_FILE
    path.parent.mkdir()
    summary = _baseline_summary(bayes)
    summary.to_csv(path, index=False)
    table, note = read_prior_sensitivity(tmp_path, bayes)
    assert table is not None and list(table["variant"]) == ["baseline", "S9"]
    assert "baseline row matches" in note
    summary.loc[0, "n_m_excludes_0"] += 1  # a table from other data or settings
    summary.to_csv(path, index=False)
    table, note = read_prior_sensitivity(tmp_path, bayes)
    assert table is None and "does not match" in note
    assert read_prior_sensitivity(None, bayes)[0] is None


def test_the_bias_section_names_the_variants_that_change_the_picture(
    real_report: Report,
) -> None:
    p4 = real_report.phase4
    assert p4 is not None
    summary = _baseline_summary(p4.bayes)
    shown = dataclasses.replace(
        real_report, phase4=dataclasses.replace(p4, prior_sensitivity=summary)
    )
    text = render_bias(shown)
    assert "| S9 | tau_eps = 0 |" in text
    assert "S9 (tau_eps = 0): 20 `m` and" in text
    assert "T-040 D-7" in text
    absent = render_bias(real_report)
    assert "Not part of this run" in absent and "| S9 |" not in absent


def test_the_trust_section_labels_grades_provisional_and_internal(real_report: Report) -> None:
    text = _section(real_report.markdown, "## 12. ")
    assert "provisional and internal" in text
    assert "(provisional, internal)" in text
    assert "no grade yet" in text
    assert "Under the variant(s) H2, no house gets a score" in text
    assert "ADR-0010" in text

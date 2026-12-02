"""Tests for the hierarchical Bayesian bias model (sondaje.stats.bayes, METHODOLOGY M-4.4).

Most tests build the model inputs (one row per (house, election, entity) unit) by hand, with
fictitious houses, elections and errors, and check the posterior against values known by
construction: a shared miss, a known house term, a single unit.
"""

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sondaje.cli import main
from sondaje.metrics.errors import MetricsInputError
from sondaje.prep import OTHERS
from sondaje.stats.bayes import (
    B_NOT_IDENTIFIED,
    BIAS_COLUMNS,
    DIAGNOSTIC_COLUMNS,
    ELECTION_MISS_COLUMNS,
    HOUSE_ELECTION_COLUMNS,
    NOTICE_N_METHOD,
    NOTICE_NO_PEER,
    NOTICE_TWO_CANDIDATE,
    SENSITIVITY_VARIANTS,
    STATUS_FEW_UNITS,
    STATUS_INSUFFICIENT,
    STATUS_NOT_CONVERGED,
    STATUS_OK,
    UNIT_COLUMNS,
    BayesSettings,
    Prior,
    bayes_inputs,
    estimate,
    prior_sensitivity,
)
from sondaje.stats.significance import Z_NO_SAMPLE_SIZE, Z_OK, Z_SCORE_COLUMNS
from test_prep import synthetic
from test_stats_significance import Poll, metrics_of

FAST = BayesSettings()
"""The default settings (64 cells per axis; the grid check runs on 32)."""

COARSE = BayesSettings(grid_points=32)
"""For tests of structure, status and determinism, which do not depend on the grid's accuracy."""


def units_of(*rows: tuple) -> pd.DataFrame:
    """Model inputs from ``(house, election, entity, e, sigma[, input_status])`` tuples."""
    records = []
    for row in rows:
        house, election, entity, e, sigma = row[:5]
        status = row[5] if len(row) > 5 else Z_OK
        records.append(
            {
                "pollster_id": house,
                "election_id": election,
                "unit_id": f"{house}:{election}",
                "poll_id": f"{house}-{election}",
                "entity_id": entity,
                "lean_id": entity,
                "days_before": 3,
                "n_method": "sample_size_expressed",
                "r": 0.3,
                "e": float(e),
                "sigma": float(sigma) if status == Z_OK else math.nan,
                "input_status": status,
                "notices": "",
            }
        )
    return pd.DataFrame.from_records(records, columns=list(UNIT_COLUMNS))


def row(frame: pd.DataFrame, **keys: str) -> pd.Series:
    mask = np.ones(len(frame), dtype=bool)
    for column, value in keys.items():
        mask &= (frame[column] == value).to_numpy()
    assert mask.sum() == 1, keys
    return frame[mask].iloc[0]


HOUSES = ("ha", "hb", "hc", "hd")
ELECTIONS = ("e1", "e2", "e3")
ENTITIES = ("p1", "p2", "p3", "p4")


def test_a_miss_shared_by_every_house_goes_to_gamma_and_to_every_m_not_to_b() -> None:
    # Every house is 5 pp above the result for p1 at e1, and on target elsewhere.
    rows = [
        (h, el, j, 5.0 if (el == "e1" and j == "p1") else 0.0, 0.5)
        for h in HOUSES
        for el in ELECTIONS
        for j in ENTITIES
    ]
    result = estimate(units_of(*rows), FAST)
    assert result.converged
    gamma = row(result.election_miss, election_id="e1", lean_id="p1")
    assert gamma["gamma_ci90_low"] > 0
    assert gamma["gamma_mean"] > 3.5
    for house in HOUSES:
        bias = row(result.bias, pollster_id=house, lean_id="p1")
        assert bias["b_ci90_low"] < 0 < bias["b_ci90_high"]
        assert abs(bias["b_mean"]) < 0.5
        m = row(result.house_election_error, pollster_id=house, election_id="e1", lean_id="p1")
        assert m["m_ci90_low"] > 0
        assert m["p_m_positive"] > 0.95
        assert m["m_mean"] == pytest.approx(m["b_mean"] + m["gamma_mean"], abs=1e-9)


def test_known_house_terms_and_misses_are_recovered_within_the_interval() -> None:
    b = {"ha": 3.0, "hb": -3.0, "hc": 0.0, "hd": 1.0}
    gamma = {"e1": 4.0, "e2": -2.0, "e3": 0.5}
    sign = {"p1": 1.0, "p2": -1.0, "p3": 0.5, "p4": -0.5}
    rows = [
        (h, el, j, sign[j] * (b[h] + gamma[el]), 0.3)
        for h in HOUSES
        for el in ELECTIONS
        for j in ENTITIES
    ]
    result = estimate(units_of(*rows), FAST)
    for h in HOUSES:
        for j in ENTITIES:
            bias = row(result.bias, pollster_id=h, lean_id=j)
            truth = sign[j] * b[h]
            assert bias["b_ci90_low"] <= truth <= bias["b_ci90_high"], (h, j)
            mean_m = sign[j] * (b[h] + np.mean(list(gamma.values())))
            assert bias["m_ci90_low"] <= mean_m <= bias["m_ci90_high"], (h, j)
            assert bias["status"] == STATUS_OK
    for el in ELECTIONS:
        for j in ENTITIES:
            miss = row(result.election_miss, election_id=el, lean_id=j)
            assert miss["gamma_ci90_low"] <= sign[j] * gamma[el] <= miss["gamma_ci90_high"]


def test_a_single_unit_is_shrunk_towards_zero_with_a_wide_interval() -> None:
    result = estimate(units_of(("ha", "e1", "p1", 6.0, 1.0)), FAST)
    bias = row(result.bias, pollster_id="ha", lean_id="p1")
    assert bias["status"] == STATUS_FEW_UNITS
    assert bias["preliminary"]
    assert 0 < bias["m_mean"] < 6.0
    assert bias["m_ci90_high"] - bias["m_ci90_low"] > 2 * 1.645 * 1.0
    # Alone in its election, b cannot be told apart from the common miss.
    assert bias["b_status"] == B_NOT_IDENTIFIED
    assert math.isnan(bias["b_mean"])
    assert NOTICE_NO_PEER in bias["notices"]


def test_a_unit_without_sigma_is_insufficient_and_never_estimated() -> None:
    units = units_of(
        ("ha", "e1", "p1", 2.0, 1.0),
        ("hb", "e1", "p1", 1.0, 1.0),
        ("hc", "e1", "p1", 9.0, math.nan, Z_NO_SAMPLE_SIZE),
    )
    result = estimate(units, COARSE)
    bias = row(result.bias, pollster_id="hc", lean_id="p1")
    assert bias["status"] == STATUS_INSUFFICIENT
    assert bias["b_status"] == STATUS_INSUFFICIENT
    assert Z_NO_SAMPLE_SIZE in bias["reason"]
    assert bias["n_units"] == 0
    assert not bias["preliminary"]
    estimates = [c for c in BIAS_COLUMNS if c.startswith(("m_", "b_", "p_")) and c != "b_status"]
    assert bias[estimates].isna().all()
    house = row(result.house_election_error, pollster_id="hc")
    assert house["status"] == STATUS_INSUFFICIENT
    assert math.isnan(house["m_mean"])
    # The unit without sigma does not count as a house of the election miss.
    assert row(result.election_miss, election_id="e1", lean_id="p1")["n_houses"] == 2


def test_a_failed_fit_check_empties_every_estimate() -> None:
    # Errors of 20 pp cannot fit inside tau_max = 2 pp: the posterior piles up at the edge.
    rows = [(h, "e1", "p1", 20.0 * (i + 1), 0.5) for i, h in enumerate(HOUSES)]
    result = estimate(units_of(*rows), BayesSettings(grid_points=32, tau_max=2.0))
    assert not result.converged
    assert set(result.bias["status"]) == {STATUS_NOT_CONVERGED}
    assert result.bias["m_mean"].isna().all()
    assert result.house_election_error["m_mean"].isna().all()
    assert result.election_miss["gamma_mean"].isna().all()
    diag = result.diagnostics.set_index("name")["value"]
    assert diag["converged"] == "False"


def test_status_ok_needs_two_units_and_every_row_is_preliminary_up_to_three() -> None:
    rows = [(h, el, "p1", 1.0, 0.5) for h in ("ha", "hb") for el in ELECTIONS]
    result = estimate(units_of(*rows), COARSE)
    assert set(result.bias["status"]) == {STATUS_OK}
    assert result.bias["preliminary"].all()
    assert (result.bias["b_status"] == STATUS_OK).all()


def test_the_output_is_deterministic() -> None:
    rows = [(h, el, "p1", i - 1.5, 0.7) for i, h in enumerate(HOUSES) for el in ELECTIONS]
    first = estimate(units_of(*rows), COARSE)
    second = estimate(units_of(*rows), COARSE)
    pd.testing.assert_frame_equal(first.bias, second.bias)
    pd.testing.assert_frame_equal(first.house_election_error, second.house_election_error)


def test_tau_eps_off_is_the_sampling_only_model() -> None:
    rows = [(h, el, "p1", (-1) ** i * 3.0, 0.3) for i, h in enumerate(HOUSES) for el in ELECTIONS]
    off = estimate(units_of(*rows), BayesSettings(grid_points=32, tau_eps_prior=None))
    diag = off.diagnostics.set_index("name")["value"]
    assert diag["tau_eps_prior"] == "fixed at 0"
    assert "tau_eps_posterior_median" not in diag
    on = estimate(units_of(*rows), COARSE)
    assert float(on.diagnostics.set_index("name")["value"]["tau_eps_posterior_median"]) > 0


def test_a_house_with_one_election_gets_rows_for_that_election_only() -> None:
    rows = [(h, el, "p1", 1.0, 0.5) for h in HOUSES[:3] for el in ELECTIONS]
    rows.append(("hd", "e3", "p1", 4.0, 0.5))
    result = estimate(units_of(*rows), COARSE)
    house = result.house_election_error[result.house_election_error["pollster_id"] == "hd"]
    assert list(house["election_id"]) == ["e3"]
    bias = row(result.bias, pollster_id="hd", lean_id="p1")
    assert bias["n_units"] == 1
    assert bias["elections"] == "e3"
    assert set(result.bias["pollster_id"]) == set(HOUSES)
    assert len(result.bias) == 4


def test_duplicate_units_are_rejected() -> None:
    units = units_of(("ha", "e1", "p1", 1.0, 0.5), ("ha", "e1", "p1", 2.0, 0.5))
    with pytest.raises(MetricsInputError):
        estimate(units, FAST)


# --- Inputs ---------------------------------------------------------------------------------


def z_scores_of(*polls: tuple) -> pd.DataFrame:
    """``z_scores`` rows from ``(poll_id, house, election, final, [(entity, e)], n_method)``."""
    records = []
    for poll_id, house, election, final, entities, n_method in polls:
        for entity, e in entities:
            records.append(
                {
                    "poll_id": poll_id,
                    "pollster_id": house,
                    "election_id": election,
                    "unit_id": f"{house}:{election}",
                    "entity_id": entity,
                    "supporting_party_id": None,
                    "days_before": 5,
                    "in_window": True,
                    "final_poll": final,
                    "s": 0.3,
                    "r": 0.3,
                    "e": e,
                    "n": 1000.0,
                    "n_method": n_method,
                    "deff": 1.5,
                    "se": 1.2,
                    "z": e / 1.2,
                    "z_status": Z_OK,
                }
            )
    return pd.DataFrame.from_records(records, columns=list(Z_SCORE_COLUMNS))


def test_inputs_use_one_final_poll_per_house_and_election() -> None:
    z = z_scores_of(
        ("ha-1", "ha", "e1", False, [("p1", 9.0), ("p2", -9.0), ("_others", 0.0)], "x"),
        ("ha-2", "ha", "e1", True, [("p1", 1.0), ("p2", -1.0), ("_others", 0.0)], "x"),
        ("hb-1", "hb", "e2", True, [("cand-a", 2.0), ("cand-b", -2.0)], "sample_size"),
    )
    units = bayes_inputs(z, attribution="entity")
    assert list(units.columns) == list(UNIT_COLUMNS)
    assert set(units["poll_id"]) == {"ha-2", "hb-1"}
    assert "_others" not in set(units["entity_id"])
    assert len(units) == 4
    mirror = units[units["pollster_id"] == "hb"]
    assert mirror["notices"].str.contains(NOTICE_TWO_CANDIDATE).all()
    assert mirror["notices"].str.contains(NOTICE_N_METHOD).all()
    assert not units[units["pollster_id"] == "ha"]["notices"].str.contains("mirror").any()
    # Extra (non-final) polls never add a unit.
    result = estimate(units, COARSE)
    assert row(result.bias, pollster_id="ha", lean_id="p1")["n_units"] == 1


def test_inputs_reject_two_final_polls_of_one_unit() -> None:
    z = z_scores_of(
        ("ha-1", "ha", "e1", True, [("p1", 1.0), ("p2", -1.0)], "x"),
        ("ha-2", "ha", "e1", True, [("p1", 2.0), ("p2", -2.0)], "x"),
    )
    with pytest.raises(MetricsInputError):
        bayes_inputs(z)


def test_inputs_attribute_a_nominated_candidate_to_its_party() -> None:
    z = z_scores_of(
        ("ha-1", "ha", "parl", True, [("party-x", 1.0), ("party-y", -1.0)], "x"),
        ("ha-2", "ha", "pres", True, [("cand-x", 2.0), ("cand-z", -2.0)], "x"),
    )
    nominations = pd.DataFrame(
        {"election_id": ["pres"], "entity_id": ["cand-x"], "party_id": ["party-x"]}
    )
    units = bayes_inputs(z, nominations, "nominated")
    assert row(units, entity_id="cand-x")["lean_id"] == "party-x"
    assert row(units, entity_id="cand-z")["lean_id"] == "cand-z"


# --- Sensitivity and CLI --------------------------------------------------------------------


def test_prior_sensitivity_runs_every_variant() -> None:
    entities = [("p1", 0.30, 0.25), ("p2", 0.20, 0.25), (OTHERS, 0.50, 0.50)]
    metrics = metrics_of(
        Poll("ha", "e1", entities),
        Poll("hb", "e1", [("p1", 0.22, 0.25), ("p2", 0.28, 0.25), (OTHERS, 0.50, 0.50)]),
    )
    # A coarse grid with a loose tolerance: this test is about the variants, not accuracy.
    coarse = BayesSettings(grid_points=16, grid_tolerance=10.0)
    detail, summary = prior_sensitivity(metrics, settings=coarse)
    assert list(summary["variant"]) == ["baseline", *(v[0] for v in SENSITIVITY_VARIANTS)]
    base = summary.iloc[0]
    assert base["converged"]
    assert base["n_m_changed"] == 0
    assert base["max_abs_change_m"] == 0
    assert set(detail["variant"]) == set(summary["variant"])


def test_prior_parse() -> None:
    assert Prior.parse("halfcauchy:2.5") == Prior("halfcauchy", 2.5)
    assert Prior.parse("uniform").family == "uniform"
    with pytest.raises(ValueError):
        Prior.parse("lognormal:1")


def test_cli_writes_the_tables(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    data_dir = synthetic().write(tmp_path / "data")
    out_dir = tmp_path / "out"
    argv = ["bayes", "--data-dir", str(data_dir), "--output", str(out_dir)]
    assert main([*argv, "--tau-eps-prior", "off"]) == 0
    text = capsys.readouterr().out
    assert "M-4.4" in text
    assert "tau_eps ~ 0 (off)" in text
    for name, columns in (
        ("bias.csv", BIAS_COLUMNS),
        ("election_miss.csv", ELECTION_MISS_COLUMNS),
        ("house_election_error.csv", HOUSE_ELECTION_COLUMNS),
        ("diagnostics.csv", DIAGNOSTIC_COLUMNS),
        ("units.csv", UNIT_COLUMNS),
    ):
        frame = pd.read_csv(out_dir / name)
        assert list(frame.columns) == list(columns)


def test_cli_reports_errors(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert main(["bayes", "--data-dir", str(tmp_path / "missing")]) == 1
    assert "error" in capsys.readouterr().err

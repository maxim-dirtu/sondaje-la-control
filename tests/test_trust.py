"""Tests of the trust score (METHODOLOGY M-5.1 to M-5.3, T-043).

Most tests build the input tables by hand (four fictitious houses ``alfa``, ``beta``, ``gama``
and ``delta``), so that every number can be checked on paper. The last test runs the upstream
commands on the real data into a temporary build directory and checks generic invariants.
"""

import contextlib
import io
import math
import re
from pathlib import Path

import pandas as pd
import pytest

from conftest import RealPipeline
from sondaje.cli import main
from sondaje.config import MethodologyConfig
from sondaje.metrics.trust import (
    ACCURACY,
    BEHAVIOUR,
    BIAS,
    BUILD_INPUTS,
    COMPONENTS,
    DATA_INPUTS,
    SCOPE_VARIANT,
    STATUS_INSUFFICIENT,
    STATUS_NOT_IN_BASIS,
    STATUS_OK,
    TRACK_RECORD,
    TRANSPARENCY,
    TrustInputs,
    TrustSettings,
    analyze,
    certainty_of,
    compute_trust,
    election_weights,
    grade_of,
    percentiles,
    scoped_inputs,
    shrink,
    transparency_items,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
ELECTIONS = {"e1": "2099-01-10", "e2": "2099-05-01", "e3": "2099-05-15"}
HOUSES = {"alfa": ("e1", "e2", "e3"), "beta": ("e1", "e2", "e3"), "gama": ("e1", "e2", "e3")}
FORBIDDEN = re.compile(r"manipul|rigged|fake|intentional|deliberate|favou?rs", re.IGNORECASE)


def frame(rows: list[dict[str, object]], columns: list[str]) -> pd.DataFrame:
    records = [{c: "" if row.get(c) is None else str(row.get(c)) for c in columns} for row in rows]
    return pd.DataFrame.from_records(records, columns=columns)


def poll(house: str, election: str, i: int = 0, **changes: object) -> dict[str, object]:
    row: dict[str, object] = {
        "poll_id": f"{house}-{election}-{i}",
        "pollster_id": house,
        "election_id": election,
        "headline": "true",
        "fieldwork_start": "2099-01-01",
        "fieldwork_end": "2099-01-02",
        "published_date": "2099-01-03",
        "sample_size": "1000",
        "mode": "cati",
        "question_wording": "Q?",
        "weighting_published": "true",
        "moe_published": "true",
        "sponsor_type": "media",
        "sponsor_source": "pollster",
        "verified": "true",
    }
    row.update(changes)
    return row


def make_inputs(
    houses: dict[str, tuple[str, ...]] | None = None,
    ra: dict[str, float] | None = None,
    bias: dict[str, tuple[float, float, float]] | None = None,
    polls: list[dict[str, object]] | None = None,
    convergence: list[dict[str, object]] | None = None,
    herding: list[dict[str, object]] | None = None,
    converged: bool = True,
    bias_status: dict[str, str] | None = None,
) -> TrustInputs:
    """Hand-made inputs. ``bias[h] = (m_mean, p_m_positive, b_mean)``."""
    houses = houses if houses is not None else {**HOUSES, "delta": ("e3",)}
    ra = ra if ra is not None else {"alfa": -1.0, "beta": 0.0, "gama": 1.0, "delta": 3.0}
    bias = (
        bias
        if bias is not None
        else {
            "alfa": (1.0, 0.9, 0.2),
            "beta": (-2.0, 0.05, -0.5),
            "gama": (3.0, 0.99, 2.5),
            "delta": (6.0, 0.999, 0.5),
        }
    )
    bias_status = bias_status or {}
    finals, relative, bias_rows, hee = [], [], [], []
    for house, elections in houses.items():
        for e in elections:
            unit = f"{house}:{e}"
            finals.append(
                {
                    "poll_id": f"{house}-{e}-0",
                    "pollster_id": house,
                    "election_id": e,
                    "unit_id": unit,
                    "final_poll": "True",
                }
            )
            relative.append(
                {
                    "election_id": e,
                    "pollster_id": house,
                    "unit_id": unit,
                    "poll_id": f"{house}-{e}-0",
                    "days_before": 3,
                    "mae_common": 3.0 + ra[house],
                    "n_ref_houses": 2,
                    "ref_mae": 3.0,
                    "ra": ra[house],
                }
            )
            m, p, b = bias[house]
            hee.append(
                {
                    "election_id": e,
                    "pollster_id": house,
                    "lean_id": "x",
                    "entity_id": "x",
                    "e": m,
                    "m_mean": m,
                    "m_ci90_low": m - 2,
                    "m_ci90_high": m + 2,
                    "p_m_positive": p,
                    "p_m_negative": 1 - p,
                    "gamma_mean": m - b,
                    "status": "ok",
                }
            )
        m, p, b = bias[house]
        bias_rows.append(
            {
                "pollster_id": house,
                "lean_id": "x",
                "entities": "x",
                "elections": ";".join(elections),
                "n_units": len(elections),
                "m_mean": m,
                "m_ci90_low": m - 2,
                "m_ci90_high": m + 2,
                "p_m_positive": p,
                "p_m_negative": 1 - p,
                "b_mean": b,
                "p_positive": 0.5,
                "p_negative": 0.5,
                "b_status": "",
                "status": bias_status.get(house, "ok" if len(elections) > 1 else "few_units"),
            }
        )
    if polls is None:
        polls = [
            poll(h, e, sponsor_source="media" if h == "alfa" else "pollster")
            if h != "gama"
            else poll(h, e, question_wording="")
            for h, elections in houses.items()
            for e in elections
        ]
    tables = {
        "final_polls": frame(
            finals, ["poll_id", "pollster_id", "election_id", "unit_id", "final_poll"]
        ),
        "relative_accuracy": frame(
            relative,
            [
                "election_id",
                "pollster_id",
                "unit_id",
                "poll_id",
                "days_before",
                "mae_common",
                "n_ref_houses",
                "ref_mae",
                "ra",
            ],
        ),
        "bias": frame(
            bias_rows,
            [
                "pollster_id",
                "lean_id",
                "entities",
                "elections",
                "n_units",
                "m_mean",
                "m_ci90_low",
                "m_ci90_high",
                "p_m_positive",
                "p_m_negative",
                "b_mean",
                "p_positive",
                "p_negative",
                "b_status",
                "status",
            ],
        ),
        "house_election_error": frame(
            hee,
            [
                "election_id",
                "pollster_id",
                "lean_id",
                "entity_id",
                "e",
                "m_mean",
                "m_ci90_low",
                "m_ci90_high",
                "p_m_positive",
                "p_m_negative",
                "gamma_mean",
                "status",
            ],
        ),
        "bayes_diagnostics": frame(
            [{"name": "converged", "value": str(converged)}], ["name", "value"]
        ),
        "convergence": frame(
            convergence or [], ["election_id", "pollster_id", "entity_id", "flag", "status"]
        ),
        "herding": frame(
            herding or [],
            ["election_id", "pollster_id", "entity_id", "flag", "ci90_high", "status"],
        ),
        "verdicts": frame(
            [{"election_id": "e1", "pollster_id": "alfa", "entity_id": "x", "verdict": "close"}],
            ["election_id", "pollster_id", "entity_id", "verdict"],
        ),
        "elections": frame(
            [{"election_id": k, "election_date": v} for k, v in ELECTIONS.items()],
            ["election_id", "election_date"],
        ),
        "pollsters": frame(
            [{"pollster_id": h, "short_name": h.capitalize()} for h in houses],
            ["pollster_id", "short_name"],
        ),
        "entities": frame([{"entity_id": "x", "short_name": "X"}], ["entity_id", "short_name"]),
        "affiliations": frame(
            [],
            [
                "pollster_id",
                "relation",
                "counterpart_name",
                "period_start",
                "description",
                "verified",
            ],
        ),
    }
    poll_columns = list(poll("h", "e1"))
    return TrustInputs(tables=tables, polls=frame(polls, poll_columns))


def score_of(result, house: str) -> pd.Series:  # type: ignore[no-untyped-def]
    return result.scores.set_index("pollster_id").loc[house]


def component_of(result, house: str, component: str) -> pd.Series:  # type: ignore[no-untyped-def]
    rows = result.components
    rows = rows[(rows["level"] == "component") & (rows["pollster_id"] == house)]
    return rows.set_index("component").loc[component]


# --- M-5.2 rules ----------------------------------------------------------------------------


def test_shrinkage_by_hand_and_the_cap_of_75_at_three_elections() -> None:
    assert shrink(80.0, 3, 3) == pytest.approx((3 * 80 + 3 * 50) / 6)
    assert shrink(20.0, 6, 3) == pytest.approx((6 * 20 + 150) / 9)
    assert shrink(100.0, 3, 3) == pytest.approx(75.0)
    settings = TrustSettings()
    assert grade_of(shrink(100.0, 3, 3), settings) == "B"
    assert grade_of(shrink(100.0, 7, 3), settings) == "A"


@pytest.mark.parametrize(
    ("score", "grade"),
    [
        (85, "A"),
        (84.99, "B"),
        (70, "B"),
        (69.99, "C"),
        (55, "C"),
        (54.99, "D"),
        (40, "D"),
        (39.99, "F"),
        (0, "F"),
        (100, "A"),
    ],
)
def test_grade_boundaries(score: float, grade: str) -> None:
    assert grade_of(score, TrustSettings()) == grade


@pytest.mark.parametrize(
    ("n", "level"), [(0, "low"), (2, "low"), (3, "medium"), (5, "medium"), (6, "high"), (9, "high")]
)
def test_certainty_boundaries(n: int, level: str) -> None:
    assert certainty_of(n, TrustSettings()) == level


def test_mid_rank_percentiles_with_ties() -> None:
    assert percentiles({"a": 1.0, "b": 2.0, "c": 3.0}, higher_is_better=True) == {
        "a": 0.0,
        "b": 50.0,
        "c": 100.0,
    }
    assert percentiles({"a": 1.0, "b": 2.0, "c": 3.0}, higher_is_better=False)["a"] == 100.0
    assert percentiles({"a": 1.0, "b": 1.0, "c": 3.0}, higher_is_better=True) == {
        "a": 25.0,
        "b": 25.0,
        "c": 100.0,
    }
    assert percentiles({"a": 1.0, "b": 1.0}, higher_is_better=True) == {"a": 50.0, "b": 50.0}
    assert math.isnan(percentiles({"a": 1.0}, higher_is_better=True)["a"])


def test_election_weights_halve_every_half_life() -> None:
    from datetime import date

    days = {"old": date(2091, 1, 1), "new": date(2099, 1, 1)}
    weights = election_weights(days, 4.0)
    assert weights["new"] == 1.0
    assert weights["old"] == pytest.approx(
        2 ** -((date(2099, 1, 1) - date(2091, 1, 1)).days / 365.25 / 4)
    )
    assert election_weights(days, None) == {"old": 1.0, "new": 1.0}


# --- Settings -------------------------------------------------------------------------------


def test_weights_must_sum_to_one_and_cover_every_component() -> None:
    with pytest.raises(ValueError, match="sum to 1"):
        TrustSettings(weights=dict.fromkeys(COMPONENTS, 0.3))
    with pytest.raises(ValueError, match="keys"):
        TrustSettings(weights={ACCURACY: 1.0})
    assert sum(TrustSettings().weights.values()) == pytest.approx(1.0)


def test_weights_and_n0_are_read_from_the_settings() -> None:
    inputs = make_inputs()
    weights = {ACCURACY: 1.0, BIAS: 0.0, TRANSPARENCY: 0.0, BEHAVIOUR: 0.0, TRACK_RECORD: 0.0}
    config = MethodologyConfig(trust_weights=weights, n0=0)
    result = compute_trust(inputs, TrustSettings.from_config(config))
    alfa = score_of(result, "alfa")
    assert alfa["raw_score"] == pytest.approx(100.0)
    assert alfa["score"] == pytest.approx(100.0)
    assert alfa["grade"] == "A"
    assert set(result.settings["parameter"]) >= {f"weight_{c}" for c in COMPONENTS} | {"n0"}
    row = result.settings.set_index("parameter").loc["weight_relative_accuracy"]
    assert float(row["value"]) == 1.0


# --- The score on hand-made inputs ----------------------------------------------------------


def test_the_weighted_score_by_hand() -> None:
    result = compute_trust(make_inputs())
    # Accuracy (lower ra is better): alfa 100, beta 50, gama 0. Bias |m|*P(side): alfa 0.9,
    # beta 1.9, gama 2.97 -> 100, 50, 0. Transparency: alfa 6/7 (client named by the media),
    # beta 7/7, gama 6/7 (no wording) -> 25, 100, 25. Behaviour and track record tied -> 50.
    expected_raw = {
        "alfa": 0.35 * 100 + 0.30 * 100 + 0.15 * 25 + 0.10 * 50 + 0.10 * 50,
        "beta": 0.35 * 50 + 0.30 * 50 + 0.15 * 100 + 0.10 * 50 + 0.10 * 50,
        "gama": 0.35 * 0 + 0.30 * 0 + 0.15 * 25 + 0.10 * 50 + 0.10 * 50,
    }
    expected_grade = {"alfa": "C", "beta": "D", "gama": "F"}
    for house, raw in expected_raw.items():
        row = score_of(result, house)
        assert row["raw_score"] == pytest.approx(raw)
        assert row["score"] == pytest.approx((3 * raw + 3 * 50) / 6)
        assert row["max_score"] == pytest.approx(75.0)
        assert row["grade"] == expected_grade[house]
        assert row["grade_status"] == "graded"
        assert row["provisional"]
        assert row["certainty"] == "medium"
    bias = component_of(result, "gama", BIAS)
    assert bias["raw_value"] == pytest.approx(3.0 * 0.99)
    assert component_of(result, "beta", BIAS)["raw_value"] == pytest.approx(2.0 * 0.95)
    assert component_of(result, "alfa", TRANSPARENCY)["raw_value"] == pytest.approx(600 / 7)
    points = result.components[
        (result.components["pollster_id"] == "alfa") & (result.components["level"] == "component")
    ]["points"].sum()
    assert points == pytest.approx(expected_raw["alfa"])


def test_no_grade_below_three_elections() -> None:
    result = compute_trust(make_inputs())
    delta = score_of(result, "delta")
    assert delta["n_elections"] == 1
    assert delta["grade"] == ""
    assert delta["grade_status"] == "no_grade_yet"
    assert math.isnan(delta["score"]) and math.isnan(delta["raw_score"])
    assert delta["certainty"] == "low"
    assert delta["provisional"]
    comp = component_of(result, "delta", ACCURACY)
    assert comp["status"] == "not_rated"
    assert comp["raw_value"] == pytest.approx(3.0)
    assert math.isnan(comp["percentile"])
    # A house below the minimum does not move the others' percentiles (D-1).
    assert component_of(result, "gama", ACCURACY)["pool_size"] == 3
    summary = result.explanations[
        (result.explanations["pollster_id"] == "delta") & (result.explanations["kind"] == "summary")
    ]
    assert summary["code"].tolist() == ["no_grade_yet"]


def test_two_elections_give_no_grade_and_three_give_one() -> None:
    houses = {
        "alfa": ("e1", "e2"),
        "beta": ("e1", "e2", "e3"),
        "gama": ("e1", "e2", "e3"),
        "delta": ("e1", "e2", "e3"),
    }
    result = compute_trust(make_inputs(houses=houses))
    assert score_of(result, "alfa")["grade_status"] == "no_grade_yet"
    assert score_of(result, "alfa")["certainty"] == "low"
    assert score_of(result, "beta")["grade_status"] == "graded"
    assert component_of(result, "beta", TRACK_RECORD)["pool_size"] == 3


def test_a_missing_component_is_insufficient_data_never_a_value() -> None:
    result = compute_trust(make_inputs(bias_status={"gama": "insufficient_data"}))
    gama = component_of(result, "gama", BIAS)
    assert gama["status"] == STATUS_INSUFFICIENT
    assert math.isnan(gama["raw_value"]) and math.isnan(gama["percentile"])
    assert math.isnan(gama["points"])
    row = score_of(result, "gama")
    assert row["grade_status"] == STATUS_INSUFFICIENT
    assert row["grade"] == ""
    assert math.isnan(row["score"])
    assert "systematic_bias" in row["reason"]
    # The others are ranked among the two houses left, not with an imputed third value.
    assert component_of(result, "alfa", BIAS)["pool_size"] == 2
    missing = result.explanations[
        (result.explanations["pollster_id"] == "gama")
        & (result.explanations["kind"] == "missing_input")
    ]
    assert missing["component"].tolist() == [BIAS]


def test_a_bias_model_that_did_not_converge_gives_no_bias_component() -> None:
    result = compute_trust(make_inputs(converged=False))
    for house in ("alfa", "beta", "gama"):
        assert component_of(result, house, BIAS)["status"] == STATUS_INSUFFICIENT
        assert score_of(result, house)["grade_status"] == STATUS_INSUFFICIENT


# --- Transparency (M-5.3) and behaviour (M-5.1d) --------------------------------------------


def test_the_client_item_scores_only_when_the_pollster_names_the_client() -> None:
    polls = frame(
        [
            poll("alfa", "e1", 0, sponsor_source="pollster"),
            poll("alfa", "e1", 1, sponsor_source="media"),
            poll("alfa", "e1", 2, sponsor_type="not_disclosed", sponsor_source=""),
            poll("alfa", "e1", 3, sponsor_type="self", sponsor_source="pollster"),
        ],
        list(poll("h", "e1")),
    )
    items = transparency_items(polls)
    assert items["client"].tolist() == [1.0, 0.0, 0.0, 1.0]
    assert items["sample_size"].tolist() == [1.0] * 4


def test_transparency_counts_headline_polls_published_before_the_vote_and_undated_polls() -> None:
    polls = (
        [
            poll("alfa", "e1", 0),
            poll("alfa", "e1", 1, headline="false", mode=""),
            poll("alfa", "e1", 2, published_date="2099-01-10", mode=""),
            poll("alfa", "e1", 3, fieldwork_start="", fieldwork_end=""),
        ]
        + [poll(h, e) for h in ("beta", "gama") for e in HOUSES[h]]
        + [poll("alfa", e) for e in ("e2", "e3")]
    )
    result = compute_trust(make_inputs(polls=polls))
    parts = result.components[
        (result.components["pollster_id"] == "alfa")
        & (result.components["component"] == TRANSPARENCY)
        & (result.components["level"] == "part")
    ].set_index("part")
    # 4 polls count: the scenario and the poll published on election day do not.
    assert parts.loc["mode", "inputs"] == "4 of 4 polls"
    assert parts.loc["fieldwork_dates", "raw_value"] == pytest.approx(75.0)


def test_party_commissioned_polls_count_whatever_the_sponsor_source() -> None:
    polls = [poll(h, e) for h in ("alfa", "beta", "gama") for e in HOUSES[h]]
    polls[0] = poll("alfa", "e1", sponsor_type="party", sponsor_source="media")
    polls[1] = poll("alfa", "e2", sponsor_type="candidate", sponsor_source="pollster")
    result = compute_trust(make_inputs(polls=polls))
    part = result.components[
        (result.components["pollster_id"] == "alfa")
        & (result.components["part"] == "party_commissioned")
    ].iloc[0]
    assert part["raw_value"] == pytest.approx(2 / 3)
    assert component_of(result, "alfa", BEHAVIOUR)["raw_value"] == pytest.approx(2 / 3)
    assert component_of(result, "alfa", BEHAVIOUR)["percentile"] == 0.0
    assert component_of(result, "beta", BEHAVIOUR)["percentile"] == 75.0


def conv(house: str, election: str, entity: str = "x", flag: object = False) -> dict[str, object]:
    return {
        "election_id": election,
        "pollster_id": house,
        "entity_id": entity,
        "flag": flag,
        "status": STATUS_OK,
    }


def test_a_flag_check_evaluable_for_only_some_houses_is_left_out_for_everyone() -> None:
    inputs = make_inputs(convergence=[conv("alfa", "e1", flag=True)])
    result = compute_trust(inputs)
    for house in ("alfa", "beta", "gama"):
        part = result.components[
            (result.components["pollster_id"] == house)
            & (result.components["part"] == "convergence")
        ].iloc[0]
        assert part["status"] == STATUS_NOT_IN_BASIS
        assert component_of(result, house, BEHAVIOUR)["raw_value"] == 0.0
    codes = result.explanations.loc[result.explanations["pollster_id"] == "alfa", "code"]
    assert "convergence_flag" in set(codes)
    # Variant H1 counts the flag among the evaluated units; H2 (strict) has no score.
    evaluated = compute_trust(inputs, TrustSettings(behaviour_basis="evaluated"))
    assert component_of(evaluated, "alfa", BEHAVIOUR)["raw_value"] == 1.0
    strict = compute_trust(inputs, TrustSettings(behaviour_basis="strict"))
    assert component_of(strict, "beta", BEHAVIOUR)["status"] == STATUS_INSUFFICIENT


def test_flags_enter_when_every_house_was_evaluated_and_others_never_count() -> None:
    rows = [conv(h, "e1") for h in ("alfa", "beta", "gama")]
    rows += [conv("alfa", "e2", flag=True), conv("beta", "e1", entity="_others", flag=True)]
    result = compute_trust(make_inputs(convergence=rows))
    alfa = component_of(result, "alfa", BEHAVIOUR)
    assert alfa["raw_value"] == pytest.approx(0.5)  # 1 flagged of 2 evaluated (house, election)
    assert component_of(result, "beta", BEHAVIOUR)["raw_value"] == 0.0


def test_a_herding_flag_counts_only_when_its_interval_lies_below_one() -> None:
    rows = [
        {
            "election_id": "e1",
            "pollster_id": h,
            "entity_id": "x",
            "flag": flag,
            "ci90_high": hi,
            "status": STATUS_OK,
        }
        for h, flag, hi in (("alfa", True, 0.9), ("beta", True, 1.4), ("gama", False, 2.0))
    ]
    result = compute_trust(make_inputs(herding=rows))
    assert component_of(result, "alfa", BEHAVIOUR)["raw_value"] == 1.0
    assert component_of(result, "beta", BEHAVIOUR)["raw_value"] == 0.0


# --- Explanations, sensitivity, CLI ---------------------------------------------------------


def test_explanations_are_neutral_and_cite_the_components() -> None:
    result = compute_trust(make_inputs(convergence=[conv("alfa", "e1", flag=True)]))
    assert not result.explanations["text"].str.contains(FORBIDDEN).any()
    alfa = result.explanations[result.explanations["pollster_id"] == "alfa"]
    assert alfa.iloc[0]["kind"] == "summary"
    assert "X" not in alfa.iloc[0]["text"].split()  # no party in the first line (ADR-0010)
    strongest = alfa[alfa["kind"] == "strongest_component"]
    assert set(strongest["code"]) == {ACCURACY}
    assert "M-5.1a" in strongest.iloc[0]["text"]
    gama = result.explanations[result.explanations["pollster_id"] == "gama"]
    assert set(gama.loc[gama["kind"] == "weakest_component", "code"]) == {ACCURACY}


def write_tables(inputs: TrustInputs, build: Path, data: Path) -> None:
    for key, (rel, _) in BUILD_INPUTS.items():
        (build / rel).parent.mkdir(parents=True, exist_ok=True)
        frame = inputs.tables.get(key)
        if frame is None:  # the fit on every analysis election: here the same as the graded one
            frame = inputs[key.removesuffix("_all")]
        frame.to_csv(build / rel, index=False)
    for key, rel in DATA_INPUTS.items():
        (data / rel).parent.mkdir(parents=True, exist_ok=True)
        inputs[key].to_csv(data / rel, index=False)
    for house, polls in inputs.polls.groupby("pollster_id"):
        (data / "polls" / str(house)).mkdir(parents=True, exist_ok=True)
        polls.to_csv(data / "polls" / str(house) / "polls.csv", index=False)


def test_cli_writes_the_tables(tmp_path: Path) -> None:
    build, data, out = tmp_path / "build", tmp_path / "data", tmp_path / "trust"
    write_tables(make_inputs(), build, data)
    sink = io.StringIO()
    argv = ["trust", "--build-dir", str(build), "--data-dir", str(data), "--output", str(out)]
    with contextlib.redirect_stdout(sink):
        assert main(argv) == 0
    for name in ("components", "scores", "explanations", "settings", "sensitivity"):
        assert (out / f"{name}.csv").is_file()
    scores = pd.read_csv(out / "scores.csv", keep_default_na=False)
    assert scores.set_index("pollster_id").loc["alfa", "grade"] == "C"
    sensitivity = pd.read_csv(out / "sensitivity.csv")
    assert set(sensitivity["variant"]) >= {"R1", "B2", "H1", "P1", "W1"}


def test_cli_reports_missing_inputs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["trust", "--build-dir", str(tmp_path), "--data-dir", str(tmp_path)]) == 1
    assert "sondaje bayes" in capsys.readouterr().err


# --- Real data ------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def real_build(real_pipeline: RealPipeline) -> Path:
    return real_pipeline.build_dir


def test_real_data(real_build: Path, tmp_path: Path) -> None:
    out = tmp_path / "trust"
    argv = [
        "trust",
        "--build-dir",
        str(real_build),
        "--data-dir",
        str(REPO_ROOT / "data"),
        "--output",
        str(out),
        "--no-sensitivity",
    ]
    with contextlib.redirect_stdout(io.StringIO()):
        assert main(argv) == 0
    scores = pd.read_csv(out / "scores.csv", keep_default_na=False).set_index("pollster_id")
    assert scores.loc["verifield", "grade_status"] == "no_grade_yet"
    assert scores.loc["verifield", "certainty"] == "low"
    for house, row in scores.iterrows():
        assert str(row["provisional"]) == "True"
        if int(row["n_elections"]) >= 3:
            assert row["grade_status"] in {"graded", STATUS_INSUFFICIENT}
            assert row["certainty"] == "medium"
            n = int(row["n_elections"])
            assert float(row["max_score"]) == pytest.approx((100 * n + 3 * 50) / (n + 3))
            if row["grade_status"] == "graded":
                assert row["grade"] in {"B", "C", "D", "F"}, house
    explanations = pd.read_csv(out / "explanations.csv", keep_default_na=False)
    assert not explanations["text"].str.contains(FORBIDDEN).any()
    assert set(explanations["pollster_id"]) == set(scores.index)
    components = pd.read_csv(out / "components.csv", keep_default_na=False)
    top = components[components["level"] == "component"]
    assert len(top) == 5 * len(scores)
    empty = top[top["status"] != STATUS_OK]
    assert (empty["percentile"] == "").all()


# --- Grade scope (ADR-0020, T-070) ------------------------------------------------------------


def test_an_election_outside_graded_elections_enters_no_input_but_variant_g1() -> None:
    hand = make_inputs(houses=HOUSES)
    tables = dict(hand.tables)
    tables["bias"] = tables["bias"].assign(elections="e1;e2", n_units="2")  # the graded fit
    # The fit on every analysis election: a different m, so that G1 shows which fit it reads.
    tables["bias_all"] = tables["bias"].assign(m_mean="9.0", elections="e1;e2;e3")
    config = MethodologyConfig(analysis_elections=None, graded_elections=("e1", "e2"))
    scoped = scoped_inputs(tables, hand.polls, config)
    for key in ("final_polls", "relative_accuracy", "house_election_error", "verdicts"):
        assert "e3" not in set(scoped[key]["election_id"]), key
    assert "e3" not in set(scoped["elections"]["election_id"])
    assert "e3" not in set(scoped.polls["election_id"])
    result = analyze(scoped)
    assert set(result.scores["n_elections"]) == {2}
    assert set(result.scores["grade_status"]) == {"no_grade_yet"}
    assert not result.components["part"].eq("e3").any()
    assert not result.components["inputs"].str.contains("e3").any()
    settings = result.settings.set_index("parameter")["value"]
    assert settings["graded_elections"] == "e1;e2"
    bias = result.components[(result.components["component"] == BIAS)]
    assert bias["sources"].str.contains("build/bayes/graded/bias.csv").all()
    # Variant G1 grades e3 too, with the fit on every analysis election.
    g1 = result.sensitivity[result.sensitivity["variant"] == SCOPE_VARIANT[0]]
    g1 = g1.set_index("pollster_id")
    assert set(g1["n_elections"]) == {3} and set(g1["baseline_n_elections"]) == {2}
    assert set(g1["grade_status"]) == {"graded"}
    assert set(g1["certainty"]) == {"medium"} and set(g1["baseline_certainty"]) == {"low"}
    every = scoped.every_election
    assert every is not None and set(every["bias"]["m_mean"]) == {"9.0"}
    assert set(every["final_polls"]["election_id"]) == {"e1", "e2", "e3"}


def test_every_grade_is_provisional_while_the_weights_are_not_validated() -> None:
    houses = dict.fromkeys(("alfa", "beta", "gama"), ("e1", "e2", "e3", "e4"))
    hand = make_inputs(houses=houses)
    tables = dict(hand.tables)
    tables["elections"] = frame(
        [
            {"election_id": k, "election_date": v}
            for k, v in {**ELECTIONS, "e4": "2099-06-01"}.items()
        ],
        ["election_id", "election_date"],
    )
    inputs = TrustInputs(tables=tables, polls=hand.polls)
    scores = compute_trust(inputs).scores
    assert set(scores["n_elections"]) == {4}
    assert scores["provisional"].all()
    validated = compute_trust(inputs, TrustSettings(weights_validated=True)).scores
    assert not validated["provisional"].any()


def test_real_data_the_annulled_round_is_descriptive_only(real_build: Path, tmp_path: Path) -> None:
    """ADR-0020: pres-2024-r1 is in every descriptive output and in no input of M-5."""
    annulled = "pres-2024-r1"
    descriptive = [
        "prep/polls.csv",
        "prep/rows.csv",
        "errors/final_polls.csv",
        "errors/entity_errors.csv",
        "relative/relative_accuracy.csv",
        "relative/house_effects.csv",
        "m3/effects.csv",
        "significance/z_scores.csv",
        "significance/tests.csv",
        "campaign_accuracy/verdicts.csv",
        "campaign_accuracy/common_miss.csv",
        "bayes/house_election_error.csv",
        "bayes/election_miss.csv",
        "convergence/flags.csv",
        "herding/ratios.csv",
    ]
    for rel in descriptive:
        table = pd.read_csv(real_build / rel, dtype=str, keep_default_na=False)
        column = "election_id" if "election_id" in table.columns else "elections"
        assert table[column].str.contains(annulled).any(), rel
    polls = pd.read_csv(real_build / "prep/polls.csv", dtype=str, keep_default_na=False)
    assert set(polls.loc[polls["election_id"] == annulled, "election_status"]) == {"annulled"}
    assert set(polls.loc[polls["election_id"] != annulled, "election_status"]) == {"held"}
    bias = pd.read_csv(real_build / "bayes/bias.csv", dtype=str, keep_default_na=False)
    assert bias["elections"].str.contains(annulled).any()
    # The M-5 inputs: the graded fit, and the score's own tables.
    for rel in ("bayes/graded/bias.csv", "bayes/graded/house_election_error.csv"):
        assert annulled not in (real_build / rel).read_text(encoding="utf-8"), rel
    out = tmp_path / "trust"
    argv = ["trust", "--build-dir", str(real_build), "--data-dir", str(REPO_ROOT / "data")]
    with contextlib.redirect_stdout(io.StringIO()):
        assert main([*argv, "--output", str(out)]) == 0
    for name in ("components", "scores", "explanations", "settings"):
        assert annulled not in (out / f"{name}.csv").read_text(encoding="utf-8"), name
    settings = pd.read_csv(out / "settings.csv", keep_default_na=False).set_index("parameter")
    assert (
        settings.loc["graded_elections", "value"]
        == "ep-2024;parl-2024-cd;pres-2025-r1;pres-2025-r2"
    )
    # Variant G1 grades it: one more election for every house with a final poll in it.
    sensitivity = pd.read_csv(out / "sensitivity.csv", keep_default_na=False)
    g1 = sensitivity[sensitivity["variant"] == SCOPE_VARIANT[0]].set_index("pollster_id")
    finals = pd.read_csv(real_build / "errors/final_polls.csv", dtype=str, keep_default_na=False)
    houses = set(finals.loc[finals["election_id"] == annulled, "pollster_id"])
    for house, row in g1.iterrows():
        assert row["n_elections"] == row["baseline_n_elections"] + (house in houses), house

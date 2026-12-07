"""Tests for the convergence flag and its calibration grid (sondaje.metrics.convergence, M-3.3).

The rule is tested on synthetic M-3 input tables (built with the helper of the market tests)
and, through :func:`sondaje.prep.prepare`, on fictitious data dated 2099. The last tests run on
the real data with generic invariants only.
"""

import math
from pathlib import Path

import pandas as pd
import pytest

from conftest import real_scope
from sondaje.cli import main
from sondaje.config import MethodologyConfig
from sondaje.metrics.convergence import (
    EDGE_TOLERANCE,
    FEW_POLLS,
    FINAL_LACKS_ENTITY,
    FINAL_MEASURES,
    FINAL_NO_REFERENCE,
    FINAL_WINDOW_MEAN,
    FLAG_COLUMNS,
    GRID_COLUMNS,
    M25_HE,
    NO_EARLY_POLLS,
    NO_FINAL_POLL,
    NOTE,
    QUANTITY_COLUMNS,
    STATUS_INSUFFICIENT,
    ConvergenceConfig,
    Variation,
    apply_rule,
    calibration_grid,
    compute_convergence,
    convergence_flag,
    convergence_quantities,
    final_polls,
    flag_probability_if_constant,
    grid_variations,
    summarize,
)
from sondaje.metrics.market import STATUS_OK, campaign_rows, house_deviations
from sondaje.prep import prepare
from sondaje.report import BANNED_WORDS
from sondaje.stats.significance import PRELIMINARY_MAX_ELECTIONS
from test_metrics_market import campaign as campaign_table
from test_prep import Synth, candidate

REPO_ROOT = Path(__file__).resolve().parents[1]
ELECTION = "pres-2099-r1"
ELECTION_DATE = pd.Timestamp("2099-11-01")
WINDOW = 28

REFERENCE = [("beta", days, {"x": 30.0}) for days in range(110, 0, -8)] + [
    ("gama", days, {"x": 30.0}) for days in range(106, 0, -8)
]
"""Two reference houses, flat at 30 pp, polling every 8 days up to the vote: the market of
the other houses is 30 pp at every date."""

EARLY_DAYS = (100, 80, 60, 40)


def alfa(early: float, final: float, *, early_days=EARLY_DAYS, final_days: int = 3) -> list:
    """House ``alfa``: ``early`` pp in the early campaign, ``final`` pp in its final poll."""
    polls = [("alfa", days, {"x": early}) for days in early_days]
    if final_days is not None:
        polls.append(("alfa", final_days, {"x": final}))
    return polls


def finals_of(table: pd.DataFrame, window_days: int = WINDOW) -> pd.DataFrame:
    """The latest poll of each house inside the final window (the M-1.3 final poll)."""
    inside = table[table["days_before"] <= window_days]
    latest = inside.sort_values("days_before").groupby(["pollster_id", "election_id"]).head(1)
    return pd.DataFrame(
        {
            "pollster_id": latest["pollster_id"],
            "election_id": latest["election_id"],
            "final_poll_id": latest["poll_id"],
            "final_days_before": latest["days_before"].astype(int),
        }
    ).drop_duplicates()


def flags_for(
    polls: list,
    c1: float = 2.0,
    c2: float = 0.33,
    config: ConvergenceConfig | None = None,
    min_early_polls: int = 3,
) -> pd.DataFrame:
    table = campaign_table(REFERENCE + polls)
    quantities = convergence_quantities(table, finals_of(table), WINDOW)
    return apply_rule(quantities, c1, c2, config, min_early_polls=min_early_polls, n_elections=1)


def unit(flags: pd.DataFrame, house: str = "alfa", entity: str = "x") -> pd.Series:
    found = flags[(flags["pollster_id"] == house) & (flags["entity_id"] == entity)]
    assert len(found) == 1
    return found.iloc[0]


# --- The rule -------------------------------------------------------------------------------


def test_a_house_far_off_early_and_on_the_market_at_the_end_is_flagged() -> None:
    row = unit(flags_for(alfa(34.0, 30.0)))
    assert row["status"] == STATUS_OK
    assert row["che_early"] == pytest.approx(4.0)
    assert row["he_final_vs_market"] == pytest.approx(0.0, abs=1e-9)
    assert row["n_early"] == 4
    assert row["n_final"] == 1
    assert row["ratio"] == pytest.approx(0.0, abs=1e-9)
    assert row["shift"] == pytest.approx(-4.0)
    assert bool(row["flag"]) is True
    assert row["early_ref_houses"] == "beta,gama"


def test_a_constant_deviation_is_not_flagged() -> None:
    row = unit(flags_for(alfa(34.0, 34.0)))
    assert row["status"] == STATUS_OK
    assert row["che_early"] == pytest.approx(4.0)
    assert row["he_final_vs_market"] == pytest.approx(4.0)
    assert row["ratio"] == pytest.approx(1.0)
    assert bool(row["flag"]) is False


def test_a_house_within_c1_is_not_flagged() -> None:
    row = unit(flags_for(alfa(31.5, 30.0)))
    assert row["status"] == STATUS_OK
    assert row["che_early"] == pytest.approx(1.5)
    assert bool(row["flag"]) is False


def test_a_negative_early_deviation_is_treated_like_a_positive_one() -> None:
    assert bool(unit(flags_for(alfa(26.0, 30.0)))["flag"]) is True
    assert bool(unit(flags_for(alfa(26.0, 26.0)))["flag"]) is False


def test_the_rule_includes_both_edges() -> None:
    assert convergence_flag(2.0, 0.0, 2.0, 0.33)  # |che_early| = c1
    assert not convergence_flag(2.0 - 1e-6, 0.0, 2.0, 0.33)
    assert convergence_flag(4.0, 4.0 * 0.33, 2.0, 0.33)  # |he| = c2 * |che_early|
    assert not convergence_flag(4.0, 4.0 * 0.33 + 1e-6, 2.0, 0.33)
    assert convergence_flag(-4.0, -1.32, 2.0, 0.33)
    assert convergence_flag(4.0, -1.32, 2.0, 0.33)  # the gap closed beyond the market
    assert not convergence_flag(4.0, -1.33 - 1e-6, 2.0, 0.33)
    assert EDGE_TOLERANCE < 1e-6


def test_thresholds_equal_to_the_computed_values_are_inside_the_flag() -> None:
    flags = flags_for(alfa(34.0, 31.0))
    row = unit(flags)
    che, final = abs(row["che_early"]), abs(row["he_final_vs_market"])
    assert che == pytest.approx(4.0)
    assert final == pytest.approx(1.0)
    assert bool(unit(flags_for(alfa(34.0, 31.0), c1=che, c2=final / che))["flag"]) is True
    assert bool(unit(flags_for(alfa(34.0, 31.0), c1=che + 1e-6))["flag"]) is False
    assert bool(unit(flags_for(alfa(34.0, 31.0), c2=final / che - 1e-6))["flag"]) is False


def test_insufficient_data_is_explicit_and_never_imputed() -> None:
    cases = {
        NO_FINAL_POLL: alfa(34.0, 30.0, final_days=None),
        FEW_POLLS: alfa(34.0, 30.0, early_days=(60, 40)),
        NO_EARLY_POLLS: alfa(30.0, 30.0, early_days=(10,), final_days=5),
    }
    for reason, polls in cases.items():
        flags = flags_for(polls)
        row = unit(flags)
        assert row["status"] == STATUS_INSUFFICIENT
        assert row["reason"].split(";") == [reason]
        assert pd.isna(row["flag"])
        assert flags.loc[flags["status"] == STATUS_OK, "flag"].notna().all()
    no_final = unit(flags_for(cases[NO_FINAL_POLL]))
    assert no_final["che_early"] == pytest.approx(4.0)  # shown, not used
    assert math.isnan(no_final["he_final_vs_market"])
    assert no_final["final_poll_id"] == ""
    assert math.isnan(unit(flags_for(cases[NO_EARLY_POLLS]))["che_early"])


def test_with_few_houses_one_converging_house_moves_the_others_market() -> None:
    # With two reference houses, alfa's early +6 pp lifts the early market of beta and gama
    # by about 2 pp, and its final poll on the market removes that: beta and gama show the
    # same early deviation that narrowed, without any change in their own polls.
    flags = flags_for(alfa(36.0, 30.0))
    assert bool(unit(flags)["flag"]) is True
    for house in ("beta", "gama"):
        row = unit(flags, house)
        assert row["che_early"] < -1.5
        assert abs(row["he_final_vs_market"]) < abs(row["che_early"])


def test_a_final_poll_without_a_market_or_without_the_entity_is_insufficient() -> None:
    reference = [("beta", days, {"x": 30.0}) for days in range(110, 39, -8)]
    polls = alfa(34.0, 30.0, final_days=3)
    table = campaign_table(reference + polls)
    flags = apply_rule(
        convergence_quantities(table, finals_of(table), WINDOW), 2.0, 0.33, n_elections=1
    )
    assert unit(flags)["reason"] == FINAL_NO_REFERENCE  # no other poll within 28 days

    table = campaign_table(
        REFERENCE + [("alfa", days, {"x": 34.0, "y": 10.0}) for days in EARLY_DAYS]
    )
    table = pd.concat([table, campaign_table([("alfa", 3, {"x": 30.0})])], ignore_index=True)
    flags = apply_rule(
        convergence_quantities(table, finals_of(table), WINDOW), 2.0, 0.33, n_elections=1
    )
    assert FINAL_LACKS_ENTITY in unit(flags, entity="y")["reason"]
    assert bool(unit(flags)["flag"]) is True


def test_che_early_is_the_m32_effect_over_the_early_polls_against_the_full_market() -> None:
    trend = [
        (house, days, {"x": 25.0 + 0.05 * (120 - days) + offset})
        for house, offset, start in (("beta", 1.0, 110), ("gama", -1.0, 106))
        for days in range(start, 0, -8)
    ]
    polls = [("alfa", days, {"x": 32.0 + 0.05 * (120 - days)}) for days in (100, 80, 60, 40)]
    polls += [("alfa", 20, {"x": 31.0}), ("alfa", 3, {"x": 31.0})]
    table = campaign_table(trend + polls)
    deviations = house_deviations(table)
    own = deviations[(deviations["pollster_id"] == "alfa") & deviations["evaluated"]]
    row = unit(apply_rule(convergence_quantities(table, finals_of(table), WINDOW), 2.0, 0.33))
    assert row["che_early"] == pytest.approx(
        own.loc[own["days_before"] > WINDOW, "deviation"].mean()
    )
    final = own.loc[own["days_before"] == 3, "deviation"].iloc[0]
    assert row["he_final_vs_market"] == pytest.approx(final)
    window_mean = own.loc[own["days_before"] <= WINDOW, "deviation"].mean()
    assert row["final_window_mean"] == pytest.approx(window_mean)
    assert row["n_final"] == 2
    assert row["che_early_ci90_low"] < row["che_early"] < row["che_early_ci90_high"]
    assert row["he_final_se"] > 0


def test_final_measure_and_interval_options() -> None:
    polls = [*alfa(34.0, 30.0), ("alfa", 20, {"x": 34.0})]
    default = unit(flags_for(polls))
    assert bool(default["flag"]) is True
    mean = unit(flags_for(polls, config=ConvergenceConfig(final_measure=FINAL_WINDOW_MEAN)))
    assert mean["he_final_vs_market"] == pytest.approx(2.0)
    assert bool(mean["flag"]) is False
    # Without M-2.5 house effects, the m25_he measure is insufficient.
    m25 = unit(flags_for(polls, config=ConvergenceConfig(final_measure=M25_HE)))
    assert m25["status"] == STATUS_INSUFFICIENT
    # A constant early deviation has no spread, so its interval is the sampling one.
    assert ConvergenceConfig().require_early_interval is True
    assert bool(default["early_excludes_zero"]) is True
    relaxed = unit(flags_for(polls, config=ConvergenceConfig(require_early_interval=False)))
    assert bool(relaxed["flag"]) is True
    with pytest.raises(ValueError, match="final_measure"):
        ConvergenceConfig(final_measure="last")
    with pytest.raises(ValueError, match="early_regimes"):
        ConvergenceConfig(early_regimes="first")
    with pytest.raises(ValueError, match="min_early_polls"):
        ConvergenceConfig(min_early_polls=0)
    assert FINAL_MEASURES[0] == "final_poll"


def test_an_early_interval_that_includes_zero_is_not_flagged_by_default() -> None:
    # Early polls at 28, 40, 28, 40 pp: mean +4 pp against a market at 30, but the spread
    # gives a 90% interval that includes 0. Only the relaxed rule flags the house.
    polls = [("alfa", days, {"x": y}) for days, y in zip(EARLY_DAYS, (28, 40, 28, 40), strict=True)]
    polls.append(("alfa", 3, {"x": 30.0}))
    row = unit(flags_for(polls))
    assert row["che_early"] == pytest.approx(4.0)
    assert row["che_early_ci90_low"] < 0 < row["che_early_ci90_high"]
    assert bool(row["early_excludes_zero"]) is False
    assert row["status"] == STATUS_OK
    assert bool(row["flag"]) is False
    assert row["p_flag_if_constant"] == 0.0
    relaxed = unit(flags_for(polls, config=ConvergenceConfig(require_early_interval=False)))
    assert bool(relaxed["flag"]) is True


def test_flag_probability_if_constant() -> None:
    assert flag_probability_if_constant(4.0, 2.0, 2.0, 0.5) == pytest.approx(0.157305, abs=1e-6)
    assert flag_probability_if_constant(-4.0, 2.0, 2.0, 0.5) == pytest.approx(0.157305, abs=1e-6)
    assert flag_probability_if_constant(1.0, 2.0, 2.0, 0.5) == 0.0  # below c1: never flagged
    assert flag_probability_if_constant(4.0, 0.01, 2.0, 0.33) == pytest.approx(0.0)
    assert math.isnan(flag_probability_if_constant(4.0, math.nan, 2.0, 0.33))
    small = flag_probability_if_constant(4.0, 1.0, 2.0, 0.33)
    large = flag_probability_if_constant(4.0, 3.0, 2.0, 0.33)
    assert 0 < small < large < 1


# --- Through sondaje.prep -------------------------------------------------------------------


def synthetic_date(days: int) -> str:
    return (ELECTION_DATE - pd.Timedelta(days=days)).date().isoformat()


def poll_id(house: str, days: int) -> str:
    return f"{house}-{ELECTION}-{synthetic_date(days).replace('-', '')}"


POST_VOTE = poll_id("exemplar", 1)


def converging_campaign(post_vote: bool = True) -> Synth:
    """``secundar`` and ``tertiar`` show ion at 40 throughout; ``exemplar`` shows ion at 45
    early and at 40 in its final poll; with ``post_vote``, ``exemplar`` also has a poll
    published on election day (M-1.7) at 60."""
    synth = Synth()
    synth.election(ELECTION, "presidential", 1, "2099-11-01")
    for entity in ("ion", "maria"):
        synth.entity(entity, "candidate")
    synth.results(ELECTION, {"ion": (400, 10), "maria": (600, 10)})
    plan = {
        "secundar": [(days, 40) for days in (100, 84, 68, 52, 36, 20, 4)],
        "tertiar": [(days, 40) for days in (92, 76, 60, 44, 28, 12, 2)],
        "exemplar": [(96, 45), (72, 45), (48, 45), (32, 45), (6, 40)],
    }
    if post_vote:
        plan["exemplar"].append((1, 60))
    for house, polls in plan.items():
        for days, ion in polls:
            synth.poll(
                poll_id(house, days),
                ELECTION,
                {
                    "expressed_option": [
                        candidate("ion", str(ion)),
                        candidate("maria", str(100 - ion)),
                    ]
                },
                fieldwork_end=synthetic_date(days),
                published=synthetic_date(days) if days > 1 else "2099-11-01",
            )
    return synth


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return converging_campaign().write(tmp_path / "data")


def test_compute_convergence_on_prepared_data(data_dir: Path) -> None:
    result = compute_convergence(prepare(data_dir))
    assert list(result.flags.columns) == list(FLAG_COLUMNS)
    assert list(result.quantities.columns) == list(QUANTITY_COLUMNS)
    row = unit(result.flags, "exemplar", "ion")
    assert row["status"] == STATUS_OK
    assert row["che_early"] == pytest.approx(5.0)
    assert row["he_final_vs_market"] == pytest.approx(0.0, abs=1e-6)
    assert row["final_poll_id"] == poll_id("exemplar", 6)
    assert bool(row["flag"]) is True
    assert bool(unit(result.flags, "exemplar", "maria")["flag"]) is True
    assert row["he_m25"] == pytest.approx(0.0, abs=1e-6)  # same final error as the others
    assert result.flags["preliminary"].all()
    assert (result.flags["c1"] == 2.0).all() and (result.flags["c2"] == 0.33).all()


def test_thresholds_and_window_are_read_from_the_configuration(data_dir: Path) -> None:
    flagged = compute_convergence(prepare(data_dir, MethodologyConfig(c1=5.0, c2=0.0)))
    assert flagged.c1 == 5.0 and flagged.c2 == 0.0
    assert bool(unit(flagged.flags, "exemplar", "ion")["flag"]) is True  # 5 >= 5, 0 <= 0
    spared = compute_convergence(prepare(data_dir, MethodologyConfig(c1=5.5)))
    assert bool(unit(spared.flags, "exemplar", "ion")["flag"]) is False
    assert (spared.flags["c1"] == 5.5).all()
    wide = compute_convergence(prepare(data_dir, MethodologyConfig(window_days=40)))
    assert unit(wide.flags, "exemplar", "ion")["n_early"] == 3  # 96, 72, 48 days
    narrow = compute_convergence(prepare(data_dir, MethodologyConfig(window_days=50)))
    row = unit(narrow.flags, "exemplar", "ion")
    assert row["n_early"] == 2
    assert row["reason"] == FEW_POLLS
    assert (
        compute_convergence(prepare(data_dir), config=ConvergenceConfig(min_early_polls=6))
        .flags["status"]
        .eq(STATUS_INSUFFICIENT)
        .all()
    )


def test_a_post_vote_poll_never_enters(data_dir: Path, tmp_path: Path) -> None:
    prepared = prepare(data_dir)
    assert POST_VOTE in set(prepared.polls["poll_id"])
    assert POST_VOTE not in set(campaign_rows(prepared)["poll_id"])
    assert POST_VOTE not in set(final_polls(prepared)["final_poll_id"])
    with_poll = compute_convergence(prepared).flags
    assert POST_VOTE not in set(with_poll["final_poll_id"])
    without = compute_convergence(
        prepare(converging_campaign(post_vote=False).write(tmp_path / "without"))
    ).flags
    pd.testing.assert_frame_equal(with_poll, without)


def test_calibration_grid(data_dir: Path) -> None:
    prepared = prepare(data_dir)
    grid = calibration_grid(
        prepared,
        prepare_window=lambda days: prepare(data_dir, MethodologyConfig(window_days=days)),
    )
    assert list(grid.columns) == list(GRID_COLUMNS)
    variations = grid_variations(2.0, 0.33, 28)
    assert grid["variation_id"].tolist() == [v.variation_id for v in variations]
    baseline = grid.iloc[0]
    assert baseline["variation_id"] == "baseline"
    flagged = baseline["flagged_units"].split(";")
    assert {"pres-2099-r1/exemplar/ion", "pres-2099-r1/exemplar/maria"} <= set(flagged)
    assert baseline["n_flagged"] == len(flagged)
    assert (grid["n_flagged"] <= grid["n_evaluable"]).all()
    assert baseline["added_vs_baseline"] == "" or pd.isna(baseline["added_vs_baseline"])
    assert len(grid[grid["parameter"] == "c1, c2"]) == 11  # 4 x 3, baseline excepted
    no_window = calibration_grid(prepared)
    assert not no_window["variation_id"].str.startswith("window-").any()

    custom = calibration_grid(
        prepared,
        variations=[
            Variation("baseline", "defaults", "", 2.0, 0.33, 28),
            Variation("c1-6", "c1", "6", 6.0, 0.33, 28),
        ],
    )
    removed = custom.iloc[1]["removed_vs_baseline"]
    assert removed == baseline["flagged_units"]
    assert custom.iloc[1]["n_flagged"] == 0


def test_cli_writes_the_outputs(
    data_dir: Path, tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    out_dir = tmp_path / "out"
    assert main(["convergence", "--data-dir", str(data_dir), "--output", str(out_dir)]) == 0
    printed = capsys.readouterr().out
    assert "Convergence flag (METHODOLOGY M-3.3)" in printed
    flags = pd.read_csv(out_dir / "flags.csv")
    assert list(flags.columns) == list(FLAG_COLUMNS)
    assert list(pd.read_csv(out_dir / "calibration_grid.csv").columns) == list(GRID_COLUMNS)
    settings = pd.read_csv(out_dir / "settings.csv").set_index("parameter")["value"]
    assert settings["c1"] == "2" and settings["c2"] == "0.33"
    assert settings["window_days"] == "28" and settings["preliminary"] == "true"


def test_cli_reports_errors(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert main(["convergence", "--data-dir", str(tmp_path / "missing")]) == 1
    assert "error" in capsys.readouterr().err


def test_wording_is_neutral(data_dir: Path) -> None:
    result = compute_convergence(prepare(data_dir))
    text = (summarize(result) + NOTE).lower()
    assert not [word for word in BANNED_WORDS if word in text]


# --- Real data (smoke test; generic invariants only) ----------------------------------------


@pytest.fixture(scope="module")
def real():
    data = REPO_ROOT / "data"
    if not any(data.glob("polls/*/polls.csv")):
        pytest.skip("no poll data")
    with real_scope():
        prepared = prepare(data)
    return prepared, compute_convergence(prepared)


def test_real_data_invariants(real) -> None:
    prepared, result = real
    flags = result.flags
    assert not flags.empty
    assert set(flags["status"]) <= {STATUS_OK, STATUS_INSUFFICIENT}
    assert (flags["status"] == STATUS_INSUFFICIENT).any()
    assert flags["flag"].isna().eq(flags["status"] == STATUS_INSUFFICIENT).all()
    assert flags["preliminary"].eq(result.n_elections <= PRELIMINARY_MAX_ELECTIONS).all()
    for row in flags[flags["status"] == STATUS_OK].itertuples(index=False):
        assert math.isfinite(row.che_early) and math.isfinite(row.he_final_vs_market)
        assert row.n_early >= result.min_early_polls
        rule = convergence_flag(row.che_early, row.he_final_vs_market, 2, 0.33)
        assert bool(row.flag) == (rule and bool(row.early_excludes_zero))
    # Houses without a final poll (e.g. Verifield outside round 2) are never evaluated.
    finals = final_polls(prepared)
    has_final = set(zip(finals["pollster_id"], finals["election_id"], strict=True))
    for row in flags.itertuples(index=False):
        if (row.pollster_id, row.election_id) not in has_final:
            assert row.status == STATUS_INSUFFICIENT
            assert NO_FINAL_POLL in row.reason
    post_vote = set(prepared.polls.loc[prepared.polls["published_after_vote"], "poll_id"])
    assert not post_vote & set(flags["final_poll_id"])


def test_real_data_quantities_match_the_m32_deviations(real) -> None:
    prepared, result = real
    deviations = house_deviations(campaign_rows(prepared))
    evaluated = deviations[deviations["evaluated"]]
    window = prepared.config.window_days
    for row in result.flags[result.flags["status"] == STATUS_OK].itertuples(index=False):
        own = evaluated[
            (evaluated["pollster_id"] == row.pollster_id)
            & (evaluated["election_id"] == row.election_id)
            & (evaluated["entity_id"] == row.entity_id)
        ]
        early = own.loc[own["days_before"] > window, "deviation"]
        assert len(early) == row.n_early
        assert row.che_early == pytest.approx(early.mean())
        final = own.loc[own["poll_id"] == row.final_poll_id, "deviation"]
        assert row.he_final_vs_market == pytest.approx(final.iloc[0])

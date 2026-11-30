"""Tests for herding detection (sondaje.metrics.herding, METHODOLOGY M-3.4).

The synthetic campaigns are built directly as M-3.4 input tables (:data:`HERDING_INPUT_COLUMNS`);
the integration tests go through :func:`sondaje.prep.prepare` with fictitious data (dated
2099), and the last test runs on the real data with generic invariants only.
"""

import math
from collections.abc import Callable, Iterable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from sondaje.cli import main
from sondaje.config import MethodologyConfig
from sondaje.metrics.herding import (
    HERDING_INPUT_COLUMNS,
    NOTICE_FEW_POLLS,
    NOTICE_MARKET_NOISE_UNKNOWN,
    RATIO_COLUMNS,
    REASON_FEW_POLLS,
    REASON_NO_EXPECTED_VARIANCE,
    REASON_NO_SAMPLE_SIZE,
    STATUS_INSUFFICIENT,
    STATUS_OK,
    analyze,
    herding_input,
    herding_ratios,
)
from sondaje.metrics.market import FINAL_BALLOT, campaign_rows, house_deviations
from sondaje.prep import N_SAMPLE, OTHERS, prepare
from test_metrics_market import presidential_campaign, synthetic_poll_id

REPO_ROOT = Path(__file__).resolve().parents[1]
ELECTION = "pres-2099-r1"
ELECTION_DATE = pd.Timestamp("2099-11-01")
DEFF = 1.5
HUGE_N = 10**9
"""A reference sample size that makes the reference market practically noise-free."""

type Trend = Callable[[float], float]
type Poll = dict[str, object]


def poll(
    house: str,
    days: int,
    y: float,
    *,
    n: int | None = 1000,
    regime: str = FINAL_BALLOT,
    entity: str = "x",
) -> Poll:
    return {"house": house, "days": days, "y": y, "n": n, "regime": regime, "entity": entity}


def table(polls: Iterable[Poll]) -> pd.DataFrame:
    """An M-3.4 input table; ``var = 100²·s(1-s)/n·deff`` (M-4.1), empty without ``n``."""
    records = []
    for p in polls:
        s = float(p["y"]) / 100.0
        n = p["n"]
        records.append(
            {
                "poll_id": f"{p['house']}-{ELECTION}-d{p['days']:03d}-{p['regime']}",
                "pollster_id": p["house"],
                "election_id": ELECTION,
                "regime": p["regime"],
                "entity_id": p["entity"],
                "fieldwork_end": ELECTION_DATE - pd.Timedelta(days=int(p["days"])),
                "election_date": ELECTION_DATE,
                "days_before": int(p["days"]),
                "y": float(p["y"]),
                "var": math.nan if n is None else 1e4 * s * (1 - s) / float(n) * DEFF,
                "n_method": N_SAMPLE if n is not None else "missing",
            }
        )
    return pd.DataFrame.from_records(records, columns=list(HERDING_INPUT_COLUMNS))


def flat(days: float) -> float:
    return 30.0


def linear_trend(days: float) -> float:
    return 25.0 + 0.08 * (120 - days)  # +9.6 pp over the campaign


def reference(
    trend: Trend,
    *,
    n: int = HUGE_N,
    rng: np.random.Generator | None = None,
    regime: str = FINAL_BALLOT,
    shift: float = 0.0,
) -> list[Poll]:
    """Two reference houses polling every 4 days, on the trend (with sampling noise if ``rng``)."""
    polls = []
    for house, start in (("ref1", 118), ("ref2", 116)):
        for days in range(start, 0, -4):
            y = trend(days) + shift
            if rng is not None:
                y = draw(rng, y, n)
            polls.append(poll(house, days, y, n=n, regime=regime))
    return polls


def draw(rng: np.random.Generator, y: float, n: int) -> float:
    """A share (pp) drawn from the sampling model: binomial with ``n / deff`` respondents."""
    n_eff = round(n / DEFF)
    return 100.0 * rng.binomial(n_eff, y / 100.0) / n_eff


ALFA_DAYS = (110, 98, 86, 74, 62, 50, 38, 26, 14, 4)


def alfa(
    trend: Trend,
    days: Iterable[int] = ALFA_DAYS,
    *,
    rng: np.random.Generator | None = None,
    offset: float = 2.0,
    n: int = 1000,
) -> list[Poll]:
    """House ``alfa``: the trend plus a constant offset, with sampling noise if ``rng``."""
    polls = []
    for day in days:
        y = trend(day) + offset
        if rng is not None:
            y = draw(rng, y, n)
        polls.append(poll("alfa", day, y, n=n))
    return polls


def unit(ratios: pd.DataFrame, house: str = "alfa", entity: str = "x") -> pd.Series:
    found = ratios[(ratios["pollster_id"] == house) & (ratios["entity_id"] == entity)]
    assert len(found) == 1
    return found.iloc[0]


# --- The formula ----------------------------------------------------------------------------


def test_the_ratio_is_the_methodology_formula() -> None:
    rng = np.random.default_rng(1)
    polls = reference(linear_trend, n=2000, rng=rng) + alfa(linear_trend, rng=rng)
    campaign = table(polls)
    row = unit(herding_ratios(campaign))
    own = campaign[campaign["pollster_id"] == "alfa"]
    loho = house_deviations(campaign).set_index("poll_id").loc[own["poll_id"], "market_loho"]
    assert row["status"] == STATUS_OK
    assert row["n_polls"] == row["n_used"] == len(ALFA_DAYS)
    assert row["df"] == len(ALFA_DAYS) - 1
    assert row["var_observed"] == pytest.approx(np.var(own["y"], ddof=1))
    assert row["var_sampling"] == pytest.approx(own["var"].mean())
    assert row["var_market_raw"] == pytest.approx(np.var(loho.to_numpy(), ddof=1))
    assert 0 < row["var_market_noise"] < row["var_market_raw"]
    assert row["var_market"] == pytest.approx(row["var_market_raw"] - row["var_market_noise"])
    assert row["var_expected"] == pytest.approx(row["var_sampling"] + row["var_market"])
    assert row["ratio"] == pytest.approx(row["var_observed"] / row["var_expected"])
    df, ratio = row["df"], row["ratio"]
    assert row["p_low"] == pytest.approx(stats.chi2.cdf(df * ratio, df))
    assert row["ci90_low"] == pytest.approx(df * ratio / stats.chi2.ppf(0.95, df))
    assert row["ci90_high"] == pytest.approx(df * ratio / stats.chi2.ppf(0.05, df))
    assert row["ci90_low"] < ratio < row["ci90_high"]
    deviation = own["y"].to_numpy() - loho.to_numpy()
    assert row["var_deviation"] == pytest.approx(np.var(deviation, ddof=1))
    assert row["ratio_deviation"] == pytest.approx(
        row["var_deviation"] / (row["var_sampling"] + row["var_market_noise"])
    )
    assert row["n_method_sample_size"] == len(ALFA_DAYS)
    assert list(herding_ratios(campaign).columns) == list(RATIO_COLUMNS)


def replications(build: Callable[[], list[Poll]], count: int) -> pd.DataFrame:
    """The ``alfa`` rows of ``count`` independent campaigns, each on its own entity."""
    polls = [dict(p, entity=f"x{k}") for k in range(count) for p in build()]
    ratios = herding_ratios(table(polls))
    return ratios[ratios["pollster_id"] == "alfa"]


def test_market_noise_is_the_expected_inflation_of_the_market_variance() -> None:
    clean = unit(herding_ratios(table(reference(linear_trend) + alfa(linear_trend))))
    assert clean["var_market_noise"] == pytest.approx(0.0, abs=1e-6)
    # Flat trend: the noise-free market variance is 0, so E[var_market_raw] is the noise alone.
    rng = np.random.default_rng(2)
    rows = replications(lambda: reference(flat, n=800, rng=rng) + alfa(flat), 500)
    assert rows["var_market_raw"].mean() == pytest.approx(rows["var_market_noise"].mean(), rel=0.12)


# --- Behaviour on synthetic campaigns -------------------------------------------------------


def test_polls_drawn_from_the_sampling_model_give_a_ratio_near_one() -> None:
    rng = np.random.default_rng(3)
    rows = replications(lambda: reference(flat, n=3000, rng=rng) + alfa(flat, rng=rng), 400)
    assert (rows["status"] == STATUS_OK).all()
    assert rows["ratio"].mean() == pytest.approx(1.0, abs=0.08)
    # With 9 degrees of freedom, P(ratio < 0.5) = P(chi2(9) < 4.5) = 0.124 under the model.
    assert rows["flag"].astype(bool).mean() == pytest.approx(stats.chi2.cdf(4.5, 9), abs=0.05)


def test_constant_polls_give_a_low_ratio_and_a_flag() -> None:
    rng = np.random.default_rng(4)
    polls = reference(flat, n=3000, rng=rng) + alfa(flat)
    row = unit(herding_ratios(table(polls)))
    assert row["status"] == STATUS_OK
    assert row["var_observed"] == 0.0
    assert row["ratio"] == 0.0
    assert bool(row["flag"]) is True
    assert row["p_low"] < 0.01
    assert row["ci90_high"] == 0.0


def test_a_house_that_follows_a_trending_market_is_not_flagged() -> None:
    rng = np.random.default_rng(5)
    polls = reference(linear_trend, rng=rng, n=3000) + alfa(linear_trend, rng=rng)
    row = unit(herding_ratios(table(polls)))
    assert row["var_market"] > 2 * row["var_sampling"]  # the trend dominates
    assert row["status"] == STATUS_OK
    assert bool(row["flag"]) is False
    assert row["ratio"] == pytest.approx(1.0, abs=0.3)
    # Without the trend term the same polls would look far too variable for sampling alone.
    assert row["var_observed"] / row["var_sampling"] > 3


def test_a_house_flat_during_a_trend_is_flagged() -> None:
    rng = np.random.default_rng(6)
    polls = reference(linear_trend, rng=rng, n=3000) + alfa(flat)
    row = unit(herding_ratios(table(polls)))
    assert bool(row["flag"]) is True
    assert row["ratio_deviation"] > 1  # it did not stay close to the market either


def test_a_level_gap_between_ballot_regimes_is_not_a_trend() -> None:
    regime = "with:vasile"
    early = [day for day in ALFA_DAYS if day > 60]
    late = [day for day in ALFA_DAYS if day <= 60]

    def regimes(gap: float) -> pd.DataFrame:
        polls = reference(flat, regime=regime, shift=gap) + reference(flat)
        polls += [poll("alfa", day, 32.0 + gap + (day % 7), regime=regime) for day in early]
        polls += [poll("alfa", day, 32.0 + (day % 7)) for day in late]
        frame = table(polls)
        # Each regime's reference polls lie in its own period only.
        other = frame["regime"] == regime
        keep = (other & (frame["days_before"] > 60)) | (~other & (frame["days_before"] <= 60))
        return frame[keep]

    without_gap = unit(herding_ratios(regimes(0.0)))
    with_gap = unit(herding_ratios(regimes(10.0)))
    assert with_gap["n_regimes"] == 2
    assert with_gap["df"] == len(ALFA_DAYS) - 2
    for column in ("var_observed", "var_market_raw", "var_deviation"):
        assert with_gap[column] == pytest.approx(without_gap[column], abs=1e-9)
    own = regimes(10.0).query("pollster_id == 'alfa'")["y"]
    assert with_gap["var_observed"] < np.var(own, ddof=1) / 5  # pooled across regimes


# --- Insufficient data ----------------------------------------------------------------------


def test_fewer_polls_than_the_minimum_give_insufficient_data() -> None:
    rng = np.random.default_rng(7)
    polls = reference(flat, n=3000, rng=rng) + alfa(flat, ALFA_DAYS[:4], rng=rng)
    row = unit(herding_ratios(table(polls)))
    assert row["status"] == STATUS_INSUFFICIENT
    assert row["reason"] == REASON_FEW_POLLS
    assert row["n_polls"] == 4
    assert pd.isna(row["flag"])
    for column in ("ratio", "var_observed", "var_expected", "p_low", "ci90_low"):
        assert math.isnan(row[column])


def test_a_unit_at_the_minimum_carries_a_notice() -> None:
    rng = np.random.default_rng(8)
    polls = reference(flat, n=3000, rng=rng) + alfa(flat, ALFA_DAYS[:5], rng=rng)
    row = unit(herding_ratios(table(polls)))
    assert row["status"] == STATUS_OK
    assert row["notice"] == NOTICE_FEW_POLLS
    assert not pd.isna(row["flag"])


def test_threshold_and_minimum_come_from_the_methodology_config() -> None:
    rng = np.random.default_rng(9)
    polls = table(reference(flat, n=3000, rng=rng) + alfa(flat, ALFA_DAYS[:4], rng=rng))
    assert unit(herding_ratios(polls))["status"] == STATUS_INSUFFICIENT
    four = unit(herding_ratios(polls, MethodologyConfig(herding_min_polls=4)))
    assert four["status"] == STATUS_OK
    assert four["notice"] == NOTICE_FEW_POLLS
    ratio = four["ratio"]
    below = MethodologyConfig(herding_min_polls=4, herding_flag=ratio * 0.99)
    above = MethodologyConfig(herding_min_polls=4, herding_flag=ratio * 1.01)
    assert bool(unit(herding_ratios(polls, below))["flag"]) is False
    assert bool(unit(herding_ratios(polls, above))["flag"]) is True
    with pytest.raises(ValueError, match="herding_min_polls"):
        MethodologyConfig(herding_min_polls=1)
    with pytest.raises(ValueError, match="herding_flag"):
        MethodologyConfig(herding_flag=0)


def test_polls_without_sample_size_are_left_out_and_counted() -> None:
    rng = np.random.default_rng(10)
    own = alfa(flat, ALFA_DAYS[:6], rng=rng)
    own[0]["n"] = None
    row = unit(herding_ratios(table(reference(flat, n=3000, rng=rng) + own)))
    assert row["n_no_sample_size"] == 1
    assert row["n_used"] == 5
    assert row["status"] == STATUS_OK
    for p in own:
        p["n"] = None
    row = unit(herding_ratios(table(reference(flat, n=3000, rng=rng) + own)))
    assert row["status"] == STATUS_INSUFFICIENT
    assert row["reason"] == REASON_NO_SAMPLE_SIZE
    assert math.isnan(row["ratio"])


def test_a_reference_poll_without_sample_size_leaves_the_market_noise_unknown() -> None:
    rng = np.random.default_rng(11)
    ref = reference(flat, n=3000, rng=rng)
    ref[0]["n"] = None
    row = unit(herding_ratios(table(ref + alfa(flat, rng=rng))))
    assert row["status"] == STATUS_OK
    assert NOTICE_MARKET_NOISE_UNKNOWN in row["notice"]
    assert math.isnan(row["var_market_noise"])
    assert row["var_market"] == row["var_market_raw"]


def test_polls_without_a_market_of_the_other_houses_are_not_used() -> None:
    rng = np.random.default_rng(12)
    ref = [p for p in reference(flat, n=3000, rng=rng) if int(p["days"]) <= 60]
    row = unit(herding_ratios(table(ref + alfa(flat, rng=rng))))
    # max_gap_days = 28: the alfa polls 110 and 98 days out have no reference poll nearby.
    assert row["n_no_reference"] == 2
    assert row["n_used"] == len(ALFA_DAYS) - 2
    alone = unit(herding_ratios(table(alfa(flat, rng=rng))))
    assert alone["n_no_reference"] == len(ALFA_DAYS)
    assert alone["reason"] == REASON_FEW_POLLS


def test_no_positive_expected_variance_gives_insufficient_data() -> None:
    polls = [dict(p, y=0.0) for p in reference(flat) + alfa(flat, offset=0.0)]
    row = unit(herding_ratios(table(polls)))
    assert row["status"] == STATUS_INSUFFICIENT
    assert row["reason"] == REASON_NO_EXPECTED_VARIANCE
    assert pd.isna(row["flag"])


def test_others_is_never_evaluated() -> None:
    rng = np.random.default_rng(13)
    polls = reference(flat, n=3000, rng=rng) + alfa(flat, rng=rng)
    polls += [dict(p, entity=OTHERS) for p in polls]
    ratios = herding_ratios(table(polls))
    assert OTHERS not in set(ratios["entity_id"])


# --- Through sondaje.prep -------------------------------------------------------------------


def test_input_is_the_campaign_without_others_and_post_vote_polls(tmp_path: Path) -> None:
    prepared = prepare(presidential_campaign().write(tmp_path / "data"))
    rows = herding_input(prepared)
    assert list(rows.columns) == list(HERDING_INPUT_COLUMNS)
    assert OTHERS not in set(rows["entity_id"])
    campaign = campaign_rows(prepared)
    expected = campaign[campaign["entity_id"] != OTHERS].reset_index(drop=True)
    pd.testing.assert_frame_equal(rows.drop(columns="n_method"), expected)
    polls = set(rows["poll_id"])
    assert synthetic_poll_id("exemplar", 1) not in polls  # published on election day (M-1.7)
    assert synthetic_poll_id("exemplar", 150) not in polls  # outside the campaign window
    ratios = analyze(prepared).ratios
    exemplar = ratios[ratios["pollster_id"] == "exemplar"]
    assert set(exemplar["n_polls"]) == {5}
    assert (rows["n_method"] == N_SAMPLE).all()


def test_cli_writes_the_tables(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    data_dir = presidential_campaign().write(tmp_path / "data")
    out_dir = tmp_path / "out"
    assert main(["herding", "--data-dir", str(data_dir), "--output", str(out_dir)]) == 0
    assert "Herding (METHODOLOGY M-3.4)" in capsys.readouterr().out
    ratios = pd.read_csv(out_dir / "ratios.csv")
    assert list(ratios.columns) == list(RATIO_COLUMNS)
    assert len(ratios) == 9  # 3 houses x 3 candidates
    settings = pd.read_csv(out_dir / "settings.csv").set_index("parameter")["value"]
    assert float(settings["herding_flag"]) == 0.5
    assert int(settings["herding_min_polls"]) == 5


def test_cli_reports_errors(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert main(["herding", "--data-dir", str(tmp_path / "missing")]) == 1
    assert "error" in capsys.readouterr().err


# --- Real data (smoke test; generic invariants only) ----------------------------------------


def test_real_data_invariants() -> None:
    data = REPO_ROOT / "data"
    if not any(data.glob("polls/*/polls.csv")):
        pytest.skip("no poll data")
    prepared = prepare(data)
    ratios = analyze(prepared).ratios
    assert not ratios.empty
    assert set(ratios["status"]) <= {STATUS_OK, STATUS_INSUFFICIENT}
    assert STATUS_INSUFFICIENT in set(ratios["status"])
    assert OTHERS not in set(ratios["entity_id"])
    assert not ratios.duplicated(["election_id", "pollster_id", "entity_id"]).any()
    counted = ratios["n_used"] + ratios["n_no_reference"] + ratios["n_no_sample_size"]
    assert (counted == ratios["n_polls"]).all()
    methods = ratios[[c for c in ratios.columns if c.startswith("n_method_")]].sum(axis=1)
    assert (methods == ratios["n_used"]).all()
    ok = ratios[ratios["status"] == STATUS_OK]
    assert ok["flag"].notna().all()
    assert (ok["ratio"] >= 0).all()
    assert (ok["df"] + 1 >= prepared.config.herding_min_polls).all()
    assert (ok["ci90_low"] <= ok["ratio"]).all()
    assert (ok["ratio"] <= ok["ci90_high"]).all()
    insufficient = ratios[ratios["status"] == STATUS_INSUFFICIENT]
    assert insufficient["flag"].isna().all()
    assert insufficient["ratio"].isna().all()
    assert (insufficient["reason"] != "").all()
    # One unit per (house, entity, election) of the M-3 campaign, "others" excepted.
    campaign = campaign_rows(prepared)
    campaign = campaign[campaign["entity_id"] != OTHERS]
    units = campaign.groupby(["election_id", "pollster_id", "entity_id"]).size()
    assert len(units) == len(ratios)

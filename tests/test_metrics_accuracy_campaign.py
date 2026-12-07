"""Tests for campaign accuracy against the result (sondaje.metrics.accuracy_campaign, M-3.5).

The synthetic campaigns are built directly as :class:`~sondaje.prep.Prepared` bundles (one
fictitious election dated 2099, three entities and their result shares), so that each formula
and each verdict can be checked by hand. The integration tests go through
:func:`sondaje.prep.prepare` with the fixtures, and the last tests run on the real data with
generic invariants and one hand recomputation.
"""

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from conftest import real_scope
from sondaje.cli import main
from sondaje.config import MethodologyConfig
from sondaje.metrics.accuracy_campaign import (
    ALL_ABOVE,
    ALL_BELOW,
    BAND_COMMON,
    BAND_UNIT,
    BELOW_MIN_HOUSES,
    BELOW_MIN_POLLS,
    CLOSE,
    COMMON_COLUMNS,
    CONSTANT_ABOVE,
    CONSTANT_BELOW,
    DIFFERENT_BALLOT,
    ENTITY_NOT_NAMED,
    FEW_POLLS,
    FINAL_POLL_NOT_USED,
    FINAL_POLL_OTHER_SIDE,
    INSUFFICIENT,
    INTERVAL_INCLUDES_ZERO,
    MIXED,
    MIXED_DIRECTIONS,
    NO_FINAL_POLL,
    NO_SAMPLE_SIZE,
    NOTE,
    OUTPUT_FILES,
    POLL_COLUMNS,
    SIDE_ABOVE,
    SIDE_BELOW,
    SIDE_CLOSE,
    STATUS_EXCLUDED,
    STATUS_INSUFFICIENT,
    STATUS_OK,
    SUMMARY_COLUMNS,
    TWO_CANDIDATE_MIRROR,
    UNCLEAR,
    VERDICT_COLUMNS,
    VERDICTS,
    CampaignAccuracyConfig,
    analyze,
    close_band,
    poll_side,
    recency_weight,
    verdict,
    weighted_mean,
)
from sondaje.metrics.errors import compute_errors
from sondaje.prep import (
    ADJUSTMENT_COLUMNS,
    N_EXPRESSED,
    OTHERS,
    PUBLISHED_AFTER_VOTE,
    ROW_COLUMNS,
    Prepared,
    prepare,
)
from sondaje.prep import (
    POLL_COLUMNS as PREP_POLL_COLUMNS,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
ELECTION = "parl-2099-cd"
EDAY = pd.Timestamp("2099-12-06")
RESULT = {"alfa": 0.40, "beta": 0.35, "gama": 0.25}
DEFF = 1.5


def poll(
    house: str,
    days: int | None,
    e: dict[str, float] | None = None,
    *,
    n: float | None = 1000.0,
    n_method: str = N_EXPRESSED,
    published_after_vote: bool = False,
    names: tuple[str, ...] = ("alfa", "beta", "gama"),
    election: str = ELECTION,
    result: dict[str, float] | None = None,
    tag: str = "",
) -> dict[str, object]:
    """A poll whose deviation from the result is ``e`` (pp) per entity; "gama" balances it."""
    return {
        "house": house,
        "days": days,
        "e": e or {},
        "n": n,
        "n_method": n_method,
        "after": published_after_vote,
        "names": names,
        "election": election,
        "result": result or RESULT,
        "tag": tag,
    }


def bundle(
    specs: list[dict[str, object]],
    *,
    window_days: int = 28,
    regimes: dict[str, str] | None = None,
) -> Prepared:
    """A prepared bundle (M-1 output) built by hand from poll specs.

    Each poll's shares are ``r + e/100`` for the named entities in ``e``; the last named
    entity takes the remainder, so that the shares sum to 1. Entities not in ``names`` go to
    "others" on both sides (M-1.2). The final poll of each house is the latest eligible poll
    within ``window_days`` (M-1.3). ``regimes`` maps a poll id to a dropped entity, which
    becomes an M-1.5 ``excluded`` adjustment of 20 pp (another ballot regime, M-3.1).
    """
    poll_records, row_records = [], []
    for spec in specs:
        house, days, election = str(spec["house"]), spec["days"], str(spec["election"])
        result: dict[str, float] = spec["result"]  # type: ignore[assignment]
        poll_id = f"{house}-{election}-d{days}{spec['tag']}"
        fieldwork_end = None if days is None else EDAY - pd.Timedelta(days=int(days))
        published = EDAY + pd.Timedelta(days=1) if spec["after"] else fieldwork_end
        reasons = []
        if spec["after"]:
            reasons.append(PUBLISHED_AFTER_VOTE)
        if days is None:
            reasons.append("no_fieldwork_end")
        names: tuple[str, ...] = spec["names"]  # type: ignore[assignment]
        deviations: dict[str, float] = spec["e"]  # type: ignore[assignment]
        shares = {j: result[j] + deviations.get(j, 0.0) / 100.0 for j in names[:-1]}
        r_others = sum(r for j, r in result.items() if j not in names)
        shares[names[-1]] = 1.0 - sum(shares.values()) - r_others
        poll_records.append(
            {
                "poll_id": poll_id,
                "pollster_id": house,
                "election_id": election,
                "unit_id": f"{house}:{election}",
                "headline": True,
                "scenario": None,
                "fieldwork_start": fieldwork_end,
                "fieldwork_end": fieldwork_end,
                "published_date": published,
                "election_date": EDAY,
                "days_before": days,
                "weight": math.nan if days is None else math.exp(-int(days) / 7.0),
                "published_after_vote": bool(spec["after"]),
                "eligible": not reasons,
                "in_window": False,
                "final_poll": False,
                "exclusion_reason": ";".join(reasons) or None,
                "share_base": "expressed_option",
                "target_scope": "domestic",
                "topline_coverage": "full",
                "has_lt": False,
                "sample_size": spec["n"],
                "n": spec["n"],
                "n_method": spec["n_method"] if spec["n"] is not None else "missing",
                "k": len(names) + (1 if r_others else 0),
                "election_status": "held",
            }
        )
        for j in (*names, *([OTHERS] if r_others else [])):
            s = shares[j] if j != OTHERS else r_others
            r = result[j] if j != OTHERS else r_others
            row_records.append({"poll_id": poll_id, "entity_id": j, "s": s, "r": r})
    polls = pd.DataFrame.from_records(poll_records)
    polls["fieldwork_end"] = pd.to_datetime(polls["fieldwork_end"])
    polls["published_date"] = pd.to_datetime(polls["published_date"])
    polls["days_before"] = polls["days_before"].astype("Int64")
    polls["n"] = polls["n"].astype(float)
    days = polls["days_before"]
    polls["in_window"] = (polls["eligible"] & days.notna() & (days <= window_days)).fillna(False)
    polls["in_window"] = polls["in_window"].astype(bool)
    for _, group in polls[polls["in_window"]].groupby(["election_id", "pollster_id"]):
        polls.loc[group["days_before"].astype(int).idxmin(), "final_poll"] = True
    polls = polls[list(PREP_POLL_COLUMNS)]
    rows = pd.DataFrame.from_records(row_records)
    shared = [c for c in ROW_COLUMNS if c in PREP_POLL_COLUMNS and c not in rows.columns]
    rows = rows.merge(polls[["poll_id", *shared]], on="poll_id", how="left")
    for column in ("supporting_party_id", "share_raw", "adjusted", "has_lt"):
        rows[column] = None if column == "supporting_party_id" else False
    rows = rows[list(ROW_COLUMNS)]
    adjustments = pd.DataFrame(
        [
            {
                "poll_id": poll_id,
                "rule": "M-1.5",
                "kind": "excluded",
                "entity_id": entity,
                "target_id": None,
                "share_raw": 20.0,
                "detail": "excluded",
            }
            for poll_id, entity in (regimes or {}).items()
        ],
        columns=list(ADJUSTMENT_COLUMNS),
    )
    return Prepared(rows, polls, adjustments, MethodologyConfig(window_days=window_days))


def unit(frame: pd.DataFrame, house: str = "h1", entity: str = "alfa") -> pd.Series:
    found = frame[(frame["pollster_id"] == house) & (frame["entity_id"] == entity)]
    assert len(found) == 1
    return found.iloc[0]


def se_pp(r: float, n: float = 1000.0) -> float:
    return 100.0 * math.sqrt(r * (1 - r) / n * DEFF)


# --- Formulas by hand -----------------------------------------------------------------------


def test_deviation_of_a_poll_by_hand() -> None:
    result = analyze(bundle([poll("h1", 10, {"alfa": 3.0})]))
    row = unit(result.polls)
    assert row["s"] == pytest.approx(0.43)
    assert row["r"] == pytest.approx(0.40)
    assert row["e"] == pytest.approx(3.0)
    expected_se = 100.0 * math.sqrt(0.40 * 0.60 / 1000.0) * math.sqrt(1.5)
    assert row["se"] == pytest.approx(expected_se)
    assert row["z"] == pytest.approx(3.0 / expected_se)
    assert row["weight"] == pytest.approx(2.0 ** (-10 / 28))
    assert row["status"] == STATUS_OK
    assert row["reason"] == ""


def test_recency_weight_and_band_by_hand() -> None:
    assert recency_weight(0, 28.0) == 1.0
    assert recency_weight(28, 28.0) == pytest.approx(0.5)
    assert recency_weight(56, 28.0) == pytest.approx(0.25)
    assert math.isnan(recency_weight(None, 28.0))  # type: ignore[arg-type]
    config = CampaignAccuracyConfig()
    expected = 1.645 * 100.0 * math.sqrt(0.3 * 0.7 * 1.5 / 1000.0)
    assert close_band(0.30, DEFF, config) == pytest.approx(expected)  # 2.92 pp
    assert close_band(0.01, DEFF, config) == 1.0  # the 1 pp floor


def test_weighted_mean_and_uncertainty_by_hand() -> None:
    stats = weighted_mean(np.array([2.0, 4.0]), np.array([1.0, 2.0]), np.array([1.0, 0.5]))
    assert stats.mean_w == pytest.approx(4.0 / 1.5)
    assert stats.se_sampling == pytest.approx(math.sqrt(1.0 + 0.25 * 4.0) / 1.5)
    spread = math.sqrt(2.0 * ((2 - 4 / 1.5) ** 2 + 0.25 * (4 - 4 / 1.5) ** 2)) / 1.5
    assert stats.se_spread == pytest.approx(spread)
    assert stats.se == pytest.approx(max(stats.se_sampling, spread))
    assert stats.n_eff == pytest.approx(1.5**2 / 1.25)
    one = weighted_mean(np.array([3.0]), np.array([1.2]), np.array([0.7]))
    assert one.mean_w == pytest.approx(3.0) and one.se == pytest.approx(1.2)
    assert math.isnan(one.se_spread)
    equal = weighted_mean(np.array([1.0, 2.0, 6.0]), np.zeros(3), np.ones(3))
    assert equal.se == pytest.approx(np.std([1.0, 2.0, 6.0], ddof=1) / math.sqrt(3))


def test_summary_matches_a_hand_computation_from_the_poll_table() -> None:
    specs = [poll("h1", d, {"alfa": e}) for d, e in ((60, 2.0), (30, 5.0), (5, 3.0))]
    result = analyze(bundle(specs))
    rows = result.polls[(result.polls["entity_id"] == "alfa")]
    w = np.array([2 ** (-d / 28) for d in (60, 30, 5)])
    e = np.array([2.0, 5.0, 3.0])
    se = np.full(3, se_pp(0.40))
    assert rows["weight"].to_numpy() == pytest.approx(w)
    s = unit(result.summary)
    mean_w = (w * e).sum() / w.sum()
    se_sampling = math.sqrt((w**2 * se**2).sum()) / w.sum()
    se_spread = math.sqrt(3 / 2 * (w**2 * (e - mean_w) ** 2).sum()) / w.sum()
    assert s["mean_w"] == pytest.approx(mean_w)
    assert s["mean_e"] == pytest.approx(e.mean())
    assert s["se_sampling"] == pytest.approx(se_sampling)
    assert s["se_spread"] == pytest.approx(se_spread)
    assert s["ci90_low"] == pytest.approx(mean_w - 1.645 * max(se_sampling, se_spread))
    assert s["share_above_w"] == 1.0 and s["share_below_w"] == 0.0
    trend = (w[:2] * e[:2]).sum() / w[:2].sum()
    assert s["trend_before"] == pytest.approx(trend)
    assert s["jump"] == pytest.approx(3.0 - trend)
    trend_se = math.sqrt((w[:2] ** 2 * se[:2] ** 2).sum()) / w[:2].sum()
    assert s["jump_se"] == pytest.approx(math.sqrt(se[2] ** 2 + trend_se**2))
    assert s["final_e"] == pytest.approx(3.0) and s["final_days_before"] == 5
    assert s["band"] == pytest.approx(close_band(0.40, DEFF, CampaignAccuracyConfig()))
    assert s["status"] == STATUS_OK and FEW_POLLS in s["notice"]


# --- Verdicts -------------------------------------------------------------------------------


def test_a_consistent_house_is_constant_above_and_constant_below() -> None:
    specs = [poll("h1", d, {"alfa": 4.0, "beta": -4.0}) for d in (60, 30, 12, 5)]
    result = analyze(bundle(specs))
    above = unit(result.verdicts, entity="alfa")
    below = unit(result.verdicts, entity="beta")
    assert above["verdict"] == CONSTANT_ABOVE
    assert below["verdict"] == CONSTANT_BELOW
    assert above["n_used"] == 4 and above["mean_w"] == pytest.approx(4.0)
    assert "final_poll_above" in above["reason"]


def test_one_early_deviation_on_the_other_side_is_not_by_itself_an_error() -> None:
    days_e = ((110, -3.0), (40, 4.0), (20, 4.0), (5, 4.0))
    result = analyze(bundle([poll("h1", d, {"alfa": e}) for d, e in days_e]))
    row = unit(result.summary)
    assert row["n_below"] == 1 and row["share_below_w"] < 0.25
    assert unit(result.verdicts)["verdict"] == CONSTANT_ABOVE


def test_a_house_on_both_sides_is_not_constant() -> None:
    days_e = ((60, 4.0), (40, -4.0), (20, 4.0), (5, -4.0))
    result = analyze(bundle([poll("h1", d, {"alfa": e}) for d, e in days_e]))
    row = unit(result.verdicts)
    assert row["verdict"] == UNCLEAR
    assert MIXED_DIRECTIONS in row["reason"] or INTERVAL_INCLUDES_ZERO in row["reason"]


def test_a_final_poll_that_flips_the_side_is_not_constant() -> None:
    days_e = ((60, 5.0), (40, 5.0), (20, 5.0), (12, 5.0), (5, -0.5))
    result = analyze(bundle([poll("h1", d, {"alfa": e}, n=5000.0) for d, e in days_e]))
    row = unit(result.verdicts)
    assert row["ci90_low"] > 0  # the weighted mean alone would say "above"
    assert row["verdict"] == UNCLEAR
    assert FINAL_POLL_OTHER_SIDE in row["reason"]


def test_a_house_inside_the_band_is_close() -> None:
    days_e = ((40, 0.5), (20, -0.3), (12, 0.2), (5, 0.4))
    result = analyze(bundle([poll("h1", d, {"alfa": e}, n=10000.0) for d, e in days_e]))
    row = unit(result.verdicts)
    assert -row["band"] <= row["ci90_low"] and row["ci90_high"] <= row["band"]
    assert row["verdict"] == CLOSE


def test_close_comes_before_constant() -> None:
    specs = [poll("h1", d, {"alfa": 0.6}, n=20000.0) for d in (40, 20, 12, 5)]
    row = unit(analyze(bundle(specs)).verdicts)
    assert row["ci90_low"] > 0  # consistently above, but by little
    assert row["verdict"] == CLOSE


def test_a_wide_interval_is_unclear_not_close() -> None:
    specs = [poll("h1", d, {"alfa": e}, n=200.0) for d, e in ((40, 3.0), (20, -2.0), (5, 0.5))]
    row = unit(analyze(bundle(specs)).verdicts)
    assert row["verdict"] == UNCLEAR


def test_too_few_polls_is_insufficient_data_with_empty_estimates() -> None:
    result = analyze(bundle([poll("h1", d, {"alfa": 4.0}) for d in (20, 5)]))
    row = unit(result.summary)
    assert row["status"] == STATUS_INSUFFICIENT and row["reason"] == BELOW_MIN_POLLS
    for column in ("mean_w", "mean_e", "se", "ci90_low", "share_above_w", "jump", "band"):
        assert pd.isna(row[column]), column
    assert row["final_e"] == pytest.approx(4.0)  # a per-poll fact, still shown
    assert row["n_used"] == 2 and row["n_above"] == 2
    v = unit(result.verdicts)
    assert v["verdict"] == INSUFFICIENT and v["reason"] == BELOW_MIN_POLLS
    assert pd.isna(v["mean_w"])


def test_no_final_poll_in_the_window_is_insufficient_data() -> None:
    result = analyze(bundle([poll("h1", d, {"alfa": 4.0}) for d in (90, 60, 40)]))
    row = unit(result.verdicts)
    assert row["verdict"] == INSUFFICIENT and NO_FINAL_POLL in row["reason"]


def test_thresholds_are_read_from_the_configuration() -> None:
    specs = [poll("h1", d, {"alfa": 4.0}) for d in (20, 5)]
    assert unit(analyze(bundle(specs)).verdicts)["verdict"] == INSUFFICIENT
    two = CampaignAccuracyConfig(min_polls=2)
    assert unit(analyze(bundle(specs), two).verdicts)["verdict"] == CONSTANT_ABOVE
    consistent = [poll("h1", d, {"alfa": 4.0}) for d in (60, 30, 12, 5)]
    wide = CampaignAccuracyConfig(close_band_min_pp=10.0)
    assert unit(analyze(bundle(consistent), wide).verdicts)["verdict"] == CLOSE
    days_e = ((110, -3.0), (40, 4.0), (20, 4.0), (5, 4.0))
    early = bundle([poll("h1", d, {"alfa": e}) for d, e in days_e])
    strict = CampaignAccuracyConfig(consistency_min=1.0)
    assert unit(analyze(early, strict).verdicts)["verdict"] == UNCLEAR
    flat = analyze(early, CampaignAccuracyConfig(half_life_days=1e9)).polls
    assert flat.loc[flat["entity_id"] == "alfa", "weight"].to_numpy() == pytest.approx(1.0)
    settings = analyze(early, strict).settings.set_index("parameter")["value"]
    assert settings["consistency_min"] == 1.0 and settings["half_life_days"] == 28.0


def test_verdict_function_edges() -> None:
    config = CampaignAccuracyConfig()
    assert verdict(-2.0, 2.0, 2.0, 1.0, 0.5, 0.5, config)[0] == CLOSE  # edges included
    assert verdict(0.1, 4.0, 2.0, 1.0, 0.75, 0.25, config)[0] == CONSTANT_ABOVE
    assert verdict(0.1, 4.0, 2.0, 0.0, 0.75, 0.25, config)[0] == UNCLEAR  # final on no side
    assert verdict(0.1, 4.0, 2.0, 1.0, 0.74, 0.26, config)[0] == UNCLEAR
    assert verdict(-4.0, -0.1, 2.0, -1.0, 0.0, 1.0, config)[0] == CONSTANT_BELOW
    with pytest.raises(ValueError):
        CampaignAccuracyConfig(consistency_min=0.5)
    with pytest.raises(ValueError):
        CampaignAccuracyConfig(regimes="some")


# --- Polls that never enter -----------------------------------------------------------------


def test_a_post_vote_poll_never_enters() -> None:
    base = [poll("h1", d, {"alfa": 4.0}) for d in (60, 30, 12, 5)]
    after = poll("h1", 1, {"alfa": -20.0}, published_after_vote=True)
    plain, with_after = analyze(bundle(base)), analyze(bundle([*base, after]))
    rows = with_after.polls[with_after.polls["poll_id"] == "h1-parl-2099-cd-d1"]
    assert (rows["status"] == STATUS_INSUFFICIENT).all()
    assert (rows["reason"] == PUBLISHED_AFTER_VOTE).all()
    assert rows["e"].isna().all() and rows["se"].isna().all()
    assert rows["s"].notna().any()  # the published shares are still shown
    columns = ["mean_w", "se", "final_e", "n_used"]
    assert unit(with_after.summary)[columns].tolist() == unit(plain.summary)[columns].tolist()
    assert unit(with_after.summary)["n_polls"] == 5
    assert unit(with_after.summary)["final_poll_id"] == "h1-parl-2099-cd-d5"


def test_poll_without_fieldwork_end_or_sample_size() -> None:
    specs = [poll("h1", d, {"alfa": 4.0}) for d in (60, 30, 12, 5)]
    specs += [poll("h1", None, {"alfa": 9.0}), poll("h1", 20, {"alfa": 9.0}, n=None)]
    result = analyze(bundle(specs))
    rows = result.polls[result.polls["entity_id"] == "alfa"].set_index("poll_id")
    undated = rows.loc["h1-parl-2099-cd-dNone"]
    assert undated["status"] == STATUS_INSUFFICIENT and undated["reason"] == "no_fieldwork_end"
    assert pd.isna(undated["e"]) and pd.isna(undated["days_before"])
    no_n = rows.loc["h1-parl-2099-cd-d20"]
    assert no_n["status"] == STATUS_INSUFFICIENT and no_n["reason"] == NO_SAMPLE_SIZE
    assert no_n["e"] == pytest.approx(9.0) and pd.isna(no_n["se"])
    assert unit(result.summary)["n_used"] == 4
    assert unit(result.summary)["mean_w"] == pytest.approx(4.0)


def test_a_poll_on_a_different_ballot_is_shown_but_excluded() -> None:
    specs = [poll("h1", d, {"alfa": 4.0}) for d in (90, 30, 12, 5)]
    regimes = {"h1-parl-2099-cd-d90": "delta"}
    result = analyze(bundle(specs, regimes=regimes))
    row = result.polls[result.polls["poll_id"] == "h1-parl-2099-cd-d90"].iloc[0]
    assert row["status"] == STATUS_EXCLUDED and row["reason"] == DIFFERENT_BALLOT
    assert row["regime"] == "with:delta" and row["e"] == pytest.approx(4.0)
    assert unit(result.summary)["n_used"] == 3
    every = analyze(bundle(specs, regimes=regimes), CampaignAccuracyConfig(regimes="all"))
    assert unit(every.summary)["n_used"] == 4


def test_an_entity_a_poll_does_not_name() -> None:
    specs = [poll("h1", d, {"alfa": 4.0}) for d in (60, 30, 12)]
    specs.append(poll("h1", 5, {"alfa": 4.0}, names=("alfa", "beta")))
    result = analyze(bundle(specs))
    row = result.polls[
        (result.polls["poll_id"] == "h1-parl-2099-cd-d5") & (result.polls["entity_id"] == "gama")
    ].iloc[0]
    assert row["status"] == STATUS_INSUFFICIENT and row["reason"] == ENTITY_NOT_NAMED
    assert pd.isna(row["s"]) and pd.isna(row["e"]) and row["r"] == pytest.approx(0.25)
    gama = unit(result.verdicts, entity="gama")
    assert gama["verdict"] == INSUFFICIENT and FINAL_POLL_NOT_USED in gama["reason"]
    specs = [poll("h1", d, names=("alfa", "beta")) for d in (30, 5)] + [poll("h2", 5)]
    never = analyze(bundle(specs))
    assert unit(never.summary, entity="gama")["reason"] == ENTITY_NOT_NAMED


def test_a_poll_without_result_rows_is_still_listed() -> None:
    prepared = bundle([poll("h1", 5)])
    polls = prepared.polls.assign(eligible=False, exclusion_reason="no_results", final_poll=False)
    empty = Prepared(prepared.rows.iloc[0:0], polls, prepared.adjustments, prepared.config)
    result = analyze(empty)
    assert len(result.polls) == 1
    row = result.polls.iloc[0]
    assert row["status"] == STATUS_INSUFFICIENT and row["reason"] == "no_results"
    assert row["entity_id"] == "" and pd.isna(row["e"])
    assert result.verdicts.empty and result.common.empty


def test_others_gets_no_verdict_and_two_candidates_are_mirrors() -> None:
    specs = [poll("h1", d, {"alfa": 4.0}, names=("alfa", "beta")) for d in (60, 30, 5)]
    result = analyze(bundle(specs))
    assert OTHERS in set(result.summary["entity_id"])
    assert OTHERS not in set(result.verdicts["entity_id"])
    assert OTHERS not in set(result.common["entity_id"])
    two = {"alfa": 0.55, "beta": 0.45}
    specs = [poll("h1", d, {"alfa": 4.0}, names=("alfa", "beta"), result=two) for d in (20, 9, 5)]
    result = analyze(bundle(specs))
    alfa, beta = unit(result.verdicts, entity="alfa"), unit(result.verdicts, entity="beta")
    assert alfa["verdict"] == CONSTANT_ABOVE and beta["verdict"] == CONSTANT_BELOW
    assert alfa["mean_w"] == pytest.approx(-beta["mean_w"])
    assert TWO_CANDIDATE_MIRROR in alfa["notice"]


# --- Common miss ----------------------------------------------------------------------------


def test_common_miss_when_all_houses_overstate_a_party() -> None:
    specs = [
        poll("h1", 5, {"alfa": 4.0, "beta": -1.0}),
        poll("h2", 7, {"alfa": 3.0, "beta": 1.0}),
        poll("h3", 3, {"alfa": 5.0, "beta": 0.0}),
        poll("h1", 40, {"alfa": -9.0}),  # an earlier poll: not part of the common miss
    ]
    common = analyze(bundle(specs)).common.set_index("entity_id")
    alfa = common.loc["alfa"]
    assert alfa["n_houses"] == 3 and alfa["n_above"] == 3 and alfa["houses"] == "h1;h2;h3"
    assert alfa["mean_final_e"] == pytest.approx(4.0)
    assert alfa["se"] == pytest.approx(math.sqrt(3 * se_pp(0.40) ** 2) / 3)
    assert alfa["common_verdict"] == ALL_ABOVE and bool(alfa["shared_miss"])
    beta = common.loc["beta"]
    assert beta["n_above"] == 1 and beta["n_below"] == 1
    assert beta["common_verdict"] in (CLOSE, MIXED)
    gama = common.loc["gama"]
    assert gama["common_verdict"] == ALL_BELOW
    assert sorted(common.reset_index().columns) == sorted(COMMON_COLUMNS)


def test_common_miss_needs_three_houses() -> None:
    specs = [poll("h1", 5, {"alfa": 4.0}), poll("h2", 7, {"alfa": 3.0})]
    row = analyze(bundle(specs)).common.set_index("entity_id").loc["alfa"]
    assert row["common_verdict"] == INSUFFICIENT and row["reason"] == BELOW_MIN_HOUSES
    assert pd.isna(row["shared_miss"]) and pd.isna(row["mean_final_e"])
    assert row["n_houses"] == 2


# --- Per-poll side (T-036) ------------------------------------------------------------------


def test_poll_side_band_edges() -> None:
    assert poll_side(2.0, 2.0) == SIDE_CLOSE  # |e| = band is close
    assert poll_side(-2.0, 2.0) == SIDE_CLOSE
    assert poll_side(2.0 + 1e-6, 2.0) == SIDE_ABOVE  # just above the band, by the sign
    assert poll_side(-2.0 - 1e-6, 2.0) == SIDE_BELOW
    assert poll_side(0.0, 2.0) == SIDE_CLOSE
    assert poll_side(0.4, math.nan) == ""  # no band: never "close"
    assert poll_side(math.nan, 2.0) == ""


def test_stored_side_uses_the_unit_band_then_the_common_band() -> None:
    specs = [poll("h1", d, {"alfa": e}) for d, e in ((60, 4.0), (30, 1.0), (12, -9.0), (5, 4.0))]
    specs += [poll("h2", 5, {"alfa": 5.0}), poll("h3", 6, {"alfa": 0.5})]
    specs.append(poll("h3", 1, {"alfa": 9.0}, published_after_vote=True))
    specs.append(poll("h1", 20, {"alfa": 9.0}, n=None))
    result = analyze(bundle(specs))
    polls = result.polls.set_index(["poll_id", "entity_id"])
    unit_band = unit(result.summary)["band"]
    common_band = result.common.set_index("entity_id").loc["alfa", "band"]
    for poll_id, side, source in (
        ("h1-parl-2099-cd-d60", SIDE_ABOVE, BAND_UNIT),
        ("h1-parl-2099-cd-d30", SIDE_CLOSE, BAND_UNIT),
        ("h1-parl-2099-cd-d12", SIDE_BELOW, BAND_UNIT),
        ("h2-parl-2099-cd-d5", SIDE_ABOVE, BAND_COMMON),  # h2 has one poll: no unit band
        ("h3-parl-2099-cd-d6", SIDE_CLOSE, BAND_COMMON),
    ):
        row = polls.loc[(poll_id, "alfa")]
        assert row["side"] == side and row["band_source"] == source, poll_id
        expected = unit_band if source == BAND_UNIT else common_band
        assert row["band"] == pytest.approx(expected)
    # Rows that do not count keep their e (when eligible) but get no side and no band.
    for poll_id in ("h3-parl-2099-cd-d1", "h1-parl-2099-cd-d20"):
        row = polls.loc[(poll_id, "alfa")]
        assert row["status"] != STATUS_OK
        assert row["side"] == "" and pd.isna(row["band"]) and row["band_source"] == ""
    assert polls.loc[("h1-parl-2099-cd-d20", "alfa"), "e"] == pytest.approx(9.0)


def test_others_gets_no_stored_side_even_with_a_band() -> None:
    named = ("alfa", "beta")  # "gama" goes to "others"
    specs = [poll("h1", d, {"alfa": 4.0}, names=named) for d in (60, 30, 5)]
    result = analyze(bundle(specs))
    assert unit(result.summary, entity=OTHERS)["band"] > 0  # the unit has a band
    others = result.polls[result.polls["is_others"]]
    assert len(others) == 3 and (others["status"] == STATUS_OK).all()
    assert others["e"].notna().all()
    assert (others["side"] == "").all() and others["band"].isna().all()
    assert (result.polls.loc[result.polls["entity_id"] == "alfa", "side"] == SIDE_ABOVE).all()


def test_stored_side_is_empty_without_any_band() -> None:
    specs = [poll("h1", 5, {"alfa": 4.0}), poll("h2", 7, {"alfa": 0.1})]  # 2 houses: no band
    polls = analyze(bundle(specs)).polls
    ok = polls[(polls["status"] == STATUS_OK) & ~polls["is_others"]]
    assert not ok.empty and ok["e"].notna().all()
    assert (ok["side"] == "").all() and ok["band"].isna().all()


def test_stored_side_with_regimes_all_follows_the_status() -> None:
    specs = [poll("h1", d, {"alfa": 4.0}) for d in (90, 30, 12, 5)]
    regimes = {"h1-parl-2099-cd-d90": "delta"}
    default = analyze(bundle(specs, regimes=regimes)).polls.set_index(["poll_id", "entity_id"])
    assert default.loc[("h1-parl-2099-cd-d90", "alfa"), "side"] == ""
    every = analyze(bundle(specs, regimes=regimes), CampaignAccuracyConfig(regimes="all"))
    row = every.polls.set_index(["poll_id", "entity_id"]).loc[("h1-parl-2099-cd-d90", "alfa")]
    assert row["status"] == STATUS_OK and row["side"] == SIDE_ABOVE


# --- Integration ----------------------------------------------------------------------------


def test_cli_writes_the_five_files(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    out_dir = tmp_path / "out"
    data_dir = FIXTURES / "presidential"
    assert main(["campaign-accuracy", "--data-dir", str(data_dir), "--output", str(out_dir)]) == 0
    assert "M-3.5" in capsys.readouterr().out
    for name in OUTPUT_FILES:
        assert (out_dir / name).is_file()
    polls = pd.read_csv(out_dir / "poll_deviations.csv")
    assert list(polls.columns) == list(POLL_COLUMNS)
    assert set(polls["poll_id"]) == set(prepare(data_dir).polls["poll_id"])
    assert list(pd.read_csv(out_dir / "house_summary.csv").columns) == list(SUMMARY_COLUMNS)
    assert list(pd.read_csv(out_dir / "verdicts.csv").columns) == list(VERDICT_COLUMNS)


def test_cli_reports_errors(tmp_path: Path) -> None:
    assert main(["campaign-accuracy", "--data-dir", str(tmp_path / "missing")]) == 1


FORBIDDEN = ("manipul", "rigged", "fake", "intention", "intenționat", "plătit", "biased")


def test_neutral_wording() -> None:
    result = analyze(bundle([poll("h1", d, {"alfa": 4.0}) for d in (60, 30, 5)]))
    texts = [NOTE, *VERDICTS]
    for frame in (result.polls, result.summary, result.common, result.verdicts):
        for column in ("status", "reason", "notice", "verdict", "common_verdict"):
            if column in frame.columns:
                texts.extend(frame[column].dropna().astype(str))
    lowered = " ".join(texts).lower()
    assert not [word for word in FORBIDDEN if word in lowered]


# --- Real data ------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def real():
    data = REPO_ROOT / "data"
    if not any(data.glob("polls/*/polls.csv")):
        pytest.skip("no poll data")
    with real_scope():
        prepared = prepare(data)
    return prepared, analyze(prepared)


def test_real_data_every_poll_is_present(real) -> None:
    prepared, result = real
    assert set(result.polls["poll_id"]) == set(prepared.polls["poll_id"])
    assert set(result.polls["status"]) <= {STATUS_OK, STATUS_EXCLUDED, STATUS_INSUFFICIENT}
    assert (result.polls["status"] == STATUS_INSUFFICIENT).any()
    assert (result.polls.loc[result.polls["status"] != STATUS_OK, "reason"] != "").all()
    ineligible = ~result.polls["poll_id"].isin(
        prepared.polls.loc[prepared.polls["eligible"], "poll_id"]
    )
    assert result.polls.loc[ineligible, "e"].isna().all()


def test_real_data_deviations_are_the_m21_errors(real) -> None:
    prepared, result = real
    errors = compute_errors(prepared).entities.set_index(["poll_id", "entity_id"])
    named = result.polls[result.polls["e"].notna()].set_index(["poll_id", "entity_id"])
    assert len(named) == len(errors)
    joined = named.join(errors[["e", "r"]].add_suffix("_m21"))
    assert joined["e"].to_numpy() == pytest.approx(joined["e_m21"].to_numpy())
    assert joined["r"].to_numpy() == pytest.approx(joined["r_m21"].to_numpy())
    scopes = prepared.polls.set_index("poll_id")["target_scope"]
    assert (named["target_scope"] == named.index.get_level_values(0).map(scopes)).all()


def test_real_data_insufficient_units_have_empty_estimates(real) -> None:
    _, result = real
    summary = result.summary
    assert set(summary["status"]) <= {STATUS_OK, STATUS_INSUFFICIENT}
    bad = summary[summary["status"] == STATUS_INSUFFICIENT]
    assert not bad.empty
    for column in ("mean_w", "se", "ci90_low", "ci90_high", "share_above_w", "jump", "band"):
        assert bad[column].isna().all(), column
    assert set(result.verdicts["verdict"]) <= set(VERDICTS)
    evaluated = result.verdicts[result.verdicts["verdict"] != INSUFFICIENT]
    assert (evaluated["n_used"] >= 3).all()
    assert result.common["shared_miss"].isna().eq(result.common["status"] != STATUS_OK).all()


def test_real_data_one_unit_recomputed_from_the_poll_table(real) -> None:
    _, result = real
    ok = result.summary[(result.summary["status"] == STATUS_OK) & ~result.summary["is_others"]]
    row = ok.iloc[0]
    polls = result.polls
    used = polls[
        (polls["election_id"] == row["election_id"])
        & (polls["pollster_id"] == row["pollster_id"])
        & (polls["entity_id"] == row["entity_id"])
        & (polls["status"] == STATUS_OK)
    ]
    w = np.array([2.0 ** (-d / 28.0) for d in used["days_before"].astype(int)])
    e = used["e"].to_numpy(dtype=float)
    assert row["mean_w"] == pytest.approx((w * e).sum() / w.sum())
    assert row["n_used"] == len(used)

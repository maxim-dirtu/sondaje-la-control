---
id: T-041
title: Herding detection
status: done          # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-020]
owner: "agent:opus T-041"
branch: task/T-041-herding-detection
methodology: [M-3.4]
created: 2026-11-30
updated: 2026-11-30
---

## Goal
For every (house, entity, election) with enough polls, the ratio of the
observed variance of the house's poll shares to the variance that sampling
and the movement of the market allow, and a flag when the polls are more
stable than that.

## Context
- M-3.4: `ratio = Var_observed(s_{h,j}) / Var_expected`,
  `Var_expected = mean( s(1−s)/n · deff )` plus the variance of the market
  trend over the same period. Default flag: `ratio < 0.5` (`herding_flag`),
  at least 5 polls. M-5.1d (T-043) uses the flag as a penalty.
- Besides the polls of T-020, the market trend comes from `build/m3/market.csv`
  (M-3.1, T-023, already delivered); read it, do not refit it.
- Data limits ([first-analysis.md](../docs/reports/first-analysis.md) §1): most
  (house, election) pairs have fewer than 5 eligible polls. Only a few units
  (AtlasIntel 5 and Sociopol 12 in `pres-2025-r1`, CURS 5 in `parl-2024-cd`,
  counted per house and election, not per entity) can reach the minimum, so
  most rows will be `insufficient_data`. 26 of 36 eligible polls publish only the total sample
  size (M-1.1 OI-5), which overstates `n`, so `Var_expected` is understated
  and the ratio is biased upward.
- A low ratio is **descriptive**: it means the polls are more stable than
  sampling theory allows, which can come from weighting to targets, smoothing,
  or a stable electorate. It says nothing about a motive
  ([ADR-0003](../docs/decisions/0003-neutral-language.md)).

## Scope
**In:**
- `src/sondaje/metrics/herding.py` and `tests/`: ratio and flag, and the
  `sondaje herding` command, registered in `src/sondaje/cli.py`.
- Output to `build/herding/`: `ratios.csv` (one row per house × entity ×
  election: `n_polls`, `var_observed`, `var_expected` and its two parts,
  `ratio`, `flag`, `status`, `n_method` counts) and `settings.csv`.
- Docstrings cite `Implements METHODOLOGY M-3.4`.

**Out:** the penalty in the trust score (T-043), the convergence flag (T-042),
showing the result in the prototype (a follow-up after T-033).

## Decisions the task must make and log
M-3.4 leaves these open; options, reasons and proposed spec text go in the
Log:
1. **Unit and polls:** per (house, entity, election) on the M-3.2 campaign
   window (`campaign_days` = 120), with the eligibility rules of M-1.3 (OI-3,
   OI-4) and M-1.7, or another window. Whether a house with few polls in one
   election can pool the elections (the shares move with the campaign, so
   pooling raw variance is not obvious).
2. **"The variance of the market trend over the same period":** the variance
   of the M-3.1 curve at the house's poll dates, or of the whole period; and
   which market (all houses, or leave-one-house-out as in M-3.2).
3. **`Var_observed`:** sample variance (`ddof`) of the shares `s`, or of the
   deviations from the market; M-3.4 reads as the variance of `s` itself.
4. **`n` and `deff`:** the value used when `n_method = sample_size`, and
   `deff = 1.5` (M-4.1). Count polls by `n_method` in the output.
5. **Uncertainty of the ratio.** With 5 polls a variance ratio is very noisy;
   M-3.4 gives only the threshold. Choose and justify an interval or a
   variance-ratio test (for example chi-square), and decide whether the flag
   needs the interval to lie below 1. Do not tune the threshold to the data.
6. **"Others"** (M-1.2): exclude it, as its content depends on how a house
   publishes.

## Insufficient data
`status = insufficient_data` when a unit has fewer than 5 eligible polls (the
M-3.4 minimum; a new `MethodologyConfig` parameter, proposed for the
tunable-parameters table), or when no `n` is available for the entity's polls
(`no_sample_size`), or when `Var_expected` is not positive. The ratio and
flag stay empty, never zero or `False`: "not evaluated" is different from "no
herding". A unit with exactly the minimum carries a `few_polls` notice.

## Acceptance criteria
- [x] `uv run sondaje herding` writes `build/herding/` from the real data with
      one row per unit and explicit `insufficient_data` rows.
- [x] Tests: synthetic polls drawn from the sampling model give a ratio near
      1; artificially constant polls give a low ratio and a flag; a trending
      market with matching polls does not flag (the trend term works);
      fewer than 5 polls gives `insufficient_data`; missing `n` is handled; a
      post-vote poll (M-1.7) never enters.
- [x] The threshold and minimum are read from the configuration object
      (`MethodologyConfig`), not hard-coded.
- [x] Neutral wording in output columns and messages; docstrings cite M-3.4.
- [x] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

- **METHODOLOGY M-3.4 text** (shared file, not edited here): add the
  conventions below (proposed text in the Log, 2026-11-30 "Proposed spec
  text"), and a row `herding_min_polls | 5 | M-3.4 | T-041` in the
  tunable-parameters table. Depends on the owner's answers to Q1–Q5.
  → done (METHODOLOGY M-3.4 and the tunable rows).
- **Prototype**: show `build/herding/ratios.csv` on the timeline page (the
  `timeline.stat_herding` slot), with the interval and the neutral note, after
  T-033. → T-046.
- **Pooling across elections**: once a house has several elections with few
  polls each, a combined test (`Σ df·ratio ~ χ²(Σ df)` under the sampling
  model) would use them without pooling raw shares. Not useful with 3 elections.
  → no task (PLAN, Unassigned follow-ups).
- **T-025 sensitivity grid**: add the herding ratios to the grid (`deff`,
  `bandwidth_days`, `herding_min_polls`, `campaign_days`). → T-046.
- **T-043 (M-5.1d)**: decide how the per-entity flags of one (house,
  election) combine into a penalty (see Q3). → answered in T-043 (D-4).

## Log
- 2026-11-30 (coordinator): task file written from METHODOLOGY M-3.4. PLAN
  lists only T-020 as a dependency; the task also reads T-023's market table,
  which is already delivered.
- 2026-11-30 (agent:opus T-041): **D-1 unit and polls.** One unit per (house,
  entity, election), on the M-3.2 campaign polls
  (`market.campaign_rows`: eligible under M-1.3 OI-3/OI-4 and M-1.7, fieldwork
  ending ≤ `campaign_days` = 120 days out; target scopes pooled as in M-3.1).
  Each presidential round is its own election (M-1.6). *No pooling across
  elections*: a share is a different quantity in each election, and the raw
  variance of shares from two campaigns mixes their levels. A combined
  χ² test is listed under Follow-ups.
- 2026-11-30 (agent:opus T-041): **D-2 market.** The trend term is the
  variance of the **leave-one-house-out** M-3.1 market at the **house's own
  poll dates**, each in its poll's ballot regime: exactly the `market_loho`
  values of M-3.2 (`build/m3/deviations.csv`; a test checks equality).
  *Options:* (a) the all-house curve (`build/m3/market.csv`) at the poll
  dates; (b) the variance of the curve over the whole period; (c) LOHO at the
  poll dates. *Choice:* (c). *Reasons:* under the model
  `y_i = market(t_i) + δ_h + ε_i`, `E[S²_y] = S²_market(t_i) + mean σ_i²`
  holds for the trend **at the poll dates**, so (b) does not match the
  observed variance. The all-house curve contains the house's own polls: it
  partly follows the house's own sampling noise (fully, where the house polls
  alone), which inflates the trend term and pulls the ratio down, toward a
  flag. LOHO is independent of the house's polls. *Consequence:* a poll with no
  other house within `max_gap_days` = 28 days (same regime) is not used
  (`n_no_reference`); on the real data this leaves CURS in `parl-2024-cd` with
  3 of 5 polls, so it is `insufficient_data`. The market is computed with the
  M-3.1 code (`_fit`/`_operator` of `sondaje.metrics.market`, the functions
  that write `build/m3/`), not refitted with another model; it is computed
  in-process rather than read from `build/m3/` so that the command never
  depends on a stale build, and because `market.csv` holds the all-house curve.
  **Market noise (Q4):** the LOHO curve is an estimate and carries the other houses'
  sampling noise, which adds `E[S²_η] = tr(C·L·Σ_ref·Lᵀ)/df` to its variance
  (`L` the smoother's linear operator, `C` the centering matrix). This is
  subtracted (`var_market = max(var_market_raw − var_market_noise, 0)`),
  because left in it biases the ratio toward a flag. Real data: 0.05–0.22 pp²,
  against 1.5–3.0 pp² of sampling variance. A Monte Carlo test checks the
  formula.
- 2026-11-30 (agent:opus T-041): **D-3 `Var_observed`.** The sample variance
  of the shares `y = 100·s` themselves, as M-3.4 reads, with `ddof = 1` for
  both the shares and the market values: then `E[var_observed] = var_market +
  var_sampling` exactly under the sampling model (independent errors, constant
  house offset), so the ratio's expected value is 1. **Ballot regimes
  (extension, Q1):** both variances are taken *within* ballot regime (M-3.1)
  and pooled, `Σ_r Σ_{i∈r}(x_i − x̄_r)²/df` with `df = n_used − n_regimes`, and
  `var_sampling = Σ_r (1 − 1/m_r) Σ_{i∈r} σ_i² / df` (= mean σ² with one
  regime). *Reason:* the markets of two regimes are separate fits on different
  reference houses, so their level gap is not a trend: in `pres-2025-r1` the
  LOHO market for Sociopol on nicusor-dan is 35.6 pp in the "with Georgescu"
  regime and 19.7–22.8 pp afterwards. Read literally (one variance across
  regimes, no noise correction), the ratios would be Sociopol 0.18
  (crin-antonescu), 0.11 (nicusor-dan), 0.59, 2.01, 2.69 and AtlasIntel 0.27,
  0.44, 0.11, 2.82, 4.32: 5 flags, all driven by the regime gap. Within
  regime: 0 flags. **Complement:** `var_deviation` and `ratio_deviation` (the
  variance of the M-3.2 deviations `y − market` over `var_sampling +
  var_market_noise`) are reported as context, not as the M-3.4 ratio (Q5).
- 2026-11-30 (agent:opus T-041): **D-4 `n` and `deff`.** `n` is the M-1.1
  OI-5 value as prepared, whatever `n_method` (including `sample_size`, which
  overstates `n`, understates `var_sampling` and so biases the ratio upward,
  away from a flag: conservative). `σ_i² = 100²·s(1−s)/n·deff` with the poll's
  own `s` and `deff = MethodologyConfig.deff` (1.5, M-4.1), the same `var` as
  M-3.2. Polls without `n` are left out and counted (`n_no_sample_size`); if
  no poll with a reference has `n`, `reason = no_sample_size`. A reference poll
  without `n` leaves `var_market_noise` unknown: it is not subtracted and the
  row carries the notice `market_noise_unknown`. The polls used are counted per
  `n_method` (real data: all 12 Sociopol polls of the evaluated units are
  `sample_size`). Rounding of published shares (often to 1 pp) adds about
  1/12 pp² to the observed variance, which also biases the ratio upward.
- 2026-11-30 (agent:opus T-041): **D-5 uncertainty.** Under the sampling
  model with equal variances and no trend, `df·ratio ~ χ²(df)`. Reported:
  `p_low = P(χ²(df) ≤ df·ratio)` (one-sided, "less variation than expected"),
  its Benjamini–Hochberg `q_low` over the evaluated units of the run (M-4.5;
  the entities of one house and election are dependent), and the 90% interval
  `[df·ratio/χ²_0.95(df), df·ratio/χ²_0.05(df)]`. A trend term makes the null
  distribution narrower than χ², so `p_low` is conservative; unequal `n` within
  a unit makes it slightly optimistic (a Satterthwaite df was not used: the
  `n` of one house vary little). **The flag stays the M-3.4 rule**
  (`ratio < herding_flag`, default 0.5, not tuned); the interval is reported
  next to it, not folded in (Q3). For reference, under the model
  `P(ratio < 0.5)` is 0.26 with df = 4 and 0.11 with df = 10; requiring
  `ci90_high < 1` would need `ratio < 0.18` (df 4) or `< 0.39` (df 10).
- 2026-11-30 (agent:opus T-041): **D-6 "others".** Excluded: its content
  depends on how many options a house names (M-1.2, M-3.1).
- 2026-11-30 (agent:opus T-041): **Minimum (Q2).** New parameter
  `MethodologyConfig.herding_min_polls = 5` (M-3.4's minimum). It applies to
  `df + 1 = n_used − n_regimes + 1`: with one regime, "at least 5 polls used";
  a poll alone in its regime adds no information on stability, so it does not
  count. Real data: AtlasIntel in `pres-2025-r1` has 5 polls, 4 + 1 across the
  two regimes (df 3), so it is `insufficient_data`. Counted on polls instead,
  AtlasIntel would be evaluated: elena-lasconi ratio 0.22 [0.08, 1.87] (flag,
  with `ratio_deviation` 16.7: its polls stayed flat while the market moved),
  the other four entities 1.59–7.17.
- 2026-11-30 (agent:opus T-041): **Output.** `build/herding/ratios.csv`, one
  row per (election, house, entity) of the M-3 campaign (62 on the real data),
  and `settings.csv`. For `insufficient_data` rows every value column and
  `flag` are empty, with a `reason` (`below_min_polls`, `no_sample_size`,
  `no_positive_expected_variance`); `notice` holds `few_polls` (at the
  minimum) and `market_noise_unknown`.
- 2026-11-30 (agent:opus T-041): **Proposed spec text** for M-3.4 (for the
  coordinator, after Q1–Q5): "Unit: (house, entity, election), the M-3.2
  campaign polls, 'others' excluded. The market term is the variance of the
  leave-one-house-out market (M-3.2) at the house's poll dates, minus its
  expected sampling noise. Both variances use `ddof = 1` within ballot regime,
  pooled (`df = n_used − n_regimes`); `Var_expected` uses the M-4.1 variance
  with `n` from M-1.1 OI-5. Minimum: `df + 1 ≥ herding_min_polls` (5); below
  it, with no `n`, or with `Var_expected ≤ 0` the unit is `insufficient_data`.
  Reported with the χ² 90% interval and a one-sided p-value; the flag is
  `ratio < herding_flag`."
- 2026-11-30 (coordinator): **owner accepted all five recommended defaults**
  (within-regime variance; minimum counted per regime; T-043 penalty also
  requires `ci90_high < 1`; market-noise correction; `ratio_deviation` as
  context only) and approved PR #37. The proposed M-3.4 text above goes into
  METHODOLOGY.md in a coordinator housekeeping PR.

## Outcome
**Status: review.** `sondaje.metrics.herding` (Implements METHODOLOGY M-3.4)
and the `sondaje herding` command write `build/herding/ratios.csv` and
`settings.csv`. New parameter `MethodologyConfig.herding_min_polls` (5).
Changes: `src/sondaje/metrics/herding.py`, `src/sondaje/config.py` (one
parameter and validation), `src/sondaje/cli.py` (one registration),
`tests/test_metrics_herding.py` (19 tests).

**Result on the real data:** 62 units, 5 evaluated (Sociopol in
`pres-2025-r1`, 11–12 polls each), 57 `insufficient_data` (all
`below_min_polls`). No unit is flagged: ratios 0.68 (nicusor-dan,
90% interval 0.37–1.72) to 3.86 (elena-lasconi, 2.11–9.79). No evaluated
unit shows polls clearly more stable than sampling and the other houses' trend
allow; for elena-lasconi they varied more than expected.

**Known limitations:** few units reach the minimum; `n_method = sample_size`
for every poll used (ratio biased upward); the χ² interval is approximate; the
reference is the other three houses of the dataset (I-013). Open questions
Q1–Q5 are in the final report to the coordinator.

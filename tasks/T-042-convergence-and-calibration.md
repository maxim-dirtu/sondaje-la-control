---
id: T-042
title: Convergence flag and its calibration
status: done          # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-023]
owner: agent:opus T-042
branch: task/T-042-convergence-and-calibration
methodology: [M-3.3]
created: 2026-11-30
updated: 2026-11-30
---

## Goal
For every (house, entity, election) with an evaluable campaign, a flag that
says whether the house's early-campaign deviation from the market was large
and then closed sharply in the final window, and a documented calibration of
the thresholds `c1` and `c2`.

## Context
- M-3.3: the flag is raised when `|che_early| ≥ c1` and
  `|he_final_vs_market| ≤ c2·|che_early|`. Defaults `c1 = 2 pp`,
  `c2 = 0.33`, "to be calibrated (T-042)". M-5.1d (T-043) uses the flag as a
  penalty.
- Inputs already in `build/`: the campaign house effect `che` with its 90%
  interval and status (M-3.2, `build/m3/effects.csv`), the per-poll deviations
  from the leave-one-house-out market (`build/m3/deviations.csv`), the market
  (`build/m3/market.csv`) and the final-poll house effect `he` (M-2.5,
  `build/relative/house_effects.csv`).
- Data limits ([first-analysis.md](../docs/reports/first-analysis.md) §1, §7):
  3 elections, 4 houses, 10 final polls; Verifield has a final poll in one
  election only ([ADR-0012](../docs/decisions/0012-mvp-pollsters.md)); the
  final-poll `he` has no interval yet. Calibration against known cases is
  impossible with this data.
- The flag is **descriptive**. A house can move towards the market because
  opinion moved, because the market itself moved to the result, or because of
  its own method changes; the flag says none of these is a motive
  ([ADR-0003](../docs/decisions/0003-neutral-language.md)).

## Scope
**In:**
- `src/sondaje/metrics/convergence.py` and `tests/`: the flag, the calibration
  grid, and the `sondaje convergence` command, registered in
  `src/sondaje/cli.py`.
- Output to `build/convergence/`: `flags.csv` (one row per house × entity ×
  election: `che_early`, its interval, `he_final_vs_market`, `ratio`, `flag`,
  `status`, `n_early`, `n_final`), `calibration_grid.csv` (flag counts and
  which units change across the grid of `c1`, `c2` and the window choices) and
  `settings.csv`.
- Docstrings cite `Implements METHODOLOGY M-3.3`.

**Out:** the penalty in the trust score (T-043), herding (T-041), showing the
result in the prototype (a follow-up after T-033).

## Decisions the task must make and log
M-3.3 leaves these open; options, reasons and proposed spec text go in the
Log:
1. **"Early campaign"**: M-3.2 defines the campaign window (`campaign_days`
   = 120) and M-1.3 the final window (28 days). Define `che_early` (for
   example the campaign polls older than the final window) and the minimum
   number of polls in it (M-3.2 uses `min_polls` = 3).
2. **`he_final_vs_market`**: M-3.3 does not say which quantity. Options: the
   final poll's deviation from the leave-one-house-out market (the M-3.2
   deviation at that date, same reference as `che_early`), or the M-2.5 `he`
   (relative to the other houses' errors against the result). The first
   compares like with like; justify the choice.
3. **Uncertainty.** `che_early` has a 90% interval (M-3.2); the final
   deviation has none. Decide whether the flag also needs the interval of
   `che_early` to exclude 0, and how to treat the sign (convergence towards
   the market, not only a small final gap).
4. **What "calibration" means with 3 elections.** There is no ground truth for
   convergence, so a fitted threshold is not possible. Proposed approach:
   report the flag counts and the units that change over a documented grid of
   `c1` and `c2` (as T-025 does for the other parameters), keep the defaults
   unless the Log gives a reason, and state that the thresholds are not
   validated. Do not choose thresholds to flag or spare any house.
5. **Houses without a final poll in an election** (e.g. Verifield): the flag
   cannot be evaluated there.

## Insufficient data
`status = insufficient_data` (empty `flag`) when `che_early` is not defined
(`no_reference`, `few_polls`, or no polls before the final window), or when
the house has no final poll in the election. `flag = False` only when both
quantities exist and the rule is not met. Never impute a missing deviation.
Results on ≤ 3 elections carry `preliminary = true`.

## Acceptance criteria
- [x] `uv run sondaje convergence` writes `build/convergence/` from the real
      data, with explicit `insufficient_data` rows.
- [x] Tests: a synthetic house that is +4 pp early and on the market in the
      final window is flagged; a constant +4 pp house is not; a house within
      `c1` is not; both quantities and the thresholds are read from the
      configuration (`c1`, `c2`), not hard-coded; the edge cases
      `|che_early| = c1` and `|he| = c2·|che_early|` are included in the flag
      as M-3.3 writes (`≥`, `≤`); a post-vote poll (M-1.7) never enters.
- [x] `calibration_grid.csv` lists the grid and the units whose flag changes.
- [x] Neutral wording; docstrings cite M-3.3.
- [x] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- Re-run the calibration when more elections are backfilled (T-061).
  → T-061.
- METHODOLOGY M-3.3: add the conventions of this task (proposed text in the
  Log, D-8) once the owner has answered the open questions; add `c1`, `c2`
  "not validated" and the new options (`final_measure`, `min_early_polls`,
  `require_early_interval`, `early_regimes`) to the tunable-parameters table.
  → done (METHODOLOGY M-3.3, `c1`, `c2`, `require_early_interval` rows); the
  rows `final_measure`, `min_early_polls`, `early_regimes` are not in the
  tunable table yet (PLAN, Unassigned follow-ups).
- T-043 (M-5.1d): decide how the flag becomes a penalty, in particular for
  the "others" bucket (Q-4) and for the mirror effect with few houses (D-7).
  → answered in T-043 (D-4).
- Prototype: show `build/convergence/flags.csv` on the pollster and finding
  pages (after T-033), with the D-7 caveat next to every flag. → T-046.
- First-analysis report (T-025 module): add a convergence section and the
  calibration grid. → T-046.

## Log
- 2026-11-30 (coordinator): task file written from METHODOLOGY M-3.3.
- 2026-11-30 (agent:opus T-042): started on `task/T-042-convergence-and-calibration`.
- 2026-11-30, **D-1 "Early campaign"**. *Options:* (a) the campaign polls
  (M-3.2, ≤ `campaign_days` = 120) that end more than `window_days` (M-1.3,
  28) days before the vote; (b) a fixed early span (for example 120–60 days),
  leaving a buffer before the final window; (c) the first half of each
  house's polls. *Choice:* (a), with at least `min_polls` = 3 (M-3.2)
  evaluated polls, else `few_polls` → `insufficient_data`. `che_early` is the
  M-3.2 estimator (formula, standard error, 90% interval) applied to these
  polls only, against the **full** leave-one-house-out market of the other
  houses, so each early deviation is exactly the one in
  `build/m3/deviations.csv` (tested on the real data). *Reason:* early and
  final are then disjoint samples that partition the campaign with existing
  parameters (no new tunable); a buffer (b) would cut the few early polls
  further; (c) depends on how often a house publishes. *Effect on the real
  data:* only Sociopol in `pres-2025-r1` has 3 or more evaluated early polls
  (7); round 2 has no early polls at all (two-week campaign). 6 of 70 units
  are evaluable. The grid tests 21 and 35 days (same flags) and
  `min_early_polls` = 2.
- 2026-11-30, **D-2 `he_final_vs_market`**. *Options:* (a) the M-3.2
  deviation of the house's final poll (M-1.3, M-1.7) from the
  leave-one-house-out market at its fieldwork end; (b) the mean M-3.2
  deviation of the house's polls inside the final window; (c) the M-2.5 `he`
  of the final poll. *Choice:* (a). *Reason:* same reference and scale as
  `che_early`, so `ratio` compares like with like; (c) is measured against the
  result relative to the other houses' final errors, which come from polls
  fielded on other dates (CURS 24–26 days out) and on the common comparison
  set, so its ratio to `che_early` mixes two references; (b) dilutes the
  final picture with polls up to 28 days out. The final poll is the house's
  last published figure, the one M-1.3 and M-2 evaluate. (b) and (c) are grid
  variations and are reported per unit (`final_window_mean`, `he_m25`).
  *Caveat:* one poll has a sampling error of 0.6–2.1 pp on the real data
  (`he_final_se`), the same size as `c2·c1` = 0.66 pp; hence D-4's
  `p_flag_if_constant`.
- 2026-11-30, **D-3 Uncertainty and sign**. The flag uses the point estimates
  as M-3.3 writes it. Whether the 90% interval of `che_early` excludes 0 is
  reported (`early_excludes_zero`) and tested as a grid variation; requiring
  it is a spec change, so it is an open question (Q-3), default off. On the
  real data all 6 evaluable intervals exclude 0, so it changes nothing yet.
  *Sign:* the rule is symmetric, as written: a final deviation on the other
  side of the market counts when it is within `c2·|che_early|`. The rule
  already bounds the overshoot, and a one-sided rule would treat +4 → −0.5 pp
  as "not converged" on a difference far below the sampling error. `shift`
  (final − early) shows the direction. Both comparisons are inclusive, with a
  1e-9 pp tolerance for floating-point rounding (as the tie tolerance of
  M-4.5).
- 2026-11-30, **D-4 Calibration without ground truth**. No threshold is
  fitted. `calibration_grid.csv` has `c1` ∈ {1, 2, 3, 4} pp × `c2` ∈ {0.2,
  0.33, 0.5} (1 pp: publication rounding; 4 pp: about the final-poll MAE of
  the MVP houses; `c2`: the gap narrows by 80%, 67%, 50%), then one change at
  a time: `window_days` 21 and 35, `final_measure` (b) and (c),
  `min_early_polls` 2, `require_early_interval`, `early_regimes` =
  final ballot. Each row lists the flagged units and those added / removed
  versus the baseline. A model-based diagnostic replaces the missing ground
  truth: `p_flag_if_constant`, the probability that the final poll's
  sampling noise alone raises the flag if the house's deviation had stayed at
  `che_early` (normal, `se` = `he_final_se`), summed per grid row as
  `expected_if_constant`. *Result:* `c1` does not bind on this data (every
  evaluable `|che_early|` ≥ 4.3 pp); `c2` = 0.2 → 1 flag, 0.33 → 2, 0.5 → 4;
  `expected_if_constant` is 0.01–0.08 in the threshold rows (0.21–0.26 in the
  variations that add units), well below the observed 1–4 flags. The
  defaults are kept: nothing in the grid gives a reason to move them, and they
  were not chosen to flag or spare any house. They are not validated.
- 2026-11-30, **D-5 Houses without a final poll** (Verifield in
  `parl-2024-cd` and `pres-2025-r1`): `insufficient_data`, reason
  `no_final_poll` (15 units); `che_early` is still shown when computable.
  Other reasons: `no_early_polls`, `no_reference`, `few_polls`,
  `final_poll_lacks_entity`, `final_no_reference` (for example AtlasIntel's
  parliamentary final poll names parties no other house names), `no_m25_he`;
  several are joined with `;`. Nothing is imputed.
- 2026-11-30, **D-6 Implementation**. The quantities are recomputed with the
  public functions of `sondaje.metrics.market` (and `errors`/`relative` for
  `he_m25`) instead of reading `build/m3/*.csv`: the standard error of
  `che_early` on a subset of polls needs the market's linear operator, which
  the CSVs do not hold. The values equal the M-3.2 deviations (tested).
  "Others" is kept, as M-3 does by default (`include_others`). Ballot regimes
  are pooled in `che_early`, as M-3.2 pools them; Sociopol's early
  `pres-2025-r1` polls from before 11 March 2025 (with Călin Georgescu)
  deviate more on Nicușor Dan (−13 to −17 pp) than its later early polls (−5
  to −6 pp). With early polls of the final ballot only, Nicușor Dan stays
  flagged (−5.7 → −0.7 pp, ratio 0.12) and "others" is not (ratio 0.50).
  The full run (with the grid) takes about 15 s.
- 2026-11-30, **D-7 Mirror effect with few houses** (found while testing).
  The market of a house is the average of the *other* houses (M-3.1, M-3.2).
  With 3 or 4 houses, one house whose early deviation narrows also moves the
  market of the others, so they can show an early deviation that narrowed
  without any change in their own polls (test
  `test_with_few_houses_one_converging_house_moves_the_others_market`). On the
  real data, `min_early_polls` = 2 adds AtlasIntel's George Simion and Nicușor
  Dan in `pres-2025-r1`, the mirror image of Sociopol's. The output reports
  `early_ref_houses` and `final_ref_houses`; the summary note says so. The
  market near the `pres-2025-r1` vote rests on AtlasIntel (3 days) and CURS
  (24 days) only (I-013).
- 2026-11-30, **D-8 Proposed spec text for M-3.3** (not applied: METHODOLOGY
  is out of scope): "*Early campaign.* `che_early` is the M-3.2 campaign house
  effect over the house's campaign polls that end more than `window_days`
  (M-1.3) days before election day, against the same leave-one-house-out
  market, with its 90% interval; it needs `min_polls` evaluated polls.
  *Final gap.* `he_final_vs_market` is the M-3.2 deviation of the house's
  final poll (M-1.3) from that market at its fieldwork end. Both comparisons
  include the edge; the rule is symmetric around the market. The flag also
  requires the 90% interval of `che_early` to exclude 0. A unit without
  `che_early` (no early poll, no reference, fewer than `min_polls`) or without
  a final deviation (no final poll, entity not in it, no market at its date)
  is `insufficient_data`. The thresholds are not validated (T-042): the
  calibration grid is in `build/convergence/calibration_grid.csv`.
  Implemented by `sondaje.metrics.convergence`."
- 2026-11-30 (coordinator): **owner accepted all six recommended defaults**
  (final gap against the other houses' market; early = more than 28 days out
  with at least 3 polls; the 90% interval of `che_early` must exclude 0;
  "others" kept in the output but left out of the T-043 penalty; regimes
  pooled; `c1` = 2, `c2` = 0.33 marked "not validated") and approved PR #38.
  The proposed M-3.3 text above goes into METHODOLOGY.md in a coordinator
  housekeeping PR.
- 2026-11-30 (agent:opus T-042): applied Q-3. `require_early_interval`
  defaults to `True` (`ConvergenceConfig`, grid `Variation`); the grid's
  one-at-a-time row is now `no-early-interval` (the relaxed rule). D-3's
  "default off" is superseded; D-8 now names the interval condition. Real
  data unchanged: 6 evaluable units, 2 flagged (all 6 intervals exclude 0).

## Outcome
**Done.** `sondaje.metrics.convergence` implements METHODOLOGY M-3.3 with the
conventions D-1 to D-7; `uv run sondaje convergence` writes
`build/convergence/flags.csv` (one row per house × entity × election, 70 on
the real data), `calibration_grid.csv` (19 grid points) and `settings.csv`.
Registered in `src/sondaje/cli.py` (one import, one list entry). 21 tests in
`tests/test_metrics_convergence.py` (synthetic rule cases, edges, insufficient
data, configuration, M-1.7, grid, CLI, neutral wording, real-data invariants).

**Real data (preliminary, 3 elections).** 6 of 70 units are evaluable, all
Sociopol in `pres-2025-r1`; 2 are flagged: Nicușor Dan (early −11.1 pp
[−14.3, −7.9], final poll −0.7 pp, ratio 0.06) and "others" (−9.0 → −2.1 pp,
ratio 0.23). The flags describe an early deviation from the other houses'
market that narrowed near the vote; they say nothing about why.

**Key commits:** `T-042: start task`, `T-042: convergence flag (M-3.3),
calibration grid and sondaje convergence command`, `T-042: log, outcome`.

**Known limitations.** Only one (house, election) is evaluable; `c1`, `c2`
are not validated; one final poll carries 0.6–2.1 pp of sampling error and
`n` is overstated for most polls (M-1.1 OI-5); with 3–4 houses the reference
is thin and one house's convergence moves the others' market (D-7); "others"
reflects how many options a house names.

**Open questions for the owner** (recommended default in brackets):
- Q-1 `he_final_vs_market` = final poll's deviation from the other houses'
  market (D-2) [keep].
- Q-2 Early campaign = polls > `window_days` before the vote, ≥ 3 evaluated
  (D-1) [keep].
- Q-3 Require the 90% interval of `che_early` to exclude 0 [yes, add to
  M-3.3; no effect on current data, protects against noisy early estimates].
- Q-4 Flags on "others" [keep in the output, do not count in the T-043
  penalty].
- Q-5 Pool ballot regimes in `che_early` as M-3.2 does (D-6) [keep pooled,
  report the final-ballot variant].
- Q-6 Keep `c1` = 2 pp, `c2` = 0.33, marked "not validated" [keep].

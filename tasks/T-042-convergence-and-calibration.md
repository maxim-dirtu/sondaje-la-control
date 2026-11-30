---
id: T-042
title: Convergence flag and its calibration
status: in-progress     # todo | in-progress | review | done | blocked | dropped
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
- [ ] `uv run sondaje convergence` writes `build/convergence/` from the real
      data, with explicit `insufficient_data` rows.
- [ ] Tests: a synthetic house that is +4 pp early and on the market in the
      final window is flagged; a constant +4 pp house is not; a house within
      `c1` is not; both quantities and the thresholds are read from the
      configuration (`c1`, `c2`), not hard-coded; the edge cases
      `|che_early| = c1` and `|he| = c2·|che_early|` are included in the flag
      as M-3.3 writes (`≥`, `≤`); a post-vote poll (M-1.7) never enters.
- [ ] `calibration_grid.csv` lists the grid and the units whose flag changes.
- [ ] Neutral wording; docstrings cite M-3.3.
- [ ] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- Re-run the calibration when more elections are backfilled (T-061).

## Log
- 2026-11-30 (coordinator): task file written from METHODOLOGY M-3.3.

## Outcome
Filled in when the task moves to `review`.

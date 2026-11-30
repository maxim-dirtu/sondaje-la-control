---
id: T-041
title: Herding detection
status: in-progress     # todo | in-progress | review | done | blocked | dropped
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
- [ ] `uv run sondaje herding` writes `build/herding/` from the real data with
      one row per unit and explicit `insufficient_data` rows.
- [ ] Tests: synthetic polls drawn from the sampling model give a ratio near
      1; artificially constant polls give a low ratio and a flag; a trending
      market with matching polls does not flag (the trend term works);
      fewer than 5 polls gives `insufficient_data`; missing `n` is handled; a
      post-vote poll (M-1.7) never enters.
- [ ] The threshold and minimum are read from the configuration object
      (`MethodologyConfig`), not hard-coded.
- [ ] Neutral wording in output columns and messages; docstrings cite M-3.4.
- [ ] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
- 2026-11-30 (coordinator): task file written from METHODOLOGY M-3.4. PLAN
  lists only T-020 as a dependency; the task also reads T-023's market table,
  which is already delivered.

## Outcome
Filled in when the task moves to `review`.

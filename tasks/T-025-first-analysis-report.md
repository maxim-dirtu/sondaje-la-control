---
id: T-025
title: First analysis report and parameter sensitivity
status: review
phase: 2
depends_on: [T-010, T-012, T-013, T-014, T-015, T-021, T-022, T-023, T-024]
owner: claude-opus (github-copilot-cli)
branch: task/T-025-first-analysis-report
methodology: [M-1.3, M-1.2, M-2, M-3.2, M-4.1, M-4.2, M-4.3]
created: 2026-11-22
updated: 2026-11-28
---

## Goal
A reproducible report on the MVP data (3 elections, 2–4 pollsters) that ranks
the pollsters by accuracy and shows their house effects per party, together
with a sensitivity analysis of the main parameters.

## Context
This is the first real test of the methodology (Milestone M2). Its findings
feed the parameter defaults and the prototype (T-030). With at most 3
(house, election) pairs per house, significance results are **preliminary**
([ADR-0007](../docs/decisions/0007-mvp-scope.md)), and the report must say so
clearly.

## Scope
**In:**
- A CLI command `sondaje report` that writes to `build/`
- A committed summary `docs/reports/first-analysis.md`
- Sensitivity runs: `window_days` ∈ {21, 28, 35} (the default is 28, per
  ADR-0012), `tau` ∈ {5, 7, 10}, and
  `small_party_threshold` ∈ {0.5, 1, 2}%
- **Full sensitivity grid** (extended by the coordinator, 2026-11-28). One
  parameter at a time from the defaults (not a full factorial). Each
  variation reports the house ranking (M-2.6 relative accuracy, M-2.2 MAE)
  and the house effects per party:
  - `lt_fraction` ∈ {0, 0.5, 1}; the other `share_base_priority` order (the
    alternative OI-1 option in the T-020 Log); `zero_floor` none vs. a small
    value (justified in the Log).
  - M-3: market `weighting` recency vs. equal; `bandwidth_days` ∈ {7, 14,
    21}; `max_gap_days` 28 and a looser and a tighter value;
    `regime_min_dropped` 10 pp and alternatives; "others" in or out of M-3.
  - Domestic/total result pooling (T-023 D-4).
  - Final polls fielded 24–26 days before election day (CURS): as-is,
    excluded, and the other documented option; show which rankings depend
    on it.
  - Presidential rounds as one unit (averaged) vs. separate units
    (significance tests only).
  - Every ranking or sign that changes across the grid is flagged
    "unstable" under a documented rule.
- Parameters in the grid that are not configurable yet become configurable,
  with the current value as the default (behaviour at the defaults unchanged,
  proven by tests).
- **Owner decisions of 2026-11-28** for `src/sondaje/stats/significance.py`:
  (1) default candidate → party attribution `nominated` (a candidate counts
  as a party only when that party officially nominated them; the other modes
  stay as options); (2) presidential rounds stay separate units, one unit is
  a sensitivity option only; (3) elections with only two houses (mirror-image
  `he`) stay in the tests and are flagged in the output and the report;
  (4) a Benjamini–Hochberg q-value next to each raw p-value.
- `docs/METHODOLOGY.md`: M-1.6, M-4 and the tunable-parameters table only
  (spec text for decisions 1–4 and the new parameters).
- `src/sondaje/metrics/relative.py` docstring/note that still says "no
  significance test yet (T-024)".

**Out:**
- Bayesian modelling and the trust score.

## Acceptance criteria
- [x] One command regenerates the report from `data/`
      (`uv run sondaje report --summary docs/reports/first-analysis.md`).
- [x] The report states its limitations: sample of elections, data coverage,
      and the % of verified polls (section 1, before any result).
- [x] Rankings that are unstable across parameter settings are flagged
      (sections 7.4–7.7, rules in 7.2).
- [x] The wording follows ADR-0003 (tested: no banned word in the output).
- [x] Recommended parameter values are proposed under Follow-ups, as a
      METHODOLOGY change.

## Follow-ups
- **Proposed METHODOLOGY change: recommended parameter values** (from the
  sensitivity grid, `docs/reports/first-analysis.md` §7; not applied):
  - `window_days` = **28** (keep). 35 changes nothing; 21 drops CURS's final
    polls (26 and 24 days out) from `parl-2024-cd` and `pres-2025-r1`, which
    leaves two-house (mirror-image) comparisons there and is the only change
    that reorders the cross-election RA ranking.
  - `tau` = **7** (keep). 5 and 10 move `he` by at most 0.58 pp, no ranking
    or sign changes.
  - `small_party_threshold` = **1%** (keep). 0.5% and 2% change own-set MAE
    by up to 0.92 pp and reorder the `pres-2025-r1` own-set MAE ranking
    (AtlasIntel/Sociopol), but never RA or `he`. **Rank houses by RA on the
    common set (M-2.6, M-2.8), not by own-set MAE**: RA is invariant here.
  - `lt_fraction` = **0.5**, `share_base_priority` = default, `zero_floor` =
    **none** (keep). `lt_fraction` 0/1 change nothing (the only "<x" values
    sit in a partial topline, T-020 C-1); the other base order moves values
    by ≤ 0.08 pp; `zero_floor` = 0.005 changes no final poll (no undefined
    log-odds term; the only one is an out-of-window Sociopol poll).
  - `weighting` = **recency** (keep), but report `he` under equal weights
    next to it where they differ by > 2 pp: equal weights move `he` by up to
    4.92 pp (Sociopol, PSD, `parl-2024-cd`) and flip two signs (Sociopol AUR
    and PNL in `parl-2024-cd`), because CURS's 26-day-old poll then counts
    fully in the reference.
  - `bandwidth_days` = **14**, `max_gap_days` = **28**,
    `regime_min_dropped` = **10 pp**, `include_others` = **true** (keep).
    7/21 days move `che` by ≤ 1.59 pp, `max_gap_days` 14/42 by ≤ 2.81 pp,
    no `che` sign flips; 5 and 20 pp give the same regimes as 10 pp, while
    "no regimes" moves `che` by up to 2.55 pp (confirms D-2).
  - `result_scope` = **as_published** (keep). Comparing AtlasIntel's total-
    scope polls with the domestic result moves its RA by 1.56 pp
    (`pres-2025-r2`) without changing any ranking.
  - `scope_pooling` = **pooled** for now; `domestic_only` flips the sign of
    Sociopol's `pres-2025-r2` `che` (±0.6–0.7 pp) and moves AtlasIntel's
    `pres-2025-r1` `che` by 2.19 pp, so D-4 (scope alignment) stays open.
  - Final polls 24–26 days out: keep **as-is**, with a notice on the card;
    show the same-period comparison (§7.5) as context. Do not publish a
    cross-election ranking until T-043 decides the aggregation: it is the
    only ranking that depends on this treatment.
- **AGENTS.md §8 commands table** (shared file, not in scope): add
  `uv run sondaje report [--summary docs/reports/first-analysis.md]`.
- **METHODOLOGY M-1.4 / M-2.8 / M-3.1 text** (outside this task's METHODOLOGY
  scope): mention the new options `result_scope`, `include_others` and
  `scope_pooling` (only the tunable-parameters table lists them now), and the
  recency-vs-equal sensitivity of `he` above.
- **D-4 alignment option** (owner decision): shifting each `total`-scope poll
  by `r_domestic − r_total` before M-3 uses result data in a campaign metric;
  not implemented. `domestic_only` is the sensitivity run available now.
- **CI (optional):** a check that `docs/reports/first-analysis.md` matches
  `sondaje report` output would keep it current; it would also make every
  data task regenerate it, so it is left to the coordinator.
- **Data:** only 2 of 19 Sociopol polls and 1 of 5 Verifield polls are
  `verified` against the original publication (44% overall); one Sociopol
  `pres-2025-r1` inventory entry is still `found`.
- **T-043:** cross-election aggregation of RA (the mean is shown as
  descriptive only); Verifield has one election.
- **T-040:** with `nominated` attribution, only AUR reaches 3 units (for
  AtlasIntel, CURS, Sociopol); every other combination stays insufficient.

## Log
- 2026-11-28: Locked (branch `task/T-025-first-analysis-report`, worktree
  `sondaje-wt/T-025`). Scope extended with the coordinator's full grid and the
  owner decisions of 2026-11-28 (first commit).
- 2026-11-28: **Nominated attribution (decision 1).** The registry records
  nomination: `candidate_support.support_type` (`nominated` | `endorsed`,
  DATA_MODEL §6.10), so no data was added. `prepare()` now also returns
  `Prepared.nominations` (one row per presidential candidate with exactly one
  nominating party). Options: (a) a new column in `Prepared.rows`, carried
  through `ErrorMetrics` and `RelativeMetrics`; (b) a separate table passed
  to the tests. Choice: (b): no metric schema changes, and the hand-built
  tables of the T-021…T-024 tests stay valid. Several nominating parties
  (Antonescu: the alliance ARO and its members PSD, PNL, UDMR) or none (Dan:
  endorsements only) leave the candidate separate, as in M-1.5. Effect on
  real data: Simion → AUR (both rounds), Lasconi → USR; AUR reaches 3
  elections for AtlasIntel, CURS and Sociopol, so 3 combinations are tested
  (0 before). `party` and `entity` stay as options.
- 2026-11-28: **Rounds (decision 2).** Default unchanged (separate units).
  `combine_rounds()` averages `he` over the rounds of one presidential
  election (the `-r<N>` suffix of the ID grammar, DATA_MODEL §4.1, R-20/21);
  `n_ref_houses` is the smallest over the rounds. `--rounds combined` in
  `sondaje significance`. On real data it leaves AUR with 2 units, so nothing
  is tested.
- 2026-11-28: **Two-house elections (decision 3).** New column
  `two_house_elections` in `tests` (elections where the unit's
  `n_ref_houses` = 1) and a note in the summary. None at the defaults; under
  `window-21` / `early-finals-excluded`, `parl-2024-cd` and `pres-2025-r1`
  become two-house elections for AtlasIntel and Sociopol.
- 2026-11-28: **BH q-values (decision 4).** `sign_q`, `t_q` next to
  `sign_p`, `t_p`, via `scipy.stats.false_discovery_control(method="bh")`.
  Family: every (house, entity) tested in the run, one family per test
  (sign, t); untested rows stay empty. Tested against hand-computed reference
  values (p = .01, .04, .03, .20 → q = .04, .0533, .0533, .20) and SciPy.
- 2026-11-28: **New configurable parameters** (defaults = current
  behaviour, tests compare default and explicit runs): `MethodologyConfig.
  result_scope` (`as_published` | `domestic`, M-1.4, D-4 for M-2);
  `MarketConfig.include_others` (D-3) and `MarketConfig.scope_pooling`
  (`pooled` | `domestic_only`, D-4 for M-3). The D-4 "shift by
  `r_domestic − r_total`" option was not implemented (needs an owner
  decision; see Follow-ups).
- 2026-11-28: **Grid choices.** One parameter at a time, 25 variations
  (`sondaje.report.sensitivity_grid`). Alternative share-base order: OI-1
  option (b) of the T-020 Log, `all_respondents` first. `zero_floor` =
  0.005: a share published as 0 by a poll published to whole percent is
  below 0.5%, so 0.5% is the largest value it can stand for; it changes no
  final poll (no undefined term; the only one in the data is the "others" of
  the out-of-window Sociopol poll of 2025-03-07). `max_gap_days` 14 and 42
  (1 and 3 bandwidths). `regime_min_dropped` 5, 20 pp and "no regimes"
  (`inf`, the D-2 alternative). Market `weighting` = the M-2.8 `weighting`
  (the only weighting option; M-3 has equal weight per house by design, D-1).
- 2026-11-28: **CURS final polls (24–26 days out).** Three treatments: as-is;
  excluded (final polls > 21 days out lose their `final_poll` flag, the
  pre-ADR-0012 window; checked equal to `window-21`: same orders, same
  changes); and "same period" (T-022 Follow-ups): the M-3.2 deviation of
  each final poll from the leave-one-house-out market at its own date
  (`house_deviations`), shown next to `he`; it is not an accuracy measure,
  so it gives no ranking. Only the cross-election RA and B rankings depend
  on the treatment (Sociopol and CURS swap).
- 2026-11-28: **Instability rules.** Ranking: two houses present in both
  runs swap. Sign: a ±0.5 pp dead band (half the 1 pp publishing precision);
  unstable when both a positive and a negative value occur; the common
  "others" is left out (its content changes with the parameters). Test:
  status or mean-`he` sign changes. Documented in the report (§7.2) and the
  module docstring.
- 2026-11-28: **Report design.** `sondaje report` reuses `prepare`,
  `compute_errors`, `compute_relative`, `campaign_rows`,
  `campaign_house_effects`, `house_deviations`, `compute_significance`; it
  ranks and formats only. Output: 13 long-form CSVs and `first-analysis.md`
  in `build/report/`; `--summary` writes the Markdown to a second path. No
  timestamp, so a regeneration is byte-identical (tested). Runtime ≈ 6 s.
- 2026-11-28: **Small fix.** `market.campaign_rows` filled the regime with
  `Series.map(...).fillna(str)`, which warns (Pandas4Warning) when no poll has
  a regime (seen with "no regimes"). Replaced by a dict lookup; same values.
- 2026-11-28: **Real-data results** (defaults): per-election RA rankings —
  `parl-2024-cd` AtlasIntel < Sociopol < CURS; `pres-2025-r1` Sociopol <
  AtlasIntel < CURS; `pres-2025-r2` AtlasIntel < CURS < Sociopol < Verifield;
  all stable across the grid. Unstable: cross-election mean RA and B (CURS
  treatment), own-set MAE in `pres-2025-r1` (threshold 0.5%); `he` signs 2 of
  41 (weighting), `che` signs 2 of 58 (D-4); all 3 tests (they depend on
  attribution and rounds). Tested combinations: AUR for AtlasIntel (mean
  `he` −2.37 pp, t p = 0.46), CURS (−3.54, 0.28), Sociopol (+1.98, 0.46);
  all q = 0.46, sign p = 1.0: consistent with sampling noise or too little
  power.

## Outcome
**Done; status review.** `sondaje report` (new module `src/sondaje/report.py`,
registered in `cli.py`) regenerates `docs/reports/first-analysis.md` and the
CSVs in `build/report/` from `data/` with
`uv run sondaje report --summary docs/reports/first-analysis.md`.

- **Significance (owner decisions 1–4):** `nominated` attribution (default),
  `Prepared.nominations`, `combine_rounds` / `--rounds`, `two_house_elections`,
  BH `sign_q` / `t_q`; METHODOLOGY M-1.6, new M-4.5, tunable-parameters rows.
- **New options:** `MethodologyConfig.result_scope`,
  `MarketConfig.include_others`, `MarketConfig.scope_pooling` (defaults keep
  the previous behaviour).
- **relative.py:** the "no significance test yet (T-024)" note now points to
  `sondaje significance`.
- **Tests:** `tests/test_report.py` (12), plus new tests in
  `test_stats_significance.py`, `test_prep.py`, `test_metrics_market.py`.
- **Key commits:** `T-025: set status in-progress…`, `T-025: nominated
  attribution, BH q-values…`, `T-025: add the sondaje report command…`,
  `T-025: record the M-4 conventions…, generate the first report`.
- **Known limitations:** 3 elections (2 of them rounds of one election),
  2–4 houses per election, 44% of polls verified, `n` overstated for 26 of 36
  eligible polls; every test is preliminary; the cross-election mean is
  descriptive only (T-043).

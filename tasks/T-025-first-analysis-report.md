---
id: T-025
title: First analysis report and parameter sensitivity
status: in-progress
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
- [ ] One command regenerates the report from `data/`.
- [ ] The report states its limitations: sample of elections, data coverage,
      and the % of verified polls.
- [ ] Rankings that are unstable across parameter settings are flagged.
- [ ] The wording follows ADR-0003.
- [ ] Recommended parameter values are proposed under Follow-ups, as a
      METHODOLOGY change.

## Follow-ups

## Log

## Outcome

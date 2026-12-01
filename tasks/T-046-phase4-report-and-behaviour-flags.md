---
id: T-046
title: Phase 4 in the first-analysis report, and herding and convergence on the prototype
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-045]
owner: "T-046 agent (Sonnet)"
branch: task/T-046-phase4-report-flags
methodology: [M-3.3, M-3.4, M-4.4, M-5.1]
created: 2026-12-01
updated: 2026-12-02
---

## Goal
The committed report `docs/reports/first-analysis.md` covers the Phase 4
results (Bayesian bias, convergence, herding, trust score) with their
sensitivity, and the prototype shows the herding and convergence flags where
T-041 and T-042 left slots for them, each with its caveat.

## Context
- This bundles the small, already-specified follow-ups of
  [T-040](T-040-bayesian-bias-model.md), [T-041](T-041-herding-detection.md),
  [T-042](T-042-convergence-and-calibration.md) and
  [T-043](T-043-trust-score-v1.md), which share two file families (`report.py`
  and the site pages). It depends on [T-045](T-045-grades-and-pooled-bias-in-prototype.md)
  only so that two agents never edit the site pages at the same time; the
  report part (A) does not need it and may be done first.
- **(A) Report.** `uv run sondaje report --summary docs/reports/first-analysis.md`
  writes §1–§8 (T-025, T-036). The Phase 4 tasks each asked for a section and
  `report.py` was outside their Scope:
  - T-040: the bias model (`m̄` primary, `b` secondary) and its sensitivity
    (`bayes --sensitivity`, grid S1–S11 of the T-040 Log; the
    `τ_ε = 0` result is the one that changes the picture: 20 instead of 9 `m`
    intervals exclude 0);
  - T-041: the herding ratios, and the herding ratios added to the T-025
    sensitivity grid (`deff`, `bandwidth_days`, `herding_min_polls`,
    `campaign_days`);
  - T-042: the convergence flags and the calibration grid
    (`calibration_grid.csv`, 19 grid points);
  - T-043: the trust score with its sensitivity table (`sensitivity.csv`,
    11 variants fixed in advance).
- **(B) Prototype.** T-041: show `build/herding/ratios.csv` on the timeline
  page (the `timeline.stat_herding` slot of `locale/ro.toml`), with the
  interval and a neutral note. T-042: show `build/convergence/flags.csv` on the
  pollster and finding pages, with the D-7 caveat next to every flag (with 3
  to 4 houses the reference market is thin, and one house's convergence moves
  the others' market). The timeline page already has both slots
  (`timeline.stat_convergence`, `timeline.stat_herding`, now "not available
  yet", `timeline.not_available_m33` / `not_available_m34`). On the real
  data only 5 herding units and 6 convergence units are evaluable (Sociopol,
  `pres-2025-r1`); 2 convergence flags and no herding flag. Everything else
  is `insufficient_data` with a reason, and the page must say so instead of
  showing nothing.
- Wording: a flag describes a pattern in the polls (an early deviation that
  narrowed near the vote; polls more stable than sampling and the other
  houses' trend allow). It says nothing about why
  ([ADR-0003](../docs/decisions/0003-neutral-language.md)).

## Scope
**In:**
- **(A)** `src/sondaje/report.py` (new sections, §9 onwards, and the herding
  rows of the sensitivity grid of §7), the regenerated
  `docs/reports/first-analysis.md`, and `tests/test_report.py`. The report only
  calls the existing analysis functions; it adds no new metric.
- **(B)** `src/sondaje/site/data.py` (load the two tables; the step list is
  T-044's), the pollster, finding and timeline pages and templates,
  `locale/ro.toml` (all Romanian copy), `docs/ux/prototype.md`, `tests/`.
  The unavailable list on the home page loses `herding` and `convergence`.

**Out:**
- Any change to the metrics, thresholds or output schemas (`c1`, `c2`,
  `herding_flag` and the others stay; a calibration result that suggests other
  values goes to Follow-ups for the owner).
- Grades and pooled values on the site (T-045).
- METHODOLOGY edits.

## Decisions the task must make and log
1. **Report layout.** One section per method or one "Phase 4" section with
   subsections; whether `bayes --sensitivity` runs inside `sondaje report`
   (slow?) or its table is read from `build/bayes/` when present. Time the
   full report and log it.
2. **What the herding and convergence blocks show per unit.** Value,
   90% interval, evaluated or `insufficient_data` with its `reason`, the
   notices (`few_polls`, `market_noise_unknown`, the D-7 caveat). Where on the
   pollster page (a short "behaviour in the campaign" block) and how the
   timeline slot is worded.
3. **The "others" bucket and the two-candidate mirror.** Q-4 of T-042: flags
   on "others" stay in the output and are not scored; the site decides
   whether to show them (proposed: show, in the same block, with the
   reason they are not scored).

## Insufficient data
Every unit without an estimate shows "insufficient data" with its stored
reason (`below_min_polls`, `no_sample_size`, ...). The report says how many of
the units are evaluable and never fills a gap.

## Acceptance criteria
- [ ] `uv run sondaje report --summary docs/reports/first-analysis.md`
      regenerates the report with the four new sections, each stating its
      limits first (3 elections; one evaluable house for M-3.3 and M-3.4) and
      its sensitivity result in neutral language; a test checks that each
      section is present and that the baseline of the grid reproduces the
      command's own table.
- [ ] The herding ratios are part of the §7 grid (`deff`, `bandwidth_days`,
      `herding_min_polls`, `campaign_days`), with the units that flip.
- [ ] The timeline page fills both slots: the herding ratio and interval and
      the convergence flag of the evaluated units, and "insufficient data"
      with the reason for the others; the pollster and finding pages show the
      convergence flag with the D-7 caveat (tested on fixtures: a stored flag
      changes the page).
- [ ] No Romanian string in Python or templates; every added string passes
      the neutral-language tests of `tests/test_site.py`; all internal links
      resolve.
- [ ] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-01 (coordinator): task created from these Follow-ups:
  T-040 ("Report: a section for the bias model and its sensitivity"), T-041
  ("Prototype: show `build/herding/ratios.csv` on the timeline page" and
  "T-025 sensitivity grid: add the herding ratios"), T-042 ("Prototype: show
  `build/convergence/flags.csv` ... with the D-7 caveat" and "First-analysis
  report: a convergence section and the calibration grid") and T-043
  ("First-analysis report: a trust-score section with the sensitivity
  table").

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

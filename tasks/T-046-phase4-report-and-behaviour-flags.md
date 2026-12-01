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
- 2026-12-02 (agent T-046): started on `task/T-046-phase4-report-flags`
  (part A, the report, first).
- 2026-12-02, **D-1 Report layout and run time.** *Options:* (a) one "Phase 4"
  section with subsections; (b) one section per method. *Choice:* (b), four
  new sections after §8: §9 bias model (M-4.4), §10 herding (M-3.4), §11
  convergence (M-3.3) with §11.1 the calibration grid, §12 trust score
  (M-5.1) with §12.1 the sensitivity table; the herding ratios across the
  grid are §7.8. Each starts with `**Limits.**` (3 elections; one evaluable
  house for §10 and §11; units without an estimate counted by stored reason).
  *Where the numbers come from:* in process, with the defaults of the commands
  (`bayes`, `herding`, `convergence` and its calibration grid, `campaign-accuracy`
  for the common miss and verdicts, `trust`); the trust inputs are the same
  tables passed in memory and read back as strings, as `sondaje trust` reads
  its CSV files, so the report depends on `data/` only. A test compares the
  report's tables with the CSVs the commands write (herding `ratios`,
  convergence `flags` and `calibration_grid`, bayes `bias`, trust `scores`,
  `components`, `sensitivity`). *`bayes --sensitivity`* (about 85 s, more than
  everything else together) is **not** run inside `report`: its summary table is
  read from `<build>/bayes/prior_sensitivity_summary.csv` (new option
  `--build-dir`, default `build`; the pipeline's report step passes its own
  build dir) when the file exists **and its baseline row matches this run**
  (counts of intervals that exclude 0, posterior medians of the scales);
  otherwise §9 says "not part of this run", gives the command, and shows no
  table. The committed report was generated with the file present. *Time of the
  full `uv run sondaje report` on the real data:* about 41 s, of which the
  sections 9 to 12 repeat what the pipeline times at about 8 s (`bayes`), 11 s
  (`convergence` with its grid) and 1 s (`trust`); it was about 15 s before this
  task, and the six new variations and the herding ratios in each run account
  for the rest. The pipeline total goes from 37 s to about 65 s.
  `sondaje.report_phase4` is a new module (computation and rendering of
  sections 9 to 12 and §7.8), because `report.py` is already 1,700 lines.
- 2026-12-02, **D-2 Herding in the §7 grid.** New variations (one parameter at a
  time, defaults otherwise): `deff` 1.0 and 2.0 (`affects` M-3, M-4: it also moves
  the M-3.2 standard errors and the M-4 tables), `herding_min_polls` 3 and 8,
  `campaign_days` 60 and 180 (half and one and a half times the default). Every
  run now also computes the herding ratios; §7.8 lists, per variation that
  changes anything and for the four named parameters, the evaluated and flagged
  counts, the units that gain or lose their evaluation, the flags that flip and
  the largest change of a ratio; the other variations are named as unchanged.
  New rule in §7.2 ("Herding": evaluation or flag differs). *Side effect:*
  `campaign-days-60` also moves the campaign house effects `che`, so "campaign
  house effect signs unstable" in the key figures goes from 2 of 58 to 7 of 58
  (the five new ones are all listed under that variation). The
  report now also writes `herding.csv` and `herding_stability.csv`.
  *Result on the real data:* no flag at the baseline; flags appear only under
  `max-gap-14` (1), `campaign-days-60` (1), `herding-min-polls-3` (3, 12 more
  units evaluated), `regime-off` (4, "one curve" for the two ballot regimes,
  which T-041 D-3 explains) and none under `deff`, `bandwidth_days` or
  `herding_min_polls` = 8.
- 2026-12-02, **Wording of the report sections.** A flag is described as a pattern in
  the polls; the D-7 caveat and the "others" rule (Q-4) are in §11; grades are
  labelled "provisional, internal" in §12; "worst", "unreliable" and
  "suspicious" were added to `BANNED_WORDS` of the report (and "bad" is checked
  as a word in the tests).

### Next steps (updated with each commit)
1. Part (B): load `herding/ratios.csv` and `convergence/flags.csv` in
   `site/data.py`; timeline slots, pollster and finding pages, `locale/ro.toml`,
   `docs/ux/prototype.md`, tests; remove `herding` and `convergence` from the
   home page's unavailable list.
2. Log the decisions 2 and 3 of the task (blocks per unit; "others"), the
   Outcome, tick the criteria, set `status: review`.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

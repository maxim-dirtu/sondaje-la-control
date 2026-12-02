---
id: T-046
title: Phase 4 in the first-analysis report, and herding and convergence on the prototype
status: done            # todo | in-progress | review | done | blocked | dropped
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
- [x] `uv run sondaje report --summary docs/reports/first-analysis.md`
      regenerates the report with the four new sections, each stating its
      limits first (3 elections; one evaluable house for M-3.3 and M-3.4) and
      its sensitivity result in neutral language; a test checks that each
      section is present and that the baseline of the grid reproduces the
      command's own table.
- [x] The herding ratios are part of the §7 grid (`deff`, `bandwidth_days`,
      `herding_min_polls`, `campaign_days`), with the units that flip.
- [x] The timeline page fills both slots: the herding ratio and interval and
      the convergence flag of the evaluated units, and "insufficient data"
      with the reason for the others; the pollster and finding pages show the
      convergence flag with the D-7 caveat (tested on fixtures: a stored flag
      changes the page).
- [x] No Romanian string in Python or templates; every added string passes
      the neutral-language tests of `tests/test_site.py`; all internal links
      resolve.
- [x] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **`bayes --sensitivity` in the pipeline.** The prior-sensitivity table (about
  85 s) is read by the report only when `build/bayes/prior_sensitivity_summary.csv`
  exists and matches; a cold `pipeline` run (or a fresh clone) regenerates a
  report without it. If the committed report must be reproducible from a clean
  checkout in one command, either make the bayes sensitivity faster, or run
  `bayes --sensitivity` as the pipeline's bayes step (+80 s).
- **Report test cost.** `tests/test_report.py` now takes about 4 minutes (the
  real-data fixture runs the pipeline commands once and the full report once; the
  synthetic Phase 4 run takes about 14 s, twice more in the CLI test). If this
  slows the suite too much, the CLI test can pass `phase4=False` through an option.
- **Romanian copy for T-051.** The `[behaviour]` section of `locale/ro.toml` is
  a draft: "semnal" / "fără semnal" / "date insuficiente", the D-7 caveat and
  the reason texts need the T-051 review (neutral-language review in particular).
- **METHODOLOGY (shared file, not edited):** `campaign-days-60` shows that the
  campaign house effect sign (`che`) of 5 more (house, entity) pairs is unstable
  at a 60-day campaign window; the M-3.2 text could name this sensitivity.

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
  labelled "provisional, internal" in §12; `BANNED_JUDGEMENTS` ("worst",
  "unreliable", "suspicious") is checked on the report text next to
  `BANNED_WORDS` (they are not in `BANNED_WORDS`, which `tests/test_site.py`
  also applies to the raw locale file, where `{worst}` is a placeholder), and
  "bad" is checked as a word.
- 2026-12-02, **D-3 (task decision 2) What the blocks show per unit; part B.**
  `site/data.py` loads `herding/ratios.csv`, `herding/settings.csv`,
  `convergence/flags.csv` and `convergence/settings.csv` (the `tables` of the
  `herding` and `convergence` steps of `pipeline.py`; the settings give
  `c1`, `c2`, `window_days`, `min_early_polls`, `herding_flag` and
  `herding_min_polls`, so no threshold is typed in the site). The view models are
  in a new mixin, `site/behaviour_view.py` (like `trust_view.py`).
  *One block per check and unit* (macro `behaviour_block`): the limits first
  (elections; houses with enough polls for that check), then a tag ("semnal",
  "fără semnal" or "date insuficiente") and one sentence, then the facts (convergence:
  evaluated early polls, early deviation with its 90% interval, final deviation,
  `|final| / |early|`, `p_flag_if_constant`; herding: polls used of total, ratio
  with its 90% interval, one-sided p), then the notes: the rule with its
  thresholds marked "not validated", the D-7 caveat with the houses behind the
  early and the final market (`early_ref_houses`, `final_ref_houses`), and for
  herding the stored notices (`few_polls`, `market_noise_unknown`) and a note
  when polls publish only the total sample size (`n_method_sample_size`; the
  ratio is then biased upward). A herding flag carries the note that a low ratio
  can come from weighting to fixed targets, smoothing or a stable electorate.
  A unit without an estimate shows "date insuficiente: <stored reason in words>"
  (reason codes mapped in `[behaviour]`, unknown codes shown as stored) and no
  value; a unit not in the table says so (`no_row`).
  *Where:* **timeline** (campaign finding page): the two existing slots now show
  the tag, and under the chart (`#comportament`) both blocks; **final-poll
  finding page**: the convergence block only (that is where the early and the
  final deviations meet); **pollster card**: a new section `#comportament`
  between the pooled bias and the grade ("Comportamentul în campanie": limits,
  per election a table of the evaluated units with the two short results, each
  linking to its timeline, the count of the other units by stored reason, the D-7
  caveat and the thresholds' status), and the "Tipare în campanie" stat now shows
  the flags among the evaluated units (or "date insuficiente"). *Methodology
  page:* two new sections (M-3.3, M-3.4) with the stored thresholds, and the
  "not available" section no longer lists the flags. *Home page:* the "not
  available yet" callout is removed (the two flags were its only items), with its
  locale keys. Grades are untouched.
- 2026-12-02, **D-4 (task decision 3) The "others" bucket and the two-candidate
  mirror (Q-4 of T-042).** Followed the proposed default: the convergence flag on
  "others" is **shown** in the same block and in the pollster table, with the
  note that it does not enter the grade because its content depends on how many
  options a house names; the herding table does not evaluate "others", and the
  block says so (reason `others_herding`, not a stored code). The two-candidate
  mirror: when an election's common set has 2 entities (`comparison_sets`
  `k_common`) and the house has an evaluated convergence unit there, the note
  that the two flags are mirror images is shown; on the real data no such unit
  is evaluable (round 2 has no early polls), so the note does not appear today
  (it is exercised only by the text and the code path).
- 2026-12-02, **Real data on the pages.** Sociopol in `pres-2025-r1`: 6 convergence
  units evaluable, 2 flagged (Nicușor Dan, "others"); 5 herding units evaluable, 0
  flagged. Every other (house, entity, election) shows "date insuficiente" with
  its stored reason. The site page of a flagged unit has the D-7 caveat in the
  same block; tests (`test_a_stored_flag_changes_the_pages_with_its_caveat`)
  raise a flag in the stored tables and check the timeline, the final-poll finding
  and the pollster pages.
- 2026-12-02 (coordinator): review done; the test suite now takes 9.5 min.
  Spot check on `constatari/sociopol/nicusor-dan/pres-2025-r1/campanie/`
  matches `convergence/flags.csv` and `herding/ratios.csv`.
  **Owner decisions (PR #51):** (1) the `campaign_days` 60/180 variants stay
  in the full §7 grid, so 7 of 58 campaign house-effect signs are unstable;
  (2) §9 reads the prior-sensitivity table from `build/bayes/` (run `bayes
  --sensitivity` before regenerating the committed report); (3) "semnal" /
  "fără semnal" stays on the internal prototype, and the public wording goes
  to T-051. The owner approved PR #51.

### Next steps (updated with each commit)
1. Done: A (report), B (site), checks run (`uv sync; uv run pytest` 779 passed;
   `uv run ruff check .`; `uv run ruff format --check .`; `uv run sondaje
   validate` 0 errors). Nothing left for this task; the coordinator pushes and
   opens the PR after review.

## Outcome
**Status: review.** The first-analysis report has four new sections and a
herding part in its sensitivity grid; the prototype shows the herding and
convergence flags where T-041 and T-042 left slots.

- **(A) Report.** §9 bias model (`m̄`, `b`, scales, the S1–S11 prior sensitivity
  read from `build/bayes/` when it matches), §10 herding, §11 convergence with
  the 19-point calibration grid, §12 trust score (provisional, internal) with
  its 11-variant sensitivity table; §7.8 herding across the grid with the
  units that flip; new grid variations `deff` 1.0/2.0, `herding_min_polls` 3/8,
  `campaign_days` 60/180; `herding.csv` and `herding_stability.csv` written.
  Full `uv run sondaje report` on the real data: 41–49 s (about 15 s before).
  Code: `src/sondaje/report.py`, new `src/sondaje/report_phase4.py`;
  `pipeline.py` (the `tables` of `convergence` and `herding`; `--build-dir` for
  the report step).
- **(B) Prototype.** `site/data.py` loads the four tables;
  `site/behaviour_view.py` (new) builds the blocks; timeline slots filled,
  convergence block on the final-poll finding page, "Comportamentul în
  campanie" section and filled "Tipare în campanie" stat on the pollster card,
  two methodology sections, the home "not available yet" list removed; all
  Romanian copy in `locale/ro.toml`; `docs/ux/prototype.md` updated.
- **Real data (preliminary):** herding 5 of 62 units evaluable, none flagged;
  convergence 6 of 70, two flagged (Sociopol, Nicușor Dan and "others",
  `pres-2025-r1`); everything else shows "date insuficiente" with its reason.
- **Key commits:** `T-046: Phase 4 in the first-analysis report ...`,
  `T-046: herding and convergence flags on the timeline, finding and pollster
  pages`.
- **Checks:** `uv run pytest` 779 passed; `uv run ruff check .` and
  `uv run ruff format --check .` clean; `uv run sondaje validate` 0 errors (91
  existing warnings).
- **Known limitations:** one evaluable house for each flag; the S1–S11 table
  needs `bayes --sensitivity` to have been run (else §9 says so); the Romanian
  copy is a draft (T-051); the two-candidate mirror note has no evaluable unit
  to show on today's data.
- **Open questions for the owner** (recommended default first):
  1. The `campaign_days` = 60 variation in the §7 grid raises the count of
     unstable campaign house-effect signs from 2 to 7 of 58 [keep: it is a real
     sensitivity of M-3.2; or drop 60 and keep 90/180 if the headline count
     should stay as in the earlier report].
  2. The report reads the bayes prior sensitivity from `build/` instead of
     running it (85 s) [keep; run `bayes --sensitivity` before regenerating the
     committed report].
  3. The word "semnal" for a flag on the prototype [keep for the internal
     prototype; the public wording belongs to T-051].

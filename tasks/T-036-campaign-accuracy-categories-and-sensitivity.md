---
id: T-036
title: Campaign accuracy: stored poll categories, parameter sensitivity and AtlasIntel target scopes
status: todo            # todo | in-progress | review | done | blocked | dropped
phase: 3
depends_on: [T-034]
owner: null             # agent/session name or person, set when claimed
branch: null            # task/T-036-slug, set when claimed
methodology: [M-3.5]
created: 2026-12-01
updated: 2026-12-01
---

## Goal
The per-poll above / below / close category is stored in `build/`, so the
prototype only reads it. The M-3.5 parameters have a sensitivity report that
says which per-house verdicts flip, and the target scope of every AtlasIntel
poll in `pres-2025-r1` is verified against its original publication.

## Context
- [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)
  and METHODOLOGY M-3.5, built by
  [T-034](T-034-result-anchored-campaign-accuracy.md) (merged in #40) and shown
  by [T-035](T-035-result-first-redesign.md) (merged in #41). This task combines
  three follow-ups of those tasks; the coordinator assigned this ID.
- **(a) Stored category.** `build/campaign_accuracy/poll_deviations.csv` stores
  the signed deviation `e` of every poll, and `house_summary.csv` and
  `common_miss.csv` store a "close" `band`, but no per-poll category. The grid
  of the prototype colours a cell by comparing `|e|` with a band: the display
  rule is `side()` and `close_band()` in `src/sondaje/site/result_first.py`
  (band of the house's unit, else the band of the common miss for the same
  election and party, else no colour, "unbanded"). That is a classification the
  site does itself, which T-035 rules say it should not (the site reads stored
  categories). T-035 logged it as a follow-up.
- **(b) Sensitivity.** The T-034 decisions (half-life 28 days, "close" band of
  one 1,000-person poll with a 1 pp floor, consistency share 0.75, minimum 3
  polls) are reasoned defaults, not validated; the owner accepted them as
  defaults. T-025 did the same check for M-1 to M-4
  (`sondaje report`, `src/sondaje/report.py`, `sensitivity_grid()`, one
  parameter at a time, with stability tables). M-3.5 has the CLI options
  `--half-life-days` and `--regimes` and nothing else yet.
- **(c) AtlasIntel target scopes.** In `data/polls/atlasintel/polls.csv`, the
  `pres-2025-r1` polls dated 2025-02-24, 03-15 (headline and two scenarios) and
  04-13 have `target_scope = domestic`, and the polls dated 04-22, 05-01 and
  05-03 have `target_scope = total` with `population_geo =
  residents_and_diaspora`. M-3.5 therefore marks the AtlasIntel unit with the
  notice `mixed_target_scopes`. M-1.4: the default target is the domestic
  result; only a poll that explicitly includes the diaspora is compared with
  the total. If an early poll also included the diaspora (or a late one did
  not), its deviation is measured against the wrong result, and a verdict
  could change.
- Read first: M-1.4, M-3.5, the T-034 Log (D-1 to D-9, the output schema),
  `docs/reports/first-analysis.md` and the T-025 task Log,
  [POLL_INGESTION.md](../docs/POLL_INGESTION.md) (for any data fix),
  [ADR-0003](../docs/decisions/0003-neutral-language.md).

## Scope
**In:**
- **(a)** `src/sondaje/metrics/accuracy_campaign.py`: new column(s) in
  `poll_deviations.csv` (see *Decisions*), computed with the M-3.5 band rule;
  `src/sondaje/site/result_first.py` (and `pages.py` if needed): read the stored
  column instead of `side()` / `close_band()`; `docs/ux/prototype.md` if the
  description of the grid rule changes; the output schema section of the T-034
  task file gets a dated line (any schema change is logged there, as T-034
  says); `tests/`.
- **(b)** A sensitivity module and command for M-3.5 (for example
  `sondaje campaign-sensitivity`, registered in `src/sondaje/cli.py`, written as
  a function that `sondaje report` can reuse), a new section "Sensitivity of
  the campaign verdicts" in the generated `docs/reports/first-analysis.md`
  (regenerate it with `uv run sondaje report --summary
  docs/reports/first-analysis.md`), and `tests/`.
- **(c)** `data/polls/atlasintel/polls.csv` and the poll's notes (only if the
  check shows an error), `src/sondaje/metrics/accuracy_campaign.py` /
  `src/sondaje/prep.py` only if the *rule* for `mixed_target_scopes` is wrong,
  `data/` provenance fields for anything you verify.
- **`docs/METHODOLOGY.md`, section M-3.5 and the "Tunable parameters" table
  only** (shared file, **allowed for this task**): the stored category columns,
  the sensitivity options and results in one line each, and any rule change
  from (c). No other METHODOLOGY section.

**Out:**
- Changing the T-034 defaults. A sensitivity result that suggests a different
  default goes to the Follow-ups for the owner; it is not applied here.
- New metrics, the Bayesian model (T-040), the trust score (T-043), new pages,
  copy changes (T-051).
- Collecting new polls or elections.

## Decisions the task must make and log
1. **Columns and values.** Proposed: `side` (`above` / `below` / `close`; empty
   when `e` is empty or the row is not `ok`) and `band` (pp, the band used).
   Decide the band for a row whose unit has no `house_summary.band`
   (`insufficient_data` units). **The site output on the real data must stay the
   same** (acceptance below), so the default is to store the band exactly as
   the site derives it today (unit band, else the common-miss band, else
   empty, in which case `side` is empty). If you prefer to compute the band for
   every row from the row's own result share (so that no cell is uncoloured),
   that changes the site: log it as an option for the owner, do not apply it.
2. **Rows that do not count.** A row with a different ballot, published after
   the vote or without a fieldwork date keeps its `e` but gets no `side`, as in
   T-035 (a value without colour and a reason). The "others" bucket gets no
   `side` either (M-3.5).
3. **Sensitivity grid.** One parameter at a time from the defaults, as T-025:
   `half_life_days` ∈ {14, 28, 56} (and equal weights as an extreme),
   `close_band_min_pp` ∈ {0.5, 1, 2} and `close_ref_n` ∈ {500, 1000, 2000},
   `consistency_min` ∈ {2/3, 0.75, 1}, `accuracy_min_polls` ∈ {2, 3, 4},
   `accuracy_regimes` ∈ {`final_ballot`, `all`}, and `result_scope = domestic`
   for every poll (M-1.4). The parameters of the grid are listed in the Log
   before looking at the output; none is chosen after seeing it.
4. **How a flip is reported.** Per (election, house, entity): the baseline
   verdict and the verdict under each variation, with the count of verdicts
   that change in each direction (for example `constant_above` → `unclear`),
   and the list of the houses and parties that flip. Units that are
   `insufficient_data` in the baseline are reported separately (a lower
   `min_polls` creates a verdict, which is not a flip). Also report whether
   the common miss (`all_above` / `all_below`) changes. Describe the result
   plainly: which verdicts are stable and which depend on a parameter.
5. **AtlasIntel scopes.** For each of the 6 `pres-2025-r1` polls in the check
   (and the 2 `pres-2025-r2` polls, which are all `total`), find in the
   original report (archived under `data/raw/` through `uv run sondaje archive`
   manifests, or in the poll's `source_url`) what the sample covers: residents
   only or residents and diaspora, and any statement on the geographic
   coverage. If the publication does not say, leave `population_geo` empty,
   keep the documented M-1.4 default for that poll (domestic) and log that it
   could not be verified; never infer it from the numbers. Compare, for
   information, the unit's verdict computed with every poll against the
   domestic result (`result_scope = domestic`, which is part of the grid) with
   the as-published one.

## Insufficient data
The sensitivity report never invents a verdict: a unit that is
`insufficient_data` under a variation stays so and is counted as such. A poll
whose geographic coverage the publication does not state is not given a scope
by guess. A row with no `e` or no band has an empty `side`, never "close".

## Acceptance criteria
- [ ] `poll_deviations.csv` has the category column(s); a test checks the band
      edges (`|e| = band` is `close`, just above is `above` or `below` by the
      sign), the empty `side` for rows that do not count, for "others" and for
      a missing band.
- [ ] The site reads the stored column and no longer classifies cells itself
      (`side()` and `close_band()` removed or reduced to reading the column);
      a test changes a stored `side` in a fixture and the page changes.
- [ ] On the real data, the pollster pages and the home page are the same as
      before the change (compare the `build/site/` output before and after, and
      log the check).
- [ ] The sensitivity command writes its tables to `build/` (baseline, one row
      per variation, the flips) and the report has the new section; a test
      checks one hand-made flip (for example a unit that moves from
      `constant_above` to `unclear` when `consistency_min` goes to 1) and that
      baseline defaults reproduce `verdicts.csv`.
- [ ] The Log states which per-house verdicts flip under which parameters and
      which are stable, in neutral language (a verdict describes a systematic
      deviation or a statistical lean, never a motive).
- [ ] The Log has one entry per AtlasIntel poll checked: the scope in the data,
      what the publication says (page or quote), the result of the check and
      the fix, if any. Any data change is double-checked against the original
      and keeps its provenance; a rule change is also in METHODOLOGY M-3.5.
- [ ] METHODOLOGY changes are limited to M-3.5 and the tunable-parameters
      table; the decisions above are in the Log.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-01 (coordinator): task created from the follow-ups of
  [T-034](T-034-result-anchored-campaign-accuracy.md) (sensitivity of M-3.5;
  AtlasIntel target scopes) and [T-035](T-035-result-first-redesign.md)
  (per-poll side in `build/`). `docs/METHODOLOGY.md` (M-3.5 and the tunable
  parameters table only) is in Scope because the sensitivity or the scope
  check may need new text there.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

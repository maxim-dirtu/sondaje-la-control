---
id: T-036
title: Campaign accuracy: stored poll categories, parameter sensitivity and AtlasIntel target scopes
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 3
depends_on: [T-034]
owner: "agent:opus T-036"
branch: task/T-036-campaign-accuracy-followups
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
- [x] `poll_deviations.csv` has the category column(s); a test checks the band
      edges (`|e| = band` is `close`, just above is `above` or `below` by the
      sign), the empty `side` for rows that do not count, for "others" and for
      a missing band.
- [x] The site reads the stored column and no longer classifies cells itself
      (`side()` and `close_band()` removed or reduced to reading the column);
      a test changes a stored `side` in a fixture and the page changes.
- [x] On the real data, the pollster pages and the home page are the same as
      before the change (compare the `build/site/` output before and after, and
      log the check).
- [x] The sensitivity command writes its tables to `build/` (baseline, one row
      per variation, the flips) and the report has the new section; a test
      checks one hand-made flip (for example a unit that moves from
      `constant_above` to `unclear` when `consistency_min` goes to 1) and that
      baseline defaults reproduce `verdicts.csv`.
- [x] The Log states which per-house verdicts flip under which parameters and
      which are stable, in neutral language (a verdict describes a systematic
      deviation or a statistical lean, never a motive).
- [x] The Log has one entry per AtlasIntel poll checked: the scope in the data,
      what the publication says (page or quote), the result of the check and
      the fix, if any. Any data change is double-checked against the original
      and keeps its provenance; a rule change is also in METHODOLOGY M-3.5.
- [x] METHODOLOGY changes are limited to M-3.5 and the tunable-parameters
      table; the decisions above are in the Log.
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **Owner decision: target scope of `atlasintel-pres-2025-r1-20250413`.**
  HotNews (`atlasintel-doc-020`, 27 Apr 2025) gives diaspora subgroup values
  of the 10–13 Apr poll ("Față de precedentul sondaj AtlasIntel din perioada
  10-13 aprilie 2025 [...] în diaspora [...] Nicușor Dan, cu 14.2% (în
  scădere de la 20.7%)"), which by POLL_INGESTION §0.5 item 3 is evidence
  that its sample included the diaspora (`residents_and_diaspora`, `total`);
  but the same item names this poll as the example that stays `domestic`.
  Either reclassify the poll (data fix with the quote in `notes`, inventory
  link to doc-020, and the POLL_INGESTION example updated) or confirm that a
  subgroup value quoted in an article on *another* poll is not enough. It
  changes no verdict on the current data (T-036 Log).
  → no: the owner decided against the reclassification (2026-12-01); the
  poll stays `domestic`.
- **Option: a band for every poll row** from the row's own result share, so
  that no `ok` cell of the grid is uncoloured (today 9 small-party cells of
  `parl-2024-cd` have no band). Changes the site; owner decision.
  → no: the owner decided against it (2026-12-01).

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-01 (coordinator): task created from the follow-ups of
  [T-034](T-034-result-anchored-campaign-accuracy.md) (sensitivity of M-3.5;
  AtlasIntel target scopes) and [T-035](T-035-result-first-redesign.md)
  (per-poll side in `build/`). `docs/METHODOLOGY.md` (M-3.5 and the tunable
  parameters table only) is in Scope because the sensitivity or the scope
  check may need new text there.
- 2026-12-01 (agent:opus T-036): task picked up; branch
  `task/T-036-campaign-accuracy-followups`, worktree `..\sondaje-wt\T-036`.
- 2026-12-01 (agent:opus T-036): **(a) decisions on the stored category.**
  - **Columns:** `side` (`above` / `below` / `close`), `band` (pp, the band
    used) and `band_source` (`unit` / `common_miss`), appended at the end of
    `poll_deviations.csv` (no existing column moves). `band_source` was added
    to the proposed two columns so that a reader can tell from the row which
    band it was measured against (the common-miss band is a fallback at the
    final polls' result share, not the house's own).
  - **Band rule (default kept, site output unchanged):** the band of the
    house's unit (`house_summary.band`), else the band of the common miss of
    the same election and entity (`common_miss.band`), else none, in which
    case `side`, `band` and `band_source` are empty (the site shows the value
    without colour, "unbanded"). `close` is `|e| ≤ band` with the edges
    included and the module's `EDGE_TOLERANCE` (1e-9 pp), as the verdict's
    "close" rule. *Option for the owner, not applied:* a band for every row
    from the row's own result share `r` (the same formula), so that no `ok`
    cell is uncoloured; it would change the colour of the 9 unbanded cells
    of `parl-2024-cd` (small parties named by fewer than 3 houses' final
    polls) and could change cells whose unit band differs from their own.
  - **Rows that do not count** (`status` not `ok`: other ballot, published
    after the vote, no fieldwork date, no `n`, ...) keep `e` and get all
    three columns empty; so does "others" (no verdict, M-3.5) even when its
    unit has a band. Implemented in `poll_sides()`; the per-row rule is
    `poll_side()`.
  - **Site:** `side()` in `result_first.py` now only maps a stored row to a
    display class (`missing` when `e` is empty, `excluded` when the row is
    not `ok`, the stored side, else `unbanded`); `close_band()` was removed.
    The final-poll bars read the stored side of the final poll's row (a final
    poll row that is not `ok` is drawn without colour; none on the real data:
    all 53 final-poll rows with an `e` are `ok`). The band drawn behind the
    "largest constant deviation" chart is the stored `band` of its rows.
  - **Check on the real data:** `uv run sondaje site` before the change
    (`main` code, `build/site-before`) and after (`build/site-after`): all
    141 files are byte-identical. The 22 existing columns of
    `poll_deviations.csv` are unchanged; of the 310 rows, 142 have a side
    (`above` 54, `below` 47, `close` 41; 93 from the unit band, 49 from the
    common-miss band), 33 `ok` rows have none (24 "others", 9 unbanded).
- 2026-12-01 (agent:opus T-036): **(b) sensitivity grid, fixed before any
  run of it** (one parameter at a time from the T-034 defaults, as T-025):
  `half_life_days` 14, 56 and equal weights (`inf`); `close_band_min_pp` 0.5
  and 2; `close_ref_n` 500 and 2000; `consistency_min` 2/3 and 1;
  `accuracy_min_polls` 2 and 4; `accuracy_regimes = all`; `result_scope =
  domestic` for every poll (M-1.4). 13 variations plus the baseline. Not in
  the grid (not asked by the task, and not chosen after seeing output):
  `common_min_houses`, `interval_z`, `deff`, `campaign_days`.
  **Change rules:** per (election, house, named entity) the baseline verdict
  against each variation's verdict. `flip`: both evaluated (not
  `insufficient_data`) and different; `lost`: evaluated in the baseline,
  `insufficient_data` in the variation; `new`: `insufficient_data` in the
  baseline, evaluated in the variation (a new verdict, not a flip). A unit
  is *stable* when no variation flips or loses its verdict. The common miss
  likewise, per (election, entity). Counts per direction (for example
  `constant_above → unclear`).
- 2026-12-01 (agent:opus T-036): **(c) AtlasIntel target scopes**, checked
  against the archived originals (downloaded from the manifests' Web Archive
  snapshots to `build/atlas-check/`, git-ignored; SHA-256 matches the
  manifest for doc-002, -003, -004 (from the CDN), -005, -006, -007, -013,
  -020, -021; for the other HTML snapshots the archive served a different
  rendering of the same article, read for its text only). Rule: POLL_INGESTION
  §0.5 item 3 (an explicit statement that the *sample* includes the
  diaspora, including published diaspora subgroup results of the same poll).
  - `atlasintel-pres-2025-r1-20250224` (`domestic`, `population_geo`
    empty): doc-002 (17 pages, the Drive copy published by Nicușor Dan) has
    no crosstab and no region breakdown; p. 2 gives the universe
    "Electoratul din Romania" only; the G4Media article (doc-019) is silent
    (only reader comments speculate). **Not stated: kept `domestic`** (M-1.4
    default), not verifiable.
  - `atlasintel-pres-2025-r1-20250315` and its two scenarios (`domestic`):
    doc-003 p. 2 universe "Electoratul din Romania"; the crosstab of the
    headline scenario (p. 9, "REGIUNE") has the columns "București - Ilfov",
    "Transilvania", "Moldova", "Muntenia" and **no "Diasporă" column** (the
    May reports have one: doc-004 p. 7, doc-005 p. 5); the HotNews article
    (doc-018) does not mention the diaspora. **Not stated: kept `domestic`.**
  - `atlasintel-pres-2025-r1-20250413` (`domestic`, media only): its own
    article (doc-013) says "are ca univers electoratul din România" and does
    not mention the diaspora; Libertatea (doc-014) neither. **But** the
    HotNews article on the next poll (doc-020, 27 Apr 2025, already archived
    as evidence for the 17–22 Apr poll) gives diaspora subgroup values *of
    this poll*: "Față de precedentul sondaj AtlasIntel din perioada 10-13
    aprilie 2025, Simion ar lua acum în primul tur, în diaspora, 56.2% din
    voturi, adică cu aproape două procente mai mult. Este urmat de Nicușor
    Dan, cu 14.2% (în scădere de la 20.7%), [...] Elena Lasconi – 4.2% (de la
    6.1%). [...] Victor Ponta care avea acum nouă zile – 6.3% din voturi".
    That is a published statement that the 10–13 Apr sample also had diaspora
    respondents (same house, same fieldwork; `n` not restated). POLL_INGESTION
    §0.5 item 3 names this very poll as the example that stays `domestic`
    "without such evidence", an owner convention written before this quote
    was noticed. **Not changed here** (a documented owner convention, which
    POLL_INGESTION says not to settle alone); proposed under *Follow-ups*
    with its effect on the verdicts.
  - `atlasintel-pres-2025-r1-20250422` (`total`): doc-020 gives diaspora
    subgroup results for "17 – 22 aprilie 2025 pe un eșantion de 3.701
    respondenți" (same fieldwork and n). **Confirmed `total`.**
  - `atlasintel-pres-2025-r1-20250501` (`total`): doc-021 gives diaspora
    results for "28 aprilie – 1 mai 2025, pe un eșantion de 3.247
    respondenți". **Confirmed `total`.**
  - `atlasintel-pres-2025-r1-20250503` (`total`, published after the vote,
    never in a summary): doc-004 p. 7, "REGIUNE" has a "Diasporă" column.
    **Confirmed `total`.**
  - `atlasintel-pres-2025-r2-20250512` (`total`): HotNews (doc-015, "UPDATE
    10.56: Scorurile includ inclusiv votul din diaspora, pentru că sondajul
    AtlasIntel măsoară și acest electorat") and doc-005 p. 5 ("Diasporă"
    column). **Confirmed `total`.**
  - `atlasintel-pres-2025-r2-20250515` (`total`): HotNews (doc-016, "include
    votul din diaspora"; "diaspora (52.3% față de 47.5%)") and the report.
    **Confirmed `total`.**
  - **Result:** no data change; the `mixed_target_scopes` rule is right as
    written (each deviation against its own target). The rule of M-1.4 is
    unchanged.
  - **Effect, for information** (a copy of `data/` under `build/`, not
    committed, with the 10–13 Apr poll set to `total`): every AtlasIntel
    `pres-2025-r1` verdict stays the same (Antonescu `constant_above`,
    `mean_w` +3.45 → +3.80; Lasconi `constant_above`; Simion
    `constant_below`, −7.55 → −8.08; Dan `constant_above`, +2.45 → +2.33;
    Ponta `constant_below`), and no common-miss category changes. With every
    poll against the domestic result (`result-domestic` in the grid) the
    verdicts are also the same (Antonescu +3.45 → +2.45, still
    `constant_above`). So the scope question does not move any verdict on
    the current data.
- 2026-12-01 (agent:opus T-036): **(b) result of the sensitivity run**
  (`uv run sondaje campaign-sensitivity`; report §8). 17 (house, party)
  verdicts in the baseline (9 `constant_above`, 6 `constant_below`, 1
  `close`, 1 `unclear`; 55 `insufficient_data`).
  - **Stable** (same verdict in all 13 variations), 13: CURS `parl-2024-cd`
    PNL and PSD `constant_above`, UDMR `constant_below`, S.O.S. `close`;
    AtlasIntel `pres-2025-r1` Lasconi and Dan `constant_above`, Simion and
    Ponta `constant_below`; Sociopol `pres-2025-r1` Lasconi and Ponta
    `constant_above`, Antonescu, Simion and Dan `constant_below`.
  - **Depend on a parameter**, 4, each close to a threshold:
    - CURS / AUR (`parl-2024-cd`), `unclear` in the baseline: the weighted
      share of polls below the result is 0.73, just under 0.75, so it becomes
      `constant_below` with a half-life of 14 or 56 days, equal weights, or
      `consistency_min` 2/3; with `close_ref_n` 500 (band 3.4 pp) its interval
      [−3.3, −0.3] fits the band and it becomes `close`.
    - CURS / USR (`parl-2024-cd`), `constant_above`: the 90% interval starts
      at +0.02 pp; with a 56-day half-life or equal weights it includes 0
      (`unclear`); with `consistency_min` 1 the one early poll below the
      result (−0.3 pp, 96 days out) makes it `unclear`.
    - CURS / Forța Dreptei (`parl-2024-cd`), `constant_above` (+1.2 pp,
      interval [+0.7, +1.7], band 1 pp floor): with a 2 pp floor it is
      `close`.
    - AtlasIntel / Antonescu (`pres-2025-r1`), `constant_above`: one early
      poll below the result (−2.5 pp, 50 days out, 11% of the weight); with
      equal weights it carries 25% and the interval includes 0, and with
      `consistency_min` 1 it is not "every poll on one side"; `unclear` in
      both.
  - No verdict is lost (none becomes `insufficient_data`) in any variation;
    `accuracy_min_polls` 4, `close_band_min_pp` 0.5, `close_ref_n` 2000 and
    `result_scope = domestic` change nothing.
  - **New verdicts, not flips:** `accuracy_min_polls` 2 gives 13 units a
    verdict (4 `constant_above`, 4 `constant_below`, 5 `unclear`; including
    the two AtlasIntel `pres-2025-r2` mirror candidates);
    `accuracy_regimes = all` gives 3 (CURS `pres-2025-r1` Antonescu and
    Lasconi `constant_above`, Dan `unclear`).
  - **Common miss:** 9 of 13 categories are the same everywhere; all the
    changes come from the band: `parl-2024-cd` AUR and PNL `mixed` → `close`
    and S.O.S. `all_below` → `close` with `close_ref_n` 500 (S.O.S. also with
    a 2 pp floor); `pres-2025-r1` Antonescu `close` → `mixed` with
    `close_ref_n` 2000. The shared misses on Simion (both rounds), Lasconi,
    Dan (round 2), USR and UDMR do not depend on any parameter of the grid.
  - Reading: these verdicts describe systematic deviations of published polls
    from the result; the four that depend on a parameter are near a stated
    threshold, which says the evidence for their direction is thin; a verdict
    says nothing about a motive (ADR-0003). No default change is proposed: each
    change is a unit crossing one stated threshold, and no variation moves
    the verdicts as a whole in one direction (CURS / AUR is `unclear` only at
    the 28-day default, by a weighted share of 0.73 against 0.75, and becomes
    `constant_below` at both 14 and 56 days; that is the edge of the
    consistency rule, not evidence for another half-life).
- 2026-12-01 (agent:opus T-036): **final checks.** `uv sync`; `uv run pytest`
  692 passed; `uv run ruff check .` and `uv run ruff format --check .` clean;
  `uv run sondaje validate` 0 errors (91 warnings, all pre-existing, no data
  changed). `build/site` rebuilt after the last code change: still
  byte-identical to the `main` build (141 files).

### Next steps
- [x] (a) stored `side` / `band` / `band_source`, site reads it, tests,
      site output identical.
- [x] (c) AtlasIntel scope check (no data change; follow-up for 04-13).
- [x] (b) sensitivity module + `campaign-sensitivity` command + tests.
- [x] (b) report section "Sensitivity of the campaign verdicts"; regenerate
      `docs/reports/first-analysis.md`.
- [x] Log the flips; effect of the 04-13 scope on the AtlasIntel verdicts.
- [x] METHODOLOGY M-3.5 + tunable-parameters lines.
- [x] Full checks, Outcome, status review.
- Nothing left for this task; open points are under *Follow-ups*.
- 2026-12-01 (coordinator review): `uv sync; uv run pytest` 692 passed; ruff
  check and format clean; `sondaje validate` 0 errors (91 pre-existing
  warnings). Hand spot-check: `curs-parl-2024-cd-20241016` / USR, s = 0.15,
  r = 958,897 / 8,475,817 = 0.113133, e = +3.687 pp, band = 2.018 pp, side
  `above`, matching `poll_deviations.csv`. Status `done`.

## Outcome
**Done (status `review`).**

- **(a) Stored per-poll category.** `poll_deviations.csv` gains `side`
  (`above` / `below` / `close`), `band` and `band_source` (`unit` /
  `common_miss`), set by `poll_sides()` / `poll_side()` in
  `src/sondaje/metrics/accuracy_campaign.py` with the band rule the site used
  (unit band, else common-miss band, else empty). Rows that do not count and
  "others" have all three empty. The site (`src/sondaje/site/result_first.py`)
  reads the column: `close_band()` removed, `side()` reduced to mapping a
  stored row to a display class. Real-data site output byte-identical.
  Schema line in the T-034 task file; `docs/ux/prototype.md` grid rule.
- **(b) Sensitivity.** `src/sondaje/metrics/accuracy_sensitivity.py`, command
  `uv run sondaje campaign-sensitivity` (writes 8 CSVs and
  `campaign-sensitivity.md` to `build/campaign_sensitivity/`), reused by
  `sondaje report` as §8 "Sensitivity of the campaign verdicts" of
  `docs/reports/first-analysis.md` (regenerated). 13 of 17 baseline verdicts
  are stable; CURS/AUR, CURS/USR, CURS/FD (`parl-2024-cd`) and
  AtlasIntel/Antonescu (`pres-2025-r1`) depend on a parameter (Log). 9 of 13
  common-miss categories are stable; the changes come from the band only.
- **(c) AtlasIntel scopes.** All 8 polls (+2 scenarios) checked against the
  archived originals; no data change. The 10–13 Apr 2025 poll has diaspora
  subgroup values quoted in a later HotNews article (doc-020): owner decision
  proposed under *Follow-ups*; it changes no verdict.
- **Docs:** METHODOLOGY M-3.5 (per-poll side, sensitivity) and the M-3.5
  tunable-parameters rows only.
- **Tests:** `tests/test_metrics_accuracy_campaign.py` (band edges, unit and
  common-miss band, rows that do not count, "others", no band, `regimes
  all`), `tests/test_site.py` (stored side read; a changed stored side
  changes the page), `tests/test_metrics_accuracy_sensitivity.py` (grid
  one-at-a-time over the task values, a hand-made `constant_above` →
  `unclear` flip at `consistency_min` 1, a new verdict is not a flip, the
  baseline reproduces `verdicts.csv` on the fixtures and the real data, CLI,
  neutral words), `tests/test_report.py` (§8 present).
- **Key commits:** `c30ff11` (stored side, site, AtlasIntel check), `4fb7323`
  (sensitivity command and report section), `de15fce` (METHODOLOGY, Log).
- **Known limitations:** the T-034 defaults are unchanged (by scope); the
  grid is one parameter at a time (no interactions); the common miss rests on
  3 to 4 houses; the doc-010/-014/-015/-016/-018/-019 Web Archive snapshots
  served a rendering whose SHA-256 differs from the manifest (text read only).

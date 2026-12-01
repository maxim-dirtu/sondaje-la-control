---
id: T-035
title: Result-first redesign of the prototype
status: done        # todo | in-progress | review | done | blocked | dropped
phase: 3
depends_on: [T-033, T-034]
owner: "agent:opus T-035"
branch: task/T-035-result-first-redesign
methodology: [the new T-034 section; M-1.3, M-2.1]
created: 2026-11-30
updated: 2026-11-30
---

## Goal
The prototype leads with the official result. A reader sees at once how each
house's polls compare with the result, party by party, and reads a short plain
verdict, with the comparison with other houses as secondary context.

## Context
- [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md):
  the T-033 prototype compares houses with the **other houses**, which shows
  who is different from the group, not who is wrong. The owner rejected that
  lead. The result is the primary reference; the comparison with other houses
  is secondary (for example the common miss). Read it first, with
  [ADR-0003](../docs/decisions/0003-neutral-language.md),
  [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md) (amended),
  [ADR-0015](../docs/decisions/0015-romanian-url-keywords.md) and
  `docs/ux/prototype.md`.
- The owner's model is a spreadsheet: every poll of the year against the
  result, per party, colour-coded (above / below / close), a mean per house
  and a short verdict per party. He wants that simplicity, less text and plain
  words ("not a platform for statistics PhDs").
- **Dependency note.** This task needs the tables of
  [T-034](T-034-result-anchored-campaign-accuracy.md), which publishes their
  schema in its **first commit**. T-035 **may start in parallel** from that
  published schema (on fixtures that follow it) and **merges after T-034**.
- The T-033 pages, charts, states and routes are the base; this task changes
  what leads and what moves to a secondary section.

## Scope
**In** (prototype in `src/sondaje/site/`, its tests, `docs/ux/`):
- **Pollster page.** First a compact **grid of every poll against the result,
  per party**, with colours for above / below / close (as in the owner's
  spreadsheet). Then **one verdict line per party** in the ADR-0016 wording
  ("a pus constant {party} mai sus / mai jos decât rezultatul", "aproape de
  rezultat", "neclar", "date insuficiente"). Then the **final poll**. The
  comparison with other houses moves to a **secondary section** below.
- **Home page.** Result-anchored key findings, including the **common miss**
  (all houses on the same side of the result) when present.
- **Election page.** Every house's polls against the result **over time**.
- **Text cut to the minimum**, plain words; the statistical detail (intervals,
  weighting, thresholds) goes to the "Cum măsurăm" page.
- **Shared files allowed:** `docs/ux/` (prototype.md, visual-language.md,
  storyboard.md, sharing.md as the screens change).

**Out:**
- New metrics or any change to `build/` tables (T-034 owns them; needs go to
  the coordinator as follow-ups).
- Share buttons, exports, embeds and previews (T-055, T-056); the Bayesian
  model, the trust score and grades (T-040, T-043); final Romanian copy
  (T-051); public hosting.

## Rules
As in [T-033](T-033-visual-summaries.md):
- The site **reads only `build/`** and never recomputes a metric. Selecting,
  sorting, counting, colouring by a stored category and formatting are allowed.
- **Romanian only in locale files** (`src/sondaje/site/locale/ro.toml`).
- **Neutral language** ([ADR-0003](../docs/decisions/0003-neutral-language.md)):
  never a word that implies intent.
- **Routes follow [ADR-0015](../docs/decisions/0015-romanian-url-keywords.md)**
  (with its 2026-11-30 amendment); no English keyword in any link.
- **No share buttons.** **No ranking across elections** until T-043.
- Low-certainty, "few polls" and "date insuficiente" states stay visible; a
  missing value is never drawn as "close".

## Acceptance criteria
- [x] The pollster page opens with the grid of every poll against the result
      per party, then one verdict line per party in the ADR-0016 wording, then
      the final poll; the comparison with other houses is a secondary section.
- [x] The home page has result-anchored key findings, including the common
      miss when the data shows it.
- [x] The election page shows every house's polls against the result over time.
- [x] No hard-coded figures: every number, colour category and verdict comes
      from `build/` (tested by changing a fixture value and seeing the page
      change).
- [x] Text is cut to the minimum; statistical detail is on "Cum măsurăm".
- [x] Neutral wording (tested as in T-033); no share buttons; no
      cross-election ranking; routes follow ADR-0015; no horizontal overflow at
      375 px.
- [x] `docs/ux/` matches the new screens.
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.
- [x] **The owner has reviewed the prototype, and the feedback is in the Log.**
      (Owner approved PR #41 on 2026-11-30; see Log.)

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

- **Per-poll side in `build/` (T-034 owner).** The grid colours a cell by
  comparing the stored `e` with the stored M-3.5 band (display rule in
  `result_first.py`). A `side` column (`above` / `below` / `close`) and the
  band used, stored per row of `poll_deviations.csv`, would make the site a
  pure reader and give the units without a band (`insufficient_data`) a band
  too. Today the site falls back to `common_miss.band` and, failing that,
  shows the value uncoloured ("fără prag de comparație"). → T-036
- **Verdict vs cell colours.** (Resolved 2026-11-30: owner chose the soft
  wording below 3 p.p.; see Log.) A unit can be `constant_above` (interval above
  zero) while most of its cells are grey (inside the close band), e.g.
  AtlasIntel × Nicușor Dan, prez. 2025 t1 (+2,5 p.p., three grey
  cells). This is M-3.5 as written (the "close" verdict asks for the whole
  interval inside the band); the owner may want the wording to say "puțin
  peste" for such cases. Methodology question for the coordinator.
- **Final Romanian copy (T-051).** The common-miss sentence avoids the clitic
  form "l-au pus pe X" because entities have no grammatical gender in the
  registry; T-051 can decide.
- **Storyboard / mock-ups.** `docs/ux/mockups/pollster-card.html` and
  `target-plot.html` still show the T-031 peer-first layout; a mock-up refresh
  is optional now that the prototype exists. → T-037
- **Leaderboard (`/institute/`).** Still the T-033 per-election accuracy table
  (already result-anchored, final polls only); it could list each house's
  verdict counts per election.

## Log
- 2026-11-30 (coordinator): task created from the owner's decisions on the
  result-first framing ([ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)).
- 2026-11-30 (agent:opus T-035): task locked; worktree at
  `E:\Projects\sondaje-wt\T-035`.
- 2026-11-30 (agent:opus T-035): decisions.
  - `sondaje site` now also runs `campaign-accuracy` (new `PipelineStep` in
    `data.py`); `SiteData` loads its five tables (`settings.csv` as a dict).
  - New module `src/sondaje/site/result_first.py` (a mixin of `SiteBuilder`)
    holds every result-first view model, so `pages.py` keeps the T-030/T-033
    screens; the four T-033 home findings that compared houses with each other
    (campaign deviations, largest final-poll house effect, cross-election
    tests) are removed from the home page. Their data stays on the heatmap
    and in the pollster page's secondary section.
  - **Grid colour rule.** `build/` stores `e` per poll and a band per unit,
    not a per-poll category. The site compares `|e|` with the stored band
    (edges included, like the M-3.5 "close" rule): `house_summary.band` of
    the unit, else `common_miss.band` (same rule at the final polls' share),
    else no colour with a dashed outline. A missing `e` is hatched, never
    "close". Proposed as a follow-up for `build/`.
  - Rows that do not enter the verdict (`different_ballot`, published after
    the vote, no fieldwork date) keep their values without colour and with
    a one-line reason; alternative scenarios (`not_headline`) are left out of
    the grid and counted under it (they stay in the poll list). The "Alții"
    column is never coloured: M-3.5 gives it no verdict.
  - Verdict magnitude = `mean_w` (the weighted mean of M-3.5), one decimal;
    the "Media" row shows `mean_w` coloured by the stored verdict. Parties the
    house never named are listed in one line instead of one
    "date insuficiente" line each.
  - The pollster headline is "k din n": constant verdicts out of verdicts
    other than `insufficient_data`, summed over the house's elections (a
    count of one house's verdicts, not a ranking). No party in the first line
    (ADR-0010).
  - Election page: one small chart per party (deviation from the result over
    the campaign window, one shape per house, final poll larger, common band
    shaded); only rows with status `ok` are drawn, so the shared y scale is
    not stretched by other-ballot polls (e.g. −37 p.p. in February 2025).
  - Home: findings are (1) the common miss, (2) verdict counts with a verdict
    unit grid, (3) the largest constant deviation with its polls over time,
    (4) the T-033 final-poll accuracy range.
  - "Cum măsurăm" gets three sections (`#m-3-5`, `#tabel`,
    `#greseala-comuna`); the thresholds in the text are read from
    `campaign_accuracy/settings.csv`.
  - The "Ce nu spunem" caveat no longer contains "intenționată" (it was a
    negation, but the task bans the word); the test now also bans
    "intenționat" and "plătit".
  - Viewport check: the embedded browser ignores `setViewportSize`, so pages
    were loaded in same-origin iframes of 375, 961 and 1280 px with every
    `<details>` open: no page overflows horizontally; at 375 px the grid
    scrolls inside its own box (674 px of content in a 294 px box) with the
    date column sticky.
- 2026-11-30 (owner, via coordinator): the owner reviewed the prototype and
  approved PR #41; feedback: "nimic". Decision on open question 2: a constant
  verdict with `|mean_w|` < 3 p.p. reads "a pus constant {party} puțin mai
  sus / puțin mai jos decât rezultatul (+x p.p.)"; at 3 p.p. and above the
  ADR-0016 wording stays. Implemented as a display rule (`SOFT_VERDICT_PP` in
  `result_first.py`, documented in docs/ux/prototype.md), with a test on both
  sides of the threshold.

### Next steps
1. None: approved; the coordinator merges PR #41.

## Outcome
**Done.** The prototype leads with the official result (ADR-0016).

- **Pollster page** (`/institute/<id>/`): headline "k din n" party verdicts;
  per election a grid of every poll against the result (rows = polls in date
  order, columns = parties, cells coloured above / below / close, final poll
  framed, "Media" row in the verdict colour); one verdict line per party in
  the ADR-0016 wording with its magnitude; the final poll as a bar chart. The
  T-033 comparison with other houses is a collapsed section
  (`#comparatie`).
- **Home**: common miss, verdict counts (unit grid), largest constant
  deviation (with its polls over time), final-poll accuracy range.
- **Election page**: the common miss as the conclusion; every house's polls
  against the result over time, one chart per party, with its common-miss
  line; then the accuracy chart and the target plot.
- **Cum măsurăm**: the verdict rule, the grid legend and the common miss.
- Key commits: `3bb0d2a` (pipeline step, `result_first.py`, pollster and
  home), `d756302` (election page, methodology), `a38a18d` (display
  refinements), `e3841e4` (tests), `ad2e62a` (docs/ux).
- Tests: 8 new in `tests/test_site.py` (changed-value test on
  `verdicts`/`house_summary`/`poll_deviations`/`common_miss`, grid side rule,
  page order, grid rows, verdict wording, election charts, methodology
  thresholds, pipeline step); 3 updated (home findings, pollster headline,
  T-033 changed-value test).
- **Limitations:** the grid's above/below/close is a display rule over stored
  values (see Follow-ups); most units are `insufficient_data` with the current
  data (55 of 72), so many verdict lines say so; the Romanian copy is a draft
  for T-051; the owner has not reviewed it yet.

---
id: T-035
title: Result-first redesign of the prototype
status: in-progress   # todo | in-progress | review | done | blocked | dropped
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
- [ ] The pollster page opens with the grid of every poll against the result
      per party, then one verdict line per party in the ADR-0016 wording, then
      the final poll; the comparison with other houses is a secondary section.
- [ ] The home page has result-anchored key findings, including the common
      miss when the data shows it.
- [ ] The election page shows every house's polls against the result over time.
- [ ] No hard-coded figures: every number, colour category and verdict comes
      from `build/` (tested by changing a fixture value and seeing the page
      change).
- [ ] Text is cut to the minimum; statistical detail is on "Cum măsurăm".
- [ ] Neutral wording (tested as in T-033); no share buttons; no
      cross-election ranking; routes follow ADR-0015; no horizontal overflow at
      375 px.
- [ ] `docs/ux/` matches the new screens.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.
- [ ] **The owner has reviewed the prototype, and the feedback is in the Log.**

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
- 2026-11-30 (coordinator): task created from the owner's decisions on the
  result-first framing ([ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)).
- 2026-11-30 (agent:opus T-035): task locked; worktree at
  `E:\Projects\sondaje-wt\T-035`.

### Next steps
1. Done: `campaign-accuracy` in the site pipeline (`data.py`); `result_first.py` (grid,
   verdicts, final poll, home findings, election panels); pollster page and home page
   templates; locale keys; CSS.
2. Election page: deviation panels + common miss (code is in `result_first.py`,
   template not wired yet).
3. Methodology section M-3.5 (`#m-3-5`, linked from the pollster page).
4. Update `tests/test_site.py` (home findings, headline, changed-value test, new tests).
5. docs/ux (prototype.md, visual-language.md), browser check 375/961/1280, Log, Outcome.

## Outcome
Filled in when the task moves to `review`.

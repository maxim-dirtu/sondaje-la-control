---
id: T-033
title: Visual summaries, key findings and Romanian routes in the prototype
status: done          # todo | in-progress | review | done | blocked | dropped
phase: 3
depends_on: [T-030, T-032]
owner: agent:opus T-033
branch: task/T-033-visual-summaries
methodology: [M-1.3, M-1.7, M-2.5, M-3.2, M-5.2]
created: 2026-11-30
updated: 2026-11-30
---

## Goal
A reader gets the main result of every screen in seconds, without studying
tables: more charts, at-a-glance recognition and a plain-language conclusion
on each screen, all derived from pipeline values with their uncertainty.

## Context
- **Owner feedback on the T-030 prototype (2026-11-29, quoted from the T-030
  Log):** "the explanations work, but there's not enough data
  visualization/charts/instant recognition. I want it to be visually more
  pleasing to watch the data, and give conclusions/results that you can
  understand faster, without analyzing the data for 20 minutes." The owner
  asked for **all** of the items in *Scope* below.
- Owner decisions 2026-11-29/30: the default heatmap view is **`campanie`**
  (the only view with an interval so far); public URL keywords are Romanian
  and ASCII ([ADR-0015](../docs/decisions/0015-romanian-url-keywords.md)).
- Read first: [ADR-0003](../docs/decisions/0003-neutral-language.md) (neutral
  language), [ADR-0008](../docs/decisions/0008-product-positioning.md),
  [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md) (balanced
  lead), [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md),
  `docs/ux/prototype.md`, `docs/ux/sharing.md` and the T-030 task.
- This task closes **milestone M3** once the owner has reviewed it.

## Scope
**In** (prototype in `src/sondaje/site/`, its tests, `docs/ux/`):
- **Home page** with 3 to 5 key findings, each a templated conclusion with
  its magnitude and uncertainty and a link to the page behind it.
- **Pollster card:** a big headline number and a one-line conclusion at the
  top (the balanced lead of ADR-0010; no party in the first line by default).
- **Accuracy chart per election** (election page): the houses' error against
  the result on the common comparison set (M-2.8), with no ranking across
  elections.
- **Simpler heatmap colours:** fewer steps, with the solid/hollow interval
  rule kept; a legend that a non-expert reads without help.
- **A one-line plain-language conclusion at the top of every screen**, also
  for the states "not available yet", "no grade yet" and "few polls".
- **Heatmap default = `campanie`** (`/efecte-de-casa/` redirects there).
- **Romanian routes (ADR-0015)** in `src/sondaje/site/routes.py`, templates
  and tests; `docs/ux/sharing.md` Part A (and §15 questions 1 and 2) updated
  to match, and `docs/ux/prototype.md`.
- **UI-side T-030 follow-ups:** the ↗ source button gets a 44 px touch target
  (visual-language §10) without breaking the line of text.
- **Shared files allowed:** `docs/ux/`.

**Out:**
- Share buttons, exports, embeds and previews (T-055, T-056).
- New metrics or any change to `build/` tables (pipeline follow-ups of T-030
  go to the coordinator); the Bayesian model, herding, convergence and trust
  score (T-040…T-043) still show "not available yet".
- Final Romanian copy (T-051). Public hosting (T-050, T-052).

## Rules
- The site **reads only pipeline output** and never recomputes a metric.
  Conclusions are **templated from pipeline values**, with their uncertainty;
  selecting, sorting, counting and formatting are allowed, as in T-030.
- **Neutral language** ([ADR-0003](../docs/decisions/0003-neutral-language.md)):
  "systematic deviation", "statistical lean", "house effect"; never a word
  that implies intent.
- **No ranking across elections** (owner decision 2026-11-28) until T-043.
- **Romanian only in locale files** (`src/sondaje/site/locale/ro.toml`).
- Low-certainty, "no grade yet" and "not available yet" states stay visible.

## Acceptance criteria
- [x] No hard-coded figures: every number, conclusion and chart comes from
      `build/` (tested by changing a fixture value and seeing the page change).
- [x] Each conclusion shows its **magnitude and its uncertainty** (interval,
      sampling error or "no interval yet"), and a low-certainty one reads as
      such.
- [x] Home page with 3 to 5 key findings; a headline number and a one-line
      conclusion on every pollster card; an accuracy chart on every election
      page; a one-line conclusion on every screen.
- [x] The heatmap default is `campanie`.
- [x] Routes follow ADR-0015, with tests (every route, the redirect from
      `/efecte-de-casa/`, and no English keyword left in any generated link).
- [x] ↗ buttons have a 44 px touch target; no horizontal overflow at 375 px.
- [x] No accusatory wording and no cross-election ranking (tested, as in T-030).
- [x] `docs/ux/sharing.md` Part A and `docs/ux/prototype.md` match the routes;
      the Romanian strings are in locale files only.
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.
- [x] **The owner has reviewed the prototype, and the feedback is in the Log.**
      (Pending: the owner's review happens on the PR.)

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **Owner question: the headline number of the pollster card.** "X din N"
  counts the elections where the final poll's mean error was below the other
  houses' median (`ra` < 0). It is a count of per-election comparisons, not a
  mean or a rank, and it is shown only on the card (the leaderboard cards do
  not show it, so the four houses are not lined up by it). The owner should
  confirm that this fits "no ranking across elections" until T-043; the
  alternative is the per-election range of the mean error (sharing.md §15
  question 6).
- **`/data/` and `/embed/` keywords** are not in the ADR-0015 mapping
  (sharing.md §15 question 8, added); also the identity columns of the CSV
  export (§10.3). To decide before the mapping is frozen (T-050).
- **Mock-ups with English routes:** `docs/ux/mockups/og-previews.html`,
  `use-in-article.html` and `share-control.html` still print `/findings/…`,
  `/pollsters/…` examples (noted in the sharing.md changelog). Update with
  T-055 or leave as historical.
- **Draft ADR `docs/decisions/draft-static-site-from-build.md`** (T-030) still
  gives `/pollsters/<pollster_id>/` and `/house-effects/` → `/final/` as
  examples; the coordinator may update them when numbering the ADR.
- **Pipeline: mean-error interval.** The accuracy charts are light ("fără
  interval încă") because `mae_common` and `ra` have no interval in `build/`.
  An interval (or a bootstrap range) for `ra` would let the card say whether
  "closer than the others" is distinguishable from noise.
- **Pipeline: interval for the final-poll `he`** (carried over from T-030):
  it would let the final-poll heatmap use the same three-step colours.
- **Copy (T-051):** all new strings are in `src/sondaje/site/locale/ro.toml`
  (sections `home`, `takeaway`, `accuracy`, `election_short`, the new keys of
  `pollster`, `leaderboard`, `elections`, `election`, `heatmap`, `sources`).
- **Phone variants of the older T-030 charts.** The new wide charts have a
  360-unit phone variant; the T-030 per-party bars, target plot and timeline
  still scale one SVG down, so their text is small at 375 px (no overflow).
  T-052 could give them phone variants too.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-11-30 (coordinator): task created from the owner's T-030 feedback
  (2026-11-29). The owner accepted all five improvements listed in *Scope*.
- 2026-11-30 (agent:opus T-033): **routes (ADR-0015).** `routes.py` maps the
  English identifiers of code and `build/` (`final`, `campaign`, `all`) to
  the path keywords `finale`, `campanie`, `toate`; page keywords `institute`,
  `alegeri`, `efecte-de-casa`, `constatari`, `metodologie`, `surse` (plus
  `comparatie`, `pentru-jurnalisti` defined, not generated). Route keywords
  stay in `routes.py` (ADR-0015: "defined in one place in code"); they are
  ASCII, so the "no Romanian outside locale files" test still holds.
  `DEFAULT_MEASURE = "campaign"`; `/efecte-de-casa/` redirects to
  `/efecte-de-casa/campanie/`, and the nav link points there. A test scans
  every generated link (and the output paths) for a T-032 English keyword.
- 2026-11-30: **key findings (home).** Four, each selected, counted or
  formatted from one build table (listed in `docs/ux/prototype.md`): (1) the
  range of the final polls' mean error, min–max over the per-election rows
  of `rankings.csv`, with one accuracy chart per election on one scale;
  (2) campaign deviations whose 90% interval excludes zero, with the largest
  one (preferring `status = ok`) and the number resting on few polls;
  (3) the largest final-poll `he`, with "no interval yet" and the grid range;
  (4) cross-election tests: clear count and the smallest q against 0.05,
  marked low certainty. Cross-election means of `rankings.csv` are never
  shown (tested on home, leaderboard and elections index).
- 2026-11-30: **counts leave out "others".** The pollster lead already
  counted campaign deviations without the `_others` bucket; the heatmap
  conclusion counted it. One helper (`campaign_cells`) now gives the same
  rows everywhere: parties and candidates only. The heatmap still shows the
  "Alții (comun)" cells. So the heatmap conclusion of `pres-2025-r1` says
  "12 din 20" (was "14 din 24"); the largest clear deviation is unchanged.
- 2026-11-30: **pollster headline (ADR-0010).** Big number "X din N": the
  elections where the final poll's `ra` < 0, out of those with an `ra`; one
  line without a party; uncertainty tags ("fără interval încă",
  "certitudine scăzută", "fără notă încă" as they apply); then a chart of
  `ra` per election in **neutral grey** (closer/further is not over/under, so
  no blue/orange; visual-language §3.2). The T-030 lead sentence listing the
  elections with values is replaced by the chart; its second part (campaign
  and tests) stays. I first also put the number on the leaderboard cards and
  removed it: four counts side by side read as a ranking across elections
  (see Follow-ups for the owner question).
- 2026-11-30: **accuracy chart** (`svg.magnitude_bars`): `mae_common` per
  house, from zero, sorted by value, light bars (no interval), the house's
  target-plot shape at the bar end on the election page; also on every
  leaderboard block (the full table moved into a disclosure) and, compact,
  on the elections index and the home page.
- 2026-11-30: **heatmap colours.** Three steps per side at 2 and 5 pp (ramp
  steps 2, 3, 5 of `tokens.css`, which stay far apart in lightness) instead
  of five at 1–4 pp. New legend: seven labelled swatches in a row between
  "← mai jos decât celelalte institute" and "mai sus … →", one sentence on
  how to read it, then the ≈ / few polls / insufficient states. The pooled
  page `/efecte-de-casa/{campanie,finale}/` says the pooled value is not
  available yet and shows the heatmap of each election one below the other,
  each with its conclusion (nothing is combined).
- 2026-11-30: **one-line conclusion on every screen**, through one macro
  (`takeaway`): serif line + uncertainty tags + meta line. Elections index,
  leaderboard and sources got new templated conclusions; the final-poll
  heatmap now names its largest value ("no interval yet") instead of a
  generic sentence; the single final finding shows its grid range.
- 2026-11-30: **↗ touch target.** The button keeps its 24 px look inside the
  line of text; `::after` adds an invisible 44 × 44 px tap area. Checked in
  Chrome at 375 px: a tap 20 px from the centre hits the button.
- 2026-11-30: **phones.** The new wide charts get a 360-unit variant
  (`.only-wide` / `.only-narrow` of components.css) so their text stays
  legible. Checked with headless Chrome (Playwright, the installed Chrome) at
  375, 961 and 1280 px on all 137 pages: no horizontal overflow; two
  columns at 961 and 1280 px. The integrated browser tool timed out, so the
  checks used a scratch script under `build/` (git-ignored).
- 2026-11-30: **docs.** sharing.md Part A (§2, §3, §4.1, §4.2, §4.3, §5, §6),
  Part B route examples, §14 point 5, §15 questions 1 and 2 answered, new
  question 8 (`/data/`, `/embed/` not in ADR-0015), §16 changelog;
  prototype.md (routes, key findings, display rules); visual-language.md §5
  (heat steps, new charts) and §10; storyboard.md (heatmap default).
- 2026-11-30 (coordinator): **owner reviewed the prototype** and approved
  PR #36, with no further feedback ("none"). Decision on the open question:
  **keep the "X din N" headline on the pollster card** (a count of
  per-election comparisons), and keep it off the leaderboard. Milestone M3 is
  reached when this PR is merged.

## Outcome
**Review.** The prototype opens with what the data says, in seconds:
- **Home** (`/`): a one-line conclusion, four counts, and four key findings,
  each with a big number, a plain sentence, its uncertainty (tags + one
  line), a mini chart and a link to the page behind it, then the "not
  available yet" list.
- **Pollster card**: headline number "X din N" + one line without a party +
  neutral `ra` chart, before the per-party detail.
- **Election page**: accuracy chart (mean error on the common set, per
  house) above the target plot; plain "closest / furthest" conclusion.
- **Leaderboard**: per-election closest houses as the conclusion, an
  accuracy chart per election, the table in a disclosure.
- **Heatmap**: default `campanie`; three colour steps per side; a legend that
  reads on its own; the pooled page shows every election's heatmap.
- **Every screen**: one serif conclusion with uncertainty tags.
- **Routes**: ADR-0015 Romanian ASCII keywords everywhere.

Changed: `src/sondaje/site/` (`routes.py`, `pages.py`, `svg.py`,
`locale/ro.toml`, `static/site.css`, all templates), `tests/test_site.py`
(14 new tests: routes and keywords, redirect, no English keyword in any
link, a conclusion on every screen, uncertainty tags on result screens,
low-certainty states, home findings from build values, card headline,
accuracy chart values, a changed pipeline value changes the pages, no
cross-election ranking on summary screens, heat steps, coloured cells =
clear cells, 44 px rule), `docs/ux/` (sharing, prototype, visual-language,
storyboard). `cli.py` unchanged.

Key commits: 7c78ea0 (lock), 6c7f395 (implementation, tests, docs).

Known limitations: accuracy values and the final-poll `he` have no interval
in `build/` yet (shown as "fără interval încă"); the older T-030 charts have
no phone variant (small text at 375 px, no overflow); mock-up HTML files keep
English route examples; the owner's review is still to come.

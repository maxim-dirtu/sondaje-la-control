---
id: T-045
title: Grades and pooled bias in the prototype
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-044, T-043, T-040]
owner: T-045 agent (Opus)
branch: task/T-045-grades-pooled-bias-site
methodology: [M-4.4, M-5.1, M-5.2, M-5.3, M-5.5]
created: 2026-12-01
updated: 2026-12-02
---

## Goal
The result-first pages of the prototype show, for every house, the T-043
provisional grade (or "no grade yet"), its certainty level and a plain
explanation of what drove it, and the T-040 pooled bias against the official
result (`m`, with `b` as context), so the cross-election restriction and the
"not available yet" placeholders of Phase 3 are lifted wherever the build
tables now make it possible. Every grade is labelled provisional and internal.

## Context
- [T-043](T-043-trust-score-v1.md) writes `build/trust/` (`scores.csv`,
  `components.csv`, `explanations.csv`, `settings.csv`, `sensitivity.csv`;
  schema in the `sondaje.metrics.trust` docstring) and
  [T-040](T-040-bayesian-bias-model.md) writes `build/bayes/` (`bias.csv`,
  `house_election_error.csv`, `election_miss.csv`, `diagnostics.csv`; schema in
  `sondaje.stats.bayes`). Both tasks left the prototype unchanged on purpose
  (their Follow-ups name this task).
- **What the site says today.** `HOME_UNAVAILABLE` in `src/sondaje/site/pages.py`
  lists `grade`, `model`, `herding`, `convergence`, `transparency` as "not
  available yet" on the home page. The leaderboard states there is no overall
  ranking (`leaderboard.finding`, `leaderboard.why_no_overall`: "task T-043")
  and its Grade column is empty. `heatmap_pooled()` renders
  `/efecte-de-casa/{measure}/toate/` with "the pooled value is not
  calculated yet" (`heatmap.pooled_conclusion_*`, `heatmap.cross_election`),
  and the methodology page says the grade is not ready (`s_grade_body`,
  `s_unavailable_body`, `states.grade_pending*`). The result-first pages
  (pollster card, election page, finding page) already have a "no grade yet"
  state and a certainty tag slot (`states.*`).
- **The restriction to lift.** T-025 owner decision: "no ranking across
  elections until T-043". T-043 ends it **for the trust score only**; the
  per-election screens stay as they are. A cross-election ranking of the
  grades is therefore allowed on the prototype, with the caveats below.
- **What the numbers mean (T-043 Outcome).** With 4 houses and 3 rated, a
  percentile takes only a few values: an "F" means last of three on the two
  largest components, not an absolute level. The maximum score at 3 elections
  is 75, so no A. The bias input of every house is mainly a miss all houses
  shared. Sociopol's polls are mostly media-transcribed (`verified = false`).
  Verifield has "no grade yet" (a final poll in 1 election). The ranking is
  fragile for CURS and Sociopol (sensitivity table). Owner decision OI-2
  (2026-12-01): keep the ranking as M-5.1 says, grades internal and
  provisional.
- **Pooled values (T-040).** `m` = `b + γ` is the house's expected error
  against the result (primary, owner decision Q7); `b` is net of the common
  miss (peer-relative, secondary); `γ` is the miss all houses share. They are
  computed on the **final poll** of each (house, election), not on the
  campaign: the pooled page for the `campaign` measure has no result-anchored
  pooled value (see Decisions).
- Rules that bind this task: [ADR-0007](../docs/decisions/0007-mvp-scope.md)
  (results are preliminary), [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md)
  (grades provisional; at least 3 elections; the card leads with a balanced
  summary, not a grade), [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)
  (the official result is the primary reference), [ADR-0003](../docs/decisions/0003-neutral-language.md)
  (neutral wording), [ADR-0015](../docs/decisions/0015-romanian-url-keywords.md)
  (routes). Publishing grades by name (Q4) and the right of reply (T-053) are
  **not** decided: the prototype stays internal.
- Read first: `docs/ux/prototype.md`, `docs/ux/storyboard.md` (pollster card,
  states), `docs/ux/sharing.md` (route semantics), the T-035 and T-036 task
  files (how the result-first pages read stored tables and never classify),
  the T-043 Log (D-1 … D-11, "results"), the T-040 Log, METHODOLOGY M-5.5.

## Scope
**In:**
- `src/sondaje/site/data.py`: load the `build/trust/` and `build/bayes/`
  tables (the commands come from the pipeline list of T-044; the step's
  `tables` field names what is read). The site selects, joins and sorts; it
  computes no metric and classifies nothing: grade, certainty, percentiles,
  status and flags are read as stored.
- `src/sondaje/site/pages.py`, `result_first.py`, the Jinja templates and
  `site.css`: the grade, certainty and explanation on the pollster card; the
  Grade column and a cross-election grade table on the leaderboard (the
  overview), with the components behind each grade (raw value, percentile,
  weight, status) in an expandable "how this grade was built" block; the
  pooled `m` (with its 90% interval, `P(sign)` and `preliminary`/`few_units`
  notices) on `/efecte-de-casa/final/toate/` and on the pollster card, with `b`
  as secondary context; the home page's "not available yet" list reduced to
  what is still missing (`herding`, `convergence`, `transparency` stay unless
  T-046 shows them); the methodology page entries for M-4.4, M-5.1 to M-5.5.
- `src/sondaje/site/locale/ro.toml` (and any new content file under
  `src/sondaje/site/locale/`): **all Romanian copy**, including the
  templated explanation built from the codes in `explanations.csv`. No
  Romanian string in Python or templates.
- `tests/test_site.py` (or a new `tests/test_site_trust.py`): see Acceptance.
- `docs/ux/prototype.md` and the route table in `docs/ux/sharing.md` if a
  route changes.

**Out:**
- Herding and convergence flags on the timeline and pollster pages (T-046;
  they appear in the explanation text only as the stored reasons say).
- The pooled value for the `campaign` measure (needs a model on the whole
  campaign, not on the final poll; see Decisions), new metrics, any change to
  `build/` schemas (a missing column goes to Follow-ups).
- Publishing grades by name, the right of reply and the public launch
  wording (Q4, T-051, T-053, T-054); the lift of the heatmap "campaign"
  default (T-033 owner decision stays).
- The M-5.4 weight validation, and a tie band or scoring affiliations (the
  owner decided against both on 2026-12-01).

## Decisions the task must make and log
1. **The cross-election grade view.** Proposed: a table on the leaderboard
   page below the per-election tables, with the houses that have a grade in
   score order, then the houses with "no grade yet" (not ranked), each row
   showing the grade, the certainty tag, the number of elections and a
   "provisional" label; plus a sentence that the order is among the houses
   rated and can change with each added election. Decide whether the page
   headline changes from "per election" to "per election, and overall" and
   how `leaderboard.finding` reads now (it currently says there is no
   overall ranking).
2. **How to show the percentile problem.** With three houses a percentile is
   0, 50 or 100. Show the raw value next to the percentile and say plainly
   that a grade is relative to the other rated houses (T-043 Outcome); do not
   show a grade letter without its certainty and "provizorie".
3. **Neutral wording of the explanation.** Template per component from
   `explanations.csv` (strongest, weakest, missing inputs, notes). Name what
   the number measures ("closeness to the result", "deviation in a consistent
   direction"), not what it implies; no motive words, no "worst", "bad" or
   "unreliable" (ADR-0003). List the wording and the check (extend
   `test_locale_uses_neutral_language` and
   `test_pages_use_neutral_language_and_no_fiction_banner` in
   `tests/test_site.py`) in the Log.
4. **Where `m` shows.** Proposed: `/efecte-de-casa/final/toate/` (house ×
   entity, `m̄` as the value, interval and `P(sign)`, colour only when the 90%
   interval excludes 0, as the campaign map does); per-election `m` values on
   the election page only if the layout stays simple (else Follow-up); `b`
   and `γ` under "context" with the reason (net of the common miss).
5. **`/efecte-de-casa/campaign/toate/`.** It stays "not calculated" with a
   reason (the model uses final polls), pointing to the per-election campaign
   verdicts of M-3.5, **or** is removed from the route list. Say which, and
   what the sharing-URL contract (`sharing.md`) needs.
6. **"Internal" marking.** How the pages show that grades are internal and
   provisional (a banner on the grade blocks, the `states.provisional` tag)
   and that they are not for sharing yet (check `sharing.md` for share
   actions on these blocks; if there are any, disable them for grades).
7. **Status handling.** For every status of `scores.csv` / `bias.csv`
   (`ok`, `few_units`, `insufficient_data`, `not_converged`, `not_identified`,
   `no_grade_yet`, `preliminary`, `not_in_basis`, …) say what the page shows.
   The site never shows a number for a status without one.

## Insufficient data
A house with "no grade yet" shows the reason (final polls in fewer than 3
elections; the number it has) and its findings. A component or `m` row with
`insufficient_data` or `not_converged` shows "indisponibil" and the reason from
the table, never a zero or an average. If `build/trust/` or `build/bayes/` is
missing, the build stops with the same error message the other tables give
(`missing pipeline output ...; run without --skip-pipeline`).

## Acceptance criteria
- [ ] On the real data, the pollster card of each house shows its grade or
      "no grade yet" (Verifield), the certainty, the explanation and the
      "provisional / internal" label; the leaderboard has the Grade column
      and the cross-election table of Decision 1; the home page no longer
      lists `grade` and `model` as unavailable.
- [ ] `/efecte-de-casa/final/toate/` shows the pooled `m` with interval and
      sign probability for every (house, entity) row of `bias.csv`, with
      `b` as context; the `campaign` pooled route follows Decision 5.
- [ ] The site only reads: a test that changes a stored grade, certainty or
      `m` in a fixture and checks that the page changes, and a test that no
      page contains a grade without "provizorie" and its certainty tag.
- [ ] Every Romanian string is in a locale/content file (a test or grep over
      `src/sondaje/site/*.py` and the templates finds none); neutral wording
      is checked over every string added (the two neutral-language tests of
      `tests/test_site.py`, extended).
- [ ] The static pages still build with `uv run sondaje site`, all internal
      links resolve (`test_every_internal_link_resolves`), and `docs/ux/prototype.md`
      matches the pages.
- [ ] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-01 (coordinator): task created from the Follow-ups of
  [T-040](T-040-bayesian-bias-model.md) ("Show the pooled values in the
  prototype") and [T-043](T-043-trust-score-v1.md) ("Show grades, certainty
  and explanations ... lift the cross-election restriction"). It depends on
  [T-044](T-044-pipeline-runner.md) because the site must read `build/bayes/`
  and `build/trust/`, and T-043 asked for `trust` in the site's `PIPELINE`:
  one agent owns that list (T-044), this task only reads its output.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

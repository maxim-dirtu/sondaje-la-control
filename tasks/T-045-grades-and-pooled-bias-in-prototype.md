---
id: T-045
title: Grades and pooled bias in the prototype
status: done            # todo | in-progress | review | done | blocked | dropped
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
- [x] On the real data, the pollster card of each house shows its grade or
      "no grade yet" (Verifield), the certainty, the explanation and the
      "provisional / internal" label; the leaderboard has the Grade column
      and the cross-election table of Decision 1; the home page no longer
      lists `grade` and `model` as unavailable.
- [x] `/efecte-de-casa/final/toate/` shows the pooled `m` with interval and
      sign probability for every (house, entity) row of `bias.csv`, with
      `b` as context; the `campaign` pooled route follows Decision 5.
      (The route is `/efecte-de-casa/finale/`, see Decision 4 in the Log.)
- [x] The site only reads: a test that changes a stored grade, certainty or
      `m` in a fixture and checks that the page changes, and a test that no
      page contains a grade without "provizorie" and its certainty tag.
- [x] Every Romanian string is in a locale/content file (a test or grep over
      `src/sondaje/site/*.py` and the templates finds none); neutral wording
      is checked over every string added (the two neutral-language tests of
      `tests/test_site.py`, extended).
- [x] The static pages still build with `uv run sondaje site`, all internal
      links resolve (`test_every_internal_link_resolves`), and `docs/ux/prototype.md`
      matches the pages.
- [x] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **Per-election `m` on the election page and the card** (Decision 4): the
  per-(house, election, entity) `m` of `build/bayes/house_election_error.csv`
  is shown only as the largest single-election deviation in the grade
  explanation. A small "against the result, by the model" column in the
  pollster card's per-election sections would show where opposite misses
  cancel in `m̄` (Simion −7 pp in r1, +5 pp in r2). Not done: the election
  page already carries four result-first blocks.
- **Pooled single-finding pages** `/constatari/{pollster}/{lean}/toate/finale/`
  (sharing.md §4.1: a heatmap cell links to the pooled finding). The pooled
  cells link nowhere yet; a page per `bias.csv` row (the `m̄`, `b`, the
  per-election `m` and `γ`) would complete the route contract.
- **Entity identity in the pooled grid:** `bias.csv` is keyed by `lean_id`
  (M-4.5 `nominated`), so "AUR" pools George Simion; the grid labels it
  "AUR, cu George Simion". The registry has no short label for a pooled
  identity; T-051 may want one.
- **`explanations.csv` values:** the English `text` carries some values that
  have no column (the counterpart of an affiliation, the entities of a
  convergence flag). The site reads them from the registry and from the
  component rows instead; a `detail` column in `explanations.csv` (trust,
  not in this Scope) would let the site template every line from one row.
- **PLAN / METHODOLOGY (shared files):** PLAN's Phase 4 row for T-045 and the
  "not available yet" list can be updated by the coordinator; no METHODOLOGY
  change is needed (the site reads M-4.4 and M-5.5 as written).
- **Romanian copy review (T-051):** every new string is in
  `locale/ro.toml` sections `[grade]`, `[component]`, `[reason]`,
  `[explain]`, `[pooled]` (draft).

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-01 (coordinator): task created from the Follow-ups of
  [T-040](T-040-bayesian-bias-model.md) ("Show the pooled values in the
  prototype") and [T-043](T-043-trust-score-v1.md) ("Show grades, certainty
  and explanations ... lift the cross-election restriction"). It depends on
  [T-044](T-044-pipeline-runner.md) because the site must read `build/bayes/`
  and `build/trust/`, and T-043 asked for `trust` in the site's `PIPELINE`:
  one agent owns that list (T-044), this task only reads its output.
- 2026-12-02 (T-045 agent): picked up; worktree `E:\Projects\sondaje-wt\T-045`,
  branch `task/T-045-grades-pooled-bias-site`. Inputs as observed
  (`uv run sondaje pipeline`, 34 s): `trust/scores.csv` AtlasIntel C (66.25),
  Sociopol D (46.25), CURS F (37.5), all `provisional = True`, certainty
  medium, `max_score` 75; Verifield `no_grade_yet` (`below_min_elections:1<3`,
  certainty low). `bayes/bias.csv`: 35 rows, all `ok` or `few_units` (26 with
  one election), `diagnostics.csv` `converged = True`; 9 rows whose `m̄`
  interval excludes 0; 4 `b` values `not_identified` (AtlasIntel: DREPT, POT,
  REPER, SENS, which it alone polled in 2024).
- 2026-12-02 (T-045 agent): **how the site reads the tables.** The `bayes`
  and `trust` steps of `PIPELINE` (`src/sondaje/pipeline.py`) now list their
  `tables` (`bias`, `house_election_error`, `election_miss`, `diagnostics`;
  `scores`, `components`, `explanations`, `settings`, `sensitivity`); no
  other list. A missing file stops the build with the existing message
  (`missing pipeline output …; run without --skip-pipeline`, test). The
  view models are in a new mixin `src/sondaje/site/trust_view.py` (like
  `result_first.py`). The old `grade_state`, which derived the certainty and
  "no grade yet" from `N` in the site, is replaced by the stored
  `grade`, `grade_status`, `certainty`, `provisional` of `scores.csv`; the
  M-5.2 constants left `pages.py`. The site selects (the row of a house, the
  largest part of `systematic_bias`, the largest `|m|` of a house), sorts (by
  stored `score`, by `|m̄|`) and counts (sensitivity grades, verdicts, rows
  whose interval excludes 0); it subtracts nothing (the "shared part"
  `m̄ − b̄` of the T-043 text is not shown; `b̄` and `γ` are shown as stored).
  `pollster_affiliations.csv` is read from `data/registry/` for the
  affiliation line (names only; the English descriptions are not shown).
- 2026-12-02 (T-045 agent): **Decision 1, the cross-election grade view.**
  A section "Nota provizorie, pe toate alegerile" (`/institute/#nota`) below
  the per-election tables: houses with `grade_status = graded` by stored
  `score` (place 1, 2, 3), then the others marked "neclasat"; columns place,
  house, grade (letter · provizorie, certainty, sensitivity counts), score of
  the possible maximum ("66,25 din max. 75"), elections with a final poll;
  the components of every house in one disclosure; an "uz intern" callout and
  the sentence that the order is only among the houses rated and can change
  with each election. The page **headline stays per election** (the title
  and the conclusion still name the closest house per election): the
  per-election, result-anchored tables remain the primary view, and the grade
  is internal, so it does not become the page's headline (ADR-0010 spirit).
  `leaderboard.finding` now reads "We show the final polls separately for each
  election. Below, the provisional grade over the {n} elections (internal):
  its order is only among the houses rated and can change with each added
  election." The "why no overall ranking" disclosure became "why the grade is
  provisional and internal". The Grade column of the per-election tables and
  the house cards at the top show the stored grade.
- 2026-12-02 (T-045 agent): **Decision 2, the percentile problem.** Every
  component row shows the raw value with its unit next to the percentile and
  the pool ("100 din 100 (între 3 institute)"), the weight and the points;
  a note under each component table says a percentile is only the place among
  the rated houses (0, 25, 50, 75 or 100 with three) and that the raw value is
  shown for that reason; the explanation adds the stored `few_houses` note
  ("a grade shows the place among the houses rated, not an absolute level").
  The sensitivity counts of `sensitivity.csv` (grid fixed in the T-043 Log)
  are shown next to every grade: AtlasIntel "C în 9, fără notă în 1 și D în 1";
  CURS "D în 5, F în 5, fără notă în 1"; Sociopol "D în 7, F în 2, fără notă
  în 1, C în 1" (the "fără notă" is variant H2, where no house has a score).
- 2026-12-02 (T-045 agent): **Decision 3, neutral wording of the
  explanation.** One Romanian template per stored code of `explanations.csv`
  (`[explain]` in `ro.toml`): `graded` / `no_grade_yet` / `insufficient_data`
  summaries; `strongest_component` "A ridicat cel mai mult scorul: …" and
  `weakest_component` "A coborât cel mai mult scorul: …" (what moved the
  score, never "best"/"worst"); `missing_input` and `not_rated_value`; the
  notes (`provisional`, `max_score`, `weights_not_validated`, `few_houses`,
  `unverified_polls`, `bias_mainly_shared_miss`, `penalty_not_in_basis`); the
  context lines, filled from the stored rows (`accuracy_election` from the
  component parts, `bias_driver` from `bias.csv`, `largest_election_miss`
  from `house_election_error.csv`, `campaign_verdicts` from `verdicts.csv`,
  `convergence_flag`/`herding_flag` with the stored "not scored" reason,
  `party_commissioned`, `affiliation`). Component names say what is measured:
  "Apropierea de rezultat", "Abaterea în aceeași direcție", "Transparența",
  "Comportamentul în campanie", "Istoricul"; direction "mai mic e mai bine
  pentru notă". Check: `BANNED_GRADE` in `tests/test_site.py` (worst, bad,
  unreliable, cel mai prost, prost, proastă, cel mai rău, cea mai rea,
  nefiabil…, de neîncredere, neserios…) is added to both
  `test_locale_uses_neutral_language` (over every non-comment line of
  `ro.toml`, placeholders excluded, and it asserts the five new sections
  exist) and `test_pages_use_neutral_language_and_no_fiction_banner` (over
  the text of every generated page), next to the existing ADR-0003 lists.
- 2026-12-02 (T-045 agent): **Decision 4, where `m` shows.**
  `/efecte-de-casa/finale/` (the pooled page of the `final` measure; the task
  text's `/efecte-de-casa/final/toate/` is this route: `toate` is a scope of
  `/constatari/` only, sharing.md §3.2) is now a house × entity grid of the
  stored `m̄` with its 90% interval, `P(sign)` (the probability of the side of
  the mean), `b` as small context text, coloured only when the interval
  excludes 0 (the campaign map's rule), dashed for `few_units`; `γ` per
  election and entity (`election_miss.csv`) in a disclosure with the reason
  (`m̄ = b + mean γ`; `b` is net of the common miss, so peer-relative).
  Columns are `lean_id` (M-4.5 identity: "AUR, cu George Simion"), ordered by
  the number of houses, then units. The pollster card gets the same values in
  a table "Pe toate alegerile" (largest `|m̄|` first, elections, `b` with its
  interval or the stored `b_status` reason). The per-election `m` on the
  election page is a Follow-up (the page already has four blocks).
- 2026-12-02 (T-045 agent): **Decision 5, `/efecte-de-casa/campanie/`.** Kept,
  "not calculated" with the reason: the M-4.4 model uses the final poll of
  each (house, election), so there is no campaign pooled value; the page
  points to the per-election M-3.5 verdicts on the pollster cards and to the
  pooled final page, and keeps the per-election maps. Not removed: the
  default `/efecte-de-casa/` redirects to it (owner decision 2026-11-29,
  ADR-0015 point 4), so removing it would break the route contract.
  `sharing.md` §4.1 notes and changelog updated; no route changed.
- 2026-12-02 (T-045 agent): **Decision 6, "internal" marking.** Every grade
  block (the card badge, the card section `#nota`, the leaderboard table and
  cards) carries `data-grade` and `data-share="off"`, an "uz intern" tag and
  the callout "Uz intern, provizoriu: nota este provizorie și de uz intern: nu
  se distribuie. Publicarea notelor pe numele institutelor și dreptul lor la
  replică nu sunt decise încă." The letter reads "Notă provizorie C" (or
  "C · provizorie" inline) with the certainty meter and word. The prototype
  has no share control (sharing.md §11 is for T-050); §11 now says grades are
  never shared and the card preview leaves the grade out until Q4. Test
  `test_no_grade_without_provisional_and_its_certainty` parses every page:
  every element with a grade letter contains "provizorie" and a certainty
  word and has `data-share="off"`, and no grade letter is drawn outside such
  an element. The card still opens with the T-035 balanced headline; the
  badge sits beside it, the full grade section comes after the per-election
  results and the pooled bias.
- 2026-12-02 (T-045 agent): **Decision 7, statuses.**
  `scores.csv`: `graded` → letter, "provizorie" when `provisional`, certainty,
  score of the maximum; `no_grade_yet` → "Fără notă încă" + "Nota cere
  sondaje finale la cel puțin {min} alegeri; {name} are la {n}" (min from
  `settings.csv`), raw values without percentile, not ranked;
  `insufficient_data` → "Fără notă: date insuficiente" + the stored reason in
  words, no letter, not ranked; a house with no row → "Fără notă încă" (no
  certainty shown). `components.csv`: `ok` → value, percentile, weight,
  points; `not_rated` → value, "fără percentilă: sondaje finale la mai puțin
  de 3 alegeri"; `insufficient_data` → "indisponibil: {reason}", no number;
  parts `not_in_basis` → "lăsat deoparte pentru toate institutele: {reason}";
  `not_evaluated` → "neevaluat: {reason}". `bias.csv`: `ok` → value;
  `few_units` → value, dashed, "o singură alegere"; `insufficient_data`,
  `not_converged` or any other status, or an empty `m_mean` → "indisponibil"
  + reason, no number; `b_status = not_identified` → `b` "indisponibil" +
  reason; `preliminary` → every value is called preliminary in the page meta;
  `diagnostics.csv` `converged != True` → the pooled sections show only "the
  model did not pass its fit checks". Reason codes (`code:detail`) are mapped
  in `[reason]`; an unknown code is shown as recorded. Test
  `test_stored_status_without_a_number_reads_unavailable`.
- 2026-12-02 (T-045 agent): **other choices.** (a) The home "not available
  yet" list keeps `herding` and `convergence` (T-046). `transparency` is
  **removed** too, although the task text says it stays: the M-5.3 share is
  now stored (`components.csv`, `transparency`) and shown in every grade's
  component table and in the card's "Transparență" stat, so listing it as
  unavailable would be false. (b) Scores are shown with 2 decimals (66,25),
  as stored, to avoid a rounded 66,2 against a CSV 66.25. (c) Methodology
  page: new sections `#m-4-4` (the model, `m̄`, `b`, `γ`), `#m-5-1` (weights
  from `settings.csv`), `#m-5-2` (N0, grade and certainty thresholds,
  provisional and internal, from `settings.csv`), `#m-5-3` (checklist),
  `#m-5-5` (conventions); `#not-available` updated.
- 2026-12-02 (T-045 agent): **checks.** `uv sync; uv run pytest` (763
  passed), `uv run ruff check .`, `uv run ruff format --check .` (pass),
  `uv run sondaje validate` (0 errors, 91 warnings, all pre-existing registry
  warnings). `uv run sondaje site --skip-pipeline` writes 138 pages. Visual
  check (local server): the card badge, the grade section and the pooled grid
  render as intended. **Next steps:** none; status `review`.
- 2026-12-02 (coordinator): review done. Spot checks against the CSVs:
  the Sociopol card (D, 46,25/75, medium) matches `trust/scores.csv`; the
  Sociopol × PSD `m̄` (+3,6, +0,4 … +6,9) matches `bayes/bias.csv`.
  **Owner decisions (PR #50):** (1) `transparency` is removed from the home
  page's "not available yet" list; (2) the leaderboard headline stays "per
  election", with the grade table as a section below it. The owner approved
  PR #50.

## Outcome
**Delivered.** The prototype reads `build/trust/` and `build/bayes/` (their
tables listed in the `bayes` and `trust` steps of `PIPELINE`) and shows, as
stored:
- on every pollster card: the grade badge beside the T-035 headline ("Notă
  provizorie C", certainty, "uz intern"; Verifield "Fără notă încă"), a
  "Pe toate alegerile" table of the pooled `m̄` per party (90% interval,
  `P(sign)`, elections, `b` as context), and a "Nota provizorie: ce a contat"
  section (internal callout, the Romanian explanation from the codes of
  `explanations.csv`, sensitivity counts, the components with raw value,
  percentile, pool, weight, points and status); the "Transparență" stat shows
  the stored M-5.3 share;
- on `/institute/`: the stored grade in the Grade column and the cards, and
  the cross-election table `#nota` (graded houses by stored score, then
  "neclasat"), with the components of each grade;
- on `/efecte-de-casa/finale/`: the house × entity grid of `m̄` (coloured only
  when the interval excludes 0), `b` and `γ` as context;
  `/efecte-de-casa/campanie/` says why there is no pooled campaign value;
- on `/` the "not available yet" list reduced to the M-3.4 / M-3.3 flags; on
  `/metodologie/` sections for M-4.4, M-5.1, M-5.2, M-5.3 and M-5.5 with the
  stored settings.
Every Romanian string is in `locale/ro.toml` (new sections `[grade]`,
`[component]`, `[reason]`, `[explain]`, `[pooled]`). `docs/ux/prototype.md`
and `docs/ux/sharing.md` (§4.1 notes, §11, changelog) updated; no route
changed.

**Key commits:** `0c2e250` (start), `8adc44e` (data, view models, templates,
copy), `6e20074` (tests), `cbc442f` (docs, CSS, Log), and the status commit.

**Tests added or extended** (`tests/test_site.py`): `test_grades_follow_m52`
(rewritten: stored grade and certainty), `test_no_grade_without_provisional_and_its_certainty`,
`test_pollster_card_explains_the_stored_grade`,
`test_grade_and_pooled_bias_follow_changed_stored_values`,
`test_stored_status_without_a_number_reads_unavailable`,
`test_pooled_final_page_shows_every_bias_row`,
`test_leaderboard_lists_grades_by_stored_score_then_unranked`,
`test_missing_trust_output_stops_the_build`; `BANNED_GRADE` added to both
neutral-language tests.

**Known limitations.** Per-election `m` is shown only as the largest
single-election deviation (Follow-up); pooled cells do not link to pooled
single-finding pages (Follow-up); the Romanian copy is a draft for T-051;
`transparency` was removed from the home "not available" list against the
task's parenthesis (reason in the Log).

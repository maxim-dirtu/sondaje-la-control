---
id: T-034
title: Result-anchored campaign accuracy
status: done        # todo | in-progress | review | done | blocked | dropped
phase: 3
depends_on: [T-020, T-021]
owner: "agent:opus T-034"
branch: task/T-034-result-anchored-accuracy
methodology: [M-3.5]  # new section added by this task (ID proposed); also M-1.3, M-1.4, M-2.1, M-3.2, M-4.1
created: 2026-11-30
updated: 2026-11-30
---

## Goal
For every poll of a campaign, its signed deviation from the **official
result**; for every house, election and entity, a summary that weights the
last weeks more and rewards a consistent direction; for every election and
entity, the miss that all houses share; and a verdict category for each house,
election and entity. This is the pipeline half of the result-first framing of
[ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md);
T-035 shows it.

## Context
- [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md):
  the prototype compared each house with the **other houses** (M-2.5, M-3.2),
  which shows who differs from the group, not who is wrong. The official
  result becomes the primary reference; the comparison with other houses stays
  as secondary context. Read it first, then
  [ADR-0003](../docs/decisions/0003-neutral-language.md) (neutral language) and
  [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md).
- The owner's model is a spreadsheet: every poll of the year against the
  result, per party, signed deviation, mean per house, and a short verdict per
  party. Polls months before the vote measure opinion then, so one early
  deviation is not by itself an error; a **consistent** direction (same side of
  the result across polls, and a final poll that misses on the same side) is.
- Already available and reused, not recomputed: the prepared polls and
  eligibility (M-1, T-020), the signed errors `e_j = 100·(s_j − r_j)` (M-2.1,
  T-021) on the comparison basis of M-1.4 (domestic for polls of residents,
  total where the poll includes the diaspora), the sampling error (M-4.1) and
  the campaign window of M-3.2 (`campaign_days`).
- Data limits ([first-analysis.md](../docs/reports/first-analysis.md) §1): few
  polls per (house, election); many units will be `insufficient_data`. The
  common miss rests on 3 to 4 houses only (I-013).

## Scope
**In:**
- A new pipeline module (for example `src/sondaje/metrics/accuracy_campaign.py`)
  and its `sondaje` CLI subcommand, registered in `src/sondaje/cli.py`, that
  writes to a **new `build/` folder** (for example `build/campaign_accuracy/`).
- Tables (the names and columns are published first, see below):
  1. **Per poll × entity:** the signed deviation from the official result, in
     pp, on the comparison basis of M-1 (reuse the existing basis, for example
     domestic vs total), for **all campaign polls** (not only the final one),
     with the days before the election, the poll's sampling error, and the
     provenance keys needed to link back to the poll.
  2. **Per house × election × entity:** the recency-weighted mean signed
     deviation and the unweighted mean; the uncertainty of the weighted mean
     from each poll's sampling error; a direction-consistency measure (the
     share of polls on the same side of the result); the final poll's
     deviation; and the **jump**, the difference between the final poll and
     the house's own earlier trend.
  3. **Per election × entity:** the **common miss**, the deviation of all
     houses together (for example the mean over houses of the house means, with
     the number of houses and how many are on the same side).
  4. **Per house × election × entity: the verdict**, one category of
     `constant_above`, `constant_below`, `close`, `unclear`,
     `insufficient_data`, with the documented thresholds and the reason.
- `settings.csv` with every parameter and the decisions below.
- A **new METHODOLOGY section** (shared file, **allowed for this task**;
  proposed ID M-3.5, or a new M-7 if the coordinator prefers), citing
  ADR-0016, with the formulas, the thresholds and the tunable-parameters rows.
  Docstrings cite it (`Implements METHODOLOGY M-x.y`).
- Tests (see Acceptance criteria).

**Out:**
- Any UI (T-035).
- The Bayesian model (T-040, paused), the trust score (T-043), grades.
- Changing M-2.5, M-3.2, M-3.3 or M-3.4 or their tables: they stay as
  secondary context.
- Adding other countries' data (the owner decided not to add Moldova data).

## First commit: publish the output schema
The **first commit** on the branch publishes the output table schema (file
names and columns, with the type and meaning of each column and the status
values), in this task file or in a METHODOLOGY draft. T-035 builds on it and
may start from that schema in parallel.

## Output schema (published 2026-11-30, for T-035)
Command: `uv run sondaje campaign-accuracy [--data-dir data] [--output build/campaign_accuracy]`.
Five CSV files in `build/campaign_accuracy/` (UTF-8, `\n` line ends, empty cell =
no value; booleans `True`/`False`; empty boolean = not evaluated). Method:
METHODOLOGY M-3.5. Deviations, standard errors, bands and intervals are in
**percentage points (pp)**; `s` and `r` are shares in [0, 1] as in M-1/M-2.
Any later change to this schema is logged below with its date.

**Status values.** Per poll row: `ok` (enters the house summary), `excluded`
(left out of the summary by a rule: `not_headline`, `outside_campaign_window`,
`different_ballot`), `insufficient_data` (`published_on_or_after_election_day`,
`no_fieldwork_end`, `no_results`, `no_vote_options`, `entity_not_named`,
`no_sample_size`, `result_share_0_or_1`). Per summary unit: `ok` or `insufficient_data`. Verdicts:
`constant_above`, `constant_below`, `close`, `unclear`, `insufficient_data`.
Common miss: `all_above`, `all_below`, `close`, `mixed`, `unclear`,
`insufficient_data`. `reason` and `notice` are `;`-separated codes (listed in
M-3.5). A row that is not `ok` has its estimate columns empty, never 0.

### 1. `poll_deviations.csv`: one row per (poll, entity)
Every poll recorded for an election (all of `data/polls`, any status) × every
entity compared in that election (the named entities that at least one
**eligible** poll of the election compares, plus any other entity the poll
itself names, plus the poll's own `_others` row; a poll with no entity at all,
for example without a result for its target scope, keeps one row with an
empty `entity_id`). Sorted by
`election_id`, `pollster_id`, `fieldwork_end`, `poll_id`, `entity_id`.

| column | type | meaning |
|---|---|---|
| `election_id` | str | election (each presidential round is one) |
| `pollster_id` | str | house |
| `poll_id` | str | poll, key to `data/polls/<house>/polls.csv` (provenance there) |
| `unit_id` | str | `pollster_id:election_id` (M-1.6) |
| `entity_id` | str | party/alliance/candidate; `_others` is the "others" bucket (M-1.2) |
| `is_others` | bool | `entity_id == _others` |
| `fieldwork_end` | date | empty when not published (M-1.3 OI-4) |
| `published_date` | date | first publication |
| `days_before` | int | election day − `fieldwork_end` |
| `target_scope` | str | result the poll is compared with: `domestic` or `total` (M-1.4) |
| `regime` | str | ballot regime (M-3.1): `final_ballot` or `with:<entities>` |
| `final_poll` | bool | the house's final poll (M-1.3) |
| `s` | float | normalized poll share (M-1.1); empty when the poll does not name the entity |
| `r` | float | official result share on the poll's `target_scope` |
| `e` | float (pp) | signed deviation `100·(s − r)` (M-2.1); positive = poll above the result. Empty for non-eligible polls and unnamed entities |
| `n` | float | effective sample size (M-1.1 OI-5) |
| `n_method` | str | how `n` was obtained (M-1.1 OI-5) |
| `se` | float (pp) | sampling error of the poll share around the result (M-4.1) |
| `z` | float | `e / se` |
| `weight` | float | recency weight `2^(−days_before / half_life_days)` (M-3.5) |
| `status` | str | `ok`, `excluded`, `insufficient_data` |
| `reason` | str | why the row is not `ok` |
| `side` | str | `above`, `below` or `close` (abs(`e`) ≤ `band`, edges included): the side of the result the poll fell on (M-3.5, added by T-036). Empty when the row is not `ok`, for "others", when `e` is empty, or when there is no band |
| `band` | float (pp) | the "close" band used for `side`: `house_summary.band` of the unit, else `common_miss.band` of the election and entity (added by T-036); empty when `side` is empty |
| `band_source` | str | `unit` or `common_miss` (added by T-036); empty when `band` is empty |

- 2026-12-01 (T-036): three columns added at the end of `poll_deviations.csv`:
  `side`, `band`, `band_source` (rows above). No other column changed.

### 2. `house_summary.csv`: one row per (election, house, entity)
Every house with at least one poll in the election × every named entity that
an eligible poll of the election compares, plus `_others`.

| column | type | meaning |
|---|---|---|
| `election_id`, `pollster_id`, `unit_id`, `entity_id`, `is_others` | | as above |
| `target_scopes` | str | `;`-joined target scopes of the polls used |
| `n_polls` | int | the house's polls of the election (any status) |
| `n_used` | int | polls with `status = ok` for this entity |
| `n_above`, `n_below` | int | used polls with `e > 0`, `e < 0` |
| `first_days_before`, `last_days_before` | int | range of the used polls |
| `final_poll_id` | str | the house's final poll (M-1.3), if any |
| `final_days_before` | int | its `days_before` |
| `final_e`, `final_se` | float (pp) | its deviation and sampling error (shown whenever the final poll is used for this entity, even if the unit is `insufficient_data`) |
| `n_eff` | float | effective number of polls `(Σw)²/Σw²` |
| `mean_e` | float (pp) | unweighted mean deviation |
| `mean_w` | float (pp) | recency-weighted mean deviation `Σwe/Σw` |
| `se_sampling` | float (pp) | its sampling error from each poll's `se` |
| `se_spread` | float (pp) | its error from the spread of the deviations (`n_used ≥ 2`) |
| `se` | float (pp) | `max(se_sampling, se_spread)` |
| `ci90_low`, `ci90_high` | float (pp) | `mean_w ∓ 1.645·se` |
| `share_above_w`, `share_below_w` | float | weighted share of used polls with `e > 0`, `e < 0` |
| `n_earlier` | int | used polls before the final poll |
| `trend_before`, `trend_before_se` | float (pp) | weighted mean deviation of those earlier polls, and its sampling error |
| `jump`, `jump_se` | float (pp) | `final_e − trend_before`, and its sampling error |
| `r_mean` | float | mean result share over the used polls |
| `band` | float (pp) | half-width of the "close" band (M-3.5) |
| `status` | str | `ok` or `insufficient_data` |
| `reason`, `notice` | str | codes |

### 3. `common_miss.csv`: one row per (election, named entity)
"Others" is left out (its content differs between houses).

| column | type | meaning |
|---|---|---|
| `election_id`, `entity_id` | str | |
| `n_houses_final` | int | houses with a final poll in the election |
| `n_houses` | int | of these, final polls that name the entity |
| `houses` | str | `;`-joined houses used |
| `n_above`, `n_below` | int | houses whose `final_e > 0`, `< 0` |
| `mean_final_e` | float (pp) | the common miss: mean over houses of `final_e`, one weight per house |
| `se` | float (pp) | its sampling error |
| `ci90_low`, `ci90_high` | float (pp) | 90% interval |
| `min_final_e`, `max_final_e` | float (pp) | range over houses |
| `r_mean` | float | mean result share over the houses' final polls |
| `band` | float (pp) | "close" band |
| `common_verdict` | str | `all_above`, `all_below`, `close`, `mixed`, `unclear`, `insufficient_data` |
| `shared_miss` | bool | `common_verdict` is `all_above` or `all_below`; empty when `insufficient_data` |
| `status` | str | `ok` or `insufficient_data` |
| `reason`, `notice` | str | codes |

### 4. `verdicts.csv`: one row per (election, house, named entity)
The rows of `house_summary.csv` without `_others`.

| column | type | meaning |
|---|---|---|
| `election_id`, `pollster_id`, `unit_id`, `entity_id` | str | |
| `verdict` | str | `constant_above`, `constant_below`, `close`, `unclear`, `insufficient_data` |
| `reason` | str | the conditions that decided the verdict (codes, M-3.5) |
| `notice` | str | e.g. `few_polls`, `two_candidate_mirror`, `n_method_sample_size`, `mixed_target_scopes` |
| `n_used` | int | polls the verdict rests on |
| `mean_w`, `ci90_low`, `ci90_high`, `band` | float (pp) | from the summary |
| `share_above_w`, `share_below_w` | float | from the summary |
| `final_e` | float (pp) | from the summary |
| `common_verdict` | str | the election-entity common miss (context, ADR-0016) |

### 5. `settings.csv`
`parameter`, `value`, `section`, `note`: every parameter and choice of the run.

## Decisions the task must make and log
The owner has decided the principles (ADR-0016); these choices are left to the
task. Document options and reasons in the Log; **none is tuned to the data**,
and each goes in `settings.csv` and the tunable-parameters table:
1. **The weighting scheme:** how the last weeks weigh more, for example an
   exponential weight with a half-life in days. Relation to the M-1.3 weight
   (`tau`) and to the campaign window (`campaign_days`).
2. **The consistency threshold:** how large a share of polls on the same
   side, and how the final poll's side enters, for `constant_*`.
3. **The "close" threshold relative to sampling error:** when a weighted mean
   deviation counts as "aproape de rezultat" (for example its interval lies
   inside a band of a stated width), and when it is `unclear` (the interval
   includes the band edge, or the polls disagree).
4. **The minimum number of polls** for a verdict (below it,
   `insufficient_data`), and how a unit with exactly the minimum is marked.
5. **The jump:** how the house's "own earlier trend" is defined (for example
   the weighted mean of its polls before the final window) and what is shown
   when there are no earlier polls.
6. **The common miss:** which houses and polls enter, whether "others"
   (M-1.2) is included, how a mixed picture (houses on both sides) is
   reported.
7. **Entities:** whether the "others" bucket and the mirror-image candidates of
   a two-candidate round (M-2.8) get a verdict (default: no verdict for
   "others"; show its deviation only).

## Insufficient data
Never invent or impute. A unit below the minimum, a poll without
`fieldwork_end` (M-1.3 OI-4), a poll published on or after election day
(M-1.7), an entity a poll does not name, and a unit without a sampling error
(no `n`) are kept as rows with `status = insufficient_data` and a `reason`;
the estimate columns stay empty, never zero. "Not evaluated" is not "close".

## Acceptance criteria
- [x] The first commit publishes the output schema (file names, columns,
      status values) for T-035.
- [x] `uv run sondaje <subcommand>` writes the tables of *Scope* to the new
      `build/` folder from the real data, with every campaign poll present and
      explicit `insufficient_data` rows.
- [x] No invented values: each number traces to a prepared poll and the
      official result; the deviation uses the comparison basis of M-1.4.
- [x] Tests: the deviation of a synthetic poll by hand; the weighted mean and
      its uncertainty by hand; a consistent house gets `constant_above` or
      `constant_below`; a house on both sides, or whose final poll flips the
      side, is not `constant_*`; a house inside the "close" band is `close`;
      too few polls gives `insufficient_data`; the common miss when all houses
      overstate a party; a post-vote poll (M-1.7) never enters; the thresholds
      are read from the configuration object, not hard-coded.
- [x] Spot-checkable by hand: one house, one election and one party can be
      recomputed from the per-poll table with a calculator, and the Log shows
      one worked example.
- [x] Neutral wording in every column, status and message (ADR-0003): no word
      that implies intent.
- [x] METHODOLOGY has the new section citing ADR-0016, with the parameters in
      the tunable table; docstrings cite it.
- [x] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **Sensitivity of M-3.5** (T-025 style): half-life 14 and 56 days,
  `consistency_min` 2/3 and 1, `--regimes all`, `result_scope = domestic`;
  report how many verdicts change. The CLI already has `--half-life-days` and
  `--regimes`. → T-036
- **First-analysis report:** add an M-3.5 section to
  `docs/reports/first-analysis.md` (`sondaje report`), leading with the
  result-anchored verdicts and the common miss (ADR-0016).
- **T-043 / T-040 inputs:** the trust score's accuracy component and the
  M-4.4 bias term can start from `house_summary.csv` (`mean_w`, `se`).
- **AtlasIntel target scopes** in `pres-2025-r1`: some polls are compared with
  the domestic result and some with the total (notice `mixed_target_scopes`);
  check against the publications that `target_scope` is right for each poll. → T-036
- **Romanian copy** of the verdicts, reasons and notices for T-035 (locale
  file), from ADR-0016 point 3.

## Log
- 2026-11-30 (coordinator): task created from the owner's decisions on the
  result-first framing ([ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)).
  The owner decided the principles (the result is the primary reference; all
  polls shown; the verdict weights the last weeks more and rewards a
  consistent direction; the verdict wording); the weighting scheme and the
  thresholds are for this task to decide and log.
- 2026-11-30 (agent:opus T-034): task picked up; branch
  `task/T-034-result-anchored-accuracy`, worktree `..\sondaje-wt\T-034`.
- 2026-11-30 (agent:opus T-034): output schema published (section *Output
  schema* above) and METHODOLOGY M-3.5 drafted with the formulas, thresholds
  and parameter rows. The decisions are logged in the next entry.
- 2026-11-30 (agent:opus T-034): **decisions** (none tuned to the data; each
  fixed before looking at any verdict, all in `settings.csv` and the
  tunable-parameters table).
  - **D-1 Weighting: exponential, half-life 28 days.** `w = 2^(−d/28)`.
    *Options:* the M-1.3 weight (`τ` = 7, half-life 4.9 days); a half-life of
    14, 28 or 56 days; equal weights; inverse-variance weights with a
    random-walk term for opinion change (`1/(SE² + λ·d)`). *Reason:* the
    deviation of a poll `d` days out is house bias + sampling noise + the
    change of opinion between the poll and the vote; the last term grows with
    `d`, so older polls must count less, but not vanish, or the campaign view
    collapses into the final poll (which M-2 already covers). `τ` = 7 does
    exactly that: a poll 26 days out would weigh 0.02. Tying the half-life to
    the M-1.3 accuracy window (`window_days` = 28) gives a rule that is easy
    to say ("un sondaj cu 4 săptămâni mai vechi contează pe jumătate"): a poll
    at the window edge weighs 0.5, at 8 weeks 0.25, at 120 days
    (`campaign_days`) 0.05. The random-walk weight is better in principle,
    but `λ` would have to be estimated from these same polls (tuning to the
    data). Weights do not use `n`: `n` is overstated for most polls
    (`n_method = sample_size`, M-4.5) and would favour the houses that report
    larger samples. 14 and 56 days are sensitivity values (follow-up).
  - **D-2 Consistency: weighted share ≥ 0.75 on one side, final poll on the
    same side, and the interval excludes 0.** *Options:* all polls on one
    side; a count ("3 of 4"); a weighted share; a sign test. *Reason:* "all
    polls" contradicts ADR-0016 ("one early deviation is not by itself an
    error"); an unweighted count gives an old poll the same say as the last
    one. The weighted share lets one early poll on the other side pass when it
    carries ≤ 25% of the weight. 0.75 ("three quarters") is a plain
    super-majority; the share is a *description* of direction, not a test.
    The statistical test is the interval condition (`ci90_low > 0` for
    `constant_above`): the weighted mean must differ from 0 beyond sampling
    error and spread. A sign test on 3 to 12 polls has almost no power (3 of 3
    on one side has two-sided p = 0.25). The final poll must miss on the same
    side (ADR-0016 point 2); a final poll that flips the side gives `unclear`.
  - **D-3 "Close": the 90% interval inside a band of one poll's margin of
    error.** `band = max(1 pp, 1.645·100·sqrt(r̄(1−r̄)·deff/1000))`.
    *Options:* a fixed band in pp (e.g. 2 pp); a relative band (e.g. 10% of
    `r`); the house's own margin of error; the margin of error of a reference
    poll. *Reason:* "close to the result" should mean "within what sampling
    alone makes one poll miss by". A fixed 2 pp is strict for a 30% party
    (one poll's 90% margin is ±2.9 pp) and lax for a 3% party (±0.9 pp). The
    house's own `n` would give houses with larger (often overstated) samples a
    narrower band, so they could not be compared; one reference poll keeps
    the band the same for every house. `n` = 1000 is the conventional
    reference poll (and roughly the size of the MVP houses' telephone/face to
    face samples); `deff` = 1.5 is M-4.1. The 1 pp floor covers the rounding
    of published toplines (most houses publish whole percentages, ±0.5 pp per
    poll), which no sampling formula includes. The *interval* (not the point
    estimate) must lie inside the band, so "close" is said only when the
    data show it; a wide interval gives `unclear`, never `close` ("not
    evaluated is not close"). `close` is checked before `constant_*`: a house
    consistently 0.5 pp above with a tight interval is close to the result.
    The interval uses `se = max(se_sampling, se_spread)` (as M-3.2):
    `se_spread` grows when the polls disagree, which the task asks to treat as
    `unclear`, and it absorbs the movement of opinion that `se_sampling`
    ignores.
  - **D-4 Minimum: 3 used polls and a used final poll.** *Reason:* with 2
    polls the direction rests on a single earlier poll and `se_spread` has
    1 degree of freedom; 3 is also the M-3.2 minimum (`min_polls`). The final
    poll (M-1.3, inside the 28-day window) is required because the verdict
    needs "a final poll that misses on the same side": a house whose last
    poll is 2 months out is not judged against the result. A unit with exactly
    3 polls gets a verdict with the notice `few_polls`.
  - **D-5 Jump: final poll minus the weighted mean of the house's earlier
    used polls** (same weights, so the reference point does not matter:
    exponential weights keep their ratios when shifted to the final poll's
    date). *Options:* earlier polls before the final window only; the
    previous poll only; the market (M-3.1). *Reason:* all earlier polls with
    recency weights give the house's own level just before its final poll;
    "before the window only" mixes in a month of opinion change; the previous
    poll alone is noisy; the market is the other houses (secondary context).
    No earlier poll: `jump` empty with notice `no_earlier_polls`. The jump is
    descriptive and does not enter the verdict (a late change of opinion can
    produce it).
  - **D-6 Common miss: final polls, one weight per house, at least 3 houses,
    "others" left out.** *Options:* the mean of the house campaign means; the
    mean of the final polls; weighted by recency or equal. *Reason:* the house
    means exist only for evaluated units (≥ 3 polls), which would leave the
    common miss empty for most elections (round 2: every house has 1 or 2
    polls), while most houses have a final poll; "were they all wrong
    together" is a question about the end of the campaign (as M-2.5). Equal
    weights per house (M-1.6, M-3.1) so that the common miss is "the average
    house", easy to say. 3 houses: with 2, "both on the same side" happens
    half the time with no shared miss and M-2.8 already treats two-house
    comparisons as mirror images. A mixed picture (houses on both sides) is
    `mixed`, with `n_above` and `n_below`. Its uncertainty is sampling only:
    the houses are the set described, not a sample. "Others" is left out: it
    holds different parties for different houses (M-2.8).
  - **D-7 Entities: no verdict for "others"; both candidates of a
    two-candidate round get one.** "Others" keeps its rows (deviations,
    summary) but is not in `verdicts.csv` or `common_miss.csv`. In a
    two-candidate round, `e_A = −e_B`; both verdicts say the same thing in
    two words, which the UI may need ("a pus constant X mai sus" / "Y mai
    jos"); notice `two_candidate_mirror`.
  - **D-8 Ballot regimes: only `final_ballot` polls enter the summary.** A
    poll that included a candidate later excluded (e.g. Călin Georgescu in
    `pres-2025-r1`) is renormalized by M-1.5 as if his voters split in
    proportion; the result cannot check that, and his voters did not split
    so. Such polls stay in `poll_deviations.csv` with `e` and status
    `excluded` (`different_ballot`). Sensitivity option `all`.
  - **D-9 Polls without `n`** stay in the per-poll table with `e` (a fact)
    but are `insufficient_data` (`no_sample_size`) and do not enter the
    summary, so every summary number has an uncertainty. **Insufficient
    units** keep their counts and the final poll's `final_e`/`final_se` (a
    per-poll fact); every estimate (means, intervals, shares, jump) is empty.
- 2026-11-30 (agent:opus T-034): **schema clarifications** (no column
  changed): the entities of an election are those an **eligible** poll
  compares (scenario-only candidates would otherwise add empty units); the
  per-poll reason `result_share_0_or_1` (as M-4.5) and the notice
  `mixed_target_scopes` were added to the code lists; `settings.csv` names
  the M-3.5 parameters `accuracy_min_polls` and `accuracy_regimes` (config
  fields `min_polls` and `regimes` of `CampaignAccuracyConfig`). The schema
  was published in the second commit (`faea240`), right after the lock commit
  that AGENTS.md §4 requires first.
- 2026-11-30 (agent:opus T-034): **real-data run** (`uv run sondaje
  campaign-accuracy`): 45 polls, 310 poll-entity rows (175 `ok`, 84
  `excluded`, 51 `insufficient_data`); 72 verdict rows: 9 `constant_above`,
  6 `constant_below`, 1 `close`, 1 `unclear`, 55 `insufficient_data`.
  Verdicts exist only for CURS in `parl-2024-cd` and AtlasIntel and Sociopol
  in `pres-2025-r1` (≥ 3 final-ballot polls and a final poll); every unit of
  `pres-2025-r2` has 1 or 2 polls. Common miss: `pres-2025-r1` all 3 houses'
  final polls below the result on George Simion (−9.1 pp, 90% [−10.6, −7.6])
  and above on Elena Lasconi (+3.9); `pres-2025-r2` all 4 above on George
  Simion (+7.3, [+5.9, +8.6]) and below on Nicușor Dan; `parl-2024-cd` all
  3 above on USR (+2.9) and below on UDMR (−1.6) and S.O.S. (−1.1).
- 2026-11-30 (agent:opus T-034): **worked example** (spot check),
  `house_summary.csv` row curs / `parl-2024-cd` / psd, from the 5 rows of
  `poll_deviations.csv` (all `ok`, domestic result `r` = 0.235882):

  | poll (days before) | `s` | `e` (pp) | `w = 2^(−d/28)` | `w·e` |
  |---|---|---|---|---|
  | 101 | 0.3864 | 15.048 | 0.0821 | 1.2349 |
  | 96 | 0.3300 | 9.412 | 0.0929 | 0.8741 |
  | 69 | 0.3100 | 7.412 | 0.1812 | 1.3431 |
  | 46 | 0.3100 | 7.412 | 0.3202 | 2.3734 |
  | 26 (final) | 0.3200 | 8.412 | 0.5254 | 4.4195 |

  `Σw` = 1.2018, `Σwe` = 10.245, `mean_w` = 8.525 pp (unweighted 9.54).
  `SE` (M-4.1, `n` = 1067, `deff` 1.5) = 100·√(0.2359·0.7641/1067·1.5) =
  1.592 pp (1.639 for the poll with `n` = 1006); `se_sampling` =
  √(Σw²SE²)/Σw = 0.872 > `se_spread` 0.634, so `se` = 0.872 and the 90%
  interval is [7.09, 9.96]. Band = 1.645·100·√(0.2359·0.7641·1.5/1000) =
  2.70 pp. The interval is outside the band; `ci90_low` > 0, `final_e` =
  +8.41 > 0, `share_above_w` = 1 ≥ 0.75 → `constant_above`. Jump:
  `trend_before` (first four polls) = 8.61, `jump` = 8.41 − 8.61 = −0.20 pp.

### Next steps
- [x] Publish the output schema (this file + METHODOLOGY M-3.5 draft).
- [x] Log the seven decisions (D-1 … D-9).
- [x] Implement `src/sondaje/metrics/accuracy_campaign.py` + CLI
      (`campaign-accuracy`, one line in `cli.py`), config dataclass
      `CampaignAccuracyConfig` in the module.
- [x] Tests `tests/test_metrics_accuracy_campaign.py` (synthetic + real data).
- [x] Full checks; worked example in the Log; final METHODOLOGY text; Outcome;
      status review; rebase on main.
- Nothing left for this task; remaining ideas are under *Follow-ups*.
- 2026-11-30 (coordinator): **owner accepted the four recommended defaults**
  (28-day half-life; polls that included Georgescu stay out of the verdicts;
  the "close" band = 90% margin of a 1,000-person poll, at least 1 pp; the
  common miss from final polls with at least 3 houses) and approved PR #40.

## Outcome
**Done (status `review`).** The result-anchored campaign view of ADR-0016:
`uv run sondaje campaign-accuracy` writes `poll_deviations.csv`,
`house_summary.csv`, `common_miss.csv`, `verdicts.csv` and `settings.csv` to
`build/campaign_accuracy/` (schema above; method METHODOLOGY M-3.5).

- **Code:** `src/sondaje/metrics/accuracy_campaign.py` (config
  `CampaignAccuracyConfig`, formulas `recency_weight`, `close_band`,
  `weighted_mean`, `verdict`, `common_verdict`, tables `poll_deviations`,
  `house_summaries`, `common_miss`, `verdicts`, `analyze`, CLI); one
  registration line in `src/sondaje/cli.py`. Reuses `prepare` (M-1),
  `signed_error` (M-2.1), `sampling_se` (M-4.1) and `ballot_regimes` (M-3.1).
- **Docs:** METHODOLOGY M-3.5 (new section, citing ADR-0016) and six rows of
  the tunable-parameters table; decisions D-1 … D-9 in the Log.
- **Tests:** `tests/test_metrics_accuracy_campaign.py`, 30 tests: every
  formula by hand, each verdict category, the common miss, post-vote / undated
  / no-`n` / different-ballot / unnamed-entity polls, thresholds from the
  config, neutral wording, the CLI, and real-data invariants (every poll
  present, `e` equal to the M-2.1 errors on the M-1.4 basis, empty estimates
  for `insufficient_data`, one unit recomputed from the per-poll table).
- **Key commits:** `faea240` (schema), `4df1309` (decisions), `3537e94`
  (module + CLI), `4a1edb3` (tests), `50443d9` (METHODOLOGY, real-data run).
- **Known limitations:** few polls per house, so 55 of 72 verdict rows are
  `insufficient_data` and round 2 has no house verdict; the common miss rests
  on 3–4 houses and on final polls only; most polls publish only the total
  sample size, so `n` is overstated and intervals are too narrow (notice
  `n_method_sample_size`); the thresholds are reasoned defaults, not
  validated (sensitivity is a follow-up).

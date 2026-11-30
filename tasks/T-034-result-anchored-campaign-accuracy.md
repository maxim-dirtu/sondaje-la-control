---
id: T-034
title: Result-anchored campaign accuracy
status: in-progress   # todo | in-progress | review | done | blocked | dropped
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
`no_sample_size`). Per summary unit: `ok` or `insufficient_data`. Verdicts:
`constant_above`, `constant_below`, `close`, `unclear`, `insufficient_data`.
Common miss: `all_above`, `all_below`, `close`, `mixed`, `unclear`,
`insufficient_data`. `reason` and `notice` are `;`-separated codes (listed in
M-3.5). A row that is not `ok` has its estimate columns empty, never 0.

### 1. `poll_deviations.csv`: one row per (poll, entity)
Every poll recorded for an election (all of `data/polls`, any status) × every
entity compared in that election (the named entities that at least one poll of
the election compares, plus the poll's own `_others` row). Sorted by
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

### 2. `house_summary.csv`: one row per (election, house, entity)
Every house with at least one poll in the election × every entity of the
election (as above) plus `_others`.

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
| `notice` | str | e.g. `few_polls`, `two_candidate_mirror`, `n_method_sample_size` |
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
- [ ] The first commit publishes the output schema (file names, columns,
      status values) for T-035.
- [ ] `uv run sondaje <subcommand>` writes the tables of *Scope* to the new
      `build/` folder from the real data, with every campaign poll present and
      explicit `insufficient_data` rows.
- [ ] No invented values: each number traces to a prepared poll and the
      official result; the deviation uses the comparison basis of M-1.4.
- [ ] Tests: the deviation of a synthetic poll by hand; the weighted mean and
      its uncertainty by hand; a consistent house gets `constant_above` or
      `constant_below`; a house on both sides, or whose final poll flips the
      side, is not `constant_*`; a house inside the "close" band is `close`;
      too few polls gives `insufficient_data`; the common miss when all houses
      overstate a party; a post-vote poll (M-1.7) never enters; the thresholds
      are read from the configuration object, not hard-coded.
- [ ] Spot-checkable by hand: one house, one election and one party can be
      recomputed from the per-poll table with a calculator, and the Log shows
      one worked example.
- [ ] Neutral wording in every column, status and message (ADR-0003): no word
      that implies intent.
- [ ] METHODOLOGY has the new section citing ADR-0016, with the parameters in
      the tunable table; docstrings cite it.
- [ ] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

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

### Next steps
- [x] Publish the output schema (this file + METHODOLOGY M-3.5 draft).
- [ ] Log the seven decisions (D-1 … D-7).
- [ ] Implement `src/sondaje/metrics/accuracy_campaign.py` + CLI
      (`campaign-accuracy`, one line in `cli.py`), config dataclass
      `CampaignAccuracyConfig` in the module.
- [ ] Tests (synthetic + real-data run).
- [ ] Final METHODOLOGY text, parameter rows; Outcome; status review.

## Outcome
Filled in when the task moves to `review`.

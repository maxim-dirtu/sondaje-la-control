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

### Next steps
- [ ] Publish the output schema (this file + METHODOLOGY M-3.5 draft).
- [ ] Log the seven decisions.
- [ ] Implement `src/sondaje/metrics/accuracy_campaign.py` + CLI.
- [ ] Tests (synthetic + real-data run).
- [ ] Final METHODOLOGY text, parameter rows; Outcome; status review.

## Outcome
Filled in when the task moves to `review`.

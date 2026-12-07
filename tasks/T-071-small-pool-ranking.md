---
id: T-071
title: "Percentile ranking in a small pool of houses: options, sensitivity, draft ADR"
status: todo            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-070]
owner: null
branch: null
methodology: [M-5.1, M-5.2, M-5.5]
created: 2026-12-07
updated: 2026-12-07
---

## Goal
Decide how the trust-score components should rank houses when only three are
graded, so that a difference smaller than the uncertainty of the measurement
cannot move a house by a whole grade. The task delivers a draft ADR with
options, each run as a sensitivity variant on the current build, and a
recommended default. **No default grade changes in this task**; the owner
decides on the ADR, and a later step switches the default.

## Context
- **Owner decision (2026-12-07, PR #67):** the right-of-reply notices do not
  go out on the T-070 build. They wait while the bias component is revisited,
  and the owner chose one question only: the percentile ranking in a pool of
  three houses. The single-party maximum of M-5.1b and the "others" bucket
  stay as T-070 Follow-ups, out of this task.
- **What T-070 showed** (`build/trust/components.csv`, T-070 Log):
  - CURS went F → D and Sociopol D → F. Their M-5.1b bias is set by ADU in
    `ep-2024`: 4.17 pp for CURS against 4.38 pp for Sociopol. That 0.21 pp
    gap gives percentiles 50 and 0, a 15-point swing in the weighted score
    (M-5.1b weighs 30%).
  - M-5.1a moves the same way: CURS 0.35 pp (percentile 0) against Sociopol
    −0.16 pp (percentile 50).
  - Each estimate has an interval (the M-4.4 posterior for `m̄`); the gaps
    are well inside it.
- **The rule today** (METHODOLOGY M-5.5): mid-rank percentile among the houses
  with `N ≥ 3` whose component has a value, `100 · (#worse + ½·#tied) /
  (H − 1)`, ties within 1e-9. With `H = 3`, every component can only score
  0, 50 or 100.
- **Decided against before:** T-043 rejected "a tie band for percentiles"
  (PLAN, Phase 4 follow-ups). The backfill is new evidence; this task may
  revisit that choice, and the ADR must say why.
- **Constraints:**
  - No change to the M-5.1 weights, the grade thresholds, `N0` or the
    shrinkage (M-5.2), or `graded_elections`.
  - Grades stay provisional (ADR-0010; `weights_validated = False`, approved
    by the owner on PR #67).
  - Every variant is computed from `build/` tables that already exist; no new
    data.
- Read first: METHODOLOGY M-4.4 and M-5; the T-043, T-045 and T-070 Logs and
  Outcomes; ADR-0010, ADR-0018, ADR-0020; the trust sensitivity variants
  (`build/trust/sensitivity.csv`, the report section 12).

## Scope
**In:**
- **Options**, each implemented as a non-default sensitivity variant of
  `sondaje trust` (like B1, P1, W1 and G1), at least:
  1. **Today's percentile** (the default, for reference).
  2. **Uncertainty-aware ties:** houses whose component values are not
     separable given their uncertainty share the mid-rank (for example
     overlapping 90% intervals, or a posterior probability of being worse
     below a threshold). State which uncertainty each component has (M-5.1a
     and M-5.1e may have none) and what happens there.
  3. **Probabilistic rank:** the expected percentile over the M-4.4 posterior
     draws (for M-5.1b), rather than the rank of the point estimates.
  4. **Absolute scale:** a fixed mapping from the component's value to 0–100
     (for example in percentage points), independent of the other houses,
     with the anchors justified.
  The task may add or drop an option with a reason in the Log.
- **A comparison table** in the Log and in the report: every house's grade,
  score and certainty under each option, on the current build (four
  elections graded) and on the MVP-only build (three), so that the owner sees
  which options are stable when a fourth election is added.
- **`docs/decisions/draft-small-pool-ranking.md`:** the problem, the options,
  their consequences (grades, stability, explainability on the card, what
  changes when more houses or elections are added), and a recommended
  default.
- METHODOLOGY (shared file, **allowed for this task**): the new variants in
  M-5.5 and the tunable-parameters table, marked as sensitivity only. The
  default rule is not changed.
- Tests: each variant on a hand-made three-house case where two houses differ
  by less than their uncertainty; the default outputs stay byte-identical.

**Out:**
- Switching the default (a later step, after the owner approves the ADR).
- The single-party maximum of M-5.1b and the "others" bucket (T-070
  Follow-ups).
- Site copy, previews and the right-of-reply letters. If the recommended
  option changes how a grade is explained on the card, list the copy change
  as a Follow-up.

## Decisions the task must make and log
1. **Which uncertainty each component uses** for ties or probabilistic ranks.
2. **The recommended option,** and what it does to every house's grade on the
   current build.
3. **Whether the recommended option is explainable in one sentence** on the
   pollster card, and the draft sentence (English; the Romanian copy is
   later).

## Acceptance criteria
- [ ] Each option runs as a sensitivity variant; the default outputs and the
      committed report's default sections are unchanged, apart from the new
      sensitivity rows (the report regenerates byte-for-byte from a clean
      `build/`).
- [ ] The comparison table (current and MVP-only builds) is in the Log and
      the report.
- [ ] The draft ADR exists with options, consequences and a recommended
      default.
- [ ] Tests cover the three-house case for every variant.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-07 (coordinator): task created on the owner's decision on PR #67
  (notices wait; scope: the percentile ranking in a small pool only). Model:
  Opus (methodology and statistics).

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

---
id: T-070
title: "Backfill, part 2: bring EP 2024 and Presidential 2024 R1 into the analysis (ADR-0020)"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 6
depends_on: [T-066, T-067, T-068, T-069]
owner: agent (claude-opus)
branch: task/T-070-backfill-into-analysis
methodology: [M-1, M-5.1, M-5.2, M-5.5]
created: 2026-12-02
updated: 2026-12-07
---

## Goal
`ep-2024` and `pres-2024-r1` enter the analysis, the annulled round is
treated as [ADR-0020](../docs/decisions/0020-annulled-election-in-analysis.md)
decides (Option D), and every output, test and the committed report are
updated. The right-of-reply notices go out on the build that includes this
task (owner, 2026-12-02), so its grades are the ones the houses are notified
about.

## Context
- **ADR-0020, Option D (owner, 2026-12-02):**
  - the annulled round enters every descriptive metric (M-2, M-3, M-4 per
    election) and its election page, with a notice: annulled by the
    Constitutional Court (decision 32/2024), and the reference is the official
    count of the votes cast;
  - it does not count for grades: a second scope list
    `graded_elections ⊆ analysis_elections`; every M-5 input (`N`, the M-5.1a
    average, the M-4.4 fit feeding M-5.1b, the M-5.1d rates) uses
    `graded_elections`;
  - a `trust` sensitivity variant adds the round to `graded_elections`, and
    the report shows how each grade, score and certainty level moves;
  - `prep` carries `elections.status` to the exports and pages.
- **Expected effect:** only `ep-2024` adds to `N`, for CURS and Sociopol
  (their final polls ended 10 and 18 days before the vote). AtlasIntel's only
  EP poll ended 61 days out; Verifield has none. Check, do not assume.
- **The scope switch** is `MethodologyConfig.analysis_elections`
  (`src/sondaje/config.py`, default `MVP_ELECTIONS`; T-061). Every reader that
  honours it is listed in the T-061 Log.
- **Stale inventory rows** (T-061 Follow-ups): before T-061, the poll tasks
  recorded the 2024 presidential publications as `excluded` /
  `out_of_scope` with an empty `election_id` (atlasintel row 4, sociopol rows
  12–19, verifield rows 10–13). T-066 to T-069 added proper rows for the same
  URLs. Drop or re-point the stale rows here, since the report's coverage
  table changes in this task anyway; sociopol row 19 (the annulled round 2)
  stays `out_of_scope`.
- **Parallel site work:** this task changes numbers that Phase 5 pages show,
  and the election-page notice is public copy. Romanian strings go into the
  locale files under the T-051 guidelines if T-051 is merged (ADR-0003
  otherwise). If T-052 is not merged yet, the notice's slot spec goes into
  this task's Outcome for T-052. Rebase on `main` often.
- **Right of reply (T-053):** if T-053's snapshot comparison exists, run it and
  list the changes against the last notified snapshot (expected: none
  notified yet).

## Scope
**In:**
- `analysis_elections` gains `ep-2024` and `pres-2024-r1`; a new
  `graded_elections` (default: `analysis_elections` minus `pres-2024-r1`) and
  the M-5 inputs filtered on it.
- The `trust` sensitivity variant with the round graded, and its report
  section.
- `prep` carries `elections.status`; the notice on the election page and in
  the exports (locale keys and template slot, or the slot spec for T-052).
- The stale inventory rows above.
- METHODOLOGY (shared file, **allowed for this task**): M-5.2 and M-5.5 for
  `graded_elections`, and the tunable-parameters rows for
  `analysis_elections` and `graded_elections`. AGENTS.md §8 (shared file,
  **allowed**, one sentence): new elections stay out of every output until
  listed in `analysis_elections`.
- Tests that pin real-data outputs, and the committed report
  (`docs/reports/first-analysis.md`, regenerated with
  `pipeline --with-sensitivity` then `report --summary`).
- Entity colours for the new entities (R-33 warnings), from the parties'
  official identity where available (T-061 Follow-ups).

**Out:**
- New polls (T-066 to T-069), elections from 2014 to 2020, and any change to
  the M-5 weights or thresholds.
- Sending notices (the owner's, T-053).

## Decisions the task must make and log
1. **The name and place of `graded_elections`,** next to
   `analysis_elections`.
2. **How the notice reads** in the exports (a column, a caveat row, or both).
3. **Whether any grade change is large enough** to be flagged for the owner
   before the notices go out (list every change of grade, score and
   certainty against the MVP-only build).

## Acceptance criteria
- [ ] `pres-2024-r1` appears in every descriptive output and never in a M-5
      input; a test proves both.
- [ ] The sensitivity variant runs and the report shows it next to the
      default.
- [ ] A table in the Log compares every house's grade, score and certainty
      before and after (MVP-only build against this build).
- [ ] The stale inventory rows are resolved; `uv run sondaje validate
      --against main` passes.
- [ ] The committed report regenerates byte-for-byte from a clean `build/`.
- [ ] `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .`
      pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created after T-061 (owner approval,
  2026-12-02). Owner decisions: ADR-0020 Option D for the annulled round; the
  backfill keeps the 120-day collection window; **the right-of-reply notices
  and the launch wait for this task** (decision point after T-061). Model:
  Opus (grade eligibility, sensitivity statistics, public notice wording).
- 2026-12-07 (agent, claude-opus): picked up; worktree
  `E:\Projects\sondaje-wt\T-070`, branch `task/T-070-backfill-into-analysis`
  from `origin/main` 91137fc (T-052, T-066 to T-069 merged). **Plan:**
  1. MVP-only baseline: `pipeline --with-sensitivity --site` at 91137fc into
     `build/mvp-baseline/` (kept, git-ignored) for the before/after table.
  2. Config: `graded_elections` next to `analysis_elections`
     (`MethodologyConfig`, helper `in_graded`), `ep-2024` and
     `pres-2024-r1` added to the analysis scope; test fixtures and
     `real_scope()` follow.
  3. Grades on `graded_elections`: `bayes` also fits the graded elections only
     (`build/bayes/graded/`); `trust` filters every M-5 input on
     `graded_elections` (final polls, `ra`, flags, polls, registry, verdicts)
     and reads the graded fit; the report's trust section does the same.
  4. Sensitivity variant `G1` (the annulled round graded: the inputs on
     `analysis_elections`, the fit on every analysis election), with `N` and
     certainty in `sensitivity.csv`; report section 12 shows it.
  5. `prep` carries `election_status` (polls and rows); the notice in the
     exports and on the election page (locale keys, template slot).
  6. Stale inventory rows (atlasintel 4, sociopol 12-18 dropped or
     re-pointed; sociopol 19 stays `out_of_scope`; verifield 10-13).
  7. Entity colours (R-33) from official identities where sourced.
  8. Tests (descriptive in, M-5 out; variant), real-data pins, committed
     report regenerated; METHODOLOGY (M-5.2, M-5.5, tunable parameters) and
     AGENTS.md §8.
  9. Before/after table, `reply-check`, wording-scan, site-check (both
     modes), all checks; Outcome.

## Next steps
- Steps 1-6 coded (not yet tested): config, graded fit, trust scope and G1,
  `provisional` rule (weights not validated), prep `election_status`, site
  notice and names, stale rows dropped. Next: run the test suite and fix
  the pinned outputs; report section 12 text; METHODOLOGY/AGENTS docs;
  before/after table in the Log.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

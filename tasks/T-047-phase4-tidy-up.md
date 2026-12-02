---
id: T-047
title: Phase 4 tidy-up: output defaults, a reproducible report, a faster test suite
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-046]
owner: agent (claude-sonnet)
branch: task/T-047-phase4-tidy-up
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
Every metric command writes its tables to `build/` by default. One documented
command sequence regenerates the committed report from a clean checkout. The
test suite runs in clearly less time, with the same coverage.

## Context
Collected from the Follow-ups of [T-044](T-044-pipeline-runner.md) and
[T-046](T-046-phase4-report-and-behaviour-flags.md). The coordinator decided
on 2026-12-02 which follow-ups to keep.
- **Output defaults.** `prep`, `errors`, `relative`, `market` and
  `significance` write nothing unless `--output` is given. The other metric
  commands default to `build/<subdir>`. `sondaje pipeline` passes `--output`
  explicitly, so the gap only bites when someone runs one command by hand
  (AGENTS.md §8 warns about it on the `trust` row).
- **Report reproducibility.** `sondaje report` reads the prior-sensitivity
  table (`build/bayes/prior_sensitivity_summary.csv`, written by
  `bayes --sensitivity`, about 85 s) only when it exists and its baseline
  matches the current run. Without it, §9 of the report says so. From a fresh
  clone, `pipeline` followed by `report --summary` therefore regenerates a
  report that differs from the committed one. `campaign-sensitivity` has the
  same issue for §8 if `report` does not regenerate it itself (check).
- **Test cost.** `uv run pytest` took about 9.5 min on the coordinator's machine
  after T-046 (about 4 min before), and CI on Ubuntu about 4 min.
  `tests/test_report.py` alone takes about 4 min: the real-data fixture runs
  the pipeline commands and the full report once, and the synthetic Phase 4
  run happens about three times (once in the fixture, twice more in the CLI
  test). `tests/test_site.py` builds the site on the real data in a session
  fixture.
- **Not kept** (coordinator, 2026-12-02):
  - a `detail` column in `trust/explanations.csv`: the site already reads
    these values from the registry;
  - `--steps` / `--skip` on the pipeline: a full run takes 35–65 s;
  - a CI job that runs the pipeline: the site tests already run it on the
    real data.
- Read first: AGENTS.md §8, `src/sondaje/pipeline.py`, the `register()`
  functions of the five commands, `src/sondaje/report.py` and
  `report_phase4.py` (how §8 and §9 find their tables), `tests/conftest.py`,
  `tests/test_report.py`, `tests/test_site.py`.

## Scope
**In:**
- **Output defaults.** `--output` defaults to `build/<subdir>` in `prep`,
  `errors`, `relative`, `market` (`build/m3`) and `significance`. Take the
  subdirectory from the `PIPELINE` step, so the names are not written twice.
  Any "print only" behaviour stays available if the code has it (for example
  through `--output -` or a `--no-output` flag); decide and log.
- **Reproducible report.** Add `sondaje pipeline --with-sensitivity`, which
  also runs `bayes --sensitivity` and `campaign-sensitivity` into their
  default directories, in the right place in the order. Document the sequence
  that regenerates the committed report in AGENTS.md §8, for example
  `uv run sondaje pipeline --with-sensitivity; uv run sondaje report --summary docs/reports/first-analysis.md`.
  Check it from a clean `build/`: the committed report must come out
  byte-identical, with `git diff --exit-code` empty.
- **Faster tests.**
  - Measure with `uv run pytest --durations=25` before and after.
  - Remove the duplicated heavy runs (session-scoped fixtures shared across
    test modules, and the CLI test run with `phase4=False` or on the fixture's
    output).
  - Target: at least 40% less wall time for the whole suite on the same
    machine, with no test deleted that checks behaviour. Moving a check from
    one test to another is fine.
  - `pytest-xdist` or a `slow` marker are allowed only if `uv run pytest`
    with no options still runs every test. Log the choice.
- `AGENTS.md` §8: the rows of the five commands, the `pipeline` row
  (`--with-sensitivity`) and the `report` row. This shared file is **allowed
  for this task**, with no other change.
- `tests/`: the defaults (each command writes to its directory with no
  `--output`), and `--with-sensitivity` (steps added in the right place,
  tested with fake steps as in `tests/test_pipeline.py`).

**Out:**
- Any change to a metric, a table schema, or the report's content. The
  regenerated report must be byte-identical.
- The site, the locale files, and the ux docs (Phase 5 tasks edit them).
- `data/` (T-061 works there in parallel).

## Decisions the task must make and log
1. **Print-only mode** of the five commands: kept (and how) or dropped.
2. **Whether `report` regenerates the campaign-sensitivity tables itself**,
   or reads them like the prior-sensitivity table. Keep one rule for both.
3. **How the test time was cut**, with the before and after durations.
4. **A CI drift check for the committed report** (CI regenerates it and fails
   on a difference): worth it only if it adds under 2 min to CI. Measure it
   and propose; do not add it without the coordinator's agreement.

## Acceptance criteria
- [ ] `uv run sondaje errors` with no options writes `build/errors/`, and
      likewise for `prep`, `relative`, `market` and `significance` (tested).
- [ ] From an empty `build/`,
      `uv run sondaje pipeline --with-sensitivity` and then
      `uv run sondaje report --summary docs/reports/first-analysis.md` leave
      `git diff --exit-code docs/reports/` empty (logged).
- [ ] The full suite takes at least 40% less time on the same machine, with
      the durations before and after in the Log. No behaviour check is lost.
- [ ] AGENTS.md §8 is updated as in Scope.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created from the Follow-ups of T-044 and T-046.
  It runs in the site slot before T-050 or between Phase 5 tasks; it must not
  touch the site or `data/`.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

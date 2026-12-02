---
id: T-047
title: Phase 4 tidy-up: output defaults, a reproducible report, a faster test suite
status: done            # todo | in-progress | review | done | blocked | dropped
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
- [x] `uv run sondaje errors` with no options writes `build/errors/`, and
      likewise for `prep`, `relative`, `market` and `significance` (tested).
- [x] From an empty `build/`,
      `uv run sondaje pipeline --with-sensitivity` and then
      `uv run sondaje report --summary docs/reports/first-analysis.md` leave
      `git diff --exit-code docs/reports/` empty (logged).
- [x] The full suite takes at least 40% less time on the same machine, with
      the durations before and after in the Log. No behaviour check is lost.
- [x] AGENTS.md §8 is updated as in Scope.
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- `report`, `campaign-accuracy`, `bayes`, `convergence`, `herding`, `trust` each repeat
  `--output` with their own default; the helper `add_output_argument` in
  `sondaje/pipeline.py` could serve them too (no behaviour change; not done here: the task
  names five commands).
- `report` in the pipeline recomputes the bias model and the convergence grid that the later
  `bayes` and `convergence` steps compute again (about 14 s of a 46 s run). Sharing the result
  would change the command structure; left as it is.
- `bayes --sensitivity` in `--with-sensitivity` and the plain `bayes` step fit the baseline
  twice (about 6 s). The plain step stays so that `pipeline` and `pipeline --with-sensitivity`
  share one step list.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created from the Follow-ups of T-044 and T-046.
  It runs in the site slot before T-050 or between Phase 5 tasks; it must not
  touch the site or `data/`.
- 2026-12-02 (agent): **Decision 1, print-only mode: kept as `--output -`.** The five commands
  still print their summary and write no file with `--output -` (a `Path("-")` would otherwise
  create a directory named `-`). `sondaje.pipeline.add_output_argument(parser, command)` adds
  the option; the default is `build/<subdir>` of the command's `PIPELINE` step
  (`default_output`), so the names are written once. The option's type maps `-` to `None`, so
  the handlers' `if args.output is not None` is unchanged. Effect to know: a run with
  non-default options (`errors --zero-floor`, `relative --weighting equal`,
  `significance --rounds combined`) now overwrites the default tables unless given another
  `--output`; AGENTS.md §8 says so.
- 2026-12-02 (agent): **Decision 2, section 8 and section 9.** `report` already recomputes the
  campaign-sensitivity grid in the same run (`run_campaign_grid` in `build_report`), about 3 s,
  and does not read `build/campaign_sensitivity/`; it reads only the prior-sensitivity summary
  because that one costs about 70 to 85 s. One rule: `report` recomputes what is cheap and reads
  what is expensive (checked against its own baseline). So `campaign-sensitivity` is not needed
  for the report; `--with-sensitivity` runs it anyway because the report's Files section points
  at `build/campaign_sensitivity/` and the owner asked for it in the Scope. `report` is
  unchanged (the committed text must stay byte-identical).
- 2026-12-02 (agent): `pipeline --with-sensitivity` inserts `bayes --sensitivity` and
  `campaign-sensitivity` **just before `report`** (`SENSITIVITY_STEPS`, `pipeline_steps()`),
  because the `report` step is where `build/bayes/prior_sensitivity_summary.csv` is read; the
  plain `bayes` step stays after it (it rewrites the same tables, 6 s). The progress line says
  `bayes --sensitivity` (`PipelineStep.title`). `NOT_IN_PIPELINE` lost `campaign-sensitivity`;
  the guard test counts `SENSITIVITY_STEPS` as covered. `sondaje site` still runs `PIPELINE`
  only.
- 2026-12-02 (agent): **Reproducibility, checked.** From an empty `build/`:
  `uv run sondaje pipeline --with-sensitivity` (13 steps, 110 s: `bayes --sensitivity` 66 s,
  `report` 27 s) and `uv run sondaje report --summary docs/reports/first-analysis.md` (30 s):
  `git diff --exit-code docs/reports/` printed nothing (exit 0), `git status` clean.
- 2026-12-02 (agent): **Decision 3, how the test time was cut.** Same machine (8 cores,
  Windows), run alone, `uv run pytest -q -p no:cacheprovider`:
  before (main at 1bc2cc3) 779 passed in 232.65 s (233.5 s wall; first run 249.27 s with
  another job running); after 792 passed in 132.69 s (134.5 s wall): **43% less**. The 13 new
  tests are the defaults and `--with-sensitivity`. Slowest before: `test_site` setup 48 s
  (pipeline), `test_report` real-data setup 44 s (a second pipeline subset and a second
  `build_report`), `test_cli_writes_the_tables_and_the_summary` 31 s (two full reports on the
  synthetic data), `test_trust` real-data setup 14 s (a third run of six commands),
  `test_phase4_on_data_without_trust_inputs_says_so` 11 s, `test_stats_bayes` 28 s in total.
  What changed:
  1. `tests/conftest.py::real_pipeline` (session): `sondaje pipeline` runs once on `data/`; the
     `Report` of its `report` step is captured (a wrapper around `build_report` during the run),
     so no test builds it again. `test_site` (`built`), `test_report` (`real_build`,
     `real_report`) and `test_trust` (`real_build`) read it; none writes to it.
  2. `tests/test_report.py`: one module-scoped synthetic report with Phase 4 (small grid); the
     phase 4 test and the CLI test share it. The CLI test hands that report to the command
     (checks the options reach `build_report`, the files, the summary equal to the report and
     to `build/report/first-analysis.md`, and that writing twice gives the same file). The
     real build through the CLI is the `report` step of `real_pipeline`.
  3. `tests/test_stats_bayes.py`: `COARSE` (32 cells instead of 64) for the tests of structure,
     status and determinism (status and `preliminary`, one-election rows, a unit without
     sigma, `n_units`, determinism, the "on" half of the `tau_eps` test); the tests that check
     estimates against known values keep the default settings. 28 s to about 13 s.
  No test was deleted. No `pytest-xdist` and no marker: plain `uv run pytest` runs everything,
  without a new dependency.
- 2026-12-02 (agent): **Decision 4, CI drift check: not added, proposal is no.** It needs
  `pipeline --with-sensitivity` (110 s here) plus `report --summary` (30 s): about 140 s on
  this machine, over the 2 min limit (CI was not measured; the Ubuntu suite took about 4 min
  after T-046, so a similar overhead is likely). The report's determinism is already checked by the owner's regeneration
  before a PR (AGENTS.md §8) and its parts by the tests. If wanted later, run it on a schedule,
  not on every push.
- 2026-12-02 (agent): output defaults tested in `tests/test_pipeline.py` (each of the five
  writes its directory with no `--output`, prints only with `--output -`, the option default
  equals `build/<subdir>` of the step); `--with-sensitivity` tested with fake steps.
- 2026-12-02 (coordinator), **owner decisions on the PR:** no CI drift check for the report
  (decision 4 confirmed); sensitivity options such as `errors --zero-floor` keep writing to
  the default `build/` directory unless `--output` is given (as in AGENTS.md §8); `--output -`
  stays print-only. Approved and merged.

Next steps: none; the task is in `review`. If something is asked back: rerun
`uv run pytest; uv run ruff check .; uv run ruff format --check .; uv run sondaje validate`.

## Outcome
**Delivered.** (1) `prep`, `errors`, `relative`, `market` and `significance` write
`build/<subdir>` by default (subdir from the `PIPELINE` step); `--output -` prints only.
(2) `sondaje pipeline --with-sensitivity` runs `bayes --sensitivity` and
`campaign-sensitivity` before `report`; from an empty `build/`, it followed by
`report --summary docs/reports/first-analysis.md` leaves `docs/reports/` byte-identical
(AGENTS.md §8 documents the sequence). (3) The suite runs 43% faster (232.7 s to 132.7 s on
the same machine), with one shared real-data pipeline run for the site, report and trust
tests. (4) AGENTS.md §8: the five command rows, the `pipeline` and `report` rows, and the
two sensitivity rows.

**Key commits.** `7acac95` output defaults and `--with-sensitivity`; `d2edb53` test
speed-up and AGENTS.md; the last commit fills this file.

**Limitations.** A run of one of the five commands with non-default options overwrites the
default tables unless given another `--output`. `--with-sensitivity` takes about 110 s.
The timings are from one 8-core Windows machine; CI and other machines will differ in
absolute terms. The CI drift check is proposed, not added (Decision 4).

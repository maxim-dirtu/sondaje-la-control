---
id: T-044
title: Pipeline runner: one command that builds every table in order
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-043]
owner: T-044 agent (Sonnet)
branch: task/T-044-pipeline-runner
methodology: []
created: 2026-12-01
updated: 2026-12-02
---

## Goal
`uv run sondaje pipeline` runs every metric command that writes to `build/`,
in dependency order, with the right `--output` for each, and stops at the first
failure, so no one reads stale or missing tables.

## Context
- Phase 4 added four commands (`bayes`, `convergence`, `herding`, `trust`) to
  the existing ones. Today the order is in people's heads: the commands table
  in [AGENTS.md](../AGENTS.md) §8 says `trust` needs six others to run first
  (T-043 Follow-ups), and `errors`, `relative`, `significance`, `prep` and
  `market` write **nothing** unless `--output` is given (no default), so a
  forgotten flag gives a silent gap. `sondaje trust` stops with a message that
  names the missing file, but only after the fact.
- **A runner already exists, half-way:** `PIPELINE` and `run_pipeline()` in
  `src/sondaje/site/data.py` run `prep`, `errors`, `market`, `relative`,
  `significance`, `report` and `campaign-accuracy` for `sondaje site` (which
  does it unless `--skip-pipeline`). It lacks `bayes`, `convergence`, `herding`
  and `trust`, it hides each command's output and it lives in the site package.
  This task generalises it; it must not create a second list of commands.
- **The real dependency order** (from the code, checked 2026-12-01): every
  metric command reads only `data/` and recomputes what it needs in process
  (`prepare()`, `compute_errors()`, `compute_relative()`, `analyze()` of
  `campaign-accuracy` for the cross-check inside `bayes`). None reads another
  command's `build/` tables. Only two readers of `build/` exist:
  - `trust` reads `errors/final_polls.csv`, `relative/relative_accuracy.csv`,
    `bayes/*`, `convergence/flags.csv`, `herding/ratios.csv` and
    `campaign_accuracy/verdicts.csv` (`BUILD_INPUTS` in
    `src/sondaje/metrics/trust.py`). It must run after those six.
  - the site reads every table of `PIPELINE`, plus `trust` once T-045 lands.
  A valid order is therefore: `prep`, `errors`, `relative`, `market`,
  `significance`, `report`, `campaign-accuracy`, `bayes`, `convergence`,
  `herding`, `trust`; the site last. The order inside the first ten is
  arbitrary; keep the order above so the log reads the same every time.
- Default output directories (the site reads these names): `prep`, `errors`,
  `m3` (for `market`), `relative`, `significance`, `report`,
  `campaign_accuracy`, `bayes`, `convergence`, `herding`, `trust`.
- Not part of the pipeline: `campaign-sensitivity` (its tables feed only the
  report section of T-036, which `report` already regenerates on demand),
  `bayes --sensitivity` (slow, for the report), `validate`, and the ingestion
  commands.
- Read first: AGENTS.md §8, `src/sondaje/site/data.py` (`PIPELINE`,
  `run_pipeline`), `src/sondaje/site/build.py`, `src/sondaje/cli.py`,
  `docs/ux/prototype.md` (how the site gets its data).

## Scope
**In:**
- A module `src/sondaje/pipeline.py` with the ordered step list (command,
  output subdirectory, tables the site reads) moved out of
  `site/data.py`; `site/data.py` imports it (keep `PIPELINE`,
  `PipelineStep`, `run_pipeline` and `PipelineError` importable from where
  they are used today, or update every import).
- The `sondaje pipeline` command, registered in `src/sondaje/cli.py` (one
  import, one list entry): `--data-dir` (default `data`), `--build-dir`
  (default `build`), and `--site` (also build the site into `build/site`
  after the last step, with `--skip-pipeline` semantics so nothing runs
  twice). `trust` gets `--build-dir` as well as `--output`.
- Progress on stdout: one line per step (`[3/11] relative ... ok, 4.2 s`),
  the failing command's captured output printed on failure, exit code 1, and
  no later step run. A final line with the total time.
- `tests/`: the order and the subdirectories (a test that fails if a
  command that writes to `build/` is added to `COMMANDS` and not decided here,
  see Decisions); stop on the first failure (a fake failing step; later
  steps not called); `trust` placed after its six inputs (derive the six from
  `BUILD_INPUTS` so the test follows the code); a run on a small fixture or
  the real data that writes every directory.
- `AGENTS.md` §8: a row for `sondaje pipeline` and a note on the `trust` row
  (shared file, **allowed for this task**; no other change).
- `docs/ux/prototype.md`: one line where it says how the site gets its data.

**Out:**
- Parallel execution, caching or "only what changed" (a plain sequential run
  is fine; measure the full run time and put it in the Log).
- Changing any metric, output schema or default (including making `--output`
  default to `build/...` in `errors`, `relative`, `significance`, `prep`,
  `market`: an option for a later task; the runner passes it explicitly).
- Showing anything new on the site (T-045), the report (T-046), CI.

## Decisions the task must make and log
1. **Where the list lives and how the site uses it.** Proposed: `pipeline.py`
   owns it, the site imports it. If `sondaje site` should keep its current
   behaviour (run the pipeline unless `--skip-pipeline`), say so; the output
   of `sondaje site` on the real data must not change (compare `build/site/`
   before and after, as T-036 did).
2. **Hiding or showing each command's output.** Proposed: hidden on success,
   printed on failure; `--verbose` shows everything. The site build keeps its
   current silent behaviour.
3. **Guard against a forgotten command.** Proposed: a test that lists the
   registered commands writing to `build/` and compares them with the step
   list plus an explicit allow-list (`campaign-sensitivity`, `validate`,
   ingestion). Say how the test learns which commands write to `build/`
   (for example a field on the step, or the module's `OUTPUT_FILES`).
4. **`report` in the pipeline.** It is slow (parameter sensitivity) and only
   the site reads it. Keep it (the site needs it today); if the run time is
   a problem, offer `--skip report` or a `--steps` option and log the choice.
5. **`bayes` and `trust` options.** Defaults only; the pipeline never passes
   `--sensitivity` to `bayes`; `trust` runs its 11 variants (so `sensitivity.csv`
   exists). Say if you prefer `--no-sensitivity` for speed.

## Insufficient data
Not applicable (no metric is computed). A command that reports
`insufficient_data` rows in its tables is a success; only a non-zero exit code
stops the pipeline.

## Acceptance criteria
- [ ] `uv run sondaje pipeline` on the real data writes `build/prep`,
      `errors`, `relative`, `m3`, `significance`, `report`,
      `campaign_accuracy`, `bayes`, `convergence`, `herding` and `trust`, in
      that order, and exits 0; the Log has the total run time.
- [ ] With the `build/` directory deleted first, `uv run sondaje trust`
      directly after `uv run sondaje pipeline` succeeds, and `uv run sondaje
      site --skip-pipeline` builds the site from it.
- [ ] A failing step stops the run: the later steps are not called, the exit
      code is 1 and the failing command's output is shown (tested).
- [ ] There is one list of commands: `sondaje site` and `sondaje pipeline`
      both use it (tested), and `build/site/` on the real data is the same
      before and after the change (compared and logged).
- [ ] The guard test of Decision 3 exists.
- [ ] AGENTS.md §8 and `docs/ux/prototype.md` are updated as in Scope.
- [ ] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-01 (coordinator): task created from the T-043 Follow-up "Pipeline
  helper" (and the AGENTS.md note that `trust` needs six commands first). The
  order was derived from the imports and inputs of the commands (Context); the
  agent re-checks it before coding.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

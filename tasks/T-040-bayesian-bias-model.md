---
id: T-040
title: Hierarchical Bayesian bias model
status: blocked       # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-022]
owner: null
branch: null
methodology: [M-4.4]
created: 2026-11-30
updated: 2026-11-30
---

## Goal
For every (house, entity), a posterior estimate of the house's systematic bias
that is partially pooled across elections and separated from the election-level
miss that all houses share, with a 90% credible interval and the probability
of each sign.

## Context
- M-4.4 gives the model: `e_{i,j} = b_{h[i],j} + γ_{E[i],j} + ε_i`,
  `ε_i ~ N(0, σ_i²)` with `σ_i` from M-4.1, `b_{h,j} ~ N(0, τ_b²)`,
  `γ_{E,j} ~ N(0, τ_γ²)`. It reports the posterior mean of `b`, its 90%
  credible interval, and `P(b > 0)` / `P(b < 0)`. M-5.1b (T-043) consumes it.
- It replaces the frequentist tests of T-024, which could not run on the MVP
  data (no (house, entity) reaches 3 elections in most cases). It is the source
  of the **pooled** heatmap values that the T-030 prototype shows as "not
  available yet" (`/efecte-de-casa/{finale|campanie}/`, scope `toate`,
  [ADR-0015](../docs/decisions/0015-romanian-url-keywords.md)).
- Data limits ([first-analysis.md](../docs/reports/first-analysis.md) §1):
  3 elections (two rounds of one presidential election are not independent,
  M-1.6), 4 houses, 10 final polls, one house (Verifield) with a final poll in
  one election only ([ADR-0012](../docs/decisions/0012-mvp-pollsters.md)). The
  posterior will often be close to the prior; that is a result to show, not to
  hide.
- Read first: M-1.6, M-2.1, M-4.1, M-4.5 (units, entity identity with
  `attribution = nominated`), M-2.8, [ADR-0003](../docs/decisions/0003-neutral-language.md),
  [ADR-0005](../docs/decisions/0005-analysis-stack.md) (PyMC + ArviZ named,
  not yet a dependency).

## Scope
**In:**
- `src/sondaje/stats/bayes.py` (or a package) and `tests/`: the model, its
  inputs from the T-020/T-021/T-024 tables (never recomputed), and the
  `sondaje bayes` command, registered in `src/sondaje/cli.py`.
- Output to `build/bayes/`: `bias.csv` (one row per house × entity: `n_units`,
  posterior mean, 90% interval, `p_positive`, `p_negative`, `status`),
  `election_miss.csv` (posterior of `γ` per election × entity), and
  `diagnostics.csv` (`τ_b`, `τ_γ` posteriors, sampler or fit checks, settings).
- Each function cites `Implements METHODOLOGY M-4.4` in its docstring.

**Out:** the adjusted poll (M-6, T-060), the trust score (T-043), showing the
results in the prototype (a follow-up after T-033), and METHODOLOGY edits
(propose text under *Follow-ups*).

## Decisions the task must make and log
M-4.4 leaves these open; list options and reasons in the Log, and propose the
spec text for the coordinator:
1. **Which errors enter:** the final poll of each (house, election) (M-1.6,
   the independence unit) or every in-window poll. Default to the final polls
   unless the Log argues otherwise.
2. **Priors on `τ_b` and `τ_γ`.** M-4.4 only fixes the zero-mean normals. With
   3 elections the posterior depends on this choice, so include a sensitivity
   run (as T-025 does for the other parameters).
3. **Engine.** PyMC + ArviZ (ADR-0005; heavy dependency, check the Windows
   install and the run time) or an exact/numerical solution of the Gaussian
   model (known `σ_i`). A new dependency that affects T-050 needs a draft ADR.
4. **`deff` and `n`.** The tunable table says `deff = 1.5` "literature /
   T-040". Decide whether to keep it, and how to treat polls with
   `n_method = sample_size` (M-1.1 OI-5), which understate `σ_i`.
5. **Entities:** whether the common "others" and the mirror-image candidates
   of a two-candidate round (M-2.8) enter, and whether `b` is per entity `j`
   (as written) or also pooled across the entities of a house.
6. **Minimum data per (house, entity)** for a reported estimate (M-5.2 uses 3
   elections for a grade; an estimate can need fewer).

## Insufficient data
Never invent or impute a value. A (house, entity) below the minimum in
decision 6, or with a fit that fails its checks (for example divergences or
`R-hat` above the threshold chosen in the Log), gets an explicit row with
`status = insufficient_data` (or `not_converged`) and empty estimate columns.
With one unit, the posterior is reported as the shrunk estimate with its wide
interval and a `few_units` notice, or as `insufficient_data` if decision 6 says
so. Estimates on ≤ 3 elections carry `preliminary = true`
([ADR-0007](../docs/decisions/0007-mvp-scope.md)).

## Acceptance criteria
- [ ] `uv run sondaje bayes` writes the three tables to `build/bayes/` from the
      real data, with the status rows above and no empty-but-unexplained cell.
- [ ] Tests on synthetic data: known `b` and `γ` are recovered within the
      credible interval; a single unit is shrunk towards 0; a shared
      election-level miss goes to `γ`, not to every `b`; a fixed seed (if
      sampling) reproduces the output.
- [ ] Tests for each `status` value and for the M-1.6 unit (extra polls of one
      (house, election) do not add units).
- [ ] The posterior of a house with no reference or no final poll is not
      fabricated (Verifield: only the election it has).
- [ ] Wording is neutral: "systematic deviation", "statistical lean", never a
      motive; the docstrings cite M-4.4.
- [ ] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- Show the pooled values in the prototype (`/efecte-de-casa/…/`, scope `toate`).

## Log
- 2026-11-30 (coordinator): task file written from METHODOLOGY M-4.4.
- 2026-11-30 (coordinator): **status `blocked` (paused by the owner)** until
  [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)
  and T-034 land. The owner rejected the peer-only framing: the official result
  is the primary reference. Re-check, before resuming, whether the bias term
  `b_{h,j}` of M-4.4 is anchored on the result (the errors `e_{i,j}` are
  signed errors against the result, with `γ_{E,j}` as the miss shared by all
  houses), and whether the task needs changes after T-034.

## Outcome
Filled in when the task moves to `review`.

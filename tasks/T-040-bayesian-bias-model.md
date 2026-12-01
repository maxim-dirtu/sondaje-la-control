---
id: T-040
title: Hierarchical Bayesian bias model
status: done          # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-022]
owner: "agent:opus T-040"
branch: task/T-040-bayesian-bias-model
methodology: [M-4.4]
created: 2026-11-30
updated: 2026-12-01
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
- **Result-first framing (ADR-0016, 2026-12-01).** `b_{h,j}` is net of the
  common miss `γ_{E,j}`, so it is a peer-relative quantity unless a
  result-anchored one is added; see the Log entry "M-4.4 re-check" and the
  open owner decision there. The campaign-long, result-anchored view that
  already exists is METHODOLOGY M-3.5 (T-034, `build/campaign_accuracy/`).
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
- **Result-anchored primary output (owner decision Q7, option 1, 2026-12-01):**
  `m_{h,E,j} = b_{h,j} + γ_{E,j}`, the house's expected signed error against
  the official result. `bias.csv` gets the `m` summary (mean over the house's
  elections, 90% interval, `p_m_positive`, `p_m_negative`) as the primary
  columns, with `b` as the secondary "net of the common miss" columns; a
  per-election table `house_election_error.csv` (house × election × entity:
  `m` posterior mean, 90% interval, sign probabilities, status). Tests: a miss
  shared by all houses shows in every `m` and not in `b`. Cross-check `γ`
  against `build/campaign_accuracy/common_miss.csv` (M-3.5) and log the
  comparison.
- **`docs/METHODOLOGY.md`, sections M-4.4 and M-5.1b only** (shared file,
  allowed for this task): add `m` to the reported quantities of M-4.4 and say
  that `b` is net of the common miss; in M-5.1b take
  `max_j |mean_E m_{h,E,j}| × P(sign)` as the bias input of T-043, with `b` as
  secondary context.
- Each function cites `Implements METHODOLOGY M-4.4` in its docstring.

**Out:** the adjusted poll (M-6, T-060), the trust score (T-043), showing the
results in the prototype (a follow-up after T-033), and METHODOLOGY edits
outside M-4.4 and M-5.1b (propose text under *Follow-ups*).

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
- [x] `uv run sondaje bayes` writes the three tables to `build/bayes/` from the
      real data, with the status rows above and no empty-but-unexplained cell.
- [x] Tests on synthetic data: known `b` and `γ` are recovered within the
      credible interval; a single unit is shrunk towards 0; a shared
      election-level miss goes to `γ`, not to every `b`; a fixed seed (if
      sampling) reproduces the output.
- [x] Tests for each `status` value and for the M-1.6 unit (extra polls of one
      (house, election) do not add units).
- [x] The posterior of a house with no reference or no final poll is not
      fabricated (Verifield: only the election it has).
- [x] Wording is neutral: "systematic deviation", "statistical lean", never a
      motive; the docstrings cite M-4.4.
- [x] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- Show the pooled values in the prototype (`/efecte-de-casa/…/`, scope `toate`).
  → T-045.
- **Owner decision on D-7** (the `τ_ε` non-sampling term added to M-4.4).
  If the owner prefers M-4.4 as first written, `--tau-eps-prior off` is the
  switch (and the default in `BayesSettings` changes to `None`).
  → open: no answer is recorded; PLAN, Unassigned follow-ups.
- **T-043 (M-5.1b):** `|mean_E m|` cancels misses of opposite sign across
  elections (AUR/Simion: −9 pp in r1, +7 pp in r2). Decide whether the bias
  component should also look at the per-election `m` (e.g. the mean of
  `|m_{h,E,j}|`), or keep "consistent direction" only, as M-5.1b now says.
  → answered in T-043 (D-3: consistent direction kept; sensitivity B2).
- **Per-entity scales:** `τ_b`, `τ_γ`, `τ_ε` are shared by all entities, so
  the errors of a 40% candidate and a 1% party are pooled on one scale. A
  scale proportional to `sqrt(r̄(1−r̄))` (like the M-3.5 band) would fit
  better; a METHODOLOGY change for a later task.
  → unassigned (PLAN).
- **Two-candidate rounds** count twice in the shared scales (each candidate's
  error is the mirror of the other's); a later version could keep one of
  the two in the likelihood of the scales.
  → unassigned (PLAN).
- **AGENTS.md §8 commands table:** add `uv run sondaje bayes`
  (`--sensitivity` for the prior grid). Shared file, not in this task's Scope.
  → done (T-000, `chore/T-000-phase4-followups`).
- **ADR-0005:** amend the M-4.4 line once the draft ADR
  `docs/decisions/draft-bayes-exact-engine.md` is numbered.
  → unassigned coordinator chore (PLAN).
- **METHODOLOGY, tunable table, `deff` row:** "literature / T-040" can read
  "literature; T-040 kept 1.5 (sensitivity 1.0, 2.0: no change of sign)".
  Not edited here (outside M-4.4 / M-5.1b).
  → unassigned coordinator chore (PLAN).
- **M-6 (T-060):** the adjusted poll subtracts `b̂`; with D-7 it should also
  add `τ_ε` to the interval of a new poll. → T-060.
- **Report (T-025 style):** a section of `docs/reports/first-analysis.md` for
  the bias model and its sensitivity (`report.py` is outside this Scope).
  → T-046.

## Log
- 2026-11-30 (coordinator): task file written from METHODOLOGY M-4.4.
- 2026-11-30 (coordinator): **status `blocked` (paused by the owner)** until
  [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)
  and T-034 land. The owner rejected the peer-only framing: the official result
  is the primary reference. Re-check, before resuming, whether the bias term
  `b_{h,j}` of M-4.4 is anchored on the result (the errors `e_{i,j}` are
  signed errors against the result, with `γ_{E,j}` as the miss shared by all
  houses), and whether the task needs changes after T-034.

- 2026-12-01 (coordinator, M-4.4 re-check): **is `b_{h,j}` anchored on the
  official result?** Reasoned from the text of M-4.4 and M-5.1b; no code or
  METHODOLOGY change.
  - *The data are result-anchored.* `e_{i,j}` is the signed error against the
    official result (M-2.1, on the M-1.4 basis), so every observation is a
    deviation from the result.
  - *The reported parameter is not.* `γ_{E,j}` absorbs the miss shared by all
    houses at election `E`, so `b_{h,j}` is the house's deviation **net of the
    common miss**: in each election, roughly `e_h − ē_E`. That is a
    peer-relative quantity (like `he` of M-2.5), which
    [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)
    makes secondary. Example: if every house is 5 pp above the result for a
    party, `γ ≈ +5` and every `b ≈ 0`, although each house deviated from the
    result. Both effects are strongest with 3 to 4 houses: `γ_E` is then
    estimated from the same few houses it is meant to be separate from, and a
    prior with a small `τ_γ` pushes the common miss back into every `b`, so
    the split depends on the prior (decision 2 of this task).
  - *What M-4.4 and M-5.1b report.* M-4.4 reports `b` (posterior mean, 90%
    interval, `P(b > 0)`, `P(b < 0)`) and `γ` only as a nuisance term. M-5.1b
    takes `max_j |b_{h,j}| × P(sign)`, so the bias component of the trust
    score would be the peer-relative quantity. **As written, neither reports a
    result-anchored quantity** (such as `b + γ`, or the total error per house),
    so the condition for resuming is not met.
  - **Conclusion: keep `status: blocked`.** The task is not ready for an agent
    until the owner picks one of the options below (the pause of 2026-11-30
    was about exactly this).
  - **Open decision (owner): what does the bias model report as the primary,
    result-anchored quantity?** Options:
    1. **Keep `b`, add `m_{h,E,j} = b_{h,j} + γ_{E,j}`** (the house's expected
       signed error against the result at election `E`, with its 90% interval
       and `P(m > 0)` / `P(m < 0)`), and report its mean over the house's
       elections as the primary output; `b` stays as the secondary,
       peer-relative measure ("net of the common miss") and `γ` as the common
       miss. *Consequences:* the model and its priors do not change, so the
       task stays about the same size; the primary number is anchored on the
       result and a shared miss is visible instead of hidden; the result is
       still sensitive to how the prior splits `b` and `γ`, so the sum is the
       robust quantity and the split is context; per election it is mostly
       the observed error, with little pooling.
    2. **Drop `γ`:** model `e_{i,j} = b_{h[i],j} + ε_i` directly against the
       result. *Consequences:* the simplest model, and `b` is result-anchored
       (it is a pooled mean error against the result); but the common miss
       then loads into every house's `b` (a shared miss reads as every house's
       bias), the separation that M-4.4 was designed for is lost, and the
       independence assumption between houses of one election (M-1.6) is
       violated, so intervals are too narrow.
    3. **Result-anchored model with a derived decomposition:** model the total
       error `a_{h,j}` (house level, partially pooled across elections, no
       `γ` in the likelihood) with an election-level random effect only as
       a variance component, then report `a` as primary and the peer-relative
       `a − mean_h a` as a derived, secondary quantity per election.
       *Consequences:* the primary quantity and the secondary one are
       consistent by construction, with no prior-dependent split of the
       primary number; this changes the model in M-4.4 (more METHODOLOGY text
       and a new decision for the prior) and is the largest piece of work.
  - **Recommended default: option 1.** It keeps the model that M-4.4
    specifies, adds one derived quantity, and puts the result first as
    ADR-0016 asks. Needed afterwards (METHODOLOGY, a follow-up, not applied
    here): in M-4.4 add `m_{h,E,j} = b_{h,j} + γ_{E,j}` to the reported
    quantities and say that `b` is net of the common miss; in M-5.1b, take
    `max_j |mean_E m_{h,E,j}| × P(sign)` (the result-anchored bias) as the
    input of T-043, and use `b` (peer-relative) only as a secondary input or
    context. **T-043 would consume:** the `m` summary (mean over elections,
    interval, sign probabilities, status) for M-5.1b, and `b` and `γ` as
    context for the explanation ("all houses missed together").
  - *T-034 outputs as inputs.* Yes, as a cross-check, not as inputs of the
    model: the model keeps its own errors (final polls, decision 1 above).
    `build/campaign_accuracy/common_miss.csv` (M-3.5: the mean of the houses'
    final deviations per election and entity, `mean_final_e`) is the empirical
    counterpart of `γ_{E,j}`, and `house_summary.csv` (`mean_w`, `se`, the
    campaign-long deviation against the result) can be compared with `m`. A
    large difference between them is to be shown and explained in the Log. If
    the owner chooses to model every in-window poll (decision 1), `poll_deviations.csv`
    is the natural input table.
  - *Context.* T-034 and T-035 are merged (#40, #41); the ADR is now in
    force. The remaining blocker is only this owner decision. Once it is made,
    the coordinator sets `status: todo`, updates the Scope (the `m` columns in
    `bias.csv`, a per-election table) and the acceptance criteria, and
    proposes the METHODOLOGY text as a task of its own or in this one.
- 2026-12-01 (coordinator): **owner decision Q7: option 1** (approved with
  PR #42). The model of M-4.4 is unchanged; `m = b + γ` is the primary,
  result-anchored output and `b` the secondary one. Scope updated (the `m`
  columns, `house_election_error.csv`, METHODOLOGY M-4.4 and M-5.1b text in
  this task). **Status `todo`.** The owner runs T-036 first.
- 2026-12-01 (agent:opus T-040): picked up; worktree
  `E:\Projects\sondaje-wt\T-040`, branch `task/T-040-bayesian-bias-model`.
- 2026-12-01 (agent:opus T-040): **decisions 1–6, logged before
  implementing.** Inputs as observed on `main` (T-024 `z_scores`, final
  polls): 10 final polls, 3 elections, 4 houses; 14 named entities after
  `nominated` attribution; the large common misses are on Simion (≈ −9 pp in
  `pres-2025-r1`, ≈ +7 pp in `pres-2025-r2`).
  - **D-1 Which errors enter.** *Options:* (a) the final poll of each
    (house, election) (M-1.3, M-1.6); (b) every in-window poll; (c) every
    campaign poll (`poll_deviations.csv`, M-3.5). *Choice:* (a). *Reason:*
    M-1.6 makes the (house, election) pair the independence unit; polls of one
    house in one election share its method, so (b) and (c) would need a
    house × election random effect that M-4.4 does not have, and treating them
    as independent would make the intervals too narrow. (a) is also the input
    of M-2.5 and M-4.2/M-4.3, so the results stay comparable with T-022/T-024.
    The campaign-long view against the result is M-3.5 (T-034); it is used
    here as a cross-check only. *Limitation:* a final poll fielded weeks before
    the vote (CURS `parl-2024-cd`, 26 days; `pres-2025-r1`, 24 days) also
    carries the movement of opinion after its fieldwork; `days_before` is
    shown next to every unit. Extra polls of a (house, election) never add a
    unit (two final polls for one (house, election) is an input error).
  - **D-2 Priors on `τ_b`, `τ_γ`.** *Options:* half-normal, half-Cauchy,
    uniform on a bounded range; equal or different scales. *Choice:* both
    `HalfNormal(5 pp)`, truncated at `tau_max = 30 pp` (an error SD above
    30 pp on a vote share is not plausible). *Reason:* weakly informative on
    the pp scale of party errors (prior median ≈ 3.4 pp, 95% below ≈ 9.8 pp),
    and the **same** scale for both terms, so the prior does not decide in
    advance whether a deviation is a house's or the election's; with 3
    elections that split is prior-sensitive (re-check entry above), which is
    why `m = b + γ` is the primary output. `τ_b` and `τ_γ` are **shared across
    entities** (as M-4.4 writes them, without `j`): per-entity variances
    cannot be estimated from 1–3 elections. *Known simplification:* larger
    parties have larger errors, so a shared `τ` over-shrinks the largest and
    under-shrinks the smallest (follow-up). **Sensitivity grid, fixed now,
    before looking at the output** (one change at a time from the baseline):
    S1 `τ_b ~ HalfNormal(2.5)`; S2 `τ_b ~ HalfNormal(10)`;
    S3 `τ_γ ~ HalfNormal(2.5)`; S4 `τ_γ ~ HalfNormal(10)`; S5 both
    `HalfCauchy(2.5)`; S6 both `Uniform(0, 30)`; S7 `deff = 1.0`;
    S8 `deff = 2.0`. Reported per variant: the (house, entity) rows whose `m`
    90% interval excludes 0 (and how many differ from the baseline), the same
    for `b`, the largest change of a posterior mean of `m` and `b`, and the
    posterior medians of `τ_b`, `τ_γ`.
  - **D-3 Engine.** *Options:* (a) PyMC + ArviZ (ADR-0005), MCMC; (b) the
    exact posterior of the Gaussian model. *Choice:* (b), no new dependency.
    *Reason:* with known `σ_i` the model is linear-Gaussian: given
    `(τ_b, τ_γ)` the marginal likelihood `e_j ~ N(0, τ_b² Z_b Z_bᵀ +
    τ_γ² Z_γ Z_γᵀ + diag σ²)` and the conditional posterior of `(b, γ)` are
    closed-form, and only the two scale parameters need integration, done on a
    midpoint grid over `[0, tau_max]²` (200 × 200 points). Every reported
    quantity (`b`, `γ`, `m`, the mean of `m` over elections) is a linear
    combination, so its posterior is an exact Gaussian mixture: mean,
    equal-tailed 90% interval (root-finding on the mixture CDF) and sign
    probabilities without sampling noise and without a seed. PyMC would add a
    large compiled dependency (and a Windows compiler toolchain for speed) for
    a model this small; the result is deterministic here. *Fit checks*
    (instead of `R-hat`/divergences): (i) the posterior mass in the top 10% of
    the grid range of `τ_b` or `τ_γ` must be ≤ 0.01 (otherwise the truncation
    at `tau_max` matters); (ii) re-running on a grid of half the resolution
    must change no reported mean or interval bound by more than 0.05 pp. A
    failed check sets every row to `not_converged` with empty estimates.
    ADR-0005 names PyMC for M-4.4; a draft ADR records the deviation
    (`docs/decisions/draft-bayes-exact-engine.md`).
  - **D-4 `deff` and `n`.** *Choice:* keep `deff = 1.5` (the same
    `MethodologyConfig.deff` used by M-3.2, M-3.5 and M-4.1, so `σ_i` is the
    M-4.1 `se` of T-024's `z_scores`, never recomputed); S7/S8 vary it.
    Polls with `n_method = sample_size` (CURS and Sociopol final polls) enter
    as they are, flagged `n_method_sample_size`: their `σ_i` is understated
    (M-1.1 OI-5). *Options rejected:* excluding them would drop two of the
    four houses; inflating their `σ_i` by an invented factor is an estimate
    the data do not support. Effect expected to be small: the observed
    errors (up to 12.7 pp) are far larger than `σ_i` (0.3–2.4 pp), so the
    posterior is driven by `τ`, not by `σ_i`. A unit without `σ_i` (no `n`,
    or `r` of 0 or 1) does not enter (`no_sample_size`,
    `result_share_0_or_1`); none on the MVP data.
  - **D-5 Entities.** *Choice:* the named entities of each final poll, each
    with its own M-2.1 row (not the M-2.8 common set: per entity the row is
    the same, and the common set only changes "others" and would drop the
    entities a third house does not name, e.g. FD). Identity across elections
    by `attribution = nominated` (M-4.5, T-024's `lean_units`). The common
    "others" is **left out** (its content differs between houses and
    elections, as M-3.5 and M-4.5). In a two-candidate round both candidates
    enter, each in its own entity (no double counting inside an entity), with
    the notice `two_candidate_mirror`; the mirror does count twice in the
    shared `τ`, a stated limitation. `b` is **per entity** (M-4.4 as
    written): a house's lean on one party says nothing about the sign of its
    lean on another; only the scales `τ_b`, `τ_γ` are pooled across entities.
  - **D-6 Minimum data.** *Choice:* an estimate needs `min_units = 1` usable
    (house, election) unit; with exactly 1 the row has `status = few_units`
    (the shrunk estimate with its wide interval), with 0 it is
    `insufficient_data` and empty. Every estimate on ≤ 3 elections has
    `preliminary = true` (ADR-0007), so all of them in the MVP. A grade needs
    3 elections (M-5.2), but an estimate with its interval is honest at any
    `n`: the interval shows how little one unit says. Rows exist only for the
    (house, entity) pairs the house actually polled in a final poll; nothing
    is predicted for elections or entities a house did not poll (Verifield:
    `pres-2025-r2` only). Where the house is the only one polling `j` in an
    election, `b` and `γ` are split there by the prior only (notice
    `no_peer_in_election`); when this holds for all of the house's elections
    for `j`, `b` is reported with `b_status = not_identified` and empty `b`
    columns (only `m` is meaningful).
  - **Credible interval:** equal-tailed 90% (5% and 95% quantiles).
- 2026-12-01 (agent:opus T-040): **D-3 grid, as implemented.** The scales
  are integrated on a grid `τ = tau_max · u²` with `u` at the midpoints of
  64 equal cells (denser near 0, where the mass is), not the 200 × 200
  uniform grid planned above: with the third scale of D-7 the grid is 3-D
  (64³ cells, processed in chunks). The grid check (32 cells per axis) moves
  no reported value by more than 0.001 pp on the real data. Run time: about
  8 s for `sondaje bayes`, about 70 s with `--sensitivity`.
- 2026-12-01 (agent:opus T-040): **D-7 (new, after the first fit): a
  non-sampling error term `τ_ε`.** *Finding:* the first fit of M-4.4 as
  written (`ε_i ~ N(0, σ_i²)`, sampling error only) does not fit the
  entities polled in several elections. With `σ_i` of 0.3–2.4 pp, the model
  must explain every difference between a house's errors in two elections
  through `b` and `γ` alone, so it pulls single values far from the data:
  CURS on USR in `parl-2024-cd` observed +0.69 pp (`σ` = 1.19) but fitted
  `m` = +4.29 pp (90% [+3.08, +5.50]); AtlasIntel on AUR in `parl-2024-cd`
  observed +5.13 (`σ` = 1.03), fitted +2.11. On AUR (10 units) the squared
  standardized residuals sum to about 33, on USR (6 units) to about 19, far
  above what 3–5 residual degrees of freedom allow. The intervals of that
  fit are therefore too narrow. This matches the polling literature: the
  total error of a poll is about twice its sampling error (Shirani-Mehr,
  Rothschild, Goel & Gelman, 2018, *JASA* 113(522), "Disentangling bias and
  variance in election polls"). *Options:* (a) keep M-4.4 literally and
  report over-confident intervals; (b) inflate `deff` until the residuals
  fit (mixes two different things, and `deff` is shared with M-3.5 and
  M-4.1); (c) add one variance component, `ε_i ~ N(0, σ_i² + τ_ε²)`, with
  `τ_ε` estimated like `τ_b` and `τ_γ` (same `HalfNormal(5)` prior,
  shared by all entities). *Choice:* (c). *Reason:* it is the standard fix,
  it nests M-4.4 (`τ_ε = 0`), the data decide its size, and it keeps the
  model linear-Gaussian (D-3 unchanged). `τ_ε` is the part of a single
  poll's error that neither repeats for the house across elections nor is
  shared by the other houses (method choices of one wave, late movement after
  fieldwork, `n` overstated by `n_method = sample_size`). It is not bias, so
  `m = b + γ` excludes it: `m` is the house's **expected** error at `E`, the
  part a reader can expect to see again. *Result:* `τ_ε` posterior median
  2.61 pp (90% [1.75, 3.56]), clearly above 0. M-4.4 as first written stays
  available (`--tau-eps-prior off`) and is variant S9 of the sensitivity
  run. **This changes the model the owner approved in Q7 (one added variance
  term; `m`, `b`, `γ` keep their meaning); it is an open question for the
  owner, see Outcome.** The variants S9–S11 (`τ_ε` off, `HalfNormal(2.5)`,
  `HalfNormal(10)`) were added after the first output was seen; S1–S8 are
  the grid fixed in advance.
- 2026-12-01 (agent:opus T-040): **results on the MVP data** (baseline, 47
  units, 14 entities, 4 houses, 3 elections; all fit checks pass; every
  estimate `preliminary`).
  - *Scales:* `τ_b` median 1.21 pp (90% [0.13, 2.64]), `τ_γ` 3.46
    ([2.40, 4.95]), `τ_ε` 2.61 ([1.75, 3.56]); prior median 3.37 for each.
    The data say that the miss shared by all houses and the poll-level noise
    are both larger than any persistent house term. Consequence: a house's
    deviation from the others in a single election is read mostly as noise,
    so `b` is small everywhere and `m` follows the common miss.
  - *`m` intervals that exclude 0* (9 of 35 (house, entity) rows):
    AtlasIntel–USR +3.3 [+1.0, +5.7]; CURS–USR +2.8 [+0.5, +5.0];
    Sociopol–USR +2.4 [+0.1, +4.6]; CURS–PSD +3.9 [+0.6, +7.5] (1 unit);
    Sociopol–PSD +3.6 [+0.4, +6.9] (1 unit); CURS–Nicușor Dan −3.2
    [−5.6, −0.9]; Sociopol–Nicușor Dan −3.3 [−5.8, −0.9];
    Verifield–AUR (Simion) +6.3 [+3.1, +9.8] (1 unit); Verifield–Nicușor
    Dan −6.2 [−9.6, −3.0] (1 unit). Each of them rests mainly on a miss
    all houses shared (USR in both 2024 and 2025 r1, PSD in 2024, the r2
    Simion/Dan miss); no house's `b` interval excludes 0. The Verifield rows
    are its single final poll in `pres-2025-r2`, a two-candidate round (the
    AUR and Nicușor Dan rows are mirror images).
  - *Mean over elections:* `m` of AUR mixes Simion's −9 pp (r1) and
    +7 pp (r2) common misses; they cancel in the mean, so none of the three
    houses polled in all three elections has an AUR `m` that excludes 0,
    although every house missed Simion by several pp
    in both rounds. The mean measures a **consistent** direction; the
    per-election table (`house_election_error.csv`) shows the large misses.
    Flagged for T-043 (Follow-ups).
  - *Prior sensitivity* (`prior_sensitivity_summary.csv`): S1–S8 and
    S10–S11 change **none** of the 9 `m` flags and none of the 0 `b` flags;
    the largest change of a posterior mean is 0.23 pp (`m`, S5 and S7) and
    0.19 pp (`b`, S5); `τ` medians move by ≤ 0.25 pp. The results are not
    sensitive to the priors or to `deff`. They **are** sensitive to D-7:
    with `τ_ε = 0` (S9) 20 `m` intervals and 6 `b` intervals exclude 0
    (AtlasIntel–Antonescu, AtlasIntel–PSD, AtlasIntel–Ponta, CURS–PNL,
    CURS–PSD, Sociopol–Ponta), and means move by up to 3.5 pp.
  - *Cross-check of `γ` with M-3.5* (`common_miss.csv`, joined in
    `election_miss.csv` as `m35_mean_final_e`, `m35_common_verdict`): the
    same final polls, so `obs_mean_e` equals `mean_final_e` on all 13 rows
    M-3.5 evaluates; `γ` has the same sign on all 13, shrunk towards 0 by
    roughly a quarter (e.g. Simion r1 −9.12 → −7.08, r2 +7.25 → +5.65, PSD
    2024 +4.21 → +2.96). The intervals differ: M-3.5's `se` is sampling only,
    so it calls SOS and UDMR in 2024 `all_below` (−1.05 and −1.60 pp,
    intervals excluding 0) while `γ` (−0.83 [−3.46, +1.81], −1.23
    [−3.87, +1.41]) includes 0, because `τ_ε` says that a 1–2 pp spread
    between houses is ordinary. The 5 rows M-3.5 leaves `insufficient_data`
    (fewer than 3 houses) get a `γ` here, with `few_units` where one house
    polled the entity.
  - *Cross-check of per-election `m` with M-3.5 `house_summary.mean_w`*
    (17 (house, election, entity) units that M-3.5 evaluates): same sign in
    14, correlation 0.77. The 3 sign differences (CURS–AUR 2024, Sociopol–
    Antonescu r1, AtlasIntel–Ponta r1) are units where the house's own polls
    were on the other side of the common miss: M-3.5 describes that house's
    campaign; `m` pools it towards the common miss because `τ_b` is small.
  - *Spot-check:* Verifield–AUR, `pres-2025-r2`: one unit, poll
    `verifield-pres-2025-r2-20250506` (Simion 38.9, Dan 31.3 of all
    respondents, n = 944 → `s` = 0.5541, `n` = 662.7); `r` = 0.4484
    (domestic); `e` = +10.56 pp, `σ` = 100·√(0.4484·0.5516/662.7)·√1.5 =
    2.37 pp. The other houses in r2: AtlasIntel +3.14, CURS +7.16, Sociopol
    +8.16. Output: `γ` = +5.65 [+2.99, +8.27], `b` = +0.67 [−1.23, +3.43],
    `m` = +6.32 [+3.10, +9.81]: same sign as the observed error, shrunk by
    about 4 pp towards the common miss.

### Next steps
1. ~~Log decisions 1–6 and the prior-sensitivity grid.~~ Done.
2. ~~Implement `src/sondaje/stats/bayes.py`, tests, CLI registration.~~ Done.
3. ~~Run on real data, cross-check `γ` with `common_miss.csv`, sensitivity.~~
   Done (Log above).
4. ~~METHODOLOGY M-4.4 and M-5.1b text (+ Tunable rows), draft ADR for the
   engine, Follow-ups, Outcome, status `review`.~~ Done.
5. Coordinator: review; owner decision on D-7.
- 2026-12-01 (coordinator review): `uv sync; uv run pytest` 709 passed; ruff
  check and format clean; `sondaje validate` 0 errors (91 pre-existing
  warnings); `sondaje bayes` writes `build/bayes/`. Hand spot-check of
  Verifield / Simion, pres-2025-r2: s = 38.9 / 70.2 = 0.5541, r (domestic) =
  4,426,247 / 9,871,299 = 0.4484, e = +10.56 pp, n = 944 × 0.702 = 662.7,
  σ = 2.37 pp, m = b + γ = 0.67 + 5.65 = 6.32, matching
  `house_election_error.csv`. Status `done`; D-7 goes to the owner with the PR.
- 2026-12-01 (coordinator): **owner decision D-7: keep `τ_ε`** (approved with
  PR #44, recorded there in a comment; added here by T-000). M-4.4 as merged,
  with the non-sampling term on by default, is the reference model.

## Outcome
**Done (status `review`).** `sondaje bayes` fits the M-4.4 model on the
final polls and writes `build/bayes/`: `bias.csv` (per house × entity: the
result-anchored `m̄` as primary columns, `b` as secondary, statuses),
`house_election_error.csv` (per house × election × entity `m`),
`election_miss.csv` (`γ`, with the M-3.5 common miss joined as a
cross-check), `diagnostics.csv` (scales, fit checks, settings) and
`units.csv` (the inputs). `--sensitivity` adds the prior grid.

- **Decisions** (Log): D-1 final polls only; D-2 `HalfNormal(5)` priors,
  shared scales, grid S1–S8 fixed in advance; D-3 exact Gaussian posterior,
  grid over the scales, no new dependency (draft ADR); D-4 `deff` 1.5 kept,
  `n_method = sample_size` flagged; D-5 named entities, `nominated`
  attribution, no "others", per-entity `b`; D-6 `min_units` = 1 with
  `few_units`; **D-7 (new) a non-sampling error term `τ_ε`**, because the
  sampling-only model does not fit the data.
- **Results** (preliminary): 9 of 35 (house, entity) `m̄` intervals exclude
  0, each mainly carried by a miss all houses shared (USR, PSD 2024,
  Simion/Dan in r2); no `b` interval excludes 0 (`τ_b` ≈ 1.2 pp against
  `τ_γ` ≈ 3.5 and `τ_ε` ≈ 2.6). Not sensitive to the priors or `deff`;
  sensitive to D-7 (`τ_ε = 0`: 20 `m̄` and 6 `b` intervals exclude 0).
- **Key commits:** `640cd05` (model and command), `5c52ed1` (tests),
  `bcd7d87` (D-7, results, cross-checks), `4014c8b` (METHODOLOGY M-4.4,
  M-5.1b, draft ADR).
- **Files:** `src/sondaje/stats/bayes.py` (new), `src/sondaje/cli.py`
  (registration), `tests/test_stats_bayes.py` (new, 17 tests),
  `docs/METHODOLOGY.md` (M-4.4, M-5.1b row, three Tunable rows),
  `docs/decisions/draft-bayes-exact-engine.md` (new).
- **Checks:** `uv run pytest` 709 passed; `uv run ruff check .` and
  `uv run ruff format --check .` clean; `uv run sondaje validate` 0 errors
  (91 warnings; no file under `data/` changed).
- **Known limitations:** shared scales across entities of very different
  size; the two-candidate mirror counts twice in the scales; a final poll
  fielded weeks before the vote carries the later movement of opinion (it
  goes into `τ_ε`); with 1–3 elections per house every estimate is
  preliminary and per-election `m` is pulled strongly towards the common
  miss.
- **Open question for the owner:** accept D-7 (`τ_ε`) as the default of
  M-4.4, or keep M-4.4 as first written (`--tau-eps-prior off`).

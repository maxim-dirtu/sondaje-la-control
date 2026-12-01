---
id: T-040
title: Hierarchical Bayesian bias model
status: in-progress   # todo | in-progress | review | done | blocked | dropped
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

### Next steps
1. ~~Log decisions 1–6 and the prior-sensitivity grid.~~ Done.
2. Implement `src/sondaje/stats/bayes.py`, tests, CLI registration.
3. Run on real data, cross-check `γ` with `common_miss.csv`, sensitivity.
4. METHODOLOGY M-4.4 and M-5.1b text, Outcome, status `review`.

## Outcome
Filled in when the task moves to `review`.

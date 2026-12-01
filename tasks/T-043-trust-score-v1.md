---
id: T-043
title: Trust score v1
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-040, T-041, T-042, T-005, T-034]
owner: "agent:opus T-043"
branch: task/T-043-trust-score-v1
methodology: [M-5.1, M-5.2, M-5.3]
created: 2026-11-30
updated: 2026-12-01
---

## Goal
For every pollster, a provisional grade (or "no grade yet"), a certainty
level, and a templated explanation of what drove it, with every component
visible and nothing imputed.

## Context
- M-5.1: five components, each converted to a 0–100 percentile among the houses
  rated: relative accuracy (35%, M-2.6, recency-weighted across elections),
  systematic bias (30%, `max_j |b_{h,j}| × P(sign)` from M-4.4 / T-040),
  transparency (15%, the M-5.3 checklist), behaviour (10%, penalties from
  M-3.3 / T-042, M-3.4 / T-041 and party-commissioned polls), track record
  (10%, number of elections covered).
- M-5.2: `score = (N·raw + N0·50) / (N + N0)`, `N` = elections covered,
  `N0 = 3`. Certainty *low* for N < 3, *medium* for 3 ≤ N < 6, *high* for
  N ≥ 6. Grades A ≥ 85, B ≥ 70, C ≥ 55, D ≥ 40, F < 40 ("± modifiers, defined
  later"). **No grade when N < 3**; while every house has N ≤ 3, grades are
  **provisional**, and with N = 3 the maximum score is 75, so A cannot be
  reached ([ADR-0010](../docs/decisions/0010-grades-and-card-framing.md)).
- M-5.3 transparency items are read from `polls.csv` as DATA_MODEL §6.11 says
  (the client item scores only when `sponsor_source = pollster`; M-5.1d uses
  every recorded `sponsor_type`, and the affiliations of §6.5).
- M-5.4: weights must be validated out-of-sample; until then the defaults of
  M-5.1 apply. With 3 elections this validation is not possible, so v1 keeps
  the defaults and says so.
- Data limits ([first-analysis.md](../docs/reports/first-analysis.md) §1): 4
  houses; AtlasIntel, Sociopol and CURS have 3 elections, Verifield has 1
  ([ADR-0012](../docs/decisions/0012-mvp-pollsters.md)) and gets "no grade
  yet". Percentiles among three rated houses can only take a few values.
  Sociopol's polls are media-only (`verified = false`).
- The T-025 owner decision "no ranking across elections until T-043" ends with
  this task for the **trust score only**. The per-election screens stay as
  they are.
- **Result-anchored first (ADR-0016, 2026-11-30).** The score must be
  anchored on the official result: accuracy against the result leads, and the
  peer-based metrics (M-2.5, M-3.2, M-3.3, M-3.4) are **secondary inputs**.
  Use the output of [T-034](T-034-result-anchored-campaign-accuracy.md)
  (campaign accuracy against the result) where it fits M-5.1a and M-5.1b, and
  decide in the Log how it relates to M-2.6, which compares with the other
  houses' median.
- Publishing grades by name is the owner's open question Q4 (PLAN) and the
  right of reply is T-053. This task is internal.

## Scope
**In:**
- `src/sondaje/trust/` (or `metrics/trust.py`) and `tests/`: components, the
  shrinkage, the grade and certainty rules, and the `sondaje trust` command,
  registered in `src/sondaje/cli.py`. It reads the output of T-040, T-041,
  T-042 and the T-020…T-024 tables from `build/`, and the registries and
  `polls.csv` for M-5.3 and M-5.1d; it computes none of the underlying
  metrics again.
- Output to `build/trust/`: `components.csv` (per house × component: raw
  value, percentile, weight, status, sources), `scores.csv` (per house: `N`,
  raw score, shrunk score, grade, `provisional`, certainty, status),
  `explanations.csv` (machine-readable reasons per house: strongest and
  weakest component, which inputs were missing, the notes below) and
  `settings.csv` (weights, `N0`, thresholds, the choices in the Log).
- Docstrings cite `Implements METHODOLOGY M-5.x`.

**Out:** the UI (the prototype shows the grades in a follow-up after T-033;
Romanian wording is T-051), publication by name (Q4, T-053), the adjusted poll
(M-6), the out-of-sample weight validation (M-5.4).

## Decisions the task must make and log
METHODOLOGY leaves these open; list options and reasons in the Log and
propose the spec text for the coordinator (or an OI to resolve with the owner
before the task moves to `review`, if it changes who gets which grade):
1. **Pool of the percentile.** "Among the houses rated": all houses, or only
   those with N ≥ 3. With three houses a percentile is 0, 50 or 100 (or
   similar), so decide the formula (rank rule, ties) and show the raw value
   next to it.
2. **Recency weights across elections (M-5.1a):** the weight function and its
   parameter; M-5.1a does not give them. Round 1 and round 2 of one election
   are separate units (M-1.6).
3. **Direction and scale of each component:** larger bias and larger penalty
   mean a lower percentile; how `|b| × P(sign)` is aggregated over the
   entities `j` (including whether "others" and mirror-image candidates are
   left out, as in T-040).
4. **Behaviour penalties (M-5.1d):** M-5.1d names the sources (flags of T-041
   and T-042, party-commissioned polls) but no penalty size or conversion to a
   percentile. Define it simply, and show each penalty separately in the
   output.
5. **Transparency (M-5.3):** which polls count (every recorded poll or only
   eligible ones) and how the checklist items average over a house's polls.
6. **"Elections covered" `N`:** elections with a final poll (ADR-0010) versus
   any eligible poll; Verifield has campaign polls in all three elections but
   a final poll in one.
7. **Grade modifiers (±):** "defined later" in M-5.2. Default: none in v1,
   unless the Log argues otherwise.
8. **Missing components.** Default: the component and the score are
   `insufficient_data`; no value is invented. If renormalising the weights
   over the available components is chosen instead, the owner must approve it.

## Insufficient data
- N < 3: `grade = "no grade yet"` (empty score, or the score with
  `grade_status = no_grade_yet`), certainty *low*, the findings still listed.
- A component with missing inputs (for example `not_converged` in T-040, or a
  flag `insufficient_data` in T-041 or T-042) has `status = insufficient_data`
  and no percentile; the output says which input is missing.
- Never replace a missing input with 0, 50 or an average. The shrinkage to 50
  of M-5.2 is part of the method, not a substitute for missing data.
- Every grade with N ≤ 3 carries `provisional = true`.

## Acceptance criteria
- [ ] `uv run sondaje trust` writes `build/trust/` from the real data: Verifield
      "no grade yet"; houses with 3 elections a provisional grade with the
      certainty level and the explanation, or an explicit `insufficient_data`
      row.
- [ ] Tests: the M-5.2 formula by hand (including the cap of 75 at N = 3, so no
      A); grade boundaries (85/70/55/40) and certainty boundaries (3, 6); no
      grade below 3 elections; weights sum to 1 and are read from settings; a
      missing component yields `insufficient_data`, never a value; the M-5.3
      client item scores only for `sponsor_source = pollster`; M-5.1d reads
      every `sponsor_type`.
- [ ] The explanation never uses accusatory wording ([ADR-0003](../docs/decisions/0003-neutral-language.md));
      it cites which components and inputs drove the grade.
- [ ] `build/trust/` tables are documented (columns and statuses) in the module
      docstring, so the prototype can read them; the prototype itself is not
      changed.
- [ ] The decisions above are in the Log; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- Show grades, certainty and explanations in the prototype and lift the
  cross-election restriction there.
- M-5.4 out-of-sample validation of the weights, when more elections exist.

## Log
- 2026-11-30 (coordinator): task file written from METHODOLOGY M-5.1 to M-5.4
  and ADR-0010.
- 2026-11-30 (coordinator): per [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)
  the score must be **result-anchored first**; peer metrics are secondary
  inputs. T-040 is paused, so check the state of T-034 and T-040 before
  starting; add T-034 to `depends_on` if its output is used.
- 2026-12-01 (agent:opus T-043): picked up; worktree
  `E:\Projects\sondaje-wt\T-043`, branch `task/T-043-trust-score-v1`.
  State: T-034, T-036, T-040, T-041, T-042 merged. T-040's primary output is
  the result-anchored `m = b + γ` (owner Q7), M-5.1b on `main` already takes
  `max_j |mean_E m| × P(sign)`; D-7 (`τ_ε`) kept by the owner. T-034's
  `verdicts.csv` is read for the explanation (context), so T-034 is added to
  `depends_on`. METHODOLOGY is **not** in this task's Scope: the spec text
  below is a proposal (Follow-ups).
- 2026-12-01 (agent:opus T-043): **inputs, as observed on `main`** (build
  tables regenerated in the worktree, not the trust output): 4 houses with a
  final poll; AtlasIntel, CURS and Sociopol in all 3 elections, Verifield in
  `pres-2025-r2` only (polls in all 3). M-2.6 `ra` exists for all 10 (house,
  election) units. `bias.csv` converged, 35 (house, entity) rows, every row
  `ok` (2–3 units) or `few_units` (1 unit). Herding: 5 of 62 units evaluated
  (all Sociopol `pres-2025-r1`), none flagged. Convergence: 6 of 70 units
  evaluated (all Sociopol `pres-2025-r1`), flags on Nicușor Dan and "others".
  Party- or candidate-commissioned polls: Verifield only (4 polls, all
  `sponsor_source = media`). Affiliations (§6.5): AtlasIntel `other` (Nicușor
  Dan published one of its polls, `verified = false`), Sociopol `personnel`
  (`verified = false`), Verifield three `client` rows (USR, Antonescu, Dan;
  the same commissions as its polls).
- 2026-12-01 (agent:opus T-043): **decisions, logged before implementing.**
  - **D-1 Pool and percentile.** *Options:* (a) every house with a value;
    (b) only houses with `N ≥ 3` (the ones that can be graded). *Choice:*
    (b): "among the houses rated" (M-5.1) reads as the houses that receive a
    rating, and a house with one election (Verifield, `pres-2025-r2`, the
    round with the largest common miss) would otherwise move the others'
    percentiles while getting no grade itself. A house outside the pool keeps
    its raw values (status `not_rated`), never a percentile. *Formula:*
    mid-rank, `pct = 100 · (#worse + ½·#tied) / (H − 1)` over the other `H−1`
    houses in the pool; ties within 1e-9 (as M-4.5). With 3 houses the
    values are 0, 25, 50, 75, 100; all tied gives 50 each. A pool of one
    house has no comparison: `insufficient_data` (reason `pool_too_small`).
    The raw value and the pool size are printed next to every percentile.
    Variant P1 (grid below) uses (a).
  - **D-2 Recency weights across elections (M-5.1a).** *Options:* equal;
    exponential in the age of the election; a step (last cycle only).
    *Choice:* `w_E = 2^(−age_E / H)`, `age_E` = years from the election day
    to the most recent election day in the inputs (not today, so the result
    is reproducible), `H = recency_half_life_years = 4` (one parliamentary
    cycle: an election two cycles back weighs a quarter). Each presidential
    round is its own unit (M-1.6, owner decision 2026-11-28), so a
    presidential election with two rounds weighs about twice a parliamentary
    one; stated, not changed. On the MVP data the weights are 0.92–1.00, so
    the choice barely matters yet. Variants R1–R3.
  - **D-3 Direction, scale, and the bias aggregation.** Lower is better for
    accuracy (`ra`, pp), bias (pp) and behaviour (penalty); higher is better
    for transparency (share of items, 0–100) and track record (`N`).
    *Bias (M-5.1b, as on `main`):* per (house, entity) row of
    `build/bayes/bias.csv` with status `ok` or `few_units`:
    `|m_mean| × P(side of m_mean)` (`p_m_positive` if `m_mean > 0`, else
    `p_m_negative`); the raw value is the max over entities. "Others" is not
    in `bias.csv` (T-040 D-5); a two-candidate mirror does not count twice in
    a max. *T-040 follow-up (opposite misses cancel in `mean_E m`, e.g.
    Simion −7 pp `m` in r1, +5 pp in r2).* Options: (a) keep `mean_E m`
    (consistent direction), as M-5.1b says; (b) the mean over elections of
    `|m_{h,E,j}| × P(sign)` per entity, then the max (no cancellation);
    (c) combine the two rounds of one presidential election first (M-1.6
    sensitivity option). *Choice:* (a). *Reasons:* the component is the
    *systematic* bias, i.e. a lean that repeats; the size of the misses in
    each election is already the accuracy component (M-5.1a, 35%), so (b)
    would count the same misses twice; with `τ_b ≈ 1.2` against
    `τ_γ ≈ 3.5`, per-election `m` is mostly the common miss `γ`, so (b) would
    mostly measure which elections a house polled, not the house; (c) does
    not help (−7 and +5 still cancel within one presidential election).
    The per-election misses stay visible in the explanation (the largest
    `|m_{h,E,j}|`). No METHODOLOGY change is needed for (a); (b) is variant B2.
    `few_units` rows (one election) count: one final poll's lean is still a
    deviation against the result, and `P(sign)` discounts its wide interval;
    variant B1 keeps only entities with ≥ 2 units. `b` (net of the common
    miss) is secondary (ADR-0016): it is shown for the entity that drives
    the component, with the shared part `m_mean − b_mean`, and the note
    `bias_mainly_shared_miss` when the shared part is larger than `|b_mean|`
    ("all houses missed together"). A `not_converged` or `insufficient_data`
    row makes the component `insufficient_data` (nothing imputed).
  - **D-4 Behaviour (M-5.1d).** Three penalties, each a rate in [0, 1],
    shown separately; the raw value is their sum over the penalties in the
    basis (lower is better):
    1. `convergence` (M-3.3, T-042): share of the house's evaluated
       (house, election) units with at least one flag on a named entity.
       "Others" counts neither as a flag nor as an evaluated row (owner,
       T-042 Q-4). One unit per (house, election) (M-1.6): the entities of
       one poll are not independent (in round 2 they are mirror images).
    2. `herding` (M-3.4, T-041): the same, with a flag counted only when the
       ratio's 90% interval lies below 1 (`ci90_high < 1`, owner, T-041 Q3).
    3. `party_commissioned`: share of the house's polls (D-5 pool) whose
       `sponsor_type` is `party` or `candidate`, whatever the
       `sponsor_source` (DATA_MODEL §6.11, §8).
    *Evaluability.* *Options:* (i) strict: a penalty with no evaluated unit
    for a house makes the component, and so the score, `insufficient_data`
    (the task's example); (ii) count flags among evaluated units only, so a
    unit that could not be evaluated adds no penalty; (iii) common basis: a
    penalty enters the component only when every house in the pool has at
    least one evaluated unit; otherwise it is left out **for every house**
    (status `not_in_basis`) and its flags are listed in the explanation.
    *Choice:* (iii). *Reasons:* on the MVP data only Sociopol has enough
    polls in one campaign (`pres-2025-r1`) for M-3.3 and M-3.4; (i) would
    leave AtlasIntel and CURS without a score because they published fewer
    polls, and (ii) would penalise the only house that could be checked:
    both make publishing more polls costly, and (ii) also reads "not
    evaluated" as "no flag", which is imputing. (iii) compares every house on
    the same checks and imputes nothing. The party-commissioned penalty is
    always evaluable (`sponsor_type` is required). **This decides whether
    Sociopol's convergence flag enters its grade: an owner question** (OI-1
    in the Outcome); variants H1 = (ii), H2 = (i).
    *Affiliations (§6.5)* are listed in the explanation, not scored, in v1:
    the `client` rows repeat the commissions already in `polls.csv`
    (Verifield), so scoring both would count them twice; `personnel` and
    `other` rows describe a link, not something measured in the polls, and
    are mostly `verified = false`; M-5.1d names only M-3.3, M-3.4 and
    party-commissioned polls. Follow-up for the owner.
  - **D-5 Transparency (M-5.3).** *Polls:* every recorded **headline** poll
    (a survey counts once, M-1.3 OI-3) published **before election day**
    (M-1.7 excludes later ones from M-5), in or out of any window; undated
    polls count and lose the dates item (M-1.3 OI-4 says so). *Items* (0/1
    each, DATA_MODEL §6.11): `sample_size` not empty; `fieldwork_start` and
    `fieldwork_end` not empty; `mode` not empty; `question_wording` not
    empty; `weighting_published`; `moe_published`; `sponsor_source =
    pollster` (a client named only by the media scores 0, `self` scores when
    the pollster says so). *Average:* the house value is the mean over its
    polls of the mean of the 7 items (M-5.3: "the mean over its polls"),
    × 100; the rate of each item is shown. A house with many polls in one
    campaign weighs that campaign more; stated.
  - **D-6 "Elections covered" `N`.** *Options:* elections with a final poll
    (ADR-0010 point 2: "a grade requires at least 3 elections with a final
    poll"); any eligible poll (DATA_MODEL §8 lists distinct `election_id`).
    *Choice:* elections with a final poll (`build/errors/final_polls.csv`),
    for the shrinkage, the grade threshold, the certainty and the track
    record. *Reason:* ADR-0010 is accepted and explicit; a final poll is what
    is measured against the result; one `N` everywhere. Elections with any
    poll are shown (`n_elections_any_poll`; Verifield 3).
  - **D-7 Grade modifiers (±).** None in v1. With 3 houses the percentiles
    move in steps of 25 and every grade is provisional; a modifier would
    suggest a precision the data do not have.
  - **D-8 Missing components.** As the task's default: a component without
    its inputs is `insufficient_data` (no percentile), and a house with any
    such component gets no score (`status = insufficient_data`,
    `grade_status = insufficient_data`). No renormalisation of the weights.
  - **D-9 Accuracy (M-5.1a) and T-034.** *Options:* (a) M-2.6 `ra`, as
    M-5.1a says; (b) `mae_common` (the house's own MAE against the result);
    (c) the M-3.5 campaign summary (`house_summary.csv`). *Choice:* (a).
    *Reasons:* `ra = MAE − median of the other houses' MAE` is built from
    each house's distance **to the official result**; the other houses enter
    only as the difficulty of the election (r2 was hard for everyone), which
    a cross-election average needs. It is not the signed peer reference of
    M-2.5/M-3.2 that ADR-0016 makes secondary (a house closest to the result
    always has the lowest `ra`). (b) mixes easy and hard elections; within
    the 3 rated houses all have the same elections, so it is variant A1.
    (c) has 55 of 72 units `insufficient_data` and no round-2 house verdict,
    so it cannot score every house; its verdict counts (`close`,
    `constant_above`, `constant_below`, `unclear`) go into the explanation
    as the result-anchored campaign context.
  - **D-10 Inputs.** Read only: `build/errors/final_polls.csv`,
    `build/relative/relative_accuracy.csv`, `build/bayes/bias.csv`,
    `build/bayes/house_election_error.csv`, `build/bayes/diagnostics.csv`,
    `build/convergence/flags.csv`, `build/herding/ratios.csv`,
    `build/campaign_accuracy/verdicts.csv`, and `data/registry/`
    (`elections.csv`, `pollsters.csv`, `pollster_affiliations.csv`),
    `data/polls/*/polls.csv`. A missing file stops the command with the
    upstream command to run. `diagnostics.csv` `converged = False` makes the
    bias component `insufficient_data`.
  - **D-11 Provisional and certainty.** `provisional = true` when `N ≤ 3` or
    when no house has `N > 3` (M-5.2); certainty from `N` (3, 6). Grades
    only with `N ≥ 3`; `max_score` = `(N·100 + N0·50)/(N + N0)` is reported
    (75 at `N = 3`).
  - **Sensitivity grid, fixed now, before looking at the trust output** (one
    change at a time from the baseline; `build/trust/sensitivity.csv`, per
    variant and house: raw score, score, grade, change vs baseline):
    R1 equal election weights; R2 half-life 2 years; R3 half-life 8 years;
    A1 accuracy = recency-weighted `mae_common`; B1 bias over entities with
    ≥ 2 units only; B2 bias = max over entities of the mean over elections of
    `|m_{h,E,j}| × P(sign)` (no cancellation); B3 bias from `b` (net of the
    common miss) instead of `m`; H1 behaviour on evaluated units only;
    H2 behaviour strict; P1 pool = every house with a value; W1 equal
    weights (0.2 each).

### Next steps
1. ~~Log decisions D-1 … D-11 and the sensitivity grid.~~ Done.
2. Implement `src/sondaje/trust.py` (reads `build/`), CLI registration.
3. Tests (`tests/test_trust.py`).
4. Run on real data; sensitivity; explanation wording check.
5. Proposed METHODOLOGY text (Log), Follow-ups, Outcome, status `review`.

## Outcome
Filled in when the task moves to `review`.

---
id: T-043
title: Trust score v1
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 4
depends_on: [T-040, T-041, T-042, T-005]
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

## Outcome
Filled in when the task moves to `review`.

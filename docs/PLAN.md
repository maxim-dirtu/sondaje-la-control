# Project Plan

**Last updated:** 2026-12-01 · **Current phase:** 4 (Advanced models & trust score). Phase 4 core tasks T-040 to T-043 are merged (T-041 and T-042 in #37 and #38; T-040 in #44; T-043 in #46), as are the result-first follow-ups T-036 (#43) and T-037 (#45). The follow-up tasks T-044 to T-046 are ready to start. Phases 0–3 (M0–M3) are reached; M4 is reached for the data and not yet shown on the prototype (T-045).

The task files in [tasks/](../tasks/) are the source of truth for status. This
document defines **what** gets built and **in which order**. It does not track
status, so that concurrent agents never conflict on it.

## Goal

An **investigative case study** of Romanian political pollsters: which ones
deviate systematically, toward or against whom, and how much their polls can
be trusted. The findings are **explained simply to the general public**, which
is the top priority ([ADR-0008](decisions/0008-product-positioning.md)). The
methodology is fully published ([METHODOLOGY.md](METHODOLOGY.md)). This is not
a poll aggregator.

## MVP scope ([ADR-0007](decisions/0007-mvp-scope.md))

| Election | ID | Date | Notes |
|---|---|---|---|
| Parliamentary 2024 | `parl-2024-cd` | 2024-12-01 | The Chamber of Deputies list vote is the comparison target |
| Presidential 2025, round 1 | `pres-2025-r1` | 2025-05-04 | |
| Presidential 2025, round 2 | `pres-2025-r2` | 2025-05-18 | |

**Pollsters:** 2–4 popular, transparent houses, chosen by a scorecard (T-006).
**Polls:** full toplines (every option published), with the originals archived.

**Known MVP limitations:** at most 3 (house, election) pairs per house, so
significance results are preliminary. With only 2–4 houses, the market
reference is thin (see I-013). The MVP proves the pipeline, the metrics, and
the visuals; it does not give final verdicts.

## Related work

- **sondajeromania.ro** is a poll **aggregator** (averages, trends, seat
  projections, coalition simulations) with 20+ houses and a simple accuracy
  table (the mean absolute error of each house's last poll, and the candidate
  it "favored"). This project is an **investigation** instead. It measures
  error against the official result and, as secondary context, relative to the
  market (separating house error from industry-wide misses, ADR-0016), looks at the whole campaign rather than only the final poll, adds
  significance and uncertainty, herding/convergence detection, a trust score
  with a certainty level, and full provenance. We take **design inspiration
  only** from it (visual design, design system, UX, light mode; ADR-0009), none
  of its mechanisms. It is also a future discovery source (I-017).
- **gov2-ro/prezenta.roaep.ro:** an open-source downloader for AEP results
  data. Reference for T-010.

## Phases & tasks

Legend: tasks without dependencies inside the same phase can run **in parallel**.
Task files exist for Phases 0–4 (T-030 to T-037 and T-040 to T-046 included).
Later phases are refined into task files when they start.

### Phase 0: Foundations
| ID | Task | Depends on |
|---|---|---|
| T-001 | Define data model & CSV schemas | none |
| T-002 | Python project skeleton (uv, ruff, pytest) | none |
| T-003 | Data validation tooling | T-001, T-002 |
| T-004 | Election, party & alliance registry (MVP elections) | T-001 |
| T-005 | Pollster registry & transparency metadata | T-001 |
| T-006 | Select MVP pollsters (scorecard; needs owner approval) | T-005 |
| T-007 | Schema amendments from Phase 0 follow-ups (incl. "ran on another party's list") | T-003, T-004, T-005 |
| T-008 | Continuous integration: tests, lint, and validation on every PR | T-003 |

**Milestone M0:** schemas are frozen, validation runs, and the MVP pollsters
are approved.

### Phase 1: Data collection (MVP)
| ID | Task | Depends on |
|---|---|---|
| T-010 | Results ingestion from AEP: all 3 MVP elections | T-002, T-003, T-004 |
| T-011 | Poll ingestion toolkit (archive, extraction, double-entry protocol) | T-001, T-002, T-006 |
| T-012 | Polls: AtlasIntel (all 3 elections) | T-011 |
| T-013 | Polls: Sociopol (all 3 elections; media-only sources) | T-011 |
| T-014 | Polls: CURS (all 3 elections) | T-011 |
| T-015 | Polls: Verifield (all 3 elections; campaign house) | T-011 |
| T-016 | Sponsor source: credit M-5.3 "client disclosed" only when the pollster discloses it | T-012–T-015 |
| T-017 | Poll tooling fixes (archive, extract, double-entry-diff) from the collection round | T-011 |
| T-018 | Protocol and data-model clarifications (owner decisions from the collection round) | T-016 |

The selection and its rules are in [ADR-0012](decisions/0012-mvp-pollsters.md).
T-011 committed three demonstration polls (Verifield round 2; Sociopol
round 2 and parliamentary 20–22 Nov 2024). T-013 and T-015 continue those
files and do not collect them again. The protocol is
[POLL_INGESTION.md](POLL_INGESTION.md).

**Milestone M1:** the 3 elections have validated results, and every selected
pollster has validated full-topline polls with archived originals. The four
pollster tasks run in parallel with each other, after T-011.
**Reached 2026-11-27:** 45 polls (AtlasIntel 11, CURS 10, Sociopol 19,
Verifield 5) across the three elections.

### Phase 2: Core metrics
| ID | Task | Depends on |
|---|---|---|
| T-020 | Data preparation pipeline (M-1) | T-002, T-003 |
| T-021 | Error metrics (M-2.1–M-2.4) | T-020 |
| T-022 | Relative house effect & accuracy (M-2.5, M-2.6) | T-021 |
| T-023 | Market average & campaign house effect (M-3.1, M-3.2) | T-020 |
| T-024 | Significance tests (M-4.1–M-4.3) | T-022 |
| T-025 | First analysis report + parameter sensitivity | T-021–T-024, M1 |

**Milestone M2:** a reproducible report compares the MVP pollsters on the 3
elections.
Development can start on synthetic fixtures before M1 is reached.
**Reached 2026-11-28** with [first-analysis.md](reports/first-analysis.md).
Owner decisions on the T-025 findings, which carry over to T-030:
- The market average keeps recency weighting. Where the equal-weight house
  effect differs by more than 2 pp, show it as well.
- There is no ranking across elections until T-043: results are shown per election only.
  T-043 is merged and ends this for the trust score only; the prototype shows it in T-045.
- Aligning total-scope polls to domestic results in M-3 (D-4) is deferred
  until there is more data.

### Phase 3: Internal prototype & UX
| ID | Task | Depends on |
|---|---|---|
| T-030 | Prototype dashboard on real data (leaderboard, house × party heatmap, pollster card, timeline), **applying the post-mock-up decisions**: 28-day window, balanced card lead, provisional grades, notices for post-vote and unverified polls, and a source link (original + archived copy) on every number (I-019) | T-025, T-031 |
| T-031 | UX concept & design references (storyboards, wireframes, visual language) in [docs/ux/](ux/); mock-ups at [docs/ux/mockups/index.html](ux/mockups/index.html) | none: **can start now** |
| T-032 | Shareable URLs and the share/export/embed UX concept (ADR-0013); runs in parallel with T-030 | T-031 |
| T-033 | Visual summaries on the prototype, from the owner's feedback on T-030: a home page with 3–5 key findings, a headline number and one-line conclusion per pollster card, an accuracy chart per election, simpler heatmap colours, a plain-language conclusion on every screen, the heatmap default `campanie`, the Romanian routes of [ADR-0015](decisions/0015-romanian-url-keywords.md), and a 44 px ↗ touch target | T-030, T-032 |
| T-034 | Result-anchored campaign accuracy: every campaign poll's signed deviation from the official result, a recency-weighted and direction-consistency summary per house, the common miss across houses, and a verdict category per house × election × entity; adds a METHODOLOGY section | T-020, T-021 |
| T-035 | Result-first redesign of the prototype: pollster page with a grid of every poll against the result and one plain verdict per party, home findings including the common miss, election page over time; comparison with other houses moves to a secondary section | T-033, T-034 |
| T-036 | Campaign accuracy follow-ups (M-3.5): the per-poll category (above / below / close) stored in `build/campaign_accuracy/` so the site only reads it; a parameter sensitivity report (which per-house verdicts flip); a check of AtlasIntel's target scopes in `pres-2025-r1` | T-034 |
| T-037 | Refresh or supersede the T-031 mock-ups (recommended: mark the peer-first ones superseded, with a link to the prototype and `docs/ux/prototype.md`) | T-035 |

T-030 and T-032 are merged (2026-11-29). The owner explored the T-030
prototype and asked for more charts and faster conclusions, which is T-033.

**The result-first redesign follows [ADR-0016](decisions/0016-official-result-as-primary-reference.md)
(2026-11-30).** After reviewing T-033, the owner rejected the lead framing that
compares each house with the *other houses* (it shows who differs from the
group, not who is wrong). The official result becomes the primary reference and
the comparison with other houses becomes secondary context. T-034 builds the
numbers and T-035 the screens. **T-034 and T-035 are merged (#40, #41,
2026-11-30)** and the owner approved both; the follow-ups they left are now
[T-036](../tasks/T-036-campaign-accuracy-categories-and-sensitivity.md) (stored
per-poll categories, M-3.5 sensitivity, AtlasIntel target scopes) and
[T-037](../tasks/T-037-refresh-or-supersede-t031-mockups.md) (the T-031
mock-ups). M-4.4's bias term `b` is net of the common miss, so it is
peer-relative as written; the owner chose (Q7, 2026-12-01) to keep the model and
report `m = b + γ`, the house's error against the result, as the primary output
of the Bayesian model (T-040), with `b` as context. T-040 and the result-anchored
trust score (T-043) are merged (Phase 4).

**Milestone M3:** the owner can explore every metric visually, through the UX
concept. **Reached 2026-11-30:** T-030, T-032 and T-033 are merged and the
owner reviewed the prototype. The result-first redesign (T-034, T-035, merged)
refined it; its follow-ups are T-036 and T-037.

### Phase 4: Advanced models & trust score
| ID | Task | Depends on |
|---|---|---|
| T-040 | Hierarchical Bayesian bias model (M-4.4). Primary output `m = b + γ`, the house's error against the result; `b` (net of the common miss) is secondary (owner decision Q7, ADR-0016) | T-022 |
| T-041 | Herding detection (M-3.4) | T-020 |
| T-042 | Convergence flag + calibration (M-3.3) | T-023 |
| T-043 | Trust score v1 (M-5). Result-anchored first; peer metrics are secondary inputs ([ADR-0016](decisions/0016-official-result-as-primary-reference.md)) | T-040, T-041, T-042, T-005 |
| T-044 | Pipeline runner: `sondaje pipeline` runs every command that writes to `build/` in dependency order (the `trust` command needs six others first) and stops at the first failure; the site uses the same list | T-043 |
| T-045 | Grades and pooled bias in the prototype: the T-043 provisional grades, certainty and explanations, and the T-040 pooled `m` (`b` secondary); lifts the cross-election restriction for the trust score; grades labelled provisional and internal | T-044, T-043, T-040 |
| T-046 | Phase 4 in the first-analysis report (bias model, convergence, herding, trust score, with sensitivity), and the herding and convergence flags on the prototype | T-045 |

The four core tasks write tables to `build/` through `sondaje` subcommands, so
the prototype can read them. Each reports "insufficient data" explicitly where
the 3-election MVP dataset cannot support an estimate. Task files:
[T-040](../tasks/T-040-bayesian-bias-model.md),
[T-041](../tasks/T-041-herding-detection.md),
[T-042](../tasks/T-042-convergence-and-calibration.md),
[T-043](../tasks/T-043-trust-score-v1.md); follow-ups:
[T-044](../tasks/T-044-pipeline-runner.md),
[T-045](../tasks/T-045-grades-and-pooled-bias-in-prototype.md),
[T-046](../tasks/T-046-phase4-report-and-behaviour-flags.md).

**Status (2026-12-01).** T-040 to T-043 are merged. On the MVP data every
estimate is preliminary: Verifield has "no grade yet" (a final poll in one
election), and AtlasIntel, Sociopol and CURS have provisional grades (certainty
medium, maximum score 75, owner decisions OI-1 to OI-3 in the T-043 Log). The
grades exist only in `build/trust/` and are not on the prototype yet (T-045).
Convergence and herding are evaluable for one house only (Sociopol,
`pres-2025-r1`). T-044 to T-046 collect the follow-ups of T-036 to T-043 that
need work; the T-044 to T-046 chain is sequential because T-045 and T-046 both
change the site pages and T-045 reads the list that T-044 owns. Phase 5 is not
started.

**Unassigned follow-ups** (from T-036 to T-043; no task yet, the coordinator
assigns an ID when one is needed):
- Coordinator chores, done in a `T-000` PR when the time comes: give the draft
  ADRs a number when merging (`draft-bayes-exact-engine.md`, which also amends
  the M-4.4 line of ADR-0005; `draft-static-site-from-build.md`); update the
  `deff` tunable row of METHODOLOGY ("literature; T-040 kept 1.5, sensitivity
  1.0 and 2.0: no change of sign"); add the M-3.3 tunable rows
  `final_measure`, `min_early_polls`, `early_regimes`.
- Model refinements that change METHODOLOGY, for a later version of M-4.4 and
  only if the data call for them: a scale per entity size for `τ_b`, `τ_γ` and
  `τ_ε` (proportional to `sqrt(r̄(1−r̄))`); counting a two-candidate round once
  in the shared scales.
- A herding test pooled across elections (`Σ df·ratio ~ χ²(Σ df)`): useful only
  when houses have several elections with few polls each, not with three.
- **M-5.4 weight validation** waits for more elections (T-061); there is no
  task until then, and the M-5.1 weights stay as defaults.
- Open owner question Q8 (the `τ_ε` term of M-4.4).
- Decided against, not tasks: a band for every poll row and the reclassification
  of AtlasIntel's 2025-04-13 poll (T-036); a tie band for percentiles and
  scoring affiliations (T-043).

**Milestone M4:** every pollster has a grade, a certainty level, and an
explanation.

### Phase 5: Public website
| ID | Task | Depends on |
|---|---|---|
| T-050 | ADR: public web stack & hosting. It must serve crawlable per-page social metadata and preview images generated from `build/` (ADR-0013), and settle Q6 | M3, T-032 |
| T-051 | Romanian UX copy guidelines & methodology page | T-043 |
| T-052 | Build the public site | T-050, T-051 |
| T-053 | Right-of-reply process for pollsters | T-043 |
| T-054 | Legal/wording review before launch, including share images, captions and reuse terms | T-051, T-053, T-057 |
| T-055 | Share-ready pages: canonical URLs, Open Graph metadata and preview images, share actions (I-020, I-021) | T-052 |
| T-056 | Journalist toolkit: PNG/SVG and CSV exports with attribution; interactive embeds later (I-022) | T-052 |
| T-057 | "Pentru jurnaliști" page: reuse terms (ADR-0014), how to cite, corrections/versioning policy (I-023) | T-051 |
| T-058 | Measuring shares and reuse, by the method chosen in Q6 (I-024) | T-050, T-055 |

Sharing and embeds go live only at launch, after T-053 and T-054 ([ADR-0013](decisions/0013-distribution-and-reuse.md)).

**Milestone M5:** public launch.

### Phase 6: Scale & expansion
This phase is designed after the MVP. It solves the *quantity* problem: more
pollsters, more elections, and less manual work.

| ID | Task | Depends on |
|---|---|---|
| T-060 | Adjusted poll feature (M-6) | T-040, T-052 |
| T-061 | Backfill elections: EP 2024, Presidential 2024 R1, then 2014–2020 | M1 |
| T-062 | Local elections (selected races) | M1 |
| T-063 | Ongoing ingestion of new polls | T-052 |
| T-064 | Extend coverage to all active pollsters | M1 |
| T-065 | Automated discovery & extraction (RSS, LLM-assisted, sondajeromania.ro scraping per I-017, all with verification) | T-011 |

## Open questions (owner)

| # | Question | Blocks |
|---|---|---|
| Q1 | Public project/brand name and domain | T-052 |
| Q2 | ~~License for code and data~~ Answered 2026-11-29: MIT for code, CC BY 4.0 for data and graphics (ADR-0014) | none |
| Q3 | Confirm proposed ADRs 0003–0006 | none (they are working defaults) |
| Q4 | Publish pollster grades by name from day one, or only after the right-of-reply period? | T-053 |
| Q5 | ~~Approve the MVP pollster selection~~ Answered 2026-11-22: ADR-0012 | none |
| Q6 | How to measure shares and reuse: full analytics with a consent banner, cookieless aggregate counts, or none? To decide with T-050 | T-058 |
| Q7 | ~~What does the Bayesian bias model (M-4.4) report as the result-anchored quantity?~~ Answered 2026-12-01: `m = b + γ` as the primary output, `b` as context (option 1, T-040 Log) | T-040, T-043 |
| Q8 | Keep the non-sampling error term `τ_ε` (T-040 D-7) as part of the default M-4.4, or return to M-4.4 as first written (`--tau-eps-prior off`)? T-040 and T-043 are merged with `τ_ε` on, and no answer is recorded; the Log of T-040 says which results change | none (T-045 shows the model as it is) |

# Project Plan

**Last updated:** 2026-12-02 · **Current phase:** 5 (Public website), starting 2026-12-03, with the first backfill (T-061, Phase 6) in parallel. Phase 4 is complete: T-040 to T-046 are merged (the last three in #49, #50 and #51); its tidy-up T-047 is ready. Milestones M0 to M4 are reached.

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
Task files exist for Phases 0–5 (T-030 to T-037, T-040 to T-047 and T-050 to
T-059 included) and for T-061. Other Phase 6 tasks are refined into task files
when they start.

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
| T-047 | Phase 4 tidy-up: `--output` defaults to `build/` in every metric command, `sondaje pipeline --with-sensitivity` so the committed report regenerates from a clean checkout, a faster test suite | T-046 |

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

**Status (2026-12-02): Phase 4 complete.** T-040 to T-046 are merged. On the
MVP data every estimate is preliminary:
- AtlasIntel, Sociopol and CURS have provisional grades (certainty medium,
  maximum score 75, owner decisions OI-1 to OI-3 in the T-043 Log);
- Verifield has "no grade yet" (a final poll in one election);
- convergence and herding are evaluable for one house only (Sociopol,
  `pres-2025-r1`).

`sondaje pipeline` builds every table in order (T-044). The prototype shows
the grades, the pooled `m`, and the herding and convergence flags (T-045,
T-046). The first-analysis report covers Phase 4 (§9 to §12). Owner decisions
on these tasks:
- `sondaje site` runs all 11 steps;
- "transparency" is no longer listed as unavailable;
- the leaderboard headline stays "per election";
- the `campaign_days` 60/180 variants stay in the §7 grid;
- the report reads the prior-sensitivity table from `build/`;
- "semnal" is the term on the internal prototype only.
All are in the task Logs.

**Follow-ups of T-036 to T-046, as decided by the coordinator on 2026-12-02:**
- **Done in T-000 (#52):** ADR-0017 (static site from `build/`) and ADR-0018
  (exact bias model, amending ADR-0005) are numbered. METHODOLOGY's tunable
  table has the `deff` row, the M-3.3 rows (`final_measure`,
  `min_early_polls`, `early_regimes`) and the `campaign_days` sensitivity.
- **T-047:** `--output` defaults; `pipeline --with-sensitivity` (a
  reproducible report); a faster test suite.
- **Into Phase 5:**
  - pooled single-finding pages and the per-election `m` on the card go to
    T-052;
  - every draft Romanian string, the pooled-identity label and the public
    flag term go to T-051.
- **Deferred until more elections (T-061 and the tasks after it); no task
  yet:**
  - a scale per entity size for `τ_b`, `τ_γ` and `τ_ε`, and counting a
    two-candidate round once in the shared scales (a later M-4.4);
  - a herding test pooled across elections;
  - M-5.4 weight validation (the M-5.1 weights stay as defaults).
- **Decided against, not tasks:**
  - a band for every poll row, and the reclassification of AtlasIntel's
    2025-04-13 poll (T-036);
  - a tie band for percentiles, and scoring affiliations (T-043);
  - a `detail` column in `trust/explanations.csv`, `--steps` / `--skip` on
    the pipeline, and a CI job that runs the pipeline (T-044 to T-046).

**Milestone M4:** every pollster has a grade, a certainty level, and an
explanation. **Reached 2026-12-02** on the MVP data (T-043, T-045): three
provisional grades, and "no grade yet" with its reason for Verifield.

### Phase 5: Public website
| ID | Task | Depends on |
|---|---|---|
| T-050 | ADR: public web stack, hosting, deployment, pre-launch mode, image renderer, and measurement by Q6, with a spike that renders share images on Windows and Linux | none (M3, T-032 done) |
| T-051 | Romanian copy guidelines, every site string reviewed, the public methodology page, and one excluded-words file for tests and CI | T-043 |
| T-052 | Build the public site: one generator with pre-launch and public modes, every route (including the pooled findings), reply rendering, notice pages for retired URLs, licences, accessibility and performance, and a deploy workflow with a pre-launch preview | T-050, T-051, T-053 |
| T-053 | Right-of-reply process: the procedure, the Romanian letters (checked by T-054's wording checks), the public reply record with the notified data version and a findings snapshot, and a check of a build against the last notice | T-043 |
| T-054 | Pre-launch wording and risk review (no lawyer): an automated scan of every generated text and image, a checklist per page and image type, a risk register (each risk with a mitigation the project controls, or accepted by the owner), an independent adversarial review by a second model, and the owner's written sign-off on the reviewed release (commit and `data_version`); findings applied | T-051, T-053, T-055, T-056, T-057, T-058 |
| T-055 | Share-ready pages: a preview contract per metric (reference, scope, uncertainty; result-first per ADR-0016), Open Graph metadata, `og.png` previews, share actions (public mode only), CI checks (I-020, I-021) | T-052 |
| T-056 | Journalist toolkit: PNG/SVG and CSV exports with caveats and attribution, and the `/date/` page from an explicit allowlist; interactive embeds later (I-022) | T-052, T-055 |
| T-057 | "Pentru jurnaliști" page: reuse terms (ADR-0014), how to cite, corrections and versioning, a public changelog (I-023) | T-050, T-051, T-052, T-053 |
| T-058 | Measuring visits, shares and reuse with host-level aggregate counts only (Q6), and the privacy note (I-024) | T-050, T-055 |
| T-059 | Go-live: preconditions (Q1 name and domain, right-of-reply period ended, the owner's sign-off (T-054) on the launched release), the mode switch, live checks, a tested way back to pre-launch | T-054, T-056, T-057, T-058 |
| T-071 | Percentile ranking in a small pool of houses: options as sensitivity variants, before/after grades, a draft ADR (the notices wait for it; owner, 2026-12-07) | T-070 |

Sharing and embeds go live only at launch, after T-053 and T-054 ([ADR-0013](decisions/0013-distribution-and-reuse.md)).

**Owner decisions for Phase 5 (2026-12-02):**
- **Q4:** grades are published by name at launch, labelled provisional, after
  the right-of-reply period. ADR-0010 stands.
- **Q6:** host-level aggregate counts only (no script, no cookies, no
  banner).
- **Hosting:** free tier, the host chosen by T-050 (it must support 301s and
  headers).
- **Q1:** "Sondaje la Control" is the working name; the name and domain are
  decided before T-059.
- **Legal (revised 2026-12-02, afternoon): no lawyer.** This replaces the
  earlier decision that a Romanian lawyer reviews before launch. T-054 is the
  pre-launch gate instead: an automated scan, checklists, a risk register in
  which every risk has a mitigation the project controls or is accepted by
  the owner, an independent adversarial review by a second model, and the
  owner's written sign-off on the reviewed release. The agents give no legal
  advice.
- **Parallel work:** at most **2 task agents at once**, so one site or docs
  slot and one data slot. The backfill (T-061) runs in the data slot. (On
  2026-12-07 the owner asked for a third agent while away: T-055 and T-057
  ran in parallel with T-070.)
- **Contact (2026-12-07, PR #68):** a project email address as well as the
  repository's GitHub issues. Until the owner sends the address, the
  journalists page shows the issues only.

**Execution order.**
- **Site slot:**
  1. T-047 (tidy-up, short; first, so that T-061 builds its scope switch on
     it)
  2. T-050 (the ADR and spike)
  3. T-051 (copy)
  4. T-053 (right of reply), then T-054 stage 1 (the wording checks of the
     letters, so that the notices can go out once the preview is online)
  5. T-052 (the site and its pre-launch preview)
  6. T-057
  7. T-055
  8. T-056
  9. T-058
  10. T-054 (it waits in review for the owner's sign-off)
  11. T-059
- **Data slot:**
  - T-061 (done, #56): the registry, results and inventory, then the
    analysis-scope switch after T-047.
  - Then one poll-collection task per house, from T-061's inventory (owner,
    2026-12-02), in this order: T-066 CURS, T-067 AtlasIntel, T-068
    Verifield, T-069 Sociopol.
  - Then T-070 (done, #67), which brings `ep-2024` and `pres-2024-r1` into
    the analysis and implements ADR-0020 (Option D, adopted by the owner on
    2026-12-02).
  - Then T-071 (the percentile ranking in a small pool; owner, 2026-12-07),
    and the step that switches the default once the owner approves its ADR.

**Owner actions on the path:**
1. Create the host account from `docs/deploy.md`, after T-050 and before
   T-052 deploys.
2. Send the right-of-reply notices as soon as T-053's letters pass the T-054
   wording checks (scan and adversarial review of the letters), the
   pre-launch preview (T-052) is online, and the grades are settled: T-070
   is merged, and the T-071 ranking decision is approved and in the build
   (decision points below).
3. Decide the name and domain (Q1) before T-059.
4. Sign off in writing the release that T-054 reviewed (its commit and
   `data_version`), after reading the risk register and the adversarial
   review's findings.

**Decision point after T-061: decided by the owner on 2026-12-02.** The
right-of-reply notices and the launch wait for the build that includes T-070,
so that the houses are notified once, about the grades that go live. The
backfill elections would change the grades, and every deploy compares the
build with the last notified snapshot (T-053), so a changed grade after the
notices would need a new notice and a new 14-day period. If T-070 runs late
compared with the T-052 preview, the coordinator asks the owner again before
holding the notices.

**Decision on the T-070 build (owner, 2026-12-07, PR #67):** the notices do
**not** go out on the T-070 build. With the backfill, CURS went F → D and
Sociopol D → F on a 0.21 pp difference in one election, because a component
ranked among three houses can only score 0, 50 or 100. T-071 examines that
ranking and drafts an ADR; the notices wait until the owner has approved it
and the chosen rule is in the build.

**Milestone M5:** public launch.

### Phase 6: Scale & expansion
This phase is designed after the MVP. It solves the *quantity* problem: more
pollsters, more elections, and less manual work.

| ID | Task | Depends on |
|---|---|---|
| T-060 | Adjusted poll feature (M-6) | T-040, T-052 |
| T-061 | Backfill elections. Part 1 ([task file](../tasks/T-061-backfill-ep2024-pres2024r1.md)): an analysis-scope switch, then the EP 2024 and Presidential 2024 R1 registry rows and results, the 4 houses' poll coverage, and a draft ADR on the annulled round. It runs in parallel with Phase 5 (owner, 2026-12-02). Then the per-house poll tasks, the analysis step, and later 2014–2020 | M1 |
| T-062 | Local elections (selected races) | M1 |
| T-063 | Ongoing ingestion of new polls | T-052 |
| T-064 | Extend coverage to all active pollsters | M1 |
| T-065 | Automated discovery & extraction (RSS, LLM-assisted, sondajeromania.ro scraping per I-017, all with verification) | T-011 |
| T-066 | Polls: CURS, EP 2024 and Presidential 2024 R1 (backfill) | T-061 |
| T-067 | Polls: AtlasIntel, Presidential 2024 R1 and its one EP 2024 poll (backfill) | T-061 |
| T-068 | Polls: Verifield, Presidential 2024 R1 (backfill) | T-061 |
| T-069 | Polls: Sociopol, EP 2024 and Presidential 2024 R1 (backfill) | T-061 |
| T-070 | Backfill part 2: EP 2024 and Presidential 2024 R1 into the analysis, the annulled round outside the grades ([ADR-0020](decisions/0020-annulled-election-in-analysis.md)), a sensitivity run, notices | T-066, T-067, T-068, T-069 |

## Open questions (owner)

| # | Question | Blocks |
|---|---|---|
| Q1 | Public project/brand name and domain. Working name "Sondaje la Control" (owner, 2026-12-02); to decide before the launch | T-059 |
| Q2 | ~~License for code and data~~ Answered 2026-11-29: MIT for code, CC BY 4.0 for data and graphics (ADR-0014) | none |
| Q3 | Confirm proposed ADRs 0003–0006 | none (they are working defaults) |
| Q4 | ~~Publish pollster grades by name from day one, or only after the right-of-reply period?~~ Answered 2026-12-02: by name at launch, labelled provisional, after the right-of-reply period (T-053); ADR-0010 stands | none |
| Q5 | ~~Approve the MVP pollster selection~~ Answered 2026-11-22: ADR-0012 | none |
| Q6 | ~~How to measure shares and reuse: full analytics with a consent banner, cookieless aggregate counts, or none?~~ Answered 2026-12-02: host-level aggregate counts only (no script, no cookies, no banner); T-050 checks what the host offers | none |
| Q7 | ~~What does the Bayesian bias model (M-4.4) report as the result-anchored quantity?~~ Answered 2026-12-01: `m = b + γ` as the primary output, `b` as context (option 1, T-040 Log) | T-040, T-043 |
| Q8 | ~~Keep the non-sampling error term `τ_ε` (T-040 D-7) in M-4.4?~~ Answered 2026-12-01: keep it (owner, PR #44; T-040 Log) | none |

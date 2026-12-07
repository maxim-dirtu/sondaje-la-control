---
id: T-070
title: "Backfill, part 2: bring EP 2024 and Presidential 2024 R1 into the analysis (ADR-0020)"
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 6
depends_on: [T-066, T-067, T-068, T-069]
owner: agent (claude-opus)
branch: task/T-070-backfill-into-analysis
methodology: [M-1, M-5.1, M-5.2, M-5.5]
created: 2026-12-02
updated: 2026-12-07
---

## Goal
`ep-2024` and `pres-2024-r1` enter the analysis, the annulled round is
treated as [ADR-0020](../docs/decisions/0020-annulled-election-in-analysis.md)
decides (Option D), and every output, test and the committed report are
updated. The right-of-reply notices go out on the build that includes this
task (owner, 2026-12-02), so its grades are the ones the houses are notified
about.

## Context
- **ADR-0020, Option D (owner, 2026-12-02):**
  - the annulled round enters every descriptive metric (M-2, M-3, M-4 per
    election) and its election page, with a notice: annulled by the
    Constitutional Court (decision 32/2024), and the reference is the official
    count of the votes cast;
  - it does not count for grades: a second scope list
    `graded_elections ⊆ analysis_elections`; every M-5 input (`N`, the M-5.1a
    average, the M-4.4 fit feeding M-5.1b, the M-5.1d rates) uses
    `graded_elections`;
  - a `trust` sensitivity variant adds the round to `graded_elections`, and
    the report shows how each grade, score and certainty level moves;
  - `prep` carries `elections.status` to the exports and pages.
- **Expected effect:** only `ep-2024` adds to `N`, for CURS and Sociopol
  (their final polls ended 10 and 18 days before the vote). AtlasIntel's only
  EP poll ended 61 days out; Verifield has none. Check, do not assume.
- **The scope switch** is `MethodologyConfig.analysis_elections`
  (`src/sondaje/config.py`, default `MVP_ELECTIONS`; T-061). Every reader that
  honours it is listed in the T-061 Log.
- **Stale inventory rows** (T-061 Follow-ups): before T-061, the poll tasks
  recorded the 2024 presidential publications as `excluded` /
  `out_of_scope` with an empty `election_id` (atlasintel row 4, sociopol rows
  12–19, verifield rows 10–13). T-066 to T-069 added proper rows for the same
  URLs. Drop or re-point the stale rows here, since the report's coverage
  table changes in this task anyway; sociopol row 19 (the annulled round 2)
  stays `out_of_scope`.
- **Parallel site work:** this task changes numbers that Phase 5 pages show,
  and the election-page notice is public copy. Romanian strings go into the
  locale files under the T-051 guidelines if T-051 is merged (ADR-0003
  otherwise). If T-052 is not merged yet, the notice's slot spec goes into
  this task's Outcome for T-052. Rebase on `main` often.
- **Right of reply (T-053):** if T-053's snapshot comparison exists, run it and
  list the changes against the last notified snapshot (expected: none
  notified yet).

## Scope
**In:**
- `analysis_elections` gains `ep-2024` and `pres-2024-r1`; a new
  `graded_elections` (default: `analysis_elections` minus `pres-2024-r1`) and
  the M-5 inputs filtered on it.
- The `trust` sensitivity variant with the round graded, and its report
  section.
- `prep` carries `elections.status`; the notice on the election page and in
  the exports (locale keys and template slot, or the slot spec for T-052).
- The stale inventory rows above.
- METHODOLOGY (shared file, **allowed for this task**): M-5.2 and M-5.5 for
  `graded_elections`, and the tunable-parameters rows for
  `analysis_elections` and `graded_elections`. AGENTS.md §8 (shared file,
  **allowed**, one sentence): new elections stay out of every output until
  listed in `analysis_elections`.
- Tests that pin real-data outputs, and the committed report
  (`docs/reports/first-analysis.md`, regenerated with
  `pipeline --with-sensitivity` then `report --summary`).
- Entity colours for the new entities (R-33 warnings), from the parties'
  official identity where available (T-061 Follow-ups).

**Out:**
- New polls (T-066 to T-069), elections from 2014 to 2020, and any change to
  the M-5 weights or thresholds.
- Sending notices (the owner's, T-053).

## Decisions the task must make and log
1. **The name and place of `graded_elections`,** next to
   `analysis_elections`.
2. **How the notice reads** in the exports (a column, a caveat row, or both).
3. **Whether any grade change is large enough** to be flagged for the owner
   before the notices go out (list every change of grade, score and
   certainty against the MVP-only build).

## Acceptance criteria
- [x] `pres-2024-r1` appears in every descriptive output and never in a M-5
      input; a test proves both.
- [x] The sensitivity variant runs and the report shows it next to the
      default.
- [x] A table in the Log compares every house's grade, score and certainty
      before and after (MVP-only build against this build).
- [x] The stale inventory rows are resolved; `uv run sondaje validate
      --against main` passes.
- [x] The committed report regenerates byte-for-byte from a clean `build/`.
- [x] `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .`
      pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **T-056 (exports):** every export that contains an annulled election keeps
  the `election_status` column (as `prep` now writes it) and adds the caveat
  line `caveat_band.annulled` to its caveat band (Decision 2 below).
- **M-5.1b and candidates in "others":** a candidate that a house's final poll
  does not name falls into "others", which M-4.4 does not model, so that
  house escapes M-5.1b for the candidate's miss. In `pres-2024-r1` CURS and
  Sociopol did not name Călin Georgescu (their "others" 7% and 3% against
  23.1%), AtlasIntel and Verifield did (8.1%, 10.6% against 21.0%): under
  variant G1 his `m̄` (−10.3 pp) sets AtlasIntel's M-5.1b. Out of the grades
  today (ADR-0020); a methodology question if the round, or any round with
  an unnamed major candidate, is ever graded.
- **Site, pooled `m̄` and the grade use two fits:** the pooled pages and the
  card's pooled table read `build/bayes/` (every analysed election, the
  annulled round included, ADR-0020 point 1); the grade's M-5.1b and its
  explanation read `build/bayes/graded/`. For an entity the annulled round
  touches (for example PSD via Marcel Ciolacu) the two `m̄` differ. The card
  could say which one the grade uses.
- **Entity colours** (R-33): the 10 ep-2024 entities and `mircea-geoana`,
  `cristian-diaconescu`, `calin-georgescu` stay empty (see the Log); a source
  for the official visual identity of `psd-pnl` and `alianta-aur` would
  colour the two largest ep-2024 entities.
- **`preliminary` flags:** `PRELIMINARY_MAX_ELECTIONS = 3` now makes the
  convergence rows (5 elections in the data) and 3 of 60 bias rows not
  `preliminary`, while the site still says every result is preliminary
  (`s_sure_limits`). Decide the rule for more than 3 elections.
- **METHODOLOGY M-4.4 sensitivity sentence** still gives the MVP numbers
  ("20 instead of 9 `m` intervals"); with the backfill it is 39 instead of 20
  `m` and 14 instead of 0 `b` (report section 9).
- **docs/ux/site.md route counts** describe the MVP build (187 HTML files);
  this build has 327 HTML pages (prelaunch).
- **`sondaje archive`** links every inventory row of a URL, also rows of
  another election (T-067 to T-069 tool notes); now that the stale rows are
  gone the risk is smaller, but the tool could link only rows of the same
  `election_id`.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created after T-061 (owner approval,
  2026-12-02). Owner decisions: ADR-0020 Option D for the annulled round; the
  backfill keeps the 120-day collection window; **the right-of-reply notices
  and the launch wait for this task** (decision point after T-061). Model:
  Opus (grade eligibility, sensitivity statistics, public notice wording).
- 2026-12-07 (agent, claude-opus): picked up; worktree
  `E:\Projects\sondaje-wt\T-070`, branch `task/T-070-backfill-into-analysis`
  from `origin/main` 91137fc (T-052, T-066 to T-069 merged). **Plan:**
  1. MVP-only baseline: `pipeline --with-sensitivity --site` at 91137fc into
     `build/mvp-baseline/` (kept, git-ignored) for the before/after table.
  2. Config: `graded_elections` next to `analysis_elections`
     (`MethodologyConfig`, helper `in_graded`), `ep-2024` and
     `pres-2024-r1` added to the analysis scope; test fixtures and
     `real_scope()` follow.
  3. Grades on `graded_elections`: `bayes` also fits the graded elections only
     (`build/bayes/graded/`); `trust` filters every M-5 input on
     `graded_elections` (final polls, `ra`, flags, polls, registry, verdicts)
     and reads the graded fit; the report's trust section does the same.
  4. Sensitivity variant `G1` (the annulled round graded: the inputs on
     `analysis_elections`, the fit on every analysis election), with `N` and
     certainty in `sensitivity.csv`; report section 12 shows it.
  5. `prep` carries `election_status` (polls and rows); the notice in the
     exports and on the election page (locale keys, template slot).
  6. Stale inventory rows (atlasintel 4, sociopol 12-18 dropped or
     re-pointed; sociopol 19 stays `out_of_scope`; verifield 10-13).
  7. Entity colours (R-33) from official identities where sourced.
  8. Tests (descriptive in, M-5 out; variant), real-data pins, committed
     report regenerated; METHODOLOGY (M-5.2, M-5.5, tunable parameters) and
     AGENTS.md §8.
  9. Before/after table, `reply-check`, wording-scan, site-check (both
     modes), all checks; Outcome.
- 2026-12-07, **MVP-only baseline** (step 1): `uv run sondaje pipeline
  --with-sensitivity --build-dir build/mvp-baseline --site` at 91137fc, before
  any change: 14 steps ok, 127 s. Kept in `build/mvp-baseline/` (git-ignored).
- 2026-12-07, **Decision 1: `graded_elections`.** A second tuple on
  `MethodologyConfig`, next to `analysis_elections` (`src/sondaje/config.py`),
  with the helper `config.in_graded(id)` (in the analysis scope **and** in the
  list). Defaults: `ANALYSIS_ELECTIONS = MVP + (ep-2024, pres-2024-r1)` and
  `GRADED_ELECTIONS = MVP + (ep-2024,)`; `None` means "every analysed
  election" (the test suite's default, `tests/conftest.py`; `real_scope()`
  restores both real defaults). Why an inclusion list, not a rule on
  `elections.status`: the ADR asks for a list; it keeps the analysis choice
  out of the registry (as T-061 decided for `analysis_elections`); and a new
  election stays out of the grades until someone lists it, the safe default.
  Only the intersection with the analysis scope counts, so no ⊆ check that
  would break a narrower `analysis_elections`.
- 2026-12-07, **where the scope applies.**
  - `sondaje bayes` fits M-4.4 twice when an analysed election is not graded:
    `build/bayes/` (every analysed election, descriptive, section 9, the
    site) and `build/bayes/graded/` (the graded elections only; the fit whose
    `m̄` feeds M-5.1b). Same priors and checks; about 7 s more.
  - `sondaje trust` (`scoped_inputs`) restricts **every** input to
    `graded_elections`: final polls (`N`, M-5.1e), M-2.6 `ra` (M-5.1a), the
    per-election `m` and the graded fit (M-5.1b), the M-3.3/M-3.4 units and
    the polls of M-5.1c and M-5.1d, the verdicts (context) and the registry
    (recency weights). ADR-0020 names `N`, M-5.1a, M-4.4 and M-5.1d; M-5.1c is
    included because the ADR's rule is "every M-5 input". Effect: AtlasIntel's
    only ep-2024 poll (61 days out, no final poll) now counts in M-5.1c
    (75.0 → 73.0% of items).
  - `TrustInputs.every_election` holds the same inputs on every analysed
    election with the fit on all of them: the variant **G1** (`SCOPE_VARIANT`)
    of `sensitivity.csv`, which gains `n_elections`, `baseline_n_elections`,
    `certainty`, `baseline_certainty` (appended columns). The report's section
    12 builds the same inputs in memory (`report_phase4.compute_phase4`).
  - `settings.csv` gains `graded_elections` and `weights_validated`.
- 2026-12-07, **checked, not assumed:** only `ep-2024` adds to `N`, for CURS
  (final poll 23–30 May, 10 days out) and Sociopol (17–22 May, 18 days).
  AtlasIntel's ep-2024 poll ended 61 days out (no final poll; N stays 3);
  Verifield has no ep-2024 poll (N stays 1). Under G1, `pres-2024-r1` adds one
  election to all four houses (final polls 2, 19, 16 and 3 days out).
- 2026-12-07, **Decision 4 (needed by the data): every grade stays
  provisional.** The T-043 rule labelled a grade provisional when `N ≤ 3` or
  when every house has `N ≤ 3`; CURS and Sociopol now have `N = 4`, so their
  grades would have lost "provizorie" (the site would print "Notă D", and the
  letters `grade.label_final`). That contradicts ADR-0007/ADR-0010 and the
  brief, and no decision defines a final grade. Added
  `TrustSettings.weights_validated = False` (M-5.4: the weights are not
  validated out of sample): until it is true, every grade is provisional.
  No weight or grade threshold changes. The explanation note and the site
  copy (`explain.provisional_unvalidated`, `s_grade_limits`,
  `why_no_overall`) now say why. **Flagged for the owner** (Open questions).
- 2026-12-07, **`prep` carries `elections.status`** as `election_status`, the
  last column of `polls.csv` and `rows.csv` (`held` / `annulled`).
- 2026-12-07, **Decision 2: the notice in the exports — both.** The only
  exports today are the build CSVs (T-056 has not started): they get the
  machine-readable column `election_status`, so a consumer can filter. The
  human-readable caveat is `caveat_band.annulled` (T-051's line), which
  T-056 adds to the caveat band of any export that includes an annulled
  election (Follow-up). On the site: the election page of an annulled round
  shows the full notice `election.annulled_notice` (the Court's decision no.
  32 of 6 Dec 2024, the official count of the votes cast as the reference,
  outside the grades); its heatmap, campaign and final-poll finding pages show
  `caveat_band.annulled`; a pooled finding with the round in its elections
  shows `pooled_finding.annulled`. Names: `election_names` and
  `election_short` use the `_annulled` keys for a registry status
  `annulled` ("Prezidențiale 2024, turul 1 (anulat)"); `european` keys added
  ("Europarlamentare 2024"; without them the page fell back to the English
  registry name). The methodology page uses `s_elections_body_split` when an
  analysed election is not graded; the leaderboard counts the graded
  elections. No letter key (`Letters.SITE_KEYS`) and no `[reply]` key changed.
- 2026-12-07, **stale inventory rows (step 6): dropped.** Every one of
  atlasintel line 4, sociopol lines 12–18 and verifield lines 10–13 has a
  row of `pres-2024-r1` for the same URL (added by T-061 and T-066 to T-069;
  checked by script), so re-pointing would have made duplicates. Sociopol
  line 19 (round 2, annulled) stays `excluded/out_of_scope` with no election,
  as does atlasintel line 11 (an image-rating article of 2025, not stale).
  Inventories are not append-only (R-34); `validate --against main`: 0 errors.
- 2026-12-07, **entity colours: left empty.** The 10 ep-2024 entities and
  the independents `mircea-geoana`, `cristian-diaconescu` (and
  `calin-georgescu`) have no colour. No official visual-identity source for
  the alliances `psd-pnl` and `alianta-aur` or the minor parties was found
  within the scope of this task, and independents have no party colour; the
  rule is to leave them empty rather than guess (Follow-up).
- 2026-12-07, **`wording.py`: a term glued to a digit is not a word.** The
  new `/surse/` page lists the SHA-256 of `sociopol-doc-055`, `…2bad349b…`,
  and the excluded word "bad" matched inside it (`(?<!letter)` let a digit
  pass). The boundaries now exclude letters **and digits**; a stem still
  takes trailing letters (possessive, so "fake3" does not match). Test in
  `test_wording.py`.
- 2026-12-07, **report text made data-driven** where the backfill made it
  false: the title ("MVP data"), the sample-of-elections bullet ("one
  parliamentary election and the two rounds…"), a new "Annulled round"
  limitation, "Every estimate is preliminary (3 elections or fewer)"
  (section 9: now the count of `preliminary` rows), "one evaluable house"
  (sections 10 and 11: now 2 houses), "three elections give the tests too
  little power", the section 12 limits (graded elections, the behaviour
  basis, the largest maximum score). Section 12.1 names G1; new section 12.2
  (default against G1: elections, grade and score, certainty).
- 2026-12-07, **`reply-check`** (`--build-dir` this build): every house
  "last notice: no notice / not notified yet", 0 failing, exit 0. With
  `--publication`: 4 of 4 failing ("never notified"), as expected before the
  notices.
- 2026-12-07, **Decision 3: before/after** (MVP-only build at 91137fc against
  this build; `build/mvp-baseline/trust/scores.csv` and
  `build/trust/scores.csv`, `sensitivity.csv` variant G1). Certainty is
  `medium` for N 3 to 5 and `low` below, so it moves nowhere.

  | house | MVP-only: grade, score, N, certainty | this build (default): grade, score, N, certainty | change | G1 (annulled round graded): grade, score, N, certainty |
  |---|---|---|---|---|
  | AtlasIntel | C, 66.25, 3, medium | C, 63.75, 3, medium | score −2.50 | D, 44.29, 4, medium |
  | CURS | F, 37.50, 3, medium | **D**, 45.71, 4, medium | **F → D**, +8.21 | D, 45.31, 5, medium |
  | Sociopol | D, 46.25, 3, medium | **F**, 38.57, 4, medium | **D → F**, −7.68 | C, 60.94, 5, medium |
  | Verifield | no grade yet, –, 1, low | no grade yet, –, 1, low | none | no grade yet, –, 2, low |

  Component percentiles (default build; MVP-only in brackets), accuracy /
  bias / transparency / behaviour / track record: AtlasIntel 100 (100) /
  100 (100) / 50 (50) / 50 (50) / **0 (50)**; CURS 0 (0) / **50 (0)** /
  100 (100) / 50 (50) / **75 (50)**; Sociopol 50 (50) / **0 (50)** / 0 (0) /
  50 (50) / **75 (50)**. Maximum score 75.0 at N = 3, 78.6 at N = 4.
- 2026-12-07, **changes judged large (flagged for the owner).**
  1. **CURS F → D and Sociopol D → F (the two swap places).** Two causes:
     (a) the track record: CURS and Sociopol go to N = 4, AtlasIntel stays at
     3 (percentiles 75/75/0, from 50/50/50); (b) M-5.1b: both houses' largest
     consistent deviation is now ADU in ep-2024 (`m̄` +4.17 pp × P for CURS,
     +4.38 pp for Sociopol), one `few_units` estimate each, of which +3.92 pp
     is the miss every house shared (`m̄ − b`). A 0.21 pp difference in a
     mostly-shared miss in one election moves Sociopol from the middle to the
     bottom of the bias ranking (50 → 0) and CURS from the bottom to the
     middle. This is the small-pool step the report already warns about, and
     it is the build the houses would be notified about. In the T-043 grid,
     Sociopol's F holds in 7 of the 10 variants that give it a grade; B1 (bias
     over entities with ≥ 2 units, which drops the single-election ADU rows)
     gives Sociopol D, AtlasIntel D, CURS D; P1 and W1 also give Sociopol D.
  2. **G1 moves two grades by two steps** (Sociopol F → C, AtlasIntel C → D):
     with the round graded, Călin Georgescu's `m̄` (−10.3 pp, a shared miss)
     sets AtlasIntel's M-5.1b, while CURS and Sociopol, whose final polls did
     not name him, have no row for him (Follow-up on "others"). This is the
     pattern ADR-0020 described; it supports keeping the round out of the
     grades (Option D) and is shown in report section 12.2.
  3. **Provisional label** (Decision 4).

## Next steps
- None: the task is in `review`. If the owner changes Decision 4 or asks for
  another grade treatment, rerun `uv run sondaje pipeline --with-sensitivity;
  uv run sondaje report --summary docs/reports/first-analysis.md` and refresh
  the before/after table.
- 2026-12-07 (coordinator): review passed (893 passed; ruff, format,
  `validate --against main` 0 errors). From a clean `build/`:
  `pipeline --with-sensitivity` then `report --summary` leaves
  `docs/reports/` unchanged; `wording-scan` 0 issues; `site-check` 0 issues
  (327 pages); `reply-check` 0 failing. Spot check: `build/trust/scores.csv`
  gives CURS D 45.71 (N=4), Sociopol F 38.57 (N=4), AtlasIntel C 63.75
  (N=3), Verifield no grade (N=1), all provisional. `components.csv`
  confirms the swap: the M-5.1b bias of both CURS (4.17 pp) and Sociopol
  (4.38 pp) is set by ADU in `ep-2024`, and the 0.21 pp gap gives
  percentiles 50 and 0 in a pool of 3. Throw-away merge with T-057: 912
  passed, report unchanged, scans clean. The owner decides on sending the
  notices on this build (PR form).
- 2026-12-07 (coordinator), **owner decisions on PR #67:**
  - **The right-of-reply notices do NOT go out on this build.** They wait
    while the bias component is revisited: new task T-071 examines the
    percentile ranking in a pool of only 3 houses (the 0.21 pp gap that
    swaps CURS and Sociopol). The owner chose that scope only; the
    single-party maximum and the "others" bucket stay as Follow-ups.
  - The rule `weights_validated = False` (every grade provisional until
    M-5.4 validates the weights) is approved.
  - The new entities' colours stay empty until the owner gives a source.

## Outcome
**Delivered.** `ep-2024` and `pres-2024-r1` are in the analysis; the annulled
round follows ADR-0020 Option D.

| Area | What changed | Where |
|---|---|---|
| Scope | `analysis_elections` = MVP + `ep-2024`, `pres-2024-r1`; new `graded_elections` = MVP + `ep-2024`, helper `in_graded` | `src/sondaje/config.py`; `tests/conftest.py` |
| M-4.4 | second fit on the graded elections in `build/bayes/graded/` (the descriptive fit stays in `build/bayes/`) | `src/sondaje/stats/bayes.py` |
| M-5 | every input filtered on `graded_elections`; variant G1 (every analysed election graded) with `N` and certainty in `sensitivity.csv`; `settings.csv` rows `graded_elections`, `weights_validated`; every grade provisional while the weights are not validated (Decision 4) | `src/sondaje/metrics/trust.py` |
| M-1 | `election_status` in `prep` `polls.csv` / `rows.csv` | `src/sondaje/prep.py` |
| Report | section 12 limits, 12.1 names G1, new 12.2 (default vs G1); "Annulled round" limitation; data-driven text where the backfill made it false; regenerated | `src/sondaje/report.py`, `report_phase4.py`, `docs/reports/first-analysis.md` |
| Site | full notice on the annulled round's page, short notice on its heatmap/finding pages and pooled findings, "(anulat)" names, `european` names, methodology split body, leaderboard count, provisional copy | `site/pages.py`, `public_pages.py`, `trust_view.py`, 4 templates, `locale/ro.toml` |
| Wording scan | a term glued to a digit is not a word (a SHA-256 on `/surse/`) | `src/sondaje/wording.py` |
| Data | 12 stale pre-T-061 inventory rows dropped (sociopol round 2 stays) | `data/polls/{atlasintel,sociopol,verifield}/inventory.csv` |
| Docs | METHODOLOGY M-4.4 (graded fit), M-5.2, M-5.5, tunable parameters; AGENTS.md §8; site.md; copy-guidelines | |
| Tests | the annulled round in every descriptive output and in no M-5 input (real data); scope and G1 by hand; provisional rule; wording digits; pinned outputs updated | `tests/test_trust.py`, `test_report.py`, `test_site.py`, `test_wording.py`, `test_metrics_*` |

**Key commits** (after the rebase on 30ed4e6): f0ede3e (pick-up), 232b1c4
(scope, fit, trust, status, notices, stale rows), 9ee5985 (tests, report,
docs), fa45f15 (Log, report), then the Outcome.

**Verification:** `uv sync; uv run pytest; uv run ruff check .; uv run ruff
format --check .; uv run sondaje validate --against main` (results in the
final report); the committed report regenerates byte-for-byte from a clean
`build/`; `wording-scan` 0 issues; `site-check` 0 issues in pre-launch and
public mode (public built with a scratch copy of the route ledger, not
committed); `reply-check`: no house notified yet.

**Known limitations:** the grades move (CURS F → D, Sociopol D → F; see the
Log, flagged for the owner) on a 0.21 pp difference in a single-election,
mostly shared ADU miss; Decision 4 (provisional while the weights are not
validated) is new and needs the owner's approval; entity colours of the new
entities are empty; the site's pooled `m̄` includes the annulled round while
the grade's does not (Follow-ups).

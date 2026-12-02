---
id: T-061
title: "Backfill, part 1: analysis scope switch, EP 2024 and Presidential 2024 R1 results, poll coverage"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 6
depends_on: []
owner: agent (claude-opus)
branch: task/T-061-backfill-part1
methodology: [M-1]
created: 2026-12-02
updated: 2026-12-02
---

## Goal
This task adds two more elections to `data/` without changing any number the
site or the report shows today:
- the European Parliament election of 9 June 2024 (`ep-2024`);
- the first round of the presidential election of 24 November 2024
  (`pres-2024-r1`, later annulled).

Concretely, it delivers:
- the registry rows, entity maps and validated official results of both
  elections;
- an inventory of the polls the 4 MVP houses published for them;
- an analysis-scope switch that keeps both elections out of every metric
  until their polls are complete.

The coordinator then creates one poll-collection task per house from the
inventory.

## Context
- **Owner decision (2026-12-02):** prepare the backfill now and run it in
  parallel with Phase 5. Data agents work in `data/`, and Phase 5 agents work
  on the site, so their files do not collide. More elections per house make
  the grades less fragile: today a house has at most 3 elections, the M-5.2
  maximum is 75, and a grade is a rank among 3 houses.
- **Why a scope switch first.** `prep` loads every election in
  `data/registry/elections.csv`. The site builds an election page for every
  election with results (sharing.md §4.2), and the copy counts the elections.
  Without a switch, results added here would change pages, counts and tests
  that Phase 5 agents work on, and a half-collected election would enter the
  grades. With the switch, the new elections enter the analysis in one later
  step, once every house is collected; that step updates tests and the
  report.
- **Election IDs** follow [DATA_MODEL.md](../docs/DATA_MODEL.md) §4.1 and rule
  R-20: `ep-2024` (`european`, `european_parliament`) and `pres-2024-r1`
  (`presidential`, `president`, round 1). The elections registry already has
  `status = annulled` ("annulled by a competent authority; details in
  `notes`"). The Constitutional Court annulled the whole 2024 presidential
  election on 6 December 2024, after round 1. Its official round-1 result
  (BEC) is still the count of the votes cast, and the polls estimated that
  vote.
- **Known complexities** (verify, do not assume):
  - EP 2024 had joint lists: PSD and PNL ran as one alliance list, and there
    were others. Use `entity_map.csv` relations (`alliance_member`,
    `ran_on_list_of`, …) as for `parl-2024-cd`.
  - EP 2024 was held the same day as the local elections. Do not confuse the
    results; local types are reserved for T-062.
  - Some houses may have published few or no polls for one of these
    elections, or may not have been active then. The inventory says so;
    nothing is estimated.
- **Protocols:** [POLL_INGESTION.md](../docs/POLL_INGESTION.md) (archive,
  inventory statuses), the results ingestion of T-010
  (`uv run sondaje ingest-results <election_id>`; check whether it supports
  these two elections or needs a source mapping), and the registry work of
  T-004 (append-only registries; `uv run sondaje validate --against main`).
- Read first: AGENTS.md §6 (data rules), DATA_MODEL §4, §5 and §6, the T-004,
  T-010 and T-012 task files (Logs), [ADR-0007](../docs/decisions/0007-mvp-scope.md)
  and [ADR-0012](../docs/decisions/0012-mvp-pollsters.md).

## Scope
**In:**
- **The analysis-scope switch:**
  - a single place that lists the elections the metrics use. The default is
    the 3 MVP elections, so every output stays byte-identical. Proposed: a
    field in the methodology configuration; a registry column is the
    alternative (decide).
  - **Everything that reads elections or inventories for output** honours
    it, not only `prep`:
    - the report's coverage tables (`report.py` reads every inventory);
    - the site's source and archive listings (`/surse/`);
    - any loop over the elections registry in `src/sondaje/site/`.
    `sondaje validate` still checks every election in `data/`. Grep for every
    reader and list them in the Log.
  - Prove it on the real data: build `build/` with the same code revision
    before and after committing the new data, and compare hashes. Add a
    fixture test that adds an election outside the scope.
  - **Merge gate:** T-047 also changes the commands' entry points (`prep`).
    Start with the registry, results and inventory work. Write the switch
    only after T-047 is merged, rebased on it.
- **Registry:**
  - `data/registry/elections.csv`: the rows for `ep-2024` and `pres-2024-r1`
    (`status = annulled` for the latter, with the court decision in `notes`
    and its official source);
  - `entities.csv`: new parties, alliances and candidates (append-only);
  - `candidate_support.csv` for `pres-2024-r1`.
- **Results:**
  - `data/elections/<id>/results.csv`, `results_totals.csv`,
    `entity_map.csv` and `archive_manifest.csv` from AEP and BEC;
  - domestic, diaspora and total kept separate (AGENTS.md §6);
  - provenance on every row.
- **Poll coverage inventory** for AtlasIntel, CURS, Sociopol and Verifield,
  for both elections:
  - `inventory.csv` rows with status `found` (and `archived` where the
    archive step is cheap), each with its source URL;
  - a coverage summary per house and election (number of polls, the date
    range, the final poll's date, the formats) in the Log, so that the
    coordinator can size the poll tasks.
  - Use Wikipedia and aggregators only as indexes (AGENTS.md §6).
- **A draft ADR** `docs/decisions/draft-annulled-election-in-analysis.md`:
  whether and how `pres-2024-r1` enters the metrics and the grades once its
  polls are collected, with a recommended default. Options include:
  - full weight;
  - entry with a notice;
  - sensitivity analysis only;
  - exclusion from grades.
  State the consequences for M-5.2 `N`, the common miss `γ` (very large in
  that round) and the public wording.

**Out:**
- Extracting poll toplines (the per-house tasks that follow, under
  POLL_INGESTION's double-entry protocol).
- Bringing the new elections into the analysis (a later task, after the
  polls).
- Any change to the site, locale files, report or metrics, other than the
  scope switch.
- Elections from 2014 to 2020 (later backfill), and local elections (T-062).

## Decisions the task must make and log
1. **Where the analysis scope lives,** and its name.
2. **The entity mapping of EP 2024 joint lists,** with sources.
3. **What "final poll" coverage looks like** per house and election, and
   which houses have too little for a task.
4. **The recommended default of the draft ADR** (annulled round).

## Acceptance criteria
- [ ] With the new data committed, `uv run sondaje pipeline --site` gives a
      `build/` byte-identical to the build of the same code without the new
      data (logged with hashes), and the scope switch is tested, including
      the report coverage and the site's source pages.
- [ ] `uv run sondaje validate --against main` passes. The new results
      reproduce the official national totals (checked per election and
      logged).
- [ ] Every new row carries provenance. Unverifiable values are left empty
      and listed in the Log.
- [ ] The inventory lists every poll found per house and election, with
      sources. The coverage summary is in the Log.
- [ ] The draft ADR exists with options and a recommended default.
- [ ] `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .`
      pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
(Expected: one poll-collection task per house with polls, and one task that
brings `ep-2024` and `pres-2024-r1` into the analysis. That last task depends
on the owner approving the annulled-round ADR, and it implements the chosen
treatment: `prep` does not carry `status` today, so `annulled` by itself
neither excludes nor down-weights anything. The treatment covers grade
eligibility, a sensitivity run, and notices on the affected pages and
exports.)

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created. Owner decision: prepare the backfill
  of EP 2024 and Presidential 2024 R1 for the 4 MVP houses now, and run it in
  parallel with Phase 5 (at most 2 task agents at once). The scope switch keeps
  the parallel site work stable.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

---
id: T-061
title: "Backfill, part 1: analysis scope switch, EP 2024 and Presidential 2024 R1 results, poll coverage"
status: done            # todo | in-progress | review | done | blocked | dropped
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
- [x] With the new data committed, `uv run sondaje pipeline --site` gives a
      `build/` byte-identical to the build of the same code without the new
      data (logged with hashes), and the scope switch is tested, including
      the report coverage and the site's source pages.
- [x] `uv run sondaje validate --against main` passes. The new results
      reproduce the official national totals (checked per election and
      logged).
- [x] Every new row carries provenance. Unverifiable values are left empty
      and listed in the Log.
- [x] The inventory lists every poll found per house and election, with
      sources. The coverage summary is in the Log.
- [x] The draft ADR exists with options and a recommended default.
- [x] `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .`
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
- **Poll collection, per house** (sizes from the coverage summary in the Log):
  CURS (ep-2024: 3 polls; pres-2024-r1: 5 polls, all 5 PDFs already archived),
  Sociopol (ep-2024: 3; pres-2024-r1: 7–8, media-only), Verifield
  (pres-2024-r1: 5–6, media-only), AtlasIntel (pres-2024-r1: 3; ep-2024: 1). The
  AtlasIntel ep-2024 poll could be added to its pres-2024-r1 task. No Verifield
  ep-2024 task is needed (no poll found).
- **Stale inventory rows** (approach accepted by the coordinator on 2026-12-02;
  for the per-house poll tasks). Before T-061, the poll tasks recorded the 2024
  presidential publications as `excluded` / `out_of_scope` with an empty
  `election_id` ("election not in the registry"): atlasintel row 4, sociopol
  rows 12–19, verifield rows 10–13. T-061 left them unchanged, because changing
  them would change the report's coverage table (the `(no election)` counts) and
  break the byte-identical build. T-061 added new `pres-2024-r1` rows for the same
  URLs. When pres-2024-r1 enters the analysis, the poll-collection tasks should
  drop or re-point those rows (sociopol row 19, the annulled round 2, stays
  `out_of_scope`).
- **Bringing ep-2024 and pres-2024-r1 into the analysis** (the later task):
  - add them to `MethodologyConfig.analysis_elections` (`src/sondaje/config.py`,
    default `MVP_ELECTIONS`);
  - implement the annulled-round treatment of the draft ADR (`graded_elections`);
  - update the tests that pin the real-data outputs and the committed report.
- **Docs for the analysis scope (shared files, not in this task's scope):**
  - METHODOLOGY "Tunable parameters" could list `analysis_elections`;
  - AGENTS.md §8 could note that new elections stay out of every output until
    listed there.
- **Entity colours** for the 10 new ep-2024 entities and for `mircea-geoana`
  and `cristian-diaconescu` are empty (R-33 warnings), as for T-004's minor
  entities.
- **Endorsements in pres-2024-r1** are not recorded (only the BEC
  `Apartenență`). Wikipedia and the media list others (for example Ludovic
  Orban's withdrawal in favour of Elena Lasconi on 22 Nov 2024, while staying on
  the ballot). They need sources.
- **Polled names not on the ballot** (pres-2024-r1: e.g. Nicușor Dan, Gabriela
  Firea, Dacian Cioloș in early polls; ep-2024: POT, PNȚCD, Pro România). The poll
  tasks add an entity and a `not_registered` entity_map row when they meet them,
  as T-004 did for 2025.
- **DATA_MODEL §2.2 note:** `ingest-results` now has a per-bureau layout
  (`county_pvs`) and `contestant_ids`. DATA_MODEL §6.8 says nothing about the
  `source_url` differing by scope (ep-2024 cites the station file, the abroad
  bureau's PV and the BEC scan). Consider a sentence in §6.8 (shared file, not in
  scope).
- **ep-2024 diaspora `registered_voters` = 0.** The abroad bureau's PV prints
  `a = 0` (every voter abroad votes on supplementary lists, field b3). This is
  published and kept, with a note. Turnout code must not divide by it.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created. Owner decision: prepare the backfill
  of EP 2024 and Presidential 2024 R1 for the 4 MVP houses now, and run it in
  parallel with Phase 5 (at most 2 task agents at once). The scope switch keeps
  the parallel site work stable.
- 2026-12-02: Locked the task (branch `task/T-061-backfill-part1`, worktree
  `sondaje-wt/T-061`). Phase A (data) first; the scope switch waits for T-047's
  merge (merge gate).

### Official results (Phase A)
- **pres-2024-r1** fits the T-010 pipeline (`pv.json` with the BEC national PV,
  the constituency PVs and the BEC PV PDF with a text layer). New `SOURCES` entry:
  site `prezidentiale24112024`, BEC PV `pv_prsd_bec_gnrtd_1732629425.pdf`, BEC
  report `https://prezidentiale2024.bec.ro/wp-content/uploads/2024/11/PV_RFT1.pdf`
  (no. RFT1 of 26.11.2024, signed scan). The BEC national PV check (14
  contestants, 4 totals fields) passes, and the station cross-check (18,968
  domestic and 1,091 abroad PV rows, stations and postal votes) has 0 differences.
- **The recount.** BEC PV 935C of 02.12.2024
  (https://prezidentiale2024.bec.ro/wp-content/uploads/2024/12/PV_935C.pdf) reports
  the recount ordered by the Constitutional Court on 28.11.2024. It was partial
  (161 polling stations abroad were not recounted by then). No new national
  result was issued, so RFT1 is the official result used.
- **ep-2024 has no `pv.json`** on prezenta.roaep.ro (302), and the BEC national
  PV (PVCVAM_1, no. 1 PVCVAM/BEC 2024 of 18.06.2024) is a signed scan without a
  text layer. AEP publishes one JSON per bureau (`pv_<code>_final.json`). Each
  holds the PV of the county bureau (`EUP_BEJ`), of a Bucharest sector bureau
  (`EUP_BESMB`; there is no Bucharest-wide PV) or of the bureau abroad
  (`EUP_BESVS`, code `SR`), plus its stations. **Design:** `ingest-results` gets a
  second layout, `county_pvs`, with these steps:
  - domestic = the sum of the 47 in-country bureau PVs;
  - diaspora = the `SR` PV;
  - total = the sum of all 48;
  - the total is checked against the BEC national figures transcribed from the
    scan, which are stored in the configuration (`BecControl`; any difference
    stops the command);
  - the station file `pv_final_cntry_eup.csv` is the cross-check.
  There was no postal vote (`*_c.csv` answers 302), so `postal_fields` became
  optional.
- **Transcription of PVCVAM_1** (pages 1–2, rendered with `sondaje render-pdf`,
  read by eye): a 18,025,329; a1 18,015,630; a2 9,699; b 9,444,894; b1 8,704,557;
  b2 4,181; b3 736,156; c 22,347,542; d 12,907,541; e 8,942,629; f 488,551; and the
  16 contestants. Before any code was written, a throwaway sum of the 48 bureau
  PVs matched every field and every contestant exactly, which confirmed the
  transcription.
- **Provenance per scope (ep-2024).** No single file holds all three scopes, so:
  - `total` cites the BEC scan;
  - `diaspora` cites `pv_sr_final.json`;
  - `domestic` cites the station file, whose in-country rows give exactly the
    same values (0 differences; the totals note says so, computed at run time).
  `results_totals.notes` names the 47 bureau documents.
- **Totals fields.** ep-2024 has registered_voters = a (permanent lists and
  copies of the special lists, a = a1 + a2), voters = b, valid = e and invalid = f.
  pres-2024-r1 uses the presidential fields of T-010 (a, b, c, d).
- **Ballot names that differ from the registry** (`contestant_ids` in the
  configuration; the command checks that each target exists with an allowed
  type):
  - ep-2024 lists REPER as "PARTIDUL REÎNNOIM PROIECTUL EUROPEAN AL ROMÂNIEI"
    (BEC communiqué 11CP lists "Partidul Reînnoim Proiectul European al României
    (REPER)"; the registry `reper` has the shorter parl-2024 name);
  - ADU is listed as "ALIANȚA DREAPTA UNITĂ USR - PMP - FORȚA DREPTEI";
  - the four independents are printed family name first.
- **National totals check** (committed `total` rows = BEC):

  | Election | BEC report | registered | voters | valid | invalid | Contestants |
  |---|---|---|---|---|---|---|
  | ep-2024 | PVCVAM_1, 18.06.2024 | 18,025,329 (a) | 9,444,894 | 8,942,629 | 488,551 | 16/16 match |
  | pres-2024-r1 | RFT1, 26.11.2024 | 18,021,800 | 9,465,650 | 9,242,186 | 223,132 | 14/14 match |

  Split by scope (domestic + diaspora = total for every row; R-51):

  | Election | valid domestic | valid diaspora | voters domestic | voters diaspora |
  |---|---|---|---|---|
  | ep-2024 | 8,732,219 | 210,410 | 9,228,896 | 215,998 |
  | pres-2024-r1 | 8,440,365 | 801,821 | 8,643,950 | 821,700 |

  Largest contestants (domestic / diaspora / total):
  - ep-2024: `psd-pnl` 4,296,761 / 44,925 / 4,341,686; `alianta-aur`
    1,304,075 / 30,830 / 1,334,905; `adu` 744,528 / 34,373 / 778,901.
  - pres-2024-r1: `calin-georgescu` 1,774,298 / 346,103 / 2,120,401;
    `elena-lasconi` 1,556,339 / 216,161 / 1,772,500; `marcel-ciolacu`
    1,746,764 / 22,996 / 1,769,760.
- **Reproducibility.**
  - Re-running `ingest-results` for both new elections reports "unchanged"
    for every file.
  - Re-running it for `parl-2024-cd`, `pres-2025-r1` and `pres-2025-r2` with the
    changed code (fresh downloads) also reports "unchanged" for all 9 committed
    files. The refactor did not change the MVP outputs.
- **Not separate:** EP 2024 was held the same day as the local elections. Only
  the `EUP` category is read; the local results (`locale09062024`) are not
  touched.

### Registry (Phase A)
- `elections.csv`: rows for `ep-2024` (held; date from PVCVAM_1) and
  `pres-2024-r1` (`annulled`). The notes cite the Constitutional Court decision
  (Hotărârea) no. 32 of 6 Dec 2024, Monitorul Oficial no. 1231 of 6 Dec 2024,
  source https://www.ccr.ro/wp-content/uploads/2024/12/Hotarare_32_2024.pdf
  (official; its operative part was read). The date comes from RFT1.
- `entities.csv`: 17 new rows.
  - ep-2024 (10): `psd-pnl` and `alianta-aur` (alliances),
    `prm`, `partidul-patriotilor`, `partidul-alternativa-dreapta`,
    `partidul-diaspora-unita` (parties), and the independents
    `paula-pirvanescu`, `vlad-gheorghe`, `nicolae-stefanuta`, `dumitru-sosoaca`.
    Names come from BEC communiqué 21CP of 29.04.2024 (final candidacies).
  - pres-2024-r1 (7): `marcel-ciolacu`, `nicolae-ciuca`, `hunor-kelemen`,
    `mircea-geoana`, `alexandra-bertalan-pacuraru`, `ludovic-orban`,
    `cristian-diaconescu`. Names come from RFT1.

  Existing entities reused: `udmr`, `sos`, `pusl`, `rs`, `reper`, `adu`,
  `george-simion`, `elena-lasconi`, `calin-georgescu`, `cristian-terhes`,
  `ana-birchall`, `sebastian-popescu`, `silviu-predoiu`.
- **ID decisions.**
  - `psd-pnl`: slug of the short name; no acronym is printed.
  - `alianta-aur`: the alliance is a different entity from the party `aur`.
  - `prm`: acronym from the BEC list file name `candidati_PRM.pdf` (the T-004
    rule).
  - The other new parties: slug of the name (the file names `candidati_PP`,
    `candidati_PAA` are ambiguous).
  - Persons: the first given name, or the public one where it is also on the
    ballot.
  - Colours: candidates get the registry colour of the party in their BEC
    `Apartenență` (T-004 convention).
- **EP joint lists (decision 2).** `entity_map.csv` (ep-2024), all
  `alliance_member`, with official sources:
  - `psd`, `pnl` → `psd-pnl`: the BEC-registered list (candidates' affiliation
    PSD or PNL; 36 PSD, 32 PNL on the BEC page).
  - `usr`, `pmp`, `fd` → `adu`: the ballot name and the BEC list.
  - `aur`, `pncr`, `partidul-republican-din-romania` → `alianta-aur`: the AEP
    campaign-finance report published in Monitorul Oficial no. 826 of 20 Aug 2024,
    which names "Alianța AUR - Partidul Alianța pentru Unirea Românilor, Partidul
    Național Conservator Român și Partidul Republican din România" for the
    elections of 9 June 2024
    (https://legislatie.just.ro/Public/DetaliiDocument/287491); the BEC page
    shows AUR, PNCR and PRR candidates.
  - `psr`, `psdm` → `rs`: the BEC list of the political alliance, signed for
    the alliance by the presidents of PSR and PSDM, whose candidates are PSR or
    PSDM members (pages 1, 2 and 5 read). PCR-XXI (a member in parl-2024-cd) is
    not named on those pages, so it is not mapped.
- **pres-2024-r1.**
  - `candidate_support.csv`: 10 `nominated` rows from the `Apartenență` column of
    BEC PV 222C/BEC/PR2024 of 10.10.2024 on the final candidacies
    (https://prezidentiale2024.bec.ro/candidati/).
  - `diana-iovanovici-sosoaca` → `sos`, also `nominated`. Source: the
    Constitutional Court decision no. 2 of 5 Oct 2024
    (https://legislatie.just.ro/Public/DetaliiDocument/289202), which states that
    she ran for S.O.S. România.
  - `entity_map.csv`: `diana-iovanovici-sosoaca` `excluded` (effective
    2024-10-05). That decision admitted the contestations and annulled BEC
    decision 18/D; BEC 20/D rejected her second filing.
  - Independents (Georgescu, Geoană, Diaconescu, Birchall) have no support row.
- **Unverifiable values left empty:**
  - `announced_date` of every pres-2024-r1 nomination (the PV gives no date);
  - `effective_date` of the ep-2024 alliance memberships (registration dates
    not found);
  - colours of 12 new entities.

### Poll coverage inventory (Phase A)
- **Windows** (the MVP convention, 120 days before election day):
  ep-2024 runs from 2024-02-10 to 2024-06-08, pres-2024-r1 from 2024-07-27 to
  2024-11-23. Polls found outside the window are listed as `out_of_window`, and
  exit polls as `exit_poll`.
- **What was searched (2026-12-02):**
  - EN Wikipedia "2024 European Parliament election in Romania" (opinion
    polling section; the "Opinion polling for the 2024 European Parliament
    election in Romania" page does not exist) and "Opinion polling for the 2024
    Romanian presidential election" (raw wikitext);
  - sondajeromania.ro `/sondaje/2024` (lists Atlas Intel 2024-04-09, CURS
    2024-02-14 and 2024-03-28, Sociopol 2024-02-29, 2024-04-02 and 2024-05-22);
  - the curs.ro post sitemap (all 2024 posts);
  - the România TV post sitemaps 280–339 (slugs with "sociopol" or "palada");
  - atlasintel.org (its API now returns only the latest 10 polls; T-012's
    listing of the Romanian entries was used);
  - web searches for AtlasIntel and Verifield EP 2024 polls and AtlasIntel
    October 2024;
  - the existing inventories of the four houses (2024 presidential
    publications already excluded by T-012–T-015).
- **Inventory rows added:** 46 (atlasintel 5, curs 10, sociopol 20, verifield
  11).
  - Status `found`, except where the same URL was already archived by a
    parl-2024-cd task: then `archived` with that `document_id` (curs-doc-001 to
    005, sociopol-doc-003, verifield-doc-003, -005, -007). Nothing new was
    downloaded.
  - `out_of_window`: CURS Jan 2024 and Jul 2024, Sociopol Jan 2024 and Jul 2024.
  - `exit_poll`: Sociopol, 24 Nov 2024.
- **Polls found outside the indexes:** CURS 23–30 May 2024 (ep-2024; on curs.ro
  only) and CURS 13–27 Aug 2024 (pres-2024-r1; not in the Wikipedia
  presidential table).
- **Discrepancies to resolve in the poll tasks:**
  - The Sociopol România TV article of 2024-11-10 is dated 4–8 Nov by Wikipedia,
    but its text also carries "28 octombrie – 1 noiembrie" (left empty).
  - Sociopol's 2024-10-10 article quotes older fieldwork (left empty).
  - Sociopol "Feb 2024" (60m.ro) has no fieldwork dates.
  - Verifield's 2024-08-28 Libertatea poll has no fieldwork dates, while
    Digi24's August poll is dated 15–30 Aug.
  - aktual24.ro answered HTTP 403, so that row is from Wikipedia with
    `verified = false`.
- **Coverage summary (decision 3).** Distinct surveys in the window; "final"
  = the latest poll published before election day; days = election day minus
  `fieldwork_end`.

  | House | Election | Polls | Fieldwork range | Final poll | Days | Formats |
  |---|---|---|---|---|---|---|
  | AtlasIntel | ep-2024 | 1 | 5–9 Apr 2024 | 5–9 Apr | 61 | media (Digi24 articles); no report found |
  | CURS | ep-2024 | 3 | 3 Feb – 30 May 2024 | 23–30 May | 10 | text PDFs on curs.ro |
  | Sociopol | ep-2024 | 3 (one undated) | Feb? – 22 May 2024 | 17–22 May | 18 | media only (România TV, EVZ, Q Magazine, 60m.ro) |
  | Verifield | ep-2024 | 0 | – | – | – | – |
  | AtlasIntel | pres-2024-r1 | 3 | 9–22 Nov 2024 | 20–22 Nov | 2 | own report PDF (9–12 Nov), media (Euronews, HotNews) |
  | CURS | pres-2024-r1 | 5 | 6 Aug – 5 Nov 2024 | 30 Oct–5 Nov | 19 | text PDFs, all already archived |
  | Sociopol | pres-2024-r1 | 7–8 | 15 Aug – 8 Nov 2024 | 4–8 Nov (to confirm; else 28 Oct–1 Nov) | 16 (or 23) | media only (România TV and others) |
  | Verifield | pres-2024-r1 | 5–6 | Aug – 21 Nov 2024 | 20–21 Nov | 3 | media only (client USR; slides in some articles) |

  **Too little for a task of its own:** Verifield ep-2024 (no poll found) and
  AtlasIntel ep-2024 (one poll, 61 days out, so no final-window poll; it
  could be part of the AtlasIntel pres-2024-r1 task). Every house has a final
  pres-2024-r1 poll within the 28-day window, and so do CURS and Sociopol for
  ep-2024.

### Draft ADR (decision 4)
- `docs/decisions/draft-annulled-election-in-analysis.md`. Recommended default:
  descriptive metrics with a notice, outside the grades (a second scope list,
  `graded_elections`), plus a `trust` sensitivity variant that includes the
  round. It records the consequences for `N`, the common miss `γ` and the
  wording.

### Analysis scope switch (Phase B)
- 2026-12-02: T-047 merged (053f51f, PR #54). Rebased on origin/main. Checks
  after the rebase: 796 passed; ruff clean.
- **Before the switch** (same code, with and without the T-061 data), 3 of 193
  files under `build/` differed: `report/inventory.csv`,
  `report/first-analysis.md` (the inventory table) and `site/surse/index.html`.
  The election-dir manifests and the new inventory statuses of curs-doc-001
  and the others appeared there. Everything else was already equal, because the
  new elections have no polls yet.
- **Decision 1: where the scope lives.** In `MethodologyConfig.analysis_elections`
  (`src/sondaje/config.py`), a tuple of election IDs with the default
  `MVP_ELECTIONS = ("parl-2024-cd", "pres-2025-r1", "pres-2025-r2")`.
  `None` means every registered election. Helper: `config.in_analysis(id)`.
  - Why not a registry column: it would be a schema change to a shared file
    (DATA_MODEL, R-02 headers), and the scope is an analysis choice, not a
    fact about the election.
  - It is an inclusion list, so an election added to `data/` later (backfill,
    T-062) stays out of every output until someone lists it.
  - The default is read through `DEFAULT_ANALYSIS_ELECTIONS` when a config is
    created. The test suite sets it to `None` for its fictitious elections
    (`tests/conftest.py`, session fixture `_fixture_scope`). Code on the real
    data restores the real default with `real_scope()`: `real_pipeline`, every
    test that uses it, the session fixtures `built` and `site_data` in
    `test_site.py`, the `real` fixtures of `test_metrics_accuracy_campaign.py`
    and `test_metrics_convergence.py`, and the marker `real_scope`.
- **Readers that honour the scope** (grep for `elections.csv`, `elections/`,
  `inventory`, `archive_manifest`, `results.csv`, `glob(`, `iterdir`):
  - `prep.py` `_elections` (the loop over the elections registry, with
    results, entity_map and candidate_support) and `prepare`. A poll of a
    registered election outside the scope is skipped; an unregistered election
    still raises. Every metric command (`errors`, `relative`, `market`,
    `significance`, `campaign-accuracy`, `bayes`, `convergence`, `herding`,
    `report`) goes through `prepare`.
  - `report.py` `_coverage`: inventory rows outside the scope are left out;
    rows without an election stay.
  - `metrics/trust.py`: `load_inputs` → `scoped_inputs` (the elections
    registry and every `polls.csv`). Also `report_phase4.py` `_trust_inputs`,
    the same inputs for the report's trust section.
  - `site/data.py`:
    - `load_registry` (the elections registry);
    - `SiteData.election_ids`;
    - `load_site_data`: the election directories (`archive_manifest.csv`,
      `results.csv`), `polls.csv`, `inventory.csv`, and the poll documents cited
      only by out-of-scope rows (`_scoped_manifests`).

    These feed `/surse/` (`site/sources.py`) and every page. `site/` reads
    `data/` nowhere else.
  - Not changed, on purpose:
    - `validation/*`: `validate` checks every election;
    - `ingest/*`: writers, plus `drafts.py`'s entity guesses for extraction;
    - `site/pages.py`, `site/sources.py`: they only read `SiteData`.
- **Fixture test** `tests/test_analysis_scope.py`. It adds a complete, valid
  out-of-scope election (`ep-2099`) to the DATA_MODEL §10 example:
  - registry row, results, election manifest;
  - a poll with its document;
  - a `found` row, and an `archived` row on a document that an in-scope poll
    uses.

  It runs the whole metric pipeline twice at the same paths and asserts that
  every build file is byte-identical, `report/inventory.csv` included. It also
  checks that the site data layer (`SourceIndex.documents()`, the registry,
  `election_ids`) is the same. A third test shows that the scope option
  matters (`analysis_elections=None` includes the poll). Running the test with
  the whole scope makes the first two fail, as checked by hand.
- **Proof on the real data** at code revision `d930844`.
  - Procedure: the worktree with all T-061 data, and a temporary second
    worktree at the same commit with `data/` checked out from origin/main
    (`053f51f`, without `data/elections/ep-2024` and `pres-2024-r1`). In each:
    `uv run sondaje pipeline --site` into an empty `build/`, then SHA-256 of
    every file (`build/t061-probe/hashbuild.py`, scratch, not committed).
  - Result: 193 files, tree hash
    `9446232a24981c12614bd23b59647c553264831ec5088860e844d77a5a4e8701` in both
    runs, so the per-file hash lists are identical. The tree hash is also that of
    the pre-switch build on origin/main's data, so no output changed. Examples:
    `site/surse/index.html` `43938571…47a1`, `report/inventory.csv`
    `a39183fc…c9f8`, `trust/scores.csv` `33f68…be7f`.
- 2026-12-02 (coordinator): review passed. Checks rerun (799 passed; ruff,
  format, `validate --against main` 0 errors), also on a throw-away merge
  with T-050. Spot check: `pres-2024-r1`, `calin-georgescu`, `total`,
  2,120,401 matches line 11 of the BEC scan (`PV_RFT1.pdf`, page 2; SHA-256
  as in the manifest) and the live AEP `pv.json` (candidate P11). Build
  check: `pipeline --site` at this branch and at main (`053f51f`) give the
  same 193 files; the only difference is the build-directory path printed in
  one line of `report/first-analysis.md`, an artefact of the two
  `--build-dir` values.
- 2026-12-02 (coordinator), **owner decisions on PR #56:** the annulled round
  follows the recommended Option D (per-election descriptive use with a
  notice, outside the grades, plus a sensitivity run); the draft ADR is
  numbered ADR-0020 (`docs/decisions/0020-annulled-election-in-analysis.md`).
  The backfill elections keep the MVP's 120-day poll-collection window.

### Next steps
1. None for this task. The coordinator reviews, then the follow-up tasks
   (poll collection per house; bringing the elections into the analysis, after
   the owner decides on the draft ADR).

## Outcome
Phase A (data) and Phase B (scope switch) are done; status `review`.

| Area | What | Where |
|---|---|---|
| Official results | `ep-2024` (16 contestants) and `pres-2024-r1` (14), domestic/diaspora/total, provenance per row; the national totals equal the BEC reports | `data/elections/ep-2024/`, `data/elections/pres-2024-r1/` |
| Ingestion | `ingest-results` supports both elections: a per-bureau layout with a BEC control transcribed from the signed scan, optional postal votes, `contestant_ids` | `src/sondaje/ingest/results.py`, tests in `tests/test_ingest_results.py` |
| Registry | 2 elections (`pres-2024-r1` `annulled`, Constitutional Court decision 32/2024), 17 entities, the ep-2024 joint lists (10 `alliance_member` rows), pres-2024-r1 candidate support (11) and one exclusion | `data/registry/`, `entity_map.csv`, `candidate_support.csv` |
| Poll inventory | 46 rows for the 4 houses; coverage summary in the Log | `data/polls/*/inventory.csv` |
| ADR-0020 | The annulled round: descriptive use outside the grades, plus a sensitivity run (adopted by the owner) | `docs/decisions/0020-annulled-election-in-analysis.md` |
| Scope switch | `MethodologyConfig.analysis_elections`, honoured by prep, the report coverage, the trust inputs and the site; byte-identical `build/` proven | `src/sondaje/config.py` and the readers listed in the Log; `tests/test_analysis_scope.py` |

Key commits: `f86d011` (registry and results), `2e8ec04` (inventory),
`ea8b4d4` (draft ADR, Log), `d930844` (scope switch); the last commit (Log,
Outcome, status).

Known limitations:
- the inventory has `found` rows only (no new archiving); a few dates are open
  (Log);
- the old 2024 `out_of_scope` rows are unchanged (Follow-ups);
- 12 new entities have no colour;
- the ep-2024 diaspora `registered_voters` is the published 0.

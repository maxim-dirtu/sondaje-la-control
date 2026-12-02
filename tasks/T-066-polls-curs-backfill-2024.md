---
id: T-066
title: "Polls: CURS (backfill: EP 2024 and Presidential 2024 R1)"
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 6
depends_on: [T-061]
owner: agent (claude-sonnet)
branch: task/T-066-polls-curs-backfill
methodology: [M-1.1, M-1.3, M-1.5, M-5.3]
created: 2026-12-02
updated: 2026-12-02
---

## Goal
Every published voting-intention poll by **CURS** for `ep-2024` and
`pres-2024-r1`, captured as a **full topline**, with transparency metadata and
provenance. Neither election enters the analysis yet (T-070), so `build/`
does not change.

Windows (fieldwork end date; the MVP convention, owner 2026-12-02):
- `ep-2024`: 2024-02-10 to 2024-06-08 (120 days before 2024-06-09);
- `pres-2024-r1`: 2024-07-27 to 2024-11-23 (120 days before 2024-11-24).

## Context
- **Start from T-061's inventory** (`data/polls/curs/inventory.csv`, the
  `ep-2024` and `pres-2024-r1` rows) and its coverage summary in the
  [T-061 Log](T-061-backfill-ep2024-pres2024r1.md): `ep-2024` 3 polls
  (3 Feb – 30 May 2024; final 23–30 May, on curs.ro only); `pres-2024-r1`
  5 polls (6 Aug – 5 Nov 2024; final 30 Oct – 5 Nov). Text PDFs on curs.ro;
  the 5 presidential PDFs are already archived (`curs-doc-001` to `-005`).
  Search again for anything T-061 missed (curs.ro first; Wikipedia and
  aggregators are indexes only).
- Follow [POLL_INGESTION.md](../docs/POLL_INGESTION.md) step by step, as
  [T-014](T-014-polls-curs.md) did. Text PDFs go through `extract-pdf` and a
  value-by-value review; anything in an image or prose goes through double
  entry (§7): pass A and pass B are two sub-agents on **different models**
  (Sonnet and Opus), each given only the inputs and the protocol.
- Every option is recorded exactly as published, including other, undecided
  and non-response. Polled names not on the ballot get an entity and a
  `not_registered` entity_map row (T-061 Follow-ups). Candidates later
  excluded (`diana-iovanovici-sosoaca`) are kept as published (M-1.5).
- **Analysis scope:** both elections are outside
  `MethodologyConfig.analysis_elections` until T-070, so these polls must not
  change any output.
- **Not here:** the stale `excluded` inventory rows of 2024 publications
  recorded before T-061 (T-061 Follow-ups). Changing them changes the report's
  coverage table, so T-070 handles them.
- Wording follows [ADR-0003](../docs/decisions/0003-neutral-language.md).

## Scope
**In:**
- This house's inventory rows, poll files and archive manifest entries for
  `ep-2024` and `pres-2024-r1`.
- Append-only additions to the entity registry and the two elections'
  `entity_map.csv` (`not_registered` rows).

**Out:**
- Other houses; the stale pre-T-061 rows (T-070); analysis.

## Acceptance criteria
- [x] The inventory lists every publication found for both elections. Each
      one is extracted or excluded with a reason.
- [x] Every extracted poll has an archived original (hash + Web Archive URL).
- [x] Every poll transcribed by hand passed the double-entry diff (models of
      both passes in the Log). (No hand transcription: all values are in text
      layers.)
- [x] `uv run sondaje pipeline --site` gives a `build/` byte-identical to
      main's (hashes in the Log).
- [x] `uv run sondaje validate --against main`, `uv run pytest`,
      `uv run ruff check .` and `uv run ruff format --check .` pass.
- [x] The Outcome reports polls per election, the final poll's dates, the %
      from the original source, and the gaps.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **Local-election questions of the same CURS surveys** (Mar and May 2024 national
  reports, page 5 and page 9; Bucharest reports) are not recorded: the 2024 local
  elections are not a registered election here (T-062 may bring them in).
- **Expectation questions** ("Cine credeți că va intra în turul 2", Sep and Nov 2024)
  are not vote intentions and are not recorded. If the owner wants them as a
  separate kind of data, it needs a schema decision.
- **CURS exit-poll reports of 1 Dec 2024** stay out of scope as before; the
  24 Nov 2024 round-1 exit poll (TVR Info) is listed as `exit_poll` without
  being opened.
- **Media reports of the same polls** (HotNews, Euronews, stiripesurse.ro,
  alba24.ro, Libertatea) are linked by the Wikipedia tables. They were not
  opened or archived, because the own reports exist; they can be added as
  `duplicate` rows if the coordinator wants every link listed.
- **Entity colours** are empty for `psd-pnl`, `partidul-patriotilor`, `mircea-geoana`,
  `cristian-diaconescu` and the other entities of T-061 (R-33 warnings, unchanged).

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created from T-061's coverage inventory
  (owner approval, 2026-12-02). Model: Sonnet (follows T-014's protocol),
  second double-entry pass on Opus.
- 2026-12-02, **setup.** Branch `task/T-066-polls-curs-backfill` from
  `origin/chore/T-000-backfill-tasks` (PR #57 not merged; no rebase needed
  yet). Worktree `E:\Projects\sondaje-wt\T-066`. `data/raw/` is git-ignored and
  was empty in the new worktree, so the five already archived PDFs
  (`curs-doc-001` to `-005`) were downloaded again from curs.ro and their
  SHA-256 compared with the manifest (all five identical; the manifest rows are
  unchanged).
- 2026-12-02, **discovery.** Sources searched:
  (1) the curs.ro WordPress REST API (`/wp-json/wp/v2/posts`, 1 Jan - 31 Dec
  2024: 21 posts; all read);
  (2) the EN Wikipedia pages "Opinion polling for the 2024 Romanian presidential
  election" and "2024 European Parliament election in Romania" (raw wikitext;
  indexes only): CURS rows 26 Jun - 2 Jul, 18-26 Jul, 6-22 Aug, 10-23 Sep,
  11-16 Oct and 30 Oct - 5 Nov 2024 (presidential) and 26-30 Dec 2023,
  15-27 Jan, 3-14 Feb and 19-28 Mar 2024 (European);
  (3) sondajeromania.ro `/sondaje/2024` through a web search (CURS Feb, Mar,
  Oct - Nov 2024);
  (4) two web searches (round-1 presidential polls of Oct - Nov 2024; European
  polls of Apr - May 2024).
  **Nothing new for the national polls:** the T-061 list is complete (3 + 5).
  The 23-30 May 2024 poll (not in any index) is on curs.ro only. New
  inventory rows (all `excluded`, not archived): Bucharest-only reports Feb,
  Apr and Jun 2024 (ep-2024) and Oct 2024 (pres-2024-r1), the Jun/Jul 2024
  national report (fieldwork 26 Jun - 2 Jul, read on the rendered methodology
  slide; PDF has no text layer; `out_of_window` for pres-2024-r1), the CURS
  comment on the 9 June exit polls and the TVR Info exit-poll report of
  24 Nov 2024 (`exit_poll`). The Bucharest Feb 2024 report has no European
  question (local elections only). The women-on-lists report, the Dec 2024
  national report and the Bucharest Aug 2024 report have no round-1
  presidential or European question and got no new row (the first two are
  already listed for other elections).
- 2026-12-02, **archive.** `curs-doc-011` (Feb 2024), `-012` (Mar 2024) and
  `-013` (May 2024): all three have a new Web Archive snapshot dated
  2026-12-02 and `snapshot check: identical`. Titles were set afterwards from
  the curs.ro post titles (PowerShell 5 would corrupt the diacritics on the
  command line). Nothing else was archived.
- 2026-12-02, **extraction and review.** All eight reports are text PDFs
  (`pdf_text`). `extract-pdf --mode auto --share-base expressed_option` drafts
  were produced for the eight vote slides (`build/drafts/`, not committed). The
  committed rows were written from the reviewed values and compared with the
  drafts: the five presidential slides and all other options agree in label and
  value; the only differences are the two labels that the tool misses because
  they are printed over two lines (UDMR in Feb and Mar 2024; the Alianța
  Dreapta Unită label in May 2024), which were read on the rendered pages. Each
  of the eight vote slides was rendered (`render-pdf`) and compared with the
  text layer value by value; each topline sums to 100.
  **Double entry was not needed:** no value comes from an image or prose, and
  there is no hand transcription, so no sub-agent passes were run (no models
  to log).
- 2026-12-02, **choices** (same conventions as T-014):
  1. *Base:* every slide carries the "VOTAT" marker and the shares sum to 100
     with no undecided option, so `expressed_option`; base sizes are not
     published.
  2. *Mode:* "față-în-față, la domiciliul respondenților" without CAPI/PAPI →
     `face_to_face`; the Oct 2024 report says CATI → `cati`.
  3. *Population:* "populația adultă rezidentă din România" → `adults`,
     `residents`, `domestic` (the diaspora is not in the sample).
  4. *Sponsor:* none stated in any report → `not_disclosed`.
  5. *Weighting:* "ponderate în funcție de vârstă" (Feb, Mar 2024) and "vârsta
     electoratului" (Aug - Nov 2024) → `weighting_published = true`. The May 2024
     methodology slide states none → `false`. n = 1100 and the margin of error
     +/-3% there.
  6. *Question type:* `prompted_list` only for the two August presidential polls,
     whose printed wording says "Dintre următorii candidați" (POLL_INGESTION §0.5
     item 5); empty for the others.
  7. *Dates:* `published_date` is the date of the curs.ro post (the PDFs are
     undated), as in T-014.
  8. *Overlap:* the two August 2024 presidential slides (6-22 Aug and 13-27 Aug)
     are two reports with their own values; both are recorded, as T-014 did for
     the parliamentary question.
  9. *Labels:* verbatim, including "Cristian Terheș ( PNCR)" (space inside the
     bracket; Sep and Nov), "Cristian Terheș (PNC)" (Oct), "Ludovic Orban
     (Alianta PMP-Forța Dreptei)" (Oct; no diacritic), "Partidul Umanist Social
     Liberal(PUSL)". All map to `cristian-terhes` / `ludovic-orban`.
  10. *Diana Șoșoacă* (Aug, Sep) is kept as published and maps to
      `diana-iovanovici-sosoaca`, which T-061 recorded as `excluded` from
      2024-10-05; the Oct and Nov slides no longer list her.
  11. *"Alianța (Coaliția) PSD - PNL"* and *"Alianța PSD – PNL"* map to the
      registered alliance entity `psd-pnl` (the ballot list of ep-2024), not to
      PSD or PNL; "Alianța Dreapta Unită (USR+PMP+FD)" → `adu`;
      "Alianța pentru Uniunea Românilor (AUR)" → `aur`.
  12. *Registry:* no entity added. "Pro România" (Feb 2024) maps to the existing
      `pro-romania` and got one `not_registered` row in
      `data/elections/ep-2024/entity_map.csv` (the BEC national PV lists 16
      contestants, none of them PRO România). "Partidul Patrioților" is an
      ep-2024 contestant (`partidul-patriotilor`). All presidential names are
      contestants (or `excluded`).
- 2026-12-02, **no change to the analysis (acceptance criterion).** Procedure:
  `uv run sondaje pipeline --site --build-dir build\t066\bp` with this branch's
  `data/`, then the same command after a clean `build\t066\bp` with
  `--data-dir build\t066\base\data`, which is `data/` of `94e08be` (the base of
  this branch, without the T-066 data), extracted with `git archive`. Same code
  and the same build directory in both runs (T-061 saw a path in one report line
  when the directories differ). SHA-256 of every file (scratch script, not
  committed): **193 files in both runs, identical lists**; tree hash (SHA-256
  of the sorted `hash  path` list)
  `61669ff931551f076edfef030e1d4bd57d1c7cca9a38b47135f965213906ceb7`.
  Examples: `report/inventory.csv` `a39183fc…c9f8`, `site/surse/index.html`
  `43938571…47a1`, `trust/scores.csv` `33f6842b…be7f`, the same values as in the
  T-061 Log.
- 2026-12-02, **checks.** `uv run pytest`: 799 passed; `uv run ruff check .` and
  `uv run ruff format --check .` pass; `uv run sondaje validate --against main`:
  0 errors, 103 warnings (R-33 colours, plus the existing R-83 and R-86).
- **Gaps.** `question_type` is published only for the two August polls;
  `sample_size_expressed` and the base sizes are never published; the May 2024
  report states no weighting; no report names a client; the Jun/Jul 2024
  national PDF (image only) was read for its fieldwork dates only; the
  exit-poll report of 24 Nov 2024 was not opened.

### Next steps
1. None for the data. The coordinator reviews and merges PR #57 first; then
   `git -C E:\Projects\sondaje-wt\T-066 rebase origin/main`, which only touches
   the task file's front matter.
2. T-070 brings both elections into the analysis (the stale pre-T-061 rows are
   its job).
- 2026-12-02 (coordinator): review passed. Checks rerun after the rebase on
  `main` (799 passed; ruff, format, `validate --against main` 0 errors), and
  on a throw-away merge with T-051 (806 passed). `pipeline --site` at this
  branch and at main into the same build path: 193 files, 0 differences.
  Spot check: `curs-pres-2024-r1-20241105`, Marcel Ciolacu (PSD) 28 matches
  `curs-doc-005` page 7, as does the whole topline (17, 17, 12, 9, 5, 5, 4, 2,
  1).
- 2026-12-02 (coordinator), **owner decisions on PR #59:** no `duplicate`
  rows for media reprints of CURS's own reports; the 2024 local-election
  questions are left to T-062; "who will reach round 2" expectation questions
  are not recorded (not vote intentions).

## Outcome
Status: **review**. Branch `task/T-066-polls-curs-backfill` (commits `T-066: ...`;
`git log origin/chore/T-000-backfill-tasks..task/T-066-polls-curs-backfill`).

| Election | Polls | Final poll | Source |
|---|---|---|---|
| `ep-2024` | 3 (3-14 Feb, 19-28 Mar, 23-30 May 2024) | 23-30 May 2024, n = 1100, face-to-face: PSD-PNL alliance 55, ADU 14, AUR 13, UDMR 5, SOS 5, PUSL 5, REPER 2, Altul 1 (10 days before the vote) | 3 of 3 from CURS's own text PDFs (`curs-doc-011` to `-013`), `verified = true`; the May poll is not in any index |
| `pres-2024-r1` | 5 (6-22 Aug, 13-27 Aug, 10-23 Sep, 11-16 Oct, 30 Oct - 5 Nov 2024) | 30 Oct - 5 Nov 2024, n = 1067, face-to-face: Ciolacu 28, Simion 17, Ciucă 17, Lasconi 12, Geoană 9, Kelemen 5, Diaconescu 5, Terheș 4, Orban 2, Altul 1 (19 days before the vote) | 5 of 5 from CURS's own text PDFs (`curs-doc-001` to `-005`, archived before), `verified = true` |

- **Data:** 8 polls, 70 result rows, 3 new archived documents, 7 new `excluded`
  inventory rows, 8 inventory rows moved to `verified`, 1 `not_registered`
  entity_map row (`pro-romania`, ep-2024).
- **Share from the pollster's own source:** 8 of 8.
- **Excluded (new rows, 7):** Bucharest-only reports of Feb and Apr 2024 (out of
  scope; Feb has no European question) and Oct 2024 (out of scope), the Bucharest
  Jun 2024 report (out of window, after the vote), the Jun/Jul 2024 national
  report (out of window), 2 exit polls.
- **Gaps:** see the Log (no client, no base size, partial question types, one
  image-only PDF read for dates only).
- **Verification:** `uv run pytest` 799 passed; ruff check and format pass;
  `validate --against main` 0 errors; `pipeline --site` builds identical
  (193 files, tree hash in the Log). No double entry (text PDFs only).

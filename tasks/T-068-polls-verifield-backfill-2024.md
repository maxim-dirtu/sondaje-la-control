---
id: T-068
title: "Polls: Verifield (backfill: Presidential 2024 R1)"
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 6
depends_on: [T-061]
owner: agent (claude-opus)
branch: task/T-068-polls-verifield-backfill
methodology: [M-1.1, M-1.3, M-1.5, M-5.3]
created: 2026-12-02
updated: 2026-12-02
---

## Goal
Every published voting-intention poll by **Verifield** for `pres-2024-r1`,
captured as a **full topline**, with transparency metadata and provenance.
T-061 found no Verifield poll for `ep-2024`; confirm it. The election does not
enter the analysis yet (T-070), so `build/` does not change.

Window (fieldwork end date; the MVP convention, owner 2026-12-02):
- `pres-2024-r1`: 2024-07-27 to 2024-11-23 (120 days before 2024-11-24);
- `ep-2024` (only to confirm that nothing exists): 2024-02-10 to 2024-06-08.

## Context
- **Start from T-061's inventory** (`data/polls/verifield/inventory.csv`) and
  its coverage summary in the [T-061 Log](T-061-backfill-ep2024-pres2024r1.md):
  5–6 polls (Aug – 21 Nov 2024; final 20–21 Nov), **media only**, client USR,
  slides in some articles. Discrepancies T-061 left open:
  - Verifield's 2024-08-28 Libertatea poll has no fieldwork dates, while
    Digi24's August poll is dated 15–30 Aug (one poll or two?);
  - aktual24.ro answered HTTP 403, so that row is from Wikipedia with
    `verified = false`.
- **Media-only sources need judgment:** which article is closest to the
  original, whether slides are the house's own, and the sponsor (M-5.3; USR as
  client). Wikipedia and aggregators are indexes only.
- Follow [POLL_INGESTION.md](../docs/POLL_INGESTION.md) step by step, as
  [T-015](T-015-polls-verifield.md) did. Slides and prose go through double
  entry (§7): pass A and pass B are two sub-agents on **different models**
  (Opus and Sonnet), each given only the inputs and the protocol.
- Every option is recorded exactly as published, including other, undecided
  and non-response. Polled names not on the ballot get an entity and a
  `not_registered` entity_map row (T-061 Follow-ups). Candidates later
  excluded (`diana-iovanovici-sosoaca`) are kept as published (M-1.5).
- **Analysis scope:** the election is outside
  `MethodologyConfig.analysis_elections` until T-070, so these polls must not
  change any output. Under [ADR-0020](../docs/decisions/0020-annulled-election-in-analysis.md)
  this round is descriptive only and never enters the grades.
- **Not here:** the stale `excluded` inventory rows of 2024 presidential
  publications recorded before T-061 (verifield rows 10–13; T-061
  Follow-ups). Changing them changes the report's coverage table, so T-070
  handles them.
- Wording follows [ADR-0003](../docs/decisions/0003-neutral-language.md).

## Scope
**In:**
- This house's inventory rows, poll files and archive manifest entries for
  `pres-2024-r1` (and `ep-2024` if a poll turns up).
- Append-only additions to the entity registry and the election's
  `entity_map.csv` (`not_registered` rows).

**Out:**
- Other houses; the stale pre-T-061 rows (T-070); analysis.

## Acceptance criteria
- [x] The inventory lists every publication found. Each one is extracted or
      excluded with a reason; the two discrepancies above are resolved or
      explained.
- [x] Every extracted poll has an archived original (hash + Web Archive URL).
- [x] Every poll transcribed by hand passed the double-entry diff (models of
      both passes in the Log).
- [x] `uv run sondaje pipeline --site` gives a `build/` byte-identical to
      main's (hashes in the Log).
- [x] `uv run sondaje validate --against main`, `uv run pytest`,
      `uv run ruff check .` and `uv run ruff format --check .` pass.
- [x] The Outcome reports polls per election, the final poll's dates, the %
      from the original source, and the gaps.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **Sociopol (its poll task): the aktual24.ro row.** The T-061 discrepancy "aktual24.ro
  answered HTTP 403" belongs to `data/polls/sociopol/inventory.csv` (Sociopol 7-9 Oct 2024,
  values from Wikipedia, `verified = false`). The page answers HTTP 200 on 2026-12-02, so the
  Sociopol task can open and archive it.
- **Verifield Bucharest polls of 2024 (for T-062).** 2-9 Mar 2024 (aktual24.ro: mayor of
  Bucharest and a Bucharest European question) and 10-17 Apr 2024 (G4Media: mayor and General
  Council), both commissioned by Nicușor Dan, are `out_of_scope` rows under `ep-2024`.
- **Stale pre-T-061 rows (T-070).** Verifield rows 10-13 are unchanged. Tool note:
  `sondaje archive` links every inventory row of the URL, also an `excluded` row with an
  empty `election_id`; rows 10 and 11 had to be restored by hand (as in T-067).
- **Toolkit (`sondaje archive`, Google Drive).** Save Page Now follows a Drive view link to
  `drive.usercontent.google.com/download?...` and the tool then finds no snapshot under the
  view link; it could look up the redirected URL itself (here the snapshot was checked by
  hand and passed with `--archive-url`).
- **Client material not archived.** USR's press releases (Agerpres 2024-11-22; the one
  HotNews quotes on 2024-11-08) and any USR social posts with the slides; Verifield's
  own reports of the Aug, Oct and 20-21 Nov waves were not found.
- **Entity colours** are still empty for the 2024 candidates (R-33 warnings, unchanged).

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created from T-061's coverage inventory
  (owner approval, 2026-12-02). Model: Opus (media-only sources, provenance
  judgment), second double-entry pass on Sonnet.
- 2026-12-02, **setup.** Branch `task/T-068-polls-verifield-backfill` from
  `origin/main` (`fce1469`), worktree `E:\Projects\sondaje-wt\T-068`. `data/raw/` was
  empty; the already archived documents (`verifield-doc-003`, `-005`, `-007`) were not
  archived again (re-archiving changed HTML would update their manifest rows, which the
  `parl-2024-cd` polls use); they were read from their Wayback snapshots.
- 2026-12-02, **discovery.** Sources searched:
  (1) EN Wikipedia "Opinion polling for the 2024 Romanian presidential election" (raw
  wikitext; index only): Verifield for USR "Aug 2024" (Libertatea), 7-9 Oct (ProTV),
  1-6 Nov (HotNews), 8-14 Nov (Libertatea, n = 968), 20-21 Nov (HotNews);
  (2) RO and EN Wikipedia search for "Verifield" (presidential, European, local and Bucharest
  pages): the RO European-election page lists a Verifield **Bucharest** poll of 2-9 Mar 2024
  (aktual24.ro), and the local-election pages a Bucharest poll of 10-17 Apr 2024 (G4Media);
  (3) sondajeromania.ro `/institute/verifield` (no 2024 poll listed) and `/sondaje/2024`
  (no Verifield);
  (4) the T-061 inventory rows and every article they point to (images and links read);
  (5) web searches: Verifield by month (Aug, Sep, Oct, Nov 2024), the 15-30 Aug figures, the
  20-21 Nov figures, USR press releases (Agerpres), "sondaj intern USR".
  **Found outside T-061's list:** the Ziare.com article of 2024-09-12 09:04 (first
  publication of the 15-30 Aug poll, 7 candidates), the presidential slides embedded in the
  Libertatea (Aug), Digi24 (Oct), HotNews (1-6 Nov) and Libertatea (20-21 Nov) articles, the
  Libertatea article of 2024-11-22, and the **Verifield/USR PDF** linked by B1TV
  ("sondajul integral", Google Drive: methodology page plus a chart with the 1-6 and
  8-14 Nov waves). No other wave was found (none in Sep or late Oct 2024). Media reprints
  of polls already captured from a closer source were not added (owner decision, T-066):
  Libertatea 2024-10-14, Euronews 2024-10-15, zch.ro, bunaziuamaramures.ro, ziaruldeiasi.ro.
  USR's own press release of 2024-11-22 on Agerpres (dates, n, CATI, MoE; Lasconi and
  Simion 19%, Ciucă 8.6% only) was read but not archived (the client is stated by the
  archived Libertatea article too).
- 2026-12-02, **ep-2024 confirmed: no national Verifield poll.** The two Verifield
  publications of the window are Bucharest-only surveys commissioned by Nicușor Dan:
  2-9 Mar 2024 (a Bucharest European question, slide "Vot Europarlamentare") and
  10-17 Apr 2024 (mayor and General Council only). Both are listed under `ep-2024` as
  `excluded` / `out_of_scope` (POLL_INGESTION §0.5 item 8; local questions left to T-062),
  not archived, as T-066 did for the CURS Bucharest reports.
- 2026-12-02, **discrepancy 1 (Aug 2024: one poll or two?) resolved: two polls.** The
  Libertatea poll of 2024-08-28 (slide: Geoană 21.0, Ciolacu 17.2, Lasconi 15.3, Simion 14.1,
  Șoșoacă 13.9, Ciucă 7.3, Diaconescu 6.0, Kelemen 2.3, Birchall 1.7, Altul 1.1; no dates)
  and the 15-30 Aug poll (Ziare/Digi24 2024-09-12: Ciolacu 21.9, Geoană 17.8, Lasconi 16.3,
  Simion 14.9, Șoșoacă 12.9, Ciucă 5.9, Diaconescu 5; n = 1793) differ in every value, and
  the 15-30 Aug fieldwork ends after the 28 Aug publication, so the Libertatea poll cannot be
  that survey. Both are recorded; the first with empty dates (R-86, POLL_INGESTION §0.5
  item 9, as T-015 did for its parliamentary question).
- 2026-12-02, **discrepancy 2 (aktual24.ro HTTP 403) explained: not a Verifield row.** The
  aktual24.ro row that T-061 took from Wikipedia is in `data/polls/sociopol/inventory.csv`
  (Sociopol 7-9 Oct 2024), outside this task's scope; it was not changed. aktual24.ro
  answers HTTP 200 today (checked 2026-12-02, also for that Sociopol URL), so the Sociopol
  task can open it (Follow-ups). The only aktual24.ro Verifield publication is the Bucharest
  article above.
- 2026-12-02, **archive.** `verifield-doc-014` to `-023` (10 documents) with
  `sondaje archive`; titles passed through Python `subprocess` (no PowerShell encoding).
  Images (`-014`, `-017`, `-019`, `-022`) and the HotNews HTML (`-018`) are byte-identical to
  their snapshots (`-017` and `-019` are existing captures of 2026-11-27 and 2026-02-12).
  HTML `-015`, `-016`, `-020`, `-021` differ in bytes; each snapshot text was checked for the
  figures, dates, n and client (manifest notes). The Drive PDF (`-023`): Save Page Now followed
  the link to `drive.usercontent.google.com` and the tool did not find the snapshot under the
  view link; the snapshot was downloaded, its SHA-256 equals the download's, and it was passed
  with `--archive-url`. `sondaje archive` linked the Digi24 (2024-09-12) and B1TV URLs to the
  stale pre-T-061 rows 10 and 11 too; both lines were restored byte-identical (T-070 handles
  them).
- 2026-12-02, **double entry** (POLL_INGESTION §7). All six presidential polls are
  hand transcriptions (slides, a USR graphic, a PDF chart, and one prose list). Inputs in
  `build/double-entry/t068-inputs/` (git-ignored): the archived files (the three earlier
  HTML documents as their Wayback copies), plain-text extracts of the HTML, the PDF pages
  rendered at 200 dpi, the protocol, DATA_MODEL, registry copies, the inventory and manifest
  excerpts and a brief (`BRIEF.md`: the documents of each survey, the window, the owner
  conventions on "potrivit surselor" and unprinted bases; no values). **Pass A =
  claude-opus-5.5, pass B = claude-sonnet-5.5**, two separate sub-agents started with only
  those inputs, each writing only to its own `pass-a` / `pass-b` folders. First diffs:
  `-20240828`, `-20240830`, `-20241121`: 0 mismatches. `-20241009`: 2 (one label: A "Ana
  Birchal (independent)", B "Ana Bircal (independent)"; a 6x crop of `verifield-doc-017`
  shows "Birchal", B corrected). `-20241114`: 4 (two truncated labels: A "…Acțiunii…" /
  "…pentru…", B with a space before the ellipsis; the PDF text layer and the rendered page have
  no space, B corrected). `-20241106`: 33, all from one choice: A took the values from the
  "1 - 6 Noiembrie" series of the Verifield/USR PDF `verifield-doc-023`, B from the HotNews
  slide `verifield-doc-019`; the 14 shares, order, types and entities agree, the labels,
  document, source type, `sponsor_source` and row `verified` differ. Resolved for A: the
  pollster's own document wins over a media copy (POLL_INGESTION §0.3 rule 1); B was corrected.
  Re-diffs: **0 mismatches for all six.** Pass A's rows are the data, with one sentence added to
  two notes (the earlier ProTV and G4Media publications).
- 2026-12-02, **review** (§8). Every share, label and order of the six polls was compared with
  the archived originals (the four slides and the graphic at full size, the Oct labels
  cropped at 4-6x, the PDF page 2 rendered and its text layer, the Ziare and Digi24 prose). Sums:
  99.9, 94.7 (partial), 100.0, 100.0, 100.2, 100.1. The article texts agree with the charts for
  every candidate they list. Labels keep the printed typos ("Kelement Hunor", "Ana Birchal",
  "indepenedent"), spacing ("( din partea PSD)"), capitals ("Mircea GEOANA") and the two
  truncations with "…" of the PDF chart.
- 2026-12-02, **choices** (each also stated in the poll `notes`):
  1. *Bases:* the Aug slide prints "% voturi exprimate" and the Oct graphic "% total voturi
     exprimate" (`expressed_option`, quoted in the row notes). The other four print no base and
     show no undecided or non-response option, so `expressed_option` with a note (the
     established convention). No poll publishes the size of the base.
  2. *Mode:* "CATI (interviuri telefonice)" or "CATI (telefonic)" in every dated poll → `cati`.
     Population and geography: no publication states a universe ("reprezentativ pe variabilele
     socio-demografice", "Național" are not universes), so `population` and `population_geo`
     are empty and `target_scope = domestic`. Weighting: never described (`false`).
  3. *Sponsor:* Aug-28 `not_disclosed` (Libertatea: "realizat pentru USR de Verifield, potrivit
     surselor Libertatea", the owner decision of 2026-11-28 on the same article). 15-30 Aug
     USR / `party` / `media`: Digi24 states it in its own voice ("Sondaj Verifield la comanda
     USR") and Ziare.com too ("Sondajul a fost realizat la comanda USR"), although the Ziare.com
     lead also says "potrivit surselor Ziare.com". 7-9 Oct and 20-21 Nov: USR / `media` (the
     articles; the Oct graphic is USR's own, credited "Sursă: Verifield"). 1-6 and 8-14 Nov:
     USR / `pollster`, from the co-branding of `verifield-doc-023` (Verifield and USR logos on
     both pages; POLL_INGESTION §0.5 item 2). See Open questions.
  4. *The Verifield/USR PDF (`verifield-doc-023`)* is treated as the pollster's own document
     (`source_type = pollster`): Verifield's logo on both pages, a methodology page in the
     wording of Verifield's report of May 2025 (`verifield-doc-001`), linked by B1TV as "sondajul
     integral". Who uploaded it is not known (PDF author field: a personal name). So the 8-14 Nov
     poll is `verified = true`; for the 1-6 Nov poll the result rows are `verified = true` (shares
     checked against the PDF) and the poll row `false`, because its n, mode and margin of error
     come only from HotNews (DATA_MODEL §5.1: every value of the row).
  5. *Dates:* Ziare.com prints "în perioada 15-30" without a month; the month is from Digi24
     ("15-30 august") and the year from the publication date (POLL_INGESTION §0.1). The 1-6 Nov
     year is from the HotNews article of 2024-11-08. `published_date` is the earliest
     publication found (ProTV 2024-10-14 22:50 and G4Media 2024-11-22 11:59 are earlier on the
     same day than the archived articles; not archived).
  6. *Partial topline:* 15-30 Aug lists 7 candidates (sum 94.7), `topline_coverage = partial`.
  7. *Entities:* all 15 names are `pres-2024-r1` candidates (Diana Șoșoacă kept as published in
     the two August polls; her `excluded` entity_map row exists). "Alexandra Păcuraru" →
     `alexandra-bertalan-pacuraru`. No entity or entity_map row was added.
  8. *Inventory:* 9 new rows (7 `pres-2024-r1`, 2 `ep-2024` Bucharest `out_of_scope`); the 11
     T-061 rows resolved (11 + 7 = 18 rows: 11 `verified`, 7 `excluded` / `duplicate`).
- 2026-12-02, **no change to the analysis (acceptance criterion).** Procedure (as T-066/T-067):
  `uv run sondaje pipeline --site --build-dir build\t068\bp` with this branch's `data/`, then the
  same command after deleting `build\t068\bp`, with `--data-dir build\t068\base\data`, which is
  `data/` of `origin/main` (`fce1469`, the base of this branch, without the T-068 data), extracted
  with `git archive -o` and `tar`. Same code and the same build directory in both runs. SHA-256 of
  every file (scratch script, not committed): **193 files in both runs, 0 differences**; tree hash
  (SHA-256 of the sorted `hash  path` list)
  `cffbf99f5bfa2a8ba711f48706f1e3654d425d69d188ef88c1f5a1eafd8153eb` in both. Examples:
  `report/inventory.csv` `a39183fc…c9f8`, `site/surse/index.html` `7c1d53c9…4556`,
  `trust/scores.csv` `33f6842b…be7f`.
- 2026-12-02, **checks.** `uv sync` ok; `uv run pytest`: 854 passed; `uv run ruff check .` and
  `uv run ruff format --check .` pass; `uv run sondaje validate --against main`: 0 errors,
  104 warnings (R-33 colours, the existing R-83 and R-86, and one new R-86 for the Aug-28 poll,
  expected under POLL_INGESTION §0.5 item 9).
- **Gaps.** Aug-28 poll: no fieldwork dates, n, mode, margin of error (R-86). 15-30 Aug: only 7
  candidates published, no question wording. No poll publishes weighting, a universe, or the
  size of the expressed base. Four of six polls are media-only (`verified = false`); no
  Verifield report was found for them. The 1-6 Nov n, mode and margin of error are media-only.
  The PDF's uploader is not known (Open question 1).
- **Open questions for the owner** (each with the default applied):
  1. Is the Verifield/USR PDF on Google Drive the pollster's own document? Default: yes
     (`source_type = pollster`, `sponsor_source = pollster` by co-branding, 8-14 Nov
     `verified = true`). Alternative: a client's document crediting the pollster
     (`media`, `verified = false`, `sponsor_source = media`).
  2. 1-6 Nov: values from the PDF series rather than from the HotNews slide of the first
     publication (same 14 shares, other labels), with the poll row `verified = false` and the
     result rows `true`. Default: keep.
  3. 15-30 Aug: USR recorded as client (`media`) because Digi24 states it without a sourcing
     hedge, while the Aug-28 poll stays `not_disclosed`. Default: keep.

### Next steps
1. None for the data. The coordinator reviews; if `main` moves, rebase and rerun the checks
   and the build comparison.
2. T-070 brings `pres-2024-r1` into the analysis (stale rows 10-13 are its job).

- 2026-12-02 (coordinator): review passed (854 passed; ruff, format,
  `validate --against main` 0 errors, the one new R-86 warning expected).
  `pipeline --site` at this branch and at main into the same path: 193 files,
  0 differences. Spot check: `verifield-pres-2024-r1-20241114` matches
  `verifield-doc-023` page 2 (the orange "8 - 14 Noiembrie" bars) for all 14
  options (Ciolacu 26.3 … Altul 0.2).
- 2026-12-02 (coordinator), **owner decisions on PR #62:** the Google Drive
  PDF is Verifield's own document (`source_type = pollster`; 8–14 Nov
  `verified = true`); the 1–6 Nov shares come from the PDF and the poll stays
  `verified = false` (sample size, mode and margin of error from HotNews
  only); USR is the client of the 15–30 Aug poll and the 28 Aug poll's client
  is `not_disclosed`.

## Outcome
Status: **review**. Branch `task/T-068-polls-verifield-backfill` (commits `T-068: ...`;
`git log origin/main..task/T-068-polls-verifield-backfill`; key commits `ed28580` status,
`521f446` inventory and archive, `92d756f` poll data).

| Election | Polls | Final poll | Source |
|---|---|---|---|
| `pres-2024-r1` | 6 (Aug [no dates, published 28 Aug], 15-30 Aug, 7-9 Oct, 1-6 Nov, 8-14 Nov, 20-21 Nov 2024) | 20-21 Nov 2024, n = 1,803, CATI, ±2.31%: Ciolacu 24.5, Lasconi 19.0, Simion 19.0, Georgescu 10.6, Ciucă 8.6, Geoană 7.9, Diaconescu 5.1, Kelemen 3.4, Terheș 0.7, Birchall 0.6, Predoiu 0.2, Păcuraru 0.1, Popescu 0.1, Altul 0.3 (fieldwork ended 3 days before the vote) | 2 of 6 from the Verifield/USR PDF (`verifield-doc-023`: 8-14 Nov `verified = true`; 1-6 Nov shares verified, metadata from HotNews); 4 of 6 media-only (`verified = false`): Verifield slides in Libertatea (Aug-28, 20-21 Nov), USR's graphic in Digi24 (7-9 Oct), prose in Ziare.com (15-30 Aug, partial) |
| `ep-2024` | 0 (confirmed) | – | 2 Verifield Bucharest-only publications (2-9 Mar, 10-17 Apr 2024) listed as `out_of_scope` |

- **Data:** 6 polls, 70 result rows, 10 new archived documents (`verifield-doc-014` to `-023`),
  9 new inventory rows, 11 T-061 rows resolved (18 `pres-2024-r1` rows: 11 `verified`,
  7 `excluded` / `duplicate`). No registry or entity_map change.
- **Discrepancies:** Aug 2024 = two different surveys (values differ; the 15-30 Aug fieldwork
  ends after the 28 Aug publication). The aktual24.ro 403 row is a Sociopol row (Follow-ups);
  aktual24.ro answers today.
- **Found outside the indexes:** the 15-30 Aug poll (Ziare.com, Digi24), the Verifield/USR PDF,
  the slides of four polls, the Libertatea article of 2024-11-22.
- **Excluded:** 7 `duplicate` rows (media reports and the HotNews slide of 1-6 Nov; only
  `verifield-doc-007` and `-019` are archived); 2 `out_of_scope` Bucharest surveys (`ep-2024`).
- **Gaps:** see the Log.
- **Verification:** double entry on all six polls (Opus 5.5 vs Sonnet 5.5; final diffs 0
  mismatches); `pipeline --site` builds identical (193 files, tree hash in the Log); pytest
  854 passed; ruff check and format pass; `validate --against main` 0 errors.

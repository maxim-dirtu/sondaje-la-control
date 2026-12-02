---
id: T-068
title: "Polls: Verifield (backfill: Presidential 2024 R1)"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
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
- [ ] The inventory lists every publication found. Each one is extracted or
      excluded with a reason; the two discrepancies above are resolved or
      explained.
- [ ] Every extracted poll has an archived original (hash + Web Archive URL).
- [ ] Every poll transcribed by hand passed the double-entry diff (models of
      both passes in the Log).
- [ ] `uv run sondaje pipeline --site` gives a `build/` byte-identical to
      main's (hashes in the Log).
- [ ] `uv run sondaje validate --against main`, `uv run pytest`,
      `uv run ruff check .` and `uv run ruff format --check .` pass.
- [ ] The Outcome reports polls per election, the final poll's dates, the %
      from the original source, and the gaps.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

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

### Next steps
1. Build identity check (`pipeline --site`, this branch vs `origin/main` data, same build dir).
2. Checks (pytest, ruff, format, `validate --against main`), Outcome, status `review`.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

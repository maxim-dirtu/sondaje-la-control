---
id: T-067
title: "Polls: AtlasIntel (backfill: Presidential 2024 R1 and its one EP 2024 poll)"
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 6
depends_on: [T-061]
owner: agent (claude-sonnet)
branch: task/T-067-polls-atlasintel-backfill
methodology: [M-1.1, M-1.3, M-1.5, M-5.3]
created: 2026-12-02
updated: 2026-12-02
---

## Goal
Every published voting-intention poll by **AtlasIntel** for `pres-2024-r1`,
and its single `ep-2024` poll, captured as a **full topline**, with
transparency metadata and provenance. Neither election enters the analysis
yet (T-070), so `build/` does not change.

Windows (fieldwork end date; the MVP convention, owner 2026-12-02):
- `ep-2024`: 2024-02-10 to 2024-06-08 (120 days before 2024-06-09);
- `pres-2024-r1`: 2024-07-27 to 2024-11-23 (120 days before 2024-11-24).

## Context
- **Start from T-061's inventory** (`data/polls/atlasintel/inventory.csv`) and
  its coverage summary in the [T-061 Log](T-061-backfill-ep2024-pres2024r1.md):
  `pres-2024-r1` 3 polls (9–22 Nov 2024; final 20–22 Nov), from AtlasIntel's
  own report PDF (9–12 Nov) and media (Euronews, HotNews); `ep-2024` 1 poll
  (5–9 Apr 2024, 61 days out), Digi24 articles only, no report found.
  atlasintel.org's API now returns only the latest 10 polls; T-012's listing
  was used. Search again for anything T-061 missed (the house's own
  publications first; Wikipedia and aggregators are indexes only).
- Follow [POLL_INGESTION.md](../docs/POLL_INGESTION.md) step by step, as
  [T-012](T-012-polls-atlasintel.md) did. AtlasIntel's PDFs carry charts as
  images: render them (`render-pdf`) and use double entry (§7). Pass A and
  pass B are two sub-agents on **different models** (Sonnet and Opus), each
  given only the inputs and the protocol. Media-only polls are
  `verified = false` unless an original is found.
- Every option is recorded exactly as published, including other, undecided
  and non-response. Polled names not on the ballot get an entity and a
  `not_registered` entity_map row (T-061 Follow-ups). Candidates later
  excluded (`diana-iovanovici-sosoaca`) are kept as published (M-1.5).
- **Analysis scope:** both elections are outside
  `MethodologyConfig.analysis_elections` until T-070, so these polls must not
  change any output.
- **Not here:** the stale `excluded` inventory row of a 2024 presidential
  publication recorded before T-061 (atlasintel row 4; T-061 Follow-ups).
  Changing it changes the report's coverage table, so T-070 handles it.
- Wording follows [ADR-0003](../docs/decisions/0003-neutral-language.md).

## Scope
**In:**
- This house's inventory rows, poll files and archive manifest entries for
  `pres-2024-r1` and `ep-2024`.
- Append-only additions to the entity registry and the two elections'
  `entity_map.csv` (`not_registered` rows).

**Out:**
- Other houses; the stale pre-T-061 row (T-070); analysis.

## Acceptance criteria
- [x] The inventory lists every publication found for both elections. Each
      one is extracted or excluded with a reason.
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
- **AtlasIntel's own slides for the three media-only polls.** The 15-20 Nov, 20-22 Nov
  (`pres-2024-r1`) and 5-9 Apr 2024 (`ep-2024`) polls exist only as HotNews and Digi24
  articles and charts (`verified = false`). atlasintel.org lists no report for them
  (guessed poll-page addresses return "No reports found"; its API is unreachable from
  this machine and, per T-061, returns only the latest 10 polls). A search of
  AtlasIntel's social posts, or a request to AtlasIntel, could replace those media sources
  and also give the all-respondents bases (see Log, "choices" 5).
- **Local-election polls by AtlasIntel** (the Bucharest report of 28 May - 5 Jun 2024 and
  the Digi24 Bucharest poll of April 2024) are listed as `out_of_scope` rows under
  `ep-2024`, as T-066 did for CURS; T-062 may bring the 2024 local elections in.
- **Questions that are not a round-1 vote intention** are not recorded: the second-choice
  question of the 9-12 Nov report (pp. 8-10), the three presidential candidate scenarios
  of the 5-9 Apr 2024 poll (outside the `pres-2024-r1` window; Digi24 article listed as
  `out_of_window`), and the all-respondents time-series chart of the 15-20 Nov article.
  If the owner wants them as data, they need a schema decision.
- **Stale pre-T-061 inventory row** (atlasintel row 4, empty `election_id`) is unchanged,
  as the task requires; T-070 drops or re-points it. `sondaje archive` linked it to the new
  document when the report was archived; that link was reverted by hand so the row is
  byte-identical to before. Tool note: when two inventory rows share a URL, `archive`
  updates both.
- **Entity colours** are empty for the 2024 candidates (R-33 warnings, unchanged).

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created from T-061's coverage inventory
  (owner approval, 2026-12-02). The one `ep-2024` poll is included here rather
  than in a task of its own. Model: Sonnet (follows T-012's protocol), second
  double-entry pass on Opus.
- 2026-12-02, **setup.** Branch `task/T-067-polls-atlasintel-backfill` from
  `origin/task/T-066-polls-curs-backfill` (PR #59 not merged yet, checked again at the
  end: `origin/main` is still at `8a0c0f6`; rebase on `main` when it is). Worktree
  `E:\Projects\sondaje-wt\T-067`. `data/raw/` was empty in the new worktree.
- 2026-12-02, **discovery.** Sources searched:
  (1) EN Wikipedia "Opinion polling for the 2024 Romanian presidential election" and
  "2024 European Parliament election in Romania" (raw wikitext; indexes only): AtlasIntel
  rows 15-20 Nov and 20-22 Nov 2024 (and the post-vote 26-28 Nov, 1-4 Dec and 28 Nov - 5 Dec
  rows, which are round 2 / after the vote), 5-9 Apr 2024 (presidential scenarios, Digi24)
  and the 2023 polls (out of window); the EP page lists only the Bucharest report of
  6 Jun 2024;
  (2) sondajeromania.ro `/institute/atlas-intel` (search result): 5-9 Apr 2024 (Digi24) and
  26-28 Nov 2024 (HotNews), 14 AtlasIntel polls in all, none new;
  (3) atlasintel.org poll pages: the page of 14 Nov 2024 (report, 9-12 Nov) and the Bucharest
  page of 6 Jun 2024 were read; guessed pages for 21/22 Nov 2024 and 10 Apr 2024 return
  "No reports found"; the API `/api/public-polls/...` and the Web Archive CDX index were
  not reachable from this machine today (connection reset);
  (4) partner outlets: the HotNews and Digi24 articles of each poll (found through the
  Euronews article, which cites HotNews, and through the Digi24 article links); the three
  Digi24 articles of April 2024;
  (5) five web searches (round-1 presidential polls of Aug - Nov 2024; European polls of
  Apr - Jun 2024; sondajeromania.ro; the report of 15-20 Nov).
  **Nothing new compared with T-061's list** except that the 15-20 Nov poll's first
  publication is the HotNews article of 21 Nov 06:56 (T-061 had only the Euronews article
  that cites it). No AtlasIntel poll was found for 27 Jul - 8 Nov 2024 or for 10 Apr -
  8 Jun 2024. Polls outside the indexes: none (all four are on Wikipedia or
  sondajeromania.ro; the EP poll is only on sondajeromania.ro and in the Digi24 article).
- 2026-12-02, **archive.** `atlasintel-doc-022` (the report), `-023` / `-025` / `-027` (HotNews
  x2, Digi24 articles) and `-024` / `-026` / `-028` (their topline charts). Snapshots:
  identical for the report, `-023`, `-024`, `-026` and `-028` (the last uses an existing
  capture of 2024-05-19 after Save Page Now returned none); `-025` and `-027` (HTML) differ in
  bytes, and the sample size, dates, method and margin of error of each were found in the
  snapshot text (noted in the manifest). Titles were set afterwards from the inventory (PowerShell
  5 would corrupt the diacritics on the command line).
- 2026-12-02, **double entry** (POLL_INGESTION §7). Four polls, each transcribed twice from
  the archived files only, in isolated folders (`build/double-entry/<poll_id>/pass-a|pass-b/`,
  git-ignored): **pass A = claude-sonnet-5.5, pass B = claude-opus-5.5**, two separate sub-agents
  started with only the inputs, the brief and the protocol. First diff: `...-20241112` 0
  mismatches; `...-20241120`, `...-20241122`, `atlasintel-ep-2024-20240409` 2 each, all the
  same two cells: `document_id` and `source_url` (A: the chart image; B: the article). Both
  passes agreed on every share, label, order, `option_type`, `entity_id`, date, `sample_size`,
  `mode`, population, geography, sponsor and `sponsor_source`. Resolution: the poll's document is
  the **chart image**, because POLL_INGESTION §9 says `document_id` names the document the values
  were extracted from; the article is cited in `notes` for the dates, n, method and margin of
  error. Pass B was corrected and the diffs re-run: 0 mismatches for all four. Pass A's rows are
  the data; their `notes` were adjusted by hand for two facts that I found while reviewing
  (the report's second-choice question; the time-series chart).
- 2026-12-02, **review** (§8). Every share of the four polls was compared with the rendered
  report pages 4 and 5 and the three archived chart images, value by value: all agree, in
  the published order, with every option the charts show (no implied option, no computed
  other). The article texts' values agree with the charts for the candidates they list.
- 2026-12-02, **choices.**
  1. *Bases:* the report's p. 4 `[Toți alegătorii]` is `all_respondents` and p. 5 `[Voturi valide]`
     `expressed_option` (as in T-012); the three media polls have only the `[Voturi valide]`
     chart archived, so `expressed_option`; the base size is never published. "Vot nul / alb"
     is `blank_or_invalid`, "Nu știu" `undecided` (report, all respondents).
  2. *Mode:* only "recrutare digitală aleatorie (Atlas RDR)" is described, so `other`
     (DATA_MODEL §6.11), quoted in `notes`; counted as published.
  3. *Diaspora:* the 9-12 Nov report shows "Diasporă 2,5%" in its sample profile (p. 2) and
     a "Diasporă" subgroup (p. 6), so `residents_and_diaspora` / `total` (POLL_INGESTION §0.5
     item 3), as for the 1-3 May 2025 report. The articles of the three media polls say
     nothing about the sample's geography: `population_geo` empty, `domestic`.
  4. *Sponsor:* the report is co-branded "Sondaj Atlas-HotNews.ro" (cover, footers, logos):
     HotNews / `media` / `pollster` (§0.5 item 2). 20-22 Nov: the AtlasIntel chart carries
     the HotNews logo beside AtlasIntel's: HotNews / `media` / `pollster`; the article only says
     "obținut în exclusivitate de HotNews.ro". 15-20 Nov: the same words, no logo on the
     archived chart: `not_disclosed`. EP: "Sondaj AtlasIntel pentru Digi24", "realizat ... în
     exclusivitate pentru Digi24": Digi24 / `media` / `media` (T-012 treated "pentru HotNews"
     the same way). See Open questions.
  5. *Not recorded:* the 15-20 Nov article's time-series chart (12 and 20 Nov points for 8
     candidates, no non-vote options, base not printed on the chart) is not a full topline;
     the report's second-choice question (pp. 8-10); the demographic and past-vote tables.
  6. *Population:* "Electoratul României" in the report is `adults`; the articles state no
     universe (empty). `question_type`, `question_wording` and `weighting_published` are
     empty / `false` everywhere: no publication shows them (the report prints no
     question wording on the vote-intention pages). `margin_of_error` 2 (±2 p.p. / ±2%).
  7. *Dates:* the report prints no publication date: `published_date` 2024-11-14 is the
     atlasintel.org listing date. The HotNews and Digi24 dates are the articles' declared
     times. The EP fieldwork "5 aprilie - 9 aprilie" has no year; 2024 is fixed by the article
     (published 10 Apr 2024, about the June European elections). `headline = true` for every
     poll (one question per survey for these elections).
  8. *Entities:* all 14 presidential names are contestants of `pres-2024-r1`. EP: "Alianța
     PSD - PNL" → `psd-pnl`, "Dreapta Unită (USR - PMP - Forța Dreptei)" → `adu`, "AUR" →
     `aur` (as in T-066), "PRO România" → `pro-romania` (its `not_registered` row already
     exists), "PNȚCD" → `partidul-national-taranesc-crestin-democrat`, which is not one of the
     16 contestants in the BEC PV: new `not_registered` row in
     `data/elections/ep-2024/entity_map.csv`. No entity was added to the registry.
  9. *Duplicates:* the Euronews article (21 Nov 10:19) is a report of the HotNews article of the
     same morning and is `duplicate` of the 15-20 Nov poll. No `duplicate` rows for media
     reprints of the house's own report (owner decision, T-066): the HotNews article of 14 Nov
     on the 9-12 Nov report was not listed. The earlier Digi24 teaser (15:40) has no values or
     dates: `no_topline`.
- 2026-12-02, **no change to the analysis (acceptance criterion).** Procedure:
  `uv run sondaje pipeline --site --build-dir build\t067\bp` with this branch's `data/`, then
  the same command after a clean `build\t067\bp` with `--data-dir build\t067\base\data`, which is
  `data/` of `5deaf77` (the base of this branch, without the T-067 data), extracted with
  `git archive -o` and `tar`. Same code and the same build directory in both runs. SHA-256 of
  every file (scratch script, not committed): **193 files in both runs, 0 differences**; tree
  hash (SHA-256 of the sorted `hash  path` list)
  `a5c9eeaf744f3685197704445d24a2c5467a8c67d95f3a0e150ad74e5889e194`. Examples:
  `report/inventory.csv` `a39183fc…c9f8`, `site/surse/index.html` `43938571…47a1`,
  `trust/scores.csv` `33f6842b…be7f` (the same values as in the T-066 Log).
- 2026-12-02, **checks.** `uv run pytest`: 799 passed; `uv run ruff check .` and
  `uv run ruff format --check .` pass; `uv run sondaje validate --against main`: 0 errors,
  103 warnings (R-33 colours, plus the existing R-83 and R-86; none new).
- **Gaps.** No AtlasIntel report for the three media-only polls (`verified = false`);
  their all-respondents bases and the share of non-voters / undecided are not published in
  the archived charts; no question wording, weighting or base size for any poll; no
  mode channel (recruitment only); the three articles state no universe or geography; the
  report's publication date is the listing date.

### Next steps
1. None for the data. The coordinator reviews; PR #59 (T-066) merges first; then
   `git -C E:\Projects\sondaje-wt\T-067 rebase --onto origin/main origin/task/T-066-polls-curs-backfill`
   (this branch is based on T-066's tip, so only the T-067 commits move).
2. T-070 brings both elections into the analysis (the stale pre-T-061 row is its job).
- 2026-12-02 (coordinator): review passed after the rebase on `main`
  (806 passed; ruff, format, `validate --against main` 0 errors), also on a
  throw-away merge with T-053 (854 passed). `pipeline --site` at this branch
  and at main into the same path: 193 files, 0 differences. Spot check:
  `atlasintel-pres-2024-r1-20241112` matches `atlasintel-doc-022` page 5
  ("[Voturi valide]") for all 14 candidates (Ciolacu 25.4 … Predoiu 0.5).
- 2026-12-02 (coordinator), **owner decisions on PR #61:** the 15–20 Nov
  sponsor stays `not_disclosed`; HotNews is kept as co-branding on the
  20–22 Nov poll; Digi24 is kept as the media client of the EP poll; the
  15–20 Nov time series, the second-choice question and the April 2024
  scenarios are not recorded.

## Outcome
Status: **review**. Branch `task/T-067-polls-atlasintel-backfill` (commits `T-067: ...`;
`git log origin/task/T-066-polls-curs-backfill..task/T-067-polls-atlasintel-backfill`).

| Election | Polls | Final poll | Source |
|---|---|---|---|
| `pres-2024-r1` | 3 (9-12, 15-20, 20-22 Nov 2024) | 20-22 Nov 2024, n = 1,692, valid votes: Ciolacu 23.7, Lasconi 17.8, Simion 16.9, Ciucă 14.3, Georgescu 8.1, Geoană 6.9, Diaconescu 6.2, Kelemen 2.9, Terheș 1, Orban 0.8, Birchall 0.7, Predoiu 0.3, Bertalan-Păcuraru 0.2, Popescu 0.2 (fieldwork ended 2 days before the vote) | 1 of 3 from AtlasIntel's own report (9-12 Nov, `verified = true`); 2 of 3 from HotNews articles and their chart images (`verified = false`) |
| `ep-2024` | 1 (5-9 Apr 2024) | 5-9 Apr 2024, n = 1,764, valid votes: PSD-PNL 31.6, ADU 24.6, AUR 19.9, SOS 8, UDMR 4.9, REPER 3.3, PRO România 3, PUSL 2.4, Alt partid 1.5, PNȚCD 0.8 (61 days before the vote) | Digi24 article and its chart (`verified = false`); no report found |

- **Data:** 4 polls, 68 result rows, 7 new archived documents (`atlasintel-doc-022` to
  `-028`), 7 new inventory rows plus the 5 T-061 rows resolved (7 `verified`, 5 `excluded`),
  1 `not_registered` entity_map row (`ep-2024`, PNȚCD).
- **Share from the pollster's own source:** 1 of 4 polls (the 9-12 Nov report); the other 3
  are media-only (HotNews, Digi24).
- **Excluded (inventory):** Euronews article (`duplicate`), Digi24 teaser (`no_topline`),
  Digi24 presidential-scenario article of April 2024 (`out_of_window`), Bucharest local
  poll articles / report (2 `out_of_scope`).
- **Gaps:** see the Log (no report for the three media-only polls; no question wording,
  weighting or base size; recruitment-only mode).
- **Verification:** `uv run pytest` 799 passed; ruff check and format pass;
  `validate --against main` 0 errors; `pipeline --site` builds identical (193 files, tree
  hash in the Log); double entry on all four polls (Sonnet 5.5 vs Opus 5.5), final diffs
  0 mismatches.

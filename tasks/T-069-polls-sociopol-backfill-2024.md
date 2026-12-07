---
id: T-069
title: "Polls: Sociopol (backfill: EP 2024 and Presidential 2024 R1)"
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 6
depends_on: [T-061]
owner: agent (claude-opus)
branch: task/T-069-polls-sociopol-backfill
methodology: [M-1.1, M-1.3, M-1.5, M-5.3]
created: 2026-12-02
updated: 2026-12-07
---

## Goal
Every published voting-intention poll by **Sociopol** for `ep-2024` and
`pres-2024-r1`, captured as a **full topline**, with transparency metadata and
provenance. Neither election enters the analysis yet (T-070), so `build/`
does not change.

Windows (fieldwork end date; the MVP convention, owner 2026-12-02):
- `ep-2024`: 2024-02-10 to 2024-06-08 (120 days before 2024-06-09);
- `pres-2024-r1`: 2024-07-27 to 2024-11-23 (120 days before 2024-11-24).

## Context
- **Start from T-061's inventory** (`data/polls/sociopol/inventory.csv`) and
  its coverage summary in the [T-061 Log](T-061-backfill-ep2024-pres2024r1.md):
  `ep-2024` 3 polls (one undated; final 17–22 May); `pres-2024-r1` 7–8 polls
  (15 Aug – 8 Nov 2024). **Media only** (România TV, EVZ, Q Magazine, 60m.ro),
  often broadcast graphics. Discrepancies T-061 left open:
  - the România TV article of 2024-11-10 is dated 4–8 Nov by Wikipedia, but
    its text also carries "28 octombrie – 1 noiembrie" (the final poll's dates
    decide its distance from the election: 16 or 23 days);
  - the 2024-10-10 article quotes older fieldwork;
  - the "Feb 2024" poll (60m.ro) has no fieldwork dates.
- **Media-only sources need judgment,** as in [T-013](T-013-polls-sociopol.md):
  which publication is closest to the original, broadcast graphic versus
  article text (the graphic wins when they differ; the other value goes to
  `notes`), and the sponsor (M-5.3). Wikipedia and aggregators are indexes
  only.
- Follow [POLL_INGESTION.md](../docs/POLL_INGESTION.md) step by step.
  Graphics and prose go through double entry (§7): pass A and pass B are two
  sub-agents on **different models** (Opus and Sonnet), each given only the
  inputs and the protocol.
- Every option is recorded exactly as published, including other, undecided
  and non-response. Polled names not on the ballot get an entity and a
  `not_registered` entity_map row (T-061 Follow-ups). Candidates later
  excluded (`diana-iovanovici-sosoaca`) are kept as published (M-1.5).
- **Analysis scope:** both elections are outside
  `MethodologyConfig.analysis_elections` until T-070, so these polls must not
  change any output.
- **Not here:** the stale `excluded` inventory rows of 2024 presidential
  publications recorded before T-061 (sociopol rows 12–19; T-061 Follow-ups).
  Changing them changes the report's coverage table, so T-070 handles them.
  The `exit_poll` row (24 Nov 2024) stays excluded.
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
      one is extracted or excluded with a reason; the three discrepancies
      above are resolved or explained.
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
- **Stale pre-T-061 rows (T-070).** Sociopol inventory lines 12-19 are unchanged
  (checked byte-identical after archiving). Tool note, extending the T-068 follow-up:
  `sondaje archive` links every inventory row of the URL, also rows of **another
  election**: it set `document_id` on the stale lines 15, 17, 18 and on the
  `parl-2024-cd` line 8 (T-013's undated-ranking row of the 10 Nov 2024 article).
  All four were restored by hand. The tool could link only rows of the same
  `election_id` (or only `found` rows).
- **Undated party ranking (T-013 Follow-up 2).** The 24 Nov 2024 article
  (`sociopol-doc-003`) calls the ranking "penultimul sondaj Sociopol", and the 10 Nov 2024
  article (`sociopol-doc-060`) gives it next to the 4-8 Nov presidential shares. This
  supports, but does not state, a 4-8 Nov 2024 parliamentary question; the owner decision of
  T-013 still applies (`parl-2024-cd`, out of this task's scope).
- **Mirel Palada's Facebook page** is the first channel of most of these slides and
  texts (the media credit it), but scripts cannot read it. A manual capture of the
  posts (Feb - Nov 2024) could turn these media-only polls into pollster-sourced ones
  and recover the 4-12 Sep 2024 slide.
- **Toolkit (`sondaje archive`, 60m.ro).** Save Page Now ends on another 60m.ro URL
  (`...?tie-ajax-post=1`); the tool's lookup then found the correct same-day snapshot
  (`sociopol-doc-037`, `-058`). No action needed unless it recurs elsewhere.
- **Entity colours** are still empty for the 2024 entities (R-33 warnings, unchanged).

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created from T-061's coverage inventory
  (owner approval, 2026-12-02). Model: Opus (media-only sources, as T-013),
  second double-entry pass on Sonnet.
- 2026-12-07, **setup.** Branch `task/T-069-polls-sociopol-backfill` from `origin/main`
  (`0a54c94`), worktree `E:\Projects\sondaje-wt\T-069`. `data/raw/` was empty; the
  already archived `sociopol-doc-003` was not archived again (its manifest row is used by
  the `parl-2024-cd` poll); the double-entry passes read its Web Archive snapshot.
- 2026-12-07, **discovery.** Sources searched:
  (1) the 20 T-061 rows (inventory lines 76-95) and every article they point to (text and
  images read);
  (2) EN Wikipedia "Opinion polling for the 2024 Romanian presidential election" and "2024
  European Parliament election in Romania" (raw wikitext; index only): Sociopol EP Jan,
  Feb, 26 Mar-2 Apr, 17-22 May; presidential 9-17 Jul, 26 Aug-3 Sep, 7-9 Oct, 14-18 Oct,
  4-8 Nov (plus round 2 and the exit poll); RO Wikipedia (presidential 2024 and EP 2024
  pages): no round-1 Sociopol rows beyond the exit poll;
  (3) sondajeromania.ro `/institute/sociopol`: EP 2024-01-31, 2024-02-29, 2024-04-02,
  2024-05-22 (its "2024-02-01 — 2024-02-29" range is a month placeholder, not a date);
  (4) the 60m.ro `sociopol` tag pages 1-2 (all 2024 articles opened);
  (5) web searches: Sociopol EP Feb/Mar, Apr/May 2024; presidential 15-23 Aug, 4-12 Sep,
  Sep/Nov 2024, 28 Oct-1 Nov.
  **Found outside T-061's list:** Capital (2024-03-04) and Curs de guvernare (2024-03-05)
  with the fieldwork of the "Feb 2024" poll; DCNews (2024-08-25), the earliest publication
  of 15-23 Aug with the full slide and Sociopol's technical sheet; 60m.ro (2024-11-03), the
  earliest publication of 28 Oct-1 Nov with its slide; the Sociopol slides of eight surveys
  (60m.ro, Q Magazine, EVZ, DCNews, România TV, Deșteptarea). Polls outside the indexes
  (not in the Wikipedia tables): 15-23 Aug, 4-12 Sep and 28 Oct-1 Nov 2024 (already on
  T-061's list through the România TV sitemaps). **Not listed** (owner decision, T-066: no
  rows for media reprints of a poll already captured from a closer source): BZI.ro
  2024-05-24 (same slide file as EVZ, 50 minutes earlier), 60m.ro 2024-08-25/26, 2024-09-04
  and 2024-11-11, Antena 3 CNN 2024-11-03, EVZ 2024-09-15, Gazeta Nord-Vest 2024-09-15. Also
  not listed: 60m.ro 2024-10-09 (Palada's comment on Geoană, no shares) and 60m.ro
  2024-10-20 ("sondaj ... transmis 60M.RO de surse politice": tagged `sociopol` but the text
  names no pollster). No other Sociopol survey was found for 10 Feb-8 Jun or 27 Jul-23 Nov
  2024 (none in late Sep, none after 4-8 Nov before the vote).
- 2026-12-07, **discrepancy 1 (10 Nov article, 4-8 Nov or 28 Oct-1 Nov?) resolved: the
  final poll is 4-8 Nov 2024 (16 days before the vote).** The 10 Nov article
  (`sociopol-doc-060`) gives eight shares and no dates; its "28 octombrie – 1 noiembrie
  2024" paragraph sits under the heading "Penultimul sondaj SOCIOPOL" and repeats the
  4 Nov article on the previous survey (28, 21, 16, 12, 9, 8). The România TV article of
  24 Nov (`sociopol-doc-003`) quotes the Facebook text of "cel mai recent sondaj Sociopol
  privind turul întâi ..., realizat în perioada 4 – 8 noiembrie 2024" (n = 1,001, CATI,
  ±3.2%, client România TV) with the same eight shares, and embeds the slide
  (`sociopol-doc-061`) that prints them.
- 2026-12-07, **discrepancy 2 (10 Oct article quotes older fieldwork) resolved: it is the
  first publication of the 7-9 Oct 2024 poll.** Its 11 shares (Ciolacu 26 ... Păcuraru 0)
  are the "primul val fără Șoșoacă" survey; the "4 – 12 septembrie" and "26 august – 3
  septembrie" passages further down are quotes of the two earlier surveys. The 14 Oct
  article (`sociopol-doc-054`) quotes Palada's Facebook text with the same shares, dated
  7-9 Oct 2024, n = 1,004, and embeds the slide (`sociopol-doc-055`). The slide lists
  Predoiu 0, Birchall 0 and "Altul" 0 but not Păcuraru, while the 10 Oct prose lists
  "Alexandra Pacuraru – 0%" and not the other three: the slide is used, the prose in
  `notes`.
- 2026-12-07, **discrepancy 3 ("Feb 2024", no dates) resolved: fieldwork 28 Feb - 2 Mar
  2024, inside the window.** Capital ("SOCIOPOL anunță ...": n = 1,003, 28 Feb - 2 Mar,
  telephone interviews) and Curs de guvernare (same dates, ±3.2%). Two scenarios on two
  slides; scenario A (joint PSD-PNL list) is the headline, because Curs de guvernare says
  the survey was the first after the official announcement of joint PSD-PNL lists
  (POLL_INGESTION §0.5 item 1). The 60m.ro article (`sociopol-doc-037`, 2024-03-04 08:08)
  is the earliest publication found and the document of both polls (R-63).
- 2026-12-07, **aktual24.ro row (T-068 Follow-up) resolved.** The page answers HTTP 200:
  Aktual24 of 2024-10-11 06:00 UTC quoting Palada's Facebook comment with the 11 shares of
  the 10 Oct România TV article, no dates or n. Row moved from Wikipedia provenance to the
  publication itself and `excluded` / `duplicate` of `sociopol-pres-2024-r1-20241009`.
- 2026-12-07, **archive.** `sociopol-doc-037` to `-061` (25 documents) with `sondaje
  archive`, titles passed through Python `subprocess`. Images (12) are byte-identical to
  their snapshots (`-059` is an existing capture of 2026-01-02). HTML (13): Curs de
  guvernare identical after gzip decompression; the other 12 differ in bytes, and each
  snapshot's text was checked by script for the passages used (dates, n, shares, slide file
  names; manifest notes). Q Magazine answers with a reCAPTCHA page, so `sociopol-doc-042` is
  its raw Web Archive capture of 2024-04-09 (`--file` + `--archive-url`, as T-013 did for the
  CNA decision). Hosts that failed: media.evz.ro (timeout; the same file was taken from
  evz.ro, byte-identical to BZI's copy) and media.capital.ro (timeout; the Capital slides are
  the same as 60m.ro's). `sondaje archive` linked the stale lines 15, 17, 18 and the
  `parl-2024-cd` line 8 to the new documents; all four were restored byte-identical.
- 2026-12-07, **double entry** (POLL_INGESTION §7). Every poll is a hand transcription
  (slides, one broadcast graphic, prose). Inputs in `build/double-entry/t069-inputs/`
  (git-ignored): the archived files (doc-003 as its Wayback copy), plain-text renderings of
  the HTML, the manifest excerpt, registry copies, the protocol, DATA_MODEL, ADR-0003,
  ADR-0012 and a brief (`BRIEF.md`: the documents of each survey, the windows, the house's
  conventions; no values). **Pass A = claude-opus-5.5, pass B = claude-sonnet-5.5**, two
  separate sub-agents started with only those inputs, each writing only to its own folder.
  Both wrote the same 11 polls and 120 result rows. First diff: **6 mismatches**, all in
  `polls.csv`, none in the shares, labels, order, types or entities:
  1-2. `scenario` of the two Feb polls (A described the headline scenario, B left it empty;
  different paraphrases of scenario B): free text, A's wording kept (as T-013), B corrected;
  3-5. `population_geo` of 28 Feb-2 Mar (both scenarios) and 14-18 Oct (A `residents`, B
  empty): the universe reads "populația adultă, neinstituționalizată a României" / "... din
  România", with no residence statement; this project records "electoratul din România"
  with an empty geography (AtlasIntel), so B is right, A corrected;
  6. `topline_coverage` of 4-12 Sep (A `full`, B `partial`): eight names, no catch-all, sum
  99, from a media list; `partial`, as T-013 did for lists without an "others" option; A
  corrected. Re-diff: **0 mismatches.** Pass A's rows are the data; after the diff their
  `notes` were adjusted (the geography and coverage sentences above, local times, the
  Șoșoacă wording).
- 2026-12-07, **review** (§8). Every share, label and order of the 11 polls was compared
  with the archived slides at full size, the 4-12 Sep graphic and the article lists; all
  agree. Sums: 100 for the ten slide polls, 99 for 4-12 Sep (partial). The article texts
  agree with the slides for every option they list, except Capital's "AUR 20%" in scenario
  A (slide 28) and the 10 Oct prose's Păcuraru/Predoiu/Birchall (above), both in `notes`.
- 2026-12-07, **choices** (each also stated in the poll `notes`):
  1. *Documents.* A Sociopol slide (Sociopol's chart, question and base line, mostly with a
     Facebook file name) is the poll's document with `source_type = pollster`, and the poll
     is `verified = false` (republished by media, metadata from media), as T-013 did for
     `sociopol-doc-030` (a slide without logo). Exceptions: the Feb survey (two slides, so
     the 60m.ro article is the document of both polls, R-63) and 4-12 Sep (no slide; the
     România TV article's list, with its broadcast graphic archived).
  2. *Base.* Every slide prints only "% din răspunsurile valide ale celor care estimăm că ar
     merge la vot (VOTANȚI HOTĂRÂȚI, X% din tot. pop.)": `expressed_option`, quoted in
     `notes`; 4-12 Sep has no base and no non-vote option: `expressed_option` with a note.
  3. *Mode, universe, weighting.* "interviuri telefonice (CATI)" → `cati`; "interviuri
     telefonice" / "telefonic" alone → `cati` with a note. "populația adultă
     (neinstituționalizată) cu rezidența în România" → `adults` / `residents`; without
     "rezidența" → `adults`, geography empty. 17-22 May: no mode or universe published
     (empty). Weighting is published only for 15-23 Aug (DCNews technical sheet).
  4. *Client.* România TV / `media` / `media` for 4-12 Sep ("SURSĂ: Sondaj Sociopol la
     comanda România TV" in the article and on the graphic) and 4-8 Nov ("Sondajul a fost
     realizat la comanda postului de televiziune România TV", in the text block of the
     24 Nov article). All others `not_disclosed` ("în exclusivitate", "prezentat în
     exclusivitate de România TV" are not client statements). 14-18 Oct: România TV's
     broadcast graphic (lead image of the 20 Oct article, a `duplicate` row) ends at "SURSA:
     Sondaj Sociopol la comanda Români", cut off; not recorded (Open question 3).
  5. *Entities.* "Alianța (Electorală) PSD PNL" → `psd-pnl`; "Alianța (Dreapta Unită) USR
     PMP FD" → `adu`; "AUR" → `aur` (as T-066/T-067); "PU-SL" → `pusl`; "PER" → `per`, not
     on the ep-2024 ballot: **new `not_registered` row in
     `data/elections/ep-2024/entity_map.csv`**; "Pro România" → `pro-romania` (row exists);
     "AD" → `partidul-alternativa-dreapta` (EVZ names "Alternativa Dreaptă" for the May
     survey; R-62 keeps the label on one entity); "RS", "PP", "PDU" → `rs`,
     `partidul-patriotilor`, `partidul-diaspora-unita` (the only ep-2024 contestants with
     those initials; the May slide lists exactly the 12 non-independent contestants);
     "PRS" (Feb, 0%) is not spelled out anywhere and matches no registry entity: `other`
     without `entity_id`, noted (Open question 4). "Independenți (*)" (spontaneous, per the
     slide's footnote) and "Candidați independenți" → `other`. "Diana ȘOȘOACĂ (SOS Rom)"
     → `diana-iovanovici-sosoaca` (kept as published, M-1.5). No registry entity added.
  6. *Catch-alls* printed with 0 ("Alți candidați", "Altul", "Alții (sub 1%)") are recorded
     with the printed value, no qualifier (T-013).
  7. *Dates.* `published_date` is the earliest publication found: 60m.ro 2024-03-04, Q
     Magazine 2024-04-05, BZI/EVZ 2024-05-24, DCNews 2024-08-25, România TV 2024-09-04,
     2024-09-14, 2024-10-10 and 2024-11-10, Deșteptarea 2024-10-20, 60m.ro 2024-11-03.
  8. *Inventory.* 15 new rows; the 20 T-061 rows resolved: `ep-2024` 10 `verified` + 1
     `out_of_window` (Jan); `pres-2024-r1` 16 `verified`, 6 `excluded` / `duplicate`
     (România TV 25 Aug, 5 Sep, 20 Oct, 4 Nov; Mediaflux; Aktual24), 1 `out_of_window` (Jul),
     1 `exit_poll`. No row is left `found`.
- 2026-12-07, **no change to the analysis (acceptance criterion).** Procedure (as
  T-066-T-068): `uv run sondaje pipeline --site --build-dir build\t069\bp` with this
  branch's `data/`, then the same command after deleting `build\t069\bp`, with
  `--data-dir build\t069\base\data`, which is `data/` of `origin/main` (`0a54c94`, the base of
  this branch, without the T-069 data), extracted with `git archive -o` and `tar`. Same code
  and the same build directory in both runs. SHA-256 of every file (scratch script, not
  committed): **193 files in both runs, 0 differences**; tree hash (SHA-256 of the sorted
  `hash  path` list) `b5f392e488e8987b1c4a9dd8320e2ad8aa5a402825e0b95497047c522b35bbb5` in
  both. Examples: `report/inventory.csv` `a39183fc…c9f8`, `site/surse/index.html`
  `4a511134…bdee`, `trust/scores.csv` `33f6842b…be7f`.
- 2026-12-07, **checks.** `uv sync` ok; `uv run pytest`: 865 passed; `uv run ruff check .`
  and `uv run ruff format --check .` pass; `uv run sondaje validate --against main`: 0 errors,
  104 warnings (R-33 colours and the existing R-83/R-86; none new).
- **Gaps.** All 11 polls are `verified = false` (no Sociopol channel was readable; the
  slides come through media). 4-12 Sep: no slide, eight names only (partial), no universe,
  no question list. 17-22 May: mode and universe not published. "PRS" not identified.
  Weighting published for one poll (15-23 Aug); `sample_size_expressed` never published
  (only the "VOTANȚI HOTĂRÂȚI, X% din tot. pop." share). Client stated (by media) for two
  polls. `sociopol-doc-048` exists only at 1200 px. The Capital slide images could not be
  downloaded.
- **Open questions for the owner** (each with the default applied):
  1. Sociopol slides without a logo, re-uploaded by media from Palada's Facebook page, are
     the pollster's own documents (`source_type = pollster`, poll `verified = false`), as
     T-013 did for `sociopol-doc-030`. Default: keep. Alternative: `media`.
  2. The Q Magazine article of 26 Mar-2 Apr is signed by Mirel Palada, Sociopol's director,
     with the methodology: a pollster publication? Default: no (`media`, poll `verified =
     false`). Alternative: `source_type = pollster` for `sociopol-doc-042` and the poll
     `verified = true`.
  3. 14-18 Oct client: România TV's graphic is cut at "la comanda Români". Default:
     `not_disclosed`. Alternative: archive the 20 Oct article and its graphic and record
     România TV / `media` / `media` (the 4-12 Sep graphic of the same series reads "la
     comanda România TV").
  4. "PRS" (Feb 2024, 0%): default `other` without entity. Alternative: identify the party
     from a source outside these publications and add it.
  5. 4-8 Nov client sentence: it sits in the block that reproduces Sociopol's methodology
     text, but the article does not attribute it to Palada. Default: `sponsor_source =
     media`. Alternative: `pollster`.

### Next steps
1. None for the data. The coordinator reviews; if `main` moves, rebase and rerun the
   checks and the build comparison.
2. T-070 brings both elections into the analysis (stale lines 12-19 are its job).
- 2026-12-07 (coordinator): review passed (865 passed; ruff, format,
  `validate --against main` 0 errors). `pipeline --site` at this branch and
  at main into the same path: 193 files, 0 differences; also a throw-away
  merge with T-052 (890 passed). Spot check: `sociopol-pres-2024-r1-20241108`
  matches the slide `sociopol-doc-061` (Ciolacu 29 … Alții 0); the Web
  Archive copy downloads with the manifest's SHA-256 (the 2026-12-07
  snapshot dates are today's, not a typo).
- 2026-12-07 (coordinator), **owner decisions on PR #65:** Sociopol slides
  without a logo count as the pollster's own (as T-013); the Q Magazine
  article signed by Sociopol's director is a `media` source, not verified;
  14–18 Oct client `not_disclosed` (caption cut off); 4–8 Nov client with
  `sponsor_source = media`; "PRS" recorded as `other` with no entity.

## Outcome
Status: **review**. Branch `task/T-069-polls-sociopol-backfill` (commits `T-069: ...`;
`git log origin/main..task/T-069-polls-sociopol-backfill`; key commits `b229b4b` status,
`473a8d4` inventory, `2b6c668` archive, `1ae02ff` poll data, `c98f2ad` manifest notes).

| Election | Polls | Final poll | Source |
|---|---|---|---|
| `ep-2024` | 4 from 3 surveys: 28 Feb-2 Mar 2024 (scenario A headline, scenario B), 26 Mar-2 Apr, 17-22 May | 17-22 May 2024, n = 1,001, ±3.2%: Alianța Electorală PSD PNL 47, AUR 21, Alianța Dreapta Unită USR PMP FD 15, UDMR 5, REPER 4, Candidați independenți 4, SOS România 2, PU-SL 2, PRM 0, AD 0, RS 0, PP 0, PDU 0 (18 days before the vote) | Sociopol slides republished by media (60m.ro, Q Magazine, EVZ); metadata from Capital, Curs de guvernare, Q Magazine (Palada's article), România TV |
| `pres-2024-r1` | 7: 15-23 Aug, 26 Aug-3 Sep, 4-12 Sep, 7-9 Oct, 14-18 Oct, 28 Oct-1 Nov, 4-8 Nov 2024 | 4-8 Nov 2024, n = 1,001, CATI, ±3.2%, client România TV (media): Ciolacu 29, Simion 21, Ciucă 15, Lasconi 12, Geoană 9, Diaconescu 9, Terheș 3, Kelemen 2, Alții (sub 1%) 0 (16 days before the vote) | 6 from Sociopol slides republished by media (DCNews, România TV, Deșteptarea, 60m.ro); 4-12 Sep from the România TV article's list (partial) |

- **Data:** 11 polls, 120 result rows, 25 new archived documents (`sociopol-doc-037` to
  `-061`), 15 new inventory rows, the 20 T-061 rows resolved, 1 `not_registered` entity_map
  row (`per`, ep-2024). No registry entity added.
- **% from the original source:** 0 of 11 `verified` (no Sociopol channel readable); the
  shares of 10 of 11 polls come from Sociopol's own slides (8 polls have the slide as their
  document, `source_type = pollster`; the two Feb scenarios cite their slides from the
  article document); 4-12 Sep is media-only.
- **Discrepancies:** all three resolved (final poll 4-8 Nov, 16 days; the 10 Oct article is
  the 7-9 Oct poll; "Feb 2024" = 28 Feb-2 Mar 2024), plus the aktual24.ro row (HTTP 200,
  `duplicate`).
- **Found outside the indexes:** 15-23 Aug, 4-12 Sep and 28 Oct-1 Nov 2024 (not in the
  Wikipedia tables); the fieldwork of the Feb poll (Capital, Curs de guvernare); eight
  Sociopol slides.
- **Excluded:** 6 `duplicate` (media reports), 2 `out_of_window` (Jan and Jul 2024), 1
  `exit_poll`.
- **Gaps and open questions:** see the Log.
- **Verification:** double entry on all 11 polls (Opus 5.5 vs Sonnet 5.5; 6 mismatches
  resolved, final diff 0); `pipeline --site` builds identical (193 files, tree hash in the
  Log); checks in the Log.

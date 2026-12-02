---
id: T-067
title: "Polls: AtlasIntel (backfill: Presidential 2024 R1 and its one EP 2024 poll)"
status: in-progress            # todo | in-progress | review | done | blocked | dropped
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
- [ ] The inventory lists every publication found for both elections. Each
      one is extracted or excluded with a reason.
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
  (owner approval, 2026-12-02). The one `ep-2024` poll is included here rather
  than in a task of its own. Model: Sonnet (follows T-012's protocol), second
  double-entry pass on Opus.
- 2026-12-02, **setup.** Branch `task/T-067-polls-atlasintel-backfill` from
  `origin/task/T-066-polls-curs-backfill` (PR #59 not merged yet; rebase on `main`
  when it is). Worktree `E:\Projects\sondaje-wt\T-067`.
- 2026-12-02, **data recorded (interim entry; see Next steps).** 4 polls
  (`pres-2024-r1`: 9-12, 15-20 and 20-22 Nov 2024; `ep-2024`: 5-9 Apr 2024), 68 result
  rows, 7 new archived documents (`atlasintel-doc-022` to `-028`), inventory
  rows for every publication found, one `not_registered` entity_map row.

### Next steps
1. Build-identity check (`pipeline --site`, same `--build-dir`, with and without
   this data), then the full Log (discovery, double entry, choices, gaps).
2. Outcome, `status: review`, final checks.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

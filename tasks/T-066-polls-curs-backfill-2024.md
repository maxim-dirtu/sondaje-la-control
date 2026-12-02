---
id: T-066
title: "Polls: CURS (backfill: EP 2024 and Presidential 2024 R1)"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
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
  (owner approval, 2026-12-02). Model: Sonnet (follows T-014's protocol),
  second double-entry pass on Opus.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

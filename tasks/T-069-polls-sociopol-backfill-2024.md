---
id: T-069
title: "Polls: Sociopol (backfill: EP 2024 and Presidential 2024 R1)"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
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
- [ ] The inventory lists every publication found for both elections. Each
      one is extracted or excluded with a reason; the three discrepancies
      above are resolved or explained.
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
  (owner approval, 2026-12-02). Model: Opus (media-only sources, as T-013),
  second double-entry pass on Sonnet.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

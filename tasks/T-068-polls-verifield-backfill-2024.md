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

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

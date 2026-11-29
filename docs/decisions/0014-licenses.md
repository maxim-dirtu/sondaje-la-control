# ADR-0014: Licenses: MIT for code, CC BY 4.0 for data and graphics

- **Status:** Accepted
- **Date:** 2026-11-29 (owner decision given in chat with the coordinator)
- **Related:** PLAN Q2, ADR-0013, T-052, T-054, T-057

## Context
Embeds, image exports, CSV downloads and a journalist page all need clear
reuse terms. Until now the license was an open question (PLAN Q2).

## Decision
- **Code:** MIT.
- **Data we produce and our graphics** (canonical CSVs, derived metrics,
  charts, share images, exports): Creative Commons Attribution 4.0 (CC BY 4.0).
  Reuse is free, including commercial reuse by news outlets, with attribution
  and a link.
- **Third-party material** (pollsters' reports and the archived copies of
  their documents, official AEP/BEC documents) is not relicensed. We link to
  it and keep archived copies for verification only.
- The `LICENSE` files and the attribution string are added before launch
  (T-052). The legal review (T-054) checks the wording.

## Consequences
- News sites, most of which are commercial, can reuse charts and data without
  asking.
- Anyone may republish the data with their own framing. Attribution and the
  link back to the full view (ADR-0013) are the only safeguard.

## Alternatives considered
- **CC BY-NC 4.0:** limits reuse by commercial news sites, which are the main
  target. Rejected.
- **Deciding later:** would block the journalist page and the reuse terms.
  Rejected.

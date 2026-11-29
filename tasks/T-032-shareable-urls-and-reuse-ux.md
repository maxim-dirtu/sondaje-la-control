---
id: T-032
title: Shareable URLs and share/embed/export UX concept
status: in-progress
phase: 3
depends_on: [T-031]
owner: "agent:opus T-032"
branch: task/T-032-shareable-urls
methodology: [M-2.5, M-3.2, M-5.2]
created: 2026-11-29
updated: 2026-11-29
---

## Goal
A stable URL scheme for every shareable item, and a UX concept for sharing a
finding, exporting it, and reusing it in an article, in line with
[ADR-0013](../docs/decisions/0013-distribution-and-reuse.md).

## Context
- The owner wants organic reach through shares and journalist reuse. The
  principles and the owner's decisions are in ADR-0013, and the licenses in
  [ADR-0014](../docs/decisions/0014-licenses.md). The brainstorm input is
  [docs/ux/distribution-playbook-input.md](../docs/ux/distribution-playbook-input.md);
  it was written for "polling stations", so adapt it to pollsters and elections.
- This task runs in parallel with T-030. T-030 uses routes keyed by registry
  IDs; this task writes down the exact scheme, and T-030 adopts it if it is
  ready in time (otherwise a Follow-up of T-030).
- Nothing here goes public. The build of these features is T-055…T-057.

## Scope
**In:**
- `docs/ux/sharing.md` (new): the list of shareable items (pollster card,
  election page, house × party heatmap, pollster comparison, single finding),
  the URL pattern of each, and how a comparison encodes its selection.
- Mock-ups in `docs/ux/mockups/` (reusing `tokens.css` and `components.css`),
  with clearly fictitious data:
  - the share control and its states (menu, copied, fallback);
  - Open Graph preview images (1200×630) for a pollster card, an election and
    a single finding, showing how the caveats of ADR-0013 point 2 fit;
  - the "use in an article" panel: image download (PNG/SVG), CSV, the
    attribution string, and a disabled "interactive embed (later)" state;
  - a wireframe of the journalist page ("Pentru jurnaliști").
- Draft neutral captions and labels, marked as drafts for T-051.

**Out:**
- Any working implementation, hosting, or analytics (T-050, T-055…T-058).
- Final Romanian copy (T-051) and the reuse terms text (T-057).

## Acceptance criteria
- [ ] Each shareable item has a URL pattern built only from stable registry
      IDs and documented parameters.
- [ ] Each preview image and export mock-up shows the uncertainty, the
      provisional/certainty label, the baseline, the data date and a link
      back (ADR-0013 point 2), and stays legible at phone width.
- [ ] No mock-up or caption uses accusatory wording ([ADR-0003](../docs/decisions/0003-neutral-language.md)).
- [ ] The concept states what T-050 needs from the web stack (crawlable
      per-page metadata, image generation from `build/`).

## Follow-ups

## Log
- 2026-11-29: URL scheme published in `docs/ux/sharing.md` (first commit, so
  that T-030 can adopt it). Choices: state in the path, not the query string
  (static site, crawlers without JavaScript); English route keywords
  (identifiers, independent of the T-051 copy; open question 1 for the
  owner); comparison = 2–4 `pollster_id` path segments in ascending ASCII
  order; single finding = `/findings/{pollster_id}/{entity_id}/{scope}/{measure}/`
  with `scope` = `election_id` or `all` and `measure` = `final` (M-2.5) or
  `campaign` (M-3.2); the campaign timeline is the `campaign` finding page.

## Outcome

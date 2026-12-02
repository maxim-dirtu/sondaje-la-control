---
id: T-056
title: "Journalist toolkit: export images, CSV per page and the data page"
status: todo            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-052, T-055]
owner: null
branch: null
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
A journalist can take any shareable chart as PNG or SVG, and the numbers behind
any page as CSV. Each export carries its caveats and the attribution. The
data page `/date/` lists every download. Interactive embeds come later.

## Context
- **The spec is written:** [sharing.md](../docs/ux/sharing.md):
  - §4.3 assets (`chart.png` 1200×800 at 2×, `chart-portrait.png`
    1080×1350 at 2×, `chart.svg`, `data.csv`);
  - §10 the "Use in an article" panel (export image, attribution string,
    CSV with caveat columns);
  - §7 what travels with every export;
  - §14 points 3, 4 and 12.
  See also [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md)
  (images and CSV first, embeds later) and
  [ADR-0014](../docs/decisions/0014-licenses.md) (CC BY 4.0, attribution).
- The renderer and fonts come from the T-050 ADR and the T-055 code. This
  task depends on T-055 so that two agents never edit the image code at
  once (changed from the first plan, coordinator, 2026-12-02).
- Exports are public-mode only. In pre-launch mode the panel and `/date/` are
  hidden or marked as not yet available (decide with the T-052 modes).

## Scope
**In:**
- `chart.png`, `chart-portrait.png` and `chart.svg` for every shareable page
  whose chart renders cleanly. Pages without such a chart are listed in the
  Log and offer no image.
- `data.csv` for every shareable page, with the identity and caveat columns
  of §10.3, and the reference and uncertainty fields of the T-055 preview
  contract. A metric without an interval says so; it never exports a
  sensitivity range as an interval.
- The "Use in an article" panel (§10): download links, the attribution
  string (as reviewed by T-051), and the licence link.
- `/date/`:
  - the canonical CSVs and the derived tables, from an **explicit allowlist**;
  - their licence and data date;
  - a manifest with SHA-256 hashes.
  Never copy `data/` wholesale: `data/raw/` holds third-party documents kept
  for verification only (ADR-0014). A test checks that no file outside the
  allowlist (and no PDF or HTML from `data/raw/`) reaches the output.
- Tests:
  - each export carries the caveat columns or band, and the attribution;
  - the values equal the page's values (one source, ADR-0013 point 4);
  - file sizes stay within the limits.
- `docs/ux/sharing.md` §10: update it to what was built.

**Out:**
- Interactive embeds `/incorporare/` (§14 point 12). Propose them as a
  Follow-up with an effort estimate.
- Open Graph images (T-055) and measurement (T-058).

## Decisions the task must make and log
1. **Which pages offer which formats.**
2. **What `/date/` publishes** (raw canonical CSVs, derived tables, or both),
   and its folder layout.
3. **SVG text:** text kept as text (fonts needed) or converted to paths.

## Acceptance criteria
- [ ] Every shareable page in public mode has `data.csv`, and the image
      exports where its chart allows. Each export has the caveats and the
      attribution (tested).
- [ ] `/date/` lists every download with its licence, data date and hash.
- [ ] Export values equal the page values (tested on samples).
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5.
  Depends on T-055 as well, to share the renderer without parallel edits.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

---
id: T-055
title: "Share-ready pages: Open Graph metadata, preview images, share actions"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-052]
owner: agent (claude-opus)
branch: task/T-055-share-ready-pages
methodology: []
created: 2026-12-02
updated: 2026-12-07
---

## Goal
Every shareable page has per-page metadata and an `og.png` preview generated
from the same `build/` values as the page, with its caveats. It also has
share actions that work without third-party scripts. All of this is switched
on only in public mode.

## Context
- **The spec is written:** [sharing.md](../docs/ux/sharing.md):
  - §4.3 per-page assets;
  - §7 what travels with every preview;
  - §8 Open Graph previews (layout, legibility at phone width, content per
    item, states, metadata per page, generic preview);
  - §11 share control;
  - §13 copy, as reviewed by T-051;
  - §14 points 2, 3, 10 and 11.
  See also [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md) and
  the mock-ups in `docs/ux/mockups/`.
- **The T-050 ADR** sets the renderer, the fonts, and the
  `data_version` cache key. **T-052** sets the modes, canonical tags and
  routes.
- **Owner decisions:**
  - Q4 (2026-12-02): grades are public by name after the right of reply,
    labelled provisional.
  - Q6: no tracking parameter on share links. sharing.md §4.4 applies.
- **Grades on previews.** sharing.md §11 and the T-045 Log keep grades out of
  share controls and card previews "until Q4". Q4 is now answered. Proposed
  default: the card preview may show the grade only with "provizorie" and
  its certainty in the same line, in public mode. T-054 reviews it and may
  withhold it at launch.
- **The §8 and §13 preview copy predates ADR-0016.** The single-finding
  headline says "[X] p.p. peste / sub media celorlalte institute"
  (peer-relative), and the card preview leads with the error "față de celelalte
  institute". Since ADR-0016 the pages lead with the official result. The
  pooled findings of T-052 show `m`, a deviation from the **result**. Using
  the peer headline for them would be a false statement.
- **Not every number has an interval.** Final-poll accuracy and `he` have
  none; the prototype shows a sensitivity range there, which is not a
  confidence interval. sharing.md §7 asks for "its uncertainty" on every
  preview.

## Scope
**In:**
- **Metadata:** per-page `<head>` metadata in public mode (sharing.md §8.5):
  `og:title`, `og:description`, `og:image` with `?v=`, `og:url` equal to
  the canonical URL, and the Twitter card tags.
- **A preview contract per metric** (a table in sharing.md §8.3, with the
  T-051 copy in §13), stating for each metric:
  - the reference (the official result, or the other houses);
  - the result scope (domestic or total);
  - the uncertainty shown: a credible or confidence interval where `build/`
    has one; otherwise an approved "no interval" state with a link to the
    sensitivity, never labelled as an interval.
  Leads follow ADR-0016: the result first, the peer comparison as context.
- **Images:** `og.png` (1200×630) for every shareable page (§4.2, §4.3), with
  the layout and states of §8, the caveat band of §7, and the contract
  above. A generic preview (§8.6) for the other pages.
- **Share control (§11):** the device share menu, Facebook, WhatsApp, X and
  copy link, as plain links plus a small script. No SDK and no third-party
  request on page load. Hidden in pre-launch mode.
- **CI checks (§14 point 11):**
  - every public page has a canonical tag equal to its own URL;
  - every shareable page has an `og.png` of the right size, at most
    300 KB;
  - no page links to a non-canonical comparison URL;
  - generated text passes the excluded-words scan (the T-051 file).
- `docs/ux/sharing.md`: update §8 and §11 to what was built, and the
  changelog.

**Out:**
- Export images (`chart.png`, `chart-portrait.png`, `chart.svg`), CSVs and
  `/date/` (T-056). The renderer code is shared: T-056 builds on this task.
- Embeds (later, T-056 or after).
- Measurement (T-058).

## Decisions the task must make and log
1. **The grade on the pollster-card preview** (see Context; proposed: only
   with "provizorie" and certainty, in public mode).
2. **Build time and the image count** at the current data, and whether
   images are cached between builds (they must stay deterministic).
3. **How `og.png` states look** for insufficient data and for "no grade yet".

## Acceptance criteria
- [ ] In public mode every shareable page has the metadata of §8.5 and an
      `og.png` that passes the size and weight checks. In pre-launch mode
      there is none of it (tested).
- [ ] The caveat band of §7 is on every preview. Five sample previews (card,
      election, heatmap, comparison, single finding) are attached to the Log
      as files or paths.
- [ ] Tests: a pooled `m` preview never uses the peer baseline; a metric
      without an interval never shows its sensitivity range as an interval.
- [ ] The share actions work without any third-party request on page load
      (tested), and are absent in pre-launch mode.
- [ ] The CI checks of §14 point 11 run and pass.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5. Q4
  answered, so the "grade out of previews until Q4" rule becomes Decision 1,
  reviewed by T-054.
- 2026-12-07 (agent), **plan** (the owner is away: every decision takes the
  recommended default, logged here and listed as an owner question):
  1. Lock: branch `task/T-055-share-ready-pages`, worktree, status.
  2. Dependencies (`uv add resvg-py==0.5.0 fonttools`) and the image fonts
     (Inter 4.1 Regular/SemiBold/Bold, Source Serif 4.005 Regular, full
     TTFs, unmodified) with their OFL texts in `src/sondaje/site/fonts/`.
  3. Renderer `sondaje.site.og`: SVG primitives for a 1200×630 preview,
     text widths with fontTools, the headline-fit check (no truncation),
     rasterising with resvg (committed fonts only), a content-addressed cache
     and a process pool; determinism test with a pinned SHA-256.
  4. Preview contract `sondaje.site.previews`: one preview per shareable page
     from the same `build/` values as the page; metric, reference, scope and
     uncertainty per row; result first (ADR-0016), peers as context; the
     generic preview. New copy in `[preview]` and `[caption]`.
  5. Build: `og.png` per shareable page and the generic `/og.png` (both
     modes); the §8.5 tags in `{% block social %}` and the share control
     (`data-share-control`, `/assets/share.js`), public mode only.
  6. `site-check`: the §14 point 11 checks (og tags, `og.png` size and
     weight, canonical, no non-canonical comparison link, excluded words in
     the og text, share control absent in pre-launch).
  7. `wording-scan`: a `previews` source (og:title, og:description, caption,
     the text drawn into every `og.png`).
  8. Tests; 9. docs (sharing.md §8, §11, changelog; site.md); 10. checks,
     sample previews, Outcome, review.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

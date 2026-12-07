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
- 2026-12-07 (agent), **decisions** (owner away; each the recommended
  default, listed as an owner question in the final report):
  1. **The grade on the pollster-card preview** (Decision 1): shown in public
     mode, always as "Notă provizorie X · certitudine Y" in one line of the
     image and "Notă provizorie X, certitudine Y (n alegeri)." in
     `og:description`; a house without a grade gets the hatched "–" badge and
     "Fără notă deocamdată (n)". The comparison previews carry no grade. The
     images are the same in both modes (pre-launch images are not linked), so
     T-054 reviews exactly what goes public. T-054 can withhold the grade at
     launch with `sondaje site --withhold-grade-previews` (no badge, no grade
     in the text; tested).
  2. **Build time and image count** (Decision 2): 179 images on the MVP data
     (178 shareable pages and the generic `/og.png`), 60–95 KB each (limit
     300 KB), 14 MB in all. Rendering runs in a process pool (from 24 new
     images) and adds about 4 s to a build; the images are **cached between
     builds** in `build/og-cache/` (git-ignored), keyed by the SHA-256 of the
     SVG, the resvg-py version and the font files, so a cached PNG has the
     same bytes as a fresh one and an unchanged image costs nothing. Images
     are written in both modes (ADR-0019 D4: generated for T-054, linked only
     in public mode).
  3. **States of `og.png`** (Decision 3): insufficient data = a hatched area,
     no number, the stored reason in words; no grade = a dashed, hatched "–"
     badge and "Fără notă deocamdată (n)"; no interval = a hatched bar
     without a whisker and "fără interval de încredere încă"; interval through
     zero = a hollow bar, "≈" and a muted number; low certainty (few polls,
     one election) = a dashed state label, a dashed outline on the visual and
     a hedged headline ("pare să"). sharing.md §8.4.
  4. **Web fonts on the pages** (owner decision on PR #64, default "only if
     the budgets still pass"): **not added**. Inter (3 weights, about 66 KB)
     and the unmodified Source Serif 4 WOFF2 (76 KB) would take every page
     type over its `site-check` budget (20–50 KB per first visit). The pages
     keep the system stack; the images use the committed TTFs.
- 2026-12-07 (agent), **other choices**:
  - **Preview contract** (sharing.md §8.3): result first everywhere a page
    has a result-relative value; the peer heatmaps keep the peers, labelled
    "context". The pooled `m̄` never uses the peer baseline (tested). A
    preview shows only values its page shows, so the campaign finding page
    now also shows the M-3.5 verdict of that house and party against the
    result, with its interval ("Față de rezultatul oficial",
    `timeline.stat_result`), which its preview leads with; the final-poll
    finding preview leads with the poll's error against the result, already
    on the page ("Cum s-a calculat").
  - **Metrics without an interval** (final-poll error, `he`, the election and
    comparison errors): "fără interval de încredere încă", no whisker drawn;
    the `he` sensitivity range appears only in `og:description`, in the T-051
    wording that puts "fără interval de încredere încă" first (tested).
  - **The printed URL** (C5) is shortened to its start plus "…/" when it does
    not fit the band (sharing.md §7 does the same); headlines are never cut:
    shorter candidates (the short election name, the party without its
    candidate) are tried, and the build fails if none fits two lines.
  - **The share control** is one `<details>` menu per shareable page, at the
    top of the content (in `base.html.j2`, so no page template changed),
    plain links plus `/assets/share.js` (52 lines, 0.8 KB gzip). No "Folosește
    în articol" entry yet (T-056's panel).
  - **The page context key** of the preview is `og_share`: the final-poll
    finding page already uses `share` (the poll's share of the vote); a test
    caught the clash.
  - **New copy** for T-054 to review (T-051 had none for these states): in
    `[preview]` `metric_verdict_unclear`, `metric_verdict_insufficient`,
    `metric_final_party`, `metric_pooled_none`, `pollster_*` (the card
    description in parts, replacing the single `pollster_description`, which
    cannot express "no final poll", "no grade" or a withheld grade),
    `election_description_one/none`, `heatmap_final_*`, `finding_status`,
    `scope_mixed`, the `kind_*`, `state_*`, `og_*` image texts and
    `og_baseline_peers_campaign` (a shorter band line; the T-051 one does not
    fit 34 px); in `[caption]` `finding_noci`, `finding_all(_ns)`,
    `finding_insufficient`; in `[timeline]` `stat_result`, `verdict_value`.
    `sondaje wording-scan` reports 0 issues on all of them.
- 2026-12-07 (agent), **checks so far:** `sondaje site --skip-pipeline` and
  `site-check`: 0 issues in pre-launch mode; a public build with a temporary
  ledger outside the repository and `site-check --mode public`: 0 issues;
  `sondaje wording-scan`: 211 texts, 0 issues; focused tests pass.

### Next steps
- Full test suite, `validate`, the sample previews in the Log, Outcome,
  status `review`.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

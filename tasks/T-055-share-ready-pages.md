---
id: T-055
title: "Share-ready pages: Open Graph metadata, preview images, share actions"
status: done            # todo | in-progress | review | done | blocked | dropped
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
- [x] In public mode every shareable page has the metadata of §8.5 and an
      `og.png` that passes the size and weight checks. In pre-launch mode
      there is none of it (tested).
- [x] The caveat band of §7 is on every preview. Five sample previews (card,
      election, heatmap, comparison, single finding) are attached to the Log
      as files or paths.
- [x] Tests: a pooled `m` preview never uses the peer baseline; a metric
      without an interval never shows its sensitivity range as an interval.
- [x] The share actions work without any third-party request on page load
      (tested), and are absent in pre-launch mode.
- [x] The CI checks of §14 point 11 run and pass.
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **T-054 stage 2:** review the preview images (paths in the Log) and the
  new copy keys (Log, "other choices"); decide whether grade previews go
  public at launch (`sondaje site --withhold-grade-previews` withholds them);
  try the share menu on real phones (device share menu, copy link, the
  WhatsApp and X intents) and paste a preview link into the Facebook sharing
  debugger and WhatsApp once a public deploy exists (T-059).
- **Copy (T-051 / T-054):** `preview.metric_pooled` (used by the pooled
  finding page and its preview) reads "Pe 1 alegeri" when a pair rests on one
  election; it needs a count helper. `preview.pollster_description` is no
  longer used (the card description is built from parts that also cover "no
  final poll", "no grade" and a withheld grade): remove or reword it.
- **T-056:** add "Folosește în articol" to the share control (it opens the
  §10 panel); build `chart.png`, `chart-portrait.png` and `chart.svg` on
  `sondaje.site.og` (`Canvas`, the fonts, `rasterise`, `render_images` and
  its cache); the CSV `url` column can reuse `Share.route`. An export of an
  annulled round carries `caveat_band.annulled` in full; the card and
  comparison previews, which span several elections, could name the annulled
  round too (their pages do).
- **T-058:** `og.png` requests are a proxy for pasted links: per-page images
  live at `{route}og.png`, the generic one at `/og.png`; no parameter was
  added to share links (Q6).
- **AGENTS.md §8 and the README map (coordinator):** `sondaje site
  --image-cache`, `--withhold-grade-previews`; `wording-scan` source
  `previews`; `src/sondaje/site/og.py`, `previews.py`, `fonts/`.
- **Pages and images use different fonts** (system stack vs Inter): revisit
  the page fonts if the budgets are ever raised (Decision 4).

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
     images) and adds about 4.4 s to a 4.9 s build; the images are **cached between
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
- 2026-12-07 (agent), **build time** (8 logical cores, MVP data, after the
  pipeline): pages only 4.9 s (T-052: about 4 s; the preview models add
  about 1 s); with the 179 images rendered fresh 9.3 s; with a warm cache
  5.8 s. A script that calls `build_site` needs the usual
  `if __name__ == "__main__":` guard on Windows (process pool); the CLI and
  pytest have it.
- 2026-12-07 (agent), **sample previews** (render with `uv run sondaje site
  --skip-pipeline`; `build/` is git-ignored, so no copy is committed, as
  sharing.md asks for none):
  1. card: `build/site/institute/atlasintel/og.png` (no grade:
     `build/site/institute/verifield/og.png`);
  2. election: `build/site/alegeri/pres-2025-r1/og.png`;
  3. heatmap: `build/site/efecte-de-casa/campanie/pres-2025-r1/og.png`
     (pooled, against the result: `build/site/efecte-de-casa/finale/og.png`);
  4. comparison: `build/site/comparatie/atlasintel/curs/sociopol/verifield/og.png`;
  5. single finding: `build/site/constatari/atlasintel/george-simion/pres-2025-r1/campanie/og.png`
     (states: insufficient data `…/atlasintel/aur/parl-2024-cd/campanie/og.png`,
     no interval `…/atlasintel/aur/parl-2024-cd/finale/og.png`, "≈" and one
     election `…/atlasintel/crin-antonescu/toate/finale/og.png`; generic
     `build/site/og.png`).
- 2026-12-07 (agent), **checks before review:** `uv sync`; `uv run pytest`
  907 passed (4 min 15 s); `uv run ruff check .` and `uv run ruff format
  --check .` clean; `uv run sondaje validate` 0 errors, 104 warnings (all
  existing); `uv run sondaje pipeline` 11 steps ok; `uv run sondaje
  wording-scan` 211 texts, 0 issues; `uv run sondaje site --skip-pipeline`
  then `uv run sondaje site-check`: 187 HTML files, 0 issues; public build
  `uv run sondaje site --skip-pipeline --mode public --ledger <tmp>
  --record-routes --output <tmp>` then `uv run sondaje site-check --site
  <tmp> --mode public`: 0 issues (the committed ledger is untouched).
  `origin/main` has not moved (30ed4e6), so no rebase.

### Next steps
- Done: steps 1–10. The coordinator reviews; T-054 stage 2 reviews the
  previews and the new copy (Follow-ups).
- 2026-12-07 (agent), **coordinator review: merge with T-070 and T-057.**
  Merged `origin/task/T-070-backfill-into-analysis` (`195fcb6`) and
  `origin/task/T-057-journalists-page` (`106d4a4`), merge commits; the two
  conflicts kept both sides (sharing.md changelog: the T-057 row, then
  T-055's; the retired-route test: T-057's changelog-link assertion and
  T-055's generic-preview and no-share-control assertions).
  - **The failure:** with the annulled round and ep-2024, nine finding
    headlines no longer fit two lines (e.g. "Cu puține sondaje, AtlasIntel
    pare să fi pus Călin Georgescu mai jos decât rezultatul, la Prez. 2024,
    turul 1 (anulat)") and the build stopped.
  - **The fix** (`og.headline_layout`): every candidate is tried in two lines
    (52, then 48 px) first, so a shorter form of the same facts wins; then
    three lines at 48 px with a compact main area (`COMPACT_TOP`; shorter bar,
    120 px number, tighter rows); then 44 and 40 px as a last resort (below
    §8.2, reached by no page today). Nothing is cut: the hedge, the names and
    "(anulat)" stay; C1 and C2 are unchanged. Two-line images keep their
    exact bytes (the pinned fixture hash passes; a rebuild re-rendered only
    the nine three-line images). Test with exactly that headline in
    `tests/test_og.py`.
  - **The annulled round:** its name carries "(anulat)" (T-070's
    `election_short` / `election_names` keys); C3 of a preview about that
    round alone is the new short line `preview.og_baseline_annulled` ("Față
    de numărătoarea oficială a voturilor (tur anulat)"), because
    `caveat_band.annulled` (T-051, 104 characters) does not fit a 34 px band
    line; `og:description` ends with `caveat_band.annulled` (election, heatmap
    and finding previews of that round) or `pooled_finding.annulled` (a pooled
    finding that includes it, as on its page). Tested.
  - **Results on the merged branch:** 319 images (318 shareable pages and the
    generic one), 61–95 KB each (largest 95,124 B), 26 MB; pre-launch and
    public images byte-identical. Annulled-round sample:
    `build/site/constatari/atlasintel/calin-georgescu/pres-2024-r1/campanie/og.png`
    (election: `build/site/alegeri/pres-2024-r1/og.png`).
  - **Checks:** `uv sync`; `uv run pytest` 931 passed (6 min 24 s); `uv run ruff check .`,
    `uv run ruff format --check .` clean; `uv run sondaje validate --against
    main` 0 errors, 104 warnings; from a clean `build/`: `uv run sondaje
    pipeline --with-sensitivity` 13 steps ok, `uv run sondaje report
    --summary docs/reports/first-analysis.md` then `git diff --exit-code
    docs/reports/` clean; `uv run sondaje wording-scan` 351 texts, 0 issues;
    `uv run sondaje site --skip-pipeline` + `site-check` 327 HTML files, 0
    issues; public build with a temporary ledger outside the repository +
    `site-check --mode public` 0 issues. Largest public page:
    `/institute/sociopol/` at 48.4 KB of its 50 KB budget (the backfill's
    data; worth watching).
  - **Follow-up for T-056:** the export images of an annulled round carry
    `caveat_band.annulled` in full (an export has room for a fourth caveat
    line); the pollster-card and comparison previews, which span several
    elections, do not name the annulled round yet (their pages do).
- 2026-12-07 (coordinator): review passed. Alone: 907 passed; the campaign
  finding and card previews checked by eye. A throw-away merge with T-070
  and T-057 failed (a long annulled-round headline did not fit 2 lines), so
  the branch merged both and fixed the renderer. On the merged branch: 931
  passed; ruff, format, `validate --against main` 0 errors; from a clean
  build the report regenerates unchanged; `wording-scan` 351 texts, 0
  issues; `site-check` 0 issues in pre-launch and in a public build with a
  temporary ledger; 319 images, largest 95,124 B. Spot check:
  `constatari/atlasintel/calin-georgescu/pres-2024-r1/campanie/og.png`
  shows the hedge, "(anulat)", −14,3 p.p. with its 90% interval and the
  "tur anulat" band. Merge order: #67 (T-070), #68 (T-057), then this PR.
- 2026-12-07 (coordinator), **owner decisions on PR #69:** grades appear on
  the card previews at launch, always as "Notă provizorie X · certitudine
  Y" (T-054 can still withhold them with `--withhold-grade-previews`); the
  other defaults stand (image cache, the state designs, system fonts on the
  pages, the new copy as written, reviewed by T-054 stage 2).

## Outcome
**Status: review.**

- **Delivered:**
  - `sondaje.site.og`: the renderer (SVG in Python, resvg through
    `resvg-py` 0.5.0, the committed Inter 4.1 and Source Serif 4.005 fonts
    only; text measured with fontTools; headlines never truncated; process
    pool; content-addressed cache `build/og-cache/`).
  - `sondaje.site.previews`: the preview contract (sharing.md §8.3), one
    `Share` per page (`og:title`, `og:description`, caption, alt text and
    the `og.png` model), result first (ADR-0016), the generic preview.
  - Build: `og.png` for the 178 shareable pages and `/og.png` (both modes);
    the §8.5 tags and the share control (`data-share-control`,
    `/assets/share.js`) in public mode only; `--image-cache`,
    `--withhold-grade-previews`. The campaign finding page shows the M-3.5
    verdict its preview leads with.
  - `site-check`: §14 point 11 (tags, `og:url` = canonical, images 1200 × 630
    and ≤ 300 KB, share control by mode, non-canonical comparison links, the
    excluded words in the `og:` text; the share script in the weight).
  - `wording-scan`: source `previews` (`og:` text, captions, image text).
  - Docs: sharing.md §8.3–§8.7, §11, §11.1, §14, changelog; site.md;
    `src/sondaje/site/fonts/README.md`.
- **Dependencies:** `resvg-py==0.5.0` (MIT; exact pin, the bytes depend on
  it) and `fonttools` (MIT), in `pyproject.toml` and `uv.lock`. **Fonts:**
  Inter 4.1 Regular, SemiBold, Bold and Source Serif 4.005 Regular (TTF,
  unmodified, SIL OFL 1.1, licence texts committed).
- **Key commits:** `c2fd7b5` (start), `3841a65` (dependencies, fonts),
  `8945511` and `13b1e8e` (renderer, contract, share control, og tags),
  `8c4de48` (site-check), `0ce8f44` (wording-scan), `391f143` (tests),
  `d00dedb` (docs).
- **Known limitations:** no "Folosește în articol" yet (T-056); the share
  menu is not tried on a real phone (T-054); the pages keep the system fonts
  (Decision 4); the printed URL in an image is shortened when long (the full
  URL is in `og:url` and the alt text).

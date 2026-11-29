---
id: T-032
title: Shareable URLs and share/embed/export UX concept
status: review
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
- [x] Each shareable item has a URL pattern built only from stable registry
      IDs and documented parameters.
- [x] Each preview image and export mock-up shows the uncertainty, the
      provisional/certainty label, the baseline, the data date and a link
      back (ADR-0013 point 2), and stays legible at phone width.
- [x] No mock-up or caption uses accusatory wording ([ADR-0003](../docs/decisions/0003-neutral-language.md)).
- [x] The concept states what T-050 needs from the web stack (crawlable
      per-page metadata, image generation from `build/`).

## Follow-ups
- **T-030:** adopt the routes of `docs/ux/sharing.md` §4 and the URL builder
  of §6 (one function per route, with tests for the comparison's canonical
  order and the 2–4 limit). The campaign timeline is the page
  `/findings/{pollster_id}/{entity_id}/{election_id}/campaign/`; heatmap
  cells link to finding pages. The prototype stays in pre-launch mode
  (§14 item 9: `noindex`, no share controls, no `og:image`), as its fix 12
  says.
- **T-030 / T-055 (build output):** `build/` needs one row per finding
  (pollster, entity, scope, measure), including rows in an insufficient-data
  state and the pooled `all` rows, each with its interval, certainty,
  status, baseline and counts, plus a `data_date` and a `data_version`
  (`sharing.md` §4.2, §9, §10.3).
- **T-050:** copy the requirements of `sharing.md` §14 into the stack
  decision (static pages per route, per-page metadata, image and CSV
  generation from `build/`, redirects, 404 canonicalisation for
  comparisons, `?v=` cache key, sitemap, pre-launch mode, CI checks).
- **T-051:** review the draft copy of `sharing.md` §13 (labels, `og:title` /
  `og:description` templates, optional captions, attribution string) and the
  Romanian text in the four new mock-ups.
- **T-055…T-057:** build from §7–§12; T-057 writes the reuse terms linked
  from the panel and the journalist page; T-054 reviews previews, captions
  and terms.
- **docs/ux (not edited here, T-030 is editing them):**
  `visual-language.md` §7 should list the new components (share control,
  OG canvas with caveat band, export image) and say whether `sharing.css`
  merges into `components.css`; `storyboard.md` §0 should name shared links
  as entry points and give each screen its route; the "Mai multe" anchors
  in the storyboard (`#comparatie`, `#sigur`, `#nota`) should become the
  M-ID anchors of `sharing.md` §4.1 (`#m-2-5`), or the scheme should list
  both.
- **Coordinator:** consider an ADR recording the URL scheme (it binds
  T-030, T-050, T-052, T-055, T-056). This task added files under `docs/ux/`
  only, so it wrote none.
- **Owner decisions needed** (`sharing.md` §15): English or Romanian route
  keywords (before launch); default heatmap measure; snapshot links for
  citations; share measurement (PLAN Q6); keep prefilled captions or not;
  cross-election figure on the pollster-card preview versus the T-025
  "no ranking across elections" decision; own versus common comparison set
  for the election preview.

## Log
- 2026-11-29: URL scheme published in `docs/ux/sharing.md` (first commit, so
  that T-030 can adopt it). Choices: state in the path, not the query string
  (static site, crawlers without JavaScript); English route keywords
  (identifiers, independent of the T-051 copy; open question 1 for the
  owner); comparison = 2–4 `pollster_id` path segments in ascending ASCII
  order; single finding = `/findings/{pollster_id}/{entity_id}/{scope}/{measure}/`
  with `scope` = `election_id` or `all` and `measure` = `final` (M-2.5) or
  `campaign` (M-3.2); the campaign timeline is the `campaign` finding page.
- 2026-11-29: comparison separators. `+` was rejected because some static
  hosts and CDNs decode it as a space in paths; `,` because some linkifiers
  stop at commas; `-vs-` because it reads as a contest. One path segment per
  pollster avoids all three. Non-canonical comparison URLs are not
  generated; the 404 page canonicalises them with a small script.
- 2026-11-29: mock-ups use fictitious election IDs with the year 2099
  (`parl-2099-cd`, `pres-2099-r1`) and the T-031 fictitious houses and
  parties, so that no mock-up URL points at a real item. All figures are
  fictitious and the pages carry the "Date fictive" banner.
- 2026-11-29: preview legibility. A 1200×630 preview is seen at about 0.3×
  in a phone feed; minimum canvas sizes were set so the caveat band is
  ≈ 10 px and the headline ≈ 14 px at 360 px (`sharing.md` §8.2). Checked
  by rendering the mock-ups in a browser at desktop width and at 375 px
  (no horizontal overflow outside the deliberate actual-size scrollers).
- 2026-11-29: export images get a portrait variant (1080×1350) because the
  landscape export is too small to read when an article shows it at phone
  width. CSV exports carry the caveats as columns (no comment lines), so
  each row keeps its interval, certainty, status, baseline, date and link.
- 2026-11-29: the URL scheme was not changed after the first commit. Part B
  edits are listed in the changelog of `sharing.md` §16.

## Outcome
- `docs/ux/sharing.md` (new): Part A, the URL scheme (route table with
  patterns and examples, which pages exist, per-page assets, query-parameter
  policy, comparison encoding, URL builder reference); Part B, the caveat
  elements C1–C5 of ADR-0013 point 2, Open Graph layout, legibility minimums
  and metadata, data date and version, the "use in an article" panel
  (exports, attribution string, CSV columns), the share control, the
  journalist page, draft copy for T-051, the T-050 requirements, open
  questions and a changelog.
- Mock-ups (new) in `docs/ux/mockups/`: `share-control.html`,
  `og-previews.html`, `use-in-article.html`, `journalists.html`, and
  `sharing.css` (tokens only, on top of `tokens.css` and `components.css`);
  `index.html` links them.
- Key commits: `T-032: start task; publish the URL scheme in
  docs/ux/sharing.md`; `T-032: add share, Open Graph, reuse and
  journalist-page mock-ups`; `T-032: fill in log and outcome, set status
  review`.
- Known limitations: static HTML mock-ups, no implementation. The heatmap
  and comparison previews are specified (§8.3) but not drawn. The
  previews were checked in Edge/Chromium only, not in real social-network
  debuggers (that is T-055 with a deployed site). The route-keyword language
  and the other §15 questions are open.
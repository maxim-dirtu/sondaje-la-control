---
id: T-052
title: Build the public site (pre-launch mode first)
status: todo            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-050, T-051, T-053]
owner: null
branch: null
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
The site generator builds the public site on the stack of the T-050 ADR, in
two modes: pre-launch (the default) and public. It is deployed in pre-launch
mode to a preview URL that the owner and, later, the pollsters can open. It
has every route of the URL scheme, the licences and attribution, and passes
accessibility and performance checks. Launching is then a mode switch plus
the T-059 checklist.

## Context
- **Starting point:** the prototype generator (`src/sondaje/site/`,
  [ADR-0017](../docs/decisions/0017-static-site-from-build.md),
  [prototype.md](../docs/ux/prototype.md)), the URL scheme
  ([sharing.md](../docs/ux/sharing.md) Part A,
  [ADR-0015](../docs/decisions/0015-romanian-url-keywords.md)), and the T-050
  ADR (generator, host, deploy, pre-launch mode, fonts). Copy comes from the
  T-051 locale files and guidelines.
- **Owner decisions:**
  - Q4 (2026-12-02): grades are shown by name in public mode, labelled
    "provizorie" with their certainty and a right-of-reply link slot
    (T-053). In pre-launch mode they also keep "uz intern".
  - [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md): the
    balanced card lead.
  - [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md):
    the official result first.
- **Follow-ups assigned here (T-045):**
  - the pooled single-finding pages `/constatari/{pollster}/{lean}/toate/finale/`
    (sharing.md §4.1 and §4.2; the pooled heatmap cells link nowhere yet);
  - optionally, the per-election `m` on the pollster card (decide).
- [ADR-0014](../docs/decisions/0014-licenses.md): the `LICENSE` files (MIT
  for code, CC BY 4.0 for data and graphics) and the attribution string are
  added before launch by this task.
- **Not here:**
  - Open Graph images and share actions (T-055);
  - exports and `/date/` (T-056);
  - the journalist page (T-057);
  - measurement (T-058).
  This task leaves their slots and the mode switches in place.
- Read first: the T-050 ADR and `docs/deploy.md`, sharing.md §4, §9 and §14,
  prototype.md, [visual-language.md](../docs/ux/visual-language.md),
  [design-references.md](../docs/ux/design-references.md), and
  [storyboard.md](../docs/ux/storyboard.md).

## Scope
**In:**
- **The generator** (`src/sondaje/site/`, templates, CSS, locale keys
  added under T-051's rules):
  - a `--mode prelaunch|public` option (name as in the ADR), defaulting to
    pre-launch;
  - in pre-launch mode: `noindex`, no share controls and no `og:image`;
  - `<link rel="canonical">` on every page;
  - `sitemap.xml` and `robots.txt`;
  - a 404 page;
  - the host redirect and header files of the ADR;
  - the data date and `data_version` on every page (sharing.md §9).
- **Routes:**
  - every route of sharing.md §4.1 that `build/` supports;
  - the pooled single-finding pages;
  - "Despre" and contact or corrections slots (the text comes from T-057
    and T-053).
- **Public-mode grade display (Q4):** remove "uz intern"; keep "provizorie"
  and the certainty.
- **Replies:** render the T-053 reply record on the pollster card in its
  states (reply published, period open, no reply), with the T-053 copy.
  Tested on fixtures.
- **Retired URLs** (sharing.md §2): a ledger of published routes, so that an
  item that is withdrawn or corrected away keeps a notice page instead of a
  404 (the build deletes its output directory today). Tested by removing a
  published item from a fixture.
- **Licences:** a `LICENSE` file (MIT), a data and graphics licence file
  (CC BY 4.0), and the attribution string in the footer.
- **Deploy:** the GitHub Actions workflow of the ADR (manual dispatch,
  pre-launch mode) and the build command. The owner sets the account and
  secrets from `docs/deploy.md`; the first preview deploy is done with them.
- **Quality checks:**
  - an accessibility check: WCAG 2.1 AA, automated plus a manual keyboard
    and screen-reader pass on 3 page types;
  - a performance budget per page type, measured;
  - a check that no page makes a request to a third party.
- `tests/` for the modes, canonical tags, sitemap and 404, the pooled
  finding pages, and the licence and attribution.
- `docs/ux/prototype.md` becomes the site documentation (rename or a new
  `docs/ux/site.md`; decide), and `docs/ux/sharing.md` if a route changes.

**Out:**
- Open Graph images and share actions (T-055); exports, `/date/` and embeds
  (T-056); the journalist page text (T-057); measurement (T-058); going live
  (T-059).
- Any metric or `build/` schema change.
- New pages beyond the URL scheme, unless the ADR requires them (log it).

## Decisions the task must make and log
1. **Prototype and public site:** one generator with modes (proposed), or a
   fork. The internal prototype is pre-launch mode.
2. **Per-election `m` on the pollster card** (T-045 Follow-up): add a column,
   or leave it to the pooled finding page.
3. **The accessibility and performance targets,** and the tools used
   (no third-party service that receives the pages before launch).
4. **What the preview deploy shows** in pre-launch mode, and who has access
   (as in the ADR).

## Acceptance criteria
- [ ] `uv run sondaje pipeline --site` (or the ADR's build command) builds both
      modes. Pre-launch pages carry `noindex`, have no share controls and no
      `og:image`. Public pages carry canonical tags and are listed in
      `sitemap.xml` (tested).
- [ ] Every route of sharing.md §4.1 that `build/` supports exists, including
      the pooled finding pages. All internal links resolve, and unknown paths
      get the 404 page.
- [ ] In public mode, every grade shows "provizorie" and its certainty, with
      no "uz intern", next to the house's reply state. In pre-launch mode,
      "uz intern" stays (tested).
- [ ] A previously published route that disappears from `build/` gets its
      notice page (tested).
- [ ] The licence files and the attribution string are present.
- [ ] Accessibility and performance results are logged, and blocking issues
      are fixed.
- [ ] The deploy workflow exists. A pre-launch preview is online after the
      owner's setup, with its URL in the Log, or the task waits in `review`
      for the owner's setup.
- [ ] No page requests a third-party resource (tested).
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5. It
  takes the T-045 Follow-ups on pooled finding pages and the per-election `m`.
  Owner decision Q4 sets the public grade display.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

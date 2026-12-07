---
id: T-052
title: Build the public site (pre-launch mode first)
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-050, T-051, T-053]
owner: agent (claude-opus)
branch: task/T-052-public-site
methodology: []
created: 2026-12-02
updated: 2026-12-07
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
- [x] `uv run sondaje pipeline --site` (or the ADR's build command) builds both
      modes. Pre-launch pages carry `noindex`, have no share controls and no
      `og:image`. Public pages carry canonical tags and are listed in
      `sitemap.xml` (tested).
- [x] Every route of sharing.md §4.1 that `build/` supports exists, including
      the pooled finding pages. All internal links resolve, and unknown paths
      get the 404 page.
- [x] In public mode, every grade shows "provizorie" and its certainty, with
      no "uz intern", next to the house's reply state. In pre-launch mode,
      "uz intern" stays (tested).
- [x] A previously published route that disappears from `build/` gets its
      notice page (tested).
- [x] The licence files and the attribution string are present.
- [x] Accessibility and performance results are logged, and blocking issues
      are fixed.
- [ ] The deploy workflow exists. A pre-launch preview is online after the
      owner's setup, with its URL in the Log, or the task waits in `review`
      for the owner's setup. *(The workflow exists; the task waits in
      `review` for the owner's setup.)*
- [x] No page requests a third-party resource (tested).
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **AGENTS.md §8 (shared, coordinator):** add `sondaje site --mode
  prelaunch|public --origin …`, `--placeholder`, `--record-routes`,
  `sondaje site-check`, and `pipeline --site-mode/--site-origin`.
- **README repository map (coordinator):** `docs/ux/site.md`, `LICENSE`,
  `LICENSE-DATA`, `.github/workflows/deploy.yml`,
  `src/sondaje/site/published_routes.txt`.
- **T-059:** record the routes (`sondaje site --mode public
  --record-routes`) and commit the ledger before the first public deploy;
  switch `deploy.yml` to also run on a push to `main`; rerun the ADR-0019
  host checks (301s, headers, 404) against the real deployment.
- **T-055:** fill `{% block social %}` of `base.html.j2` (public only); mark
  the share control with `data-share-control` (the tests and `site-check`
  assert it is absent in pre-launch mode); decide the page fonts with the
  image fonts (decision above); a preview for the comparison pages.
- **T-057:** write `/pentru-jurnalisti/` on the slot page (contact, how to
  cite, corrections policy, the data-version changelog); point
  `retired.changes_link` (today `/metodologie/#data`) to the changelog.
- **T-070:** the full annulled-round notice in the election page's slot, and
  `election_names.presidential_annulled` in the labels.
- **T-054 stage 2:** a real screen-reader pass (NVDA or VoiceOver) and a
  phone pass on the preview; check Escape on the source popovers in a real
  browser; scan the public-mode build (`test_public_pages_use_neutral_language`
  already does the excluded words).
- **Coordinator (T-050 follow-up still open):** run `site-check` in CI on a
  built site if a late failure in the deploy workflow becomes a problem.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5. It
  takes the T-045 Follow-ups on pooled finding pages and the per-election `m`.
  Owner decision Q4 sets the public grade display.
- 2026-12-07 (agent, claude-opus): picked up; worktree
  `E:\Projects\sondaje-wt\T-052`, branch `task/T-052-public-site` from
  `origin/main` 0a54c94 (T-054 stage 1 merged; T-070 still `todo`). Read:
  AGENTS, PLAN Phase 5, ADR-0010/0013/0014/0016/0017/0019/0020, deploy.md,
  sharing.md §2, §4, §6, §9, §14, copy-guidelines, `ro.toml` (`[site]`,
  `[grade]`, `[reply]`), the T-053 Outcome (slot spec), the Follow-ups of
  T-045, T-046, T-050, T-051, T-054 that name T-052.
- 2026-12-07 (agent), **plan** (one commit per step):
  1. Generator modes: `SiteConfig` (mode, origin, `data_date`,
     `data_version` from `sondaje.replies.version`), `--mode`/`--origin` on
     `sondaje site` and `sondaje pipeline --site`; `<head>`: robots,
     canonical; banner and footer by mode; data date and version in the
     footer; public mode refuses a dirty tree or a shallow clone.
  2. Public grade display (no "uz intern", `grade.public_*`,
     `grade.reply_line` with the `#replica` link); pre-launch keeps "uz intern".
  3. Replies: read `data/replies/`, render `#replica` in its states
     (published, late, no text, open (pre-launch only), no reply, earlier).
  4. Host files: `_redirects` (one 301 per directory, the heatmap default
     in one hop, ≤ 2,000), `_headers` (one block per pattern, CSP,
     X-Robots-Tag by mode), `robots.txt`, `sitemap.xml` (public only),
     `404.html` with `/assets/404.js` (comparison canonicalisation), the
     production placeholder (`--placeholder`).
  5. Routes: the `_others` segment → `altii`; pooled single-finding pages
     `/constatari/{p}/{lean}/toate/finale/` linked from the pooled cells;
     comparison pages `/comparatie/…` and the picker (sharing.md §4.1, §5);
     "Despre" / contact slot decision.
  6. Retired URLs: a committed ledger of published routes; a notice page for
     a route that left `build/`.
  7. Inline styles removed (CSP without `style-src-attr 'unsafe-inline'`);
     fonts (Inter subset, decide on Source Serif); licences (`LICENSE` MIT,
     `LICENSE-DATA` CC BY 4.0, OFL) and the footer attribution.
  8. Site checks (`sondaje site-check`): internal links, no third-party
     request, mode invariants, limits (files, redirects), accessibility
     (automated), page weight budget per page type.
  9. Deploy workflow `.github/workflows/deploy.yml` (dispatch only, mode
     input, environments, wrangler-action pinned, reply-check for public).
  10. Docs: `docs/ux/site.md` (from prototype.md), deploy.md, sharing.md if a
      route changes; tests; accessibility and performance results; Outcome.
- 2026-12-07 (agent), **the four decisions of the task:**
  1. **One generator with modes, not a fork** (ADR-0019 D1). `sondaje site
     --mode prelaunch|public --origin …` (default `prelaunch`, so a missing
     flag never publishes); the internal prototype is the pre-launch mode.
     A fork would duplicate every view model and let the two sites drift; the
     modes differ only in `<head>`, the banner, the grade tag, the footer,
     the reply's open state and the host files (`sondaje.site.modes`,
     `SiteConfig`).
  2. **The per-election `m` stays off the card; it is on the pooled finding
     page** `/constatari/{p}/{lean}/toate/finale/` (per election: the final
     poll's error, the model's `m` with its 90% interval, `γ` with its
     interval). The card already carries four result-first blocks and the
     pooled `m̄` table, whose rows now link to these pages; one more column
     would crowd a phone screen, and the pooled page is where a reader asks
     "how does the average come about".
  3. **Targets and tools:** WCAG 2.1 AA; automated checks in `sondaje
     site-check` (own code: `lang`, title, one `h1` and no skipped level,
     text alternatives, link and button names, unique ids, table headers,
     zoom, skip link, token contrast), plus a keyboard pass and an
     accessibility-tree pass on 3 page types in a local headless browser
     (no service receives the pages, so no axe/Lighthouse cloud, no
     third-party validator). Performance: a byte budget per page type
     (gzip HTML + CSS; 25–50 KB, about 1.5 × the largest page today and at
     most ~1 s on 400 kbit/s), 4 requests per page, measured, and checked by
     `site-check` before every upload.
  4. **The preview:** the whole pre-launch build (every page, banner, "uz
     intern") on the branch alias `prelaunch.<project>.pages.dev`, behind
     Cloudflare Access with email one-time PINs (owner decision on PR #55);
     the owner and, during the right of reply, each pollster contact (T-053:
     each house sees the whole preview). Production holds only the
     placeholder (`--placeholder`, "În curând", `noindex`) until T-059.
- 2026-12-07 (agent), **other choices:**
  - **Routes.** `_others` → path segment `altii` (sharing.md §2 allows only
    slugs; `routes.OTHERS_KEYWORD`, reserved). Comparisons are generated
    (11 pages for 4 houses, sharing.md §5) with a static picker that lists
    every canonical selection and "Comparați cu" pairs on each card, so no
    script is needed; the 404 page's `/assets/404.js` canonicalises typed
    comparison URLs (no request). The page shows, per election, the final
    poll's error against the result, the context against the other houses
    and the M-3.5 verdict counts; no new metric.
  - **"Despre", contact, corrections:** no new keyword route (ADR-0015 froze
    them): `/pentru-jurnalisti/` is generated as a slot page (sections
    `#despre`, `#corecturi` with the cards that have a published reply and
    the procedure, `#licenta`), and T-057 writes the page. No contact
    address is printed: the page links the repository's issues; the contact
    is an owner question (below).
  - **Retired URLs:** a committed, append-only route ledger
    (`src/sondaje/site/published_routes.txt`, empty until launch). Every
    build writes a `noindex` notice page for a ledger route that `build/`
    no longer produces; a public build refuses routes missing from the
    ledger, so `sondaje site --mode public --record-routes` and a commit
    come before every public deploy (documented in site.md, deploy.md).
    The ledger is in `src/`, not `data/`: it is a record of the site, not
    analysis data, and this task must not touch `data/`.
  - **Replies:** rendered as the T-053 slot spec says; the house's text in
    `<blockquote class="reply-text">`, and `wording.QUOTED` extended to
    leave it out of the scan (the T-053 Follow-up asked T-052 to decide);
    `reply.open` only in pre-launch mode (T-054 finding 22); the answer's
    date is `acknowledged_date`, else `reply_date`; `grade.reply_line` only
    in public mode and only for a house with a notice (it states that the
    house received the results).
  - **CSP without `'unsafe-inline'`:** the inline `style` attributes are gone
    (legend swatches are classes; party swatches are small SVGs with a
    `fill` attribute, as are the chart swatches), so ADR-0019's temporary
    `style-src-attr 'unsafe-inline'` is not needed.
  - **Fonts (ADR-0019 D6): not added by this task.** Pages keep the
    system font stack of `tokens.css` (0 KB). The WOFF2 subsets would add
    about 66 KB (Inter, 3 weights) plus 76 KB (Source Serif 4, unmodified)
    to a first visit, more than the whole page; T-055 commits the TTFs for
    the images and adds `fonttools`, and is the natural place for the page
    subsets. Owner question with a default (below).
  - **Licences:** `LICENSE` (MIT, "the Sondaje la Control contributors")
    and `LICENSE-DATA` (scope, attribution, exclusions, then the CC BY 4.0
    legal code from creativecommons.org, unmodified). The footer of every
    page carries the attribution string of that page
    (`reuse.attribution_text`) and links both files.
  - **`data_version`:** from `sondaje.replies.version` (T-053 Follow-up), so
    `data/replies/` never moves the data date. A pre-launch build outside
    git gets no version and a warning; a public build fails.
  - **The annulled round:** a notice slot on the election page that shows
    `caveat_band.annulled` when the registry status is `annulled`; T-070
    writes the full notice (no page shows `pres-2024-r1` today).
  - **Affiliation dates** (T-051 Follow-up): `Locale.date` formats a stored
    month, "2025-03" → "mar. 2025".
  - **Deploy workflow:** one job (build, gates, checks, upload) in the
    environment of the target, so the owner's approval in `production`
    comes before anything runs; targets `prelaunch`, `placeholder`,
    `public`; `cloudflare/wrangler-action` pinned to the v4.1.3 commit
    `953926a…`, wrangler 4.170.0 (the spike's version). `actionlint`
    1.7.12 (through `uvx --from actionlint-py`, not a project dependency)
    reports nothing on `deploy.yml` and `ci.yml`. Not run against
    Cloudflare (no account; owner action).
- 2026-12-07 (agent), **results** (details and tables in
  `docs/ux/site.md`):
  - **Builds:** pre-launch 187 HTML files, 194 files, 186 redirect rules;
    public the same, with `sitemap.xml` (185 canonical URLs); placeholder 2
    pages. About 4 s per build after the pipeline.
  - **`site-check`:** 0 issues on both modes and on the placeholder.
  - **Performance (gzip HTML + CSS, first visit):** largest page per type
    from 13.2 KB (`/pentru-jurnalisti/`) to 34.4 KB (`/institute/sociopol/`);
    4 requests per page, 0 to another origin. Throttled to 400 kbit/s and
    400 ms latency without compression (the local server does not
    compress), load at 2.0–2.1 s (home, timeline, methodology) and 4.3–4.4 s
    (card, election page). No blocking issue.
  - **Accessibility:** automated checks 0 issues; token contrast passes
    (lowest: white on `--heat-over-4`, 4.54:1; graphic `--color-market`,
    3.11:1). Keyboard pass on the card, an election page and a campaign
    finding: skip link first and working, visible focus ring, reading
    order, popovers open with Enter and Tab enters them, `<details>` with
    Enter. Accessibility tree: landmarks, heading outlines without skips,
    every chart `role="img"` with title and value list, tables with
    headers. **Fixed during the task:** no skip link before (added, with
    `main#continut`). Not confirmed: Escape closing a source popover in
    the automated browser (the popover's own close button and the source
    button both close it). Not done: a real screen reader and a phone pass
    (Follow-up).
- 2026-12-07 (agent), **checks before review:** `uv sync`; `uv run pytest`
  890 passed (3 min 40 s); `uv run ruff check .`, `uv run ruff format
  --check .` clean; `uv run sondaje validate` 0 errors, 104 warnings (all
  existing); `uv run sondaje pipeline` 11 steps ok; `uv run sondaje
  wording-scan` 0 issues; `uv run sondaje site-check` 0 issues on the
  pre-launch, public and placeholder builds. `origin/main` has not moved
  (0a54c94), so no rebase.
- 2026-12-07 (agent), **owner questions** (each with the default the build
  uses now):
  1. **A contact address on the site?** Default: none; `/pentru-jurnalisti/`
     links the repository's issues until T-057 writes the page (the
     dedicated mailbox of T-053 could be printed there).
  2. **Self-hosted fonts on the pages** (Inter, Source Serif 4; about
     140 KB on a first visit) or the system fonts? Default: system fonts
     on the pages; T-055 commits the fonts for the images and can add the
     page subsets if wanted.
  3. **The comparison pages** go online with the rest at launch (11 pages,
     no new metric). Default: yes.

### Next steps
- Done: steps 1–10. Remaining: the owner's setup (deploy.md steps 1–6) and
  the first deploys (step 7); then the preview URL goes into this Log.
  The task waits in `review` for that.
- 2026-12-07 (coordinator): review passed (890 passed; ruff, format,
  validate 0 errors; `wording-scan` 0 issues), also on a throw-away merge
  with T-069. Spot check, both modes built with a temporary route ledger
  (the committed ledger stays empty until T-059): `/institute/atlasintel/`
  shows "Notă provizorie C" in both; the public build has no banner, no "uz
  intern", no `noindex`, and `robots.txt` allows with the sitemap; the
  pre-launch build has all three and `Disallow: /`. `site-check` 0 issues in
  both modes; the CSP has no `'unsafe-inline'`. The deploy workflow is
  manual only, pinned by SHA, and runs `reply-check --publication` and
  `wording-scan` before a public upload.
- 2026-12-07 (coordinator), **owner decisions on PR #64:** no contact
  address on the site for now (the about page links the repository's GitHub
  issues until T-057); system fonts on the pages (T-055 adds the web fonts
  with the image fonts); the 11 comparison pages are published at launch.
  The owner reviewed the local pre-launch preview.

## Outcome
**Status: review**, waiting for the owner's setup (deploy.md steps 1–6) and
the first deploys (step 7); the preview URL then goes into the Log.

- **Delivered:**
  - **Modes** (`sondaje.site.modes`): `sondaje site --mode prelaunch|public
    --origin …` (default pre-launch), `--placeholder` (production page "În
    curând"), `pipeline --site --site-mode … --site-origin …`;
    `data_date`/`data_version` from `sondaje.replies.version` on every page;
    public mode refuses a dirty tree or a shallow clone. Pre-launch: banner,
    `noindex, nofollow`, "uz intern", no sitemap, `robots.txt Disallow: /`.
    Public: no banner, no "uz intern", "Notă provizorie X" with the
    certainty, `grade.public_*`, `grade.reply_line`, canonical URLs and the
    sitemap. `<link rel="canonical">` on every page; a `{% block social %}`
    slot for T-055 (public only).
  - **Routes:** pooled single findings (35, linked from the pooled grid and
    the card), comparisons and the picker (11 + 1), `/pentru-jurnalisti/`
    slot page (about, corrections and the right of reply, licence), 404
    page with `/assets/404.js`, the `altii` segment, the annulled-round
    notice slot. 187 HTML files on the MVP data.
  - **Right of reply on the card** (`replies_view.py`): every state of the
    T-053 slot spec, tested on fixtures; the house's text verbatim in
    `blockquote.reply-text`, left out of the wording scan.
  - **Retired URLs:** the route ledger (`published_routes.txt`, append-only)
    and `noindex` notice pages; public builds refuse unrecorded routes.
  - **Host files** (`host.py`): `_redirects`, `_headers` (CSP `default-src
    'self'` without `'unsafe-inline'`; inline styles removed), `robots.txt`,
    `sitemap.xml`, `404.html`; host-limit checks.
  - **Licences:** `LICENSE` (MIT), `LICENSE-DATA` (CC BY 4.0, with scope and
    exclusions); the attribution string and licence links in every footer.
  - **Checks:** `sondaje site-check` (links, no third-party request, CSP,
    mode, host limits, automated WCAG 2.1 AA, contrast, byte budgets per
    page type); results in the Log and in `docs/ux/site.md`.
  - **Deploy:** `.github/workflows/deploy.yml` (manual; targets `prelaunch`,
    `placeholder`, `public`; environments `preview`/`production`; validate,
    pipeline, reply and wording gates for `public`, site build, site-check,
    pinned `wrangler-action`). Not run (owner action).
  - **Docs:** `docs/ux/site.md` (new: the site documentation; prototype.md
    stays for the screens, with a pointer), `docs/deploy.md` (first deploys,
    targets, the ledger), `docs/ux/sharing.md` (`altii`, pooled findings,
    picker, changelog).
  - **Tests:** `tests/test_site_public.py` (23 tests: both modes, canonical
    and sitemap, "uz intern" by mode, dirty/shallow refusal, ledger refusal,
    data version and attribution, licences, pooled findings, comparisons,
    `altii`, host files, redirect fallback, no third-party request, neutral
    wording in public mode, `site-check` on both modes and on broken pages,
    contrast, placeholder, retired route notice, ledger, every reply state);
    updates in `test_site.py` and `test_pipeline.py`.
- **Key commits:** `4c1e16a` (start), `f579ca8` (modes, routes, replies,
  host files, licences), `c5388e3` (site-check), `c9f59ca` (tests),
  `1bcabce` (deploy workflow), and the docs and review commit.
- **Checks:** `uv run pytest` 890 passed; `uv run ruff check .` and
  `uv run ruff format --check .` clean; `uv run sondaje validate` 0 errors
  (104 warnings, existing R-33/R-83/R-86); `uv run sondaje pipeline` 11
  steps ok; `uv run sondaje wording-scan` 0 issues; `uv run sondaje
  site-check` 0 issues in both modes.
- **Known limitations:** no preview online yet (owner setup); fonts not
  self-hosted (system stack; owner question); no real screen-reader or phone
  pass; host rules checked locally only (T-059 rechecks on the edge);
  `/date/`, share controls and `og:*` are T-055/T-056.

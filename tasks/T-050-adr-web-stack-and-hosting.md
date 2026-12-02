---
id: T-050
title: "ADR: public web stack, hosting, deployment and measurement"
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: []
owner: agent (claude-opus)
branch: task/T-050-web-stack-adr
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
A decided ADR that says how the public site is generated, rendered (pages and
images), hosted, deployed and measured. The ADR is backed by a small proof
that the risky parts work: share images rendered on Windows and in CI Linux,
and host redirects and headers. T-052, T-055, T-056 and T-058 can then build
without reopening the choice.

## Context
- **What exists.** The prototype is a static site that Python generates from
  `build/` with Jinja2 templates, inline SVG charts and no JavaScript
  ([ADR-0017](../docs/decisions/0017-static-site-from-build.md),
  `src/sondaje/site/`, [prototype.md](../docs/ux/prototype.md)). It has 138
  pages and builds in about 10 s after `sondaje pipeline`. Its routes follow
  the URL scheme of [sharing.md](../docs/ux/sharing.md) Part A
  ([ADR-0015](../docs/decisions/0015-romanian-url-keywords.md)).
- **The requirements are already written:**
  [sharing.md §14](../docs/ux/sharing.md), "What T-050 needs from the web
  stack", lists 12 points (static HTML per route, per-page `<head>` metadata,
  build-time images, CSV, redirects, 404, cache headers, sitemap and robots,
  pre-launch mode, share actions without SDKs, CI checks, later embeds). See
  also [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md) (nothing
  shareable before launch, one source of numbers) and
  [ADR-0009](../docs/decisions/0009-design-direction-light-first.md).
- **Owner decisions (2026-12-02, recorded in PLAN):**
  - **Hosting:** free tier. T-050 picks a static host that supports host-level
    301 redirects and custom headers (for example Cloudflare Pages or
    Netlify). GitHub Pages lacks both, so it is acceptable only with a
    documented workaround.
  - **Q6, measurement:** aggregate counts from the host only, with no script,
    no cookies and no consent banner. sharing.md §4.4 allows no tracking
    parameter on share links unless documented, and none may change content.
  - **Q1:** "Sondaje la Control" is the working name; the name and domain are
    decided before T-059. The stack must work on the host's default domain
    first, and move to a custom domain without changing the routes.
  - **Q4:** grades are published by name at launch, labelled provisional,
    after the right-of-reply period. Until then the site runs in pre-launch
    mode.
- **Constraints:**
  - The repository is public: MIT for code, CC BY 4.0 for data and graphics
    ([ADR-0014](../docs/decisions/0014-licenses.md)).
  - Development is on Windows; CI runs on Ubuntu and Windows (`ci.yml`).
  - Romanian text needs ș and ț with a comma below, so fonts are
    self-hosted.
  - No request to a third party when a page loads.
  - Image output must be deterministic, and `og.png` at most about 300 KB.
  - The owner creates any host account and secrets. The agent writes the
    steps and does not create accounts.

## Scope
**In:**
- `docs/decisions/draft-public-web-stack.md`: a draft ADR, numbered by the
  coordinator on merge. It contains:
  - the Decisions below, each with the alternatives considered;
  - a table mapping each point of sharing.md §14 to how the stack meets it;
  - the consequences for T-052, T-055, T-056 and T-058.
- **A spike, run outside the repository or under a scratch folder that is not
  committed:**
  - render one `og.png` (1200×630) and one `chart.png` from real `build/`
    values with the chosen renderer, on Windows and on Linux (CI or WSL);
  - check Romanian glyphs, size, and that two runs give the same bytes (or
    explain why not);
  - write the host's redirect and header files (`_redirects`, `_headers` or
    equivalent) for the rules of sharing.md §14 points 5 and 7, and check
    their syntax against the host's documentation or local tooling.
  - Log what was run and the results: times, sizes and hashes.
- `docs/deploy.md` (new): the owner's setup checklist (account, project, the
  repository connection or deploy token, secrets in GitHub, default domain),
  and how the deploy runs. The agent writes this checklist; it does not
  execute it.
- `docs/ux/sharing.md` §14 and §15: mark what the ADR settles (points 3, 4
  and 9; question 4). This is a small edit.

**Out:**
- Building the public site (T-052), share images in production (T-055) and
  exports (T-056).
- Creating accounts, buying a domain, deploying anything.
- New runtime dependencies in `pyproject.toml`. The ADR names them; T-052 or
  T-055 adds them.

## Decisions the task must make and log
1. **Generator.**
   - Proposed: keep the Python generator of ADR-0017 and extend it (one
     language, it reads `build/` directly, crawlable HTML already).
   - Alternatives to weigh: Astro or Eleventy reading `build/` (a Node tool
     chain).
2. **Host.**
   - Compare Cloudflare Pages, Netlify and GitHub Pages on the free tier:
     301s, headers, bandwidth and build limits, deploy previews, access
     control for a pre-launch preview, custom domain with HTTPS, and the
     terms for a site that names companies.
   - Recommend one.
3. **Build and deploy.**
   - Proposed: build in GitHub Actions with uv (`sondaje pipeline --site`, in
     the right mode) and upload the static output.
   - Manual `workflow_dispatch` until launch, then on merge to `main`.
   - Say how `data_version` (sharing.md §9) is set.
4. **Pre-launch mode** (sharing.md §14 point 9).
   - A build flag (for example `--mode prelaunch|public`) that sets:
     `noindex`, no share controls, no `og:image`, and the "uz intern" grade
     label.
   - How the pre-launch preview is reached: an unlisted host preview URL,
     optionally behind the host's free access control. Pollsters see their
     pages there during the right of reply (T-053), so the preview must be
     reachable by invitation.
5. **Image renderer.**
   - Candidates: Pillow drawing, SVG templates rasterised with resvg, cairosvg
     (needs native Cairo on Windows), or a headless browser.
   - Criteria: Windows and Linux parity, determinism, Romanian fonts, size,
     speed for about 1000 images, and dependency weight.
6. **Fonts.** One open-licensed family (OFL) with full Romanian coverage,
   self-hosted for pages and images. Name the files and licence.
7. **Measurement (Q6).**
   - What the chosen host counts without a script. Some hosts give
     server-side counts only with a custom domain proxied through them, or
     only on a paid plan: verify and state it.
   - What can be counted: page views per route family, referrers, downloads
     of `data.csv` and `chart.png` as file requests. Share clicks cannot be
     counted without a script; that is accepted.
   - Whether any share-link parameter is added; the default is none
     (sharing.md §4.4).
8. **Snapshots for citation** (sharing.md §15 question 3). Proposed: no
   versioned paths; a data date on every page and a public changelog (T-057
   writes the policy).

## Acceptance criteria
- [x] The draft ADR has every decision with alternatives and consequences, and
      the sharing.md §14 table with each of the 12 points met or explicitly
      deferred.
- [x] The spike results are logged: one `og.png` and one `chart.png` from real
      `build/` values on Windows and Linux, sizes (`og.png` ≤ 300 KB),
      determinism, and a glyph check of "ș ț Ș Ț ă â î".
- [x] The host's redirect and header rules for sharing.md §14 points 5 and 7
      are written and checked against its documentation.
- [x] `docs/deploy.md` gives the owner a step-by-step setup with no secret in
      the repository.
- [x] The owner questions that remain (if any) are listed in the final report,
      each with a recommended default.
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass (no code is expected to change).

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **`_others` in public URLs (T-052).** The prototype generates
  `/constatari/{p}/_others/…` pages (`entity_id` `_others`), but sharing.md
  §2 allows only slugs (`^[a-z0-9]+(-[a-z0-9]+)*$`). Rename the path segment
  (for example `altii`), or leave the pooled "others" row without a
  single-finding page.
- **Inline style attributes (T-052).** 120 prototype pages use `style="…"`;
  the CSP of the ADR needs `style-src-attr 'unsafe-inline'` until they are
  replaced by classes.
- **Cedilla check (T-051).** Add U+015F/U+0163 (ş ţ, cedilla) and their
  capitals to the excluded-characters scan; copy must use U+0219/U+021B.
- **README repository map:** add a row for `docs/deploy.md` (README is
  outside this task's scope).
- **sharing.md §15 question 3 (snapshots):** the ADR proposes no versioned
  paths and a data-version changelog (D9); mark the question answered when
  T-057 adopts the policy.
- **Site checks in CI (coordinator):** the ADR runs the full-site checks of
  §14 point 11 in the deploy workflow, because CI does not run the pipeline
  (T-044–T-046). Revisit if a deploy failing late becomes a problem.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5.
  Owner decisions of 2026-12-02 (free hosting chosen by T-050, Q6 host-level
  counts only, Q1 working name "Sondaje la Control" until T-059, Q4 grades by
  name at launch after the right of reply) are in Context and in PLAN.
- 2026-12-02 (agent): task picked up on `task/T-050-web-stack-adr`
  (worktree `E:\Projects\sondaje-wt\T-050`).
- 2026-12-02 (agent), **input for the spike.** `uv run sondaje pipeline
  --site` in the worktree: 12 steps ok in 52 s; `build/site/` has 138 pages
  (117 of them under `/constatari/`), 141 files, 3.4 MB. Spike values: the
  M-3.2 campaign house effect of AtlasIntel on Nicușor Dan,
  `pres-2025-r1` (`build/m3/effects.csv`: `che` = 7.005, 90% interval
  3.188 to 10.822, reference houses curs, sociopol, verifield), and the six
  rows of AtlasIntel in that election for `chart.png`. `data_version` was
  computed as in sharing.md §9: `2026-11-28.3b6e281` (date of the last
  commit that touched `data/`, short hash of the built commit).
- 2026-12-02 (agent), **host documentation read** (all on 2026-12-02; free
  tiers change, re-check before relying on a number):
  - Cloudflare Pages limits
    (https://developers.cloudflare.com/pages/platform/limits/): 500 builds a
    month, 20,000 files per site, 25 MiB per file, `_headers` at most 100
    rules, `_redirects` at most 2,000 static + 100 dynamic rules, deployments
    kept 30 days (the 100 most recent and the production one always kept).
  - Redirects (https://developers.cloudflare.com/pages/configuration/redirects/):
    301/302/303/307/308; "redirects are always followed, regardless of
    whether or not an asset matches"; no query-parameter matching; redirects
    run before headers.
  - Headers (https://developers.cloudflare.com/pages/configuration/headers/):
    splats such as `/*.png`, `! Name` to detach, narrower rule after the
    broader one.
  - Serving (https://developers.cloudflare.com/pages/configuration/serving-pages/):
    without a top-level `404.html`, unknown paths fall back to the root
    `index.html` with status 200; default `Cache-Control: public, max-age=0,
    must-revalidate`; the CDN copy is replaced on each deploy.
  - Static asset requests are free and unlimited on the free plan
    (https://developers.cloudflare.com/pages/functions/pricing/).
  - Preview deployments
    (https://developers.cloudflare.com/pages/configuration/preview-deployments/):
    branch aliases `<branch>.<project>.pages.dev`, `X-Robots-Tag: noindex` on
    previews, and "Enable access policy" (Cloudflare Access) protects the
    previews only, not `<project>.pages.dev`.
  - Zero Trust sign-up (https://developers.cloudflare.com/cloudflare-one/setup/):
    the Free plan still asks for payment details at onboarding, with no
    charge. Free plan: up to 50 users
    (https://www.cloudflare.com/en-in/products/access/).
  - Measurement: Web Analytics on Pages works by injecting a JavaScript
    beacon (https://developers.cloudflare.com/pages/how-to/web-analytics/),
    so it is excluded by Q6. Zone analytics on the Free plan show requests,
    bandwidth, unique visitors and countries only; page views and filters by
    path or referrer in the dashboard are Pro and above
    (https://developers.cloudflare.com/analytics/account-and-zone-analytics/zone-analytics/).
    The GraphQL dataset `httpRequestsAdaptiveGroups` is available on Free
    zones with at least 31 days of data
    (https://developers.cloudflare.com/analytics/graphql-api/limits/), and
    accepts `clientRequestPath` as a dimension
    (https://developers.cloudflare.com/analytics/graphql-api/tutorials/end-customer-analytics/).
    Zone analytics need a custom domain whose DNS is on Cloudflare; there is
    no script-free count for `*.pages.dev`.
  - Custom domains (https://developers.cloudflare.com/pages/configuration/custom-domains/):
    an apex domain needs the zone on Cloudflare; a subdomain works with a
    CNAME at any DNS provider.
  - Workers static assets (the newer Cloudflare product) redirect
    `/folder` → `/folder/` with **307**
    (https://developers.cloudflare.com/workers/static-assets/routing/advanced/html-handling/)
    and do not support a domain whose nameservers are not on Cloudflare
    (https://developers.cloudflare.com/workers/static-assets/migration-guides/migrate-from-pages/).
  - Direct Upload from CI
    (https://developers.cloudflare.com/pages/how-to/use-direct-upload-with-continuous-integration/):
    `wrangler pages deploy <dir> --project-name=…`, an API token with
    Account › Cloudflare Pages › Edit, and the secrets `CLOUDFLARE_API_TOKEN`
    and `CLOUDFLARE_ACCOUNT_ID`.
  - Abuse handling (https://www.cloudflare.com/en-gb/trust-hub/abuse-approach/):
    for content Cloudflare hosts (Pages), it may remove content that breaks
    its supplemental terms; other complaints are forwarded to the operator.
  - Netlify: credit-based Free plan with a hard limit of 300 credits a month;
    a production deploy costs 15 credits, bandwidth 20 credits per GB, web
    requests 2 credits per 10,000
    (https://www.netlify.com/pricing/,
    https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/credit-based-pricing-plans/).
    Password protection is not available on the credit-based Free plan
    (https://docs.netlify.com/manage/security/secure-access-to-sites/password-protection/);
    30-day analytics are on Pro.
  - GitHub Pages (https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits):
    1 GB site, soft 100 GB a month, no redirect or header files; `curl -I
    https://pages.github.com/` returns a fixed `Cache-Control: max-age=600`.
- 2026-12-02 (agent), **renderer spike** in `E:\Projects\sondaje-spike\T-050`
  (outside the repository, not committed). Script `spike.py` builds the SVG
  of `og.png` (1200×630) and `chart.png` (1200×800 at 2×, 2400×1600 px) from
  the values above, rasterises them with **resvg-py 0.5.0** (bundles resvg
  0.49.0, MIT; one abi3 wheel per platform, about 1.2 MB, no dependency),
  with `skip_system_fonts=True` and only the bundled font files (Inter 4.1
  Regular/SemiBold/Bold TTF, Source Serif 4.005 Regular TTF). fontTools 4.69.1
  measures text for line wrapping. Python 3.12.14 in both runs.
  - **Windows 11** (uv venv): `og.png` 76,746 B,
    sha256 `f28b30e4f210e1a9…`; `chart.png` 178,402 B, sha256
    `e58ba87209c44a7f…`; glyph strip 15,733 B `92e8b6e072644ca0…`.
  - **Linux: WSL 2, Ubuntu 26.04 LTS, glibc 2.43** (standalone uv 0.12.21
    for Linux, same `uv.lock`): **the same bytes** for all three files
    (same sha256), and the same SVG input hashes. Two runs on each OS gave
    identical bytes. CI was not used: the agent does not push.
  - **Glyphs:** both fonts contain U+0218–U+021B (Ș ș Ț ț, comma below),
    Ă ă Â â Î î, and … ≈ − „ ” ← → (fontTools cmap check). The rendered strip
    "ș ț Ș Ț ă â î Ă Â Î" was inspected: commas below, not cedillas, in both
    fonts.
  - **Size:** `og.png` 77 KB (target ≤ 300 KB). A Pillow 256-colour
    quantisation halves it (38 KB) but its bytes differ between Windows and
    Linux (37,564 vs 37,693 B), so it is not used.
  - **Time:** about 47–56 ms per `og.png` and 175–190 ms per 2× `chart.png`
    on one core (Windows; Linux 47.5 ms with fonts on ext4). Font loading is
    negligible (blank canvas 14 ms with or without fonts). Estimate for 1,000
    shareable pages × 3 PNGs: about 7 minutes on one core, about 2 minutes on
    a 4-core runner; unchanged SVGs can be skipped by hash. Fonts read from
    `/mnt/e` under WSL cost 800 ms per image (9P file system), not a renderer
    issue.
  - **Pillow-only alternative** (same card drawn with `ImageDraw`): 32–48 ms,
    34 KB, but **different bytes on Windows and Linux** (33,663 vs 34,059 B),
    and it would need a second drawing code path next to `chart.svg`.
  - **cairosvg 2.9.1** on Windows: import fails, `libcairo-2.dll` not found
    (needs a native Cairo install).
  - Pitfall for T-055: in SVG, `font-family="Source Serif 4"` is invalid CSS
    (an unquoted family name cannot contain the token `4`), and resvg drew
    no text; it must be quoted (`font-family="'Source Serif 4'"`).
  - Pitfall for T-055: the headline is cut to two lines; the spike's
    headline lost its last words. A check that every headline fits is
    needed (fail the build, never truncate silently).
- 2026-12-02 (agent), **host rules spike.** `gen_host_files.py` (spike folder)
  writes `_redirects` (one static `301` per generated directory, plus
  `/efecte-de-casa` and `/efecte-de-casa/` → `/efecte-de-casa/campanie/`) and
  `_headers` (pre-launch and public variants) for a copy of `build/site/`.
  Checked with **wrangler 4.170.0 `pages dev`** (local emulator, no
  account): "Parsed 138 valid redirect rules", "Parsed 7 valid header
  rules". `curl` results: `/institute` → 301 `/institute/`;
  `/constatari/…/campanie` → 301 with slash; `/efecte-de-casa` and
  `/efecte-de-casa/` → 301 `/efecte-de-casa/campanie/` (one hop);
  `/institute/index.html` → 308 (the host's own rule); HTML
  `Cache-Control: public, max-age=0, must-revalidate`; `og.png?v=…` and
  `data.csv` `public, max-age=86400`; `/assets/*.css` `public,
  max-age=31536000, immutable`; CSP, `Permissions-Policy` and (pre-launch)
  `X-Robots-Tag: noindex, nofollow` on every response; public variant:
  `X-Robots-Tag: noindex` only when the host is `*.pages.dev`.
  - Dead end: a second block with the same pattern (`/*` twice, `/*.csv`
    twice) **replaced** the first one in wrangler, so CSP and the CSV cache
    rule were lost. The generator must emit each pattern once.
  - Without a `404.html`, `/nu-exista/` returned **200** (the root
    `index.html`, SPA fallback); with a top-level `404.html` it returned 404.
  - Sizes: `_redirects` 13,714 B (138 rules), `_headers` 1,003 B
    (pre-launch) and 1,086 B (public).
  - The prototype has inline `style="…"` attributes on 120 pages, so the
    CSP needs `style-src-attr 'unsafe-inline'` until T-052 removes them.
  - The prototype has `/constatari/{p}/_others/…` routes: `_others` is not a
    slug under sharing.md §2 (`^[a-z0-9]+(-[a-z0-9]+)*$`). Follow-up.

- 2026-12-02 (agent), **decisions** (details and alternatives in the draft
  ADR): Python generator kept (D1); Cloudflare Pages free plan, Direct
  Upload (D2); GitHub Actions + uv + `wrangler pages deploy`, manual until
  launch, `data_version` = date of the last `data/` commit + short hash of
  the built commit (D3); `--mode prelaunch|public` with the preview behind
  Cloudflare Access (D4); SVG → resvg via `resvg-py` (D5); Inter plus Source
  Serif 4 for the finding headline only (D6, a deliberate exception to "one
  family": visual-language.md reserves the serif for the finding); Cloudflare
  zone counts through the GraphQL API, no share parameter (D7); per-page
  assets cached one day rather than a year, because their URLs are copied
  without `?v=` (D8, a refinement of sharing.md §14 point 7); no versioned
  paths (D9).
- 2026-12-02 (agent): checks passed: `uv run pytest` (792 passed),
  `uv run ruff check .`, `uv run ruff format --check .`,
  `uv run sondaje validate` (0 errors, 91 warnings, unchanged).
  `origin/main` had not moved (053f51f).
- 2026-12-02 (coordinator): review passed (checks rerun; ADR read against
  sharing.md §14; Cloudflare Pages limits page re-read: 20,000 files,
  2,000 static + 100 dynamic redirects, 100 header rules). The draft ADR is
  numbered ADR-0019 (`docs/decisions/0019-public-web-stack.md`) and the links
  in `deploy.md` and `sharing.md` updated.
- 2026-12-02 (coordinator), **owner decisions on PR #55:** accept Cloudflare's
  Access sign-up (payment details, no charge) so the preview is invitation
  only; move the domain's DNS to Cloudflare when the domain is bought; every
  public deploy waits for the owner's approval in the GitHub `production`
  environment. All three match ADR-0019's defaults.

### Next steps
None. Waiting for the coordinator's review.

## Outcome
- **Delivered:**
  - `docs/decisions/draft-public-web-stack.md` (D1–D9, alternatives,
    consequences per task, the sharing.md §14 table, the host rules with
    their local check);
  - `docs/deploy.md` (owner checklist, steps 1–11, how a deploy runs,
    secret hygiene);
  - sharing.md §14 points 3, 4 and 9 and §15 question 4 marked, and a §16
    changelog row;
  - this Log with the documentation read and the spike results.
- **Key commits:** `3b6e281` (start), `7bdd129` (spike Log), `b093631` (ADR,
  deploy.md, sharing.md), and the review commit.
- **No code or dependency change.** The spike stays in
  `E:\Projects\sondaje-spike\T-050` (outside the repository).
- **Known limitations:**
  - Linux was checked on WSL 2 Ubuntu 26.04, not on the CI runner; the
    determinism test of T-055 covers CI.
  - The host rules were checked with the local emulator (`wrangler pages
    dev`), not on Cloudflare's edge.
  - That the preview access policy also covers the branch alias is
    inferred from the documentation (deploy.md step 7 checks it).
  - Free-tier numbers are as read on 2026-12-02.

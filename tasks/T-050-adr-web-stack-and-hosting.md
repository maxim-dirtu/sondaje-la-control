---
id: T-050
title: "ADR: public web stack, hosting, deployment and measurement"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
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
- [ ] The draft ADR has every decision with alternatives and consequences, and
      the sharing.md §14 table with each of the 12 points met or explicitly
      deferred.
- [ ] The spike results are logged: one `og.png` and one `chart.png` from real
      `build/` values on Windows and Linux, sizes (`og.png` ≤ 300 KB),
      determinism, and a glyph check of "ș ț Ș Ț ă â î".
- [ ] The host's redirect and header rules for sharing.md §14 points 5 and 7
      are written and checked against its documentation.
- [ ] `docs/deploy.md` gives the owner a step-by-step setup with no secret in
      the repository.
- [ ] The owner questions that remain (if any) are listed in the final report,
      each with a recommended default.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass (no code is expected to change).

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5.
  Owner decisions of 2026-12-02 (free hosting chosen by T-050, Q6 host-level
  counts only, Q1 working name "Sondaje la Control" until T-059, Q4 grades by
  name at launch after the right of reply) are in Context and in PLAN.
- 2026-12-02 (agent): task picked up on `task/T-050-web-stack-adr`
  (worktree `E:\Projects\sondaje-wt\T-050`).

### Next steps
1. Run the pipeline and site build in the worktree to get real `build/`
   values for the spike.
2. Read the host documentation (Cloudflare Pages, Netlify, GitHub Pages).
3. Renderer spike outside the repository (`E:\Projects\sondaje-spike\T-050`),
   Windows then WSL Ubuntu.
4. Write the draft ADR, `docs/deploy.md`, the sharing.md §14/§15 marks.
## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

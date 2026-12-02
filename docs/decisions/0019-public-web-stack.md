# ADR-0019: Public web stack, hosting, deployment, pre-launch mode, share images and measurement

- **Status:** Accepted (draft from T-050, numbered 2026-12-02 on the owner's approval of the PR)
- **Date:** 2026-12-02
- **Related:** ADR-0003, ADR-0007, ADR-0009, ADR-0010, ADR-0013, ADR-0014,
  ADR-0015, ADR-0017; PLAN Q1, Q4, Q6 and the Phase 5 owner decisions of
  2026-12-02; [sharing.md](../ux/sharing.md) §4, §9, §14, §15;
  [deploy.md](../deploy.md); T-050 (spike results in its Log), T-051 to T-059

## Context
Phase 5 turns the internal prototype into a public site. The prototype is a
static site that Python generates from `build/` with Jinja2 and inline SVG,
with no JavaScript (ADR-0017): 138 pages, built in about 4 s after the
pipeline (52 s in total with `sondaje pipeline --site`).
[sharing.md §14](../ux/sharing.md) lists 12 things the public stack must do.
The owner decided on 2026-12-02:

- **hosting** on a free tier that supports host-level 301 redirects and
  custom headers, chosen by T-050;
- **Q6:** measurement by host-level aggregate counts only, with no script, no
  cookies and no consent banner;
- **Q1:** "Sondaje la Control" is the working name; the domain is decided
  before T-059, so the site must work first on the host's default domain;
- **Q4:** grades are published by name at launch, labelled provisional,
  after the right-of-reply period; until then the site runs in a pre-launch
  mode that pollsters can see by invitation (T-053);
- **no lawyer:** T-054 is the pre-launch wording and risk review.

Other constraints: the repository is public (MIT code, CC BY 4.0 data and
graphics, ADR-0014); development is on Windows and CI runs on Ubuntu and
Windows; Romanian needs ș and ț with a comma below; no request to a third
party when a page loads; share images must be deterministic and `og.png`
at most about 300 KB; the owner creates every account and secret.

Host facts below were read on **2026-12-02** in the hosts' public
documentation (URLs in the T-050 Log). Free tiers change, so T-052 and T-059
re-check the numbers they rely on.

## Decision

### D1. Generator: extend the Python generator of ADR-0017
The public site is built by the existing generator in `src/sondaje/site/`,
extended by T-052. It reads `build/` directly, writes plain HTML, CSS,
images, CSV and the host files into `build/site/`, and stays the single
source of every number (ADR-0013 point 4). The build has two modes
(D4) and takes the public origin as an option:

```text
uv run sondaje site --mode prelaunch|public --origin https://<host>
```

`--mode` defaults to `prelaunch`, so a missing flag never publishes. All
internal links stay root-relative (`/institute/…`); only the absolute URLs
(`<link rel="canonical">`, `og:url`, `og:image`, the CSV `url` column, the
attribution string, `sitemap.xml`) use `--origin`. Moving to a custom domain
(Q1) is a rebuild with a new `--origin`; no route changes.

No Node tool chain is added to the build. Node appears only in the deploy
job, through the official `cloudflare/wrangler-action` (D3).

### D2. Host: Cloudflare Pages, free plan, Direct Upload project

| Criterion (free tier, read 2026-12-02) | **Cloudflare Pages** | Netlify (credit-based Free) | GitHub Pages |
|---|---|---|---|
| Host-level 301 | Yes: `_redirects`, 301/302/303/307/308, at most 2,000 static + 100 dynamic rules; applied before assets | Yes (`_redirects`) | No redirect file; a meta refresh is not a 301 |
| Custom headers | Yes: `_headers`, at most 100 rules, splats, detach (`! Name`) | Yes (`_headers`) | No; `Cache-Control: max-age=600` fixed |
| Bandwidth, requests | Static requests free and unlimited | 300 credits a month, **hard limit**: 20 credits per GB, 2 per 10,000 requests, 15 per production deploy | Soft 100 GB a month, 1 GB site |
| Builds, files | 500 builds a month (unused: we upload), 20,000 files, 25 MiB per file | Deploys cost credits | 10 builds an hour (not with Actions) |
| Previews | Every upload gets a URL; branch aliases `<branch>.<project>.pages.dev`; `X-Robots-Tag: noindex` on previews | Deploy previews | None |
| Access control for a preview | Cloudflare Access on preview deployments (Zero Trust Free, up to 50 users, email one-time PIN) | Password protection not on the Free plan; a private project needs Netlify team logins | None (public repository) |
| Custom domain, HTTPS | Yes, 100 per project; a subdomain by CNAME anywhere, an apex domain needs the zone on Cloudflare | Yes | Yes |
| Counts without a script | With the domain's DNS on Cloudflare: zone analytics; per-path counts through the GraphQL API on Free zones (D7) | Analytics on paid plans | None |
| Terms for a site that names companies | Content must respect the supplemental terms; complaints about hosted content are reviewed, others forwarded to the operator | Acceptable use policy | GitHub Terms of Service |

**Cloudflare Pages** is the only free option that meets all owner
conditions: 301s and headers, no usage cap that can take the site down
during a sharing peak, an invitation-only preview on the free plan, and
script-free counts once the domain is on Cloudflare.

- **Direct Upload:** GitHub Actions builds the site and uploads the folder
  (D3). The host never runs our pipeline, so the build is the same as in CI
  and on a laptop.
- **Lock-in is low:** the output is static files plus two plain-text files
  (`_redirects`, `_headers`), whose format Netlify also reads.
- **Pages, not Workers static assets.** Cloudflare documents a migration
  from Pages to Workers and adds features to Workers, but Workers needs the
  domain's nameservers on Cloudflare, and its automatic `/folder` →
  `/folder/` redirect is a 307. Pages is still documented and maintained.
  The same `_redirects` and `_headers` files work on Workers, so a later
  move is small.

### D3. Build and deploy: GitHub Actions, uv, `wrangler pages deploy`
T-052 adds `.github/workflows/deploy.yml`:

1. check out with full history (`fetch-depth: 0`, needed for D3.4);
2. `uv sync --locked`;
3. `uv run sondaje pipeline` (as in CI, the uv-managed Python 3.12);
4. `uv run sondaje site --mode <mode> --origin <origin>`;
5. the site checks of §14 point 11 (they run here, as a gate before the
   upload, because CI does not run the pipeline, a choice of T-044 to T-046);
6. `cloudflare/wrangler-action` (pinned by commit SHA, like `ci.yml`) with
   `pages deploy build/site --project-name=<project> --branch=<branch>`.

- **Triggers:** `workflow_dispatch` only until launch, with the mode as an
  input (default `prelaunch`). After T-059, a push to `main` also deploys
  the public site.
- **Targets:** `prelaunch` builds go to the branch alias
  `prelaunch.<project>.pages.dev`, a preview deployment covered by the
  access policy (D4). `public` builds go to production
  (`<project>.pages.dev`, later the custom domain). Until launch,
  production holds only a one-page placeholder in pre-launch mode ("în
  curând", `noindex`), so no finding is reachable without an invitation.
- **Secrets:** `CLOUDFLARE_API_TOKEN` (custom token, permission Account ›
  Cloudflare Pages › Edit) and `CLOUDFLARE_ACCOUNT_ID` are **GitHub
  environment secrets**. The `production` environment requires the owner's
  approval and accepts only `main`. Nothing secret is in the repository.
  Steps: [deploy.md](../deploy.md).
- **`data_version` (sharing.md §9):** computed by the generator from git:
  `data_date` = `git log -1 --format=%cs -- data/` (the date of the last
  commit that changed `data/`), `data_version` = `{data_date}.{short hash of
  the built commit}` (`git rev-parse --short=7 HEAD`). The hash is the
  built commit rather than the data commit, because templates and code also
  change the images, and the value is the cache key of every asset. Public
  mode refuses to build from a dirty work tree or a shallow clone; a
  pre-launch build from a dirty tree gets a `-dirty` suffix. The same value
  goes into every page, every CSV row and every image caption.
- **Rollback:** Pages keeps the production deployment and the 100 most
  recent ones; a rollback is one action in the dashboard, or a new run of
  the workflow on an earlier commit.

### D4. Pre-launch mode and how the preview is reached
One flag changes everything that must not be public before T-053 and T-054
are done (ADR-0013 point 7):

| | `--mode prelaunch` | `--mode public` |
|---|---|---|
| `<meta name="robots">` | `noindex, nofollow` on every page | none |
| `X-Robots-Tag` (`_headers`) | `noindex, nofollow` on every response | `noindex` only for `https://:project.pages.dev/*` and `https://:version.:project.pages.dev/*`, and only once `--origin` is a custom domain |
| `robots.txt` | `Disallow: /` | `Allow: /` and the sitemap |
| `sitemap.xml` | not written | every canonical URL |
| `og:*`, `twitter:*` tags | none (pasting a preview link shows no card) | full set (sharing.md §8.5) |
| Share control, "Folosește în articol" | absent | present (T-055, T-056) |
| `og.png`, `chart*.png`, `data.csv` | generated (T-054 reviews them) but not linked from `<head>` | generated and linked |
| Grade label | "uz intern" | "provizorie" (Q4) |
| Banner | "Previzualizare internă, nepublică" on every page (T-051 writes the copy) | none |
| Deploy target | branch alias `prelaunch` (preview, access policy) | production |

**Reaching the preview.** The owner enables Pages' **access policy for
preview deployments** (Cloudflare Access, Zero Trust Free plan): only the
email addresses on the policy can open `prelaunch.<project>.pages.dev`, after
a one-time PIN sent to that address. T-053 sends the link and adds each
pollster contact to the policy. The policy covers previews only, which is
why production holds a placeholder until launch. The documentation names
the hash URLs (`<hash>.<project>.pages.dev`) as covered; T-052 checks on the
first deploy that the `prelaunch` alias also asks for a login (deploy.md
step 7).

The Zero Trust Free plan asks for payment details at sign-up (no charge).
**Fallback** if the owner does not want that: an unlisted alias with a
random suffix (`prelaunch-<8 random characters>`), `noindex, nofollow`,
`robots.txt` `Disallow: /`, and a notice that the link is confidential. This
fallback keeps the link out of search results but does not stop anyone who
has the link.

### D5. Image renderer: SVG templates rasterised with resvg
Each image is first written as **SVG** by Python, with the same drawing code
and the same numbers as the page's inline charts (`src/sondaje/site/svg.py`).
`chart.svg` is that SVG. The PNGs (`og.png`, `chart.png`,
`chart-portrait.png`) are rasterised from it with **resvg**, through the
Python binding **`resvg-py`** (0.5.0 bundles resvg 0.49.0, MIT; one abi3
wheel per platform, about 1.2 MB, no dependency). The renderer is called with
`skip_system_fonts=True` and only the committed font files (D6), so no
system font can change the output. **fontTools** measures text widths to
wrap headlines.

- **Spike result:** `og.png` and `chart.png` from real `build/` values were
  **byte-identical on Windows 11 and on Ubuntu 26.04 (WSL 2)**, and across
  runs.
  - Sizes: `og.png` 77 KB (limit 300 KB), `chart.png` at 2× 178 KB.
  - Times: about 50 ms per `og.png` and 190 ms per 2× chart on one core,
    so 1,000 pages × 3 PNGs take about 7 minutes on one core and about 2 on
    a 4-core runner.
  - No palette quantisation: it halves the size but its bytes differ
    between platforms.
- **Dependencies:** `resvg-py` (pinned to an exact version, because the
  bytes depend on the resvg version) and `fonttools` are **runtime
  dependencies that T-055 adds**. T-050 adds none.
- **Determinism is tested:** T-055 adds a test that renders a small fixture
  SVG and compares its SHA-256 with a committed value. It runs in both CI
  jobs (Ubuntu and Windows).
- **Speed:** rendering runs in a process pool. The build may skip an image
  whose SVG hash has not changed.
- **SVG rules for T-055:**
  - quote family names that contain a digit (`font-family="'Source Serif
    4'"`); unquoted, resvg drew no text;
  - every headline must fit its two lines: the build fails rather than
    truncating, because truncation cut words in the spike.

### D6. Fonts: Inter, plus Source Serif 4 for the finding headline only
- **Inter 4.1** ([rsms/inter](https://github.com/rsms/inter), SIL OFL 1.1, no
  Reserved Font Name) is the one family for the interface and all image text,
  in weights 400, 600 and 700. It covers Ș ș Ț ț (U+0218–U+021B, comma
  below), Ă ă Â â Î î, and … ≈ − „ ” ← →.
- **Source Serif 4** (4.005,
  [adobe-fonts/source-serif](https://github.com/adobe-fonts/source-serif),
  SIL OFL 1.1, Reserved Font Name "Source") is kept only for the
  one-sentence finding, as [visual-language.md](../ux/visual-language.md)
  requires.
- **Committed files** (T-052 and T-055 add them, with the OFL texts):
  - for pages: Inter subset WOFF2 (Latin-1, Ă ă Ș ș Ț ț, punctuation,
    arrows; about 22 KB per weight with `pyftsubset`), and the **official,
    unmodified** `SourceSerif4-Regular.ttf.woff2` (76 KB). A subset of
    Source Serif would be a Modified Version, which may not keep the
    reserved name, so it is either served unmodified or renamed.
  - for images: the full TTFs `Inter-Regular.ttf`, `Inter-SemiBold.ttf`,
    `Inter-Bold.ttf` and `SourceSerif4-Regular.ttf`.
- Font files have versioned names and are served from `/assets/` with a
  one-year cache (D8 table). The monospace stack stays system-only: its text
  is ASCII (M-IDs).
- Copy uses U+0219 and U+021B, never the cedilla forms U+015F and U+0163.
  The T-051 scan should flag the cedilla forms.

### D7. Measurement (Q6): Cloudflare zone counts, no script
- **What the host offers.**
  - Pages' "Web Analytics" injects a JavaScript beacon, so it stays **off**.
  - Script-free counts exist only for a **zone**: the custom domain with its
    DNS on Cloudflare (the free plan is enough). There is none for
    `*.pages.dev`, and none is needed before launch.
  - On a Free zone, the dashboard shows only totals: requests, bandwidth,
    unique visitors and countries. Page views and filters by path or
    referrer are on Pro.
  - The **GraphQL Analytics API** dataset `httpRequestsAdaptiveGroups` is
    available on Free zones, with at least 31 days of data, and groups by
    `clientRequestPath` and other dimensions. T-058 confirms the dimensions
    of the zone with the API's settings node.
- **What can be counted (T-058):**
  - successful HTML responses per route family (`/institute/`,
    `/constatari/`, …);
  - referrer hosts (a proxy for links opened from Facebook, WhatsApp web,
    X, or news sites);
  - file requests for `data.csv`, `chart.png`, `chart-portrait.png` and
    `chart.svg` (downloads and hotlinks);
  - requests for `og.png` (preview crawlers, a rough proxy for links being
    pasted).

  The counts are sampled, include bots, and are kept for about a month, so
  T-058 keeps monthly aggregates (no IP address, no user agent string) with
  a read-only analytics token.
- **What cannot be counted:** share clicks, and which button was used. This
  is accepted.
- **No share-link parameter** is added (sharing.md §4.4 stays as written).
- **No cookies:** T-058 checks that no response sets a cookie, and keeps
  off the Cloudflare features that can set one (bot and challenge features).

### D8. Cache headers, redirects and the 404 page
The generator writes `_redirects` and `_headers` into `build/site/` (T-052).
The spike checked the rules below with `wrangler pages dev` 4.170.0 and
`curl`.

- **Redirects:** one static `301` per generated directory
  (`/institute/alfa /institute/alfa/ 301`), plus `/efecte-de-casa` and
  `/efecte-de-casa/` → `/efecte-de-casa/campanie/` in one hop.
  - Without these rules, Pages redirects with **308**. That is also
    permanent, but sharing.md asks for 301.
  - A build check keeps the count at most 2,000. Above that, the largest
    families (comparisons, findings) fall back to the host's 308, and
    sitemaps and links only ever use the slash form.
- **Headers:**

| Path | `Cache-Control` | Why |
|---|---|---|
| `/*` (HTML, default) | `public, max-age=0, must-revalidate` | New data shows at once; `ETag` makes revalidation cheap |
| `/assets/*` (CSS, JS, fonts) | `public, max-age=31536000, immutable` | Always linked with `?v={data_version}` or a versioned file name |
| `/*.png`, `/*.svg`, `/*.csv` (per-page assets) | `public, max-age=86400` | Linked with `?v=` from our pages, but these URLs are also copied bare into articles and chats; one day bounds staleness, and social platforms still refresh on a new `?v=` |

- **Headers on every response:** `Content-Security-Policy` with
  `default-src 'self'` (this enforces "no third-party request"),
  `frame-ancestors 'none'` except later for `/incorporare/*` (T-056),
  `style-src-attr 'unsafe-inline'` until T-052 removes inline style
  attributes, `X-Content-Type-Options: nosniff`, `Referrer-Policy`,
  `Permissions-Policy`. Scripts are files under `/assets/`, never inline.
- **One block per URL pattern:** wrangler kept only the last block of a
  repeated pattern, so the generator writes each pattern once.
- **404:** a top-level `404.html` is required. Without it, Pages answers
  unknown paths with the home page and status 200 (checked). The
  comparison canonicalisation script of sharing.md §5 is
  `/assets/404.js`.

### D9. Snapshots for citation (sharing.md §15 question 3)
There are no versioned paths. Every page, image and CSV row carries the
`data_date` and `data_version`. T-057 publishes a changelog of data versions
(date, what changed, the commit). Since the repository is public, any
`data_version` can be rebuilt from its commit. Versioned paths are
rejected: they would multiply the files per deploy (20,000-file limit), and
they would keep corrected numbers online and shareable.

### sharing.md §14: how each point is met

| # | Requirement | How | Who |
|---|---|---|---|
| 1 | Static HTML per route | D1: one `index.html` per path, status 200, no JavaScript needed | T-052 |
| 2 | Per-page `<head>` metadata | D1: templates write §8.5 into the static HTML, in public mode only (D4) | T-055 |
| 3 | Images at build time | D5 (SVG → resvg), D6 fonts; deterministic, `og.png` about 77 KB | T-055, T-056 |
| 4 | CSV per page and for `/date/` | D1: the generator writes them from `build/` (§10.3 columns, `data_version` per row) | T-056 |
| 5 | Redirects (301) | D8: static 301 rules in `_redirects`, checked locally | T-052 |
| 6 | 404 page with the comparison script | D8: top-level `404.html`, script in `/assets/404.js` | T-052 |
| 7 | Cache headers | D8 table (per-page assets one day instead of a year, with the reason) | T-052 |
| 8 | `sitemap.xml`, `robots.txt` | D4: public mode writes both; pre-launch disallows all | T-052 |
| 9 | Pre-launch mode | D4: `--mode prelaunch` (default), preview behind the access policy | T-052, T-053 |
| 10 | Share actions without SDKs | Plain links plus a small `/assets/share.js`; the CSP blocks third-party requests | T-055 |
| 11 | CI checks | Fixture tests in `pytest` (URL builder, renderer hash); full-site checks gate the deploy workflow (D3 step 5) | T-055 |
| 12 | Embeds (later) | Deferred to T-056: static `/incorporare/…` pages, with a `frame-ancestors` exception in `_headers` | T-056 |

### Host rules for §14 points 5 and 7 (checked in the spike)
These files were generated for a copy of the prototype's `build/site/` and
served with `wrangler pages dev` 4.170.0 ("Parsed 138 valid redirect rules",
"Parsed 7 valid header rules"). T-052 writes the generator; the rules are
the contract.

`_redirects` (first lines; one line per generated directory follows):

```text
/efecte-de-casa /efecte-de-casa/campanie/ 301
/efecte-de-casa/ /efecte-de-casa/campanie/ 301
/alegeri /alegeri/ 301
/alegeri/parl-2024-cd /alegeri/parl-2024-cd/ 301
/institute /institute/ 301
/institute/atlasintel /institute/atlasintel/ 301
```

`_headers`, pre-launch mode:

```text
/*
  Cache-Control: public, max-age=0, must-revalidate
  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self'; style-src-attr 'unsafe-inline'; script-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'none'
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  X-Robots-Tag: noindex, nofollow

/assets/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable

/*.png
  ! Cache-Control
  Cache-Control: public, max-age=86400

/*.svg
  ! Cache-Control
  Cache-Control: public, max-age=86400

/*.csv
  ! Cache-Control
  Cache-Control: public, max-age=86400
  ! Content-Type
  Content-Type: text/csv; charset=utf-8
```

Public mode: the same file without the `X-Robots-Tag` line. Once `--origin`
is a custom domain, it adds:

```text
https://:project.pages.dev/*
  X-Robots-Tag: noindex

https://:version.:project.pages.dev/*
  X-Robots-Tag: noindex
```

`curl` results:

- `/institute`, `/institute/atlasintel` and
  `/constatari/…/campanie` answered 301 to the slash form.
- `/efecte-de-casa` and `/efecte-de-casa/` answered 301 to
  `/efecte-de-casa/campanie/`.
- `/institute/index.html` answered 308 (the host's own rule).
- HTML, `og.png?v=…`, `data.csv` and `/assets/site.css?v=…` carried the
  `Cache-Control` values of the D8 table.
- With a `404.html`, `/nu-exista/` answered 404.
- In public mode, `Host: sondaje.pages.dev` got `X-Robots-Tag: noindex`
  and `127.0.0.1` did not.

The emulator is not the production edge: T-052 repeats these checks
against the first real deployment.

## Consequences
- **T-051:** writes the pre-launch banner and placeholder copy, and adds the
  cedilla forms of ș and ț to the scan.
- **T-052:**
  - adds `--mode`, `--origin`, `data_version`, the `_redirects` and
    `_headers` generator (one block per pattern, limit checks), `404.html`,
    `robots.txt`, `sitemap.xml`, the fonts with their licences, the
    production placeholder and `deploy.yml`;
  - removes inline style attributes;
  - fixes the `_others` path segment, which is not a slug.
- **T-053:** sends the `prelaunch` link and keeps the access policy's email
  list; each notice states its `data_version`. Whether each pollster sees
  every page or only its own is a T-053 choice: by default, the policy
  opens the whole preview.
- **T-054:** reviews pages and images on the pre-launch preview. The risk
  register includes the host's abuse process (a complaint may lead the host
  to disable content); the mitigation is that the site is plain static files
  that can be redeployed on another host from the public repository.
- **T-055:** adds `resvg-py` (exact pin) and `fonttools` as runtime
  dependencies, the SVG templates, the determinism test, the headline-fit
  check and the Open Graph tags (public mode only).
- **T-056:** CSV, the portrait PNG, `chart.svg`, and later the embeds with
  their `frame-ancestors` exception.
- **T-057:** the data-version changelog (D9).
- **T-058:** needs the custom domain on a Cloudflare zone, a read-only
  analytics token, monthly aggregates, the cookie check and the privacy note.
- **T-059:**
  - domain and DNS on Cloudflare, then a rebuild with the new `--origin`;
  - the first `public` deploy to production, then `push` deploys;
  - `*.pages.dev` stays `noindex` or is redirected to the domain;
  - the way back to pre-launch is a rollback, or a deploy with
    `--mode prelaunch`.
- **Limits to watch:**
  - 20,000 files per deployment: about 6 files per shareable page, so
    roughly 3,000 shareable pages. Comparisons grow fastest (1,925 for 15
    houses); sharing.md §5 already allows the generic preview for 3–4-house
    comparisons.
  - 2,000 static redirects (above).
  - The build checks both counts and fails before the upload.
- **Accepted costs:**
  - the owner holds a Cloudflare account, and a payment method on file for
    Zero Trust;
  - analytics are coarse and sampled;
  - Node runs in the deploy job;
  - two font families.

## Alternatives considered
- **Generator.**
  - Astro or Eleventy reading `build/`: mature, with image plug-ins, but a
    second language and tool chain. Python would have to export JSON, the
    page logic and copy would be split across two languages, and images
    would still need a renderer. Rejected.
  - A Streamlit or server app: rejected in ADR-0017 (no crawlable static
    HTML).
- **Host.**
  - **Netlify:** same `_redirects` and `_headers` files, but the credit
    Free plan has a hard monthly limit, so a sharing peak or a run of
    deploys can pause the site. It has no password protection on Free, and
    analytics are paid. Rejected.
  - **GitHub Pages:** free and simple, but no 301s (meta refresh only), no
    custom headers (fixed `max-age=600`), and no way to restrict a preview
    of a public repository. A workaround (Cloudflare proxy in front) adds a
    second service anyway. Rejected.
  - **Cloudflare Workers static assets:** see D2 (307 redirects, nameservers
    on Cloudflare). Kept as the migration path.
- **Deploy through Pages' own Git integration:** the host's build image
  would have to run uv and the whole pipeline, outside our CI, with deploys
  on every push. Rejected for Direct Upload from Actions.
- **Pre-launch access.**
  - A password through a Pages Function: it is JavaScript in the
    repository, `_redirects` and `_headers` do not apply to Function
    responses, and Function requests count against the Workers quota.
    Rejected.
  - An unlisted link only: kept as the fallback in D4.
- **Renderer.**
  - **Pillow drawing:** fast and light, but a second drawing code path next
    to `chart.svg`, and its PNG bytes differed between Windows and Linux in
    the spike. Rejected.
  - **cairosvg:** needs a native Cairo library; it failed to import on
    Windows. Rejected.
  - **Headless browser (Playwright):** renders HTML and CSS directly, but
    downloads a browser of about 150 MB, is slower per image, and its text
    rasterisation depends on the platform. Rejected.
  - **skia-python:** a larger native wheel with an imperative API, and no
    advantage over resvg for SVG input. Not pursued.
- **Fonts.**
  - Inter only: one family fewer and 76 KB less, but it drops the serif
    that visual-language.md reserves for the finding. Left to T-052 if the
    weight matters.
  - System fonts in images: not deterministic and without guaranteed
    comma-below glyphs. Rejected.
- **Measurement.**
  - Cloudflare Web Analytics or any script: excluded by Q6.
  - Share-link parameters: excluded by default (sharing.md §4.4).
- **Snapshots.** Versioned paths: see D9.

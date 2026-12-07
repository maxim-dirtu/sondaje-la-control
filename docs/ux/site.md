# The public site (T-052)

**Task:** T-052 · **Decisions:**
[ADR-0019, public web stack](../decisions/0019-public-web-stack.md) (D1, D3,
D4, D8), [ADR-0017](../decisions/0017-static-site-from-build.md),
[ADR-0013](../decisions/0013-distribution-and-reuse.md),
[ADR-0014](../decisions/0014-licenses.md) · **Related:**
[sharing.md](sharing.md) (URL scheme), [prototype.md](prototype.md)
(screens and display rules), [copy-guidelines.md](copy-guidelines.md),
[deploy.md](../deploy.md), [RIGHT_OF_REPLY.md](../RIGHT_OF_REPLY.md)

The prototype of T-030 to T-046 is now the public site: **one generator, two
modes**. The internal prototype is the pre-launch mode. This file documents
what T-052 added: the modes, the routes, the host files, the route ledger,
the right of reply on the card, the licences, the checks and the deploy.
The screens themselves (what each page shows and its display rules) are in
[prototype.md](prototype.md), which stays the reference for them; its many
inbound links (mock-ups, README, PLAN, storyboard) are why it was not
renamed.

## Commands

| Purpose | Command |
|---|---|
| Pre-launch preview (the default), served locally | `uv run sondaje site --serve` |
| Public site (needs a clean work tree and every route in the ledger) | `uv run sondaje site --mode public --origin https://<host>` |
| The same, after the pipeline | `uv run sondaje pipeline --site --site-mode public --site-origin https://<host>` |
| Production placeholder ("În curând"), no `build/` needed | `uv run sondaje site --placeholder` |
| Record the routes of a public build in the ledger (commit it after) | `uv run sondaje site --mode public --record-routes` |
| Checks before an upload | `uv run sondaje site-check --mode prelaunch\|public --origin https://<host>` |
| The same build without the grade in the card previews (T-054 may choose it at launch) | `uv run sondaje site --mode public --withhold-grade-previews` |

Every build writes the `og.png` previews (T-055, [sharing.md](sharing.md) §8.7):
`--image-cache` (default `build/og-cache/`) keeps the PNG of every SVG, so an
unchanged image is not rendered again.

`--serve` answers unknown paths with `404.html` and status 404, as the host
does, so the 404 page and its comparison script can be tried locally.

## Modes (ADR-0019 D4)

| | `--mode prelaunch` (default) | `--mode public` |
|---|---|---|
| `<meta name="robots">` | `noindex, nofollow` on every page | none (only the 404 and notice pages carry `noindex`) |
| `X-Robots-Tag` (`_headers`) | `noindex, nofollow` on every response | none on `*.pages.dev`; once `--origin` is a custom domain, `noindex` for `https://:project.pages.dev/*` and `https://:version.:project.pages.dev/*` |
| `robots.txt` | `Disallow: /` | `Allow: /` and the sitemap |
| `sitemap.xml` | not written | every canonical page URL |
| `<link rel="canonical">` | on every page, absolute on `--origin` | same |
| `og:*`, share controls, "Folosește în articol" | none | `og:*` and `twitter:card` on every page and a share control on every shareable page (T-055, [sharing.md](sharing.md) §8, §11); "Folosește în articol" is T-056 |
| `og.png` | written for every shareable page, and the generic `/og.png`, but not linked (T-054 reviews them) | the same images, linked from `og:image` with `?v={data_version}` |
| Banner | `site.prelaunch_banner` on every page | none |
| Grade | "Notă provizorie X", the certainty, tag "uz intern" (`grade.internal`), callout `grade.internal_title` / `internal_long` | "Notă provizorie X", the certainty; callout `grade.public_title` / `public_long`; `grade.reply_line` with a link to `#replica` for a house that was notified |
| Footer | `site.right_of_reply` | `site.right_of_reply_public` + `site.right_of_reply_link` (to `/pentru-jurnalisti/#corecturi`) |
| Right of reply, open period | shown (`reply.open`) | never shown |
| Dirty work tree | allowed, `data_version` gets `-dirty` | refused, as is a shallow clone |

**Every page** shows the data date and `data_version` (sharing.md §9,
`site.data_date`, `site.data_version`), the attribution string of that page
(`reuse.attribution_text`, with the page title and its canonical URL), and
the licences with links to `LICENSE` (MIT) and `LICENSE-DATA` (CC BY 4.0).
`data_date` and `data_version` come from `sondaje.replies.version`, so the
pages and the right-of-reply notices carry the same value, and recording a
notice under `data/replies/` does not move the data date. Every stylesheet
and script is linked with `?v={data_version}` (the one-year cache of
`/assets/*`, D8).

`--origin` defaults to `https://sondaje-la-control.pages.dev` (the project
name of deploy.md step 2). All internal links stay root-relative; only the
canonical URLs, the sitemap and the attribution string use the origin.

## Routes

Every route of sharing.md §4.1 that `build/` supports is generated. On the
MVP data (2026-12-07) a build has **187 HTML files** and 194 files in all:

| Family | Pattern | Pages | Since |
|---|---|---|---|
| Home | `/` | 1 | T-030 |
| Pollster index, cards | `/institute/`, `/institute/{p}/` | 1 + 4 | T-030 |
| Elections | `/alegeri/`, `/alegeri/{e}/` | 1 + 3 | T-030 |
| Heatmaps | `/efecte-de-casa/{measure}/[{e}/]` (+ the redirect page of `/efecte-de-casa/`) | 8 + 1 | T-033, T-045 |
| Campaign findings (timelines) | `/constatari/{p}/{entity}/{e}/campanie/` | 70 | T-033 |
| Final-poll findings | `/constatari/{p}/{entity}/{e}/finale/` | 47 | T-033 |
| **Pooled findings** | `/constatari/{p}/{lean}/toate/finale/`, one per `bias.csv` row | 35 | T-052 |
| **Comparison picker, comparisons** | `/comparatie/`, `/comparatie/{p1}/{p2}[/{p3}[/{p4}]]/` | 1 + 11 | T-052 |
| Methodology, sources | `/metodologie/`, `/surse/` | 2 | T-030, T-051 |
| **For journalists: citation, reuse terms, corrections, changelog, contact** | `/pentru-jurnalisti/` (`#despre`, `#citare`, `#licenta`, `#cifre`, `#exemple`, `#date`, `#corecturi`, `#modificari`, `#contact`) | 1 | T-052 (slot), T-057 |
| **404** | `/404.html` | 1 | T-052 |
| **Notice of a retired route** | any route of the ledger that `build/` no longer produces | 0 today | T-052 |

- **`altii`:** the "others" bucket of `build/` (`_others`) is not a slug
  (sharing.md §2), so its findings use the segment `altii`
  (`routes.OTHERS_KEYWORD`; no entity may use that ID).
- **Pooled findings:** the stored `m̄`, its 90% interval and `P(side)`; `b`
  as context; then, election by election, the final poll's error against
  the result (no interval), the model's `m` with its interval and the common
  miss `γ` with its interval. A row without an estimate shows its stored
  reason, never a number. The pooled grid's cells and the card's pooled
  table link to these pages.
- **Comparisons:** every canonical selection of 2 to 4 houses with a card
  (sharing.md §5). Per election: each house's final poll, its mean error on
  the common set against the result, the comparison with the other houses
  (context), and its M-3.5 campaign verdicts counted by category; the grades
  sit on top, with "provizorie" and the certainty. The picker lists every
  selection; each card links its canonical pairs ("Comparați cu"). A typed
  non-canonical comparison URL reaches the 404 page, whose script
  (`/assets/404.js`, no request) sorts and de-duplicates the IDs and opens
  the canonical page if it exists.
- **Not generated:** `/date/` (T-056) and `/incorporare/` (reserved, T-056).
  Nothing links to them.
- **The annulled round (ADR-0020):** the page of an election that the
  registry marks `annulled` (`pres-2024-r1`) carries the full notice
  (`election.annulled_notice`: the Court's decision, the official count of
  the votes cast as the reference, outside the grades); its heatmap and
  finding pages carry the short line `caveat_band.annulled`, and a pooled
  finding that includes it carries `pooled_finding.annulled` (T-070). Its
  name always ends in "(anulat)" (`election_names.presidential_annulled`).
  The methodology page lists the analysed elections and those that count for
  the grade (`methodology.s_elections_body_split`).

## Host files (ADR-0019 D8)

`sondaje.site.host` writes, at the root of the build:

- `_redirects`: `/efecte-de-casa` and `/efecte-de-casa/` → `/efecte-de-casa/campanie/`
  in one hop, then one `301` per generated directory (186 rules today). Above
  2,000 rules the comparisons, then the findings, are left to the host's own
  308; the build fails if that is still too many.
- `_headers`: one block per pattern (`/*`, `/assets/*`, `/*.png`, `/*.svg`,
  `/*.csv`, and the two `pages.dev` blocks in public mode on a custom
  domain), with the cache rules of the D8 table, `X-Content-Type-Options`,
  `Referrer-Policy`, `Permissions-Policy` and the content security policy
  `default-src 'self'; img-src 'self' data:; style-src 'self'; script-src
  'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'none';
  base-uri 'self'; form-action 'none'; object-src 'none'`. There is **no
  `'unsafe-inline'`**: T-052 removed the inline `style` attributes (legend
  swatches became classes; party swatches and chart swatches became SVG
  `fill` attributes), and no page has an inline script.
- `404.html`, `robots.txt`, and `sitemap.xml` in public mode.

The build fails before writing too many files (20,000), redirects (2,000)
or header rules (100).

## Retired routes: the route ledger (sharing.md §2)

`src/sondaje/site/published_routes.txt` lists every canonical route that a
public deploy has put online, sorted and append-only. It is empty until the
launch.

- **Every build** reads it. A ledger route that `build/` no longer produces
  (a withdrawn or corrected-away item) gets a notice page
  (`retired.title`, `retired.body`, a link to the public changelog
  `/pentru-jurnalisti/#modificari`, `noindex`), never a 404, and is left out
  of the sitemap. The route is never reused; the withdrawal gets a
  `withdrawal` entry in the changelog (below).
- **A public build refuses to run** when one of its canonical routes is not
  in the ledger, so a route cannot go public unrecorded. Before a public
  deploy (T-059, and every later one), run
  `uv run sondaje site --mode public --record-routes` (on a clean tree),
  commit the ledger, and deploy that commit.

## Right of reply on the card (T-053 slot spec)

The card section "Răspunsul institutului" (`#replica`, after the grade
block) reads `data/replies/` as stored; the newest notice drives the state
and older replies are listed under `reply.earlier`:

| Record | Shown |
|---|---|
| `replied`, `published = true` | `reply.received` (or `reply.received_late` after the deadline), the house's text verbatim with its line breaks in `<blockquote class="reply-text">`, `reply.house_link` if `reply_url`; with `texts/<id>.answer.txt`, `reply.objection_title` and `reply.answer_title` (dated `acknowledged_date`, else `reply_date`) |
| `replied`, `published = false` | `reply.no_text` |
| `open` | `reply.open`, pre-launch only |
| `no_reply` | `reply.no_reply` |
| no notice | no section, and no `grade.reply_line` |

The wording scan leaves `blockquote.reply-text` out, as it leaves `<cite>`
out: the house's words are not our copy (copy-guidelines §6). In public
mode, `/pentru-jurnalisti/#corecturi` lists the cards with a reply.

## The journalists page and the public changelog (T-057)

`/pentru-jurnalisti/` is described section by section in
[sharing.md](sharing.md) §12; its copy is `[journalists]` and `[changelog]`
in the locale file. It is built in both modes; in pre-launch mode it carries
the banner and a callout (`journalists.prelaunch_title`, `prelaunch_body`)
saying that its rules apply from the launch.

- **Changelog** (`#modificari`, ADR-0019 D9): read from
  `data/changelog/changelog.csv` (DATA_MODEL.md §12; `sondaje.changelog`),
  newest first. `sondaje validate` checks it (R-95…R-99), and `data_date`
  leaves `data/changelog/` out, like `data/replies/`.
- **How an entry is made:** the task that changes data, method or a page
  appends a row with an empty `published_date` and `data_version` (pending),
  in the same pull request. A public build shows a pending row with its own
  `data_version`, since that build is the deploy that publishes it. After
  the deploy, the coordinator fills both columns with the deploy's date and
  the footer's version (a `chore/T-000-…` branch; `verified = true`). T-059
  does this for the launch entry.
- **Contact:** the repository's GitHub issues (`routes.ISSUES_URL`; owner
  decision on PR #64). No email address is printed.
- **Corrections policy** (constants in `sondaje.changelog`): an answer within
  `ACKNOWLEDGE_DAYS` (7), a confirmed error corrected and listed within
  `CORRECTION_DAYS` (14) of the confirmation, unless it changes a house's
  findings materially: then the right-of-reply period comes first
  (RIGHT_OF_REPLY.md §8).

## Checks (`sondaje site-check`)

Run by the deploy workflow before every upload, and by
`tests/test_site_public.py` on both modes:

- every internal link and asset resolves;
- **no third-party request**: no `src`, `srcset`, `<link href>`, CSS `url()`
  or `@import` outside the site (links that a reader follows are allowed);
- no inline style, inline script or event-handler attribute;
- the mode (robots, banner, "uz intern", canonical URLs, sitemap,
  `X-Robots-Tag`, `robots.txt`);
- host limits and the `_redirects` / `_headers` rules;
- the automated part of **WCAG 2.1 AA**: `lang`, a title, one `h1` and no
  skipped heading level, text alternatives, link and button names, unique
  ids, data tables with header cells, zoom not disabled, the skip link, and
  the contrast of the colour tokens (text ≥ 4.5:1 on the backgrounds it is
  used on, the heat ramp, graphics and the focus ring ≥ 3:1);
- the **share previews** (T-055, sharing.md §14 point 11): the `og:*` tags of
  every public page, `og:url` equal to the canonical URL, an `og:image` that
  exists; every shareable page's own `og.png`, 1200 × 630 and at most 300 KB
  (both modes); the share control on exactly the shareable pages in public
  mode and on none in pre-launch mode; no link to a non-canonical comparison
  URL; the excluded words in the `og:` text;
- the **weight budget** per page type (below; since T-055 it also counts the
  share script of the public pages).

### Performance budget (measured 2026-12-07, MVP data)

Bytes a first visit downloads: the gzip-compressed HTML plus the three
stylesheets (11.6 KB gzip). Pages load no font, image or script (the 404
page loads `/assets/404.js`, 1 KB). Every page makes **4 requests**, all to
its own origin.

| Page type | Pages | Median | Largest | Budget | Largest page |
|---|---|---|---|---|---|
| home | 1 | 18.6 KB | 18.6 KB | 30 KB | `/` |
| index | 3 | 13.8 KB | 21.5 KB | 30 KB | `/institute/` |
| pollster | 4 | 32.6 KB | 34.4 KB | 50 KB | `/institute/sociopol/` |
| election | 3 | 24.3 KB | 29.7 KB | 45 KB | `/alegeri/pres-2025-r1/` |
| heatmap | 8 | 15.6 KB | 16.9 KB | 25 KB | `/efecte-de-casa/finale/` |
| finding | 152 | 16.2 KB | 21.2 KB | 30 KB | `/constatari/sociopol/george-simion/pres-2025-r1/campanie/` |
| comparison | 11 | 14.4 KB | 14.6 KB | 25 KB | `/comparatie/atlasintel/curs/sociopol/verifield/` |
| methodology | 1 | 22.1 KB | 22.1 KB | 35 KB | `/metodologie/` |
| sources | 1 | 26.9 KB | 26.9 KB | 40 KB | `/surse/` |
| other | 2 | 13.2 KB | 13.2 KB | 20 KB | `/pentru-jurnalisti/` |

Each budget is about 1.5 times the largest page of its type and at most
50 KB, about 1 s of transfer on a slow 3G link (400 kbit/s). Throttled to
400 kbit/s with 400 ms latency and **no compression** (the local server
does not compress; Cloudflare does), the load event came at 2.0–2.1 s
(home, a timeline, the methodology) and 4.3–4.4 s (a card, an election
page), with no request to another origin.

**Public mode (T-055, 2026-12-07):** the `og:*` tags, the share control and
`/assets/share.js` (0.8 KB gzip, `defer`) add about 1.5 KB to a shareable
page; every page stays within its budget (largest: finding 23.2 KB of 30,
pollster 36.5 KB of 50, election 31.7 KB of 45). The pages still load no
font: the web fonts of ADR-0019 D6 (about 140 KB) would exceed every budget,
so they stay out (T-055 Decision 4); the images use the committed TTFs.

### Accessibility pass (2026-12-07)

- **Automated:** `site-check` on both modes: 0 issues; colour tokens all
  pass (lowest text pair: white on `--heat-over-4`, 4.54:1; lowest graphic
  pair: `--color-market` on `--color-surface`, 3.11:1).
- **Keyboard** (card `/institute/atlasintel/`, election
  `/alegeri/pres-2025-r1/`, campaign finding
  `/constatari/atlasintel/nicusor-dan/pres-2025-r1/campanie/`): the first
  Tab reaches the skip link, which moves the focus to `<main>`; the focus
  ring (2563eb, 1.6 px) is visible on every link and button; the tab order
  follows the reading order (header, breadcrumb, content, footer); a source
  button (↗) opens its popover with Enter, the next Tab enters the popover,
  and its close button or the source button closes it; `<details>` open
  with Enter.
- **Screen-reader proxy** (the browser's accessibility tree, same 3 pages):
  landmarks banner, navigation "Principal", main, contentinfo (plus the
  named selector navigations); heading outlines without a skipped level;
  every chart is `role="img"` with a `<title>` and a `<desc>` that lists its
  values; decorative SVGs are `aria-hidden`; tables expose their column
  headers.
- **Not done here:** a pass with a real screen reader (NVDA, VoiceOver) and
  a pass on a phone. Proposed for T-054 stage 2 (Follow-up).

## Deploy

`.github/workflows/deploy.yml`, manual only until T-059
(Actions › Deploy site › Run workflow, on `main`), target:

| Target | Builds | Goes to | Environment |
|---|---|---|---|
| `prelaunch` (default) | `site --mode prelaunch` | branch alias `prelaunch.<project>.pages.dev` (access policy) | `preview` |
| `placeholder` | `site --placeholder` | production `<project>.pages.dev` | `production` (owner approval) |
| `public` | `site --mode public`, after `reply-check --publication` and `wording-scan` | production | `production` (owner approval) |

Steps: check out with full history, `uv sync --locked`, `sondaje validate`,
`sondaje pipeline`, the gates of the target, the build, `sondaje
site-check`, then `cloudflare/wrangler-action` (pinned by SHA, wrangler
4.170.0) with `pages deploy build/site --project-name=… --branch=…`. The
owner's setup is [deploy.md](../deploy.md) steps 1–7.

## Decisions (T-052 Log)

1. One generator with modes, not a fork; the prototype is pre-launch mode.
2. The per-election `m` lives on the pooled finding page, not in a new card
   column (the card already has four result-first blocks).
3. Targets: WCAG 2.1 AA (automated checks in `site-check`, keyboard pass,
   accessibility-tree pass); the weight budgets above; local tools only,
   no service receives the pages.
4. The preview shows the whole pre-launch build to the owner and the invited
   pollster contacts (Cloudflare Access, deploy.md step 6); production shows
   only the placeholder until T-059.

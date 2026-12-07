# Sharing, export and reuse: URL scheme and UX concept

**Task:** T-032 · **Status:** concept, for owner review · **Related:**
[ADR-0003](../decisions/0003-neutral-language.md),
[ADR-0007](../decisions/0007-mvp-scope.md),
[ADR-0010](../decisions/0010-grades-and-card-framing.md),
[ADR-0012](../decisions/0012-mvp-pollsters.md),
[ADR-0013](../decisions/0013-distribution-and-reuse.md),
[ADR-0014](../decisions/0014-licenses.md),
[DATA_MODEL §4](../DATA_MODEL.md), [storyboard.md](storyboard.md),
[visual-language.md](visual-language.md); input:
[distribution-playbook-input.md](distribution-playbook-input.md)

This document has two parts:

- **Part A, the URL scheme** (§1–§6). It is the contract that the prototype
  (T-030) and the public site (T-050, T-052) build their routes on. It is
  **stable**: any change after the first publication of this file is listed
  in §16 (Changelog) with the reason.
- **Part B, the share / export / reuse UX** (§7–§15): previews, share
  control, the "use in an article" panel, the journalist page, draft copy,
  and what the web stack must provide.

Nothing here goes public before launch (ADR-0013 point 7). The build of
these features is T-055…T-057. All examples use either the real MVP
election IDs or the **fictitious** IDs of the DATA_MODEL and the T-031
mock-ups (`exemplar`, `alfa`, `beta-research`, `pa`, `ion-exemplu`). No
example figure in this document or in its mock-ups is a real result.

**Mock-ups** (open [mockups/index.html](mockups/index.html); fictitious data,
extra styles in [mockups/sharing.css](mockups/sharing.css), on top of
`tokens.css` and `components.css`):

| Mock-up | Shows | Spec |
|---|---|---|
| [share-control.html](mockups/share-control.html) | Placement, menu, phone sheet, "link copiat", fallback, copy failed, optional caption | §11 |
| [og-previews.html](mockups/og-previews.html) | 1200×630 previews: pollster card (+ "no grade yet"), election, single finding (+ "≈"), generic; each at actual size and in a 360 px phone feed | §7, §8 |
| [use-in-article.html](mockups/use-in-article.html) | The panel: export images (landscape, portrait), PNG/SVG/CSV, attribution, disabled embed | §10 |
| [journalists.html](mockups/journalists.html) | Wireframe of "Pentru jurnaliști" | §12 |

---

# Part A: URL scheme

## 1. Principles

1. **One page, one canonical URL.** Every shareable item has exactly one
   canonical URL. Other spellings either redirect to it or do not exist.
2. **Only stable IDs and documented keywords.** A URL is built from:
   fixed route keywords (§2), registry IDs (`pollster_id`, `election_id`,
   `entity_id`; DATA_MODEL §4, append-only and never reused), and the small
   closed vocabularies of §3 (`measure`, `scope`). Never from names, labels,
   array positions, database keys, or UI state.
3. **State lives in the path, not in the query string.** The site is
   generated as static files from `build/` (ADR-0013 Consequences). Social
   crawlers do not run JavaScript, and a static host serves the same HTML for
   every query string. So everything that changes *what* is shown, and
   therefore the preview, is a path segment. Query strings never change the
   content (§4.4).
4. **The URL shows the latest data.** A shared link always opens the current
   version of the item. The data date is printed on the page, on every
   preview, and in every export (§9). Frozen snapshots are not part of this
   scheme (open question 3, §15).

## 2. General rules

| Rule | Value |
|---|---|
| Origin | `https://{origin}`; the domain is not decided yet (PLAN Q1). Examples use `https://sondaje.example`. |
| Case | Lowercase only. Every ID is already a lowercase slug (`^[a-z0-9]+(-[a-z0-9]+)*$`). |
| Trailing slash | Every page URL ends with `/`. The static file is `<path>/index.html`. A URL without the slash redirects (301) to the one with it. |
| Route keywords | Romanian, ASCII, lowercase, words joined by hyphens ([ADR-0015](../decisions/0015-romanian-url-keywords.md)): `institute`, `alegeri`, `efecte-de-casa`, `comparatie`, `constatari`, `metodologie`, `surse`, `pentru-jurnalisti`, `date`, `incorporare` (the last two added by the 2026-11-30 amendment to ADR-0015; §15 question 8), and the vocabularies of §3. The routes are defined in one place in code (`src/sondaje/site/routes.py`); the internal measure and scope identifiers of the code and of `build/` stay English (`final`, `campaign`, `all`). Frozen before the public launch (T-050), because changing a keyword breaks shared links. |
| IDs | Used exactly as in the registries. No aliases, no names, no transliteration at URL time (IDs are already transliterated). |
| Fragments (`#…`) | Allowed for scrolling inside a page only (e.g. `#pres-2025-r1`, `#m-2-5`). A fragment never changes what the preview shows, and crawlers ignore it. |
| Unknown ID or invalid path | 404 page with links to the indexes. Never a "closest match" redirect. |
| An item that is no longer published | The URL keeps answering with a short notice and a link to the public changelog (`/pentru-jurnalisti/#modificari`, T-057). The URL and the IDs are never reused. |

## 3. Closed vocabularies

### 3.1 `measure`: which house effect

| Keyword | Meaning | Methodology |
|---|---|---|
| `finale` | Final polls only: the house's last poll published before election day and inside the 28-day accuracy window, compared with the other houses' final polls relative to the result (identifier `final` in code and `build/`) | M-1.3, M-1.7, M-2.5 |
| `campanie` | All eligible polls of the 120-day campaign, compared with the market average without that house (identifier `campaign`) | M-3.1, M-3.2 |

### 3.2 `scope`: which election(s)

| Value | Meaning |
|---|---|
| an `election_id` | One election, e.g. `pres-2025-r1`. Each round is its own election (M-1.5). |
| `toate` | Pooled across every election the house covers (the heatmap value; identifier `all` in code and `build/`). It cannot collide with an `election_id`, which always starts with a type prefix (`parl`, `pres`, `ep`, `local`). |

## 4. Routes

### 4.1 Route table

✓ = has a share control and a page-specific preview (Part B). Other pages
get the generic preview (§8.6) and no share control.

| Page | Pattern | Example | Share |
|---|---|---|---|
| Home | `/` | `/` | – |
| Pollster index (per-election overview; since T-045 also the provisional grades across elections, internal, `#nota`) | `/institute/` | `/institute/` | – |
| **Pollster card** | `/institute/{pollster_id}/` | `/institute/exemplar/` | ✓ |
| Election index | `/alegeri/` | `/alegeri/` | – |
| **Election page** (target plot, per-election accuracy) | `/alegeri/{election_id}/` | `/alegeri/pres-2025-r1/` | ✓ |
| Heatmap, default view | `/efecte-de-casa/` | redirects to `/efecte-de-casa/campanie/` (owner decision 2026-11-29, ADR-0015 point 4) | – |
| **House × party heatmap** | `/efecte-de-casa/{measure}/` | `/efecte-de-casa/campanie/` | ✓ |
| **House × party heatmap, one election** | `/efecte-de-casa/{measure}/{election_id}/` | `/efecte-de-casa/finale/parl-2024-cd/` | ✓ |
| Comparison picker | `/comparatie/` | `/comparatie/` | – |
| **Pollster comparison** | `/comparatie/{pollster_id}/{pollster_id}[/{pollster_id}[/{pollster_id}]]/` | `/comparatie/alfa/beta-research/` | ✓ |
| **Single finding** | `/constatari/{pollster_id}/{entity_id}/{scope}/{measure}/` | `/constatari/alfa/pa/pres-2025-r1/finale/` | ✓ |
| How we measure | `/metodologie/` (sections as `#m-2-5`, i.e. the M-ID in lowercase with `.` → `-`) | `/metodologie/#m-3-2` | – |
| Data downloads | `/date/` | `/date/` | – |
| For journalists ("Pentru jurnaliști") | `/pentru-jurnalisti/` | `/pentru-jurnalisti/` | – |
| Sources (archived documents; T-030 fix 9) | `/surse/` | `/surse/` | – |
| Embeds (**reserved**, later) | `/incorporare/{path of a shareable page}` | `/incorporare/constatari/alfa/pa/pres-2025-r1/finale/` | – |

Notes for T-030 and T-033:

- The **campaign timeline** (one house, one party, one election) is the page
  `/constatari/{pollster_id}/{entity_id}/{election_id}/campanie/`. Its pollster,
  party and election selectors navigate between such URLs.
- A **heatmap cell** links to `/constatari/{pollster_id}/{entity_id}/toate/{measure}/`
  (pooled) or, on the one-election heatmap, to
  `/constatari/{pollster_id}/{entity_id}/{election_id}/{measure}/`.
- The heatmap's segmented control ("Toată campania" / "Sondajele finale")
  switches between `/efecte-de-casa/campanie/…` and `/efecte-de-casa/finale/…`.
- The one-election heatmap is generated for every election: the prototype
  (T-030, T-033) offers an election switcher. Since T-045 the pooled page
  `/efecte-de-casa/finale/` shows the pooled value of M-4.4 (`m̄` against the
  official result, with its 90% interval, `P(sign)` and `b` as context; since
  T-052 its cells link to the pooled single findings
  `/constatari/{pollster_id}/{lean_id}/toate/finale/`, one per row of
  `build/bayes/bias.csv`). `/efecte-de-casa/campanie/`
  has **no** pooled value, because the M-4.4 model uses the final poll of each
  (house, election), not the campaign: the page says so, points to the
  per-election M-3.5 verdicts and shows the heatmap of each election one below
  the other, without combining them. Both routes stay (the default
  `/efecte-de-casa/` redirects to the campaign one, ADR-0015 point 4).
- `entity_id` is the ID that the metrics in `build/` are reported on, i.e.
  the ballot contestant after the M-1.5 mapping (`entity_map.csv`). The
  common "others" bucket of M-2.8 (`_others` in `build/`, not a registry ID
  and not a slug) has the path segment `altii` (T-052); no entity may use
  that ID.

### 4.2 Which pages exist

A page exists if and only if `build/` contains the item it shows:

| Page | Generated when |
|---|---|
| Pollster card | The pollster has at least one eligible poll in an MVP election. |
| Election page | The election has official results in `data/`. |
| Heatmap | Always, for both measures. The one-election variant: for each election (the prototype offers an election switcher). |
| Comparison | For every canonical selection (§5) of 2–4 pollsters that each have a pollster card. |
| Single finding | `build/` has a row for (pollster, entity, scope, measure). A row may carry an insufficient-data state (e.g. "fără sondaj final"); the page then shows that state with no number, and its preview says so. Pooled (`toate`) rows exist only where the metrics produce them. |

Everything else is a 404.

### 4.3 Per-page assets

Each shareable page directory also holds its generated assets, with fixed
file names (IDs are slugs and never contain a `.`, so they cannot collide):

| File | Content | Where it is used |
|---|---|---|
| `og.png` | Preview image, 1200×630 (§8) | `og:image`, `twitter:image` |
| `chart.png` | Export image for articles, landscape 1200×800 at 2× density (§10) | "Use in an article" panel |
| `chart-portrait.png` | Export image, portrait 1080×1350 at 2× (phone-first articles, social posts) | Same |
| `chart.svg` | The same export as SVG, where the chart renders cleanly as SVG | Same |
| `data.csv` | The numbers behind the page, with the caveat columns of §10.3 | Same, and `/date/` |

Example: `/constatari/alfa/pa/pres-2025-r1/finale/og.png`.

### 4.4 Query parameters

There are **no query parameters that change content**. The only documented
parameter is:

| Parameter | Where | Meaning |
|---|---|---|
| `v={data_version}` | On asset URLs (`og.png?v=…`) | Cache key only. Static hosts ignore it; social platforms treat a new value as a new image, so previews refresh after a data update. The file is the same with or without it. |

Share buttons add no tracking parameters. If T-050 decides to measure
shares (PLAN Q6), any parameter it adds must be documented here, must not
change content, and must not appear in `<link rel="canonical">`.

## 5. Comparison: how the selection is encoded

`/comparatie/{pollster_id}/{pollster_id}[/{pollster_id}[/{pollster_id}]]/`

| Rule | Value |
|---|---|
| Encoding | One `pollster_id` per path segment. No separators inside a segment (`+`, `,`, `vs`): `+` is decoded as a space by some static hosts and CDNs, commas break some linkifiers, and "vs" reads as a contest. |
| Count | **2 to 4** pollsters. 1 is the pollster card; more than 4 does not fit a phone screen or a preview image. |
| Canonical order | IDs sorted in **ascending ASCII order** (the byte order of the slug). Example: `/comparatie/alfa/beta-research/delta-opinion/`. The order on screen follows the URL, so the same selection always looks the same. |
| Duplicates | Not allowed. |
| Eligibility | Every ID must have a pollster card (§4.2). |
| Settings | None in the URL. The comparison page shows every election the selected houses cover and both measures, stacked. A fragment may scroll to one election (`#pres-2025-r1`). |
| Non-canonical input | (Typed or edited URLs: wrong order, duplicates, upper case.) Only canonical URLs are generated, so these reach the 404 page. The 404 page runs a small script: if the path starts with `/comparatie/`, it lower-cases, de-duplicates and sorts the IDs, and if the result is a valid 2–4 selection it redirects there. Otherwise it shows the 404 message. Crawlers only ever see canonical URLs, because those are the only ones the site links to. |
| Picker | The comparison picker (`/comparatie/` and the "Compară cu…" action on a pollster card) always produces the canonical URL. Since T-052 the picker is a static list of every canonical selection, and the card links each canonical pair ("Comparați cu"); neither needs a script. |

**Volume.** With *n* eligible pollsters there are C(n,2)+C(n,3)+C(n,4)
comparison pages: 11 for the MVP (n = 4), 1,925 for all 15 registered houses.
All are generated as static pages with their own preview. If a later phase
makes this too large (say more than 5,000), T-050 may generate previews only
for pairs and give 3–4-house comparisons the generic preview (§8.6); the URL
pattern does not change.

## 6. Reference: building a URL

```text
pollster_card(p)              = /institute/{p}/
election_page(e)              = /alegeri/{e}/
heatmap(measure)              = /efecte-de-casa/{measure}/
heatmap(measure, e)           = /efecte-de-casa/{measure}/{e}/
compare(p1, …, pk)            = /comparatie/{join("/", sort_ascii(unique(p1…pk)))}/  with 2 ≤ k ≤ 4
finding(p, entity, scope, m)  = /constatari/{p}/{entity}/{scope}/{m}/               scope ∈ election_id ∪ {toate}
methodology(m_id)             = /metodologie/#{lower(m_id).replace(".", "-")}       e.g. M-2.5 → #m-2-5
asset(page, file, version)    = {page}{file}?v={version}                             file ∈ og.png, chart.png, chart-portrait.png, chart.svg, data.csv
absolute(path)                = https://{origin}{path}
```

`measure` ∈ {`finale`, `campanie`} (identifiers `final`, `campaign` in code);
the default heatmap is `campanie`. `{p}`, `{e}`, `{entity}` are registry IDs.
T-030 and T-055 should implement this in one place (one function per row)
and test it: canonical order, the 2–4 limit, rejection of unknown IDs and of
anything that is not a slug. The prototype does this in
`src/sondaje/site/routes.py` (tested in `tests/test_site.py`, including that
no generated link contains a T-032 English keyword).

---

# Part B: share, export and reuse UX

## 7. What travels with every preview and export (ADR-0013 point 2)

Every preview image, export image, CSV and (later) embed carries five
**caveat elements** next to the number. A format that cannot carry them is
not offered.

| # | Element | Example (RO copy, T-051: `[caveat_band]`, §13.2) |
|---|---|---|
| C1 | **Uncertainty** next to the number: the 90% interval, or "≈" and "nu se poate deosebi de zero" when the interval includes zero (M-4) | "interval de 90%: +1,2 … +4,8 p.p." |
| C2 | **Certainty / provisional label**: the certainty level in words, "preliminar" for results in the MVP (ADR-0007), and for grades "Notă provizorie C" or "Fără notă deocamdată" (ADR-0010) | "Rezultat preliminar · certitudine scăzută (2 alegeri)" |
| C3 | **Baseline** in one line: what the number is measured against; the official result first (ADR-0016), the other houses only as labelled context | "Față de rezultatul oficial (AEP/BEC, în țară)" |
| C4 | **Data date** | "Date la 29 nov. 2026" |
| C5 | **Link back** to the full view, and to the methodology section | "sondaje.example/constatari/alfa/pa/…" (printed), plus a "Metodologie: M-2.5" mark |

Rules:

- C1–C5 sit in a fixed **caveat band** at the bottom of every image. They
  are never optional and never smaller than the minimum sizes of §8.2.
- C2 also follows ADR-0010: a pollster card preview opens with the balanced
  summary, never with one party's name; no grade is shown below 3 elections
  with a final poll; MVP grades say "provizorie".
- Absence is neutral: "fără sondaj final în ultimele 28 de zile" means
  nothing to measure, never "inexact" (ADR-0012, M-1.3).
- Polls with `verified = false` or published after the vote (M-1.7) keep
  their notices on the full page; a preview or export that shows such a poll
  individually carries the same notice.

## 8. Open Graph previews (1200×630)

Mock-up: [mockups/og-previews.html](mockups/og-previews.html).

### 8.1 Layout

```
┌───────────────────────────────────────────────────────────────┐
│ BRAND · item type                         [state label: C2]   │  top bar
│                                                               │
│ Serif headline: the finding in one sentence (≤ 2 lines)       │
│                                                               │
│  BIG NUMBER   ├──────●──────┤  interval drawn (C1)            │  one visual
│                                                               │
├───────────────────────────────────────────────────────────────┤
│ Baseline (C3)                                    Date la … (C4)│  caveat band
│ sondaje.example/…  (C5)                Metodologie: M-2.5 (C5) │
└───────────────────────────────────────────────────────────────┘
```

### 8.2 Legibility at phone width

A preview is shown about 360–400 CSS px wide in a phone feed, i.e. at 0.30
to 0.33 of its size. Minimum sizes on the 1200×630 canvas (the mock-ups use
the values in brackets):

| Text | Minimum on canvas | Seen at 360 px (× 0.3) |
|---|---|---|
| Big number | 120 px [132] | ≈ 36 px |
| Headline (serif) | 48 px [52] | ≈ 14 px |
| State label, interval (C1, C2) | 36 px [36, 38] | ≈ 11 px |
| Caveat band (C3, C4, C5) | 34 px [34] | ≈ 10 px |

At most two lines of headline and four lines of caveats; no table, no axis
ticks, no legend. Contrast as in visual-language §2 (≥ 4.5:1 for text). The
interval is drawn, not only written. The mock-up shows each preview at full
size and in a 360 px phone feed.

### 8.3 Content per shareable item

*As built by T-055* (`src/sondaje/site/previews.py`, copy in the `[preview]` and
`[caption]` keys of §13). This is the **preview contract**: for each page, the
metric the preview leads with, its reference (C3), the result scope and the
uncertainty shown (C1). Leads follow
[ADR-0016](../decisions/0016-official-result-as-primary-reference.md): the
official result first; the other houses only on the pages that are about them,
always labelled "context". A preview shows only values that its page shows.

| Page | Lead metric | Reference (C3) | Scope | Uncertainty (C1) | Visual |
|---|---|---|---|---|---|
| Pollster card | M-3.5 verdicts counted ("{k} din {n} partide: constant peste sau sub rezultat"); the M-5.2 grade (Decision 1) | official result | the scopes of the house's polls (`în țară`, `total`, or `în țară sau total`) | every verdict rests on its 90% interval ("Fiecare verdict are intervalul său de 90%"); the grade line always has "provizorie" and the certainty | grade badge (or a hatched "–"), the grade line, the verdict count, the elections with a final poll |
| Election page | M-2.8 mean error of each house's final poll (common set) | official result | the final polls' scopes | none: "Eroarea medie pe partid (p.p.), fără interval încă" | one row per house in name order (no ranking), one shape per house on a 0–5 p.p. axis that starts at the result |
| Heatmap, campaign (one election, or all elections) | M-3.2 campaign house effect: how many cells are clear | the other houses at the same dates (context) | – | 90% interval: "≈ nu se poate deosebi de zero · interval de 90%" | "{k} din {n}"; a grid of at most 4 × 6 cells, coloured only where the interval excludes zero, "≈" elsewhere; the all-elections page lists the count per election (no pooled value, §4.1) |
| Heatmap, final polls, one election | M-2.5 final-poll house effect | the other houses' final polls (context) | – | none: "Fără interval de încredere încă: celule necolorate" | a grid of uncoloured cells |
| Heatmap, final polls, all elections | M-4.4 pooled `m̄`: how many pairs are clear | official result, mean over elections | pooled | 90% credible interval | "{k} din {n}" and the grid, coloured only where the interval excludes zero |
| Comparison | M-2.8 mean error of each house's final poll, election by election | official result | the final polls' scopes | none: "Eroarea medie pe alegere (p.p.), fără interval încă" | one row per house: its elections as shapes joined by their range, and the range in numbers |
| Single finding, campaign | M-3.5 verdict, `mean_w` (shown on the page since T-055, "Față de rezultatul oficial") | official result | the polls' scopes | 90% interval of `mean_w`; the campaign house effect (M-3.2) only in `og:description`, as context | diverging bar and whisker around the result |
| Single finding, final poll | M-2.1 signed error of the final poll for the party | official result | the poll's scope | none: "fără interval de încredere încă"; the final-poll house effect (M-2.5) only in `og:description`, as context, with its sensitivity range named "în analiza de sensibilitate" after "fără interval de încredere încă" | hatched bar, no whisker |
| Single finding, all elections | M-4.4 `m̄` | official result, mean over elections | pooled | 90% credible interval; P(direction) in `og:description` | diverging bar and whisker |
| Any other page | none (§8.6) | – | – | – | generic preview |

The T-032 single-finding headline "[Institut] a arătat [partidul] cu [X]
p.p. [peste / sub] media celorlalte institute" is **not used**: it would be
false for a pooled `m̄`, which is a deviation from the result. A test checks
that no pooled preview uses the peer baseline, and that no metric without an
interval shows a sensitivity range as an interval.

**Headlines** are chosen from candidates, longest first; the first that fits
two lines at 52 or 48 px is drawn. When no candidate fits two lines, the
first that fits three lines at 48 px is drawn and the visual below it gets
compact (then 44 and 40 px, below the §8.2 minimum, as a last resort that no
headline reaches on the current data). A headline is never truncated and
never fails the build: the hedge ("Cu puține sondaje… pare să"), the house,
the party and the election name, including "(anulat)", always stay (ADR-0019
D5; fix after T-070, which brought in the longer names). Only the printed URL (C5) is shortened, to
its start plus "…/", when the path is longer than the band; `og:url` and the
image's alt text carry the full address.

**An annulled round** (ADR-0020): its name carries "(anulat)" everywhere; the
C3 line of a preview about that round alone is "Față de numărătoarea
oficială a voturilor (tur anulat)", and its `og:description` ends with the
caveat-band notice `caveat_band.annulled` (a pooled finding that includes it:
`pooled_finding.annulled`, as on its page).

### 8.4 States

| State | Preview |
|---|---|
| Clear deviation | Solid bar, signed number, interval |
| Interval includes zero | Hollow bar, "≈" before the number (muted), the interval |
| Low certainty (few polls; one election) | Dashed state label and a dashed outline on the visual, the state in words ("Rezultat preliminar · puține sondaje", "… · o singură alegere"), hedged headline ("pare să…") |
| No interval yet (final-poll error) | Hatched bar, no whisker, "fără interval de încredere încă" |
| Insufficient data | Hatched area, **no number**, the reason in words ("date insuficiente: doar 1 sondaj, minimum 3"; for "Alții": "fără verdict: „Alții” înseamnă altceva la fiecare institut") |
| No grade (< 3 elections) | Dashed, hatched "–" badge, "Fără notă deocamdată (1 alegere)" |
| Grade previews withheld (`sondaje site --withhold-grade-previews`, for T-054) | No badge, no grade in the image or the description; the card preview keeps its other lines |

*As built (T-055 Decision 3).* The state label (C2) is "Rezultat preliminar"
for a finding and "Rezultate preliminare" for the other items; the grade's
own label sits in the card's visual. When a long state label needs the room,
the item type after the brand is left out (C2 first).

### 8.5 Metadata per page

Every shareable page has, in the static HTML `<head>` (no JavaScript):

```html
<title>{title} · {brand}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="https://{origin}{path}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{brand}">
<meta property="og:locale" content="ro_RO">
<meta property="og:url" content="https://{origin}{path}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:image" content="https://{origin}{path}og.png?v={data_version}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{alt: the headline, the number with its interval, C2, C3, C4}">
<meta property="article:modified_time" content="{data_date}">
<meta name="twitter:card" content="summary_large_image">
```

`{description}` always contains C1 and C2 in words, because some apps show
the text without the image. The copy is in §13.3 (`[preview]` keys).

*As built (T-055):* the tags are written by `base.html.j2` in public mode
only; a pre-launch page has none of them (ADR-0019 D4). `og:type` is
`website` on the pages without a page-specific preview; the 404 page, which
has no canonical URL, has no `og:url`. `{data_version}` is the build's
`data_version` (§9). `sondaje site-check --mode public` checks every tag, that
`og:url` equals the canonical URL, and that `og:image` resolves to an image of
1200 × 630 px of at most 300 KB.

### 8.6 Generic preview

Pages without a page-specific preview (home, indexes, methodology, data,
journalists, 404) use one generic image: the brand, the one-line purpose
("Cât de aproape de rezultat au fost sondajele?"), "Rezultate preliminare ·
3 alegeri analizate", the data date and the domain. It carries no finding.
*As built:* it is the home page's `/og.png`; a notice page of a retired route
(§2) also uses it, and has no share control.

### 8.7 Images: renderer, size and build time (T-055)

- SVG written in Python and rasterised with resvg through `resvg-py` 0.5.0,
  with the committed Inter 4.1 and Source Serif 4 files only (ADR-0019 D5,
  D6; `src/sondaje/site/fonts/`, with their OFL licences). The renderer is
  `src/sondaje/site/og.py`; T-056 builds its export images on it.
- Every image is byte-identical between builds and platforms; a test pins
  the hash of a fixture image, and another re-renders five real previews and
  compares them with the build's files.
- On the MVP data (2026-12-07): 179 images (178 shareable pages and the
  generic one), 60 to 95 KB each, 14 MB in all; with T-070's backfill (5
  elections, the annulled round included): 319 images, 61 to 95 KB, 26 MB.
  The first build renders them
  in a process pool in about 4 s; later builds take them from a
  content-addressed cache (`build/og-cache/`, keyed by the SVG, the resvg
  version and the font files), so an unchanged image costs nothing
  (Decision 2). Pre-launch builds write the same images, not linked, for
  T-054 to review.

## 9. Data date and version

- **Data date** (`data_date`): the date of the data snapshot the build used
  (the date of the last commit that changed `data/`). Shown as "Date la
  29.11.2026" on pages, previews and exports.
- **Data version** (`data_version`): `{data_date}.{short commit hash}`, e.g.
  `2026-11-29.32b1d0e`. Used as the asset cache key (§4.4), in CSV rows,
  and in the attribution string, so a reader can tell which build a figure
  comes from.

## 10. "Use in an article" panel

Mock-up: [mockups/use-in-article.html](mockups/use-in-article.html).

Opened from the share control ("Folosește în articol"). One panel per
shareable item, in this order:

1. **Preview** of the export image, exactly as downloaded, with its caveat
   band (§7).
2. **Download image**: PNG landscape (1200×800 @2×), PNG portrait
   (1080×1350 @2×), SVG. Each file is pre-generated in `build/` (§4.3), so
   the download is a plain link, with no client-side rendering.
3. **Download data (CSV)**: the rows behind the image (§10.3).
4. **Attribution**: a ready-to-paste string with a copy button (§10.2).
5. **Interactive embed: disabled**, labelled "Embed interactiv (în curând)"
   with one line on why (ADR-0013 point 6). It becomes active with T-056.
6. Link to the reuse terms (T-057) and to "Pentru jurnaliști".

States: files are static, so there is no loading state for downloads. The
copy buttons have "copiat" and "nu s-a putut copia: selectați textul"
states, like the share control (§11).

### 10.1 Export image

Same caveat band as the preview, plus the **attribution line** and the
license ("CC BY 4.0", ADR-0014). The chart is the page's main visual with
its axis words ("← subestimează" / "supraestimează →"). Minimum text on a
1200-px-wide export: 28 px (≈ 9–10 px when an article shows it at phone
width). The portrait variant enlarges everything for phones.

### 10.2 Attribution string (`reuse.attribution_text`, T-051; T-057 may extend it)

```text
Sursa: {brand}, „{title}”, date la {data_date}, {absolute URL}. Licență CC BY 4.0.
```

Example (fictitious): `Sursa: Sondaje la Control, „Institutul Alfa și
Partidul A, sondajele finale”, date la 29 nov. 2026,
https://sondaje.example/constatari/alfa/pa/parl-2024-cd/finale/. Licență CC BY 4.0.`

### 10.3 CSV export

Plain CSV (UTF-8, comma, header row, no comment lines), one row per value,
so every row carries its own caveats:

| Column | Example | Element |
|---|---|---|
| `pollster_id`, `entity_id`, `scope` (an `election_id` or `all`), `measure` | `alfa`, `pa`, `parl-2024-cd`, `final` | identity |
| `value_pp` | `3.1` | the number |
| `ci90_low_pp`, `ci90_high_pp` | `1.2`, `4.8` | C1 |
| `distinguishable_from_zero` | `true` | C1 |
| `certainty` | `low` / `medium` / `high` | C2 |
| `status` | `provisional` | C2 |
| `baseline` | `other houses' final polls, relative to the official domestic result` | C3 |
| `n_elections`, `n_polls` | `2`, `2` | C2 |
| `data_date`, `data_version` | `2026-11-29`, `2026-11-29.32b1d0e` | C4 |
| `url`, `methodology_url` | absolute URLs | C5 |
| `license`, `attribution` | `CC BY 4.0`, the §10.2 string | ADR-0014 |

Numbers in the CSV use a decimal point (machine-readable); the Romanian
decimal comma is only for display. Column names are English (identifiers).
The `/date/` page links the full tables and a column dictionary.

## 11. Share control

Mock-up: [mockups/share-control.html](mockups/share-control.html).

- **Placement:** one "Distribuie" button in the header of each shareable
  item (card head, page head, the heatmap's side panel for a cell, which
  shares the cell's finding URL). Never on every minor element.
- **Actions** (ADR-0013 point 6), as plain links, no third-party SDKs:

| Action | How |
|---|---|
| Device share menu | `navigator.share({title, text, url})` when available (most phones). Shown first. |
| Facebook | `https://www.facebook.com/sharer/sharer.php?u={url}` |
| WhatsApp | `https://wa.me/?text={caption + " " + url}` |
| X | `https://x.com/intent/post?text={caption}&url={url}` |
| Copy link | Clipboard API; the URL is the canonical URL (§4.4) |
| Use in an article | Opens the panel of §10 |

- **States:** default; menu open; "Link copiat" confirmation (inline, 3 s,
  announced with `aria-live="polite"`); **fallback** when neither the share
  API nor the clipboard is available: the URL in a read-only, pre-selected
  text field with "Copiați linkul de mai sus"; native share cancelled →
  nothing happens (no error).
- **Optional caption.** Facebook takes no prefilled text. For WhatsApp and
  X, the caption is a neutral text (§13.4, `[caption]` keys), visible and editable in the
  app before posting (ADR-0013 point 3). The caption always contains the
  interval or the "≈" wording, so the number never travels without C1.
- Keyboard: the menu is a `button` + list of links/buttons, `Esc` closes,
  focus returns to the button. Touch targets ≥ 44 px.
- **Grades are not shared (T-045).** While publishing grades by name is
  undecided (PLAN Q4, right of reply T-053), grades are internal and
  provisional (ADR-0007, ADR-0010, owner decision OI-2): no share control,
  preview or export carries a grade. The grade blocks of the prototype are
  marked `data-share="off"`; when the share control is built (T-050), it must
  not attach to them, and the pollster-card preview (§8.3) leaves out the
  grade badge until the owner decides Q4.
  *Superseded by Q4 (2026-12-02) and T-055 Decision 1:* in public mode, the
  pollster-card preview shows the grade, always as "Notă provizorie X" with its
  certainty in the same line ("Fără notă deocamdată (n)" without a grade).
  T-054 may withhold it at launch with `sondaje site --withhold-grade-previews`.
  The share control still never attaches to a grade block: it is one control
  per page and shares the page.

### 11.1 As built (T-055)

- **One control per shareable page** (the ✓ rows of §4.1), at the top of the
  page's content, right-aligned (`src/sondaje/site/templates/_share.html.j2`,
  marked `data-share-control`). It is a `<details>` menu: it opens and closes
  without a script, by mouse, touch or keyboard, and its links work without
  one. The heatmap cells link to their findings, which have their own
  control, so the heatmap's side panel has none.
- **No third-party request on page load.** Facebook, WhatsApp and X are
  plain links that the reader follows (no SDK); the only script is the
  first-party `/assets/share.js` (about 50 lines): it shows the device share
  menu when `navigator.share` exists, the copy button when the Clipboard API
  is available (and then hides the fallback field), announces "Link copiat"
  in an `aria-live` region for 3 s, shows the fallback and "Nu s-a putut
  copia automat…" when copying fails, and closes the menu with `Esc`. A
  cancelled native share does nothing. The content security policy of
  `_headers` (`default-src 'self'`) blocks any other request.
- **Captions** (WhatsApp, X) are the `[caption]` keys, filled in with the
  page's own values; each carries the interval, "≈" or the "no interval"
  wording. Share links add no parameter (§4.4, Q6).
- **"Folosește în articol"** is not built yet: it opens the panel of §10,
  which is T-056.
- **Public mode only.** A pre-launch page has no control and does not load
  the script; `site-check` reports either as an error.

## 12. "Pentru jurnaliști" page

Wireframe: [mockups/journalists.html](mockups/journalists.html).
Route: `/pentru-jurnalisti/`, linked from the footer of every page (and, once
T-056 builds it, from every "Use in an article" panel). *Built by T-057
(2026-12-07);* the copy is the `[journalists]` and `[changelog]` sections of
`src/sondaje/site/locale/ro.toml`, the template `journalists.html.j2`.

Sections, in order (anchor in brackets):

1. **What you can use, in one sentence** (page head): graphics and data are
   free to reuse with attribution, including commercially (CC BY 4.0,
   ADR-0014); pollsters' reports and AEP/BEC documents are not relicensed.
   In pre-launch mode a callout under the head says the page describes the
   rules that apply from the launch and that preview figures are not to be
   quoted.
2. **About** (`#despre`): one paragraph, links to the methodology, the
   sources and the repository.
3. **How to cite** (`#citare`): the quick start in three steps (open the
   item, copy the footer's attribution, keep the interval, data date and
   link next to the number; "Folosește în articol" is announced as coming,
   T-056 updates the steps when it exists); the attribution string of §10.2
   as a model with slots and as an example for `/efecte-de-casa/finale/`; a
   short form for radio, TV and short texts (`journalists.cite_short`:
   brand, host, data date); **stable links** (§1 point 4: the URL shows the
   latest data, so cite the data date) and the **data version**, with a link
   to the commit of the current build.
4. **Reuse terms** (`#licenta`): what CC BY 4.0 covers and allows; its
   conditions in four lines (credit and link, licence and link, say what you
   changed, no implied endorsement), with no condition added; the request to
   keep the caveats, marked as a request and not a term; what is not
   covered (pollsters' reports and archived copies, AEP/BEC documents, the
   pollsters' replies quoted on their cards, the document titles of the
   sources page); MIT for the code; links to `LICENSE-DATA`, the Romanian
   CC deed and `LICENSE`. The summary says the licence text prevails.
5. **What the numbers mean and do not mean** (`#cifre`): the five caveats of
   §7 in plain words, then the "Ce nu spunem" and "Rezultate preliminare"
   callouts (ADR-0003, ADR-0007).
6. **Example graphics** (`#exemple`): three pages that show every analysed
   house, none singled out: the most recent election, the pooled final-poll
   page and the campaign heatmap. The owner may change the choice at launch.
7. **Data and method** (`#date`): the CSV files and the column dictionary in
   the repository, the methodology and the sources; `/date/` is announced as
   coming (T-056 links it).
8. **Corrections and right of reply** (`#corecturi`): how to report an error
   (a GitHub issue; public, needs an account, no personal data); the
   commitments (an answer within 7 days, a confirmed error corrected and
   listed within 14 days of the confirmation, a material change for a house
   waits for its right-of-reply period first, nothing deleted without a
   trace); what gets a changelog entry; the right of reply in one paragraph,
   the cards with a published reply and the procedure.
9. **The changelog** (`#modificari`, ADR-0019 D9): the entries of
   `data/changelog/changelog.csv` (DATA_MODEL.md §12), newest first, each
   with its date, type, summary, pages and the first `data_version` that
   carries it (linked to its commit); a pending entry shows "în pregătire"
   on the preview and the build's own version in a public build. Each entry
   has the anchor `#modificari-<change_id>`. The retired-route notice
   (§2) links here.
10. **Contact** (`#contact`): the repository's GitHub issues (owner decision
    on PR #64; no email address on the site), the pollsters' route (the reply
    to their notice), and the disabled "Grafic interactiv (în curând)".

## 13. Copy (Romanian; reviewed by T-051)

The copy of this part is in `src/sondaje/site/locale/ro.toml`, reviewed
against [copy-guidelines.md](copy-guidelines.md). This section lists the
keys and what each is for; the Romanian text is in the locale file only,
so that it has one source and the excluded-words scan covers it. The T-032
drafts that stood here predated
[ADR-0016](../decisions/0016-official-result-as-primary-reference.md): the
single-finding and card copy led with "media celorlalte institute". They are
replaced by result-first wording; the comparison with the other houses is
labelled "context".

### 13.1 UI labels (`[share]`, `[reuse]`)

| Key | Purpose |
|---|---|
| `share.button`, `share.native`, `share.facebook`, `share.whatsapp`, `share.x` | The share control (§11) |
| `share.copy`, `share.copied`, `share.fallback`, `share.copy_failed` | Copy link and its states |
| `share.use_in_article`, `reuse.title` | Opens the panel of §10 |
| `reuse.png`, `reuse.png_portrait`, `reuse.svg`, `reuse.csv` | Downloads |
| `reuse.attribution`, `reuse.copy_attribution`, `reuse.copied`, `reuse.attribution_text` | How to cite (§10.2): `Sursa: {brand}, „{title}”, date la {date}, {url}. Licență CC BY 4.0.` |
| `reuse.embed_later`, `reuse.embed_later_why` | The disabled embed ("Grafic interactiv (în curând)") |
| `reuse.license` | CC BY 4.0 in one sentence (T-057 writes the full terms) |

### 13.2 The caveat band (`[caveat_band]`, §7 C1 to C5)

| Element | Keys |
|---|---|
| C1 uncertainty | `interval` ("interval de 90%: {low} … {high} p.p."), `ns` ("nu se poate deosebi de zero"), `no_interval` ("fără interval de încredere încă"), `sensitivity` (a range labelled as "not a confidence interval") |
| C2 status | `preliminary` ("Rezultat preliminar"), `certainty`, `grade` ("Notă provizorie {grade}"), `no_grade` ("Fără notă deocamdată ({n})") |
| C3 baseline | `baseline_result` (the official result, AEP/BEC, in-country or total), `baseline_result_all` (pooled over elections), `baseline_peers_final`, `baseline_peers_campaign` (both labelled "context") |
| C4 data date | `data_date` ("Date la {date}", the `Locale.date` format) |
| C5 method | `method` ("Metodologie: {m_id}") |
| Other | `not_cause`, `no_final_poll`, `annulled` (ADR-0020) |

### 13.3 Preview titles and descriptions (`[preview]`)

Titles and descriptions per shareable item (`generic_*`, `pollster_*`,
`election_*`, `heatmap_*`, `pooled_*`, `compare_*`). The pollster-card
description names no party and gives the grade only with "provizorie" and
the certainty (ADR-0010; T-055 Decision 1).

**One wording per metric** (for T-055's preview contract): each states the
finding, its reference, then its uncertainty or the "no interval" state.

| Metric | Key | Reference | Uncertainty |
|---|---|---|---|
| Campaign verdict (M-3.5) | `metric_verdict`, `metric_verdict_close` | official result | 90% interval of `mean_w` |
| Final-poll mean error (M-2.2) | `metric_final_error` | official result | none yet: "fără interval de încredere încă" |
| Pooled deviation `m̄` (M-4.4) | `metric_pooled`, `metric_pooled_ns` | official result, mean over elections | 90% credible interval and P(direction) |
| Common miss (M-3.5) | `metric_common_miss` | official result | 90% interval |
| Final-poll house effect (M-2.5) | `metric_peers_final` | the other houses (context) | none yet; the sensitivity range, never called an interval |
| Campaign house effect (M-3.2) | `metric_peers_campaign`, `metric_peers_campaign_ns` | the other houses (context) | 90% interval |

### 13.4 Optional prefilled captions (`[caption]`)

`caption.pollster`, `caption.election`, `caption.heatmap`, `caption.pooled`,
`caption.compare`, `caption.finding`, `caption.finding_ns`. A caption never
contains a ranking word, a motive or a ranking position, never names a party
in the first line of a pollster-card caption (ADR-0010), and always carries
the interval or the "≈" wording, so the number never travels without C1.

## 14. What T-050 needs from the web stack

1. **Static pages for every route of §4**, generated from `build/`, one
   `index.html` per path, so that every canonical URL returns full HTML with
   status 200 without JavaScript.
2. **Per-page `<head>` metadata** (§8.5) written into that static HTML,
   readable by crawlers that do not run JavaScript (Facebook, WhatsApp, X,
   LinkedIn, Slack, Telegram). *Built by T-055 (§8.5), public mode only.*
3. **Image generation from `build/` at build time**: `og.png` (1200×630),
   `chart.png`, `chart-portrait.png`, `chart.svg` for every shareable page
   (§4.3), from the same numbers as the page (ADR-0013 point 4). The
   renderer (e.g. SVG templates rasterised at build time, or a headless
   browser) is T-050's choice. It must embed or self-host fonts with full
   Romanian coverage (ș ț with comma below), produce deterministic output,
   and keep `og.png` small (target ≤ 300 KB; WhatsApp drops larger
   previews). *Settled by T-050 ([ADR-0019](../decisions/0019-public-web-stack.md)
   D5, D6):* SVG written in Python, rasterised with resvg (`resvg-py`) using
   only the committed Inter and Source Serif 4 fonts; byte-identical on
   Windows and Linux in the spike, `og.png` about 77 KB. Built by T-055 and
   T-056. *`og.png` built by T-055 (§8.7).*
4. **CSV generation** per shareable page (§10.3) and for `/date/`.
   *Settled by T-050 (ADR-0019 D1, D3):* the Python generator writes them
   from `build/`, with the `data_version` of D3 in every row. Built by T-056.
5. **Redirects:** no-trailing-slash → slash (301); `/efecte-de-casa/` →
   `/efecte-de-casa/campanie/`.
6. **A 404 page** with the comparison canonicalisation script (§5).
7. **Cache headers:** HTML short-lived; assets long-lived, keyed by
   `?v={data_version}` (§4.4).
8. **`sitemap.xml`** with every canonical URL, and `robots.txt`.
9. **Pre-launch mode** (ADR-0013 point 7): `noindex` on every page,
   no share controls, no `og:image`, until T-053 and T-054 are done. The
   prototype (T-030) is always in this mode. *Settled by T-050 (ADR-0019
   D4):* `sondaje site --mode prelaunch|public`, `prelaunch` by default; the
   pre-launch build goes to a Cloudflare Pages preview that only invited
   email addresses can open ([deploy.md](../deploy.md) step 6).
10. **Share actions** as plain links plus about 40 lines of script for the
    device share menu and the clipboard (§11). No third-party SDK, no
    third-party request when a page loads. *Built by T-055 (§11.1).*
11. **Checks in CI:** the URL builder tests (§6); every generated page has a
    canonical tag equal to its own URL and an existing `og.png` of the
    right size; no page links to a non-canonical comparison URL; an
    automated scan of generated text for the words excluded by ADR-0003 and
    visual-language §8. *Built by T-055:* `sondaje site-check` (run before
    every upload by the deploy workflow) checks the tags, the images, the
    comparison links and the `og:` text; `sondaje wording-scan` (source
    `previews`) scans `og:title`, `og:description`, the captions and the text
    drawn into every `og.png`; `pytest` runs both on the real build, and pins
    the renderer's output.
12. **Later (T-056):** `/incorporare/{path}` pages: the same chart, the caveat
    band, the attribution and a link back; responsive iframe snippet.

## 15. Open questions

1. **Route keywords in English or Romanian?** *Answered 2026-11-30
   ([ADR-0015](../decisions/0015-romanian-url-keywords.md)):* Romanian,
   ASCII only (`/institute/`, `/alegeri/`, `/efecte-de-casa/`,
   `/constatari/`, `/metodologie/`, `/surse/`, …; measures `finale` /
   `campanie`, pooled scope `toate`). The structure of §4 is unchanged;
   applied to the prototype in T-033.
2. **Default heatmap measure** (storyboard open question 4). *Answered
   2026-11-29 (owner; ADR-0015 point 4):* `campanie`, the only view with an
   interval so far. `/efecte-de-casa/` redirects to `/efecte-de-casa/campanie/`.
3. **Snapshots for citation.** Journalists may want a link that keeps
   showing the numbers they cited after a data update. Options: none (cite
   the data date, keep a public changelog), or versioned paths
   (`/v/{data_version}/…`). Not part of this scheme. *Answered by
   [ADR-0019](../decisions/0019-public-web-stack.md) D9 and built by T-057
   (2026-12-07):* no versioned paths. Every page carries `data_date` and
   `data_version`; the public changelog (`data/changelog/changelog.csv`,
   DATA_MODEL.md §12) lists each published change with the first
   `data_version` that carries it, on `/pentru-jurnalisti/#modificari`
   (a section, not a new route keyword: ADR-0015 froze the keywords); any
   `data_version` can be rebuilt from its commit in the public repository.
4. **Share measurement** (PLAN Q6): decided with T-050; §4.4 sets the
   constraints. *Answered 2026-12-02 (owner: host-level aggregate counts
   only; T-050 [ADR-0019](../decisions/0019-public-web-stack.md) D7):*
   Cloudflare zone counts read through its analytics API, once the domain's
   DNS is on Cloudflare: page views per route family, referrer hosts, and
   requests for `data.csv` and the images. No script, no cookie, and **no
   parameter on share links** (§4.4 is unchanged). Share clicks are not
   counted. T-058 implements it.
5. **Captions:** keep the optional prefilled captions, or share the link
   only? ADR-0013 point 3 allows them; T-054 reviews them.
6. **Cross-election summary on the pollster-card preview.** ADR-0010 asks
   the card to lead with overall accuracy against the other houses, while
   the T-025 owner decision allows no ranking across elections until T-043.
   The mock-up shows a mean error over the house's elections next to the
   other houses' mean, with the per-election range, and no rank. If T-030
   settles on per-election figures only, the preview headline follows it
   (e.g. "Eroare între 2,1 și 2,9 p.p. în 3 alegeri").
7. **Which error on the election preview:** the poll's own comparison set
   (M-2.2) or the election's common set (M-2.8). The common set is the fair
   comparison between houses; T-030 decides for the page and the preview
   follows. (T-033: the election page's accuracy chart uses the common set.)
8. **`/data/` and `/embed/` keywords.** *Answered 2026-11-30 (owner; amendment
   to [ADR-0015](../decisions/0015-romanian-url-keywords.md)):* Romanian for
   all routes: `/data/` → `/date/`, `/embed/` → `/incorporare/`. The identity
   columns of the CSV export (§10.3) keep the internal identifiers (`final`,
   `campaign`, `all`), as the `build/` tables do (ADR-0015 point 3).

## 16. Changelog

| Date | Change |
|---|---|
| 2026-11-29 | First version of the URL scheme (T-032). |
| 2026-11-29 | Part B only, URL scheme unchanged: the CSV identity column is `scope` (was `election_id` or `all`); §8.2 minimum sizes aligned with the mock-ups (caveat band 34 px); mock-up links added. |
| 2026-11-30 | T-033, per [ADR-0015](../decisions/0015-romanian-url-keywords.md): route keywords are Romanian ASCII (`institute`, `alegeri`, `efecte-de-casa`, `comparatie`, `constatari`, `metodologie`, `surse`, `pentru-jurnalisti`); `measure` ∈ {`finale`, `campanie`}; pooled scope `toate`. Default heatmap `campanie` (§4.1, §14 point 5). The one-election heatmap is generated (no longer reserved). Structure, IDs, slash rule and `?v=` unchanged. Questions 1 and 2 of §15 answered; question 8 added. The mock-up HTML files are not redone and still show the English examples. |
| 2026-11-30 | T-000, ADR-0015 amendment: `/data/` → `/date/`, `/embed/` → `/incorporare/`; question 8 of §15 answered. |
| 2026-12-02 | T-045: routes unchanged. `/efecte-de-casa/finale/` shows the pooled `m̄` of M-4.4; `/efecte-de-casa/campanie/` keeps no pooled value, with the reason (§4.1 notes). `/institute/` lists the provisional grades across elections. Grades are never shared (§11). |
| 2026-12-02 | T-050: Part B only, routes unchanged. §14 points 3, 4 and 9 and §15 question 4 marked as settled by the draft ADR on the public web stack. |
| 2026-12-02 | T-051: Part B only, routes unchanged. §13 drafts replaced by the reviewed copy in the locale file (`[share]`, `[reuse]`, `[caveat_band]`, `[preview]`, `[caption]`), result first (ADR-0016), with one wording per metric for T-055; §7 examples and §10.2 aligned (the 90% interval, "preliminar", the data date format, the brand "Sondaje la Control"). |
| 2026-12-07 | T-052: the public site generates every route of §4.1 that `build/` supports. The common "others" bucket of `build/` (`_others`, not a slug) has the path segment `altii` (§4.1 notes). The pooled single findings `/constatari/{p}/{lean}/toate/finale/` exist (one per `bias.csv` row) and the pooled cells link to them. The comparisons and the picker `/comparatie/` exist (§5; the picker is a static list of every canonical selection, no script). `/pentru-jurnalisti/` exists as a slot page (T-057 writes it). `/date/` (T-056) and `/incorporare/` stay reserved. A published URL that leaves `build/` keeps a notice page (§2, the route ledger of [site.md](site.md)). |
| 2026-12-07 | T-057: routes unchanged. §12 describes the built page `/pentru-jurnalisti/` (sections and anchors, reuse terms, corrections, contact); the public changelog is its section `#modificari` (no new keyword), and the notice of a retired URL links there (§2). §15 question 3 answered (ADR-0019 D9). |
| 2026-12-07 | T-055: Part B only, routes unchanged. §8.3 is the preview contract as built (result first, ADR-0016; peers only as labelled context; the T-032 peer headline is dropped); §8.4 adds the "no interval" and "withheld" states; §8.5 and §8.6 as built; §8.7 new (renderer, sizes, build time, cache); §11 grades on the card preview after Q4 (Decision 1) and §11.1 the control as built; §14 point 11 built. The `og.png` files exist in both modes; only public pages link them. |

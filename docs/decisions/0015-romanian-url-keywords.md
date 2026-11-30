# ADR-0015: Romanian URL keywords (ASCII), registry IDs unchanged

- **Status:** Accepted
- **Date:** 2026-11-30 (owner decision given in chat with the coordinator)
- **Related:** ADR-0002, ADR-0013, T-032, T-033, T-050, T-055; `docs/ux/sharing.md` §15 question 1

## Context
The T-032 URL scheme ([sharing.md](../ux/sharing.md) Part A) uses English
keywords (`/pollsters/`, `/house-effects/`, `/findings/`) and left the choice
between English and Romanian open (sharing.md §15, question 1). The prototype
(T-030) adopted the English scheme. The audience searches and reads in
Romanian ([ADR-0008](0008-product-positioning.md)), and shared links are
often read as plain text, in a chat or under an article, before they are
clicked. [ADR-0002](0002-language-policy.md) keeps Romanian for public-facing
copy; a path keyword that users see belongs to that copy.

## Decision
1. **Public URL path keywords are Romanian**, **ASCII only** (no diacritics),
   lowercase, words separated by hyphens.
2. **Registry IDs are unchanged** (`pollster_id`, `election_id`,
   `entity_id`), and so is the **structure** of the T-032 scheme (segments,
   order, trailing slash, canonical order of comparisons, the `?v=` query
   parameter, which stays the only query parameter).
3. Mapping (it replaces the English keywords of sharing.md Part A):

| Item | T-032 (English) | Romanian (this ADR) |
|---|---|---|
| Pollster card | `/pollsters/{pollster_id}/` | `/institute/{pollster_id}/` |
| Election page | `/elections/{election_id}/` | `/alegeri/{election_id}/` |
| Heatmap | `/house-effects/{final\|campaign}/[{election_id}/]` | `/efecte-de-casa/{finale\|campanie}/[{election_id}/]` |
| Comparison | `/compare/{p1}/{p2}[/{p3}[/{p4}]]/` | `/comparatie/{p1}/{p2}[/{p3}[/{p4}]]/` (same sorting and limits) |
| Single finding | `/findings/{pollster_id}/{entity_id}/{election_id\|all}/{final\|campaign}/` | `/constatari/{pollster_id}/{entity_id}/{election_id\|toate}/{finale\|campanie}/` |
| How we measure | `/methodology/` | `/metodologie/` |
| Sources | `/sources/` | `/surse/` |
| For journalists | `/journalists/` | `/pentru-jurnalisti/` |

   The index pages follow the same words (`/institute/`, `/alegeri/`,
   `/comparatie/`). Asset file names (`og.png`, `chart.png`, `chart.svg`,
   `data.csv`) are unchanged. The `measure` vocabulary becomes
   `finale` / `campanie` and the pooled scope `all` becomes `toate`; the
   internal measure and scope identifiers in code and in `build/` tables stay
   English.
4. **Related decision, recorded 2026-11-29** (owner): the **default heatmap
   view is `campanie`**, because it is the only view that has an interval so
   far. `/efecte-de-casa/` redirects to `/efecte-de-casa/campanie/` (sharing.md
   §15, question 2 is answered).

## Consequences
- **T-033** applies the mapping to the prototype (`src/sondaje/site/routes.py`
  and its tests) and rewrites sharing.md Part A to match, including the
  heatmap default.
- **T-050** and **T-055** build the public site, canonical URLs, redirects and
  Open Graph metadata on the Romanian scheme.
- Shared links are recognisable at a glance, and an ASCII path never turns
  into percent-encoded diacritics when copied.
- A keyword in the path is a minor ranking signal for Romanian searches, and
  it helps the click-through of a link that is read before it is opened.
- The scheme is harder to read for contributors who do not read Romanian;
  routes are therefore defined in one place in code and documented in
  sharing.md.
- Changing keywords later breaks shared links, so the mapping is frozen
  before the public launch (T-050).

## Alternatives considered
- **Keep English keywords** (the T-032 scheme): easiest for contributors, but
  it does not match the audience's language and search terms. Rejected.
- **Romanian with diacritics** (`/constatări/`): correct spelling, but
  diacritics are percent-encoded when links are copied, which makes them long
  and unreadable. Rejected.
- **Bilingual routes**: two URLs per page would split sharing and need
  canonical redirects with no benefit for a Romanian-only audience. Rejected.

## Amendment 2026-11-30: the two unmapped routes
The owner chose Romanian for **all** routes (sharing.md §15 question 8,
raised by T-033). Two keywords that point 3 did not map are added to the
table:

| Item | T-032 (English) | Romanian (this amendment) |
|---|---|---|
| Data downloads | `/data/` | `/date/` |
| Embeds (reserved, later) | `/embed/{path of a shareable page}` | `/incorporare/{path of a shareable page}` |

Points 1, 2 and 4 are unchanged. The `/date/` page links the full tables
(sharing.md §10.3); embeds stay reserved for T-056. Both keywords are part of
the mapping that is frozen before the public launch (T-050). The identity
columns of the CSV export keep the internal English identifiers, as the
`build/` tables do (point 3). `docs/ux/sharing.md` is updated to match.

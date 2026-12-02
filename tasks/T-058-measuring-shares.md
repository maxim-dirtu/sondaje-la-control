---
id: T-058
title: Measuring visits, shares and reuse with host-level counts only
status: todo            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-050, T-055]
owner: null
branch: null
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
The owner can see, each month, how many people reach the site, from where,
and which findings and downloads are used, without any script, cookie or
consent banner. The privacy note on the site says exactly what is counted.

## Context
- **Owner decision Q6 (2026-12-02):** only aggregate counts from the host,
  with no script, no cookies and no banner. IDEAS I-024 moves from
  `captured` to `planned`.
- The T-050 ADR says what the chosen host counts without a script, and on
  which plan or domain setup. Follow it. If the host gives nothing useful on
  the free tier before a custom domain exists (Q1), say so and stop at the
  documentation.
- **What can be counted:** page views per route family; referrers (for
  example facebook.com, t.co, a news site that links to us); requests for
  `data.csv`, `chart.png`, `chart.svg` and `og.png` (an `og.png` request
  roughly means a preview was rendered somewhere).
- **What cannot be counted:** share-button clicks. Accepted.
- sharing.md §4.4: no tracking parameter on share links unless documented,
  and none may change content or appear in the canonical URL. Default: none.

## Scope
**In:**
- `docs/measurement.md` (new):
  - what is counted, where to see it, and the monthly read-out steps;
  - how to read the counts (route families, referrer groups);
  - their limits (bots, caches, counts that are not people).
- The host configuration, if any is needed and can be kept in the repository
  (no secrets).
- **A privacy note** for the site (copy in the locale files, under T-051's
  rules): no cookies and no tracking; what the host records and for how long
  (as the host documents it); a contact for questions. It links from the
  footer.
- Optional: a small script that turns a host export (CSV) into a monthly
  summary table. No API key in the repository.

**Out:**
- Any client-side analytics, beacon, pixel, or cookie.
- Tracking parameters (unless the ADR documented one).

## Decisions the task must make and log
1. **The route families and referrer groups** reported.
2. **Whether the monthly summary is kept** (privately, or as a public
   transparency note).

## Acceptance criteria
- [ ] `docs/measurement.md` exists and matches what the host provides.
- [ ] The privacy note is on the site in both modes and passes the
      excluded-words tests.
- [ ] No page loads a script or sets a cookie for measurement (tested, with
      the T-052 check for third-party requests).
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5. Owner
  decision Q6: host-level aggregate counts only, with no script, no cookies
  and no banner.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

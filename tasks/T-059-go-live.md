---
id: T-059
title: Go-live checklist and public launch
status: todo            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-054, T-056, T-057, T-058]
owner: null
branch: null
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
The site goes from pre-launch to public in one controlled step:
- every precondition is checked and recorded;
- the live URLs are verified;
- there is a tested way back to pre-launch if something is wrong.

## Context
- **No earlier task switched the site on.** T-052 builds both modes and
  deploys pre-launch. This task flips the mode and verifies it (coordinator,
  2026-12-02). Milestone M5 is reached when it is done.
- **Preconditions** (each from an earlier decision):
  - **Q1:** the public name and domain, decided by the owner before this task
    starts. The working name until then is "Sondaje la Control".
  - **Q4:** the right-of-reply period of T-053 has ended for every named
    house; replies are recorded and published.
  - The owner's written sign-off (T-054, `docs/legal/sign-off.md`) on the
    launched release: the launch is that release (commit and
    `data_version`), or one whose differences are listed and judged not
    material.
  - [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md) point 7:
    sharing goes live only now.
- The deploy runs on the stack of the T-050 ADR, with the owner's host
  account (`docs/deploy.md`).

## Scope
**In:**
- `docs/launch-checklist.md` (new), filled in and dated:
  - **Preconditions:** the three above, plus:
    - a final data build with `uv run sondaje validate --strict` clean or its
      warnings explained;
    - `data_version` set;
    - the changelog's launch entry (T-057);
    - the launch build compared with the notified snapshots (T-053) and the
      signed-off release (T-054). Any material change means a new notice;
      any changed public text reruns T-054's scan and adversarial review on
      the changed texts, and a new sign-off if it is material.
  - **Domain:** custom domain and HTTPS (the owner's steps; the agent writes
    them), and the redirects from the preview domain.
  - **The switch:** a public-mode build and a deploy.
  - **Live checks on the real URLs:**
    - status 200 for a sample of every route family, and 404 for an unknown
      path;
    - canonical tags; `robots.txt` and `sitemap.xml`;
    - preview images seen through the platforms' preview debuggers (the
      owner may need to run these);
    - no third-party requests;
    - the 301s and cache headers of sharing.md §14.
  - **Search:** sitemap submission (the owner's accounts). This is
    post-launch and does not block the launch.
  - **The way back:** how to redeploy pre-launch mode, tested on the preview
    before the switch.
  - **After launch:** first-week checks (errors, reply requests,
    corrections), and who does them.
- The changes needed for the switch itself: the deploy workflow trigger on
  `main` after launch, as in the ADR.
- PLAN: M5 marked reached (shared file, **allowed for this task**, that line
  only).

**Out:**
- Announcing the launch and outreach to journalists (the owner's; IDEAS
  I-025).
- New features or copy changes, except blocking fixes found by the live
  checks (logged).

## Decisions the task must make and log
1. **The go/no-go criteria:** what blocks the launch and what can wait for
   the first week.
2. **Deploys on merge after launch, or manual deploys.** Either way, every
   deploy runs the T-053 comparison and stops on a material change that was
   not notified.

**Owner steps:** the domain, DNS, host settings, the platforms' preview
debuggers, and search-console accounts. The task stays `blocked` (with the
owner step named in the Log) until the owner reports each one done, with
evidence: a screenshot, a URL, or the date.

## Acceptance criteria
- [ ] `docs/launch-checklist.md` is complete, with each item dated and
      checked.
- [ ] The way back to pre-launch was tested on the preview before the switch.
- [ ] The live checks pass on the production domain.
- [ ] M5 is marked in PLAN.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task created. The Phase 5 plan had no task that
  switched the site on. Owner decisions: Q1 (name and domain decided before
  this task), Q4 (after the right-of-reply period), and the lawyer's review
  before launch.
- 2026-12-02 (coordinator), **owner decision, afternoon: no lawyer.** This
  replaces the lawyer's review above. The precondition becomes the owner's
  written sign-off (T-054) on the launched release.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

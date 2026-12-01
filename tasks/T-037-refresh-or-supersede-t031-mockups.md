---
id: T-037
title: Refresh or supersede the T-031 mock-ups
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 3
depends_on: [T-035]
owner: "agent:sonnet T-037"  # agent/session name or person, set when claimed
branch: task/T-037-supersede-mockups  # task/T-037-slug, set when claimed
methodology: []
created: 2026-12-01
updated: 2026-12-01
---

## Goal
No reader of `docs/ux/mockups/` mistakes the T-031 peer-first screens for the
current design: each outdated mock-up is either brought to the result-first
design (ADR-0016, T-035) or clearly marked as superseded, with a link to the
living design.

## Context
- The T-031 mock-ups (fictitious data) show the peer-first layout: a house
  against the market or the other houses. [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)
  and [T-035](T-035-result-first-redesign.md) made the official result the
  lead; the prototype (`uv run sondaje site`) and
  [docs/ux/prototype.md](../docs/ux/prototype.md) now describe the real
  screens. T-035 left the mock-ups alone and listed a refresh as optional
  ("Storyboard / mock-ups" follow-up).
- Mock-ups: `docs/ux/mockups/` (`index.html`, `pollster-card.html`,
  `target-plot.html`, `heatmap.html`, `timeline.html`, `leaderboard.html`,
  `methodology.html`, `components.html`, and the T-032 sharing pages, which are
  not about the lead framing). `index.html` already has a "Superseded on these
  points" paragraph (28-day window, balanced summary, notices), from T-030.
- **Recommended default: mark superseded.** The prototype is the living design,
  and a refreshed static mock-up would be a second copy to maintain. Mark each
  outdated page with a banner, and refresh only the text of the index page.
  Refreshing a page is allowed if the Log gives the reason (for example the
  storyboard needs it as a picture for T-051).

## Scope
**In:**
- `docs/ux/mockups/*.html` (banner or refresh), `docs/ux/mockups/components.css`
  (a banner style, if needed), and the text of `docs/ux/mockups/index.html`.
- `docs/ux/storyboard.md`, `docs/ux/prototype.md` (a pointer only), and the
  T-031 task file's Follow-ups (a line pointing here), if they still describe
  the peer-first lead as current.

**Out:**
- Any change to the prototype code (`src/sondaje/site/`), to `build/` tables
  or to METHODOLOGY.
- New mock-ups for screens that do not exist yet, and the final Romanian copy
  (T-051). The sharing mock-ups of T-032 stay unless they show a peer-first
  headline.
- Real data in the mock-ups: they keep their fictitious data and the "Date
  fictive" banner.

## Acceptance criteria
- [ ] Each mock-up that shows the peer-first lead (at least `pollster-card`,
      `target-plot`, `heatmap`, `timeline`, `leaderboard`, and the parts of
      `methodology` that describe it) carries a visible banner in Romanian and
      English: it is superseded by the result-first design (ADR-0016, T-035),
      with links to `docs/ux/prototype.md` and to the T-035 task. If a page is
      refreshed instead, it shows the result as the lead and keeps the
      fictitious-data banner.
- [ ] `index.html` says in its first paragraph which screens are superseded and
      which are still valid (tokens, components, sharing), points to the
      prototype and `docs/ux/prototype.md` as the living design, and its flow
      text matches the prototype's routes (ADR-0015) or says it is the T-031
      concept.
- [ ] The text is neutral (ADR-0003); no real numbers or real pollster names are
      added to the mock-ups.
- [ ] All links between the mock-up pages and to the docs resolve (checked by
      opening the pages, or with a link check).
- [ ] `docs/ux/storyboard.md` and `docs/ux/prototype.md` do not call the
      mock-ups current where they are superseded.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass (nothing should change in them).

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-01 (coordinator): task created from the T-035 follow-up
  "Storyboard / mock-ups". Recommended default: mark superseded (the
  prototype is the living design); the agent may refresh a page instead, with
  the reason in the Log.
- 2026-12-01 (agent:sonnet T-037): followed the recommended default: no
  mock-up refreshed, because the prototype is the living design and a
  refreshed static copy would need maintenance. Added a Romanian + English
  `.superseded-banner` (new style in `components.css`) to `pollster-card`,
  `target-plot`, `heatmap`, `timeline`, `leaderboard`, and a "partly
  superseded" variant to `methodology` (the opening sentence and sections 2
  and 3). `components.html` and the T-032 pages stay: tokens, components and
  sharing do not show a peer-first headline. `index.html` text rewritten
  (status paragraph first; flow text gives both the T-031 path and the
  prototype routes of ADR-0015). Storyboard and prototype.md got pointers;
  T-031 Follow-ups got a line. `components.css` is also copied into the
  prototype build; the new class is unused there, nothing else changes.
- Next steps: none; run the final checks and set `status: review`.
- 2026-12-01 (coordinator review): pytest 709 passed; ruff check and format
  clean; `sondaje validate` 0 errors (91 pre-existing warnings). Spot-check:
  the banner in `docs/ux/mockups/pollster-card.html` and its three link
  targets (`../prototype.md`, the T-035 task, ADR-0016) resolve. Status `done`.

## Outcome
Marked the peer-first T-031 mock-ups as superseded (default option); nothing
was refreshed. Delivered:
- A Romanian + English `.superseded-banner` on `pollster-card`, `target-plot`,
  `heatmap`, `timeline`, `leaderboard` (links to `docs/ux/prototype.md`, the
  T-035 task and ADR-0016), and a "partly superseded" variant on `methodology`.
  The fictitious-data banner stays on every page.
- `index.html`: status paragraph first (superseded vs. still valid: tokens,
  components, T-032 sharing), card eyebrows marked, flow text gives the T-031
  path and the prototype routes (ADR-0015).
- `components.css`: banner style. `storyboard.md`, `prototype.md` and the
  T-031 Follow-ups: pointers.
- Checks: link check over all mock-up pages (177 relative links, 0 broken);
  `pollster-card.html` opened in a browser; `uv run pytest` (709 passed),
  `ruff check`, `ruff format --check`, `sondaje validate` (0 errors, 91
  existing warnings).
- Limitations: the mock-ups keep their peer-first content (marked, not
  redone); the Romanian banner copy is a draft for T-051.

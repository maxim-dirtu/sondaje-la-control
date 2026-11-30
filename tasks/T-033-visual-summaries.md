---
id: T-033
title: Visual summaries, key findings and Romanian routes in the prototype
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 3
depends_on: [T-030, T-032]
owner: agent:opus T-033
branch: task/T-033-visual-summaries
methodology: [M-1.3, M-1.7, M-2.5, M-3.2, M-5.2]
created: 2026-11-30
updated: 2026-11-30
---

## Goal
A reader gets the main result of every screen in seconds, without studying
tables: more charts, at-a-glance recognition and a plain-language conclusion
on each screen, all derived from pipeline values with their uncertainty.

## Context
- **Owner feedback on the T-030 prototype (2026-11-29, quoted from the T-030
  Log):** "the explanations work, but there's not enough data
  visualization/charts/instant recognition. I want it to be visually more
  pleasing to watch the data, and give conclusions/results that you can
  understand faster, without analyzing the data for 20 minutes." The owner
  asked for **all** of the items in *Scope* below.
- Owner decisions 2026-11-29/30: the default heatmap view is **`campanie`**
  (the only view with an interval so far); public URL keywords are Romanian
  and ASCII ([ADR-0015](../docs/decisions/0015-romanian-url-keywords.md)).
- Read first: [ADR-0003](../docs/decisions/0003-neutral-language.md) (neutral
  language), [ADR-0008](../docs/decisions/0008-product-positioning.md),
  [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md) (balanced
  lead), [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md),
  `docs/ux/prototype.md`, `docs/ux/sharing.md` and the T-030 task.
- This task closes **milestone M3** once the owner has reviewed it.

## Scope
**In** (prototype in `src/sondaje/site/`, its tests, `docs/ux/`):
- **Home page** with 3 to 5 key findings, each a templated conclusion with
  its magnitude and uncertainty and a link to the page behind it.
- **Pollster card:** a big headline number and a one-line conclusion at the
  top (the balanced lead of ADR-0010; no party in the first line by default).
- **Accuracy chart per election** (election page): the houses' error against
  the result on the common comparison set (M-2.8), with no ranking across
  elections.
- **Simpler heatmap colours:** fewer steps, with the solid/hollow interval
  rule kept; a legend that a non-expert reads without help.
- **A one-line plain-language conclusion at the top of every screen**, also
  for the states "not available yet", "no grade yet" and "few polls".
- **Heatmap default = `campanie`** (`/efecte-de-casa/` redirects there).
- **Romanian routes (ADR-0015)** in `src/sondaje/site/routes.py`, templates
  and tests; `docs/ux/sharing.md` Part A (and §15 questions 1 and 2) updated
  to match, and `docs/ux/prototype.md`.
- **UI-side T-030 follow-ups:** the ↗ source button gets a 44 px touch target
  (visual-language §10) without breaking the line of text.
- **Shared files allowed:** `docs/ux/`.

**Out:**
- Share buttons, exports, embeds and previews (T-055, T-056).
- New metrics or any change to `build/` tables (pipeline follow-ups of T-030
  go to the coordinator); the Bayesian model, herding, convergence and trust
  score (T-040…T-043) still show "not available yet".
- Final Romanian copy (T-051). Public hosting (T-050, T-052).

## Rules
- The site **reads only pipeline output** and never recomputes a metric.
  Conclusions are **templated from pipeline values**, with their uncertainty;
  selecting, sorting, counting and formatting are allowed, as in T-030.
- **Neutral language** ([ADR-0003](../docs/decisions/0003-neutral-language.md)):
  "systematic deviation", "statistical lean", "house effect"; never a word
  that implies intent.
- **No ranking across elections** (owner decision 2026-11-28) until T-043.
- **Romanian only in locale files** (`src/sondaje/site/locale/ro.toml`).
- Low-certainty, "no grade yet" and "not available yet" states stay visible.

## Acceptance criteria
- [ ] No hard-coded figures: every number, conclusion and chart comes from
      `build/` (tested by changing a fixture value and seeing the page change).
- [ ] Each conclusion shows its **magnitude and its uncertainty** (interval,
      sampling error or "no interval yet"), and a low-certainty one reads as
      such.
- [ ] Home page with 3 to 5 key findings; a headline number and a one-line
      conclusion on every pollster card; an accuracy chart on every election
      page; a one-line conclusion on every screen.
- [ ] The heatmap default is `campanie`.
- [ ] Routes follow ADR-0015, with tests (every route, the redirect from
      `/efecte-de-casa/`, and no English keyword left in any generated link).
- [ ] ↗ buttons have a 44 px touch target; no horizontal overflow at 375 px.
- [ ] No accusatory wording and no cross-election ranking (tested, as in T-030).
- [ ] `docs/ux/sharing.md` Part A and `docs/ux/prototype.md` match the routes;
      the Romanian strings are in locale files only.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.
- [ ] **The owner has reviewed the prototype, and the feedback is in the Log.**

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-11-30 (coordinator): task created from the owner's T-030 feedback
  (2026-11-29). The owner accepted all five improvements listed in *Scope*.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

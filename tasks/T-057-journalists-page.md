---
id: T-057
title: "\"Pentru jurnaliști\" page: reuse terms, citation, corrections and versioning"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-050, T-051, T-052, T-053]
owner: agent (claude-opus)
branch: task/T-057-journalists-page
methodology: []
created: 2026-12-02
updated: 2026-12-07
---

## Goal
One page tells journalists and readers:
- how to cite and reuse our findings;
- under which licence;
- how errors are reported and corrected;
- how pollsters replied;
- how to read the data date and the changelog.
A public changelog records every data or method update.

## Context
- **The spec:** [sharing.md](../docs/ux/sharing.md) §12 ("Pentru jurnaliști"
  page), §9 (data date and version), §10.2 (attribution string) and §15
  question 3 (snapshots); `docs/ux/mockups/journalists.html`;
  [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md),
  [ADR-0014](../docs/decisions/0014-licenses.md); IDEAS I-023.
- **Proposed by the T-050 ADR:** no versioned paths. A data date on every page
  and a public changelog instead. Follow the ADR as merged.
- **Right of reply:** T-053 defines the process and the reply record. This
  page explains it to readers and links to the replies.
- Examples on the page are picked by the owner at launch and must not single
  out one pollster (mock-up note).
- Copy follows the T-051 guidelines. The legal reading is T-054.

## Scope
**In:**
- The page `/pentru-jurnalisti/` (route of ADR-0015): copy in the locale files,
  the template, and links to `/date/`, the methodology and the replies. It
  covers:
  - how to cite (a model citation with the data date);
  - the reuse terms (CC BY 4.0 for our data and graphics; third-party
    documents not relicensed);
  - how to embed (a "later" note until embeds exist);
  - the corrections policy (how to report, how fast, where corrections are
    listed);
  - the right of reply (summary and link);
  - the data versioning;
  - a contact route chosen by the owner, with no personal address in the
    repository unless the owner provides a public one.
- **A public changelog:**
  - a data file (for example `data/changelog.csv`: date, `data_version`,
    type, summary, affected pages), with its schema in `docs/DATA_MODEL.md`
    (shared file, **allowed for this task**, a new section only) and a
    validation rule;
  - a page `/modificari/` (or a section of this page; decide, and add the
    route to sharing.md);
  - the first entry: launch.
- `docs/ux/sharing.md` §12 and §15 question 3: updated to what was built.
- Tests: the page builds and its links resolve; the changelog validates.

**Out:**
- The right-of-reply process itself (T-053), exports (T-056), embeds, and the
  legal review (T-054).

## Decisions the task must make and log
1. **The corrections commitments:** response time, and what counts as a
   correction or an update.
2. **A changelog page, or a section** of this page; its route.
3. **The contact route** (owner input: an email alias, a form on the host,
   or a GitHub issue link; no third-party form script). Until the owner
   chooses it, the task waits in `review` with a placeholder, and the
   question goes in the final report with a recommended default.

## Acceptance criteria
- [ ] `/pentru-jurnalisti/` builds in both modes and covers every point of
      Scope. In pre-launch mode it is marked not public.
- [ ] The changelog has a schema, a validation rule, a page and a first entry.
- [ ] The copy passes the excluded-words tests.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5.
  Depends on T-053 as well (the page explains the reply process and links to
  the record).
- 2026-12-07 (agent, claude-opus): picked up; worktree
  `E:\Projects\sondaje-wt\T-057`, branch `task/T-057-journalists-page` from
  `origin/main` 30ed4e6 (T-052, T-053, T-054 stage 1b merged). The owner is
  away: each decision below takes the recommended default and is listed as
  an open question in the final report. T-055 and T-070 run in parallel:
  changes stay in this page, its template, new locale sections and new
  doc sections.

### Next steps
1. Changelog file, schema (DATA_MODEL §12), rules, loader, `data_date`.
2. The page: template, view model, locale `[journalists]`, `[changelog]`.
3. Tests, docs (sharing.md §12, §15 q3, §16; site.md), checks, Outcome.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

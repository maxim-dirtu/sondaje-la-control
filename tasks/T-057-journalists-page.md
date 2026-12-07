---
id: T-057
title: "\"Pentru jurnaliști\" page: reuse terms, citation, corrections and versioning"
status: done            # todo | in-progress | review | done | blocked | dropped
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
- [x] `/pentru-jurnalisti/` builds in both modes and covers every point of
      Scope. In pre-launch mode it is marked not public.
- [x] The changelog has a schema, a validation rule, a page and a first entry.
- [x] The copy passes the excluded-words tests.
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **T-056:** when "Folosește în articol" and `/date/` exist, update the
  quick start (`journalists.start_copy`, `start_later`), `data_page_later`
  and `embed_later_body`, and link `/date/` from `#date` (sharing.md §12
  points 3 and 7). The page is at about 17 KB of the 20 KB "other" budget of
  `site-check`: if T-056 adds to it, give it its own page type and budget.
- **T-054 stage 2:** review `[journalists]` and `[changelog]` of the locale
  file and the launch entry's summary: the licence summary must add no
  condition to CC BY 4.0 (the caveats are a request, so marked); the
  corrections commitments (7 and 14 days) are promises the owner must keep;
  risk register: GitHub issues as the only contact (public, need an
  account, a reader may post personal data there: who removes it, and how
  fast).
- **T-059:** after the first public deploy, fill `published_date` and
  `data_version` of the `launch` row of `data/changelog/changelog.csv` and set
  `verified = true` (DATA_MODEL.md §12.2, deploy.md "How a deploy runs");
  the launch checklist item "the changelog's launch entry" points here.
- **Coordinator:** fold DATA_MODEL.md §12 into §2.1, §6.14, §7 and §9 when
  convenient (as for §11); README repository map: `data/changelog/`; IDEAS
  I-023 can be marked done; AGENTS.md needs no new command.
- **Optional:** a GitHub issue template "Corectură de date" (Romanian, so
  reviewed like the site copy) would guide readers who report an error.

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
- 2026-12-07 (agent), **the three decisions of the task** (defaults; owner
  questions in the final report):
  1. **Corrections commitments:** we answer a report within **7 days**
     (`sondaje.changelog.ACKNOWLEDGE_DAYS`); a confirmed error is corrected
     and listed within **14 days** of the confirmation
     (`CORRECTION_DAYS`), except when it changes a house's findings
     materially: the house's 14-day right-of-reply period comes first
     (RIGHT_OF_REPLY.md §8, which already binds every deploy). Values are
     checked against the original publication or the official results; a
     report alone never changes data; nothing is deleted without a trace
     (every version stays in git). **What gets an entry:** `update` (new
     data, nothing was wrong), `correction` (a published value differed
     from its source, or a code error changed a figure; includes the
     corrections that follow a pollster's reply), `methodology`,
     `withdrawal` (a page no longer published; its route keeps a notice),
     and `launch`. A wording or layout change that changes no figure and no
     conclusion gets none. Reason: 7 and 14 days are short enough to be
     credible and long enough for one owner with a review step; the
     right-of-reply exception is not a choice but the existing rule.
  2. **The changelog is a section of this page, `#modificari`**, not a
     route `/modificari/`. ADR-0015 froze the route keywords before launch
     (T-052 made the same choice for "Despre"); one page then holds
     citation, versions and changes, which is where a journalist looks; the
     list is one row at launch. Each entry has the anchor
     `#modificari-<change_id>`. If the list grows long, a route needs an
     ADR-0015 amendment first.
  3. **Contact: the repository's GitHub issues stay the contact** (owner
     decision on PR #64; default yes): `issues/new` for an error report,
     `issues` for questions; the page says that the discussions are public,
     need an account, and must not contain personal data. No email address
     and no third-party form. Pollsters keep their own route: the reply to
     their notice (RIGHT_OF_REPLY.md).
- 2026-12-07 (agent), **other choices:**
  - **The changelog file** is `data/changelog/changelog.csv` (a directory,
    like `data/replies/`, so the loader, R-34 and the header test keep the
    `<directory>/<file>` pattern). Schema in the new DATA_MODEL.md §12
    (columns, types, the `change_type` values, pending entries, rules
    R-95…R-99, the numbers T-053 left free). Its own provenance block:
    `source_url` is the pull request, task or commit of the change.
  - **`data_date` leaves `data/changelog/` out** (`sondaje.replies.version`,
    like `data/replies/`): recording or completing an entry changes no data,
    so it must not move the date that every page prints (T-059 fills the
    launch row after the deploy). Tested in `test_replies.py`.
  - **Pending entries.** An entry cannot name the commit that contains it,
    so the task commits it with an empty `published_date` and
    `data_version`; a public build shows it with its own `data_version`
    (that build is the deploy that publishes it), the preview shows "în
    pregătire"; the coordinator fills both columns after the deploy
    (deploy.md, site.md). The launch row is written now, pending.
  - **Summaries are Romanian copy in a data file**, like the answers in
    `data/replies/texts/`: shown as is, so R-96 scans them with the
    excluded-words file (cedilla characters included).
  - **Reuse terms:** a plain summary of CC BY 4.0 (credit and link, licence
    and link, say what was changed, no implied endorsement) that adds no
    condition: the request to keep the interval, data date and link is
    labelled "o rugăminte, nu o condiție a licenței" (CC BY 4.0 forbids
    additional restrictions). Not covered: pollsters' documents and our
    archived copies, AEP/BEC documents, the pollsters' replies quoted on
    their cards, the document titles of `/surse/`. The summary says the
    licence text prevails, links `LICENSE-DATA`, the Romanian CC deed
    (`deed.ro`, checked online) and `LICENSE`. No legal advice is given.
  - **How to cite:** the model is `reuse.attribution_text` unchanged (no
    extension of sharing.md §10.2), with slots, plus a real example for
    `/efecte-de-casa/finale/` (result first, all houses) and a short form
    for radio, TV and short texts (brand, host, data date).
  - **Examples** (sharing.md §12 point 5): the most recent election page,
    `/efecte-de-casa/finale/` and `/efecte-de-casa/campanie/`; none singles
    out a house. The owner may pick others at launch.
  - **Quick start without the reuse panel:** "Folosește în articol" does not
    exist yet (T-055, T-056), so the three steps use the footer's citation
    text and announce the panel as coming; `/date/` is announced the same
    way, and the page links the CSV files in the repository instead.
  - **Pre-launch marking:** besides the banner of every page, a callout
    under the head says the rules apply from the launch and preview figures
    are not to be quoted (`data-prelaunch-note`, tested by mode).
  - **Elsewhere:** the retired-route notice links `#modificari` (T-052
    Follow-up; `retired.changes_link` "Lista modificărilor"); the
    methodology's data section links the list and `s_data_limits` says it
    exists; the footer link reads "Pentru jurnaliști: citare, licență,
    corecturi și dreptul la replică". No `[reply]` key and nothing the
    letters quote was touched.
- 2026-12-07 (agent), **checks:** `uv sync`; `uv run pytest` 909 passed;
  `uv run ruff check .` and `uv run ruff format --check .` clean;
  `uv run sondaje pipeline` 11
  steps ok; `uv run sondaje site --skip-pipeline` 187 pages; `uv run sondaje
  site-check` 0 issues (`/pentru-jurnalisti/` 17.1 KB of its 20 KB budget);
  `uv run sondaje wording-scan` 0 issues; `uv run sondaje validate` 0
  errors, 104 warnings (all existing). `origin/main` has not moved
  (30ed4e6), so no rebase.

### Next steps
- Done: 1–3. Remaining: the owner's answers to the open questions.
- 2026-12-07 (coordinator): review passed (909 passed; ruff, format,
  `validate --against main` 0 errors; `wording-scan` 0 issues; `site-check`
  0 issues). Spot check: `/pentru-jurnalisti/#modificari` in pre-launch
  mode shows the banner and the changelog table with the single "Lansare"
  row ("în pregătire"). Throw-away merge with T-070: 912 passed, no
  conflicts, report unchanged, scans clean.
- 2026-12-07 (coordinator), **owner decisions on PR #68:** the 7-day answer
  and 14-day correction commitments are approved; the other defaults stand
  (`#modificari` section, the three example pages, the short citation for
  radio and TV). **Contact: the owner wants a project email address as
  well as GitHub issues** (this replaces the issues-only decision on PR
  #64). The address does not exist yet, so the page merges with issues
  only; adding the address is a small follow-up once the owner sends it.

## Outcome
**Status: review.** The three decisions use their defaults (owner away);
the questions are in the final report.

- **Delivered:**
  - **`/pentru-jurnalisti/`** (sharing.md §12, both modes): about; how to
    cite (quick start, the attribution model with slots, a real example, a
    short form, stable links, the data version with a link to its commit);
    the reuse terms (a CC BY 4.0 summary that adds no condition, what is not
    covered, MIT, links to `LICENSE-DATA`, the Romanian deed and `LICENSE`);
    what the numbers mean (five caveats, "Ce nu spunem", "Rezultate
    preliminare"); three examples that single out no house; data and
    method; corrections (how to report, 7-day answer, 14-day correction,
    what gets an entry) and the right of reply (summary, cards with a reply,
    procedure); the changelog (`#modificari`); contact (GitHub issues) and
    the embed "în curând". Pre-launch: banner plus a callout. Copy:
    `[journalists]` (rewritten) and `[changelog]` (new) in `ro.toml`.
  - **Public changelog:** `data/changelog/changelog.csv` with the pending
    `launch` entry; schema DATA_MODEL.md §12 (new section); rules R-95…R-99
    (`validation/rules_changelog.py`); `sondaje.changelog` (reader, route
    pattern, the two commitment constants); append-only (R-34);
    `data_date` leaves it out.
  - **Elsewhere:** retired-route notice → `#modificari`; methodology data
    section links the list; footer link text; `site.css` style of the
    citation blocks.
  - **Docs:** sharing.md §2 row, §12, §15 q3, §16; site.md (route row,
    retired notice, a T-057 section); DATA_MODEL.md §12 (+ contents line);
    data/README.md; RIGHT_OF_REPLY.md §5.1, §7 pointers; deploy.md (fill
    pending entries after a public deploy).
  - **Tests:** `tests/test_changelog.py` (valid file, 12 single-mutation
    cases for R-95…R-99 and R-04, schema vs DATA_MODEL §12, the committed
    launch entry), `tests/test_journalists.py` (every section and link in
    both modes, the pre-launch callout by mode, newest first, pending by
    mode, absent file), `test_replies.py` (`data_date` ignores the
    changelog), `test_site_public.py` (the notice links the changelog).
- **Key commits:** `855dbf9` (start), `f8017b8` (changelog, rules, page),
  `94748b7` (tests and docs), and the review commit.
- **Known limitations:** the quick start and `#date` announce the reuse
  panel and `/date/` until T-056 builds them; the contact needs a GitHub
  account; a pending entry left unfilled after a deploy would show the next
  build's version (the runbook in deploy.md and site.md covers it; no check
  can know the deploy).

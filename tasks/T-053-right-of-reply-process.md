---
id: T-053
title: Right-of-reply process for pollsters
status: done            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-043]
owner: agent (claude-opus)
branch: task/T-053-right-of-reply
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
A written, fair process by which every pollster named on the site sees its
findings and provisional grade before launch and can reply. The texts sent
are ready for T-054's wording checks (its stage 1). Replies have a data format and a
place on the site. The owner can run the process from the document alone.

## Context
- **Owner decision Q4 (2026-12-02):** grades are published by name at launch,
  labelled provisional, **after the right-of-reply period**. The period
  therefore lies between a pre-launch preview (T-052) and going live (T-059).
- [ADR-0003](../docs/decisions/0003-neutral-language.md): "Pollsters get a
  right of reply (T-053) before ratings are published."
- [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md) point 7:
  nothing is shareable before the right of reply and the legal review.
- **Who is named today:** 4 houses (AtlasIntel, CURS, Sociopol, Verifield;
  [ADR-0012](../docs/decisions/0012-mvp-pollsters.md)). Three have a
  provisional grade; Verifield has "no grade yet". The T-061 backfill may
  add elections, and then the findings change. The process must say when a
  change triggers a new notice.
- **Owner decisions (2026-12-02):**
  - **no lawyer** (afternoon; this replaces the earlier lawyer review). The
    letters are reviewed by T-054's wording checks: the automated scan and an
    adversarial review by a second model, in T-054's stage 1, right after
    this task is merged. The notices go out once they pass and the T-052
    preview is online;
  - outreach (sending, phone calls) is the owner's.
- **Public data versus private contacts.** The repository is public. Contact
  details must not go into it, even business ones: they stay with the owner.
  The public data record only what was sent, when, and the reply.
- The mock-ups already have a slot: "Răspunsul institutului: citește dreptul
  la replică" (`docs/ux/mockups/pollster-card.html`), and the journalist
  mock-up has "Corecturi și dreptul la replică".
- Read first: the ADRs above,
  [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md), the T-043
  Outcome (what the grades mean and their fragility), and
  [sharing.md](../docs/ux/sharing.md) §12.

## Scope
**In:**
- `docs/RIGHT_OF_REPLY.md` (new; in English), covering:
  - who is notified, and what they receive: a link to their pages on the
    pre-launch preview, their data and sources, the methodology, and what
    the grade means and does not mean;
  - the period (proposed: 14 calendar days, with one reminder);
  - what a reply can lead to:
    - a data correction (fixed, re-verified, logged in the changelog);
    - a methodological objection (answered, and published with the reply if
      the house agrees);
    - a statement (published verbatim, with a length limit);
  - how replies appear on the site, and how long they stay;
  - what happens with no reply;
  - what triggers a new notice (a new election added, a grade change, a
    flag change);
  - record keeping.
- **The texts sent, in Romanian, in a content file** (for example
  `docs/right-of-reply/` or `src/sondaje/site/locale/`; decide): the
  notification letter, the reminder, and the acknowledgement. They contain
  placeholders, no real addresses.
- **A data format for the public record:** for example
  `data/replies/replies.csv` with `pollster_id`, `notice_date`,
  `deadline`, `reply_date`, `reply_type`, `reply_url` or text file,
  `published`, and provenance. Add the schema to `docs/DATA_MODEL.md` (shared
  file, **allowed for this task**, a new section only) and a validation rule
  in `sondaje validate`.
- **What was notified must be identifiable.** Each notice records the
  `data_version` it showed, and a snapshot of the house's findings: the grade,
  certainty, score, verdicts and flags, as a committed CSV or a hash of the
  `build/` rows. A command or test compares a new build with the last notice
  and lists the material changes; the process defines "material". T-059 runs
  it before launch, and every deploy after launch runs it too.
- **The site slot:** the template slot and locale keys that T-052 renders on
  the pollster card ("Răspunsul institutului"), reading the record. Keep it
  small; if T-052 is not merged yet, put the slot spec in this task's Outcome
  for T-052.

**Out:**
- Sending anything, collecting contacts, or the replies themselves (the
  owner's).
- The wording checks of the texts (T-054, stage 1).
- The corrections policy for readers (T-057), beyond linking to it.

## Decisions the task must make and log
1. **The period length and the reminder.**
2. **What is sent:** a preview link (needs T-052 deployed) or a generated PDF
   of each house's pages, or both.
3. **Publishing replies:** verbatim, or a summary with the full text linked;
   the length limit; replies in the house's own words only.
4. **Re-notice triggers,** and whether a grade change after launch waits for
   a new period.
5. **Where the Romanian texts live,** and the record format.

## Acceptance criteria
- [x] `docs/RIGHT_OF_REPLY.md` covers every point of Scope. The owner can
      follow it step by step, with a timeline from preview to launch.
- [x] The three Romanian texts exist with placeholders, follow the T-051
      guidelines if merged (or ADR-0003 otherwise), and are marked for the
      T-054 review.
- [x] The reply record has a schema in DATA_MODEL and a validation rule
      (tested on a fixture). The real file holds only a header until the owner
      sends the notices.
- [x] The comparison between a build and the last notified snapshot exists and
      is tested: a changed grade is reported as material.
- [x] The site slot is specified or implemented (see Scope).
- [x] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **T-052 (assigned there already: "Replies"):** render the card section of
  the slot spec in the Outcome; use `sondaje.replies.version.data_version`
  for the pages so that `data_date` leaves out `data/replies/` (ADR-0019 D3
  says "the last commit that changed `data/`"; recording a notice must not
  move the date on the pages); add `uv run sondaje reply-check --publication`
  to the deploy workflow for `public` builds (T-059 makes it a gate).
- **`sondaje.wording` (T-051's module):** an HTML scan should leave out the
  house's quoted reply as it leaves out `<cite>` (the house's words are not
  our copy, copy-guidelines §6). Proposed: render the text as
  `<blockquote class="reply-text"><cite>…</cite></blockquote>`, or extend
  `QUOTED` to `blockquote.reply-text`; decide in T-052.
- **DATA_MODEL (coordinator):** fold §11 into §2.1 (layout), §6.14 (header
  lines), §7 (rules R-110…R-119) and §9.1 (schema 1.4), as §11.6 says. This
  task was allowed a new section only.
- **AGENTS.md §8 (shared, coordinator):** add the three commands
  (`reply-notice`, `reply-check`, `reply-letter`) to the commands table.
- **T-057:** the "Corecturi și dreptul la replică" section links
  `docs/RIGHT_OF_REPLY.md` (or a Romanian summary of it) and lists the cards
  with a published reply (`/institute/{id}/#replica`); every correction from
  a reply gets a changelog entry.
- **T-054 stage 1:** review `src/sondaje/replies/letters_ro.toml` (all three
  texts) and, while there, the new `[reply]` keys of `locale/ro.toml`; set
  `[review] status = "passed"` with the date and the reviewed commit.
- **Optional, after launch:** a per-house "grade pending" state on the card,
  so that a build with a material change for one house can be published for
  the others while that house's period runs (today the whole public deploy
  waits; RIGHT_OF_REPLY.md §8). Only if the owner finds the 14-day hold too
  slow.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5. Owner
  decisions: Q4 (grades by name at launch after the right-of-reply period);
  a Romanian lawyer reviews before launch (T-054); outreach is the owner's.
  Contact details stay out of the public repository.
- 2026-12-02 (coordinator): owner decision (afternoon): no lawyer. The
  letters are checked by T-054's wording checks (scan and adversarial
  review, T-054 stage 1) instead of a lawyer's review.
- 2026-12-02 (agent, claude-opus): started on `task/T-053-right-of-reply`,
  branched from `origin/task/T-051-romanian-copy` (PR #58 approved, not
  merged because of a GitHub Actions outage); rebase on `origin/main` once
  #58 is in. Read: AGENTS, PLAN Phase 5, copy-guidelines, the excluded-words
  file, ADR-0003/0010/0013/0019/0020, sharing.md §9 and §12, T-043/T-045
  Outcomes, T-052, T-054, T-057, T-059, T-070.
- 2026-12-02 (agent): first code commit: `sondaje.replies` (snapshot and
  comparison, letters, `data_version`, commands `reply-notice`,
  `reply-check`, `reply-letter`), the record schema (`data/replies/`,
  `schema.REPLY_TABLES`, `Location.REPLIES`) and rules R-110…R-119.
  **Next steps:** tests (`tests/test_replies.py`); the `[reply]` locale keys;
  `docs/RIGHT_OF_REPLY.md`; DATA_MODEL §11; decisions in this Log; Outcome.
- 2026-12-02 (agent), **decisions** (the five of the task; procedure in
  `docs/RIGHT_OF_REPLY.md`):
  1. **Period: 14 calendar days, deadline included; one reminder on day 7;
     one extension of at most 7 days, on request before the deadline.** Two
     working weeks is the usual time given for comment before an evaluative
     publication and was the task's proposal; a reminder at the midpoint
     still leaves a full week; capping the extension caps the delay of the
     launch at 21 days. It runs during T-055 to T-058, so it costs the
     launch little (PLAN owner action 2).
  2. **What is sent: the link to the pre-launch preview (whole site, behind
     the access policy), the house's card, its data folder on the public
     repository, the methodology, the grade line and the `data_version`; no
     PDF, a PDF of the card printed from the browser only on request.** The
     preview is exactly the build of the recorded `data_version`; a PDF is a
     second artefact that can drift from it and travels without the access
     control. The whole preview, not only the house's pages (ADR-0019's
     default), because a house's findings are read against the official
     result and the other houses (common miss, peer context); per-house
     access would need one Access application per path.
  3. **Publishing: verbatim, the house's own words only, never a summary; at
     most 300 words on the card, or a link to the house's own full text;
     an objection with our answer only with the house's written agreement;
     the only edit is removing contact details and personal data of private
     persons ("[…]", the house is told).** Verbatim leaves no room for a
     dispute about our paraphrase (ADR-0003's purpose); 300 words is about
     one phone screen, enough for a statement next to the card; the link
     lets a house say more without us editing it.
  4. **Re-notice: the material changes of RIGHT_OF_REPLY.md §8 (grade, its
     state, provisional label, certainty; elections analysed; a campaign
     verdict appearing, disappearing or changing; a flag raised or cleared;
     a pooled deviation starting or stopping to exclude zero). Minor: the
     score alone, and changes between "not evaluable" states. Before and
     after launch, a material change waits for a new 14-day period before
     publication; `reply-check --publication` is the gate.** The methodology
     page already promises that a changed grade goes through the right of
     reply again (`methodology.s_data_body`, T-051); one rule before and
     after launch is simpler to run and to explain; the cost (an update with
     a material change is published 14 days later) is accepted for the MVP,
     with a per-house pending state as an optional Follow-up. The score alone
     is minor because the card leads with the grade and the certainty and
     the score moves with every peer's data (percentiles, T-043); a score
     change that crosses a boundary changes the grade and is material.
  5. **Texts in `src/sondaje/replies/letters_ro.toml` (a content file next to
     the code that fills it, with a `[review]` table for T-054); the card's
     copy in `locale/ro.toml [reply]`; the record in `data/replies/`:
     `replies.csv` (one row per notice and its reply),
     `notified_findings.csv` (the snapshot, long format `kind,key,value`),
     `texts/`.** The letters are emails, not site UI, so they stay out of the
     site locale but in a content file that the tests scan. A committed CSV
     snapshot rather than a hash, because a hash says only "different",
     while rows let `reply-check` name each change and classify it; the long
     format takes a new kind of finding without a schema change. The record
     sits under `data/` so that `sondaje validate` and the append-only check
     cover it, and it is kept out of `data_date`.
- 2026-12-02 (agent), other choices:
  - **Every named house is notified, Verifield included**: its findings are
    named even without a grade; its letter carries "Fără notă deocamdată"
    and the reason, from the same locale keys as the card.
  - **`notice_kind` is `initial` or `update`.** An earlier draft split
    updates into grade and findings changes with different waiting rules;
    dropped when decision 4 made every material change wait, since a single
    letter and a single gate are easier to run.
  - **Receipt.** `grade.reply_line` (T-051) says the house "a primit" the
    results; the procedure therefore asks the owner to confirm receipt (by
    phone or a second published channel) when there is no sign of it by day
    7, and to note it in the record.
  - **`reply-notice --record` refuses** until `letters_ro.toml [review]
    status = "passed"` (T-054 stage 1) and refuses a `-dirty` `data_version`;
    the dry run prints "DRAFT … do not send".
  - **Names in letters:** the registry `short_name` (`CURS`, as on the card),
    not the long `name` ("Centrul de Sociologie Urbană și Regională").
  - **Schema placement:** `REPLY_TABLES` are kept apart from `TABLES` (the
    §6 tables) so that the §6 tests stay as they are; `tables_at`, the
    loader and R-34 know both. Rules are numbered R-110…R-119 to leave
    R-95…R-109 to other tasks (T-057's changelog).
  - **Dry run on the real build** (2026-12-02, data of `main`): four notices
    prepared, letters rendered; AtlasIntel "Notă provizorie C, certitudine
    medie.", CURS F, Sociopol D, Verifield "Fără notă deocamdată. … Alegeri
    cu sondaj final pentru Verifield: 1." `reply-check` reports "not
    notified yet" for all four (exit 0); `--publication` fails for all four
    (exit 1), as it must before any notice.
- 2026-12-02 (agent), **checks before review:** `uv sync`; `uv run pytest`
  854 passed; `uv run ruff check .` clean; `uv run ruff format --check .`
  clean; `uv run sondaje validate` 0 errors, 103 warnings (all pre-existing:
  101 R-33, 1 R-83, 1 R-86; none under `data/replies/`); `validate --against
  origin/main` 0 errors. Excluded-words scan: `letters_ro.toml` 28 strings,
  0 hits; `ro.toml [reply]` 10 strings, 0 hits. PR #58 (T-051) not merged
  yet on `origin/main` at this time, so no rebase.
  **Next steps:** when #58 is merged, rebase on `origin/main` and rerun the
  checks; then T-054 stage 1 on the letters.
- 2026-12-02 (coordinator): review passed after the rebase on `main`
  (854 passed; ruff, format, `validate --against main` 0 errors), also on a
  throw-away merge with T-067. Spot check: on the real build, `reply-check`
  exits 0 ("not notified yet" for all four houses) and
  `reply-check --publication` exits 1 for all four; the grade-change tests
  pass. The notification letter was read against the copy guidelines.
- 2026-12-02 (coordinator), **owner decisions on PR #60:** each house sees the
  whole preview; a score change alone is minor (no new notice); after launch,
  a material change holds the whole public deploy for 14 days (no per-house
  "grade pending" state for now); notices are sent from a dedicated project
  mailbox; a card shows the no-reply line after the deadline.

## Outcome
**Delivered (status `review`).** The procedure, the three letters, the
public record with its validation, the build-versus-notice comparison and the
card slot (locale keys and spec for T-052).

- **`docs/RIGHT_OF_REPLY.md`** (new): who is notified and what they receive,
  the three preconditions (T-054 stage 1, the T-052 preview, T-070) and the
  day-by-day timeline to the launch, the period, reminder and extension, the
  texts, what each reply type leads to (correction task and changelog,
  answered objection, verbatim statement, no comment, no reply), the card
  section and how long replies stay, the snapshot and `data_version`, the
  material-change table and the publication gate, a step-by-step runbook with
  the commands, record keeping and privacy.
- **Letters** (`src/sondaje/replies/letters_ro.toml`, Romanian): notification
  (initial and update variants, the grade line in the card's own wording),
  reminder, acknowledgement (one paragraph per reply type, a late-reply
  closing). Placeholders only; `[review] status = "pending"` marks them for
  **T-054 stage 1** (written by claude-opus, so the adversarial reviewer must
  be another model). They pass the excluded-words scan.
- **Record** (`data/replies/replies.csv`, `notified_findings.csv`, header only;
  `texts/` when replies arrive): schema in **DATA_MODEL.md §11** (new section),
  `sondaje.schema.REPLY_TABLES`, rules **R-110…R-119** in
  `validation/rules_replies.py`, append-only under R-34.
- **Code** (`src/sondaje/replies/`): `findings.py` (snapshot of a house from
  `build/` and `compare` with materiality), `letters.py`, `record.py`,
  `version.py` (`data_version` per ADR-0019 D3, `data_date` without
  `data/replies/`), `command.py` with `sondaje reply-notice` (dry run, then
  `--record`), `reply-check` (`--publication` gate) and `reply-letter`.
- **Card copy:** `locale/ro.toml [reply]` (10 keys), next to T-051's
  `grade.reply_line` and `grade.reply_link`.
- **Tests:** `tests/test_replies.py` (48 tests): a changed grade is
  material, the materiality table, the snapshot on a fixture build and on the
  real build (four houses, Verifield without a grade), `reply-check` exit
  codes and the publication gate, update notices naming the changed parts,
  the T-054 and clean-build guards, every rule R-110…R-118 on a mutated
  fixture, the DATA_MODEL §11 tables and header lines, the letters' wording
  scan and placeholders, `data_date` ignoring `data/replies/`.
- **Checks:** see the last Log entry.
- **Known limitations:** no reply is rendered on the site until T-052 builds
  the slot below; after launch, a material change holds the whole public
  deploy for 14 days (optional Follow-up); materiality is on categories, not
  on the size of numbers (the score alone is minor; Open question for the
  owner); `data_version` must be passed as the preview footer's value until
  T-052 prints it.

**Slot spec for T-052** (T-052 is not merged; render it from `data/replies/`):
- **Where:** a section on the pollster card, `id="replica"`, title
  `grade.reply_link` ("Răspunsul institutului"), after the grade explanation.
  In public mode the grade block carries `grade.reply_line` (name = card
  name) with a link to `#replica`; the footer's `site.right_of_reply_link`
  goes to the T-057 section.
- **Input:** `replies.csv` rows of the house, newest `notice_date` first; the
  newest notice drives the state, older replies go under `reply.earlier`;
  `texts/<notice_id>.txt` and `.answer.txt`; dates with `Locale.date`; the
  data date is the first part of the row's `data_version`.
- **States:** `replied` + `published = true` → `reply.received` (or
  `reply.received_late` when `reply_date > deadline`), then the house text
  as a quotation (keep line breaks; never scanned as our copy, see
  Follow-ups), `reply.house_link` if `reply_url`; with an `.answer.txt`, the
  pair under `reply.objection_title` / `reply.answer_title` (date =
  `acknowledged_date` or the answer's commit date; decide).
  `replied` + `published = false` → `reply.no_text`. `open` → `reply.open`
  (pre-launch only). `no_reply` → `reply.no_reply`. No notice → no section.
- **Modes:** both; in pre-launch mode the section shows the open period too.
- **Tests (fixtures):** one card per state; the house text is shown byte
  for byte; a missing text for `published = true` cannot happen (R-117).
- **Deploy:** `uv run sondaje reply-check --publication` before a `public`
  upload; `data_version` and `data_date` from `sondaje.replies.version`.

**Key commits:** `bda0bba` (start), `8aef331` (record schema, rules,
comparison, letters, commands), `e86c626` (tests, DATA_MODEL §11, locale
keys, RIGHT_OF_REPLY.md), and the review commit.

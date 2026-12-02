---
id: T-053
title: Right-of-reply process for pollsters
status: in-progress     # todo | in-progress | review | done | blocked | dropped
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
- [ ] `docs/RIGHT_OF_REPLY.md` covers every point of Scope. The owner can
      follow it step by step, with a timeline from preview to launch.
- [ ] The three Romanian texts exist with placeholders, follow the T-051
      guidelines if merged (or ADR-0003 otherwise), and are marked for the
      T-054 review.
- [ ] The reply record has a schema in DATA_MODEL and a validation rule
      (tested on a fixture). The real file holds only a header until the owner
      sends the notices.
- [ ] The comparison between a build and the last notified snapshot exists and
      is tested: a changed grade is reported as material.
- [ ] The site slot is specified or implemented (see Scope).
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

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

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

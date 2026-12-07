---
id: T-054
title: "Pre-launch wording and risk review: automated scan, checklists, risk register, adversarial review, owner sign-off"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-051, T-053, T-055, T-056, T-057, T-058]
owner: agent (claude-opus)
branch: task/T-054-stage1b-letters
methodology: []
created: 2026-12-02
updated: 2026-12-07
---

## Goal
Every public text and image is checked against the project's wording rules
before launch. The risks of publishing are listed, and each one has a
mitigation the project controls or is marked "accepted by the owner". A
second model that did not write the copy reviews it adversarially. The owner
signs off in writing on the reviewed release (its commit and `data_version`),
and T-059 launches that release.

## Context
- **Owner decision (2026-12-02, afternoon): no lawyer.** This replaces the
  earlier decision that a Romanian lawyer, arranged by the owner, reviews
  before launch. This task is the pre-launch gate instead. **The agent gives
  no legal advice.** It finds, documents and fixes wording. The risk register
  states risks and mitigations, not legal conclusions, and the owner accepts
  any residual risk in writing.
- **What is published:**
  - pages naming 4 polling companies, with findings and provisional grades
    (Q4: by name, after the right of reply);
  - candidate and party names (public figures);
  - share images and captions (T-055); exports and the attribution string
    (T-056);
  - the journalist page and reuse terms (T-057); the right-of-reply texts
    (T-053);
  - links to the pollsters' documents and to Web Archive copies. The
    third-party PDFs are not in the repository (`data/raw/` is git-ignored;
    [ADR-0014](../docs/decisions/0014-licenses.md)).
- **Rules:** [ADR-0003](../docs/decisions/0003-neutral-language.md),
  [ADR-0013](../docs/decisions/0013-distribution-and-reuse.md) points 2, 3 and
  7, [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md), the T-051
  copy guidelines, and the excluded-words file.
- **Measurement (Q6):** host-level aggregate counts only, with no cookies and
  no script. T-058 writes the privacy note and documents what the host logs
  (IP addresses?). The risk register covers it, and the contact arrangements
  of T-057.
- Depends on T-055, T-056, T-057 and T-058 (changed from the first plan,
  coordinator, 2026-12-02), because the review must cover share images,
  captions, exports, reuse terms and the privacy note (ADR-0013 point 7).
- **Two stages** (coordinator, 2026-12-02), because the right-of-reply notices
  go out before T-055 to T-058 are done (PLAN, owner action 2):
  - **Stage 1, the letters:** starts once T-051 and T-053 are merged. It runs
    the wording checks (the scan and the adversarial review, points a and d
    below) on the three right-of-reply texts of T-053 and applies the
    findings. The notices go out once stage 1 is merged and the T-052
    preview is online. Stage 1 is its own PR (branch
    `task/T-054-stage1-letters`); the task stays `in-progress` after it.
  - **Stage 2, everything else:** starts once every task in `depends_on` is
    merged, on a new branch, and covers all of Scope.

## Scope
**In:**
- **a) An automated scan of every generated text and image:**
  - pages in public mode, `og:title` and `og:description`, captions, CSV
    headers and caveat columns, the right-of-reply texts, and the text in
    every image (from the templates and the values that fill them);
  - checked against the excluded-words file, and for statements without
    their uncertainty or provisional label;
  - a script or test kept in the repository, so that T-059 and later updates
    rerun it.
- **b) A checklist per page type and image type,** completed in the Log:
  - every claim traceable to a `build/` value;
  - uncertainty and "provizorie" next to the claim;
  - no motive, and no party named in a card's first line (ADR-0010);
  - the comparison baseline stated;
  - the source link present.
- **c) `docs/legal/risk-register.md` (in English):** each risk, with its
  likelihood and impact as judged by the team, and the mitigation in place.
  Every risk ends either with a mitigation the project controls, or with
  "accepted by the owner" and the date. There are no open questions for a
  lawyer. Risks to cover at least:
  - defamation or reputational harm to the companies, and to named persons
    if any;
  - errors in the data;
  - copyright of the linked and archived documents;
  - trademarks (pollster names and logos: do not use logos);
  - personal data (GDPR: host logs, any contact form or email; the reply
    record);
  - reuse of our graphics out of context;
  - the right-of-reply texts;
  - election-period rules on publishing poll analyses. The agent lists the
    public rules it finds, with their sources, as facts and not as advice;
    the mitigation is the project's (for example, no updates during a
    silence period), or the owner accepts the risk.
- **d) An independent adversarial review** by a second model that wrote none
  of the copy under review (not the model of this task's agent, and not the
  models that wrote T-051, T-053, T-055, T-056 or T-057 copy). It reads the
  public-mode build, the images, the exports, the letters and the rules, but
  not the authors' reasoning. It looks for:
  - accusatory readings: a sentence or image that a reasonable reader could
    take as alleging intent, dishonesty or wrongdoing;
  - claims without their uncertainty or provisional label;
  - privacy and copyright exposure.
  The findings go to `docs/legal/adversarial-review.md`, with the reviewing
  model named. Each finding is fixed (with the commit), rejected with a
  reason, or added to the risk register.
- Fixes to wording found by the scan or the reviews, in the locale files
  (under T-051's rules).
- **e) The owner's written sign-off** in `docs/legal/sign-off.md`: the
  reviewed release (commit and `data_version`), the date, the risks accepted
  by the owner, and the owner's statement. The agent prepares the record; the
  owner signs it in a PR comment that the file quotes, or in a commit of
  their own. T-059 launches that release, or one whose differences are
  listed and judged not material (any changed public text reruns the scan
  and the adversarial review on the changed texts).

**Out:**
- Legal advice, or any statement that the site is "legally safe".
- Changes to metrics. A finding that a number misleads goes to Follow-ups.
- The sign-off itself (the owner's).

## Decisions the task must make and log
1. **The checklist items** and how each is checked (automated or manual).
2. **The adversarial reviewer:** which model, what it receives, and how its
   independence from the authors is kept.
3. **Whether anything is withheld at launch** (for example share images of
   grades), with a recommended default for the owner.
4. **The form of the sign-off record** in a public repository.

## Acceptance criteria
- [x] Stage 1: the right-of-reply texts pass the scan and the adversarial
      review, with the findings applied, before the notices go out.
- [ ] The automated scan runs in CI or as a test, covers text and image text,
      and passes on the public-mode build.
- [ ] Every page type and image type has a completed checklist in the Log.
- [ ] `docs/legal/risk-register.md` covers the risks listed in Scope. Every
      risk has a mitigation the project controls, or "accepted by the owner"
      with a date.
- [ ] `docs/legal/adversarial-review.md` names the reviewing model, and every
      finding is fixed, rejected with a reason, or in the register.
- [ ] The task stays in `review` until the owner's sign-off is recorded in
      `docs/legal/sign-off.md`, with the commit, `data_version` and date.
- [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
      and `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **AGENTS.md §8 (shared, coordinator):** add `uv run sondaje wording-scan`
  (the pre-launch scan; `--out <dir>` writes the filled-in texts), next to
  T-053's `reply-notice`, `reply-check` and `reply-letter`.
- **Reply record (T-053 area, DATA_MODEL §11 is shared):** a validation rule
  that `no_comment` is never combined with another type in `reply_types`.
  The letters already refuse to acknowledge such a row (adversarial finding 2).
- **Update letter:** quote the previously notified grade line next to the
  current one, so a house sees what changed without opening the preview
  (finding 25, rejected for stage 1). A text change: it needs a stage-1 review.
- **T-058:** the privacy note names who processes the reply correspondence
  (mail provider, the coordinator agent and its model provider) and what the
  preview's access service logs (risk entries R-S1-01, R-S1-02); the letter
  can then link it (a text change: stage-1 review).
- **T-052:** render `reply.open` only in pre-launch mode (already in the T-053
  slot spec; adversarial finding 22 relies on it).
- **Procedure:** how an erratum that a house publishes after the fact is
  handled (R-S1-06).

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5. Owner
  decision: the agent prepares the risk register and checklist, and a Romanian
  lawyer arranged by the owner reviews before launch. Depends on T-055 and
  T-056 as well (they produce the share images and exports that ADR-0013
  point 7 puts under this review).
- 2026-12-02 (coordinator), **owner decision, afternoon: no lawyer.** This
  replaces the decision above. The title and scope change to: (a) an
  automated scan of every generated text and image; (b) a checklist per page
  and image type; (c) a risk register with no lawyer questions, in which each
  risk has a mitigation the project controls or is "accepted by the owner";
  (d) an independent adversarial review by a second model that did not write
  the copy; (e) the owner's written sign-off on the reviewed release (commit
  and `data_version`). The agent still gives no legal advice. The lawyer
  review pack is dropped. The right-of-reply letters (T-053) are checked here
  instead of by a lawyer, so the task runs in two stages (letters first).
- 2026-12-02 (coordinator), **owner decision on PR #53:** the two stages are
  approved (stage 1, the letters, right after T-053).
- 2026-12-02 (agent, claude-opus): **stage 1 started** on
  `task/T-054-stage1-letters`, branched from `origin/main` (`fce1469`, T-051,
  T-053 and T-067 merged). Read: AGENTS, PLAN Phase 5, T-053 (Log, Outcome,
  owner decisions on PR #60), RIGHT_OF_REPLY.md, `letters_ro.toml`, the copy
  guidelines, `excluded_words.toml`, `sondaje.wording`, ADR-0003, 0010, 0013,
  0019 D4, 0020.
  **Next steps:** the scan of the rendered letters; the adversarial review
  (gpt-6.1-sol); fixes; the `[review]` mark; Log and stage 1 outcome.
- 2026-12-02 (agent), **stage 1 decisions:**
  1. **The scan (point a, first version): `sondaje wording-scan`**
     (`src/sondaje/wording_scan.py`, `tests/test_wording_scan.py`). It
     renders every letter variant for every house of the current `build/`
     (initial and update notification, reminder, acknowledgement with the
     three text types, "no comment", a late too-long statement) and the
     card's reply copy, and checks the **filled-in** text: the T-051
     excluded words and characters; a grade without "provizorie" or without
     its certainty in the line; a value in p.p. without an interval, "≈" or
     the no-interval wording; an e-mail address or a Romanian phone number;
     an unfilled placeholder, `None` or `nan`; a `{n:de}` with no noun after
     it. The templates are scanned too, with placeholders removed. The check
     words come from the site locale (`grade.label`, `states.certainty_*`),
     so they follow the copy. A source is a function yielding texts
     (`SOURCES`), so stage 2 adds pages, images and exports without a new
     command. A command rather than only a test, so T-059 and the deploy can
     run it on a given build; the test runs it on the real pipeline output.
     The rendered notification and reminder are byte-identical to the
     `reply-notice` dry run (checked for the four houses).
  2. **The reviewer (point d): `gpt-6.1-sol`**, a different model family
     from the letters' author and this agent (`claude-opus`). Inputs: only
     the rendered letters of the four houses, the copy guidelines, ADR-0003,
     ADR-0010 and a brief (six categories, severity, exact text, suggested
     fix), in a folder outside the repository; it was told to open nothing
     else and to follow no link. Three rounds: the full texts (26 findings),
     the changed texts (verdicts and 2 new findings), and the last changed
     lines (confirmation, no new finding), so that the reviewed commit is
     the commit of the final texts.
  3. **What was fixed and what went to the owner.** A finding was fixed when
     the letter could say what the procedure already does, or with a small
     clarification of the procedure (RIGHT_OF_REPLY.md updated: pinned data
     link, access help, extension until the deadline inclusive, wider
     correction, only the marked statement published, edited text sent
     before publication). A finding that needs a new commitment of the
     project (a date for publishing a late reply, settling corrections
     before launch, a time to check an edited statement) went to the owner
     as an open question with a recommended default, and to the risk
     register. Findings against owner decisions (materiality by category,
     PR #60) or the T-053 slot spec were rejected with that reason.
  4. **Code beside the copy**, needed by the fixes: a grade note per state
     (Verifield has no grade), the number of elections in the grade line,
     the data and spec links at the commit of `data_version` (`main` moves
     during the 14 days: T-068 adds Verifield polls in parallel), and the
     acknowledgement refusing `no_comment` with another type.
  5. **The review mark.** `reviewed_commit = "c03b5e6"`, the commit of the
     texts the reviewer read last (round 3); later commits change no text.
     The code did not compare the reviewed commit with the texts, so a
     `reviewed_digest` was added: the SHA-256 of `letters_ro.toml` without
     `[review]` plus the site locale strings a letter quotes
     (`Letters.texts_digest`). `Letters.reviewed` needs status "passed" and
     a matching digest, so a changed text blocks `reply-notice --record` and
     fails `test_letters_are_marked_for_the_t054_review`. A digest rather
     than a git comparison, so it holds without git history; the digest is
     the same at `c03b5e6` and at the marking commit (checked with
     `git show`).
- 2026-12-02 (agent), **scan and review results:** the scan found one
  problem itself ("peste limita de 300 de.", fixed `1c725b0`); the agent's
  own reading one (`reply.no_text`); the reviewer 26 + 2. Final scan: 30
  texts (28 filled in, 2 templates), 0 issues. Every finding is fixed,
  rejected with a reason, or in `docs/legal/risk-register.md` (stage-1 part,
  R-S1-01 to R-S1-09); details in `docs/legal/adversarial-review.md`.
  **Next steps (stage 2, new branch once T-055 to T-058 are merged):**
  1. Extend `sondaje wording-scan` with the public-mode pages (text,
     `og:title`, `og:description`), captions, CSV headers and caveat
     columns, image text (T-055) and exports (T-056); run it in CI.
  2. The checklist per page type and image type (point b), in this Log.
  3. The full risk register (point c), including a mitigation or the owner's
     acceptance for R-S1-01 to R-S1-09.
  4. The adversarial review of the pages, images, exports, the journalist
     page and the privacy note, by a model that wrote none of that copy.
  5. Review the card's `[reply]` copy again with the pages, and
     `grade.reply_line` / `site.right_of_reply_public` (R-S1-07).
  6. The sign-off record (point e).
  7. If the owner's answers to Q1 to Q3 change a letter: a short stage-1
     round on the changed sentences first (the digest enforces it).
- 2026-12-02 (coordinator): stage 1 review passed (865 passed; ruff, format,
  `validate --against main` 0 errors; `wording-scan` after `pipeline`: 30
  texts, 0 issues), also on a throw-away merge with T-068. Spot check:
  finding 3's fixed sentence is in `[notification] body`; `[review]` holds
  status "passed", the commit and the digest.
- 2026-12-02 (coordinator), **owner decisions on PR #63 (Q1 to Q3):** a
  statement received after the deadline is published within 7 days of
  receipt; every correction and objection received on time is settled before
  launch; a house has 3 working days (unless it confirms sooner) to check its
  statement after personal data is removed. These commitments go into the
  letters and RIGHT_OF_REPLY.md in a short **stage 1b** (same reviewer model,
  gpt-6.1-sol, on the changed sentences; the digest enforces it), before any
  notice goes out. Risks R-S1-04, R-S1-05 and R-S1-08 are then mitigated.
- 2026-12-07 (agent): **stage 1b started** on
  `task/T-054-stage1b-letters`, branched from `origin/main` (`91137fc`).
  **Next steps:** the three commitments in the letters and RIGHT_OF_REPLY.md;
  the scan; the review of the changed sentences (gpt-6.1-sol); the mark.
- 2026-12-07 (agent), **stage 1b done:**
  1. **What changed.** `letters_ro.toml`: `[notification] body` (the
     paragraph on edits, Q3; the late-reply paragraph, Q1; a "Ce urmează"
     bullet, Q2), `[acknowledgement] statement` (Q3), `statement_too_long`
     (the shortened version is acknowledged), `closing_open` (Q2),
     `closing_late` (Q1, Q3, and late corrections and objections are not
     covered by Q2). The numbers come from two new parameters,
     `sondaje.replies.LATE_STATEMENT_DAYS = 7` and
     `EDIT_CHECK_WORKING_DAYS = 3`, through the placeholders `late_days` and
     `check_days` (copy-guidelines §1: no typed numbers). The reminder does
     not mention publication times and did not change; neither did the card
     copy (`[reply]` says "conform procedurii", with no time).
     RIGHT_OF_REPLY.md v1.2: §2, §3, §5.1 point 5, §5.2, §5.3, §11, changelog.
  2. **Choices made in writing the commitments** (the owner confirms them,
     questions B1, B2, B4 below):
     - Q1 before the launch: the late statement is added to the **preview**
       within the 7 days and goes public with the results, so the results are
       never public without it (nothing is public before the launch).
     - Q1 clock: from the receipt of the version to publish (a shortened text
       or the link for a statement over 300 words; the agreed text or a new
       version after a disputed edit).
     - Q1 and Q3 together: the 3 working days are never shortened; the owner
       sends the edited text by the next working day, so they normally end
       within the 7 days; if not (public holidays), the statement is added at
       the latest the day after the check ends. The letters say so.
     - Q2 covers an extended deadline, and means "before the results are
       published": the launch for the first notice, the deploy of the changed
       findings for an update notice after the launch (the letter template is
       shared by both). Late replies are told the commitment does not cover
       them.
     - Q3: the 3 working days start when the edited text is sent; a disputed
       edit is not published while it is discussed.
  3. **Review** (`docs/legal/adversarial-review.md`, Stage 1b): `gpt-6.1-sol`,
     four rounds on the changed sentences rendered for the four houses, plus
     the procedure's changed paragraphs (needed for the new category, the
     consistency of the commitments). Round 1: 8 findings (2 high: Q1 slipping
     to the launch; Q1 vs Q3 over holidays); round 2: 5 new (N1–N5); round 3:
     N2 partly; round 4: resolved, no new finding. All fixed except finding 7
     (the existing "declines for another reason" clause of §5.3): rejected
     for stage 1b, risk R-S1-10, owner question B3. Categories 1 to 4
     (accusatory readings, uncertainty, privacy, copyright): no finding.
  4. **Scan:** `uv run sondaje wording-scan` after `uv run sondaje pipeline`:
     30 texts (28 filled in, 2 templates), 0 issues, after every change.
  5. **Mark:** `[review] status = "passed"`, `reviewed_on = "2026-12-07"`,
     `reviewed_commit = "9db6e0d"` (the texts of round 4), `reviewed_digest`
     of those texts; the marking commit changes no text. During the review
     the status was "pending", so no intermediate commit claimed a review.
  6. **Risk register:** R-S1-04, R-S1-05, R-S1-08 mitigated (with the
     commitment and where it is stated); R-S1-10 added.
  **Open questions for the owner** (each with a recommended default; a change
  to a letter needs another short review round, the digest enforces it):
  B1 confirm the Q1 details of point 2 (default: yes, as written); B2 Q2 for
  update notices after the launch (default: yes, before the deploy of the
  changed findings); B3 the grounds and timing for declining a statement
  (default in R-S1-10); B4 whether the launch waits for the 3-day check of a
  statement received in time (default: yes, so no card launches without its
  on-time statement).
  **Next steps (stage 2, new branch once T-055 to T-058 are merged):** items
  1 to 6 of the stage-1 list above; item 7 is done. Stage 2 also takes
  R-S1-10 (mitigation or owner acceptance).
- 2026-12-07 (coordinator): stage 1b review passed (890 passed; ruff,
  format, validate 0 errors; `pipeline` then `wording-scan`: 30 texts, 0
  issues; the review-mark test passes with the new digest). Spot check:
  `acknowledgement.closing_late` states the 7-day publication of a late
  statement.
- 2026-12-07 (coordinator), **owner decisions on PR #66 (B1 to B4), all as
  recommended, so the letters stay as reviewed:** B1 the Q1 details are
  confirmed as written; B2 after launch, corrections and objections to an
  update notice are settled before the deploy that publishes the changed
  findings; B3 a statement is declined only if it does not reply to the
  findings, and the house is told within the publication time (R-S1-10:
  stage 2 records this as the mitigation); B4 the launch waits for the
  3-day check of a statement received in time.

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

### Stage 1 outcome (2026-12-02; the task stays `in-progress`)
**Delivered:** the right-of-reply letters pass the wording scan and the
adversarial review, with the findings applied; `letters_ro.toml [review]
status = "passed"`.
- **Scan:** `uv run sondaje wording-scan` (`src/sondaje/wording_scan.py`,
  registered in `cli.py`; `tests/test_wording_scan.py`, 11 tests). Final
  result on the real build: 30 texts (28 filled in for the four houses, 2
  template files), 0 issues.
- **Review:** `docs/legal/adversarial-review.md` (reviewer `gpt-6.1-sol`,
  three rounds, 26 + 2 findings plus one scan and one own finding, each
  fixed, rejected with a reason, or in the register);
  `docs/legal/risk-register.md` (stage-1 part, R-S1-01 to R-S1-09).
- **Letters** (`letters_ro.toml`) and card copy (`ro.toml [reply]`: `open`,
  `no_reply`, `no_text`) changed; `letters.py`: grade note per state,
  elections count in the grade line, links at the notified commit,
  `no_comment` alone, `reviewed_digest`; `docs/RIGHT_OF_REPLY.md` follows
  (v1.1, changelog); `tests/test_replies.py` adjusted and extended.
- **Checks:** `uv sync`; `uv run pytest` 865 passed; `uv run ruff check .`
  clean; `uv run ruff format --check .` clean; `uv run sondaje validate` 0
  errors, 103 warnings (all pre-existing); `validate --against origin/main`
  0 errors.
- **Key commits:** `7c50076` (start), `1c725b0` (scan; dangling "de"),
  `4b6da89` (round-1 fixes), `c03b5e6` (round-2 fixes; the reviewed texts),
  `fd7cb9b` (review digest), `ffe86ca` (review record and risk entries),
  `3cb92e4` (review mark), and the Log/Outcome commit.
- **Open questions for the owner** (each changes a letter only if the owner
  chooses it; a changed sentence then gets a short stage-1 round):
  Q1 a date for publishing a late statement (default: within 7 days of
  receipt); Q2 settle corrections and objections received in time before
  launch (default: yes); Q3 time to check an edited statement (default: 3
  working days unless the house confirms earlier).
- **Known limitations:** the scan covers the letters and the card's reply
  copy only (pages, images, exports are stage 2); its uncertainty check is
  line-based and its contact check knows e-mail addresses and Romanian
  phone numbers only; the digest covers the letters, not the card's
  `[reply]` copy (reviewed again with the pages in stage 2). No text is
  "legally safe": the register lists risks, not legal conclusions.

---
id: T-054
title: "Pre-launch wording and risk review: automated scan, checklists, risk register, adversarial review, owner sign-off"
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-051, T-053, T-055, T-056, T-057, T-058]
owner: agent (claude-opus)
branch: task/T-054-stage1-letters
methodology: []
created: 2026-12-02
updated: 2026-12-02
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
- [ ] Stage 1: the right-of-reply texts pass the scan and the adversarial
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

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

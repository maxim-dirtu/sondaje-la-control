---
id: T-054
title: Legal and wording review before launch (review pack for a lawyer)
status: todo            # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-051, T-053, T-055, T-056, T-057, T-058]
owner: null
branch: null
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
Every public text and image is checked against the project's wording rules,
and the legal risks are listed with the mitigation for each. The owner gets a
review pack that a Romanian lawyer can read in one sitting. The lawyer's
findings are applied before launch, and the sign-off is recorded.

## Context
- **Owner decision (2026-12-02):** this task prepares a risk register and a
  checklist. A Romanian lawyer, arranged by the owner, reviews them before
  launch. **The agent gives no legal advice.** It finds, documents and fixes
  wording; the lawyer judges the legal risk.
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
  (IP addresses?). The review pack includes it, and the contact arrangements
  of T-057.
- Depends on T-055, T-056, T-057 and T-058 (changed from the first plan,
  coordinator, 2026-12-02), because the review must cover share images,
  captions, exports, reuse terms and the privacy note (ADR-0013 point 7).

## Scope
**In:**
- **An automated scan of every generated text:**
  - pages in public mode, `og:title` and `og:description`, captions, CSV
    headers and caveat columns, image text (from the templates and values);
  - checked against the excluded-words file, and for statements without
    their uncertainty or provisional label;
  - a script or test kept in the repository so that T-059 and later updates
    rerun it.
- **A manual review** of each page type and each image type against a
  checklist:
  - every claim traceable to a `build/` value;
  - uncertainty and "provizorie" next to the claim;
  - no motive, and no party named in a card's first line (ADR-0010);
  - the comparison baseline stated;
  - the source link present.
- **`docs/legal/risk-register.md` (in English):** each risk, with its
  likelihood and impact as judged by the team, the mitigation in place, and
  the open question for the lawyer. Risks to cover at least:
  - defamation or reputational harm to the companies, and to named persons
    if any;
  - errors in the data;
  - copyright of the linked and archived documents;
  - trademarks (pollster names and logos: do not use logos);
  - personal data (GDPR: host logs, any contact form or email; the reply
    record);
  - reuse of our graphics out of context;
  - the right-of-reply texts;
  - election-period rules, if any apply to publishing poll analyses (a
    question for the lawyer).
- **`docs/legal/review-pack.md`:** what the site is, sample pages
  (screenshots or the preview URL), the texts of T-053 and T-057, the
  licences, the register, and the questions for the lawyer. It must be
  readable without the repository.
- Fixes to wording found by the scan or the review, in the locale files
  (under T-051's rules).
- After the lawyer's review: the findings recorded in the Log (summary, date;
  no privileged details if the owner prefers), the changes applied, and the
  sign-off recorded. The record names the reviewed release: the commit and
  `data_version` of the pack. T-059 launches that release, or one whose
  differences are listed and judged not material.

**Out:**
- Legal advice, or any statement that the site is "legally safe".
- Changes to metrics. A finding that a number misleads goes to Follow-ups.
- Sending the pack to the lawyer, or paying (the owner's).

## Decisions the task must make and log
1. **The checklist items** and how each is checked (automated or manual).
2. **How the lawyer's findings are recorded** in a public repository (summary
   level; the owner decides).
3. **Whether anything must be withheld at launch** pending the lawyer (for
   example share images of grades), with a recommended default.

## Acceptance criteria
- [ ] The automated scan runs in CI or as a test, and passes on the public-mode
      build.
- [ ] Every page type and image type has a completed checklist in the Log.
- [ ] `docs/legal/risk-register.md` and `docs/legal/review-pack.md` exist and
      cover the risks listed in Scope.
- [ ] The task stays in `review` until the owner reports the lawyer's review.
      Then the findings are applied, and the sign-off date is in the Log.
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

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

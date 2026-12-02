---
id: T-051
title: Romanian copy guidelines, reviewed site copy and the public methodology page
status: in-progress     # todo | in-progress | review | done | blocked | dropped
phase: 5
depends_on: [T-043]
owner: agent (claude-opus)
branch: task/T-051-romanian-copy
methodology: []
created: 2026-12-02
updated: 2026-12-02
---

## Goal
One set of Romanian writing rules for the public site. Every string of the site
is reviewed against them, and the methodology page ("Cum măsurăm") explains
every number on the site in plain Romanian. A general reader can follow it,
and nothing in it reads as an accusation.

## Context
- **Where the copy is.** `src/sondaje/site/locale/ro.toml` (about 870 lines,
  40 sections) holds every Romanian string. Most were written as drafts by
  the agents of T-030 to T-046, each asking for this review:
  - `[grade]`, `[component]`, `[reason]`, `[explain]` and `[pooled]` (T-045);
  - `[behaviour]` (T-046; the word "semnal" was kept for the internal
    prototype by the owner on 2026-12-02, and the public term is decided
    here);
  - the draft UI labels, preview titles and captions of
    [sharing.md §13](../docs/ux/sharing.md). They predate ADR-0016: the
    single-finding and card copy is peer-relative ("media celorlalte
    institute"). Rewrite it result-first, and give T-055 one wording per
    metric (its reference, and its uncertainty or the "no interval"
    state).
  The methodology page is `templates/methodology.html.j2` with the
  `[methodology]` section; T-045 and T-046 added entries for M-3.3, M-3.4,
  M-4.4 and M-5.1 to M-5.5.
- **Rules that bind:**
  - [ADR-0003](../docs/decisions/0003-neutral-language.md) (neutral language)
    and visual-language §8 (excluded words);
  - [ADR-0008](../docs/decisions/0008-product-positioning.md) (explain simply
    to the general public: the top priority);
  - [ADR-0010](../docs/decisions/0010-grades-and-card-framing.md)
    ("provizorie", "fără notă deocamdată", the balanced card lead);
  - [ADR-0016](../docs/decisions/0016-official-result-as-primary-reference.md)
    (the official result first);
  - [ADR-0002](../docs/decisions/0002-language-policy.md) (Romanian only in
    locale and content files).
- **Owner decision Q4 (2026-12-02):** grades are published by name at launch,
  labelled provisional, after the right of reply. The public copy therefore
  needs the grade wording for the public mode (no "uz intern"), next to the
  pre-launch wording that stays.
- **Open items handed to this task:**
  - a short label for pooled identities ("AUR, cu George Simion",
    T-045 Follow-ups);
  - the public word for a herding or convergence flag (T-046);
  - the D-7 caveat and the `insufficient_data` reasons in plain words.
- **Who reviews:** the owner is a native speaker and reviews a sample before
  this task is done. The legal reading is T-054.
- Read first: the ADRs above, [visual-language.md](../docs/ux/visual-language.md)
  §8, [storyboard.md](../docs/ux/storyboard.md) §0 (the reader),
  [prototype.md](../docs/ux/prototype.md), [METHODOLOGY.md](../docs/METHODOLOGY.md)
  (to explain it correctly, not to change it), and the tests
  `test_locale_uses_neutral_language` and
  `test_pages_use_neutral_language_and_no_fiction_banner` in `tests/test_site.py`.

## Scope
**In:**
- `docs/ux/copy-guidelines.md` (new; in English, with Romanian examples):
  - the reader and the reading level, and the form of address;
  - a glossary: one Romanian term per concept, matched to the METHODOLOGY
    IDs (for example eroare, abatere, efect de casă, greșeala comună,
    interval, provizoriu, certitudine, "date insuficiente");
  - how to state uncertainty and preliminary results;
  - numbers and units (decimal comma, "p.p.", dates, rounding as stored);
  - names of houses, parties and candidates;
  - the excluded words and why;
  - grade wording in pre-launch and public mode;
  - a checklist for new strings.
- `src/sondaje/site/locale/ro.toml` and any new content file under `locale/`:
  every string reviewed and rewritten where needed. Keys stay stable unless a
  template is changed with them.
- `templates/methodology.html.j2` and the `[methodology]` copy: the public
  "Cum măsurăm" page, layered:
  - a plain summary;
  - one section per number the site shows (what it measures, how to read it,
    its limits);
  - a link to the exact METHODOLOGY section;
  - the data sources and the update policy (a short paragraph that T-057
    extends).
- **A shared list of excluded words** (Romanian and English) in one file that
  the two site tests read. T-050 and T-055 reuse it for CI scans of
  generated text. Extend the two neutral-language tests to use it.
- `docs/ux/sharing.md` §13: replace the drafts with the reviewed copy, or
  point to the locale keys.
- Small template edits needed by the copy (a new key, a reordered sentence).
  No layout redesign.

**Out:**
- The "Pentru jurnaliști" page (T-057), the right-of-reply texts (T-053), the
  legal review (T-054), and share images (T-055).
- Any change to a number, a status or a metric. If the copy reveals a
  misleading number, raise it under Follow-ups.
- English UI copy (there is none).

## Decisions the task must make and log
1. **Form of address and register:** impersonal, "dumneavoastră" or "tu",
   with examples.
2. **Glossary choices,** especially: house effect (keep "efect de casă" and
   explain it, or use a plainer phrase), common miss, provisional,
   certainty, and the flag term (replace "semnal"?).
3. **Grade wording:**
   - pre-launch: "provizorie", certainty and "uz intern";
   - public mode (Q4): "provizorie" and certainty, plus a short line that
     the house had a right of reply (link slot for T-053);
   - "fără notă deocamdată" and its reason.
4. **The pooled-identity label** (T-045) and how an annulled election
   (`pres-2024-r1`, T-061) is named, if it enters the site later.
5. **The structure of the methodology page,** and how deep it goes before
   linking to METHODOLOGY.md.

## Acceptance criteria
- [ ] `docs/ux/copy-guidelines.md` exists with the parts listed in Scope.
- [ ] Every section of `ro.toml` is reviewed. The Log lists the sections
      rewritten and the terms changed (old → new).
- [ ] The methodology page covers every number and flag shown on the site
      (accuracy, deviation from the result, campaign verdicts, common miss,
      house effects, pooled `m`, convergence, herding, the grade and its
      components), each with its limits, and links to METHODOLOGY.
- [ ] One excluded-words file is read by both neutral-language tests, and
      every string passes.
- [ ] No Romanian string in Python or templates (the existing check passes).
- [ ] The owner has reviewed a sample (home, one pollster card, the grade
      block, the methodology page) and the changes asked for are applied.
      The coordinator collects the review in one form.
- [ ] `uv run sondaje site` builds; all internal links resolve; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5. Owner
  decisions that shape it: Q4 (grades by name at launch, provisional, after
  the right of reply) and "semnal" kept only for the internal prototype (T-046).

## Outcome
Filled in when the task moves to `review`: what was delivered, key commits,
known limitations.

---
id: T-051
title: Romanian copy guidelines, reviewed site copy and the public methodology page
status: done            # todo | in-progress | review | done | blocked | dropped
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
- [x] `docs/ux/copy-guidelines.md` exists with the parts listed in Scope.
- [x] Every section of `ro.toml` is reviewed. The Log lists the sections
      rewritten and the terms changed (old → new).
- [x] The methodology page covers every number and flag shown on the site
      (accuracy, deviation from the result, campaign verdicts, common miss,
      house effects, pooled `m`, convergence, herding, the grade and its
      components), each with its limits, and links to METHODOLOGY.
- [x] One excluded-words file is read by both neutral-language tests, and
      every string passes.
- [x] No Romanian string in Python or templates (the existing check passes).
- [ ] The owner has reviewed a sample (home, one pollster card, the grade
      block, the methodology page) and the changes asked for are applied.
      The coordinator collects the review in one form. *(Pending: the sample
      is listed in Outcome; the agent cannot reach the owner.)*
- [x] `uv run sondaje site` builds; all internal links resolve; `uv run pytest`,
      `uv run ruff check .`, `uv run ruff format --check .` and
      `uv run sondaje validate` pass.

## Follow-ups
Work discovered during the task, proposed for the coordinator to assign IDs.
- **T-052 (modes):** wire the two sets of keys by `--mode`. Pre-launch:
  `site.prelaunch_banner`, `site.right_of_reply`, `grade.internal`,
  `grade.internal_title`, `grade.internal_long`; the production placeholder
  `site.placeholder_title` / `site.placeholder_body`. Public: no banner,
  `site.right_of_reply_public` + `site.right_of_reply_link`,
  `grade.public_title`, `grade.public_long`, `grade.reply_line` +
  `grade.reply_link` (T-053's record). `site.data_date` is ready for the
  `data_date` of ADR-0019 D3.
- **T-055:** build on `[preview]`, `[caption]`, `[caveat_band]` (one wording
  per metric in sharing.md §13.3); §8.3's single-finding headline and §11's
  "grades are not shared until Q4" still predate ADR-0016 and Q4.
- **The task that brings `pres-2024-r1` into the analysis (ADR-0020):** use
  `election_names.presidential_annulled`, `election_short.presidential_annulled`,
  `caveat_band.annulled` and `methodology.s_elections_body_split` (they exist,
  unused, because `prep` carries no status yet).
- **One list everywhere:** `report.BANNED_WORDS` / `BANNED_JUDGEMENTS`
  (`src/sondaje/report.py`) and `FORBIDDEN` in
  `tests/test_metrics_accuracy_campaign.py` duplicate part of the file; point
  them to `sondaje.wording.load().scan(text, langs=("en",))` (out of this
  Scope: report code).
- **A scan command for T-054:** `sondaje scan-wording <dir>` over built pages,
  letters, CSV headers and image text, reusing `sondaje.wording`.
- **Affiliation dates:** `explain.affiliation_since` shows the stored ISO
  month ("din 2025-03"); format it as "din mar. 2025" in `trust_view.py`.
- **Mock-ups** (`docs/ux/mockups/*.html`) still show "sondaje neobișnuit de
  stabile" and "semnalat"; they are superseded and not redone.

## Log
Dated entries: decisions, dead ends, sources, data discrepancies.
- 2026-12-02 (coordinator): task file written for the start of Phase 5. Owner
  decisions that shape it: Q4 (grades by name at launch, provisional, after
  the right of reply) and "semnal" kept only for the internal prototype (T-046).
- 2026-12-02 (T-051 agent, claude-opus): picked up; worktree
  `E:\Projects\sondaje-wt\T-051`, branch `task/T-051-romanian-copy` from
  `origin/main` 4bd34d9.
- 2026-12-02: **the excluded-words file.** `src/sondaje/excluded_words.toml`
  (package data, so the installed CLI and CI can read it), read by
  `sondaje.wording` (`load()`, `scan(text, langs, html=, placeholders=)`,
  `describe()`). Terms carry a `match` mode (`stem`, `word`, `phrase`), a
  language (`ro`, `en`, `any`), a category (`intent`, `deception`,
  `judgement`) and the reason with what to write instead; `[[character]]`
  lists ş Ş ţ Ţ (cedilla, ADR-0019 D6 / T-050 follow-up) and ã Ã; `[[allowed]]`
  lists "intenția de vot" and its forms (the standard term for voting
  intention). Word boundaries are letters, diacritics included, so "minte"
  no longer needs the trailing-space hack and "aminte"/"înainte" pass. The
  old lists of `tests/test_site.py` (`BANNED_RO`, `BANNED_GRADE`, and
  `report.BANNED_WORDS` imported there) are all in the file. The locale test
  now scans every string value of every `locale/*.toml` (parsed, not the raw
  file), the pages test every generated page.
- 2026-12-02: **quoted titles.** The first page scan found "favoritul" and
  "Intenția de vot" on 60+ pages: they are third-party document titles in
  the source popovers and on `/surse/`. Data is never rewritten (AGENTS §6),
  so titles are now wrapped in `<cite>` (`pages.SourceLinks._documents`,
  `sources.html.j2`) and an HTML scan leaves `<cite>` out; our own copy is
  never put in `<cite>`. "Intenția de vot" is also an allowed phrase.
- 2026-12-02: **Romanian counts.** Strings such as "Alte 55 perechi" were
  ungrammatical (Romanian needs "de" from 20 up). `Locale.__call__` now wraps
  integer values so that `{n:de}` in a locale string adds "de" when needed
  (the rule of `Locale.count`, now `fmt.needs_de`); used in 41 strings.
- **Decisions (Decisions the task must make):**
  1. **Form of address:** findings impersonal (the polls or the house are the
     subject); the project speaks as "noi" about its method; instructions to
     the reader use "dumneavoastră" (polite plural imperative, "Apăsați");
     reading-help headings are the reader's question ("Cum citesc…?"); never
     "tu". Reason: the prototype already used this mix, and it keeps findings
     free of an actor (copy-guidelines §2).
  2. **Glossary:** (a) house effect: the phrase "abatere față de celelalte
     institute" everywhere, "efect de casă" named once, defined, on the
     methodology page (the URLs use `/efecte-de-casa/`); "efect de institut"
     dropped (an invented term). (b) common miss: "greșeala comună" kept
     (plain, ADR-0016's own words). (c) provisional: "provizorie" for a grade
     only, "preliminar" for results (ADR-0010 vs ADR-0007). (d) certainty:
     "certitudine scăzută / medie / ridicată" kept. (e) **flag: "semnal" →
     "tipar"** ("tipar găsit" / "fără tipar"): "semnal" reads as an alarm;
     "tipar" is descriptive and matches the copy's own sentence "un semnal
     descrie un tipar". Applied everywhere, since the prototype is now the
     pre-launch preview. (f) herding: "sondaje neobișnuit de stabile" →
     "variație mai mică decât cea așteptată" ("neobișnuit" hints at
     suspicion). (g) "Fără notă încă" → "Fără notă deocamdată" (ADR-0010's
     wording).
  3. **Grade wording:** pre-launch: "Notă provizorie C", the certainty, the
     tag "uz intern", callout "Previzualizare internă" (`grade.internal*`);
     public: the same label and certainty, callout `grade.public_title` /
     `public_long`, and `grade.reply_line` ("Înainte de publicare, {name} a
     primit aceste rezultate și a avut drept la replică.") with the link slot
     `grade.reply_link` for T-053. "Fără notă deocamdată" with its reason
     (`states.no_grade_reason` restructured as "O notă cere sondaje finale la
     cel puțin 3 alegeri. Alegeri cu sondaj final pentru {name}: {n}." to
     avoid number agreement). The banner `site.prelaunch_banner`
     ("Previzualizare internă, nepublică. Nu distribuiți această pagină.
     …") replaces `site.prototype_bar` (the template changed with it); the
     production placeholder is `site.placeholder_title` / `placeholder_body`
     ("În curând"). T-052 switches between the two sets by mode.
  4. **Pooled identity label:** "{partid} / {candidat}", e.g. "AUR / George
     Simion" (`pooled.via`; was "AUR (cu George Simion)"): the usual press
     form, explained on the methodology page and in the pooled table's help.
     **Annulled round:** "Prezidențiale 2024, turul 1 (anulat)"
     (`election_names.presidential_annulled`, `election_short.…`), the
     notice line `caveat_band.annulled`, and
     `methodology.s_elections_body_split` for the two election lists of
     ADR-0020; none is used yet (no status in `prep`), the later task wires
     them.
  5. **Methodology page:** question and answer; "Pe scurt" (six sentences);
     five parts in ADR-0016 order (against the result; context against the
     other houses; the grade; certainty; data), 25 sections, each with a
     body (what and how to read, with the stored parameters), "Limite:", and
     links to the exact METHODOLOGY.md headings on the public repository
     (`routes.SPEC_URL`, `SPEC_HEADINGS`, `methodology_spec`; a test checks
     every slug against the headings). Depth: every rule and threshold a
     reader needs to reproduce a verdict, flag or grade; no formula, no edge
     case. New sections: the comparison base (M-1.1, M-1.2, M-1.4, M-1.5),
     indice B (M-2.4), the sampling margin (M-4.1), the tests p/q (M-4.2,
     M-4.3, M-4.5), sensitivity analysis, the elections that count (M-1.6;
     room for ADR-0020); the relative accuracy column (M-2.6) is explained in
     the comparison section. Every M-ID a section covers gets an anchor, and
     a test checks that every `/metodologie/#…` link of the site lands on one.
- 2026-12-02: **sections of `ro.toml` reviewed:** all 40 (plus 5 new:
  `[share]`, `[reuse]`, `[caveat_band]`, `[preview]`, `[caption]`). Rewritten
  (143 strings changed, 139 added, 1 removed): `[site]`, `[home]`,
  `[leaderboard]`, `[pollster]`, `[states]`, `[verdict]` (new `line_*`
  keys: the per-party lines of the card no longer repeat the party, "George
  Simion a pus constant George Simion…" → "George Simion constant mai jos
  decât rezultatul (−7,5 p.p. în medie)"), `[election]`, `[heatmap]`,
  `[behaviour]` (30 strings), `[methodology]` (rewritten and extended),
  `[grade]`, `[component]`, `[reason]`, `[explain]`, `[pooled]`; small edits
  in `[common]`, `[takeaway]`, `[verification]`, `[after_vote]`,
  `[popover]`, `[accuracy]`, `[preliminary]`, `[caveat]`, `[elections]`,
  `[finding]`, `[timeline]`, `[sources]`. Unchanged: `[nav]`,
  `[election_names]`/`[election_short]` (only additions), `[exclusion]`,
  `[poll_status]`, `[grid]`, `[final]`, `[common_miss]`, `[timeline_rf]`,
  `[campaigns]`, `[inventory_status]`, `[scope]`, `[pollsters]`.
- **Terms changed (old → new):** "Sondaje la control" → "Sondaje la Control"
  (Q1 working name); "semnal" / "fără semnal" → "tipar găsit" / "fără
  tipar"; "sondaje neobișnuit de stabile" → "variație mai mică decât cea
  așteptată"; "Fără notă încă" → "Fără notă deocamdată"; "efect de
  institut" → "abatere față de celelalte institute" (+ "efect de casă" once);
  "setul comun" → "aceleași partide" (labels; "setul comun, M-2.8" kept in
  the accuracy caption); "Alții (comun)" → "Alții"; "uz intern" removed from
  the result copy (home, leaderboard), kept as the grade tag of the
  pre-launch mode; "Relații înregistrate … nu punctate" → "Legături
  înregistrate, cu sursa lor; sunt arătate, dar nu intră în notă";
  "unități evaluabile" → "partide verificabile" / "combinații
  institut–partid–alegere"; "verificările de potrivire" → "verificările de
  calcul"; "Prototip" (home eyebrow) → "Pe scurt"; "Ecrane" → "Pagini";
  "subestimează / supraestimează" (target plot axis) → "sub rezultat / peste
  rezultat"; "t-test" → "Testul t"; "zgomot de eșantionare" → "ține de
  eșantionare"; "Ce nu spunem" gains "nici despre cât de aproape vor fi
  sondajele lui viitoare"; "(I-013)" and "docs/METHODOLOGY.md" removed from
  public text.
- 2026-12-02: `docs/ux/sharing.md` §13 now lists the locale keys (the Romanian
  text is only in `ro.toml`), with one wording per metric for T-055 (§13.3);
  §7 examples, §10.2 and the changelog aligned. `visual-language.md` §8 points
  to the guidelines; `prototype.md` updated (flag term, methodology anchors).

### Next steps (updated with each commit)
1. Done: guidelines, excluded-words file and scan, every locale section,
   the methodology page, sharing.md section 13; full checks pass.
2. Waiting: the owner's review of the sample (Outcome); apply the changes the
   coordinator collects, on this branch.
- 2026-12-02 (coordinator): review passed. Checks rerun (806 passed; ruff,
  format, validate 0 errors), also on a throw-away merge with T-066.
  Spot check: `verdict.line_constant_below` renders on
  `/institute/atlasintel/` as "George Simion constant mai jos decât
  rezultatul (−7,5 p.p. în medie)"; `/institute/verifield/` shows "Fără notă
  deocamdată". The owner's review of the sample pages is asked with the PR.
- 2026-12-02 (coordinator), **owner decisions on PR #58:** the sample pages
  (`/`, `/institute/atlasintel/#nota`, `/institute/verifield/`,
  `/metodologie/`) are reviewed and accepted. Terms as recommended: "tipar
  găsit" / "fără tipar" for flags; "abatere față de celelalte institute", with
  "efect de casă" defined once; "AUR / George Simion" for the pooled label;
  "variație mai mică decât cea așteptată" for herding; "a pus constant … mai
  jos" kept without "pe" (no gender in the registry); methodology links point
  to `main`.

## Outcome
**Status: review** (the owner's sample review is still to come; see below).

- **Delivered:**
  - `docs/ux/copy-guidelines.md`: the reader and the form of address, a
    glossary of 30 concepts tied to METHODOLOGY IDs, numbers and dates,
    uncertainty and missing data, the excluded words, names (pooled label,
    annulled round), grade wording in both modes, the methodology page
    structure, a checklist for new strings.
  - `src/sondaje/excluded_words.toml` + `src/sondaje/wording.py`: one
    machine-readable list (46 terms, 6 characters including the cedilla
    forms, 6 allowed phrases) and a scanner; both neutral-language tests use
    it; `tests/test_wording.py`.
  - `ro.toml`: all 40 sections reviewed, 143 strings rewritten, 139 added
    (pre-launch / public grade and banner copy, `[share]`, `[reuse]`,
    `[caveat_band]`, `[preview]`, `[caption]`, the methodology page),
    `{n:de}` for Romanian counts.
  - The "Cum măsurăm" page: summary, five parts, 25 sections with limits
    and links to the exact METHODOLOGY.md headings; tests for the spec
    anchors and for every `/metodologie/#…` link.
  - `docs/ux/sharing.md` §13 points to the keys; `visual-language.md` §8,
    `prototype.md` and `storyboard.md` aligned.
- **Key commits:** `T-051: one excluded-words file …` (74f617e),
  `T-051: copy guidelines, reviewed ro.toml, layered methodology page`
  (35ac62b), and the wording fixes and review commit after it.
- **Checks:** `uv run pytest` 806 passed; `uv run ruff check .` and
  `uv run ruff format --check .` clean; `uv run sondaje validate` 0 errors
  (103 existing warnings); `uv run sondaje site` writes 138 pages; the scan
  finds no excluded word on any page.
- **Owner review sample** (to collect in one form): home `/`, the AtlasIntel
  card `/institute/atlasintel/` (lead, verdict lines, behaviour block), the
  grade block on the same card (`#nota`) and Verifield's "Fără notă
  deocamdată" (`/institute/verifield/`), the methodology page
  `/metodologie/`.
- **Known limitations:** the mode switch is T-052's (both key sets exist);
  the share/preview keys are unused until T-055; the annulled-round keys are
  unused until `prep` carries `status`; "a pus constant {partid}" keeps the
  ADR-0016 form without "pe" for candidates (open question).

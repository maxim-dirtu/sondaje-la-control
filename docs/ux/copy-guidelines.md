# Romanian copy guidelines

**Status:** v1, T-051 (2026-12-02). Binding for every public Romanian string:
the site (`src/sondaje/site/locale/*.toml`), share previews and captions
(T-055), exports and the attribution string (T-056), the journalist page
(T-057), the privacy note (T-058) and the right-of-reply letters (T-053).
The legal and wording gate before launch is T-054; it checks copy against
this file and against the [excluded-words file](../../src/sondaje/excluded_words.toml).

Rules that this document applies:
[ADR-0002](../decisions/0002-language-policy.md) (Romanian only in locale and
content files), [ADR-0003](../decisions/0003-neutral-language.md) (neutral
language), [ADR-0007](../decisions/0007-mvp-scope.md) (preliminary results),
[ADR-0008](../decisions/0008-product-positioning.md) (explain simply),
[ADR-0010](../decisions/0010-grades-and-card-framing.md) (grades and the card
lead), [ADR-0013](../decisions/0013-distribution-and-reuse.md) (caveats
travel with the content),
[ADR-0016](../decisions/0016-official-result-as-primary-reference.md) (the
official result first), [ADR-0019](../decisions/0019-public-web-stack.md) D4
(pre-launch and public modes) and
[ADR-0020](../decisions/0020-annulled-election-in-analysis.md) (the annulled
round). Visual rules stay in [visual-language.md](visual-language.md); its
§8 now points here.

---

## 1. Where copy lives

- Every Romanian string is in `src/sondaje/site/locale/ro.toml` (or another
  file under `locale/`). Python and templates hold keys only; the test
  `test_ui_copy_lives_in_the_locale_file_only` fails on any Romanian
  diacritic in `src/sondaje/site/*.py` or a template.
- Keys are English identifiers grouped by page (`[pollster]`, `[methodology]`)
  or by concept (`[grade]`, `[verdict]`, `[caveat_band]`). A key keeps its
  name when its text changes; rename it only together with the template or
  code that uses it.
- Placeholders are `{name}` and are filled with values from `build/`. Never
  type a number into copy that the pipeline computes: a threshold, a count or
  a window comes in through a placeholder (for example `{window}`, `{min}`).
- `{n:de}` adds the Romanian linker "de" when the number needs it (see §4).
  It works only for whole numbers passed as integers.

## 2. The reader, the register and the form of address

**The reader** ([storyboard](storyboard.md) §0): someone who saw a poll in
the news and wonders whether to believe it. They know what a poll is, not
what a house effect or a credible interval is. Most arrive on a phone, from a
link to one pollster or one election.

**Reading level:** a general newspaper reader. One idea per sentence, about
25 words at most in a headline or a finding, no formula on a page (formulas
are in METHODOLOGY.md, linked from "Cum măsurăm"). A technical word is
allowed only if the glossary (§3) has it, and then the methodology page
explains it in plain words.

**Form of address (decision 1):**

| Who speaks or is addressed | Form | Example |
|---|---|---|
| A finding (what the numbers show) | Impersonal, third person; the subject is the polls, the house or the number | "Toate institutele au pus George Simion mai jos decât rezultatul, cu ~9,1 p.p." |
| The project describing its own method | First person plural ("noi"), present tense | "Comparăm fiecare sondaj cu rezultatul oficial." · "Nu completăm nicio valoare." |
| An instruction to the reader | Polite plural ("dumneavoastră"), imperative | "Apăsați pe o celulă pentru detalii." · "Copiați linkul de mai sus." |
| A reading-help heading | The reader's own question, first person singular | "Cum citesc graficul?" |
| A button or action label | Infinitive-like imperative of the 3rd person, as Romanian UIs do | "Distribuie", "Copiază linkul", "Folosește în articol" |

Never "tu" and never the familiar imperative in running text ("apasă",
"vezi"). Never "noi" in a finding: "am găsit că institutul X…" makes the
project the actor; write what the polls did.

## 3. Glossary: one Romanian term per concept

Use exactly these terms in every string. "Partid" in short counts and
labels covers candidates too; tables say "Partid / candidat".

| Concept (METHODOLOGY) | Romanian term | How to use it | Avoid |
|---|---|---|---|
| Pollster | **institut** (pl. institute); "institut de sondare" at first mention on long pages | "Institutele analizate" | "casă de sondare", "firmă" |
| Official result (M-1.4) | **rezultatul oficial** (AEP/BEC); **în țară** / **total (cu diaspora)** | Always the reference of a judgement (ADR-0016) | "realitatea", "adevărul" |
| Final poll (M-1.3) | **sondajul final**: the house's last poll in the last 28 days | "Ultimul sondaj" as a heading is fine | "ultimul sondaj" for a poll outside the window |
| Signed error of one poll (M-2.1, M-3.5 `e`) | **eroare** (final poll) / **abatere față de rezultat** (any poll), with sign | "+2,5 p.p. peste rezultat" | "greșeală" for one house |
| Mean absolute error (M-2.2, M-2.8) | **eroare medie** (pe aceleași partide) | Unsigned, never "±" | "precizie" |
| Log-odds index (M-2.4) | **indicele B** | Only in the leaderboard table and its help text | |
| Campaign verdict (M-3.5) | **a pus constant {partid} mai sus / mai jos decât rezultatul**, **aproape de rezultat**, **neclar**, **date insuficiente** (ADR-0016) | Below 3 p.p.: "puțin mai sus / mai jos" | "a favorizat", "a supraestimat intenționat" |
| Common miss (M-3.5 common, `γ` of M-4.4) | **greșeala comună** ("toate institutele au greșit în aceeași direcție") | Shown before any house's own deviation | "eroarea sistemului" |
| Pooled deviation (M-4.4 `m̄`) | **abaterea medie față de rezultat, pe toate alegerile** | Primary; with the 90% interval and P(direction) | |
| House's own part (M-4.4 `b`) | **partea proprie a institutului** / "fără greșeala comună" | Always labelled "context" | "înclinația reală" |
| House effect (M-2.5, M-3.2) | **abatere față de celelalte institute** (context). "Efect de casă" (house effect) is named once, on the methodology page, because the URLs use `/efecte-de-casa/` | Always with its reference ("față de media celorlalte institute") | "efect de institut", "abatere" without a reference |
| Relative accuracy (M-2.6) | **față de celelalte** (column), "eroarea medie minus mediana celorlalte" | Negative = closer | |
| Systematic deviation (ADR-0003) | **abatere sistematică**, **înclinație statistică** | With size and interval | see §6 |
| Interval (M-4, M-3.5, M-4.4) | **interval de 90%** | "interval de 90%: +1,2 … +4,8 p.p." | "interval probabil", "marjă" for an interval of a mean |
| Not distinguishable from zero | **nu se poate deosebi de zero**, prefix "≈" | | "nesemnificativ", "nul" |
| Sampling margin (M-4.1) | **marja de eroare** (a sondajului), **eroare de eșantionare** | 95% on the target plot | |
| Sensitivity range | **în analiza de sensibilitate: … ** | Never called an interval | "interval" |
| No interval yet | **fără interval de încredere încă** | | |
| Flag (M-3.3, M-3.4) | **tipar** ("tipar găsit", "fără tipar") (decision 2) | "Un tipar descrie sondajele, nu motivul lor." | "semnal", "alertă", "anomalie", "suspect" |
| Convergence (M-3.3) | **apropiere la final** | | "aliniere" |
| Herding (M-3.4) | **variație mai mică decât cea așteptată** | Explained as "au variat mai puțin decât permit eșantionarea și mișcarea celorlalte institute" | "herding", "turmă", "sondaje neobișnuit de stabile" |
| Grade (M-5.2) | **notă provizorie {X}** with **certitudine scăzută / medie / ridicată** | See §8 | "calificativ", "rating" |
| No grade (M-5.2, ADR-0010) | **fără notă deocamdată** | Always with its reason | "fără notă încă" (old prototype wording) |
| Provisional (ADR-0010) | **provizorie** (only for a grade) | | |
| Preliminary (ADR-0007) | **preliminar** (results, findings, tests) | "Rezultate preliminare" | "provizoriu" for a finding |
| Insufficient data | **date insuficiente** + the reason | Hatched, no number | "inexact", "lipsă de transparență" |
| Not computed yet | **indisponibil încă** | | |
| Media-only source | **verificare redusă** | | "neverificat" |
| Published after the vote (M-1.7) | **publicat după vot** | | |
| Others bucket (M-1.2) | **Alții** | Never gets a verdict | "Alții (comun)" |

**Decision 2 (the flag term):** "semnal" reads as an alarm and suggests that
something is wrong. "Tipar" (pattern) is descriptive and matches the
methodology's own reading of both checks ("a low ratio is descriptive").
"Semnal" was kept for the internal prototype only (owner, T-046); it is
replaced everywhere now, since the prototype is the pre-launch preview.

**House effect:** the plain phrase "abatere față de celelalte institute" is
the term on every page; "efect de casă" appears once, defined, on the
methodology page, so that a reader who sees the URL `/efecte-de-casa/` can
find it. It is a literal calque that Romanian readers do not know.

## 4. Numbers, units and dates

| Rule | Example | Where it is enforced |
|---|---|---|
| Decimal comma, thousands with a dot | `3,1` · `1.000 de respondenți` | `Locale.number` |
| Percentage points are "p.p."; "%" only for shares | `+2,5 p.p.` vs. `21,4%` | copy |
| Real minus sign (U+2212) and an explicit plus | `−2,9`, `+3,1` | `Locale.signed` |
| "≈" before a value whose interval includes zero | `≈ −1,4` | templates |
| Intervals: "…" in cells, "între … și …" in prose | `+1,2 … +4,8` · "între +1,2 și +4,8 p.p." | `common.interval` |
| "±" only for a real symmetric band, never for an average error | "±1, ±3 și ±5 puncte procentuale" | copy |
| Rounding as stored: one decimal for p.p. in prose and charts; two decimals for the mean error, the relative accuracy, the final-poll house effect and the score, as in `build/` and the report (T-030 Log), so a reader can check them; probabilities with two decimals (`0,99`) | `3,23 p.p.` · `−0,50 p.p.` · `66,25` | pipeline formatting |
| Dates: day, short month with a dot, year | `28 nov. 2024`; months `ian. feb. mar. apr. mai iun. iul. aug. sept. oct. nov. dec.` | `Locale.date` |
| Data date | "Date la 2 dec. 2026" (`site.data_date`, `caveat_band.data_date`) | copy |
| Counts with a noun: "de" from 20 up, and for round hundreds | `3 alegeri`, `17 perechi`, `21 de sondaje`, `100 de zile`, `105 zile` | `Locale.count`, `{n:de}` |
| Numbers 1 and 2 with a noun use the count helper (gender agreement: "un sondaj", "două alegeri") or a structure without agreement ("Alegeri cu sondaj final: 2") | | copy |
| Ranges in a big number | `3,14–10,56` (en dash, no spaces) | copy |

## 5. Uncertainty, preliminary results and missing data

- **Every number has its uncertainty next to it** (ADR-0003, ADR-0013): a
  90% interval; or "≈" and "nu se poate deosebi de zero"; or "fără interval
  de încredere încă" for the values the pipeline gives without one (the mean
  error, the final-poll house effect). A sensitivity range is never called
  an interval.
- **Hedge with certainty words, not with adjectives.** Low certainty: "pare
  să", "indicii, nu concluzii". Medium or high: the number and the
  interval, nothing more. Never "probabil", "aparent", "suspect de".
- **Preliminary.** While the analysis covers at most 3 elections per house
  (ADR-0007), every results page carries "Rezultate preliminare" with the
  number of elections, and the methodology page repeats it. The word is
  "preliminar" for results and "provizorie" for a grade (§8).
- **Absence is neutral.** "Fără sondaj final în ultimele 28 de zile" means
  nothing to measure; it never implies the house was inaccurate. Write the
  reason, never a number: "date insuficiente: doar 2 sondaje, minimum 3".
- **Reasons in plain words.** Every stored reason code (`insufficient_data`,
  `below_min_polls`, `not_identified`, …) has a key that says what is
  missing in the reader's terms ("prea puține sondaje comparabile (minimum
  5)", "institutul a fost singurul cu sondaj final pe acest partid…"). An
  unknown code falls back to "motiv înregistrat: {code}", which a test
  should never see on real data.
- **The thin-reference caveat (T-046 D-7)** is written as a consequence the
  reader can picture: "Când un institut se apropie de ea la final, se mută și
  media cu care sunt comparate celelalte. De aceea un tipar asemănător poate
  apărea la alt institut, chiar dacă sondajele lui nu s-au schimbat."
- **"Ce nu spunem"** is on every results page: a deviation shows how much
  and in which direction, not why, and says nothing about a house's motives
  or about its future polls.

## 6. Excluded words and characters

The list is one machine-readable file,
[`src/sondaje/excluded_words.toml`](../../src/sondaje/excluded_words.toml),
read by `sondaje.wording`:

```python
from sondaje import wording

hits = wording.load().scan(text, html=True)   # or placeholders=True for locale strings
assert not hits, wording.describe(hits)
```

- **Who reads it:** both neutral-language tests of `tests/test_site.py`
  (every locale string; every generated page), and the scans of T-054
  (pre-launch), T-050 and T-055 (CI over generated text and image text). A
  new scan reads this file; it never copies the words.
- **Format** (documented in the file's header): `[[term]]` entries with a
  lowercase `pattern`, a `match` mode (`stem`: the word starts with the
  pattern; `word`: the whole word; `phrase`: these words in order), a `lang`
  (`ro`, `en`, `any`), a `category` and a `reason` that says what to write
  instead; `[[character]]` entries for characters that must never appear.
  Matching is case-insensitive, letters include Romanian diacritics, HTML
  tags and `{placeholders}` can be removed first.
- **Categories and why:**
  - `intent`: words that state or imply a motive or a deliberate act
    ("manipulare", "intenționat", "favorizează", "părtinitor", "plătit",
    "la comandă"). Statistics can show a systematic deviation; they cannot
    show intent (ADR-0003). Even the negation is written without them:
    "nu arată de ce", not "nu arată o intenție".
  - `deception`: words that call a poll or a number false or dishonest
    ("fals", "măsluit", "trucat", "minte", "înșelător", "fake",
    "rigged"). A poll far from the result is "departe de rezultat".
  - `judgement`: words that judge the house instead of describing a number
    ("prost", "cel mai rău", "nefiabil", "suspect", "inexact", "eșec",
    "worst", "unreliable"). A grade or a flag names what is measured.
- **Characters:** s and t with cedilla (ş Ş ţ Ţ, U+015E/F, U+0162/3) and a
  with tilde (ã Ã), legacy substitutes for ș ț ă. Copy uses comma below
  (U+0218 to U+021B), which the fonts of ADR-0019 D6 cover.
- **Allowed on purpose:** "comandat de {client}" (a recorded fact, M-5.3),
  "greșeala comună" and "au greșit toate în aceeași direcție" (ADR-0016's
  plain wording for the shared miss), "abatere", "înclinație statistică".
  The file's `[[allowed]]` phrases ("intenția de vot", the standard term for
  voting intention) contain an excluded stem but are not reported.
- **Quoted third-party text is not our copy.** A document title shown as
  published (sources page, source popovers) is wrapped in `<cite>`, and an
  HTML scan leaves `<cite>` content out: the project never rewrites a
  source's words (AGENTS §6), and a title such as "Cine e favoritul…?" is a
  quotation. Our own sentences are never put in `<cite>`.
- **A word is added** when a review (owner, T-054, the adversarial review)
  finds a reading that implies intent, deception or a judgement. Add it to
  the file with its reason; the tests then cover every page.

## 7. Names: houses, parties, candidates and elections

- **Houses** by their registry `name` ("AtlasIntel", "CURS", "Sociopol",
  "Verifield"), never a logo, never an adjective. In Romanian the name is
  not declined: "sondajele AtlasIntel", "sondajul final al CURS".
- **No party in the first line of a pollster card** (ADR-0010): the card
  leads with the count of parties ("la 5 din 5 partide cu destule
  sondaje…"); parties come in the per-election verdict lines.
- **Parties** by their registry short name ("PSD", "AUR", "USR"), as in the
  ballot. **Candidates** by their full name ("Nicușor Dan"), never a party
  label instead. The registry has no grammatical gender, so copy avoids
  clitics that need one ("l-au pus pe X", "a pus-o pe X"): "a pus constant
  {partid} mai sus", "toate institutele au pus {partid} mai jos".
- **A party pooled with its candidate** (M-4.4 with M-4.5 `nominated`;
  decision 4): **"{partid} / {candidat}"**, for example "AUR / George
  Simion" (`pooled.via`). The slash is the usual Romanian press form for a
  party and its candidate; the methodology page and the pooled table's help
  say what it means.
- **Elections:** "Parlamentare 2024 (Camera Deputaților)", "Prezidențiale
  2025, turul 1"; in charts "Parlamentare 2024", "Prez. 2025, turul 1".
- **An annulled round** (ADR-0020, `pres-2024-r1`; decision 4): its name
  always carries "(anulat)" ("Prezidențiale 2024, turul 1 (anulat)",
  `election_names.presidential_annulled`). Wherever it appears, the notice
  states who annulled it and that the reference is the official count of
  the votes cast (`caveat_band.annulled`; on its election page the full
  notice `election.annulled_notice`, T-070). Copy
  says nothing about candidates or the campaign beyond the Court's own
  words, and a house's error on this round is a deviation from the count,
  not a finding about the annulment.
- **Two lists of elections.** When the annulled round enters the analysis,
  the methodology page says once which elections are analysed and which
  count for the grade (`methodology.s_elections_body_split`); until then it
  uses `s_elections_body`.

## 8. Grade wording

A grade letter never appears without "provizorie" and its certainty level
in words (ADR-0007, ADR-0010; test `test_grades_follow_m52`). The card
never leads with the grade: the balanced, result-first summary comes first.

| State | Pre-launch preview (`--mode prelaunch`) | Public site (`--mode public`, Q4) |
|---|---|---|
| Graded | "Notă provizorie C" · "certitudine medie" · tag **"uz intern"** (`grade.internal`); callout "Previzualizare internă": the grade is provisional, internal on the preview, not for sharing, published after the right of reply (`grade.internal_title`, `grade.internal_long`) | "Notă provizorie C" · "certitudine medie"; callout "Notă provizorie" (`grade.public_title`, `grade.public_long`: it rests on few elections and can change with each added election); one line on the right of reply, "Înainte de publicare, {institut} a primit aceste rezultate și a avut drept la replică." (`grade.reply_line`) with the link slot `grade.reply_link` for T-053's record |
| Fewer than 3 elections | "Fără notă deocamdată" + "O notă cere sondaje finale la cel puțin 3 alegeri. Alegeri cu sondaj final pentru {institut}: 1." (`states.no_grade`, `states.no_grade_reason`) | same |
| No final poll at all | "Fără notă deocamdată" + "{institut} nu are niciun sondaj final, deci nu are scor." (`grade.missing`) | same |
| A component without data | "Fără notă: date insuficiente" + the reason (`grade.insufficient`) | same |
| Pages and banners | Banner on every page: "Previzualizare internă, nepublică. Nu distribuiți această pagină. …" (`site.prelaunch_banner`); footer `site.right_of_reply`; production placeholder `site.placeholder_title` / `site.placeholder_body` ("În curând") | no banner; footer `site.right_of_reply_public` + `site.right_of_reply_link` |

`grade.label_final` and `explain.graded_final` (no "provizorie") exist for
the day a house has more than 3 elections; the pipeline sets `provisional`,
the copy does not decide it.

Shares and previews of a grade (T-055 Decision 1): only in public mode, and
only with "Notă provizorie {X}" and the certainty in the same line
(`caveat_band.grade`, `caveat_band.certainty`).

## 9. The methodology page ("Cum măsurăm"; decision 5)

Layered, so that a reader stops at the depth they need:

1. **The question and a two-sentence answer** (`methodology.finding`).
2. **"Pe scurt"**: six sentences: the reference, the final poll, the
   verdict, the peer comparison as context, uncertainty and the preliminary
   status, and what we do not say.
3. **Five parts**, in the order of ADR-0016 (result first): "Față de
   rezultatul oficial", "Context: față de celelalte institute", "Nota
   provizorie", "Cât de siguri suntem", "Datele". Each part has one
   section per number or flag the site shows, and each section has:
   - a plain body: what it measures and how to read it, with the real
     parameters from `build/` through placeholders, and one worked example
     where one exists (the error of a real final poll);
   - **"Limite:"**: what the number cannot show;
   - **"Specificația exactă (în engleză)"**: a link to each METHODOLOGY.md
     section it implements, on the public repository (`routes.SPEC_HEADINGS`;
     a test checks every anchor against the headings).
4. **Depth:** the page names every threshold and rule a reader needs to
   reproduce a verdict, a flag or a grade, but no formula, no Greek letter
   beyond the labels the tables use (m̄, b, γ), and no edge case. Formulas,
   edge cases and the parameter table are in METHODOLOGY.md.
5. **Anchors:** every link to `/metodologie/#…` from another page lands on
   a section (test `test_methodology_links_reach_a_section`).
6. **Data sources and the update policy** ("Date, surse și actualizări"):
   where the numbers come from, that an update can change numbers, verdicts
   and grades, and that a changed grade goes through the right of reply
   again before publication. T-057 extends it (corrections, versions).

## 10. Checklist for a new string

Before committing a new or changed string:

- [ ] It is in a locale file under a key named for its place or concept; no
      Romanian text in Python or a template.
- [ ] It uses the glossary term (§3) for every concept, and the form of
      address of §2.
- [ ] A judgement is against the official result first; a comparison with
      other houses says "față de celelalte institute" and is context.
- [ ] Every number comes from a placeholder, with its unit ("p.p." or "%")
      and its uncertainty, or the "no interval" state, or "≈".
- [ ] Counts use `{n:de}` or `Locale.count`; dates use `Locale.date`.
- [ ] It says nothing about why a deviation happened, and no motive; no
      word of the excluded-words file (run `uv run pytest tests/test_site.py
      -k neutral`).
- [ ] A grade is never alone: "provizorie" and the certainty level are in the
      same line.
- [ ] A pollster card's first line names no party.
- [ ] Missing data is "date insuficiente" or "indisponibil încă" with a
      reason, never a number or an implied judgement.
- [ ] Diacritics are ș ț Ș Ț with comma below (the scan flags ş ţ).
- [ ] If it explains a metric, the methodology page has a section for it and
      the section links to METHODOLOGY.md.
- [ ] Read it aloud once: a reader who knows what a poll is but not what a
      house effect is understands it in one go.

## 11. Changelog

- 2026-12-02 (T-051): first version. Glossary, form of address, number and
  date rules, excluded-words file and scan, grade wording for both modes,
  the methodology page structure, the pooled label and the annulled-round
  naming.

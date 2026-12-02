# Adversarial review of public copy

**Purpose.** T-054 point d: a second model, which wrote none of the copy under
review, reads the public texts as a critic would and reports every reading
that could be taken as an allegation, every claim without its uncertainty or
provisional label, and any privacy or copyright exposure. Each finding is
fixed (with the commit), rejected with a reason, or added to the
[risk register](risk-register.md). This file records findings and their
resolution; it is not legal advice, and it does not say that any text is
"legally safe".

Stage 1 (this section) covers the right-of-reply letters. Stage 2 adds the
pages, share images, captions and exports in a new section.

---

## Stage 1: the right-of-reply letters (2026-12-02)

### Set-up

| | |
|---|---|
| **Reviewing model** | `gpt-6.1-sol`, run as a separate sub-agent with read-only instructions. The letters were written with `claude-opus` (T-053) and this task's agent is `claude-opus`, so the reviewer is a different model family. |
| **Date** | 2026-12-02, three rounds |
| **Texts reviewed** | The three letters of `src/sondaje/replies/letters_ro.toml` (notification, initial and update variants; reminder; acknowledgement, with every reply type, a late reply and a too-long statement) and the card's right-of-reply copy (`locale/ro.toml [reply]`, `grade.reply_line`, `grade.reply_link`), **rendered for the four houses of the real build** (AtlasIntel, CURS, Sociopol, Verifield) with `uv run sondaje wording-scan --out …` after `uv run sondaje pipeline` on the data of `main` at `fce1469`. The initial notification and the reminder are byte-identical to the `reply-notice` dry run. 24 texts in round 1, 28 from round 2 (a separate "no comment" acknowledgement). |
| **Other inputs** | Only: `docs/ux/copy-guidelines.md`, ADR-0003, ADR-0010, and a review brief (what the texts are, the six categories below, the answer format). |
| **Withheld** | The authors' reasoning: the T-053 Log and Outcome, RIGHT_OF_REPLY.md, the code, the repository. The reviewer was told to open no other file and to follow no link. |
| **Brief categories** | 1 accusatory readings; 2 claims without uncertainty or the provisional label; 3 privacy; 4 copyright; 5 pressure or unfairness; 6 other wording problems (Romanian, ambiguity, a promise that cannot be kept). Severity: high / medium / low. |
| **Rounds** | Round 1 on the texts at `1c725b0` (26 findings). Round 2 on the changed texts at `4b6da89`: a verdict per changed finding and new problems (2 new). Round 3 on the changed lines at `c03b5e6`: confirmation (no new finding; two residuals). |
| **Texts passed** | The texts of `c03b5e6`, unchanged since: `letters_ro.toml [review] reviewed_commit = "c03b5e6"`, with their digest (see the end of this section). |

The wording scan (`uv run sondaje wording-scan`, T-054 point a) ran before
each round and after the last change: 0 issues on 30 texts (28 filled in, 2
template files). It found one problem itself, listed first below.

### Findings and resolutions

Severity is the reviewer's. "Fixed" quotes the commit that changed the text;
"risk" points to the stage-1 entries of the [risk register](risk-register.md);
"owner" to an open question for the owner (the PR of this stage).

| # | Sev. | Cat. | Finding (exact text, short) | Resolution |
|---|---|---|---|---|
| S-1 | — | 6 | Scan: `acknowledgement.statement_too_long` rendered "peste limita de 300 de." (`{n:de}` with no noun) | **Fixed** `1c725b0` ("peste limita de {max_words:de} cuvinte"); the scan now has a `linker` check. |
| A-1 | — | 6 | Agent's reading: `reply.no_text` "Corecturile de date care au urmat sunt în lista de modificări." asserts that corrections followed | **Fixed** `4b6da89` ("Eventualele corecturi de date care au urmat…"). |
| 1 | high | 6 | Verifield (no grade): "Nota este provizorie: … Lângă notă scrie cât de sigură este" and "cu nota marcată „provizorie”" describe a grade it does not have | **Fixed** `4b6da89`: a grade note per state (`[grade_note] graded / ungraded`, "Verifield nu are deocamdată o notă…"); "fiecare notă apare marcată „provizorie”, cu certitudinea ei". Update letter: `c03b5e6` ("nota provizorie (litera, certitudinea sau existența ei)"). Round 3: resolved. |
| 2 | high | 6 | "Am notat că nu aveți observații." next to a correction, an objection and a statement in one acknowledgement | **Fixed** `4b6da89`: the code refuses to acknowledge `no_comment` together with another type; the scan renders it alone. Follow-up: a validation rule for the record. Round 2: resolved. |
| 3 | high | 2 | "O abatere arată … cu un interval de 90%." promises an interval for every value | **Fixed** `4b6da89`: "Lângă abateri arătăm cât de sigure sunt, de exemplu printr-un interval de 90%, sau scriem că nu avem încă un interval." Round 2: resolved. |
| 4 | medium | 2 | Results not called preliminary; no election count for graded houses | **Fixed** in the letters `4b6da89`: subjects and reminder "rezultatele preliminare", "Rezultatele sunt preliminare: analiza cuprinde deocamdată puține alegeri.", "Alegeri cu sondaj final pentru {pollster}: {n}." in the grade line. The card states sit on a page that carries "Rezultate preliminare": **risk** R-S1-07 (stage 2 checks it on the page). |
| 5 | low | 1 | "Pe scurt, pentru CURS: Notă provizorie F, certitudine medie." can read as a verdict on the whole house | **Fixed** `4b6da89`: "Nota privește doar sondajele analizate aici, nu activitatea institutului în ansamblu." **Rejected** in part: adding "uz intern" to the letter; the grade is published by name after the period (owner decision Q4), and the preview already tags it "uz intern". Round 2: resolved. |
| 6 | medium | 2 | "nu spune nimic despre motivele unui institut" omits future polls (copy-guidelines §5) | **Fixed** `4b6da89`: "… sau despre sondajele lui viitoare." Round 2: resolved. |
| 7 | medium | 3 | "Declarația: o publicăm integral, așa cum ați trimis-o" does not exclude headers, signatures, attachments | **Fixed** `4b6da89` and `c03b5e6`: only the text marked „Declarație” is published, "nu restul mesajului, semnătura sau anexele"; personal data of private persons removed, "vă trimitem textul modificat înainte de publicare". **Rejected** in part: defining "persoanelor private" in the letter; it is the usual Romanian term, RIGHT_OF_REPLY.md §5.3 defines it, and the house sees the edited text before publication. Round 2: partly resolved (see N1). |
| 8 | medium | 3 | No word on who reads unpublished correspondence or how long it is kept | **Fixed** in part `4b6da89`: "Corespondența care nu se publică o păstrăm în căsuța de e-mail a proiectului, nu în datele publice, cât timp rezultatele despre {pollster} sunt pe site." Who processes it: **risk** R-S1-01. |
| 9 | medium | 3 | Access by e-mail and one-time code: who processes the address and the access records | **Fixed** in part `4b6da89`/`c03b5e6`: "După încheierea perioadei de replică scoatem adresa din lista de acces". The access records of the host: **risk** R-S1-02. Round 2: partly resolved. |
| 10 | medium | 4 | "o copie arhivată" does not say where the copies are | **Fixed** `4b6da89`: "legătura către publicația originală și către copia ei din Web Archive", link pinned to the notified commit. Linking third-party documents: **risk** R-S1-03. Round 2: resolved for the wording. |
| 11 | low | 4 | Combined replies: which part is published; attachments; third-party material | **Fixed** `4b6da89` (marked „Declarație”, no attachments). Third-party material inside a statement: **risk** R-S1-03. Round 2: partly resolved. |
| 12 | medium | 4 | "…sau linkul către textul integral … O publicăm apoi integral." reads as copying the linked text | **Fixed** `4b6da89`: "o versiune de cel mult 300 de cuvinte, pe care o publicăm integral, sau linkul …, pe care îl afișăm pe pagina {pollster}"; notification "afișăm legătura către el, nu o copie a lui". Round 2: resolved. |
| 13 | medium | 5 | "Previzualizarea este confidențială … să nu distribuiți linkul și conținutul ei" imposes confidentiality, blocks advisers | **Fixed** `4b6da89`: "Previzualizarea nu este publică. Vă rugăm să nu publicați linkul sau conținutul ei înainte de lansare."; access for colleagues on request. Round 2: resolved. |
| 14 | low | 5 | Only the recipient's mailbox can log in; days lost to a failed login | **Fixed** `4b6da89`: "Dacă nu puteți intra sau dacă la răspuns lucrează și alți colegi, scrieți-ne: dăm acces și altor adrese sau vă trimitem pagina … în format PDF." (reminder too). **Rejected** in part (restoring lost days): the one extension of up to 7 days, requested until the deadline, covers a late login. |
| 15 | medium | 5 | A late reply appears "la următoarea actualizare a site-ului", with no date | **Owner** question Q1; **risk** R-S1-04. Text unchanged. |
| 16 | medium | 5 | An objection or correction sent near the deadline may be settled after publication | **Owner** question Q2; **risk** R-S1-05. Text unchanged. |
| 17 | medium | 5 | "O corectură de date: o valoare …" too narrow (dates, attribution, missing polls) | **Fixed** `4b6da89`: "o informație din datele noastre (o valoare, o dată, un detaliu al unui sondaj) diferă de publicația dumneavoastră, sau lipsește un sondaj". An erratum to the house's own publication: **risk** R-S1-06. Round 2: partly resolved. |
| 18 | medium | 5 | The re-notice trigger leaves out method changes, numbers, the period in the acknowledgement | **Fixed** `4b6da89`: "o corectură sau o schimbare a datelor ori a metodei", "abaterea medie față de rezultat", "cu o nouă perioadă de 14 zile" in the acknowledgement too. **Rejected** in part (numbers that leave every category unchanged): owner decision on PR #60, materiality by category (RIGHT_OF_REPLY.md §8). |
| 19 | low | 5 | "scrieți-ne înainte de 17 dec." excludes the deadline day; no confirmation | **Fixed** `4b6da89`: "până la {deadline} inclusiv", "Vă confirmăm în scris noua dată-limită." Round 2: resolved. |
| 20 | low | 1 | Card: lateness and silence could read as non-cooperation, or silence as agreement | **Fixed** for `reply.no_reply` `4b6da89`: "Lipsa unui răspuns nu înseamnă că institutul este de acord cu rezultatele." **Rejected** for `reply.received_late`: it states two dates, which explain why a reply arrived after publication; part of the T-053 slot spec approved on PR #60. |
| 21 | medium | 6 | Card: "Un răspuns primit … apare aici" promises to publish any reply | **Fixed** `4b6da89`, `c03b5e6`: "O declarație a institutului … se publică aici, conform procedurii dreptului la replică." Round 3: resolved. |
| 22 | medium | 6 | Card `reply.open` on the public site implies the results are public during their period | **Rejected**: the `open` state is shown only on the pre-launch preview; `reply-check --publication` fails while any period is open, so no public build shows it (RIGHT_OF_REPLY.md §6, §8). |
| 23 | medium | 6 | Card lines do not name the version; "aceste rezultate" in `grade.reply_line` | `reply.received` already names the data date. `grade.reply_line` and the footer's `site.right_of_reply_public` are page copy (T-051): **risk** R-S1-07, stage 2. |
| 24 | medium | 6 | Data and specification links point to `main`, which moves during the period | **Fixed** `4b6da89`: both links at the commit of `data_version` ("în această versiune"). Round 2: resolved. |
| 25 | medium | 6 | Update letter: "nota provizorie sau certitudinea ei", categories without the values | **Fixed** in part `c03b5e6` (category wording). **Rejected** in part: listing every old and new value; the letter names the parts, carries the current grade line, and the preview shows every value. Follow-up: quote the previously notified grade line. |
| 26 | low | 6 | Update sample says "3 nov. 2026", reminder "3 dec. 2026" | **Rejected**: an artefact of the sample (the update's earlier notice is set 30 days before the stand-in date); each letter takes its dates from its own notice. |
| N1 | medium | 5 | Round 2: removing personal data from a statement, with only "vă anunțăm" | **Fixed** `c03b5e6`: "vă trimitem textul modificat înainte de publicare". Round 3: partly resolved (no time to check it): **owner** question Q3; **risk** R-S1-08. |
| N2 | medium | 5 | Round 2: "Adresa rămâne în lista de acces doar până la încheierea perioadei" may end access during an exchange | **Fixed** `c03b5e6`: "După încheierea perioadei de replică scoatem adresa din lista de acces; dacă mai aveți nevoie de acces, scrieți-ne." Round 3: partly resolved (no promised continuity): **risk** R-S1-09. |

Rounds 2 and 3 left no finding of high severity open.

### The review mark

`src/sondaje/replies/letters_ro.toml` `[review]`:
- `status = "passed"`, `reviewed_on = "2026-12-02"`;
- `reviewed_commit = "c03b5e6"`: the commit of the last texts the reviewer
  read (round 3). The commits after it change no text (the digest below is
  the same at `c03b5e6` and at the commit that sets the mark);
- `reviewed_digest`: the SHA-256 of the texts
  (`Letters.texts_digest`: the file without `[review]`, plus the site locale
  strings a letter quotes). `Letters.reviewed` requires it, so a later text
  change makes `reply-notice --record` refuse and
  `test_letters_are_marked_for_the_t054_review` fail until the changed text
  is reviewed again.

The card's `[reply]` copy is outside the digest (it is not in a letter); stage
2 reviews it again with the pages.

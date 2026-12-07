# Right of reply for pollsters

**Status:** v1.2, T-053 (2026-12-02), wording checked by T-054 stage 1
(2026-12-02: the wording scan and the adversarial review by a second model,
[adversarial-review.md](legal/adversarial-review.md)) and stage 1b
(2026-12-07: the owner's commitments on PR #63, Q1 to Q3). A later change to a
letter needs a new stage-1 review of the changed text (§4).

Every house named on the site sees its findings and its provisional grade
before they are published, and can reply. This document is the procedure: the
owner and the coordinator can run it from here alone. It applies
[ADR-0003](decisions/0003-neutral-language.md) ("pollsters get a right of reply
before ratings are published"), [ADR-0013](decisions/0013-distribution-and-reuse.md)
point 7 (nothing is shareable before it), owner decision Q4 (grades by name at
launch, provisional, **after** the right-of-reply period; PLAN Phase 5) and the
pre-launch preview of [ADR-0019](decisions/0019-public-web-stack.md) D4.

Who does what:
- **The owner** does all the outreach: finds the contact addresses, adds them
  to the preview's access policy, sends every letter, makes any phone call, and
  keeps the correspondence. Contact details never enter the repository, not
  even business ones.
- **The coordinator** (an agent) prepares the letters and the record with the
  commands of §9, records what the owner reports, and opens the PRs.
- **Agents** never send anything.

Contents:
1. [Who is notified and what they receive](#1-who-is-notified-and-what-they-receive)
2. [Timeline from the preview to the launch](#2-timeline-from-the-preview-to-the-launch)
3. [The period, the reminder and an extension](#3-the-period-the-reminder-and-an-extension)
4. [The texts](#4-the-texts)
5. [What a reply can lead to](#5-what-a-reply-can-lead-to)
6. [How replies appear on the site, and for how long](#6-how-replies-appear-on-the-site-and-for-how-long)
7. [What was notified: data version and snapshot](#7-what-was-notified-data-version-and-snapshot)
8. [Material changes and new notices](#8-material-changes-and-new-notices)
9. [Step by step, with the commands](#9-step-by-step-with-the-commands)
10. [Record keeping and privacy](#10-record-keeping-and-privacy)
11. [Decisions and changelog](#11-decisions-and-changelog)

---

## 1. Who is notified and what they receive

**Who.** Every house that has a pollster card on the site, that is every row
of `build/trust/scores.csv`. Today these are the four houses of
[ADR-0012](decisions/0012-mvp-pollsters.md): AtlasIntel, CURS, Sociopol and
Verifield. Verifield has "fără notă deocamdată" (a final poll in fewer than 3
elections), but its findings are named on the site, so it is notified like the
others; its letter says that it has no grade yet and why.

**What.** One email per house, the notification of §4, which contains:
- **the link to the pre-launch preview** (`prelaunch.<project>.pages.dev`,
  behind the access policy) and to the house's own card on it. The house
  enters with the address the owner added to the policy and a one-time code.
  The house sees the **whole preview**, not only its own pages, because its
  findings are read against the official result and the other houses (the
  common miss, the comparison with the other houses);
- **one line with its grade**, worded as on the card: "Notă provizorie C,
  certitudine medie." or "Fără notă deocamdată. O notă cere sondaje finale la
  cel puțin 3 alegeri. …" (copy-guidelines §8);
- **its data and sources**: the link to `data/polls/<pollster_id>/` on the
  public repository **at the commit of the notified `data_version`** (so the
  link shows what was sent even if `main` moves during the period), where
  every poll has its original publication and its Web Archive copy;
- **the methodology**: the public page "Cum măsurăm" on the preview, and the
  full specification (METHODOLOGY.md, in English);
- **what the grade means and does not mean**: the results are preliminary; a
  deviation shows how much and in which direction a poll was away from the
  result, with its uncertainty (a 90% interval, or the note that there is no
  interval yet); it does not show why, and says nothing about the house's
  motives or its future polls; the grade is provisional, rests on few
  elections, changes as elections are added, and covers only the polls
  analysed, not the house's work as a whole (a house without a grade is told
  so, and that the other houses' grades are provisional);
- **the `data_version`** of the build the preview shows, and the deadline;
- **access help**: if the house cannot log in, or colleagues work on the
  reply, the owner adds their addresses to the access policy or sends the
  PDF below; after the period the addresses are removed, and access is given
  again on request.

No PDF is attached. If a house cannot open the preview, the owner sends, on
request, a PDF of its card printed from the browser (the footer carries the
`data_version`), and notes it in the record.

## 2. Timeline from the preview to the launch

The notices go out once, on the build that holds the grades that will go live
(owner decision after T-061, PLAN Phase 5). **All three conditions** must hold
first:

| | Condition | How to check |
|---|---|---|
| a | **T-054 stage 1 has passed the letters**: the scan and the adversarial review of `src/sondaje/replies/letters_ro.toml`, findings applied, merged | `[review] status = "passed"` in that file; `reply-notice --record` refuses otherwise |
| b | **The T-052 pre-launch preview is online** and asks for a login | [deploy.md](deploy.md) step 7 done |
| c | **T-070 is merged** (EP 2024 and the annulled round in the analysis, ADR-0020), and the preview was redeployed from `main` after it | the preview footer shows a `data_version` whose commit includes T-070 |

If T-070 runs late compared with the preview, the coordinator asks the owner
again before holding the notices (PLAN, decision point after T-061).

Then, counted in calendar days from the day the notices are sent (day 0):

| Day | Who | What |
|---|---|---|
| −1 | coordinator | On `main` at the preview's commit: `uv run sondaje pipeline`, `uv run sondaje reply-check` (expected: "not notified yet" for every house), `uv run sondaje reply-notice --preview-url … --date <day 0> --data-version <preview footer>`. Hands the owner `build/replies/<notice_id>/notification.txt` and `reminder.txt` for each house (§9, step 2). |
| 0 | owner | Adds each contact to the access policy; sends the four notifications the same day, one email per house; tells the coordinator the date (§9, step 3). |
| 0–1 | coordinator | Records the notices: `reply-notice … --record` on a `chore/T-000-…` branch, then a PR (§9, step 4). |
| 1–14 | owner, coordinator | Each reply is acknowledged within 2 working days (§9, step 5). |
| 7 | owner | The reminder, to each house that has not replied (§3). If there is no sign that a house received the notice, the owner confirms receipt by phone or through a second published channel. |
| 14 | | **Deadline**, inclusive (end of the day, Romanian time). |
| 15 | coordinator | Records the outcome of each notice (`replied` or `no_reply`). Starts the follow-ups: correction tasks (§5.1), answers to objections (§5.2, within 10 days of receipt), statements ready for the site (§5.3). Every correction and objection received by the deadline is settled before the launch (§5.1, §5.2). |
| 15+ | coordinator | `uv run sondaje reply-check` on the corrected build. A material change for a house (§8) means an **update notice** to that house, with a new 14-day period, before the launch. |
| end of the last period | owner | Removes the contacts from the access policy ([deploy.md](deploy.md) step 4.3); gives access again to a house that asks (the letter offers it). |

The 14 days run while T-055 to T-058 are built (PLAN, owner action 2). After
the period: T-054 stage 2 reviews everything, including the published replies,
and the owner signs off the release; **T-059 launches only if
`uv run sondaje reply-check --publication` passes on the launch build** (§8).
The earliest launch is day 15 with no material change, once every correction
and objection received by the deadline is settled (an objection received on
day 14 can take until day 24); with an update notice, 14 days after that
notice.

## 3. The period, the reminder and an extension

- **14 calendar days** from the day the notification is sent; the deadline day
  is included.
- **One reminder**, on day 7, only to a house that has not replied. Its text is
  §4's reminder. The coordinator records `reminder_date`; `reply-check` lists
  the reminders that are due.
- **One extension**, if the house asks by the deadline (the deadline day
  included): at most 7 more days, granted by the owner, who confirms the new
  deadline in writing. The new deadline goes in the record with the
  request date in `notes` (R-111). An extension moves the earliest launch.
- A reply **after the deadline** is still taken: it is recorded (`replied`,
  with its late `reply_date`) and acknowledged. A **statement** in it is
  added to the card **within 7 days of receipt**
  (`sondaje.replies.LATE_STATEMENT_DAYS`; owner decision Q1, PR #63). If the
  results are not public yet, it is added to the preview within the 7 days
  and goes public with the results at the launch. The 7 days run from the
  receipt of the version to publish (for a statement over the word limit,
  the version within the limit or the link, §5.3; after a disputed edit, the
  agreed text or a new version, both handled as a new statement). If personal
  data were removed and the house's 3 working days of §5.3 end after the 7
  days, the statement is added at the latest the day after the check ends.
  The letters say all of this. Publishing a reply changes no finding,
  so it needs no new notice and passes the `reply-check --publication` gate.
  A late correction or objection is handled as in §5.1 and §5.2; the
  commitment to settle it before the launch covers only those received by
  the deadline, an extended one included (the acknowledgement says so). An
  objection published with the house's agreement appears with the next
  update of the site.

## 4. The texts

Three Romanian texts, in one content file next to the code that fills them:
**[`src/sondaje/replies/letters_ro.toml`](../src/sondaje/replies/letters_ro.toml)**.

| Text | When | Keys |
|---|---|---|
| Notification | day 0; an update notice after a material change names the parts of the card that changed | `[notification]`, `[notification.change]`, `[grade_line]` |
| Reminder | day 7, if there is no reply | `[reminder]` |
| Acknowledgement | within 2 working days of a reply; one paragraph per reply type, and a different closing for a late reply | `[acknowledgement]` |

- They follow the [copy guidelines](ux/copy-guidelines.md): the polite plural,
  "noi" for our own method, the glossary terms, a grade only with "provizorie"
  and its certainty, no motive, comma-below ș and ț. They pass the
  excluded-words scan (`tests/test_replies.py`).
- **Placeholders only, no addresses and no typed numbers.** `sondaje
  reply-notice` and `sondaje reply-letter` fill every placeholder from the
  record, the snapshot and the parameters of `sondaje.replies` (period,
  reminder, extension, word limit); dates are formatted as on the site. The
  owner adds the recipient in the email client.
- **The T-054 mark.** The file's `[review]` table holds `status = "pending"`
  until T-054 stage 1 sets `"passed"` with the date and the commit it
  reviewed. Until then every rendered letter is printed with "DRAFT … do not
  send", and `reply-notice --record` refuses to record a notice. A later
  change to a text needs a new stage-1 review of the changed text.
- The site's own reply copy (the card section of §6) is in
  `src/sondaje/site/locale/ro.toml`, section `[reply]`, with the other site
  strings; T-054 stage 2 reviews it with the site.

## 5. What a reply can lead to

A reply is an email to the owner, in Romanian or English. It can contain any
mix of the four types recorded in `reply_types`:

### 5.1 A data correction (`data_correction`)
The house says that a piece of information (a value, a date, a detail of a
poll) differs from its publication, or that a poll is missing.
1. The coordinator opens a correction task (an ID it assigns) that re-checks
   the value against the **original** publication and the archived copy
   (AGENTS §6). The house's word alone does not change data.
2. If the data differ from the publication, the task corrects them, the
   rows are re-verified, and the correction is listed in the public changelog
   (T-057: a `correction` row of `data/changelog/changelog.csv`, DATA_MODEL.md
   §12, shown on `/pentru-jurnalisti/#modificari`). The task and commit go in
   the notice's `notes`.
3. The owner tells the house what was found, in both cases.
4. The corrected build goes through `reply-check`: a material change (§8)
   means an update notice to every house it affects, not only to the one that
   asked.
5. **A correction received by the deadline** (an extended deadline included)
   **is settled before the launch** (owner decision Q2, PR #63): checked
   against the publication, the data corrected if they differ, and the house
   told what was found, all before the launch. For an update notice, "before
   the launch" means before the deploy that publishes the changed findings
   (the letter says "înainte de a publica aceste rezultate").

### 5.2 A methodological objection (`methodological_objection`)
The house disagrees with how something is measured.
- We answer in writing **within 10 days** of receiving it (the date is in the
  acknowledgement). The answer is drafted by the coordinator in Romanian, under
  the copy guidelines, and sent by the owner. An objection received by the
  deadline is answered **before the launch** (owner decision Q2, PR #63; for
  an update notice, before the deploy that publishes the changed findings):
  the launch waits for the answer if needed.
- With the house's **written agreement**, the objection (its words, verbatim)
  and our answer are published together on its card. Without it, neither is
  published; the record keeps `published = false`.
- An objection that shows a real problem with a metric becomes a methodology
  task; the procedure does not change a metric by itself.

### 5.3 A statement (`statement`)
- Published **verbatim**, in the house's own words, never summarised or
  paraphrased, on its card (§6), with the date received.
- **At most 300 words** on the card. For a longer text, we ask the house for a
  version within the limit, or for a link to the full text published on its
  own site (we show the link, `reply_url`). Until then the statement is not
  shown (`published = false`).
- **Only the statement is published**: if a reply mixes types, the house marks
  the text to publish with "Declarație"; the rest of the email, the signature
  and attachments are never published.
- **The only edits:** contact details and personal data of private persons
  (not of public figures acting in their public role) are removed and marked
  "[…]". The house is sent the edited text and has **3 working days** from
  its sending to check it (`sondaje.replies.EDIT_CHECK_WORKING_DAYS`; owner
  decision Q3, PR #63): the statement is published once the house confirms
  the text, or after the 3 working days if it has not written by then. If
  the house disagrees with the edit, the edited text is not published while
  it is discussed; the text agreed on, or a new version from the house, is
  handled as a new statement. The owner sends the edited text by the next
  working day after receipt. The check time is never shortened; for a late
  statement it can extend the 7 days of §3. If the owner declines to publish
  a statement for another reason, the house is told why and may send a new
  version; the reason goes in `notes`.
- A statement is the house's text, not ours: it is not scanned for our
  excluded words, and the site marks it as a quotation.

### 5.4 No comment (`no_comment`)
The house says it has nothing to add. It is recorded and acknowledged; the
period still runs to its deadline.

### 5.5 No reply
After the deadline the record says `no_reply`. The findings are published as
they are, with the card's reply line (§6). A later reply is handled as in §3.

## 6. How replies appear on the site, and for how long

On every pollster card, the section **"Răspunsul institutului"** (anchor
`#replica`, title `grade.reply_link`), below the grade and its explanation.
In public mode the grade carries the line `grade.reply_line` ("Înainte de
publicare, {name} a primit aceste rezultate și a avut drept la replică.") with
a link to this section. The footer links the "Pentru jurnaliști" page, whose
section "Corecturi și dreptul la replică" (T-057) explains this procedure and
lists every card with a published reply.

States of the section (locale keys in `[reply]`; T-052 renders them):

| Record | The section shows |
|---|---|
| `replied`, `published = true` | `reply.received` (date, data date); the house's text as a quotation (`texts/<notice_id>.txt`), and `reply.house_link` to `reply_url` if any; an objection with our answer under `reply.objection_title` and `reply.answer_title`; `reply.received_late` instead of `reply.received` for a late reply |
| `replied`, `published = false` | `reply.no_text` |
| `open` (only on the preview, since publication waits for the deadline) | `reply.open` |
| `no_reply` | `reply.no_reply` |
| no notice | nothing (the public build cannot happen without a notice, §8) |

**How long.** A reply stays as long as the house's card exists. When a later
notice replaces the findings it answered, the reply moves under
`reply.earlier`, with the data date it answered. A reply is removed only if
the house withdraws it in writing (`published = false`, the date in `notes`).
The record in `data/replies/` keeps every notice and reply.

## 7. What was notified: data version and snapshot

Each notice records:
- **`data_version`**, as ADR-0019 D3 defines it: `{data_date}.{short hash of
  the built commit}`, computed by `sondaje.replies.version` (the generator of
  T-052 should use the same function). A notice is never recorded from a
  `-dirty` build. `data_date` leaves out `data/replies/` (and, since T-057,
  the public changelog `data/changelog/`), so recording a
  notice does not change the date shown on the pages.
- **A snapshot of the house's findings** in that build, committed in
  `data/replies/notified_findings.csv` (DATA_MODEL.md §11.3): the grade, its
  state and provisional label, the certainty, the score, `N`, the elections
  analysed, every campaign verdict (M-3.5), both flags (M-3.3, M-3.4) and the
  direction of every pooled deviation (M-4.4 `m̄`). A committed CSV, not a
  hash, so that a later build can be compared row by row and the differences
  named.

## 8. Material changes and new notices

`uv run sondaje reply-check` compares the current `build/` with the last
notified snapshot of every house and lists each difference as **material** or
**minor**:

| Finding | Material | Minor |
|---|---|---|
| Grade, grade state (graded / no grade yet / insufficient data), provisional label, certainty | any change | |
| Elections analysed (`N` and the list) | an election added or removed, or gaining or losing its final poll | |
| Campaign verdict (M-3.5) | a verdict that appears, disappears or changes | between "insufficient data" and no row |
| Flags (M-3.3, M-3.4) | a flag raised or cleared | between "not raised" and "not evaluable" |
| Pooled deviation (M-4.4 `m̄`) | its interval starts or stops excluding zero, or changes side | between "includes zero" and "too few units" |
| Score | | a change that leaves the grade unchanged |

Minor changes are listed (with `--verbose`) and mentioned in the next notice,
if any; they need no notice.

**A material change needs an update notice, and publication waits for its
period, before and after the launch.**
- Before the launch: the corrected build goes to the preview; the affected
  houses get an update notice (`reply-notice --kind update`), whose letter
  names the parts of the card that changed; a new 14-day period runs.
- After the launch: the same. A build with a material change is deployed to
  the preview first, the affected houses are notified, and the public deploy
  waits until their period ends. This is the promise of the methodology page
  ("o notă schimbată trece din nou prin dreptul la replică înainte de
  publicare") applied to every material finding.
- **The gate.** `uv run sondaje reply-check --publication` fails if a house in
  the build was never notified, if any finding changed materially since its
  last notice, or if a notice's period is still open. T-059 runs it before the
  launch, and every public deploy after the launch runs it (the deploy workflow
  of T-052, made a gate by T-059).

## 9. Step by step, with the commands

Every command runs from the repository root. `--preview-url` is the origin of
the preview, for example `https://prelaunch.<project>.pages.dev`.

1. **Check the three conditions of §2.**
2. **Prepare** (coordinator, on `main` at the preview's commit, clean tree):
   ```powershell
   uv run sondaje pipeline
   uv run sondaje reply-check
   uv run sondaje reply-notice --preview-url https://prelaunch.<project>.pages.dev --date <day 0> --data-version <value in the preview footer>
   ```
   This writes, for each house, `build/replies/<notice_id>/notification.txt`,
   `reminder.txt` (the reminder, ready for day 7) and `findings.csv` (the
   snapshot). Nothing is recorded yet. The coordinator gives the owner the
   letters and checks that the `data_version` is the preview's.
3. **Send** (owner):
   1. Find one contact address per house, preferably a generic institutional
      address published on its site. Keep the addresses outside the
      repository.
   2. Add each address to the access policy ([deploy.md](deploy.md) step 4.3)
      and check with a private window that the preview asks for a code. Add
      a colleague's address when a house asks (the letter offers it).
   3. Send each house its `notification.txt`: the first line is the subject,
      the rest is the body. Use the project's mailbox, one email per house,
      all on the same day. Keep the sent emails.
   4. Tell the coordinator the sending date for each house.
4. **Record** (coordinator, on a `chore/T-000-…` branch from the same commit):
   ```powershell
   uv run sondaje reply-notice --preview-url https://prelaunch.<project>.pages.dev --date <day 0> --data-version <same value> --record
   uv run sondaje validate
   ```
   Commit `data/replies/` and open a PR. If a house was sent its letter on
   another day, run the command for it separately with `--pollster <id> --date
   <its day>`.
5. **A reply arrives** (owner forwards the text without signature blocks or
   contact details; coordinator records):
   1. In `data/replies/replies.csv`: `status = replied`, `reply_date`,
      `reply_types`, `published`, `source_type = pollster`, `retrieved_at`.
   2. The text to publish, verbatim, in `data/replies/texts/<notice_id>.txt`
      (§5.3).
   3. `uv run sondaje reply-letter acknowledgement <notice_id>` writes the
      acknowledgement to `build/replies/<notice_id>/acknowledgement.txt`; the
      owner sends it within 2 working days; record `acknowledged_date`.
   4. Follow §5 for each reply type.
6. **Day 7:** `uv run sondaje reply-check` lists the reminders that are due.
   The owner sends `reminder.txt` (or `uv run sondaje reply-letter reminder
   <notice_id> --preview-url …` to render it again); record `reminder_date`.
7. **After the deadline:** record `no_reply` for the houses without a reply
   (`sondaje validate` warns, R-119, until the outcome is recorded); remove the
   contacts from the access policy when no period is open for them.
8. **After a correction or an update of the data:** `uv run sondaje
   pipeline; uv run sondaje reply-check`. On a material change, redeploy the
   preview, then repeat steps 2 to 4 with `--kind update` for the houses
   listed (the command refuses a house without a material change).
9. **Before the launch and every public deploy:** `uv run sondaje
   reply-check --publication` must pass.

## 10. Record keeping and privacy

- **Public record** (`data/replies/`, DATA_MODEL.md §11): for each notice the
  house, the dates (sent, reminder, deadline, reply, acknowledgement), the
  `data_version`, the snapshot, the reply types, whether it is published, and
  the published texts. `uv run sondaje validate` checks it (R-110 to R-119),
  and `--against main` checks that it is only appended to.
- **Never in the repository:** contact names, email addresses, phone numbers,
  the emails themselves, signature blocks, and anything in a reply that the
  house did not ask us to publish. The owner keeps the correspondence in the
  project mailbox for as long as the house's findings are on the site, so
  that any question about what was sent and when can be answered.
- **The access policy** holds the contacts' addresses only during their
  periods (Cloudflare Zero Trust, owner's account).
- The record's own entries are neutral, like every note (ADR-0003): they say
  what was sent and received, never what a house intended.

## 11. Decisions and changelog

The five decisions of T-053 (reasons in the task's Log):

1. **Period:** 14 calendar days, deadline included; one reminder on day 7;
   one extension of at most 7 days on request.
2. **What is sent:** the link to the whole pre-launch preview behind the
   access policy, plus links to the house's data and the methodology; a PDF
   only on request.
3. **Publishing replies:** verbatim, the house's words only, at most 300
   words on the card or a link to the house's own full text; objections with
   our answer only with the house's agreement; only personal data removed.
4. **New notices:** the material changes of §8; before and after the launch,
   a material change waits for a new 14-day period before publication; the
   `reply-check --publication` gate enforces it.
5. **Where things live:** the letters in
   `src/sondaje/replies/letters_ro.toml`, the card copy in
   `locale/ro.toml [reply]`, the record in `data/replies/` (CSV snapshot,
   DATA_MODEL.md §11).

The owner's commitments on PR #63 (2026-12-02), written into the letters by
T-054 stage 1b:

- **Q1:** a statement received after the deadline is published within 7 days
  of receipt (§3: counted from the version to publish, on the preview until
  the launch; if the check time of Q3 ends later, at the latest the day after
  it ends).
- **Q2:** every data correction and methodological objection received by the
  deadline is settled before the launch (§5.1, §5.2; for an update notice,
  before the deploy that publishes the changed findings).
- **Q3:** after personal data are removed from a statement, the house has 3
  working days, unless it confirms sooner, to check the edited text before it
  is published (§5.3).

Changelog:
- 2026-12-02 (T-053): first version.
- 2026-12-02 (T-054 stage 1): the letters changed after the wording scan and
  the adversarial review ([adversarial-review.md](legal/adversarial-review.md)):
  §1 (pinned data link, what the results and the grade do not show, access
  help), §2 (access again on request), §3 (extension requests until the
  deadline inclusive, confirmed in writing), §5.1 (wider data correction),
  §5.3 (only the marked statement is published; the edited text is sent
  before publication).
- 2026-12-07 (T-054 stage 1b), v1.2: the owner's commitments Q1 to Q3 (PR
  #63) in the letters and here: §2 (launch after the corrections and
  objections received in time are settled), §3 (a late statement within 7
  days of receipt), §5.1 and §5.2 (settled before the launch), §5.3 (3
  working days to check an edited statement), §11.
- 2026-12-07 (T-057): pointers only, no change to the procedure: §5.1 names
  the changelog file and page, §7 notes that `data_date` also leaves out
  `data/changelog/`.

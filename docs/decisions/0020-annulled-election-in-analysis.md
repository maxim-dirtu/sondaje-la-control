# ADR-0020: An annulled election in the analysis (pres-2024-r1)

- **Status:** Accepted (draft from T-061, numbered 2026-12-02; the owner adopted Option D on PR #56)
- **Date:** 2026-12-02
- **Related:** T-061, ADR-0003, ADR-0007, ADR-0010, ADR-0016, M-1.3, M-1.6, M-4.4,
  M-5.1, M-5.2

## Context
T-061 adds `pres-2024-r1`, round 1 of the 2024 presidential election (24 Nov 2024),
to `data/` with `status = annulled`:
- The Constitutional Court (Hotărârea no. 32 of 6 Dec 2024, Monitorul Oficial
  no. 1231 of 6 Dec 2024) annulled the whole 2024 presidential electoral process
  after round 1 and ordered it to be held again in full. The decision states that
  the free expression of the vote was affected during the campaign.
- The official round-1 result (BEC, PV RFT1 of 26 Nov 2024) is still the count of
  the votes cast, and the polls of that campaign estimated that vote. So poll
  errors against it can be measured like any other round.
- The round has an unusually large miss shared by every house. Călin Georgescu
  received 22.94% of the valid votes (21.02% domestic, 43.16% diaspora). The poll
  indexes show him in single digits in the last week; for example, AtlasIntel's
  15–20 Nov poll as reported by Euronews has 6.2%. These polls are listed in the
  T-061 inventory but are not collected yet. In the same Euronews report Marcel
  Ciolacu has 24.3%, against his 19.15% of the valid votes (20.70% domestic).
- Today the pipeline has no notion of status. `prep` does not carry
  `elections.status`, so `annulled` by itself neither excludes nor down-weights
  anything. T-061's analysis scope keeps the round out of every metric until the
  polls are collected. A later task brings it in, and this ADR decides how.

What the round would change (M-5.2, M-4.4, M-5.1):
- **`N`, elections covered** (elections with a final poll in the 28-day window).
  On the T-061 inventory, all four houses have a round-1 poll ending within 28 days
  of the vote: AtlasIntel 20–22 Nov, Verifield 20–21 Nov, Sociopol 4–8 Nov (dates
  to be confirmed) and CURS 30 Oct–5 Nov. Counting the round raises `N` by one for
  each house, and it moves the shrinkage `N/(N+3)` from 0.50 to 0.57 for a house
  at `N = 3` → 4. Verifield goes from 1 to 2 elections, which is still no grade.
- **The common miss `γ`** (M-4.4). The model was built for this case. `γ_E,j`
  absorbs what all houses missed together, so the peer-relative `b` stays
  interpretable. But the result-anchored primary quantity `m = b + γ` includes
  `γ`. M-5.1b scores `max_j |m̄_h,j| × P(sign)`. Georgescu is a separate entity in
  this round only (his 2025 candidacy was rejected), so his `m̄` is this one
  election. It would be about −15 pp for every house with a final poll, and it
  would set M-5.1b for all of them. The bias component would then rank houses
  mostly by how close their final poll came to one shared miss. It would not
  measure a lean that repeats.
- **Public wording.** Each page and export that uses the round must say that the
  election was annulled, by whom and when, and that the comparison is with the
  official count of the votes cast. It must say nothing about the candidates or
  the campaign beyond the Court's own words (ADR-0003). A house's error on this
  round is a deviation from the count. It is not a finding about the annulment.

## Decision (Option D, adopted by the owner on 2026-12-02)
**Option D: descriptive use, outside the grades, with a sensitivity run (Option
C) and a notice everywhere the round appears.**
1. The round enters every **descriptive** metric (M-2 errors and house effects,
   M-3 campaign behaviour, M-4 tests and the Bayesian model, reported per
   election) and the election's page. A notice states the annulment (Constitutional
   Court decision no. 32/2024) and that the reference is the official count of the
   votes cast.
2. The round does **not** count for **grades**: not in `N` (M-5.2, M-5.1e), not in
   the M-5.1a average, not in the M-4.4 fit whose `m̄` feeds M-5.1b, and not in the
   M-5.1d rates. In configuration terms, the analysis scope gets a second list,
   `graded_elections ⊆ analysis_elections`. Every M-5 input is computed on
   `graded_elections`, and `pres-2024-r1` is in `analysis_elections` only.
3. A **sensitivity variant** of `sondaje trust` adds the round to
   `graded_elections` and reports how each grade, score and certainty level moves.
   The report shows it next to the default.
4. `prep` carries `elections.status`, so that exports and pages can show the
   notice and an export consumer can filter on it.

Why this default: the round is real evidence about the polls, and the shared
miss is itself a finding worth showing. But a grade is a summary of a house's
repeated behaviour (ADR-0010). One exceptional round, annulled by the competent
authority, would dominate M-5.1b for every house and add a full election to `N`.
The sensitivity run keeps the effect visible and lets the owner revisit the
choice with numbers.

## Consequences
- The later task that brings `ep-2024` and `pres-2024-r1` into the analysis must
  implement a second scope list (`graded_elections`), filter the M-5 inputs on
  it, add the `trust` sensitivity variant and carry `status` through `prep` to the
  site and the exports. It updates METHODOLOGY (M-5.2, M-5.5) and the copy of the
  election page (locale files).
- `N` grows only with held elections. `ep-2024` adds an election to `N` for CURS
  (23–30 May 2024, 10 days before the vote) and Sociopol (17–22 May, 18 days).
  AtlasIntel's only ep-2024 poll found ended 61 days before the vote, and
  Verifield has none.
- Per-election results for the round are shown, so a reader can still see each
  house's miss and the common miss `γ`.
- Two lists of elections must be explained once, on the methodology page.

## Alternatives considered
- **A. Full weight.** Treat the round like any other election. This is the
  simplest option, and it uses all the evidence. Rejected as the default because
  one shared, exceptional miss would decide M-5.1b for every house and add one to
  `N`. Grades would move because of an annulled round.
- **B. Entry with a notice.** This is A plus a notice on every page. The notice
  fixes the wording but not the numbers, so the objection to A holds.
- **C. Sensitivity analysis only.** The round enters no published metric, only a
  sensitivity run. This is cautious, but it hides real, measurable poll errors
  from the election page and from the campaign metrics. It is kept as part of the
  default (point 3), not as the whole treatment.
- **D. Exclusion from grades** (recommended, with C and the notice). The round is
  in the descriptive metrics and out of everything that feeds a grade.
- **Down-weighting** (for example half weight in `N` and in the M-5 averages).
  Rejected because the weight would be arbitrary and hard to explain. It also
  needs changes to M-5.2 and M-5.5 that no other case uses.

# ADR-0016: The official result is the primary reference; other houses are context

- **Status:** Accepted
- **Date:** 2026-11-30 (owner decision given in chat with the coordinator)
- **Related:** ADR-0003, ADR-0008, ADR-0010, M-1.3, M-1.4, M-2.1, M-2.5,
  M-3.2, M-3.3, M-3.4, M-4.4, M-5.1, T-030, T-033, T-034, T-035, T-040, T-043

## Context
The prototype's most visible screens (the heatmap, the key findings and the
pollster card) compare each house with the **average of the other houses**
(M-2.5 relative house effect, M-3.2 campaign house effect). That measures who
is *different from the group*, not who is *wrong*. If four of five houses
overstate a party, the accurate fifth house looks "biased" the other way. The
owner pointed out this pattern in the prototype: a house shown far "above the
others" on a party was among the closest to the official result.

The owner reviewed the prototype and rejected this lead framing. He shared his
own spreadsheet for another country (not added to the project): every poll of
the whole year compared with the official result (domestic-only for polls of
residents), per party, with the signed deviation colour-coded, a mean per
house, and a short verdict per party. He wants that simplicity, with less text
and plain words: the site is not a platform for statistics PhDs.

Two points follow from the data itself. A poll fielded months before the vote
measures the opinion of that moment, so a single early deviation from the
result is not by itself an error. What is worth reporting is a **consistent**
direction over the campaign, ending in a final poll that misses on the same
side.

## Decision
1. **The official result is the primary reference.** Every screen that
   judges a house compares its polls with the official result (on the
   comparison basis of M-1.4: domestic for polls of residents, total where the
   poll includes the diaspora). The comparison with the other houses stays,
   but as **secondary context**, for example to answer "were they all wrong
   together?" (the common miss).
2. **All polls of the campaign are shown**, each with its signed deviation
   from the result. The **summary verdict** weights the last weeks more and
   rewards a **consistent direction**: the polls fall on the same side of the
   result, and the final poll misses on that same side. A single early
   deviation is not by itself an error.
3. **Verdict wording** (Romanian, public copy): "a pus constant {party} mai
   sus decât rezultatul", "a pus constant {party} mai jos decât rezultatul"
   and "aproape de rezultat", plus "neclar" and "date insuficiente". Never a
   word that implies intent ("intenționat", "plătit", "manipulare"): ADR-0003
   holds. The categories are `constant_above`, `constant_below`, `close`,
   `unclear` and `insufficient_data`; their thresholds are decided and
   documented in T-034, not tuned to the data.
4. **Less text, simple words.** Each screen says the main result in one line;
   statistical detail (intervals, tests, the weighting) goes to the "Cum
   măsurăm" page.
5. **The Bayesian bias model (T-040) is paused** until this decision is
   implemented (T-034), so that its bias term is checked against it.

The owner also decided not to add the Moldova data used in his spreadsheet to
the project.

## Consequences
- **ADR-0010 is amended:** the pollster card's balanced lead is accuracy
  against the **official result**, not against the other houses. The rest of
  ADR-0010 (provisional grades, "no grade yet", certainty) is unchanged.
- **M-2.5, M-3.2, M-3.3 and M-3.4 outputs stay** (they are delivered,
  tested and useful), but they are shown as **secondary context**, not as the
  lead. METHODOLOGY notes this at the top of M-2.5 and M-3.2.
- **The common miss across houses** (all houses on the same side of the
  result) is surfaced as a **primary finding** when present, because a shared
  miss is not a house's own deviation.
- **T-043 (trust score)** must be result-anchored first: accuracy against the
  result leads, and the peer-based metrics are secondary inputs.
- **T-040** is paused; when it resumes, check that the bias term of M-4.4 is
  anchored on the result (its errors are signed errors against the result).
- **New tasks:** [T-034](../../tasks/T-034-result-anchored-campaign-accuracy.md)
  (the pipeline: per-poll deviations, per-house summaries, the common miss and
  the verdicts, with a new METHODOLOGY section) and
  [T-035](../../tasks/T-035-result-first-redesign.md) (the redesign of the
  prototype to lead with the result).
- The T-033 prototype is superseded in its lead framing; its charts, routes
  and states stay until T-035 replaces what is needed.
- Harder: the page must show many polls per house without becoming a table to
  study. That is the design problem of T-035.

## Alternatives considered
- **Compare with the other houses only (the current prototype).** It shows who
  is different from the group, and it labels the one accurate house as the
  outlier when the others miss together. Rejected by the owner.
- **Compare with the result only and remove the comparison with the other
  houses.** Simpler, but it hides the common miss ("all houses were wrong
  together"), which needs the peer view to be seen. Rejected by the owner.

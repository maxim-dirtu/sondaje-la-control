# Methodology Specification

**Version:** 0.1 (draft) · **Status:** working default, to be revised as tasks are delivered

This document is the single source of truth for every calculation. Section IDs
(`M-x.y`) are **stable**: never renumber them. Deprecated sections are kept and
marked as deprecated. Code cites these IDs in docstrings.

## Notation

| Symbol | Meaning |
|---|---|
| `s_j` | Poll share for party/candidate `j`, normalized (M-1.1), in [0,1] |
| `r_j` | Actual result share for `j`, in [0,1] |
| `k` | Number of parties/candidates compared in an election |
| `n` | Poll sample size |
| `h` | House (pollster), `E` election, `t` fieldwork end date |

All errors are expressed in **percentage points (pp)** unless stated otherwise.

---

## M-1 Data preparation

Implemented by `sondaje.prep` (T-020): one call turns the canonical CSVs into
one row per (poll, compared entity), plus one row per poll with its
eligibility flags, plus a log of every adjustment. Every poll is kept, including
the ones excluded from the metrics, so that they can be shown. The tunable
values named below (`share_base_priority`, `lt_fraction`, …) live in one
configuration object (`sondaje.config.MethodologyConfig`).

### M-1.1 Normalization to valid votes
Polls report undecided/refuse/other, but results do not. Remove those categories
and rescale:
`s_j = raw_j / Σ_i raw_i` over named parties/candidates (+ "others" if the
result also contains an "others" bucket built the same way).

- **Vote options** are the options of type `party`, `alliance`, `candidate`,
  `independent` (named) and `other` ("others"). Every other `option_type`
  (undecided, non-response, would not vote, none, blank or invalid, other
  non-vote answers) is removed.
- **Share base (OI-1).** When a poll publishes several share bases, the first
  one in this order that has at least one vote option is used:
  `expressed_option`, `all_respondents` (normalized), `likely_voters`,
  `other_subset` (`share_base_priority`). `expressed_option` is the pollster's
  own figure over valid answers, the one the public sees. `all_respondents`
  describes the same respondents, so after normalization it differs only by
  rounding. `likely_voters` and `other_subset` add a filter that is described
  only in `notes` and differs between houses, so they are used only when
  nothing else is published.
- **Values published as "<x" (OI-2)** (`share_qualifier = lt`) enter as
  `x · lt_fraction`, default `lt_fraction = 0.5` (that is, x/2). The poll and
  the affected row are flagged (`has_lt`), and each value is logged. T-025 tests
  `lt_fraction` = 0 and 1 as sensitivity.
- **Partial toplines.** When `topline_coverage = partial` and the base is
  `expressed_option`, the unpublished remainder (100 minus the sum of the
  published vote shares, when positive) is added to "others" before
  normalization, and the adjustment is logged. Spreading it over the published
  options would inflate them. With any other base the remainder may hold
  non-vote answers, so the published options are normalized as they are.
- **Sample size `n` (OI-5)**, used from M-3.4 and M-4.1 onward, is the number of
  respondents behind the normalized shares: `sample_size_expressed` when
  published; otherwise `sample_size` × the share of all respondents who named
  a vote option, when the poll publishes an `all_respondents` base ("<x"
  values as above); otherwise `sample_size`, which overstates `n` (so it
  understates sampling error). The method used is stored per poll
  (`n_method`). `n` is empty when no sample size is published.

### M-1.2 Comparison set
Compare only entities present in both the poll and the result. Entities below a
threshold (default 1% in the result) are merged into "others". This prevents
small-party noise from dominating the log-odds metrics.

- The threshold applies to the result share in the poll's target scope
  (M-1.4). A contestant exactly at the threshold is kept.
- "Others" is built the same way on both sides, so both sides sum to 1. In the
  **result**, it holds every contestant that is not compared on its own: those
  below the threshold, and those the poll does not name. In the **poll**, it
  holds the `other` options, the named contestants below the threshold, and
  the partial-topline remainder (M-1.1). A poll without an `other` option
  therefore has `s_others = 0`.
- The "others" row is part of the comparison (and counts in `k`) whenever
  either side is above zero. Each merge into "others" is logged.

### M-1.3 Accuracy window and recency weight
- Only polls with fieldwork **ending ≤ 28 days** before election day are used for
  accuracy metrics (parameter `window_days`, default 28; owner decision
  2026-11-22, [ADR-0012](decisions/0012-mvp-pollsters.md); previously 21).
  `days_before_election` = election day − `fieldwork_end`, in days; a poll
  exactly 28 days out is inside the window.
- Weight: `w = exp(−days_before_election / τ)`, `τ = 7` by default.
- The "final poll" of a house is its latest poll inside the window that is
  eligible under M-1.7. "Latest" means the latest `fieldwork_end`; ties go to
  the later `published_date`, then to the larger `poll_id`.
- **Scenarios (OI-3).** A poll with `headline = false` (a scenario or a second
  question of the same survey) is excluded from every metric, so that a survey
  counts once. It is kept, prepared, and shown for transparency.
- **No fieldwork end (OI-4).** A poll without a published `fieldwork_end` has
  no date `t`, so it is excluded from every metric: all of them are windowed
  (this window, and the campaign window of M-3). `fieldwork_start` and
  `published_date` are not used as a substitute. The poll is kept and shown, and
  the missing dates lower its transparency score (M-5.3).

### M-1.4 Domestic vs. total result
Most Romanian polls sample the resident population only. The default comparison
target is the **domestic (in-country) result**. A pollster that explicitly
includes the diaspora is compared to the total. The target used is stored per
poll.

### M-1.5 Alliances, withdrawals, rounds
- An alliance mapping table maps poll entities to result entities (e.g. joint
  lists).
- A candidate who withdraws after the poll, or who is not on the final ballot,
  is excluded, and the remaining shares are renormalized. The adjustment is
  logged.
- Each presidential round is a separate election `E`.
- A lean toward a party in presidential elections is attributed through the
  candidate → supporting-party mapping (I-016). When a candidate has several
  supporting parties, the error is attributed to the candidate only, until a
  rule is specified.
- **Parties on another party's list** (`ran_on_list_of` in the entity map,
  DATA_MODEL 1.1): a party that filed no lists of its own, and whose
  candidates ran on another contestant's lists under a party-level
  arrangement, is treated like an alliance member. Its poll share is added to
  the host contestant's share before normalization (M-1.1). The adjustment is
  logged.
- **Poll shares for entities with no result entity** (`not_registered`, for
  example ADU in 2024): only that share is dropped, and the remaining shares
  are renormalized. The poll is kept, and the adjustment is logged. (Owner
  decision, 2026-11-22.)
- The `entity_map` relations apply to every poll of the election, whatever
  their `effective_date`: the poll is compared with the ballot as it was on
  election day. Shares that map to the same contestant are added.
- A candidate's "supporting party" is the party or alliance that nominated or
  endorsed the candidate (`candidate_support.csv`). It is recorded only when
  there is exactly one; with none or several, the error stays with the
  candidate.

### M-1.6 Independence unit
Polls from the same house for the same election are **not independent**. The
statistical unit for cross-election inference is the pair `(house, election)`
(`unit_id` in the prepared tables).

- **Presidential rounds.** Each round is a separate election `E` (M-1.5), and
  so a separate unit, even though the two rounds of one election are about two
  weeks apart and polled by the same houses, so their errors are unlikely to
  be independent (owner decision, 2026-11-28). Averaging the house effects of
  the rounds into one unit per (house, presidential election) is a
  sensitivity option of the significance tests only (`rounds = combined`,
  `sondaje significance --rounds combined`); it never changes M-2 or M-3.

### M-1.7 Publication timing
A poll whose first publication (`published_date`) is **on or after election
day** is shown to users, with an explicit notice that it was published after
the vote, but it is **excluded from every calculation**: errors (M-2), market
average and campaign metrics (M-3), significance (M-4), and the trust score
(M-5). It can never be a house's final poll (M-1.3); the final poll is the
latest poll published before election day. Owner decision 2026-11-22
([ADR-0012](decisions/0012-mvp-pollsters.md)).

---

## M-2 Accuracy & error metrics

### M-2.1 Signed error
`e_j = 100 · (s_j − r_j)`. Positive values mean overestimation; negative values
mean underestimation.

### M-2.2 Mean absolute error
`MAE = (1/k) · Σ_j |e_j|`

### M-2.3 Total error ("misallocated share")
`TE = ½ · Σ_j |e_j|`

### M-2.4 Log-odds accuracy (Arzheimer & Evans, 2014)
`A'_j = ln[ (s_j/(1−s_j)) / (r_j/(1−r_j)) ]`, `B = mean_j |A'_j|`.
On this scale, errors on small and large parties are comparable.

### M-2.5 Relative house effect (final polls)
> **Secondary context (ADR-0016).** The reference here is the other houses, not
> the result: this measures who differs from the group, not who is wrong. The
> primary comparison is with the official result (M-2.1, and the campaign-long
> view of T-034). The values stay and are shown as context, for example
> whether all houses missed together.

`he_{h,j,E} = e_{h,j,E} − ē_{−h,j,E}`, where `ē_{−h,j,E}` is the recency-weighted
mean signed error for `j` at election `E` of the final polls of the **other**
houses (leave-one-house-out, as in M-3.2; weights `w` from M-1.3). Both errors
are taken on the common comparison set of `E` (M-2.8). This separates the
house's own error from an industry-wide miss. In the MVP, "the other houses"
means the houses in the dataset. Whether to use a broader reference market is
open (I-013).

### M-2.6 Relative accuracy
`RA_{h,E} = MAE_{h,E} − median_{h'≠h}(MAE_{h',E})`, with every `MAE` taken on
the common comparison set of `E` (M-2.8). Negative values mean the house was
closer to the result than the median of the other houses.

### M-2.7 Conventions and edge cases (T-021)
Choices the formulas above leave open. Implemented by `sondaje.metrics.errors`.

- **Inputs.** The metrics are computed on the prepared tables of M-1, never on
  raw shares. They exist only for `eligible` polls (M-1.3, M-1.7): scenarios,
  polls published on or after election day, and polls without a fieldwork end
  have none. A poll outside the accuracy window keeps its metrics, flagged
  `in_window = false`; accuracy summaries and the final poll (M-1.3) use
  in-window polls only.
- **The comparison set.** `k` counts every compared entity, the "others" bucket
  included (M-1.2), so `MAE` is the mean over `k` rows. `e_j` is always defined
  and finite. An entity of the result that the poll does not name is already in
  the "others" of both sides (M-1.2), so no entity is missing at this stage. A
  prepared row without `s` or `r` is an input error, and is never filled in.
  Houses may name different numbers of parties, so `k` differs between polls of
  the same election and `MAE` is not computed over one common set. Comparisons
  between houses (M-2.5, M-2.6) therefore use a common comparison set (M-2.8).
- **Total error.** Because both sides sum to 1 over the comparison set, the
  `e_j` of a poll sum to 0, and `TE` equals the sum of its overestimates (and of
  its underestimates).
- **Undefined log-odds (default).** `A'_j` is undefined when `s_j` or `r_j` is 0
  or 1. This happens, for example, when a poll publishes no "others" option
  while the result has some, or when a named party is published at 0. Such a
  term is **left out of `B`**, so `B` is the mean of `|A'_j|` over the `b_terms`
  defined terms. The number left out (`b_undefined = k − b_terms`) is reported
  next to every `B`. `B` is empty when no term is defined. The term still counts
  in `k`, `MAE`, and `TE`, where it is a finite error. Reason: a zero share is
  often a format artefact (no "others" published, rounding), and any
  substitute value would dominate `B`.
- **Undefined log-odds (sensitivity).** With the option `zero_floor = f`
  (default: none), both shares are first clipped to `[f, 1 − f]`, so that every
  term is defined and a missing share counts as a large error. T-025 may tune
  `f`.
- **Units.** `e`, `MAE`, and `TE` are in pp; `A'` and `B` are dimensionless
  (natural log).

### M-2.8 Comparisons between houses (T-022)
Choices M-2.5 and M-2.6 leave open. Implemented by `sondaje.metrics.relative`.
The results are **descriptive**: they carry no significance test until M-4
(T-024), and a difference between houses can be sampling noise.

- **Inputs.** The final poll of each (house, election) (M-1.3, M-1.7), with
  its errors from M-2.1 (never recomputed). Each house counts once (M-1.6). A
  house without a final poll in `E` is absent from `E`, both as the house
  compared and in the reference (for example Verifield in `parl-2024-cd` and
  `pres-2025-r1`, [ADR-0012](decisions/0012-mvp-pollsters.md)).
- **Common comparison set.** *Problem:* each poll has its own comparison set
  (M-1.2), so `k` and the content of "others" differ between houses of the same
  election (`parl-2024-cd` final polls: `k` = 12, 8 and 7). A house that names
  more small parties gets a lower `MAE`, because it averages over more small
  errors, and its "others" holds less. *Options:* (a) each poll's own set, as in
  M-2.7; (b) per entity, the houses that name it, without "others"; (c) one
  common set per election; (d) `TE` on each poll's own set. *Choice:* (c). The
  common set of `E` is the named entities that **every** house with a final
  poll in `E` compares on its own, plus one common "others" that holds,
  on both sides, everything else: the entities some house does not name or
  rolls into its "others" (*merged entities*), and each poll's own "others".
  A common entity keeps its M-2.1 row unchanged. The common "others" has
  `s` and `r` equal to the sums over the rows outside the common set, so both
  sides still sum to 1, nothing is renormalized, and its `e` is the sum of the
  merged errors. It counts in `k_common` when any house has a non-zero share on
  either side. *Reason:* every house is then measured on the same entities, and
  "others" means the same thing for every house, so both `he` and `MAE` are
  comparable. (a) is not comparable; (b) leaves "others" out, builds each
  entity's market from a different subset of houses, and cannot compare an
  entity that a house rolls into "others"; (d) still depends on how much each
  house merges into "others", because merging cancels errors of opposite sign.
  *Effect:* a merged entity has no house effect (real data: FD, POT, SENS,
  REPER and DREPT in `parl-2024-cd`, `k_common` = 7). Within an election
  `k_common` is the same for every house, so `MAE = 2·TE / k_common` and `MAE`
  and `TE` rank the houses the same way. Across elections they differ (T-025,
  M-5.1a). Each house's `MAE` on the common set (`mae_common`) can differ from
  its M-2.7 `MAE` (in `parl-2024-cd`, AtlasIntel goes from 2.02 to 3.23 pp).
- **Different targets.** Houses compared with different results (domestic or
  total, M-1.4) are compared through their errors, each against its own target.
  No share is compared across targets.
- **Leave one house out.** *Options:* the reference includes the house itself
  (the formula of version 0.1), or it holds only the other houses. *Choice:*
  the other houses, for both `he` (M-2.5) and `RA` (M-2.6). *Reason:* with the
  house in its own reference, its effect shrinks by its own weight share (by
  half with two equally weighted houses), so a house that deviates by +3 pp
  from all the others does not get +3 pp back. This matches M-3.2. *Effect:* a
  house whose errors are the others' market plus a constant offset gets that
  offset back exactly. With equal weights, the house effects of an entity sum
  to 0 over the houses; with recency weights they need not. With **two
  houses**, `he` is the gap between them and the two are mirror images: they
  do not show which house deviates, and the output says so. With **one
  house**, there is no reference: `he` and `RA` are empty.
- **Market weights.** The other houses' errors are weighted by the recency
  weight `w` of their final polls (M-1.3), as M-2.5 specifies. A final poll far
  from the vote barely counts (`parl-2024-cd`: CURS, 26 days, `w` = 0.02;
  Sociopol, 9 days, 0.28; AtlasIntel, 3 days, 0.65). Equal weights are a
  sensitivity option (`--weighting equal`, T-025). The weights never touch the
  house's own error, so a house whose final poll is early also carries the
  movement of opinion after its poll in its `he` and `RA` (M-3 looks at the
  whole campaign).
- **Median.** `RA` uses the unweighted median of the other houses' `MAE`, as
  M-2.6 specifies. With an even number of other houses it is the mean of the
  two middle values. In the MVP, three houses (`parl-2024-cd`,
  `pres-2025-r1`) give a reference that is the mean of the other two; four
  houses (`pres-2025-r2`) give the middle one of the other three.
- **Units.** `he`, `market_e`, `mae_common`, `te_common`, and `RA` are in pp.

---

## M-3 Campaign-long behaviour

### M-3.1 Market average
For each election `E`, ballot regime, and entity `j`, the market average
`market_j(t)` is the trend of the houses' polls as a function of the fieldwork
end date `t`, with one additive offset per house:
`100·s_{i,j} = market_j(t_i) + δ_{h(i),j} + ε_i`, with `Σ_h δ_{h,j} = 0`.
Implemented by `sondaje.metrics.market` (T-023); the parameters are in the
tunable-parameters table.

- **Polls.** The campaign polls of M-3.2 that report `j`, as normalized shares
  (M-1.1) in pp. Every poll counts once: no weight for sample size or recency.
- **House offsets `δ`.** Fitted by backfitting with a Gaussian kernel mean
  (local constant, `bandwidth_days` = 14, the kernel's standard deviation) as
  the trend, solved exactly. The offsets sum to zero with **equal weight per
  house**, so the market is the level of the average house, not of the house
  that publishes most often. A kernel mean has no slope, so a difference
  between houses that the polls cannot separate from a trend (for example,
  houses with one poll each on different dates) is attributed to the houses,
  not to a trend. The trend is learned from changes within a house and from
  houses that polled at the same time.
- **Curve.** Local linear regression with the same Gaussian kernel on the
  house-adjusted polls `100·s_{i,j} − δ_{h(i),j}`. Local linear follows a
  trend up to the first and last poll, where a kernel mean would lag. It is
  used up to `max_extrapolation_days` = 7 days outside the date range of the
  fitted polls; further out, the kernel mean is used (no trend extrapolation).
  The method used at each date is recorded in the output.
- **Support.** The market is defined at `t` only if a fitted poll ends within
  `max_gap_days` = 28 days of `t`.
- **Ballot regimes.** A poll from which M-1.5 dropped at least
  `regime_min_dropped` = 10 pp for an `excluded` or `withdrawn` entity asked
  about a ballot that changed later. Such polls form their own regime (for
  example, the `pres-2025-r1` polls that included Călin Georgescu, whose
  exclusion became final on 2025-03-11), and the market is fitted separately
  per regime: it never smooths across a change of the ballot.
- **Per entity.** Each `j` is smoothed separately. The market shares sum to 1
  across entities only when every poll names the same entities (for example,
  a round-2 head-to-head).
- **"Others"** (M-1.2) holds different options in different polls, depending on
  how many options a house names. Its market and house effect therefore also
  reflect how a house publishes, not only how it measures.
- **Target scope.** Polls of the `domestic` and `total` scope (M-1.4) are
  pooled as published.

### M-3.2 Campaign house effect
> **Secondary context (ADR-0016).** The reference is the other houses' market,
> not the result: a house that is closest to the result can still show a large
> deviation here when the others miss together. The primary campaign-long view
> is the deviation from the official result (T-034). This section stays as
> context.

`che_{h,j,E} = (1/m) · Σ_i ( 100·s_{h,j}(t_i) − market_j^{(−h)}(t_i) )`, the
mean over the `m` evaluated campaign polls of house `h` that report `j`, all
ballot regimes together. `market^{(−h)}` is the M-3.1 market fitted **without
that house's polls** (leave-one-house-out), in the poll's own regime. Every
evaluated poll weighs the same (the M-1.3 recency weight is for final-poll
metrics only).

- **Campaign window.** Eligible polls (M-1.3 OI-3 and OI-4, M-1.7) whose
  fieldwork ends at most `campaign_days` (default 120) days before election day.
- **Evaluated polls.** A poll is evaluated only where `market^{(−h)}` is
  defined (another house polled `j` within 28 days, in the same regime). This
  covers a house that is the only one polling in a period. Both counts are
  reported (`n_polls`, `n_evaluated`). With no evaluated poll, `che` is empty
  (status `no_reference`).
- **Uncertainty.** `se = max(se_sampling, se_spread)`.
  `se_sampling`: `che` is a linear function of the house's polls and of the
  reference polls; this is its sampling error, with
  `Var(100·s_i) = 100²·s(1−s)/n · deff` (M-4.1, `n` from M-1.1 OI-5).
  `se_spread`: the standard deviation of the `m` deviations divided by `√m`
  (`m ≥ 2`). It also reflects how much the deviation changes over the
  campaign. The interval is `che ± 1.645·se` (90%, as in M-4.4).
- **Status.** `ok` with `m ≥ min_polls` (default 3), otherwise `few_polls`.
  These estimates are shown with their interval and a "few polls" notice.
- **Reading.** The reference is the average of the *other* houses, not the
  result: a positive `che` means the house showed `j` higher than the other
  houses did at the same time. Neither uncertainty term covers the choice of
  the reference houses; in the MVP the reference is the other three houses
  (I-013).

### M-3.3 Convergence flag
The flag is raised when `|che|` over the early campaign is large and the gap
closes sharply in the final window:
`|che_early| ≥ c1` and `|he_final_vs_market| ≤ c2·|che_early|`.
Defaults: `c1 = 2 pp`, `c2 = 0.33`. They are **not validated** (T-042): the
calibration grid is in `build/convergence/calibration_grid.csv`. Implemented by
`sondaje.metrics.convergence` (T-042); the reference is the other houses'
market, not the result (see the note on M-3.2).

- **Early campaign.** `che_early` is the M-3.2 campaign house effect over the
  house's campaign polls that end more than `window_days` (M-1.3) days before
  election day, against the same leave-one-house-out market, with its 90%
  interval; it needs `min_polls` evaluated polls.
- **Final gap.** `he_final_vs_market` is the M-3.2 deviation of the house's
  final poll (M-1.3) from that market at its fieldwork end.
- **Edges.** Both comparisons include the edge; the rule is symmetric around
  the market.
- **Interval.** The flag also requires the 90% interval of `che_early` to
  exclude 0 (the default; `require_early_interval`).
- **Insufficient data.** A unit without `che_early` (no early poll, no
  reference, fewer than `min_polls`) or without a final deviation (no final
  poll, entity not in it, no market at its date) is `insufficient_data`;
  nothing is imputed.
- **Scope of use.** Flags on "others" (M-1.2) are kept in the output but do
  not count in the M-5.1d penalty. Ballot regimes (M-3.1) are pooled in
  `che_early`, as in M-3.2.

### M-3.4 Herding
`ratio = Var_observed(s_{h,j}) / Var_expected`, where
`Var_expected = mean( s(1−s)/n · deff )` plus the variance of the market trend
over the same period. A `ratio` well below 1 (default flag: < 0.5, minimum 5
polls) means the house's polls are more stable than sampling theory allows.
Implemented by `sondaje.metrics.herding` (T-041).

- **Unit.** (house, entity, election), on the M-3.2 campaign polls; "others"
  (M-1.2) is excluded. There is no pooling across elections.
- **Market term.** The variance of the leave-one-house-out market (M-3.2) at
  the house's poll dates, minus its expected sampling noise.
- **Variance.** Both variances use `ddof = 1` **within ballot regime** (M-3.1),
  pooled (`df = n_used − n_regimes`). `Var_expected` uses the M-4.1 variance
  with `n` from M-1.1 OI-5.
- **Minimum.** `df + 1 ≥ herding_min_polls` (5). Below it, with no `n`, or with
  `Var_expected ≤ 0`, the unit is `insufficient_data` (the ratio and flag stay
  empty).
- **Uncertainty.** Reported with the χ² 90% interval and a one-sided p-value.
  The flag is `ratio < herding_flag`. The M-5.1d penalty also requires the
  upper end of the 90% interval to be below 1.
- **Reading.** A low ratio is descriptive (weighting to targets, smoothing, or
  a stable electorate can produce it); it says nothing about a motive
  ([ADR-0003](decisions/0003-neutral-language.md)).

### M-3.5 Campaign accuracy against the result
The **primary** campaign-long view
([ADR-0016](decisions/0016-official-result-as-primary-reference.md)): every
poll of the campaign is compared with the **official result**, not with the
other houses. A poll fielded months before the vote measures the opinion of
that moment, so one early deviation is not by itself an error; the verdict
weights the last weeks more and asks for a **consistent direction**.
Implemented by `sondaje.metrics.accuracy_campaign` (T-034), command
`sondaje campaign-accuracy`, outputs in `build/campaign_accuracy/`. The
choices and their reasons are in the T-034 Log.

- **Per poll.** For every poll and compared entity `j`: the signed deviation
  `e_j = 100·(s_j − r_j)` (M-2.1) against the result of the poll's target scope
  (M-1.4: domestic for polls of residents, total where the poll includes the
  diaspora), its sampling error `SE_j` (M-4.1, `n` from M-1.1 OI-5),
  `z_j = e_j/SE_j`, and the recency weight
  `w = 2^(−days_before / half_life_days)` (`half_life_days` = 28). Every poll
  recorded is listed. A poll **enters the house summary** (status `ok`) only
  when it is eligible (M-1.3 OI-3, OI-4, M-1.7), ends at most `campaign_days`
  (120) days before the vote (M-3.2), asked about the final ballot (regime
  `final_ballot`, M-3.1), names `j`, and has an `n`. Otherwise the row is
  `excluded` (`not_headline`, `outside_campaign_window`, `different_ballot`) or
  `insufficient_data` (`published_on_or_after_election_day`,
  `no_fieldwork_end`, `no_results`, `no_vote_options`, `entity_not_named`,
  `no_sample_size`, `result_share_0_or_1`). `e` is shown for every eligible
  poll that names `j` (as M-2.7), and is empty otherwise. The entities of an
  election are the named entities that at least one eligible poll compares
  (M-1.2), plus "others".
- **Per-poll side** (stored in `poll_deviations.csv` since T-036, so the UI
  reads it and does not classify): for a row that enters the summary (`ok`),
  names an entity (not "others") and has an `e`, `side` is `close` when
  `|e| ≤ band` (edges included), otherwise `above` or `below` by the sign of
  `e`. `band` is the "close" band (below) of the house's unit, else, for a
  unit without one (`insufficient_data`), the band of the common miss of the
  same election and entity (`band_source` = `unit` or `common_miss`). With
  no band, and for every other row, `side`, `band` and `band_source` are
  empty: a value without a band is never "close".
- **Different ballot.** A poll asked about a ballot that changed later (a
  candidate with at least `regime_min_dropped` pp later excluded or withdrawn,
  M-3.1) is renormalized by M-1.5 as if that candidate's voters split in
  proportion to the others. That assumption cannot be checked against the
  result, so such polls are shown but do not enter the summary
  (`accuracy_regimes = final_ballot`; sensitivity option `all`).
- **Per house, election and entity** (over the `m` polls used):
  `mean_w = Σ w_i e_i / Σ w_i`, and the unweighted `mean_e` for comparison.
  Its uncertainty is `se = max(se_sampling, se_spread)`, with
  `se_sampling = sqrt(Σ w_i² SE_i²) / Σ w_i` and, for `m ≥ 2`,
  `se_spread = sqrt( m/(m−1) · Σ w_i² (e_i − mean_w)² ) / Σ w_i` (with equal
  weights, the standard deviation over `√m`, as in M-3.2). `se_spread` also
  covers the movement of opinion and polls that disagree. The 90% interval is
  `mean_w ± 1.645·se`. `n_eff = (Σw)²/Σw²`.
  **Direction:** `share_above_w = Σ_{e_i>0} w_i / Σ w_i` and `share_below_w`
  likewise (a deviation of exactly 0 is on neither side).
  **Final poll:** the house's final poll (M-1.3: latest eligible poll in the
  `window_days` window, published before the vote), with `final_e` and
  `final_se`.
  **Jump:** `jump = final_e − trend_before`, where `trend_before` is the
  weighted mean (same weights) of the house's used polls before the final poll,
  with `jump_se = sqrt(final_se² + trend_before_se²)` (sampling errors only).
  With no earlier poll the jump is empty (notice `no_earlier_polls`). The jump
  is descriptive: it does not enter the verdict, and a change of opinion near
  the end can produce it.
- **Minimum.** A unit is evaluated (`ok`) when `m ≥ accuracy_min_polls` (3)
  and its final poll is among the polls used. Otherwise it is
  `insufficient_data` (`entity_not_named`, `below_min_polls`, `no_final_poll`,
  `final_poll_not_used`) and every estimate is empty; `final_e` is still shown
  when the final poll names `j`. A unit with exactly the minimum carries the
  notice `few_polls`.
- **"Close" band.** `band_j = max(close_band_min_pp, 1.645 · 100 ·
  sqrt(r̄_j(1−r̄_j) · deff / close_ref_n))`: the 90% margin of error of one
  poll of `close_ref_n` = 1000 respondents (with the design effect) at the
  result share, and at least `close_band_min_pp` = 1 pp. `r̄_j` is the mean
  result share over the polls used.
- **Verdict** (first match wins; categories of ADR-0016; `reason` lists the
  conditions that decided it):
  1. `insufficient_data`: the unit is not evaluated (reason as above).
  2. `close` ("aproape de rezultat"): the 90% interval lies inside
     `[−band, +band]` (edges included; `interval_inside_band`).
  3. `constant_above` ("a pus constant {party} mai sus decât rezultatul"):
     `ci90_low > 0`, `final_e > 0`, and `share_above_w ≥ consistency_min`
     (0.75) (`interval_above_zero`, `final_poll_above`, `consistent_above`).
     `constant_below` is the mirror image.
  4. `unclear` ("neclar"): anything else. `reason` lists the conditions that
     hold: `interval_crosses_band` (the interval overlaps the band without
     lying inside it), `interval_includes_zero`, `final_poll_other_side` (the
     final poll is not on the side of `mean_w`, or is exactly 0),
     `mixed_directions` (the weighted share on that side is below
     `consistency_min`).
  "Others" (M-1.2) gets no verdict: its content differs between houses; its
  deviations are shown in the summary. In a two-candidate round the two
  candidates' deviations are mirror images; both get a verdict, with the
  notice `two_candidate_mirror`. Units whose polls use only the total sample
  size (`n_method = sample_size`) carry the notice `n_method_sample_size`:
  `n` is overstated, so `se` and the interval are too narrow. A unit whose
  polls are compared with different target scopes (M-1.4) carries
  `mixed_target_scopes`: each deviation is against its own target.
- **Common miss** (per election and named entity; "were they all wrong
  together?"): the houses with a final poll that names `j`, one weight per
  house (M-1.6): `mean_final_e = (1/H) Σ_h final_e_h`, with
  `se = sqrt(Σ_h final_se_h²) / H` (sampling only: the houses are the set
  described, not a sample of houses) and the 90% interval. It needs
  `common_min_houses` (3) houses (otherwise `insufficient_data`,
  `below_min_houses`); a house enters when its final poll's row for `j` is
  `ok`. `common_verdict`, first match wins: `close` (interval
  inside the band, `r̄` over the final polls); `all_above` / `all_below`
  (every house on that side and the interval excludes 0); `mixed` (houses on
  both sides); `unclear` (otherwise). `shared_miss` is true for `all_above`
  and `all_below`; it is a primary finding (ADR-0016), and it is not any one
  house's own deviation.
- **Reading.** A verdict describes the polls' position relative to the result
  (a systematic deviation or a statistical lean); it says nothing about a
  motive ([ADR-0003](decisions/0003-neutral-language.md)). The thresholds are
  fixed in advance, not tuned to the data. With few polls per house most
  units are `insufficient_data`, and the common miss rests on 3 to 4 houses
  (I-013). Sensitivity options of the command: `--half-life-days` and
  `--regimes all`.
- **Sensitivity** (T-036): `sondaje campaign-sensitivity` (and section 8 of
  `docs/reports/first-analysis.md`) reruns the verdicts with one parameter
  changed at a time (`half_life_days` 14, 56, equal weights;
  `close_band_min_pp` 0.5, 2; `close_ref_n` 500, 2000; `consistency_min` 2/3,
  1; `accuracy_min_polls` 2, 4; `accuracy_regimes = all`; `result_scope =
  domestic`). On the MVP data 13 of the 17 baseline verdicts are the same in
  every variation; four sit near a threshold and change with the weighting,
  the consistency share or the band (the list is in the report); no verdict
  changes with `result_scope = domestic`. The defaults are unchanged.

---

## M-4 Statistical significance

### M-4.1 Single-poll sampling error
`SE_j = sqrt( r_j(1−r_j) / n ) · sqrt(deff)`, `deff = 1.5` by default.
`z_j = (s_j − r_j) / SE_j`.

### M-4.2 Sign test across elections
For a fixed `(h, j)`, count the elections where `he > 0`. Apply a binomial test
against p = 0.5.

### M-4.3 t-test on house effects
One-sample t-test of `he_{h,j,E}` across elections `E` (unit: M-1.6).

### M-4.4 Hierarchical Bayesian model (target model)
```
e_{i,j}   = b_{h[i],j} + γ_{E[i],j} + ε_i,     ε_i ~ N(0, σ_i² + τ_ε²),  σ_i from M-4.1
b_{h,j}   ~ N(0, τ_b²)          house bias, partially pooled
γ_{E,j}   ~ N(0, τ_γ²)          shared election-level miss
```
`τ_ε` is the non-sampling error of a single poll: the part of its error that
neither repeats for the house across elections nor is shared by the other
houses (T-040 D-7; `τ_ε = 0` is the first version of this model, kept as a
sensitivity option).

**Reported quantities.**
- **Primary, against the result** ([ADR-0016](decisions/0016-official-result-as-primary-reference.md)):
  `m_{h,E,j} = b_{h,j} + γ_{E,j}`, the house's expected signed error against
  the official result at election `E` (`τ_ε` excluded: it does not repeat).
  Per (house, entity), the mean over the house's elections,
  `m̄_{h,j} = b_{h,j} + mean_{E ∈ E_h} γ_{E,j}`, with its posterior mean,
  90% credible interval, and `P(m̄ > 0)` / `P(m̄ < 0)`; per (house, election,
  entity), `m_{h,E,j}` likewise. The mean over elections measures a
  consistent direction: misses of opposite sign in different elections
  cancel in it, and the per-election values show them.
- **Secondary context:** `b_{h,j}` (posterior mean, 90% interval,
  `P(b > 0)` / `P(b < 0)`), the house's deviation **net of the common
  miss** (peer-relative, like M-2.5): if every house is 5 pp above the
  result, `γ ≈ +5` and every `b ≈ 0`. `γ_{E,j}`, the miss all houses share,
  with its interval and sign probabilities.

**Conventions (T-040).** Implemented by `sondaje.stats.bayes`, command
`sondaje bayes`, outputs in `build/bayes/` (`bias.csv`,
`house_election_error.csv`, `election_miss.csv`, `diagnostics.csv`), fitted
on every analysed election, and the same tables of a second fit on the
`graded_elections` only in `build/bayes/graded/`, which M-5.1b reads (M-5.5,
ADR-0020). The
options and reasons are in the T-040 Log (D-1 to D-7).
- **Units.** The final poll of each (house, election) (M-1.3, M-1.6), each
  named entity with its own M-2.1 row and `σ_i` = the M-4.1 `se`
  (`deff` 1.5; `n_method = sample_size` enters as it is, flagged). Entity
  identity across elections as M-4.5 (`attribution = nominated`); the
  common "others" is left out; both candidates of a two-candidate round
  enter, flagged `two_candidate_mirror`. Extra polls of a (house, election)
  never add a unit.
- **Scales.** `τ_b`, `τ_γ`, `τ_ε` are shared by every entity, each with a
  `HalfNormal(5 pp)` prior truncated at `tau_max` = 30 pp. `b` stays per
  entity.
- **Engine.** Exact: given the scales, `b` and `γ` are integrated
  analytically; the scales are integrated on a grid (64 cells per axis,
  `τ = tau_max·u²`). Every reported value is a mixture of normals, so the
  interval (equal-tailed) and the sign probabilities carry no sampling noise.
  Fit checks: at most 1% of the posterior of any scale above
  `0.9·tau_max`, and no reported value moving by more than 0.05 pp on a grid
  of half the resolution; otherwise every row is `not_converged` with empty
  estimates.
- **Statuses.** A (house, entity) needs one usable unit (`min_units` = 1):
  `few_units` with exactly one (the shrunk estimate and its wide interval),
  `insufficient_data` (empty) with none. Rows exist only for what the house
  polled; nothing is predicted for an election it did not poll. Where the
  house is the only one polling `j` in an election, `b` and `γ` are split
  there by the prior only (`no_peer_in_election`); when that holds in all its
  elections, `b` is `not_identified` (empty) and only `m` is reported. Every
  estimate on ≤ 3 elections is `preliminary` (ADR-0007).
- **Sensitivity** (`sondaje bayes --sensitivity`): the priors of each scale
  (half-normal 2.5 and 10, half-Cauchy 2.5, uniform), `deff` 1.0 and 2.0,
  and `τ_ε = 0`. On the MVP data no `m` or `b` interval changes side of 0
  with the priors or `deff` (means move by ≤ 0.23 pp); with `τ_ε = 0`,
  20 instead of 9 `m` intervals and 6 instead of 0 `b` intervals exclude 0.
- **Reading.** An interval that excludes 0 indicates a systematic deviation
  (a statistical lean) against the result; it says nothing about a motive
  ([ADR-0003](decisions/0003-neutral-language.md)).

### M-4.5 Conventions of the frequentist tests (T-024, T-025)
Choices M-4.1 to M-4.3 leave open. Implemented by `sondaje.stats.significance`.
With three elections at most, every result of M-4.2 and M-4.3 is
**preliminary** ([ADR-0007](decisions/0007-mvp-scope.md)).

- **M-4.1 inputs.** Every eligible poll (M-1.3, M-1.7), in or out of the
  window. `z = e / SE` with `e` from M-2.1 and `SE` in pp. `z` is empty when
  the poll has no `n` (`no_sample_size`) or when `r` is 0 or 1
  (`result_share_0_or_1`). `n_method = sample_size` overstates `n` (M-1.1
  OI-5), and so overstates `|z|`.
- **Units.** One `he` (M-2.5) per (house, election) (M-1.6), from the final
  poll. Left out: elections where the house has no reference house (`he`
  empty) and the common "others", whose content differs between elections.
- **Entity identity across elections (`attribution`).** Default
  `nominated` (owner decision, 2026-11-28): a presidential candidate counts
  as a party only when exactly one party or alliance officially nominated
  them (`candidate_support.csv`, `support_type = nominated`). Endorsements
  never count. With several nominating parties (for example an alliance and
  its member parties), or none, the candidate stays a separate entity, as in
  M-1.5. If two candidates of one (house, election) would map to the same
  party, both stay separate. Options, for sensitivity: `party` (the single
  supporting party, nominating or endorsing, M-1.5) and `entity` (no
  attribution).
- **Tests.** Two-sided by default. A tie (`|he| ≤ 1e-9` pp) has no sign: it is
  left out of the sign test and kept in the t-test. A (house, entity) with
  fewer than 3 elections is reported as `insufficient (< 3 elections)` and is
  not tested. With 3 elections a two-sided sign test cannot give a p-value
  below 0.25 (`sign_p_min` is reported).
- **Two-house elections.** In an election with only two houses, each `he` is
  the mirror image of the other house's (M-2.8), so it does not show which
  house deviates. Such units stay in the tests (owner decision, 2026-11-28)
  and are listed per test in `two_house_elections`; reports flag them.
- **Multiple comparisons.** Next to every raw p-value, the
  Benjamini–Hochberg q-value (false discovery rate) is reported (owner
  decision, 2026-11-28): `sign_q` for `sign_p`, `t_q` for `t_p`. The family is
  every (house, entity) combination tested in the same run, one family per
  test. The raw p-values are kept.
- **Wording.** A small p- or q-value indicates a systematic deviation that
  sampling noise alone is unlikely to produce; it says nothing about a motive
  ([ADR-0003](decisions/0003-neutral-language.md)). A large one means the
  values are consistent with sampling noise, or that the test has too little
  power.

---

## M-5 Trust score

### M-5.1 Components
Each component is converted to a 0–100 percentile among the houses rated.

| ID | Component | Default weight | Source |
|---|---|---|---|
| M-5.1a | Relative accuracy | 35% | M-2.6, recency-weighted across elections |
| M-5.1b | Systematic bias | 30% | max_j \|mean_E m_{h,E,j}\| × P(sign), the result-anchored `m̄` of M-4.4 (`P(sign)` = `P(m̄ > 0)` or `P(m̄ < 0)`, the side of the mean); `b` (net of the common miss) and `γ` only as secondary context ("all houses missed together") |
| M-5.1c | Transparency | 15% | Checklist in M-5.3 |
| M-5.1d | Behaviour | 10% | Penalties from M-3.3, M-3.4, and party-commissioned polls |
| M-5.1e | Track record | 10% | Number of elections covered |

### M-5.2 Shrinkage and certainty
`score = (N · raw + N0 · 50) / (N + N0)`, where `N` is the number of elections
covered and `N0 = 3`. Only the elections of `graded_elections` count
([ADR-0020](decisions/0020-annulled-election-in-analysis.md); M-5.5): an
election analysed but outside it (the annulled `pres-2024-r1`) adds nothing to
`N`.
The certainty level is *low* when N < 3, *medium* when 3 ≤ N < 6, and *high*
when N ≥ 6.
Grades: A ≥ 85, B ≥ 70, C ≥ 55, D ≥ 40, F < 40 (± modifiers, defined later).
**No grade is given when N < 3** ("no grade yet"); the findings and their
uncertainty are still shown. While every pollster has N ≤ 3 (the MVP), grades
are labelled **provisional**. With N = 3 and N0 = 3 the maximum score is 75,
so grade A cannot be reached yet ([ADR-0010](decisions/0010-grades-and-card-framing.md)).
A grade on more elections stays **provisional** while the weights are not
validated out of sample (M-5.4); today every grade is provisional (T-070).

### M-5.3 Transparency checklist
Each item scores 1 if published for the poll: sample size, fieldwork dates,
mode (CATI/CAWI/CAPI/mixed), exact question wording, weighting description,
margin of error, client/sponsor. The house score is the mean over its polls.
The client/sponsor item scores 1 only when the **pollster itself** discloses
the client (in its own material for the poll, DATA_MODEL §6.11
`sponsor_source = pollster`). A client named only by the media or by the
client is recorded (POLL_INGESTION §0.1) but scores 0 here. M-5.1d uses every
recorded client, whoever named it.

### M-5.4 Weight calibration
The weights must be validated out-of-sample: score computed on elections before
`E`, compared with accuracy at `E`. Until then, the defaults above apply.

### M-5.5 Conventions of the trust score (T-043)
Implemented by `sondaje.metrics.trust`, command `sondaje trust`, outputs in
`build/trust/`. The options and reasons are in the T-043 Log (D-1 to D-11).
The inputs are read from the upstream tables; nothing is recomputed.
- **Grade scope** ([ADR-0020](decisions/0020-annulled-election-in-analysis.md),
  T-070): every input of the score keeps only the elections of
  `graded_elections` (a subset of `analysis_elections`; tunable parameters):
  the final polls (`N`, M-5.1e), the M-5.1a `RA` values, the M-3.3 and M-3.4
  units and the polls of M-5.1c and M-5.1d, and the M-4.4 fit whose `m̄`
  feeds M-5.1b, which `sondaje bayes` fits a second time on those elections
  only (`build/bayes/graded/`). An analysed election outside the list (the
  annulled `pres-2024-r1`) is in every descriptive metric (M-2, M-3, M-4 and
  the M-4.4 fit in `build/bayes/`) and in no input of the score. The
  sensitivity variant G1 grades every analysed election (the fit on all of
  them, `build/bayes/`) and reports each house's grade, score, `N` and
  certainty next to the default.
- **Elections covered `N`:** elections with a final poll (M-1.3, ADR-0010),
  for the shrinkage, the grade, the certainty and M-5.1e.
- **Percentile:** among the houses with `N ≥ 3` whose component has a value;
  mid-rank, `100 · (#worse + ½·#tied) / (H − 1)`, ties within 1e-9. A house
  below 3 elections keeps its raw values, without a percentile.
- **M-5.1a:** the mean of `RA` (M-2.6) over the house's elections, weighted by
  `2^(−age/4 years)`, age to the most recent election in the data; each round
  is an election (M-1.6).
- **M-5.1b:** the (house, entity) rows of M-4.4 with one or more units;
  "others" is not modelled. The mean over elections measures a consistent
  direction: misses of opposite sign cancel, and the size of each miss is in
  M-5.1a.
- **M-5.1c:** the headline polls published before election day, in or out of
  any window; the house value is the mean over its polls of the share of the
  7 items, × 100.
- **M-5.1d:** the sum of three rates: the share of the house's evaluated
  (house, election) units with a M-3.3 flag on a named entity; the same for
  M-3.4, where a flag counts only when its 90% interval lies below 1; and the
  share of its polls (as M-5.1c) commissioned by a party or a candidate (any
  `sponsor_source`). A flag check enters only when every house rated has an
  evaluated unit; otherwise it is left out for every house and its flags are
  shown. Affiliations (DATA_MODEL §6.5) are shown, not scored.
- **Missing input:** a component without its inputs has no value and the
  house no score (`insufficient_data`); weights are never renormalised. No
  grade modifiers in this version.
- **Ranking:** differences smaller than their uncertainty still rank (no tie
  band); with 3 rated houses the grades are internal and provisional
  (ADR-0007, owner decision 2026-12-01).

---

## M-6 Adjusted poll (planned)
For a new poll, the adjusted share is `s_adj,j = s_j − b̂_{h,j}`, and its
interval combines the M-4.1 sampling error with the posterior uncertainty of
`b`. Shown only when the certainty level is medium or higher.

---

## Open specification issues

None are open. OI-1…OI-5, raised by T-001, were resolved in T-020: OI-1, OI-2
and OI-5 in M-1.1, OI-3 and OI-4 in M-1.3. The options and reasons are in the
T-020 task Log.

---

## Tunable parameters

| Parameter | Default | Section | Calibrated by |
|---|---|---|---|
| `share_base_priority` | expressed_option, all_respondents, likely_voters, other_subset | M-1.1 | T-025 (sensitivity: the other order) |
| `lt_fraction` | 0.5 | M-1.1 | T-025 (incl. 0 and 1) |
| `zero_floor` | none | M-2.7 | T-025 |
| `window_days` | 28 | M-1.3 | T-025 sensitivity analysis (incl. 21 and 35 days) |
| `tau` | 7 | M-1.3 | T-025 |
| `small_party_threshold` | 1% | M-1.2 | T-025 |
| market weights (`weighting`) | recency | M-2.8 | T-025 (sensitivity: equal) |
| `campaign_days` | 120 | M-3.2 | T-025 (kept at 120 by T-023); T-046 sensitivity 60 and 180: 60 days makes 5 more of the 58 campaign house-effect signs unstable (7 in all), 180 days changes none |
| `bandwidth_days` | 14 days | M-3.1 | T-025 (incl. 7 and 21 days) |
| `max_gap_days` | 28 days | M-3.1 | T-025 |
| `max_extrapolation_days` | 7 days | M-3.1 | T-025 |
| `regime_min_dropped` | 10 pp | M-3.1 | T-025 |
| `include_others` ("others" in M-3) | true | M-3.1 | T-025 (sensitivity: false) |
| `scope_pooling` (target scopes in M-3) | pooled | M-3.1 | T-025 (sensitivity: `domestic_only`) |
| `result_scope` | as_published | M-1.4 | T-025 (sensitivity: `domestic` for every poll) |
| `min_polls` (campaign house effect) | 3 | M-3.2 | T-025 |
| `attribution` | nominated | M-4.5 | owner decision 2026-11-28 (options: `party`, `entity`) |
| `rounds` | separate | M-1.6 | owner decision 2026-11-28 (sensitivity: `combined`) |
| `deff` | 1.5 | M-4.1 | literature; T-040 kept 1.5 (sensitivity 1.0 and 2.0: no change of sign); T-046 adds them to the report grid |
| `c1`, `c2` | 2 pp, 0.33 | M-3.3 | T-042 (not validated) |
| `require_early_interval` | true | M-3.3 | T-042 (sensitivity: false) |
| `final_measure` | `final_poll` | M-3.3 | T-042 (sensitivity: `final_window_mean`, `m25_he`) |
| `min_early_polls` | M-3.2 `min_polls` (3) | M-3.3 | T-042 |
| `early_regimes` | all | M-3.3 | T-042 (sensitivity: `final_ballot`) |
| `herding_flag` | 0.5 | M-3.4 | T-041 |
| `herding_min_polls` | 5 | M-3.4 | T-041 |
| `half_life_days` | 28 days | M-3.5 | T-034 (not validated); T-036 sensitivity 14, 56, equal weights: 1 to 3 of 17 verdicts change |
| `accuracy_min_polls` | 3 | M-3.5 | T-034; T-036 sensitivity 2 (13 new verdicts), 4 (no change) |
| `consistency_min` | 0.75 | M-3.5 | T-034; T-036 sensitivity 2/3, 1: 1 and 2 of 17 verdicts change |
| `close_ref_n`, `close_band_min_pp` | 1000, 1 pp | M-3.5 | T-034; T-036 sensitivity 500, 2000 and 0.5, 2 pp: at most 1 verdict and 3 common-miss categories change |
| `common_min_houses` | 3 | M-3.5 | T-034 |
| `accuracy_regimes` | final_ballot | M-3.5 | T-034; T-036 sensitivity `all`: 3 new verdicts, none changes |
| `N0` | 3 | M-5.2 | T-043 |
| `analysis_elections` | `parl-2024-cd`, `pres-2025-r1`, `pres-2025-r2`, `ep-2024`, `pres-2024-r1` | M-1, all outputs | T-061 (scope switch), T-070 (the 2024 backfill); an election in `data/` outside it is in no output |
| `graded_elections` | `analysis_elections` without `pres-2024-r1` | M-5.2, M-5.5 | ADR-0020, T-070 (sensitivity: variant G1, every analysed election graded) |
| priors of `τ_b`, `τ_γ`, `τ_ε` | HalfNormal(5 pp) each, truncated at `tau_max` = 30 pp | M-4.4 | T-040 (sensitivity: half-normal 2.5 and 10, half-Cauchy 2.5, uniform, `τ_ε = 0`) |
| `min_units` (bias model) | 1 (`few_units` at 1) | M-4.4 | T-040 |
| bias-model grid and fit checks | 64 cells per axis; edge mass ≤ 0.01; grid change ≤ 0.05 pp | M-4.4 | T-040 |
| Trust weights | see M-5.1 | M-5.1 | M-5.1 defaults kept; not validated (M-5.4) |
| `recency_half_life_years` | 4 | M-5.5 | T-043 (sensitivity 2, 8, equal: no grade changes) |
| `behaviour_basis` | common | M-5.5 | T-043 (sensitivity `evaluated`, `strict`); owner decision 2026-12-01 |
| percentile pool | houses with `N ≥ 3` | M-5.5 | T-043 (sensitivity: all houses) |

## References
- Arzheimer, K. & Evans, J. (2014). *A new multinomial accuracy measure for
  polling bias.* Political Analysis 22(1).
- Silver, N. / FiveThirtyEight. *Pollster Ratings methodology.*
- Jackman, S. (2005). *Pooling the polls over an election campaign.*
  Australian Journal of Political Science 40(4).

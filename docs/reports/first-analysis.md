# First analysis report: pollster accuracy and house effects (MVP data)

> Generated from `data/` by `uv run sondaje report --summary docs/reports/first-analysis.md` (T-025, T-046). Do not edit by hand: change the data or the code and regenerate. The methodology is [METHODOLOGY.md](../METHODOLOGY.md) (M-1 to M-5); the full tables are written to `build/report/`.

## 1. Limitations (read first)

- **Sample of elections.** 3 elections (parl-2024-cd, pres-2025-r1, pres-2025-r2): one parliamentary election and the two rounds of one presidential election. The two rounds are two weeks apart and polled by the same houses, so their errors are unlikely to be independent; they still count as separate units (M-1.6, owner decision 2026-11-28).
- **Houses.** 4 pollsters (atlasintel, curs, sociopol, verifield; ADR-0012). Houses with a final poll per election: `parl-2024-cd` 3, `pres-2025-r1` 3, `pres-2025-r2` 4. A house effect is measured against the other houses of the dataset only (M-2.8, I-013), so it is relative to 1 to 3 other houses, not to the whole industry.
- **Data coverage.** 45 polls recorded, 36 eligible for the metrics, 17 inside the 28-day accuracy window, 10 final polls (one per house and election). 1 publication(s) in the inventories are not yet processed. Coverage per house and election is in section 2.
- **Verified polls.** 20 of 45 polls (44%) are marked `verified` against the original publication; by house: atlasintel 8/11, curs 9/10, sociopol 2/19, verifield 1/5. Unverified values come from media reports of the poll and may contain transcription or reporting differences.
- **Sample sizes.** 26 of 36 eligible polls publish only the total sample size (`n_method = sample_size`), which overstates the number of respondents behind the vote shares: their sampling errors are understated and their z-scores overstated (M-1.1 OI-5, M-4.1).
- **Significance is preliminary** ([ADR-0007](../decisions/0007-mvp-scope.md)). Each (house, election) is one unit (M-1.6), so no house has more than 3 units; 3 of 29 (house, entity) combinations reach the 3 units a test needs. With 3 units a two-sided sign test cannot give a p-value below 0.25, and a t-test has 2 degrees of freedom. Benjamini-Hochberg q-values are shown next to the p-values.
- **Two-candidate rounds** (pres-2025-r2): the two candidates' errors, and so their house effects, are mirror images of each other.
- **Descriptive results.** Rankings and house effects describe systematic deviations of published polls from the result and from the other houses. A difference between houses can be sampling noise, and none of the figures says anything about a motive ([ADR-0003](../decisions/0003-neutral-language.md)).
- **Phase 4 (sections 9 to 12).** The bias model, herding, convergence and the trust score rest on the same 3 elections and are preliminary. Herding is evaluable for 5 of 62 units (1 house) and convergence for 6 of 70 (1 house); every other unit is `insufficient_data` with its reason, and nothing is imputed. The grades of section 12 are provisional and internal ([ADR-0007](../decisions/0007-mvp-scope.md), [ADR-0010](../decisions/0010-grades-and-card-framing.md)).

## Key figures

- `parl-2024-cd`: on the common comparison set the final poll closest to the result was atlasintel (MAE 3.23 pp, 3 days out), the furthest curs (MAE 4.20 pp, 26 days out).
- `pres-2025-r1`: on the common comparison set the final poll closest to the result was sociopol (MAE 3.38 pp, 4 days out), the furthest curs (MAE 4.72 pp, 24 days out).
- `pres-2025-r2`: on the common comparison set the final poll closest to the result was atlasintel (MAE 3.14 pp, 3 days out), the furthest verifield (MAE 10.56 pp, 12 days out).
- Largest final-poll house effect: sociopol showed victor-ponta ~9.0 pp higher than the other houses did, relative to the result (`pres-2025-r1`, he = +9.03 pp).
- Rankings by relative accuracy: 3 of 4 stable across the grid (per election and the cross-election mean).
- Final-poll house effect signs: 2 of 41 unstable across the grid; campaign house effect signs: 7 of 58.
- 3 (house, entity) combinations tested (preliminary); smallest t-test q-value 0.46, smallest sign-test p-value 1.00 (floor 0.25 with 3 elections).
- Bias model (M-4.4, preliminary): 9 of 35 `m` intervals and 0 of 35 `b` intervals exclude 0 (section 9).
- Herding (M-3.4): 5 of 62 units evaluable, 0 flagged; convergence (M-3.3): 6 of 70 evaluable, 2 flagged (sections 10, 11).
- Trust score (M-5.1, provisional and internal): 3 of 4 houses have a grade; the others have no grade yet (section 12).

## 2. Data coverage

Polls recorded per election and house (`polls`), of which marked `verified`, eligible for the metrics (M-1.3, M-1.7), and inside the accuracy window, with the final poll used in the comparisons between houses.

| election | house | polls | verified | eligible | in window | final poll: days before | final poll: target | final poll: verified |
|---|---|---|---|---|---|---|---|---|
| parl-2024-cd | atlasintel | 1 | 1 | 1 | 1 | 3 | domestic | True |
| parl-2024-cd | curs | 5 | 5 | 5 | 1 | 26 | domestic | True |
| parl-2024-cd | sociopol | 2 | 0 | 2 | 1 | 9 | domestic | False |
| parl-2024-cd | verifield | 2 | 0 | 1 | 0 | - |  | - |
| pres-2025-r1 | atlasintel | 8 | 5 | 5 | 3 | 3 | total | False |
| pres-2025-r1 | curs | 4 | 4 | 3 | 1 | 24 | domestic | True |
| pres-2025-r1 | sociopol | 16 | 2 | 12 | 5 | 4 | domestic | True |
| pres-2025-r1 | verifield | 2 | 0 | 2 | 0 | - |  | - |
| pres-2025-r2 | atlasintel | 2 | 2 | 2 | 2 | 3 | total | True |
| pres-2025-r2 | curs | 1 | 0 | 1 | 1 | 7 | domestic | False |
| pres-2025-r2 | sociopol | 1 | 0 | 1 | 1 | 6 | domestic | False |
| pres-2025-r2 | verifield | 1 | 1 | 1 | 1 | 12 | domestic | True |

Publications found in each house's inventory: `verified` (recorded as polls), `excluded` (no voting-intention topline for the election, or a duplicate), and `pending` (found but not yet processed).

| election | house | found | verified | excluded | pending |
|---|---|---|---|---|---|
| (no election) | atlasintel | 2 | 0 | 2 | 0 |
| (no election) | sociopol | 8 | 0 | 8 | 0 |
| (no election) | verifield | 4 | 0 | 4 | 0 |
| parl-2024-cd | atlasintel | 2 | 1 | 1 | 0 |
| parl-2024-cd | curs | 11 | 5 | 6 | 0 |
| parl-2024-cd | sociopol | 8 | 3 | 5 | 0 |
| parl-2024-cd | verifield | 6 | 4 | 2 | 0 |
| pres-2025-r1 | atlasintel | 16 | 12 | 4 | 0 |
| pres-2025-r1 | curs | 8 | 3 | 5 | 0 |
| pres-2025-r1 | sociopol | 50 | 31 | 18 | 1 |
| pres-2025-r1 | verifield | 6 | 5 | 1 | 0 |
| pres-2025-r2 | atlasintel | 4 | 2 | 2 | 0 |
| pres-2025-r2 | curs | 5 | 2 | 3 | 0 |
| pres-2025-r2 | sociopol | 8 | 1 | 7 | 0 |
| pres-2025-r2 | verifield | 3 | 2 | 1 | 0 |

Houses: `atlasintel` = AtlasIntel, `curs` = CURS, `sociopol` = Sociopol, `verifield` = Verifield.

## 3. Accuracy of the final polls

Final poll of each house (M-1.3). `MAE` is on the poll's own comparison set (M-2.2, `k` entities); `MAE common` on the common set of the election (M-2.8, `k common`); `RA` is `MAE common` minus the median of the other houses (M-2.6; negative: closer to the result than the others); `B` is the log-odds accuracy (M-2.4). Errors in pp; rank 1 is closest to the result.

**parl-2024-cd**

| house | days before | k | MAE | k common | MAE common | RA | B | rank RA | rank MAE |
|---|---|---|---|---|---|---|---|---|---|
| atlasintel | 3 | 12 | 2.02 | 7 | 3.23 | -0.50 | 0.295 | 1 | 1 |
| sociopol | 9 | 7 | 3.27 | 7 | 3.27 | -0.45 | 0.264 | 2 | 2 |
| curs | 26 | 8 | 3.92 | 7 | 4.20 | +0.95 | 0.369 | 3 | 3 |

**pres-2025-r1**

| house | days before | k | MAE | k common | MAE common | RA | B | rank RA | rank MAE |
|---|---|---|---|---|---|---|---|---|---|
| sociopol | 4 | 6 | 3.38 | 6 | 3.38 | -0.89 | 0.422 | 1 | 1 |
| atlasintel | 3 | 6 | 3.80 | 6 | 3.80 | -0.25 | 0.359 | 2 | 2 |
| curs | 24 | 6 | 4.72 | 6 | 4.72 | +1.13 | 0.558 | 3 | 3 |

**pres-2025-r2**

| house | days before | k | MAE | k common | MAE common | RA | B | rank RA | rank MAE |
|---|---|---|---|---|---|---|---|---|---|
| atlasintel | 3 | 2 | 3.14 | 2 | 3.14 | -5.02 | 0.126 | 1 | 1 |
| curs | 7 | 2 | 7.16 | 2 | 7.16 | -1.00 | 0.287 | 2 | 2 |
| sociopol | 6 | 2 | 8.16 | 2 | 8.16 | +1.00 | 0.327 | 3 | 3 |
| verifield | 12 | 2 | 10.56 | 2 | 10.56 | +3.40 | 0.424 | 4 | 4 |

**Across elections** (unweighted mean over the elections each house covers; descriptive only, because how to aggregate `RA` across elections is still open, T-043, and a house with one election is compared on that election alone)

| house | elections | mean MAE | mean MAE common | mean RA | rank RA | rank MAE |
|---|---|---|---|---|---|---|
| atlasintel | 3 | 2.99 | 3.39 | -1.92 | 1 | 1 |
| sociopol | 3 | 4.93 | 4.93 | -0.11 | 2 | 2 |
| curs | 3 | 5.27 | 5.36 | +0.36 | 3 | 3 |
| verifield | 1 | 10.56 | 10.56 | +3.40 | 4 | 4 |

## 4. House effects per party (final polls)

Relative house effect `he` of each final poll (M-2.5): the house's signed error minus the recency-weighted mean error of the other houses' final polls, on the common comparison set (M-2.8), in pp. Positive: the house showed the entity higher than the other houses did, relative to the result. `others` is the common "others" bucket.

**parl-2024-cd** (3 houses)

| house | psd | aur | pnl | usr | udmr | sos | others |
|---|---|---|---|---|---|---|---|
| atlasintel | -8.76 | +2.81 | -2.01 | +4.58 | +0.50 | -1.40 | +4.28 |
| curs | +8.04 | -6.68 | +6.12 | -4.16 | -0.35 | +0.98 | -3.95 |
| sociopol | +8.22 | -2.13 | +1.36 | -4.30 | -0.48 | +1.35 | -4.01 |

Merged into the common "others": drept, fd, pot, reper, sens.

**pres-2025-r1** (3 houses)

| house | george-simion | crin-antonescu | nicusor-dan | victor-ponta | elena-lasconi | others |
|---|---|---|---|---|---|---|
| atlasintel | -4.83 | +7.30 | +3.47 | -8.86 | +1.27 | +1.64 |
| curs | -5.18 | -0.03 | -1.86 | -1.08 | +2.23 | +5.92 |
| sociopol | +5.39 | -7.35 | -3.31 | +9.03 | -1.51 | -2.26 |

**pres-2025-r2** (4 houses)

| house | nicusor-dan | george-simion |
|---|---|---|
| atlasintel | +5.09 | -5.09 |
| curs | -1.26 | +1.26 |
| sociopol | -2.67 | +2.67 |
| verifield | -4.92 | +4.92 |

## 5. Campaign house effects

Campaign house effect `che` (M-3.2): the mean deviation of a house's campaign polls (up to 120 days before the vote) from the market average of the other houses at the same dates, in pp, with its 90% interval. `*`: fewer than 3 evaluated polls (`few_polls`); `-`: no other house polled at the same time.

**parl-2024-cd**

| house | psd | aur | pnl | usr | udmr | sos | pot | sens | fd | reper | drept | others |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlasintel | -8.5* [-12.6, -4.4] | +2.1* [-1.6, +5.8] | +0.1* [-3.2, +3.4] | +1.6* [-1.6, +4.8] | +1.1* [-0.9, +3.1] | -1.3* [-3.5, +0.8] | - | - | +0.1* [-1.1, +1.3] | - | - | -6.3* [-8.7, -3.9] |
| curs | +4.8 [+2.3, +7.3] | -5.9 [-8.3, -3.5] | +5.4 [+3.3, +7.5] | -3.2 [-5.1, -1.3] | -0.6 [-1.7, +0.6] | +1.4 [+0.1, +2.7] | - | - | +0.9 [+0.1, +1.8] | - | - | +1.8 [+0.6, +3.0] |
| sociopol | +2.9* [+0.4, +5.4] | -0.9* [-3.1, +1.3] | +1.8* [-1.1, +4.7] | -4.1* [-6.3, -2.0] | +0.3* [-0.9, +1.5] | +0.6* [-0.6, +1.9] | - | - | -0.8* [-1.8, +0.3] | -0.9* [-1.8, -0.1] | - | +4.6* [+2.5, +6.7] |
| verifield | +0.8* [-2.7, +4.3] | +4.0* [+0.8, +7.1] | -6.5* [-9.2, -3.7] | +5.1* [+2.2, +8.1] | -0.5* [-2.1, +1.0] | -0.7* [-2.5, +1.0] | - | - | -0.1* [-1.4, +1.1] | +1.1* [+0.1, +2.2] | - | -0.5* [-2.0, +0.9] |

**pres-2025-r1**

| house | george-simion | crin-antonescu | nicusor-dan | victor-ponta | elena-lasconi | others |
|---|---|---|---|---|---|---|
| atlasintel | -1.9 [-6.2, +2.3] | +2.4 [-0.8, +5.5] | +7.0 [+3.2, +10.8] | -10.1 [-12.2, -7.9] | -1.9 [-4.0, +0.1] | -1.0 [-4.1, +2.2] |
| curs | -6.6* [-9.4, -3.9] | +4.1 [+2.4, +5.8] | +0.4 [-3.8, +4.7] | -3.5* [-5.7, -1.2] | +0.9 [-3.5, +5.3] | +7.5 [+1.9, +13.1] |
| sociopol | +5.0 [+3.0, +7.0] | -8.0 [-10.1, -5.9] | -8.0 [-10.6, -5.4] | +9.6 [+7.2, +12.0] | +3.3 [+2.0, +4.6] | -6.2 [-8.5, -4.0] |
| verifield | +3.2* [+0.1, +6.2] | +5.8* [-8.9, +20.5] | -2.4* [-8.0, +3.2] | +5.5* [+2.9, +8.1] | -0.7* [-7.1, +5.7] | +2.3* [-4.6, +9.3] |

**pres-2025-r2**

| house | nicusor-dan | george-simion |
|---|---|---|
| atlasintel | +3.7* [+1.6, +5.8] | -3.7* [-5.8, -1.6] |
| curs | +0.7* [-1.8, +3.2] | -0.7* [-3.2, +1.8] |
| sociopol | -0.6* [-4.1, +2.8] | +0.6* [-2.8, +4.1] |
| verifield | -3.3* [-8.0, +1.4] | +3.3* [-1.4, +8.0] |

## 6. Significance (preliminary)

**M-4.1 sampling z-scores.** 30 of 53 (final poll, entity) errors lie outside the 95% sampling band (|z| > 1.96), with `deff` = 1.5. Because `n` is overstated for most polls (section 1), this count is an upper bound. Errors this large are common in election polling: they show that sampling error alone does not explain the final-poll errors, not which house deviates.

**M-4.2 / M-4.3 across elections** (preliminary; entities identified by the party that nominated the candidate; presidential rounds as separate units). 3 of 29 (house, entity) combinations have the 3 elections a test needs; the others are listed as insufficient in `build/report/tests.csv`. `sign p min` is the smallest p-value the sign test can give; q is the Benjamini-Hochberg q-value over the tested combinations.

| house | entity | via | elections | mean he | +/- | sign p | sign q | sign p min | t | t p | t q | two-house |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlasintel | aur | aur, george-simion | 3 | -2.37 | 1/2 | 1.000 | 1.000 | 0.250 | -0.92 | 0.457 | 0.464 | - |
| curs | aur | aur, george-simion | 3 | -3.54 | 1/2 | 1.000 | 1.000 | 0.250 | -1.45 | 0.284 | 0.464 | - |
| sociopol | aur | aur, george-simion | 3 | +1.98 | 2/1 | 1.000 | 1.000 | 0.250 | +0.90 | 0.464 | 0.464 | - |

A p-value or q-value above 0.05 means the house effects are consistent with sampling noise or that three elections give the tests too little power; it is not evidence of no lean.

## 7. Sensitivity analysis

### 7.1 Grid

One parameter at a time is changed from the defaults (not a full factorial). `affects` names the outputs the parameter can change; the others are identical to the baseline by construction.

| variation | parameter | value | affects |
|---|---|---|---|
| baseline | defaults | METHODOLOGY defaults | M-2, M-3, M-4 |
| window-21 | window_days (M-1.3) | 21 | M-2, M-4 |
| window-35 | window_days (M-1.3) | 35 | M-2, M-4 |
| tau-5 | tau (M-1.3) | 5 | M-2.5, M-4 |
| tau-10 | tau (M-1.3) | 10 | M-2.5, M-4 |
| threshold-0.5 | small_party_threshold (M-1.2) | 0.5% | M-2, M-3, M-4 |
| threshold-2 | small_party_threshold (M-1.2) | 2% | M-2, M-3, M-4 |
| lt-0 | lt_fraction (M-1.1) | 0 | M-2, M-3, M-4 |
| lt-1 | lt_fraction (M-1.1) | 1 | M-2, M-3, M-4 |
| share-base-all-first | share_base_priority (M-1.1) | all_respondents first | M-2, M-3, M-4 |
| zero-floor-0.005 | zero_floor (M-2.7) | 0.005 | B only |
| weighting-equal | weighting (M-2.8) | equal | M-2.5, M-4 |
| bandwidth-7 | bandwidth_days (M-3.1) | 7 | M-3 |
| bandwidth-21 | bandwidth_days (M-3.1) | 21 | M-3 |
| max-gap-14 | max_gap_days (M-3.1) | 14 | M-3 |
| max-gap-42 | max_gap_days (M-3.1) | 42 | M-3 |
| regime-5 | regime_min_dropped (M-3.1) | 5 pp | M-3 |
| regime-20 | regime_min_dropped (M-3.1) | 20 pp | M-3 |
| regime-off | regime_min_dropped (M-3.1) | no regimes (one curve) | M-3 |
| others-out-m3 | "others" in M-3 (T-023 D-3) | left out | M-3 |
| result-domestic | result scope (M-1.4, T-023 D-4) | every poll vs. the domestic result | M-2, M-4 |
| campaign-domestic-only | campaign scope (M-3.1, T-023 D-4) | total-scope polls left out of M-3 | M-3 |
| early-finals-excluded | final polls > 21 days out (CURS) | excluded from M-2.5/M-2.6 | M-2, M-4 |
| rounds-combined | presidential rounds (M-1.6) | one unit (averaged) | M-4 only |
| attribution-party | candidate attribution (M-4.2) | single supporting party (nominated or endorsed) | M-4 only |
| attribution-entity | candidate attribution (M-4.2) | entity (no attribution) | M-4 only |
| deff-1 | deff (M-4.1) | 1.0 | M-3, M-4 |
| deff-2 | deff (M-4.1) | 2.0 | M-3, M-4 |
| herding-min-polls-3 | herding_min_polls (M-3.4) | 3 | M-3.4 |
| herding-min-polls-8 | herding_min_polls (M-3.4) | 8 | M-3.4 |
| campaign-days-60 | campaign_days (M-3.2) | 60 | M-3 |
| campaign-days-180 | campaign_days (M-3.2) | 180 | M-3 |

### 7.2 Instability rules

- **Ranking.** The houses of an election (or of the cross-election mean) are ordered by one metric, lowest first. The ranking is *unstable* when at least one variation puts two houses that are present in both runs in the other order. A house that drops out of a variation (for example, no final poll inside a 21-day window) does not by itself make the ranking unstable.
- **Sign.** A house effect (`he`, M-2.5; `che`, M-3.2) above +0.5 pp is positive, below -0.5 pp negative, and in between near zero (half of the 1 pp to which most polls are published). The sign is *unstable* when at least one variation gives a positive value and at least one a negative value. The common "others" is left out of this rule, because its content changes with the parameters (M-1.2, M-2.8).
- **Test.** A cross-election test (M-4.2, M-4.3) is *unstable* when, in at least one variation, it is no longer tested (fewer than 3 elections) or its mean house effect changes sign under the rule above.
- **Herding.** A herding ratio (M-3.4) is *unstable* when, in at least one variation, its unit is evaluated that was not evaluated in the baseline (or the reverse), or its flag (`ratio` below `herding_flag`) differs from the baseline. A unit that is not evaluated has no ratio, and no unit is given a value to fill the gap.

### 7.3 Size of the changes

Largest absolute change from the baseline of `RA` (M-2.6), `MAE` (M-2.2), `he` (M-2.5) and `che` (M-3.2), in pp, and of `B` (M-2.4, log-odds), and where it occurs (election/house or election/house/entity; named entities only). `0.00` means the parameter does not move that output on this data.

| variation | RA | RA at | MAE | MAE at | B | B at | he | he at | che | che at | houses dropped |
|---|---|---|---|---|---|---|---|---|---|---|---|
| window-21 | 0.67 | pres-2025-r1/atlasintel | 0.00 | - | 0.000 | - | 0.43 | pres-2025-r1/atlasintel/george-simion | 0.00 | - | curs (parl-2024-cd); curs (pres-2025-r1) |
| window-35 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| tau-5 | 0.00 | - | 0.00 | - | 0.000 | - | 0.57 | parl-2024-cd/curs/psd | 0.00 | - | - |
| tau-10 | 0.00 | - | 0.00 | - | 0.000 | - | 0.58 | parl-2024-cd/sociopol/psd | 0.00 | - | - |
| threshold-0.5 | 0.00 | - | 0.92 | pres-2025-r1/atlasintel | 0.013 | pres-2025-r1/atlasintel | 0.00 | - | 0.00 | - | - |
| threshold-2 | 0.00 | - | 0.34 | parl-2024-cd/atlasintel | 0.014 | parl-2024-cd/atlasintel | 0.00 | - | 0.00 | - | - |
| lt-0 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| lt-1 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| share-base-all-first | 0.02 | pres-2025-r1/atlasintel | 0.02 | pres-2025-r1/atlasintel | 0.003 | pres-2025-r1/atlasintel | 0.08 | parl-2024-cd/atlasintel/udmr | 0.08 | parl-2024-cd/atlasintel/udmr | - |
| zero-floor-0.005 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| weighting-equal | 0.00 | - | 0.00 | - | 0.000 | - | 4.92 | parl-2024-cd/sociopol/psd | 0.00 | - | - |
| bandwidth-7 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 1.59 | parl-2024-cd/atlasintel/aur | - |
| bandwidth-21 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.65 | parl-2024-cd/atlasintel/usr | - |
| max-gap-14 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 2.81 | parl-2024-cd/curs/aur | - |
| max-gap-42 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.62 | pres-2025-r1/sociopol/victor-ponta | - |
| regime-5 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| regime-20 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| regime-off | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 2.55 | pres-2025-r1/atlasintel/crin-antonescu | - |
| others-out-m3 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| result-domestic | 1.56 | pres-2025-r2/atlasintel | 1.56 | pres-2025-r2/atlasintel | 0.063 | pres-2025-r2/atlasintel | 2.26 | pres-2025-r1/atlasintel/george-simion | 0.00 | - | - |
| campaign-domestic-only | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 2.19 | pres-2025-r1/atlasintel/nicusor-dan | - |
| early-finals-excluded | 0.67 | pres-2025-r1/atlasintel | 0.00 | - | 0.000 | - | 0.43 | pres-2025-r1/atlasintel/george-simion | 0.00 | - | curs (parl-2024-cd); curs (pres-2025-r1) |
| rounds-combined | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| attribution-party | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| attribution-entity | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| deff-1 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| deff-2 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| herding-min-polls-3 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| herding-min-polls-8 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| campaign-days-60 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 8.95 | pres-2025-r1/verifield/crin-antonescu | - |
| campaign-days-180 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |

### 7.4 Rankings across the grid

**By relative accuracy RA (M-2.6)**

| election | baseline order (closest first) | stable | variations that change the order |
|---|---|---|---|
| parl-2024-cd | atlasintel < sociopol < curs | stable | - |
| pres-2025-r1 | sociopol < atlasintel < curs | stable | - |
| pres-2025-r2 | atlasintel < curs < sociopol < verifield | stable | - |
| all | atlasintel < sociopol < curs < verifield | **unstable** | window-21: atlasintel < curs < sociopol < verifield \| early-finals-excluded: atlasintel < curs < sociopol < verifield |

**By MAE on the poll's own comparison set (M-2.2)**

| election | baseline order (closest first) | stable | variations that change the order |
|---|---|---|---|
| parl-2024-cd | atlasintel < sociopol < curs | stable | - |
| pres-2025-r1 | sociopol < atlasintel < curs | **unstable** | threshold-0.5: atlasintel < sociopol < curs |
| pres-2025-r2 | atlasintel < curs < sociopol < verifield | stable | - |
| all | atlasintel < sociopol < curs < verifield | stable | - |

**By log-odds accuracy B (M-2.4)**

| election | baseline order (closest first) | stable | variations that change the order |
|---|---|---|---|
| parl-2024-cd | sociopol < atlasintel < curs | stable | - |
| pres-2025-r1 | atlasintel < sociopol < curs | stable | - |
| pres-2025-r2 | atlasintel < curs < sociopol < verifield | stable | - |
| all | atlasintel < sociopol < curs < verifield | **unstable** | window-21: atlasintel < curs < sociopol < verifield \| early-finals-excluded: atlasintel < curs < sociopol < verifield |

**Order by variation** (closest first; `(2)`: only two houses, so the house effects are mirror images). Variations that cannot change M-2 (M-3 and M-4 only) are omitted.

*relative accuracy RA (M-2.6)*

| variation | parl-2024-cd | pres-2025-r1 | pres-2025-r2 | all |
|---|---|---|---|---|
| baseline | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| window-21 | atlasintel < sociopol (2) | sociopol < atlasintel (2) | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield |
| window-35 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| tau-5 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| tau-10 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| threshold-0.5 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| threshold-2 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| lt-0 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| lt-1 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| share-base-all-first | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| weighting-equal | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| result-domestic | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| early-finals-excluded | atlasintel < sociopol (2) | sociopol < atlasintel (2) | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield |

*MAE on the poll's own comparison set (M-2.2)*

| variation | parl-2024-cd | pres-2025-r1 | pres-2025-r2 | all |
|---|---|---|---|---|
| baseline | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| window-21 | atlasintel < sociopol (2) | sociopol < atlasintel (2) | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| window-35 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| tau-5 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| tau-10 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| threshold-0.5 | atlasintel < sociopol < curs | atlasintel < sociopol < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| threshold-2 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| lt-0 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| lt-1 | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| share-base-all-first | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| weighting-equal | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| result-domestic | atlasintel < sociopol < curs | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| early-finals-excluded | atlasintel < sociopol (2) | sociopol < atlasintel (2) | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |

### 7.5 Final polls fielded 24-26 days before the vote

Final polls fielded more than 21 days before the vote: curs in `parl-2024-cd` (26 days), curs in `pres-2025-r1` (24 days). Such a poll carries the movement of opinion after its fieldwork in its own error (T-022 Follow-ups). Three treatments:

1. **As-is** (baseline): compared like any final poll; in the other houses' reference its recency weight is small.
2. **Excluded** (`early-finals-excluded`): the house drops out of M-2.5/M-2.6 in that election (the same final polls as a 21-day window).
3. **Same period** (`time-matched`): each final poll is compared with the other houses' campaign market at its own fieldwork date (the M-3.2 deviation of that poll) instead of with the result. This measures a house effect, not accuracy, so it gives no ranking.

| election | metric | as-is order | excluded: order | depends on the treatment |
|---|---|---|---|---|
| parl-2024-cd | ra | atlasintel < sociopol < curs | atlasintel < sociopol | no |
| parl-2024-cd | mae | atlasintel < sociopol < curs | atlasintel < sociopol | no |
| parl-2024-cd | b | sociopol < atlasintel < curs | sociopol < atlasintel | no |
| pres-2025-r1 | ra | sociopol < atlasintel < curs | sociopol < atlasintel | no |
| pres-2025-r1 | mae | sociopol < atlasintel < curs | sociopol < atlasintel | no |
| pres-2025-r1 | b | atlasintel < sociopol < curs | atlasintel < sociopol | no |
| pres-2025-r2 | ra | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield | no |
| pres-2025-r2 | mae | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield | no |
| pres-2025-r2 | b | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield | no |
| all | ra | atlasintel < sociopol < curs < verifield | atlasintel < curs < sociopol < verifield | yes |
| all | mae | atlasintel < sociopol < curs < verifield | atlasintel < sociopol < curs < verifield | no |
| all | b | atlasintel < sociopol < curs < verifield | atlasintel < curs < sociopol < verifield | yes |

`no` means that the order of the houses that remain is the same; the excluded house has no rank in that election, so its place there rests on its early poll alone.

Final polls against the result (`he`, M-2.5) and against the other houses at the same dates (`same period`, M-3.2 deviation of the final poll), in pp; named entities only:

| election | house | days before | entity | he | same period |
|---|---|---|---|---|---|
| parl-2024-cd | atlasintel | 3 | aur | +2.81 | +2.12 |
| parl-2024-cd | atlasintel | 3 | pnl | -2.01 | +0.09 |
| parl-2024-cd | atlasintel | 3 | psd | -8.76 | -8.48 |
| parl-2024-cd | atlasintel | 3 | sos | -1.40 | -1.34 |
| parl-2024-cd | atlasintel | 3 | udmr | +0.50 | +1.07 |
| parl-2024-cd | atlasintel | 3 | usr | +4.58 | +1.59 |
| parl-2024-cd | curs | 26 | aur | -6.68 | -6.54 |
| parl-2024-cd | curs | 26 | pnl | +6.12 | +5.75 |
| parl-2024-cd | curs | 26 | psd | +8.04 | +5.49 |
| parl-2024-cd | curs | 26 | sos | +0.98 | +0.70 |
| parl-2024-cd | curs | 26 | udmr | -0.35 | +0.10 |
| parl-2024-cd | curs | 26 | usr | -4.16 | -4.50 |
| parl-2024-cd | sociopol | 9 | aur | -2.13 | +0.27 |
| parl-2024-cd | sociopol | 9 | pnl | +1.36 | +0.01 |
| parl-2024-cd | sociopol | 9 | psd | +8.22 | +2.55 |
| parl-2024-cd | sociopol | 9 | sos | +1.35 | +0.98 |
| parl-2024-cd | sociopol | 9 | udmr | -0.48 | -0.23 |
| parl-2024-cd | sociopol | 9 | usr | -4.30 | -2.81 |
| pres-2025-r1 | atlasintel | 3 | crin-antonescu | +7.30 | +4.12 |
| pres-2025-r1 | atlasintel | 3 | elena-lasconi | +1.27 | +1.80 |
| pres-2025-r1 | atlasintel | 3 | george-simion | -4.83 | -1.07 |
| pres-2025-r1 | atlasintel | 3 | nicusor-dan | +3.47 | +3.21 |
| pres-2025-r1 | atlasintel | 3 | victor-ponta | -8.86 | -7.63 |
| pres-2025-r1 | curs | 24 | crin-antonescu | -0.03 | +4.19 |
| pres-2025-r1 | curs | 24 | elena-lasconi | +2.23 | +1.47 |
| pres-2025-r1 | curs | 24 | george-simion | -5.18 | -8.29 |
| pres-2025-r1 | curs | 24 | nicusor-dan | -1.86 | -0.84 |
| pres-2025-r1 | curs | 24 | victor-ponta | -1.08 | -2.09 |
| pres-2025-r1 | sociopol | 4 | crin-antonescu | -7.35 | -3.70 |
| pres-2025-r1 | sociopol | 4 | elena-lasconi | -1.51 | -2.59 |
| pres-2025-r1 | sociopol | 4 | george-simion | +5.39 | +3.61 |
| pres-2025-r1 | sociopol | 4 | nicusor-dan | -3.31 | -0.67 |
| pres-2025-r1 | sociopol | 4 | victor-ponta | +9.03 | +5.40 |
| pres-2025-r2 | atlasintel | 3 | george-simion | -5.09 | -3.93 |
| pres-2025-r2 | atlasintel | 3 | nicusor-dan | +5.09 | +3.93 |
| pres-2025-r2 | curs | 7 | george-simion | +1.26 | -0.73 |
| pres-2025-r2 | curs | 7 | nicusor-dan | -1.26 | +0.73 |
| pres-2025-r2 | sociopol | 6 | george-simion | +2.67 | +0.63 |
| pres-2025-r2 | sociopol | 6 | nicusor-dan | -2.67 | -0.63 |
| pres-2025-r2 | verifield | 12 | george-simion | +4.92 | +3.31 |
| pres-2025-r2 | verifield | 12 | nicusor-dan | -4.92 | -3.31 |

### 7.6 Signs of the house effects across the grid

**Final-poll house effects `he` (M-2.5)**: 2 of 41 (election, house, entity) signs are unstable.

| election | house | entity | baseline | min | max | opposite sign in |
|---|---|---|---|---|---|---|
| parl-2024-cd | sociopol | aur | -2.13 | -2.40 | +1.30 | weighting-equal (+1.30) |
| parl-2024-cd | sociopol | pnl | +1.36 | -1.70 | +1.60 | weighting-equal (-1.70) |

**Campaign house effects `che` (M-3.2)**: 7 of 58 (election, house, entity) signs are unstable.

| election | house | entity | baseline | min | max | opposite sign in |
|---|---|---|---|---|---|---|
| parl-2024-cd | verifield | udmr | -0.55 | -0.84 | +0.59 | campaign-days-60 (+0.59) |
| pres-2025-r1 | atlasintel | george-simion | -1.94 | -3.31 | +0.60 | campaign-days-60 (+0.60) |
| pres-2025-r1 | curs | nicusor-dan | +0.43 | -2.05 | +1.55 | campaign-days-60 (-2.05) |
| pres-2025-r1 | verifield | crin-antonescu | +5.80 | -3.15 | +6.32 | campaign-days-60 (-3.15) |
| pres-2025-r1 | verifield | nicusor-dan | -2.43 | -2.58 | +0.96 | campaign-days-60 (+0.96) |
| pres-2025-r2 | sociopol | george-simion | +0.63 | -0.70 | +0.63 | campaign-domestic-only (-0.70) |
| pres-2025-r2 | sociopol | nicusor-dan | -0.63 | -0.63 | +0.70 | campaign-domestic-only (+0.70) |

### 7.7 Cross-election tests across the grid

Every (house, entity) tested in at least one run. Presidential rounds as one unit (`rounds-combined`) and the other attribution modes change only these tests. `two-house elections in`: runs where a tested unit had a single reference house (kept in the test and flagged).

| house | entity | baseline | mean he | t p | t q | stable | changes | two-house elections in |
|---|---|---|---|---|---|---|---|---|
| atlasintel | aur | tested | -2.37 | 0.457 | 0.464 | **unstable** | rounds-combined: 2 election(s) \| attribution-party: 1 election(s) \| attribution-entity: 1 election(s) | window-21: parl-2024-cd, pres-2025-r1 \| early-finals-excluded: parl-2024-cd, pres-2025-r1 |
| curs | aur | tested | -3.54 | 0.284 | 0.464 | **unstable** | window-21: 1 election(s) \| early-finals-excluded: 1 election(s) \| rounds-combined: 2 election(s) \| attribution-party: 1 election(s) \| attribution-entity: 1 election(s) | - |
| sociopol | aur | tested | +1.98 | 0.464 | 0.464 | **unstable** | rounds-combined: 2 election(s) \| attribution-party: 1 election(s) \| attribution-entity: 1 election(s) | window-21: parl-2024-cd, pres-2025-r1 \| early-finals-excluded: parl-2024-cd, pres-2025-r1 |

### 7.8 Herding ratios across the grid

Herding ratios (M-3.4) recomputed for every variation. Rule: see section 7.2. At the baseline 5 of 62 units are evaluated and 0 flagged. `evaluated +` / `evaluated -`: units evaluated only in the variation / only in the baseline; `flag +` / `flag -`: units flagged only there; `max change` is the largest change of the ratio of a unit evaluated in both, in the unit named in `at`.

| variation | evaluated | flagged | lowest ratio | evaluated + | evaluated - | flag + | flag - | max change | at |
|---|---|---|---|---|---|---|---|---|---|
| share-base-all-first | 5 | 0 | 0.68 | - | - | - | - | 0.010 | pres-2025-r1/sociopol/george-simion |
| bandwidth-7 | 5 | 0 | 0.69 | - | - | - | - | 0.274 | pres-2025-r1/sociopol/elena-lasconi |
| bandwidth-21 | 5 | 0 | 0.68 | - | - | - | - | 0.182 | pres-2025-r1/sociopol/elena-lasconi |
| max-gap-14 | 5 | 1 | 0.46 | - | - | pres-2025-r1/sociopol/victor-ponta | - | 0.705 | pres-2025-r1/sociopol/george-simion |
| max-gap-42 | 5 | 0 | 0.68 | - | - | - | - | 0.091 | pres-2025-r1/sociopol/george-simion |
| regime-off | 10 | 4 | 0.10 | 5 units | - | pres-2025-r1/atlasintel/elena-lasconi, pres-2025-r1/atlasintel/victor-ponta, pres-2025-r1/sociopol/crin-antonescu, pres-2025-r1/sociopol/nicusor-dan | - | 2.978 | pres-2025-r1/sociopol/victor-ponta |
| campaign-domestic-only | 5 | 0 | 0.67 | - | - | - | - | 0.070 | pres-2025-r1/sociopol/victor-ponta |
| deff-1 | 5 | 0 | 0.86 | - | - | - | - | 1.710 | pres-2025-r1/sociopol/elena-lasconi |
| deff-2 | 5 | 0 | 0.56 | - | - | - | - | 0.906 | pres-2025-r1/sociopol/elena-lasconi |
| herding-min-polls-3 | 17 | 3 | 0.11 | 12 units | - | parl-2024-cd/curs/psd, parl-2024-cd/curs/sos, pres-2025-r1/atlasintel/elena-lasconi | - | 0.000 | - |
| herding-min-polls-8 | 5 | 0 | 0.68 | - | - | - | - | 0.000 | - |
| campaign-days-60 | 5 | 1 | 0.08 | - | - | pres-2025-r1/sociopol/victor-ponta | - | 1.109 | pres-2025-r1/sociopol/george-simion |
| campaign-days-180 | 5 | 0 | 0.68 | - | - | - | - | 0.000 | - |

The other 18 variations (window-21, window-35, tau-5, tau-10, threshold-0.5, threshold-2, lt-0, lt-1, zero-floor-0.005, weighting-equal, regime-5, regime-20, others-out-m3, result-domestic, early-finals-excluded, rounds-combined, attribution-party, attribution-entity) leave every herding ratio, every evaluation and every flag as in the baseline.

Variations that flip a flag: max-gap-14 (pres-2025-r1/sociopol/victor-ponta added, - removed); regime-off (pres-2025-r1/atlasintel/elena-lasconi, pres-2025-r1/atlasintel/victor-ponta, pres-2025-r1/sociopol/crin-antonescu, pres-2025-r1/sociopol/nicusor-dan added, - removed); herding-min-polls-3 (parl-2024-cd/curs/psd, parl-2024-cd/curs/sos, pres-2025-r1/atlasintel/elena-lasconi added, - removed); campaign-days-60 (pres-2025-r1/sociopol/victor-ponta added, - removed).

## 8. Sensitivity of the campaign verdicts

The M-3.5 verdicts (`sondaje campaign-accuracy`, ADR-0016) at the T-034 defaults and with one parameter changed at a time (T-036). A verdict describes where a house's polls fell relative to the official result (a systematic deviation or a statistical lean), never a motive. `flip`: a verdict in both runs, different; `lost`: a verdict in the baseline, `insufficient_data` in the variation; `new`: `insufficient_data` in the baseline, a verdict in the variation (not a flip). A baseline verdict is *stable* when no variation flips or loses it. The grid was fixed before it was run (T-036 Log). Tables: `uv run sondaje campaign-sensitivity` writes them to `build/campaign_sensitivity/`.

- 17 (house, party) verdicts in the baseline (constant_above 9, constant_below 6, close 1, unclear 1); 13 are the same in all 13 variations.
- curs/aur (parl-2024-cd): unclear in the baseline; constant_below with `half-life-14`, constant_below with `half-life-56`, constant_below with `equal-weights`, close with `ref-n-500`, constant_below with `consistency-2/3`.
- curs/fd (parl-2024-cd): constant_above in the baseline; close with `band-min-2`.
- curs/usr (parl-2024-cd): constant_above in the baseline; unclear with `half-life-56`, unclear with `equal-weights`, unclear with `consistency-1`.
- atlasintel/crin-antonescu (pres-2025-r1): constant_above in the baseline; unclear with `equal-weights`, unclear with `consistency-1`.
- New verdicts for units that are insufficient_data in the baseline (not flips): `min-polls-2` 13, `regimes-all` 3.
- Common miss: 9 of 13 baseline categories are the same in all 13 variations; aur (parl-2024-cd) mixed → ref-n-500: close; pnl (parl-2024-cd) mixed → ref-n-500: close; sos (parl-2024-cd) all_below → band-min-2: close | ref-n-500: close; crin-antonescu (pres-2025-r1) close → ref-n-2000: mixed.

### Verdict counts by variation

| variation | parameter | value | with a verdict | constant_above | constant_below | close | unclear | insufficient_data | flip | lost | new | common miss changed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | defaults | T-034 defaults | 17 | 9 | 6 | 1 | 1 | 55 | 0 | 0 | 0 | 0 |
| half-life-14 | half_life_days | 14 days | 17 | 9 | 7 | 1 | 0 | 55 | 1 | 0 | 0 | 0 |
| half-life-56 | half_life_days | 56 days | 17 | 8 | 7 | 1 | 1 | 55 | 2 | 0 | 0 | 0 |
| equal-weights | half_life_days | equal weights (infinite half-life) | 17 | 7 | 7 | 1 | 2 | 55 | 3 | 0 | 0 | 0 |
| band-min-0.5 | close_band_min_pp | 0.5 pp | 17 | 9 | 6 | 1 | 1 | 55 | 0 | 0 | 0 | 0 |
| band-min-2 | close_band_min_pp | 2 pp | 17 | 8 | 6 | 2 | 1 | 55 | 1 | 0 | 0 | 1 |
| ref-n-500 | close_ref_n | 500 | 17 | 9 | 6 | 2 | 0 | 55 | 1 | 0 | 0 | 3 |
| ref-n-2000 | close_ref_n | 2000 | 17 | 9 | 6 | 1 | 1 | 55 | 0 | 0 | 0 | 1 |
| consistency-2/3 | consistency_min | 2/3 | 17 | 9 | 7 | 1 | 0 | 55 | 1 | 0 | 0 | 0 |
| consistency-1 | consistency_min | 1 (every poll) | 17 | 7 | 6 | 1 | 3 | 55 | 2 | 0 | 0 | 0 |
| min-polls-2 | accuracy_min_polls | 2 | 30 | 13 | 10 | 1 | 6 | 42 | 0 | 0 | 13 | 0 |
| min-polls-4 | accuracy_min_polls | 4 | 17 | 9 | 6 | 1 | 1 | 55 | 0 | 0 | 0 | 0 |
| regimes-all | accuracy_regimes | all (other ballots too) | 20 | 11 | 6 | 1 | 2 | 52 | 0 | 0 | 3 | 0 |
| result-domestic | result_scope (M-1.4) | every poll vs. the domestic result | 17 | 9 | 6 | 1 | 1 | 55 | 0 | 0 | 0 | 0 |

### Baseline verdicts across the grid

| election | house | party | baseline | stable | changes (variation: verdict) |
|---|---|---|---|---|---|
| parl-2024-cd | curs | aur | unclear | **depends** | half-life-14: constant_below \| half-life-56: constant_below \| equal-weights: constant_below \| ref-n-500: close \| consistency-2/3: constant_below |
| parl-2024-cd | curs | fd | constant_above | **depends** | band-min-2: close |
| parl-2024-cd | curs | pnl | constant_above | stable | - |
| parl-2024-cd | curs | psd | constant_above | stable | - |
| parl-2024-cd | curs | sos | close | stable | - |
| parl-2024-cd | curs | udmr | constant_below | stable | - |
| parl-2024-cd | curs | usr | constant_above | **depends** | half-life-56: unclear \| equal-weights: unclear \| consistency-1: unclear |
| pres-2025-r1 | atlasintel | crin-antonescu | constant_above | **depends** | equal-weights: unclear \| consistency-1: unclear |
| pres-2025-r1 | atlasintel | elena-lasconi | constant_above | stable | - |
| pres-2025-r1 | atlasintel | george-simion | constant_below | stable | - |
| pres-2025-r1 | atlasintel | nicusor-dan | constant_above | stable | - |
| pres-2025-r1 | atlasintel | victor-ponta | constant_below | stable | - |
| pres-2025-r1 | sociopol | crin-antonescu | constant_below | stable | - |
| pres-2025-r1 | sociopol | elena-lasconi | constant_above | stable | - |
| pres-2025-r1 | sociopol | george-simion | constant_below | stable | - |
| pres-2025-r1 | sociopol | nicusor-dan | constant_below | stable | - |
| pres-2025-r1 | sociopol | victor-ponta | constant_above | stable | - |

### Direction of the changes

| variation | change | from → to | n | units |
|---|---|---|---|---|
| half-life-14 | flip | unclear → constant_below | 1 | curs/aur (parl-2024-cd) |
| half-life-56 | flip | constant_above → unclear | 1 | curs/usr (parl-2024-cd) |
| half-life-56 | flip | unclear → constant_below | 1 | curs/aur (parl-2024-cd) |
| equal-weights | flip | constant_above → unclear | 2 | curs/usr (parl-2024-cd); atlasintel/crin-antonescu (pres-2025-r1) |
| equal-weights | flip | unclear → constant_below | 1 | curs/aur (parl-2024-cd) |
| band-min-2 | flip | constant_above → close | 1 | curs/fd (parl-2024-cd) |
| ref-n-500 | flip | unclear → close | 1 | curs/aur (parl-2024-cd) |
| consistency-2/3 | flip | unclear → constant_below | 1 | curs/aur (parl-2024-cd) |
| consistency-1 | flip | constant_above → unclear | 2 | curs/usr (parl-2024-cd); atlasintel/crin-antonescu (pres-2025-r1) |

### New verdicts (insufficient_data in the baseline)

| variation | verdict | n | units |
|---|---|---|---|
| min-polls-2 | constant_above | 4 | sociopol/aur (parl-2024-cd); sociopol/psd (parl-2024-cd); curs/elena-lasconi (pres-2025-r1); atlasintel/george-simion (pres-2025-r2) |
| min-polls-2 | constant_below | 4 | sociopol/udmr (parl-2024-cd); curs/george-simion (pres-2025-r1); curs/nicusor-dan (pres-2025-r1); atlasintel/nicusor-dan (pres-2025-r2) |
| min-polls-2 | unclear | 5 | sociopol/pnl (parl-2024-cd); sociopol/sos (parl-2024-cd); sociopol/usr (parl-2024-cd); curs/crin-antonescu (pres-2025-r1); curs/victor-ponta (pres-2025-r1) |
| regimes-all | constant_above | 2 | curs/crin-antonescu (pres-2025-r1); curs/elena-lasconi (pres-2025-r1) |
| regimes-all | unclear | 1 | curs/nicusor-dan (pres-2025-r1) |

### Common miss across the grid

| election | party | baseline | stable | changes (variation: category) |
|---|---|---|---|---|
| parl-2024-cd | aur | mixed | **depends** | ref-n-500: close |
| parl-2024-cd | pnl | mixed | **depends** | ref-n-500: close |
| parl-2024-cd | psd | mixed | stable | - |
| parl-2024-cd | sos | all_below | **depends** | band-min-2: close \| ref-n-500: close |
| parl-2024-cd | udmr | all_below | stable | - |
| parl-2024-cd | usr | all_above | stable | - |
| pres-2025-r1 | crin-antonescu | close | **depends** | ref-n-2000: mixed |
| pres-2025-r1 | elena-lasconi | all_above | stable | - |
| pres-2025-r1 | george-simion | all_below | stable | - |
| pres-2025-r1 | nicusor-dan | close | stable | - |
| pres-2025-r1 | victor-ponta | mixed | stable | - |
| pres-2025-r2 | george-simion | all_above | stable | - |
| pres-2025-r2 | nicusor-dan | all_below | stable | - |

## 9. Bias model (M-4.4, preliminary)

**Limits.** 47 final polls (one per house and election, M-1.6) from 4 houses in 3 elections give 35 (house, entity) estimates; 26 rest on a single (house, election) unit (`few_units`) and are mostly the prior pulled toward the miss all houses shared. Every estimate is preliminary (3 elections or fewer, [ADR-0007](../decisions/0007-mvp-scope.md)). Entities are identified by the party that nominated the candidate (M-4.5). The scales `tau` are shared by all entities, whatever their size, and the two candidates of a presidential round are mirror images of each other (`two_candidate_mirror`), so both count in the scales. The reference is the official result ([ADR-0016](../decisions/0016-official-result-as-primary-reference.md)).

`m` is the house's expected signed error against the official result, in pp (primary; positive: the entity was placed above its result). `b` is the part of it that is the house's own, net of the miss all houses shared; `gamma` is that common miss. Both describe a systematic deviation or statistical lean in the published final polls and say nothing about a motive ([ADR-0003](../decisions/0003-neutral-language.md)). The intervals are 90% credible intervals; `*` marks an interval that excludes 0.

**Result.** 9 of 35 `m` intervals exclude 0 and 0 of 35 `b` intervals do. Where `m` excludes 0 and `b` does not, the deviation is the one all houses shared rather than one particular to a house. Posterior scales (pp): `tau_b` median 1.21 [0.13, 2.64]; `tau_gamma` median 3.46 [2.40, 4.95]; `tau_eps` median 2.61 [1.75, 3.56]. Fit checks pass.

| house | entity | units | m (pp) | m 90% interval | P(m>0) | b (pp) | b 90% interval | status |
|---|---|---|---|---|---|---|---|---|
| atlasintel | aur | 3 | -0.2 | [-2.1, +1.7] | 0.44 | -0.3 | [-2.2, +1.4] | ok |
| atlasintel | crin-antonescu | 1 | +1.9 | [-1.2, +5.1] | 0.84 | +0.8 | [-1.0, +3.6] | few_units |
| atlasintel | drept | 1 | -0.1 | [-3.6, +3.4] | 0.48 | - | - | few_units |
| atlasintel | fd | 1 | +0.5 | [-2.5, +3.5] | 0.61 | -0.0 | [-2.1, +2.1] | few_units |
| atlasintel | nicusor-dan | 2 | -2.1 | [-4.4, +0.3] | 0.08 | +0.7 | [-1.0, +3.1] | ok |
| atlasintel | pnl | 1 | +0.8 | [-2.2, +3.8] | 0.68 | -0.5 | [-2.9, +1.4] | few_units |
| atlasintel | pot | 1 | -0.8 | [-4.3, +2.8] | 0.35 | - | - | few_units |
| atlasintel | psd | 1 | +1.9 | [-1.5, +5.2] | 0.83 | -1.0 | [-4.1, +0.9] | few_units |
| atlasintel | reper | 1 | +0.2 | [-3.3, +3.7] | 0.54 | - | - | few_units |
| atlasintel | sens | 1 | -0.3 | [-3.8, +3.2] | 0.45 | - | - | few_units |
| atlasintel | sos | 1 | -1.1 | [-3.9, +1.8] | 0.26 | -0.3 | [-2.5, +1.7] | few_units |
| atlasintel | udmr | 1 | -1.2 | [-4.1, +1.6] | 0.23 | -0.0 | [-2.1, +2.1] | few_units |
| atlasintel | usr | 2 | +3.3* | [+1.0, +5.7] | 0.99 | +0.8 | [-0.9, +3.3] | ok |
| atlasintel | victor-ponta | 1 | +1.2 | [-1.9, +4.2] | 0.74 | -0.7 | [-3.4, +1.1] | few_units |
| curs | aur | 3 | -0.8 | [-3.0, +1.3] | 0.29 | -0.9 | [-3.3, +0.7] | ok |
| curs | crin-antonescu | 1 | +1.2 | [-1.8, +4.2] | 0.74 | +0.1 | [-2.0, +2.2] | few_units |
| curs | fd | 1 | +0.6 | [-2.4, +3.6] | 0.63 | +0.1 | [-2.0, +2.3] | few_units |
| curs | nicusor-dan | 2 | -3.2* | [-5.6, -0.9] | 0.01 | -0.4 | [-2.7, +1.3] | ok |
| curs | pnl | 1 | +2.1 | [-1.0, +5.4] | 0.86 | +0.8 | [-1.0, +3.7] | few_units |
| curs | psd | 1 | +3.9* | [+0.6, +7.5] | 0.98 | +1.0 | [-0.9, +4.1] | few_units |
| curs | sos | 1 | -0.8 | [-3.6, +2.1] | 0.32 | +0.0 | [-2.0, +2.2] | few_units |
| curs | udmr | 1 | -1.3 | [-4.2, +1.5] | 0.22 | -0.1 | [-2.3, +1.9] | few_units |
| curs | usr | 2 | +2.8* | [+0.5, +5.0] | 0.98 | +0.2 | [-1.6, +2.3] | ok |
| curs | victor-ponta | 1 | +1.9 | [-1.1, +4.8] | 0.85 | -0.0 | [-2.2, +2.1] | few_units |
| sociopol | aur | 3 | +0.7 | [-1.3, +3.0] | 0.69 | +0.6 | [-1.0, +2.8] | ok |
| sociopol | crin-antonescu | 1 | +0.5 | [-2.8, +3.5] | 0.61 | -0.7 | [-3.4, +1.2] | few_units |
| sociopol | nicusor-dan | 2 | -3.3* | [-5.8, -0.9] | 0.01 | -0.5 | [-2.9, +1.2] | ok |
| sociopol | pnl | 1 | +1.1 | [-1.8, +4.1] | 0.74 | -0.1 | [-2.3, +1.9] | few_units |
| sociopol | psd | 1 | +3.6* | [+0.4, +6.9] | 0.97 | +0.6 | [-1.3, +3.3] | few_units |
| sociopol | sos | 1 | -0.8 | [-3.6, +2.1] | 0.32 | +0.0 | [-2.0, +2.2] | few_units |
| sociopol | udmr | 1 | -1.3 | [-4.2, +1.5] | 0.22 | -0.1 | [-2.3, +1.9] | few_units |
| sociopol | usr | 2 | +2.4* | [+0.1, +4.6] | 0.96 | -0.1 | [-2.1, +1.8] | ok |
| sociopol | victor-ponta | 1 | +3.0 | [-0.3, +6.6] | 0.93 | +1.1 | [-0.8, +4.3] | few_units |
| verifield | aur | 1 | +6.3* | [+3.1, +9.8] | 1.00 | +0.7 | [-1.2, +3.4] | few_units |
| verifield | nicusor-dan | 1 | -6.2* | [-9.6, -3.0] | 0.00 | -0.7 | [-3.6, +1.2] | few_units |

`b` is empty where it is not identified (`not_identified`: no other house polled the entity in the election).

**Sensitivity to the priors and to `deff` (T-040, S1 to S11).** Read from `build/bayes/prior_sensitivity_summary.csv` (written by `uv run sondaje bayes --sensitivity`; its baseline row matches).

One change at a time from the baseline; `tau_*` are posterior medians (pp); `m excl. 0` / `b excl. 0` count the intervals that exclude 0 and, in brackets, how many of those flags differ from the baseline; the last two columns are the largest change of a posterior mean (pp).

| variant | change | fit checks | tau_b | tau_gamma | tau_eps | m excl. 0 | b excl. 0 | max change of m | max change of b |
|---|---|---|---|---|---|---|---|---|---|
| baseline | baseline (D-2) | pass | 1.21 | 3.46 | 2.61 | 9 | 0 | 0.00 | 0.00 |
| S1 | tau_b ~ halfnormal(2.5) | pass | 1.10 | 3.46 | 2.64 | 9 | 0 | 0.12 | 0.13 |
| S2 | tau_b ~ halfnormal(10) | pass | 1.24 | 3.46 | 2.60 | 9 | 0 | 0.03 | 0.04 |
| S3 | tau_gamma ~ halfnormal(2.5) | pass | 1.19 | 3.25 | 2.63 | 9 | 0 | 0.15 | 0.04 |
| S4 | tau_gamma ~ halfnormal(10) | pass | 1.21 | 3.53 | 2.61 | 9 | 0 | 0.04 | 0.01 |
| S5 | both halfcauchy(2.5) | pass | 1.03 | 3.33 | 2.67 | 9 | 0 | 0.23 | 0.19 |
| S6 | both uniform(0, tau_max) | pass | 1.25 | 3.55 | 2.59 | 9 | 0 | 0.09 | 0.06 |
| S7 | deff = 1.0 | pass | 1.27 | 3.51 | 2.72 | 9 | 0 | 0.23 | 0.10 |
| S8 | deff = 2.0 | pass | 1.15 | 3.42 | 2.50 | 9 | 0 | 0.21 | 0.08 |
| S9 | tau_eps = 0 (M-4.4 as first written) | pass | 2.67 | 3.69 | 0.00 | 20 (11 differ) | 6 (6 differ) | 3.54 | 3.44 |
| S10 | tau_eps ~ halfnormal(2.5) | pass | 1.28 | 3.48 | 2.52 | 9 | 0 | 0.11 | 0.10 |
| S11 | tau_eps ~ halfnormal(10) | pass | 1.19 | 3.46 | 2.63 | 9 | 0 | 0.03 | 0.02 |

The variants that change which intervals exclude 0: S9 (tau_eps = 0 (M-4.4 as first written)): 20 `m` and 6 `b` intervals exclude 0, against 9 and 0. That variant is the model as M-4.4 first wrote it, with sampling error only. T-040 (D-7) found that the final-poll errors are larger than sampling error alone allows, so without the non-sampling term `tau_eps` the intervals are narrower than the data support. The default keeps `tau_eps` (T-040 D-7).

The other 10 variants (S1, S2, S3, S4, S5, S6, S7, S8, S10, S11) move a posterior mean by at most 0.23 pp (`m`) and 0.19 pp (`b`).

## 10. Herding (M-3.4)

**Limits.** 62 (election, house, entity) units have campaign polls (M-3.2, up to 120 days before the vote; "others" is not evaluated). A unit needs at least 5 polls with a market of the other houses and a known sample size (one fewer per extra ballot regime); 5 reach it, in 1 house (Sociopol (`sociopol`)) and 1 election (`pres-2025-r1`): one evaluable house, so no comparison between houses is possible. 57 units are `insufficient_data` (`below_min_polls` 57); they have no ratio, and none is filled in. Where only the total sample size is published (`n_method = sample_size`), `n` is overstated, the expected variance is understated and the ratio is biased upward. The reference is the market of the other houses, which rests on 3 other houses at most (I-013).

`ratio` is the observed variance of the house's campaign poll shares over the variance that sampling (with the design effect) and the movement of the other houses' market allow. The flag is `ratio < 0.5`; the 90% interval is reported next to it, not folded in. A low ratio is a statistical pattern (polls varying less than expected); it can come from weighting to fixed targets, smoothing or a stable electorate, and says nothing about a motive ([ADR-0003](../decisions/0003-neutral-language.md)).

**Result.** 5 of 62 units evaluated, 0 flagged; the lowest ratio is 0.68 (`pres-2025-r1`, sociopol, nicusor-dan, 90% interval [0.37, 1.72]). A ratio above 1 means the polls varied more than expected, for example when the house's deviation from the market changed over the campaign.

| election | house | entity | polls used/total | df | ratio | 90% interval | p low | q low | flag | notice | ratio over the grid | flagged in any variation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pres-2025-r1 | sociopol | crin-antonescu | 12/12 | 10 | 1.06 | [0.58, 2.69] | 0.610 | 1.000 | no | - | 0.37 to 1.27 | yes |
| pres-2025-r1 | sociopol | elena-lasconi | 12/12 | 10 | 3.86 | [2.11, 9.79] | 1.000 | 1.000 | no | - | 2.95 to 5.57 | no |
| pres-2025-r1 | sociopol | george-simion | 11/12 | 9 | 1.69 | [0.90, 4.56] | 0.914 | 1.000 | no | - | 0.58 to 2.41 | no |
| pres-2025-r1 | sociopol | nicusor-dan | 12/12 | 10 | 0.68 | [0.37, 1.72] | 0.253 | 1.000 | no | - | 0.10 to 0.86 | yes |
| pres-2025-r1 | sociopol | victor-ponta | 11/12 | 9 | 0.92 | [0.49, 2.48] | 0.489 | 1.000 | no | - | 0.08 to 3.89 | yes |

`p low` is the one-sided p-value for "less variation than expected" (chi-square, conservative with a trend) and `q low` its Benjamini-Hochberg q-value over the evaluated units (M-4.5). `ratio over the grid` is the range of the ratio over the variations of section 7.8 in which the unit is evaluated.

**Sensitivity.** The herding ratios are part of the grid of section 7 (`deff`, `bandwidth_days`, `herding_min_polls`, `campaign_days` and the other parameters); the units that gain or lose an evaluation and the flags that flip are in section 7.8.

## 11. Convergence (M-3.3)

**Limits.** 70 (election, house, entity) units have campaign polls; 6 are evaluable, in 1 house (Sociopol (`sociopol`)) and 1 election (`pres-2025-r1`): one evaluable house. The early campaign is the polls more than 28 days before the vote, with at least 3 evaluated; the final quantity is the deviation of the house's final poll from the other houses' market. 64 units are `insufficient_data` (`few_polls` 27, `few_polls;final_poll_lacks_entity` 2, `few_polls;no_final_poll` 15, `no_early_polls` 16, `no_early_polls;final_no_reference` 4); several reasons are joined with `;`. Nothing is filled in. The thresholds `c1` = 2 pp and `c2` = 0.33 are METHODOLOGY defaults and are not validated: there is no ground truth for convergence, so the calibration below reports counts and does not fit a threshold. With 3 elections every result is preliminary.

The flag is raised when `|che_early| >= c1`, `|he_final_vs_market| <= c2 * |che_early|` and the 90% interval of `che_early` excludes 0 (owner decision 2026-11-30). It describes a pattern in the polls, an early deviation from the other houses' market that narrowed near the vote, and says nothing about why: opinion may have moved, the market may have moved, or the house may have changed its method ([ADR-0003](../decisions/0003-neutral-language.md)).

**Caveat (T-042 D-7).** With 3 or 4 houses, the market of a house is the average of the 2 or 3 others, so one house whose early deviation narrows also moves the market the other houses are compared with: a mirror pattern can appear in a house whose own polls did not change. `early_ref_houses` and `final_ref_houses` name the houses behind each market. A flag on "others" reflects how many options a house names; it stays in the output but does not count in the trust score (T-042 Q-4).

**Result.** 6 of 70 units evaluable, 2 flagged: sociopol on others in `pres-2025-r1`, sociopol on nicusor-dan in `pres-2025-r1`.

| election | house | entity | early polls | che early (pp) | 90% interval | final (pp) | ratio | p if constant | reference houses (early / final) | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| pres-2025-r1 | sociopol | others | 7 | -9.0 | [-11.8, -6.1] | -2.1 | 0.23 | 0.000 | atlasintel, curs, verifield / atlasintel, curs | **yes** |
| pres-2025-r1 | sociopol | crin-antonescu | 7 | -9.8 | [-12.9, -6.6] | -3.7 | 0.38 | 0.000 | atlasintel, curs, verifield / atlasintel, curs | no |
| pres-2025-r1 | sociopol | elena-lasconi | 7 | +4.3 | [+2.9, +5.8] | -2.6 | 0.60 | 0.002 | atlasintel, curs, verifield / atlasintel, curs | no |
| pres-2025-r1 | sociopol | george-simion | 6 | +6.5 | [+3.0, +10.0] | +3.6 | 0.56 | 0.020 | atlasintel, curs, verifield / atlasintel, curs | no |
| pres-2025-r1 | sociopol | nicusor-dan | 7 | -11.1 | [-14.3, -7.9] | -0.7 | 0.06 | 0.000 | atlasintel, curs, verifield / atlasintel, curs | **yes** |
| pres-2025-r1 | sociopol | victor-ponta | 6 | +12.2 | [+8.7, +15.8] | +5.4 | 0.44 | 0.000 | atlasintel, curs, verifield / atlasintel, curs | no |

`ratio` is `|final| / |che early|`; `p if constant` is the probability that the final poll's sampling noise alone would raise the flag if the house's deviation had stayed at `che early` until the vote.

### 11.1 Calibration grid

No threshold is fitted. The grid is 19 points: `c1` and `c2` over their documented values, then one change at a time from the defaults (the window, the final measure, the minimum of early polls, the interval condition and the ballot regime of the early polls). At the baseline 6 units are evaluable and 2 flagged; `expected if constant` is the number of flags that sampling noise alone would raise if every evaluable house's deviation had stayed constant.

| variation | value | evaluable | flagged | expected if constant | flagged only here | flagged only in baseline |
|---|---|---|---|---|---|---|
| baseline | METHODOLOGY defaults | 6 | 2 | 0.022 | - | - |
| c1-1_c2-0.2 | 1 pp, 0.2 | 6 | 1 | 0.007 | - | pres-2025-r1/sociopol/others |
| c1-1_c2-0.33 | 1 pp, 0.33 | 6 | 2 | 0.022 | - | - |
| c1-1_c2-0.5 | 1 pp, 0.5 | 6 | 4 | 0.082 | pres-2025-r1/sociopol/crin-antonescu, pres-2025-r1/sociopol/victor-ponta | - |
| c1-2_c2-0.2 | 2 pp, 0.2 | 6 | 1 | 0.007 | - | pres-2025-r1/sociopol/others |
| c1-2_c2-0.5 | 2 pp, 0.5 | 6 | 4 | 0.082 | pres-2025-r1/sociopol/crin-antonescu, pres-2025-r1/sociopol/victor-ponta | - |
| c1-3_c2-0.2 | 3 pp, 0.2 | 6 | 1 | 0.007 | - | pres-2025-r1/sociopol/others |
| c1-3_c2-0.33 | 3 pp, 0.33 | 6 | 2 | 0.022 | - | - |
| c1-3_c2-0.5 | 3 pp, 0.5 | 6 | 4 | 0.082 | pres-2025-r1/sociopol/crin-antonescu, pres-2025-r1/sociopol/victor-ponta | - |
| c1-4_c2-0.2 | 4 pp, 0.2 | 6 | 1 | 0.007 | - | pres-2025-r1/sociopol/others |
| c1-4_c2-0.33 | 4 pp, 0.33 | 6 | 2 | 0.022 | - | - |
| c1-4_c2-0.5 | 4 pp, 0.5 | 6 | 4 | 0.082 | pres-2025-r1/sociopol/crin-antonescu, pres-2025-r1/sociopol/victor-ponta | - |
| window-21 | 21 | 6 | 2 | 0.033 | - | - |
| window-35 | 35 | 6 | 2 | 0.013 | - | - |
| final-final_window_mean | final_window_mean | 6 | 1 | 0.012 | - | pres-2025-r1/sociopol/nicusor-dan |
| final-m25_he | m25_he | 5 | 1 | - | - | pres-2025-r1/sociopol/others |
| min-early-2 | 2 | 24 | 3 | 0.250 | pres-2025-r1/atlasintel/nicusor-dan | - |
| no-early-interval | false (interval of che_early not required to exclude 0) | 6 | 2 | 0.022 | - | - |
| early-final-ballot | early polls of the final ballot only | 6 | 1 | 0.209 | - | pres-2025-r1/sociopol/others |

`c1` does not bind on this data: every evaluable `|che_early|` is at least 4.3 pp. Over the (`c1`, `c2`) points, the number of flagged units is 1 at `c2` = 0.2, 2 at `c2` = 0.33, 4 at `c2` = 0.5. The defaults are kept: nothing in the grid is a reason to move them, and they were not chosen to flag or spare any house.

With `min_early_polls` = 2, 24 units are evaluable and pres-2025-r1/atlasintel/nicusor-dan is flagged in addition, in a house with no flag at the baseline: the pattern the caveat above describes (D-7), which this grid cannot tell apart from a change in that house's own polls.

Descriptive only (ADR-0003): a flag says that the house's early-campaign deviation from the other houses' market was large and that its final poll was much closer to that market. It does not say why: opinion may have moved, the market may have moved, or the house may have changed its method. With few houses, the market of one house is the average of the others, so a large early deviation of one house that narrows also moves the market the other houses are compared with (see early_ref_houses, final_ref_houses). The thresholds c1 and c2 are METHODOLOGY defaults and are not validated: there is no ground truth for convergence.

## 12. Trust score (M-5.1, provisional and internal)

**Limits.** The score is provisional and internal ([ADR-0007](../decisions/0007-mvp-scope.md), [ADR-0010](../decisions/0010-grades-and-card-framing.md)): a grade needs final polls in at least 3 elections, and with at most 3 every grade is provisional. 3 of 4 houses are rated (AtlasIntel (`atlasintel`), CURS (`curs`), Sociopol (`sociopol`)); the others have no grade yet. A percentile is a rank among the rated houses: with 3 houses it moves in steps of 25, and a grade says how a house ranks among them, not an absolute level. The weights (accuracy 35%, bias 30%, transparency 15%, behaviour 10%, track record 10%) are the M-5.1 defaults and are not validated (M-5.4). The behaviour component counts a flag only when every rated house could be evaluated: M-3.3 and M-3.4 are evaluable for one house only (sections 10 and 11), so no flag changes a score. The shrinkage keeps the score at or below the stated maximum, so no house can reach grade A on 3 elections. Grades are provisional and internal, never final ratings.

| house | elections | score | max score | grade (provisional, internal) | certainty |
|---|---|---|---|---|---|
| atlasintel | 3 | 66.25 | 75.0 | C | medium |
| curs | 3 | 37.50 | 75.0 | F | medium |
| sociopol | 3 | 46.25 | 75.0 | D | medium |
| verifield | 1 | - | 62.5 | no grade yet | low |

Percentile among the rated houses (0 to 100, higher is closer to the result, more consistent in direction, more transparent) and, in brackets, the raw value (pp for accuracy and bias, a percentage of items for transparency, a penalty rate for behaviour, elections for the track record):

| house | accuracy (M-5.1a) | bias (M-5.1b) | transparency (M-5.1c) | behaviour (M-5.1d) | track record (M-5.1e) |
|---|---|---|---|---|---|
| atlasintel | 100 (-1.96) | 100 (3.27) | 50 (75.00) | 50 (0.00) | 50 (3.00) |
| curs | 0 (0.34) | 0 (3.83) | 100 (85.71) | 50 (0.00) | 50 (3.00) |
| sociopol | 50 (-0.10) | 50 (3.45) | 0 (73.33) | 50 (0.00) | 50 (3.00) |
| verifield | not rated | not rated | not rated | not rated | not rated |

The behaviour flags behind M-5.1d, per house (`not_in_basis`: the flag is shown but not scored, because not every rated house is evaluable):

| house | part | units | status | reason |
|---|---|---|---|---|
| atlasintel | convergence | 0 flagged of 0 evaluated (house, election) units | not_in_basis | not_evaluable_for_every_house |
| atlasintel | herding | 0 flagged of 0 evaluated (house, election) units | not_in_basis | not_evaluable_for_every_house |
| curs | convergence | 0 flagged of 0 evaluated (house, election) units | not_in_basis | not_evaluable_for_every_house |
| curs | herding | 0 flagged of 0 evaluated (house, election) units | not_in_basis | not_evaluable_for_every_house |
| sociopol | convergence | 1 flagged of 1 evaluated (house, election) units: pres-2025-r1 (nicusor-dan) | not_in_basis | not_evaluable_for_every_house |
| sociopol | herding | 0 flagged of 1 evaluated (house, election) units | not_in_basis | not_evaluable_for_every_house |
| verifield | convergence | 0 flagged of 0 evaluated (house, election) units | not_in_basis | not_evaluable_for_every_house |
| verifield | herding | 0 flagged of 0 evaluated (house, election) units | not_in_basis | not_evaluable_for_every_house |

### 12.1 Sensitivity of the grades

11 variants, fixed before the results were seen (T-043 Log), each changing one choice of the score: the election weights (R1 to R3), the accuracy measure (A1), the bias measure and the minimum of units (B1 to B3), the behaviour basis (H1, H2), the pool of houses (P1) and the component weights (W1). Each cell is the grade (and score) of the house under the variant; the baseline column is the default. 12 (variant, house) grades differ from the baseline.

| variant | change | atlasintel | curs | sociopol | verifield |
|---|---|---|---|---|---|
| baseline | defaults (T-043) | C (66.25) | F (37.50) | D (46.25) | no grade yet |
| R1 | equal election weights | C (66.25) | F (37.50) | D (46.25) | no grade yet |
| R2 | recency half-life 2 years | C (66.25) | F (37.50) | D (46.25) | no grade yet |
| R3 | recency half-life 8 years | C (66.25) | F (37.50) | D (46.25) | no grade yet |
| A1 | accuracy = recency-weighted mae_common | C (66.25) | F (37.50) | D (46.25) | no grade yet |
| B1 | bias over entities with >= 2 units | D (51.25) **changed** | D (52.50) **changed** | D (46.25) | no grade yet |
| B2 | bias = mean over elections of \|m\| x P(side) | C (58.75) | D (52.50) **changed** | F (38.75) **changed** | no grade yet |
| B3 | bias from b (net of the common miss) | C (58.75) | D (52.50) **changed** | F (38.75) **changed** | no grade yet |
| H1 | behaviour on evaluated units only | C (67.50) | F (38.75) | D (43.75) | no grade yet |
| H2 | behaviour strict | insufficient data **changed** | insufficient data **changed** | insufficient data **changed** | no grade yet |
| P1 | pool = every house with a value | C (69.17) | D (50.00) **changed** | C (55.83) **changed** | no grade yet |
| W1 | equal weights | C (60.00) | D (45.00) **changed** | D (45.00) | no grade yet |

- atlasintel: the baseline grade (C) is the grade in 9 of 10 variants that give the house a grade.
- curs: the baseline grade (F) is the grade in 5 of 10 variants that give the house a grade.
- sociopol: the baseline grade (D) is the grade in 7 of 10 variants that give the house a grade.
- Under the variant(s) H2, no house gets a score: behaviour is not evaluable for every house, and nothing is imputed.

A grade that differs between variants shows how far the ranking among 3 houses depends on one choice of the score: a small difference between two inputs moves a house by a percentile step. The grades stay provisional and internal.

## Files

`uv run sondaje report` writes, to `build/report/`: `variations.csv`, `rankings.csv`, `house_effects.csv`, `campaign_effects.csv`, `tests.csv`, `herding.csv`, `rank_stability.csv`, `he_stability.csv`, `che_stability.csv`, `test_stability.csv`, `herding_stability.csv`, `effect_sizes.csv`, `time_matched.csv`, `coverage.csv`, `inventory.csv`, and this summary as `first-analysis.md`. Every CSV is in long form with a `variation_id` column where it covers the grid. The tables of section 8 are written by `uv run sondaje campaign-sensitivity` to `build/campaign_sensitivity/`. Sections 9 to 12 are computed in the same run with the defaults of `uv run sondaje bayes`, `herding`, `convergence` and `trust`; their own tables are written by those commands to `build/bayes/`, `build/herding/`, `build/convergence/` and `build/trust/`. The prior sensitivity of section 9 is read from `build/bayes/prior_sensitivity_summary.csv`, written by `uv run sondaje bayes --sensitivity`.

# First analysis report: pollster accuracy and house effects

> Generated from `data/` by `uv run sondaje report --summary docs/reports/first-analysis.md` (T-025, T-046). Do not edit by hand: change the data or the code and regenerate. The methodology is [METHODOLOGY.md](../METHODOLOGY.md) (M-1 to M-5); the full tables are written to `build/report/`.

## 1. Limitations (read first)

- **Sample of elections.** 5 elections (ep-2024, parl-2024-cd, pres-2024-r1, pres-2025-r1, pres-2025-r2). Each round of a presidential election counts as a separate unit (M-1.6, owner decision 2026-11-28), although two rounds of one election are two weeks apart and polled by the same houses, so their errors are unlikely to be independent.
- **Houses.** 4 pollsters (atlasintel, curs, sociopol, verifield; ADR-0012). Houses with a final poll per election: `ep-2024` 2, `parl-2024-cd` 3, `pres-2024-r1` 4, `pres-2025-r1` 3, `pres-2025-r2` 4. A house effect is measured against the other houses of the dataset only (M-2.8, I-013), so it is relative to 1 to 3 other houses, not to the whole industry.
- **Data coverage.** 74 polls recorded, 63 eligible for the metrics, 28 inside the 28-day accuracy window, 16 final polls (one per house and election). 1 publication(s) in the inventories are not yet processed. Coverage per house and election is in section 2.
- **Verified polls.** 30 of 74 polls (41%) are marked `verified` against the original publication; by house: atlasintel 9/15, curs 17/18, sociopol 2/30, verifield 2/11. Unverified values come from media reports of the poll and may contain transcription or reporting differences.
- **Sample sizes.** 52 of 63 eligible polls publish only the total sample size (`n_method = sample_size`), which overstates the number of respondents behind the vote shares: their sampling errors are understated and their z-scores overstated (M-1.1 OI-5, M-4.1).
- **Significance is preliminary** ([ADR-0007](../decisions/0007-mvp-scope.md)). Each (house, election) is one unit (M-1.6), so no house has more than 5 units; 8 of 51 (house, entity) combinations reach the 3 units a test needs. With 3 units a two-sided sign test cannot give a p-value below 0.25, and a t-test has 2 degrees of freedom. Benjamini-Hochberg q-values are shown next to the p-values.
- **Annulled round** (pres-2024-r1; registry status `annulled`): the Constitutional Court annulled the whole 2024 presidential electoral process (decision no. 32 of 6 December 2024). Its polls are compared with the official count of the votes cast, as for any round, and it is in every descriptive section; it is in no input of the trust score of section 12 (`graded_elections`, [ADR-0020](../decisions/0020-annulled-election-in-analysis.md)), whose variant G1 grades it. A house's error on it is a deviation from the count, not a finding about the annulment.
- **Two-house elections** (ep-2024): In an election with only two houses, each house effect is the gap to the other house: the two values are mirror images and do not show which house deviates. They stay in the tests and are flagged (owner decision 2026-11-28).
- **Two-candidate rounds** (pres-2025-r2): the two candidates' errors, and so their house effects, are mirror images of each other.
- **Descriptive results.** Rankings and house effects describe systematic deviations of published polls from the result and from the other houses. A difference between houses can be sampling noise, and none of the figures says anything about a motive ([ADR-0003](../decisions/0003-neutral-language.md)).
- **Phase 4 (sections 9 to 12).** The bias model, herding, convergence and the trust score rest on the same 5 elections and are preliminary. Herding is evaluable for 17 of 116 units (2 houses) and convergence for 21 of 131 (2 houses); every other unit is `insufficient_data` with its reason, and nothing is imputed. The grades of section 12 are provisional and internal ([ADR-0007](../decisions/0007-mvp-scope.md), [ADR-0010](../decisions/0010-grades-and-card-framing.md)).

## Key figures

- `ep-2024`: on the common comparison set the final poll closest to the result was sociopol (MAE 3.36 pp, 18 days out), the furthest curs (MAE 3.74 pp, 10 days out).
- `parl-2024-cd`: on the common comparison set the final poll closest to the result was atlasintel (MAE 3.23 pp, 3 days out), the furthest curs (MAE 4.20 pp, 26 days out).
- `pres-2024-r1`: on the common comparison set the final poll closest to the result was verifield (MAE 3.14 pp, 3 days out), the furthest sociopol (MAE 7.35 pp, 16 days out).
- `pres-2025-r1`: on the common comparison set the final poll closest to the result was sociopol (MAE 3.38 pp, 4 days out), the furthest curs (MAE 4.72 pp, 24 days out).
- `pres-2025-r2`: on the common comparison set the final poll closest to the result was atlasintel (MAE 3.14 pp, 3 days out), the furthest verifield (MAE 10.56 pp, 12 days out).
- Largest final-poll house effect: sociopol showed victor-ponta ~9.0 pp higher than the other houses did, relative to the result (`pres-2025-r1`, he = +9.03 pp).
- Rankings by relative accuracy: 4 of 6 stable across the grid (per election and the cross-election mean).
- Final-poll house effect signs: 2 of 83 unstable across the grid; campaign house effect signs: 12 of 110.
- 8 (house, entity) combinations tested (preliminary); smallest t-test q-value 0.39, smallest sign-test p-value 0.25 (floor 0.25 with 3 elections).
- Bias model (M-4.4, preliminary): 20 of 60 `m` intervals and 0 of 60 `b` intervals exclude 0 (section 9).
- Herding (M-3.4): 17 of 116 units evaluable, 2 flagged; convergence (M-3.3): 21 of 131 evaluable, 2 flagged (sections 10, 11).
- Trust score (M-5.1, provisional and internal): 3 of 4 houses have a grade; the others have no grade yet (section 12).

## 2. Data coverage

Polls recorded per election and house (`polls`), of which marked `verified`, eligible for the metrics (M-1.3, M-1.7), and inside the accuracy window, with the final poll used in the comparisons between houses.

| election | house | polls | verified | eligible | in window | final poll: days before | final poll: target | final poll: verified |
|---|---|---|---|---|---|---|---|---|
| ep-2024 | atlasintel | 1 | 0 | 1 | 0 | - |  | - |
| ep-2024 | curs | 3 | 3 | 3 | 1 | 10 | domestic | True |
| ep-2024 | sociopol | 4 | 0 | 3 | 1 | 18 | domestic | False |
| parl-2024-cd | atlasintel | 1 | 1 | 1 | 1 | 3 | domestic | True |
| parl-2024-cd | curs | 5 | 5 | 5 | 1 | 26 | domestic | True |
| parl-2024-cd | sociopol | 2 | 0 | 2 | 1 | 9 | domestic | False |
| parl-2024-cd | verifield | 2 | 0 | 1 | 0 | - |  | - |
| pres-2024-r1 | atlasintel | 3 | 1 | 3 | 3 | 2 | domestic | False |
| pres-2024-r1 | curs | 5 | 5 | 5 | 1 | 19 | domestic | True |
| pres-2024-r1 | sociopol | 7 | 0 | 7 | 2 | 16 | domestic | False |
| pres-2024-r1 | verifield | 6 | 1 | 5 | 3 | 3 | domestic | False |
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
| (no election) | atlasintel | 1 | 0 | 1 | 0 |
| (no election) | sociopol | 1 | 0 | 1 | 0 |
| ep-2024 | atlasintel | 5 | 2 | 3 | 0 |
| ep-2024 | curs | 8 | 3 | 5 | 0 |
| ep-2024 | sociopol | 11 | 10 | 1 | 0 |
| ep-2024 | verifield | 2 | 0 | 2 | 0 |
| parl-2024-cd | atlasintel | 2 | 1 | 1 | 0 |
| parl-2024-cd | curs | 11 | 5 | 6 | 0 |
| parl-2024-cd | sociopol | 8 | 3 | 5 | 0 |
| parl-2024-cd | verifield | 6 | 4 | 2 | 0 |
| pres-2024-r1 | atlasintel | 7 | 5 | 2 | 0 |
| pres-2024-r1 | curs | 9 | 5 | 4 | 0 |
| pres-2024-r1 | sociopol | 24 | 16 | 8 | 0 |
| pres-2024-r1 | verifield | 18 | 11 | 7 | 0 |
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

**ep-2024**

| house | days before | k | MAE | k common | MAE common | RA | B | rank RA | rank MAE |
|---|---|---|---|---|---|---|---|---|---|
| sociopol | 18 | 9 | 2.99 | 8 | 3.36 | -0.37 | 0.454 | 1 | 1 |
| curs | 10 | 8 | 3.74 | 8 | 3.74 | +0.37 | 0.702 | 2 | 2 |

**parl-2024-cd**

| house | days before | k | MAE | k common | MAE common | RA | B | rank RA | rank MAE |
|---|---|---|---|---|---|---|---|---|---|
| atlasintel | 3 | 12 | 2.02 | 7 | 3.23 | -0.50 | 0.295 | 1 | 1 |
| sociopol | 9 | 7 | 3.27 | 7 | 3.27 | -0.45 | 0.264 | 2 | 2 |
| curs | 26 | 8 | 3.92 | 7 | 4.20 | +0.95 | 0.369 | 3 | 3 |

**pres-2024-r1**

| house | days before | k | MAE | k common | MAE common | RA | B | rank RA | rank MAE |
|---|---|---|---|---|---|---|---|---|---|
| verifield | 3 | 9 | 2.79 | 8 | 3.14 | -2.49 | 0.289 | 1 | 1 |
| atlasintel | 2 | 9 | 3.45 | 8 | 3.60 | -2.03 | 0.421 | 2 | 2 |
| curs | 19 | 8 | 5.63 | 8 | 5.63 | +2.03 | 0.508 | 3 | 3 |
| sociopol | 16 | 8 | 7.35 | 8 | 7.35 | +3.75 | 0.830 | 4 | 4 |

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
| atlasintel | 4 | 3.10 | 3.44 | -1.95 | 1 | 1 |
| verifield | 2 | 6.68 | 6.85 | +0.46 | 2 | 4 |
| sociopol | 5 | 5.03 | 5.10 | +0.61 | 3 | 2 |
| curs | 5 | 5.03 | 5.09 | +0.70 | 4 | 3 |

## 4. House effects per party (final polls)

Relative house effect `he` of each final poll (M-2.5): the house's signed error minus the recency-weighted mean error of the other houses' final polls, on the common comparison set (M-2.8), in pp. Positive: the house showed the entity higher than the other houses did, relative to the result. `others` is the common "others" bucket.

**ep-2024** (2 houses) — two houses: In an election with only two houses, each house effect is the gap to the other house: the two values are mirror images and do not show which house deviates.

| house | psd-pnl | alianta-aur | adu | udmr | sos | reper | pusl | others |
|---|---|---|---|---|---|---|---|---|
| curs | +8.00 | -8.00 | -1.00 | +0.00 | +3.00 | -2.00 | +3.00 | -3.00 |
| sociopol | -8.00 | +8.00 | +1.00 | +0.00 | -3.00 | +2.00 | -3.00 | +3.00 |

Merged into the common "others": partidul-diaspora-unita.

**parl-2024-cd** (3 houses)

| house | psd | aur | pnl | usr | udmr | sos | others |
|---|---|---|---|---|---|---|---|
| atlasintel | -8.76 | +2.81 | -2.01 | +4.58 | +0.50 | -1.40 | +4.28 |
| curs | +8.04 | -6.68 | +6.12 | -4.16 | -0.35 | +0.98 | -3.95 |
| sociopol | +8.22 | -2.13 | +1.36 | -4.30 | -0.48 | +1.35 | -4.01 |

Merged into the common "others": drept, fd, pot, reper, sens.

**pres-2024-r1** (4 houses)

| house | marcel-ciolacu | elena-lasconi | george-simion | nicolae-ciuca | mircea-geoana | hunor-kelemen | cristian-diaconescu | others |
|---|---|---|---|---|---|---|---|---|
| atlasintel | -1.62 | +0.25 | -2.17 | +4.23 | -1.22 | -0.45 | +0.63 | +0.35 |
| curs | +3.61 | -5.92 | -1.08 | +5.12 | +1.53 | +1.95 | -0.91 | -4.30 |
| sociopol | +4.76 | -6.06 | +3.17 | +3.11 | +1.57 | -1.21 | +3.34 | -8.68 |
| verifield | -0.12 | +2.24 | +1.62 | -5.98 | +0.61 | +0.44 | -1.33 | +2.52 |

Merged into the common "others": calin-georgescu.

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

**ep-2024**

| house | psd-pnl | alianta-aur | adu | udmr | sos | reper | partidul-diaspora-unita | pusl | others |
|---|---|---|---|---|---|---|---|---|---|
| atlasintel | -19.1* [-22.6, -15.6] | +2.4* [-0.5, +5.4] | +11.7* [+8.9, +14.5] | +0.9* [-0.7, +2.4] | +4.3* [+2.7, +5.9] | +4.2* [+3.1, +5.3] | - | -3.0* [-4.4, -1.7] | -0.7* [-1.6, +0.2] |
| curs | +15.0 [+12.3, +17.7] | -7.6 [-9.9, -5.4] | -6.9 [-8.9, -4.9] | -0.6 [-1.8, +0.6] | -0.7 [-1.8, +0.5] | -3.7* [-5.2, -2.1] | - | +2.5 [+1.0, +4.0] | +1.1 [-2.5, +4.7] |
| sociopol | +3.1 [+0.7, +5.5] | +6.2 [+4.2, +8.2] | -4.6 [-6.4, -2.8] | -0.1 [-1.1, +1.0] | -3.7 [-4.7, -2.7] | -0.7* [-4.0, +2.6] | - | -0.4 [-2.4, +1.6] | +0.1 [-3.3, +3.4] |

**parl-2024-cd**

| house | psd | aur | pnl | usr | udmr | sos | pot | sens | fd | reper | drept | others |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlasintel | -8.5* [-12.6, -4.4] | +2.1* [-1.6, +5.8] | +0.1* [-3.2, +3.4] | +1.6* [-1.6, +4.8] | +1.1* [-0.9, +3.1] | -1.3* [-3.5, +0.8] | - | - | +0.1* [-1.1, +1.3] | - | - | -6.3* [-8.7, -3.9] |
| curs | +4.8 [+2.3, +7.3] | -5.9 [-8.3, -3.5] | +5.4 [+3.3, +7.5] | -3.2 [-5.1, -1.3] | -0.6 [-1.7, +0.6] | +1.4 [+0.1, +2.7] | - | - | +0.9 [+0.1, +1.8] | - | - | +1.8 [+0.6, +3.0] |
| sociopol | +2.9* [+0.4, +5.4] | -0.9* [-3.1, +1.3] | +1.8* [-1.1, +4.7] | -4.1* [-6.3, -2.0] | +0.3* [-0.9, +1.5] | +0.6* [-0.6, +1.9] | - | - | -0.8* [-1.8, +0.3] | -0.9* [-1.8, -0.1] | - | +4.6* [+2.5, +6.7] |
| verifield | +0.8* [-2.7, +4.3] | +4.0* [+0.8, +7.1] | -6.5* [-9.2, -3.7] | +5.1* [+2.2, +8.1] | -0.5* [-2.1, +1.0] | -0.7* [-2.5, +1.0] | - | - | -0.1* [-1.4, +1.1] | +1.1* [+0.1, +2.2] | - | -0.5* [-2.0, +0.9] |

**pres-2024-r1**

| house | calin-georgescu | marcel-ciolacu | elena-lasconi | george-simion | nicolae-ciuca | mircea-geoana | hunor-kelemen | cristian-diaconescu | cristian-terhes | others |
|---|---|---|---|---|---|---|---|---|---|---|
| atlasintel | +1.1 [-0.5, +2.7] | -3.1 [-4.9, -1.3] | +1.1 [-0.4, +2.7] | -2.7 [-4.4, -1.0] | -1.9 [-3.6, -0.2] | +0.4 [-0.8, +1.6] | +1.0 [-0.4, +2.4] | -1.2 [-2.6, +0.2] | - | +2.8 [-0.6, +6.2] |
| curs | - | +4.9 [+2.7, +7.1] | -3.4 [-4.8, -2.1] | -3.7 [-5.3, -2.1] | +7.4 [+5.1, +9.7] | +0.1 [-2.1, +2.3] | +0.7 [-1.0, +2.4] | -1.7 [-2.6, -0.8] | - | +1.5 [+0.7, +2.3] |
| sociopol | -4.3* [-5.4, -3.3] | +0.4 [-1.1, +2.0] | -1.7 [-2.9, -0.5] | +4.1 [+2.8, +5.5] | +2.4 [+0.4, +4.4] | -2.1 [-3.7, -0.5] | -2.0 [-2.7, -1.3] | +2.8 [+1.9, +3.7] | - | -2.9 [-3.5, -2.2] |
| verifield | +2.4 [-0.8, +5.6] | -1.9 [-3.4, -0.3] | +3.6 [+2.3, +4.9] | +2.3 [+0.9, +3.7] | -7.7 [-8.7, -6.6] | +2.0 [-0.5, +4.5] | +0.3 [-0.4, +0.9] | -0.2 [-1.4, +1.1] | - | -1.1 [-2.7, +0.6] |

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

**M-4.1 sampling z-scores.** 68 of 104 (final poll, entity) errors lie outside the 95% sampling band (|z| > 1.96), with `deff` = 1.5. Because `n` is overstated for most polls (section 1), this count is an upper bound. Errors this large are common in election polling: they show that sampling error alone does not explain the final-poll errors, not which house deviates.

**M-4.2 / M-4.3 across elections** (preliminary; entities identified by the party that nominated the candidate; presidential rounds as separate units). 8 of 51 (house, entity) combinations have the 3 elections a test needs; the others are listed as insufficient in `build/report/tests.csv`. `sign p min` is the smallest p-value the sign test can give; q is the Benjamini-Hochberg q-value over the tested combinations.

| house | entity | via | elections | mean he | +/- | sign p | sign q | sign p min | t | t p | t q | two-house |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlasintel | aur | aur, george-simion | 4 | -2.32 | 1/3 | 0.625 | 0.833 | 0.125 | -1.27 | 0.294 | 0.393 | - |
| atlasintel | usr | elena-lasconi, usr | 3 | +2.03 | 3/0 | 0.250 | 0.833 | 0.250 | +1.56 | 0.260 | 0.393 | - |
| curs | aur | aur, george-simion | 4 | -2.92 | 1/3 | 0.625 | 0.833 | 0.125 | -1.60 | 0.209 | 0.393 | - |
| curs | udmr | hunor-kelemen, udmr | 3 | +0.53 | 1/1 | 1.000 | 1.000 | 0.500 | +0.74 | 0.534 | 0.534 | ep-2024 |
| curs | usr | elena-lasconi, usr | 3 | -2.62 | 1/2 | 1.000 | 1.000 | 0.250 | -1.06 | 0.402 | 0.459 | - |
| sociopol | aur | aur, george-simion | 4 | +2.28 | 3/1 | 0.625 | 0.833 | 0.125 | +1.44 | 0.246 | 0.393 | - |
| sociopol | udmr | hunor-kelemen, udmr | 3 | -0.57 | 0/2 | 0.500 | 0.833 | 0.500 | -1.60 | 0.250 | 0.393 | ep-2024 |
| sociopol | usr | elena-lasconi, usr | 3 | -3.96 | 0/3 | 0.250 | 0.833 | 0.250 | -2.98 | 0.096 | 0.393 | - |

A p-value or q-value above 0.05 means the house effects are consistent with sampling noise or that so few elections give the tests too little power; it is not evidence of no lean.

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
| tau-5 | 0.00 | - | 0.00 | - | 0.000 | - | 0.74 | pres-2024-r1/atlasintel/nicolae-ciuca | 0.00 | - | - |
| tau-10 | 0.00 | - | 0.00 | - | 0.000 | - | 0.86 | pres-2024-r1/atlasintel/nicolae-ciuca | 0.00 | - | - |
| threshold-0.5 | 0.44 | pres-2024-r1/atlasintel | 0.92 | pres-2025-r1/atlasintel | 0.197 | pres-2024-r1/curs | 0.00 | - | 0.00 | - | - |
| threshold-2 | 0.80 | ep-2024/curs | 0.71 | ep-2024/sociopol | 0.320 | ep-2024/curs | 0.00 | - | 0.00 | - | - |
| lt-0 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| lt-1 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |
| share-base-all-first | 0.02 | pres-2025-r1/atlasintel | 0.02 | pres-2025-r1/atlasintel | 0.003 | pres-2025-r1/atlasintel | 0.08 | parl-2024-cd/atlasintel/udmr | 0.08 | parl-2024-cd/atlasintel/udmr | - |
| zero-floor-0.005 | 0.00 | - | 0.00 | - | 0.084 | ep-2024/sociopol | 0.00 | - | 0.00 | - | - |
| weighting-equal | 0.00 | - | 0.00 | - | 0.000 | - | 4.92 | parl-2024-cd/sociopol/psd | 0.00 | - | - |
| bandwidth-7 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 10.55 | pres-2024-r1/verifield/calin-georgescu | - |
| bandwidth-21 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 1.16 | ep-2024/atlasintel/pusl | - |
| max-gap-14 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 2.81 | parl-2024-cd/curs/aur | - |
| max-gap-42 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.62 | pres-2025-r1/sociopol/victor-ponta | - |
| regime-5 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 1.42 | pres-2024-r1/sociopol/mircea-geoana | - |
| regime-20 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.82 | pres-2024-r1/verifield/mircea-geoana | - |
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
| campaign-days-60 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 11.11 | ep-2024/sociopol/psd-pnl | - |
| campaign-days-180 | 0.00 | - | 0.00 | - | 0.000 | - | 0.00 | - | 0.00 | - | - |

### 7.4 Rankings across the grid

**By relative accuracy RA (M-2.6)**

| election | baseline order (closest first) | stable | variations that change the order |
|---|---|---|---|
| ep-2024 | sociopol < curs | **unstable** | threshold-2: curs < sociopol |
| parl-2024-cd | atlasintel < sociopol < curs | stable | - |
| pres-2024-r1 | verifield < atlasintel < curs < sociopol | stable | - |
| pres-2025-r1 | sociopol < atlasintel < curs | stable | - |
| pres-2025-r2 | atlasintel < curs < sociopol < verifield | stable | - |
| all | atlasintel < verifield < sociopol < curs | **unstable** | window-21: atlasintel < verifield < curs < sociopol \| threshold-2: atlasintel < verifield < curs < sociopol \| early-finals-excluded: atlasintel < verifield < curs < sociopol |

**By MAE on the poll's own comparison set (M-2.2)**

| election | baseline order (closest first) | stable | variations that change the order |
|---|---|---|---|
| ep-2024 | sociopol < curs | **unstable** | threshold-2: curs < sociopol |
| parl-2024-cd | atlasintel < sociopol < curs | stable | - |
| pres-2024-r1 | verifield < atlasintel < curs < sociopol | stable | - |
| pres-2025-r1 | sociopol < atlasintel < curs | **unstable** | threshold-0.5: atlasintel < sociopol < curs |
| pres-2025-r2 | atlasintel < curs < sociopol < verifield | stable | - |
| all | atlasintel < sociopol < curs < verifield | **unstable** | threshold-2: atlasintel < curs < sociopol < verifield |

**By log-odds accuracy B (M-2.4)**

| election | baseline order (closest first) | stable | variations that change the order |
|---|---|---|---|
| ep-2024 | sociopol < curs | **unstable** | threshold-2: curs < sociopol |
| parl-2024-cd | sociopol < atlasintel < curs | stable | - |
| pres-2024-r1 | verifield < atlasintel < curs < sociopol | **unstable** | threshold-0.5: verifield < atlasintel < sociopol < curs |
| pres-2025-r1 | atlasintel < sociopol < curs | stable | - |
| pres-2025-r2 | atlasintel < curs < sociopol < verifield | stable | - |
| all | atlasintel < verifield < sociopol < curs | **unstable** | threshold-2: atlasintel < verifield < curs < sociopol |

**Order by variation** (closest first; `(2)`: only two houses, so the house effects are mirror images). Variations that cannot change M-2 (M-3 and M-4 only) are omitted.

*relative accuracy RA (M-2.6)*

| variation | ep-2024 | parl-2024-cd | pres-2024-r1 | pres-2025-r1 | pres-2025-r2 | all |
|---|---|---|---|---|---|---|
| baseline | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| window-21 | sociopol < curs (2) | atlasintel < sociopol (2) | verifield < atlasintel < curs < sociopol | sociopol < atlasintel (2) | atlasintel < curs < sociopol < verifield | atlasintel < verifield < curs < sociopol |
| window-35 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| tau-5 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| tau-10 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| threshold-0.5 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| threshold-2 | curs < sociopol (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < curs < sociopol |
| lt-0 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| lt-1 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| share-base-all-first | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| weighting-equal | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| result-domestic | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < verifield < sociopol < curs |
| early-finals-excluded | sociopol < curs (2) | atlasintel < sociopol (2) | verifield < atlasintel < curs < sociopol | sociopol < atlasintel (2) | atlasintel < curs < sociopol < verifield | atlasintel < verifield < curs < sociopol |

*MAE on the poll's own comparison set (M-2.2)*

| variation | ep-2024 | parl-2024-cd | pres-2024-r1 | pres-2025-r1 | pres-2025-r2 | all |
|---|---|---|---|---|---|---|
| baseline | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| window-21 | sociopol < curs (2) | atlasintel < sociopol (2) | verifield < atlasintel < curs < sociopol | sociopol < atlasintel (2) | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| window-35 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| tau-5 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| tau-10 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| threshold-0.5 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | atlasintel < sociopol < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| threshold-2 | curs < sociopol (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield |
| lt-0 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| lt-1 | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| share-base-all-first | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| weighting-equal | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| result-domestic | sociopol < curs (2) | atlasintel < sociopol < curs | verifield < atlasintel < curs < sociopol | sociopol < atlasintel < curs | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |
| early-finals-excluded | sociopol < curs (2) | atlasintel < sociopol (2) | verifield < atlasintel < curs < sociopol | sociopol < atlasintel (2) | atlasintel < curs < sociopol < verifield | atlasintel < sociopol < curs < verifield |

### 7.5 Final polls fielded 24-26 days before the vote

Final polls fielded more than 21 days before the vote: curs in `parl-2024-cd` (26 days), curs in `pres-2025-r1` (24 days). Such a poll carries the movement of opinion after its fieldwork in its own error (T-022 Follow-ups). Three treatments:

1. **As-is** (baseline): compared like any final poll; in the other houses' reference its recency weight is small.
2. **Excluded** (`early-finals-excluded`): the house drops out of M-2.5/M-2.6 in that election (the same final polls as a 21-day window).
3. **Same period** (`time-matched`): each final poll is compared with the other houses' campaign market at its own fieldwork date (the M-3.2 deviation of that poll) instead of with the result. This measures a house effect, not accuracy, so it gives no ranking.

| election | metric | as-is order | excluded: order | depends on the treatment |
|---|---|---|---|---|
| ep-2024 | ra | sociopol < curs | sociopol < curs | no |
| ep-2024 | mae | sociopol < curs | sociopol < curs | no |
| ep-2024 | b | sociopol < curs | sociopol < curs | no |
| parl-2024-cd | ra | atlasintel < sociopol < curs | atlasintel < sociopol | no |
| parl-2024-cd | mae | atlasintel < sociopol < curs | atlasintel < sociopol | no |
| parl-2024-cd | b | sociopol < atlasintel < curs | sociopol < atlasintel | no |
| pres-2024-r1 | ra | verifield < atlasintel < curs < sociopol | verifield < atlasintel < curs < sociopol | no |
| pres-2024-r1 | mae | verifield < atlasintel < curs < sociopol | verifield < atlasintel < curs < sociopol | no |
| pres-2024-r1 | b | verifield < atlasintel < curs < sociopol | verifield < atlasintel < curs < sociopol | no |
| pres-2025-r1 | ra | sociopol < atlasintel < curs | sociopol < atlasintel | no |
| pres-2025-r1 | mae | sociopol < atlasintel < curs | sociopol < atlasintel | no |
| pres-2025-r1 | b | atlasintel < sociopol < curs | atlasintel < sociopol | no |
| pres-2025-r2 | ra | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield | no |
| pres-2025-r2 | mae | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield | no |
| pres-2025-r2 | b | atlasintel < curs < sociopol < verifield | atlasintel < curs < sociopol < verifield | no |
| all | ra | atlasintel < verifield < sociopol < curs | atlasintel < verifield < curs < sociopol | yes |
| all | mae | atlasintel < sociopol < curs < verifield | atlasintel < sociopol < curs < verifield | no |
| all | b | atlasintel < verifield < sociopol < curs | atlasintel < verifield < sociopol < curs | no |

`no` means that the order of the houses that remain is the same; the excluded house has no rank in that election, so its place there rests on its early poll alone.

Final polls against the result (`he`, M-2.5) and against the other houses at the same dates (`same period`, M-3.2 deviation of the final poll), in pp; named entities only:

| election | house | days before | entity | he | same period |
|---|---|---|---|---|---|
| ep-2024 | curs | 10 | adu | -1.00 | -6.54 |
| ep-2024 | curs | 10 | alianta-aur | -8.00 | -6.41 |
| ep-2024 | curs | 10 | psd-pnl | +8.00 | +15.71 |
| ep-2024 | curs | 10 | pusl | +3.00 | +4.23 |
| ep-2024 | curs | 10 | reper | -2.00 | -3.67 |
| ep-2024 | curs | 10 | sos | +3.00 | +0.38 |
| ep-2024 | curs | 10 | udmr | +0.00 | -0.46 |
| ep-2024 | sociopol | 18 | adu | +1.00 | -4.79 |
| ep-2024 | sociopol | 18 | alianta-aur | +8.00 | +4.51 |
| ep-2024 | sociopol | 18 | psd-pnl | -8.00 | +2.39 |
| ep-2024 | sociopol | 18 | pusl | -3.00 | -2.09 |
| ep-2024 | sociopol | 18 | reper | +2.00 | +1.28 |
| ep-2024 | sociopol | 18 | sos | -3.00 | -4.66 |
| ep-2024 | sociopol | 18 | udmr | +0.00 | -0.05 |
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
| pres-2024-r1 | atlasintel | 2 | cristian-diaconescu | +0.63 | +0.15 |
| pres-2024-r1 | atlasintel | 2 | elena-lasconi | +0.25 | +2.66 |
| pres-2024-r1 | atlasintel | 2 | george-simion | -2.17 | -0.93 |
| pres-2024-r1 | atlasintel | 2 | hunor-kelemen | -0.45 | -0.48 |
| pres-2024-r1 | atlasintel | 2 | marcel-ciolacu | -1.62 | -3.78 |
| pres-2024-r1 | atlasintel | 2 | mircea-geoana | -1.22 | +0.57 |
| pres-2024-r1 | atlasintel | 2 | nicolae-ciuca | +4.23 | -0.01 |
| pres-2024-r1 | curs | 19 | cristian-diaconescu | -0.91 | -1.43 |
| pres-2024-r1 | curs | 19 | elena-lasconi | -5.92 | -2.77 |
| pres-2024-r1 | curs | 19 | george-simion | -1.08 | -1.64 |
| pres-2024-r1 | curs | 19 | hunor-kelemen | +1.95 | +1.67 |
| pres-2024-r1 | curs | 19 | marcel-ciolacu | +3.61 | +2.10 |
| pres-2024-r1 | curs | 19 | mircea-geoana | +1.53 | -0.80 |
| pres-2024-r1 | curs | 19 | nicolae-ciuca | +5.12 | +5.15 |
| pres-2024-r1 | sociopol | 16 | cristian-diaconescu | +3.34 | +3.90 |
| pres-2024-r1 | sociopol | 16 | elena-lasconi | -6.06 | -2.87 |
| pres-2024-r1 | sociopol | 16 | george-simion | +3.17 | +3.67 |
| pres-2024-r1 | sociopol | 16 | hunor-kelemen | -1.21 | -2.01 |
| pres-2024-r1 | sociopol | 16 | marcel-ciolacu | +4.76 | +3.00 |
| pres-2024-r1 | sociopol | 16 | mircea-geoana | +1.57 | -1.03 |
| pres-2024-r1 | sociopol | 16 | nicolae-ciuca | +3.11 | +2.94 |
| pres-2024-r1 | verifield | 3 | cristian-diaconescu | -1.33 | -1.10 |
| pres-2024-r1 | verifield | 3 | elena-lasconi | +2.24 | +5.25 |
| pres-2024-r1 | verifield | 3 | george-simion | +1.62 | +0.91 |
| pres-2024-r1 | verifield | 3 | hunor-kelemen | +0.44 | -0.19 |
| pres-2024-r1 | verifield | 3 | marcel-ciolacu | -0.12 | -2.56 |
| pres-2024-r1 | verifield | 3 | mircea-geoana | +0.61 | -0.53 |
| pres-2024-r1 | verifield | 3 | nicolae-ciuca | -5.98 | -7.06 |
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

**Final-poll house effects `he` (M-2.5)**: 2 of 83 (election, house, entity) signs are unstable.

| election | house | entity | baseline | min | max | opposite sign in |
|---|---|---|---|---|---|---|
| parl-2024-cd | sociopol | aur | -2.13 | -2.40 | +1.30 | weighting-equal (+1.30) |
| parl-2024-cd | sociopol | pnl | +1.36 | -1.70 | +1.60 | weighting-equal (-1.70) |

**Campaign house effects `che` (M-3.2)**: 12 of 110 (election, house, entity) signs are unstable.

| election | house | entity | baseline | min | max | opposite sign in |
|---|---|---|---|---|---|---|
| ep-2024 | curs | sos | -0.66 | -0.72 | +3.00 | campaign-days-60 (+3.00) |
| ep-2024 | sociopol | adu | -4.61 | -5.07 | +1.00 | campaign-days-60 (+1.00) |
| ep-2024 | sociopol | psd-pnl | +3.11 | -8.00 | +3.96 | campaign-days-60 (-8.00) |
| ep-2024 | sociopol | reper | -0.72 | -1.03 | +2.00 | campaign-days-60 (+2.00) |
| parl-2024-cd | verifield | udmr | -0.55 | -0.84 | +0.59 | campaign-days-60 (+0.59) |
| pres-2024-r1 | curs | mircea-geoana | +0.07 | -1.09 | +1.04 | bandwidth-7 (-0.60); regime-5 (-1.09) |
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
| atlasintel | aur | tested | -2.32 | 0.294 | 0.393 | **unstable** | attribution-party: 2 election(s) \| attribution-entity: 1 election(s) | window-21: parl-2024-cd, pres-2025-r1 \| early-finals-excluded: parl-2024-cd, pres-2025-r1 |
| atlasintel | george-simion | - | - | - | - | **unstable** | attribution-entity: tested | - |
| atlasintel | usr | tested | +2.03 | 0.260 | 0.393 | **unstable** | attribution-entity: 1 election(s) | window-21: parl-2024-cd, pres-2025-r1 \| early-finals-excluded: parl-2024-cd, pres-2025-r1 |
| curs | aur | tested | -2.92 | 0.209 | 0.393 | **unstable** | window-21: 2 election(s) \| early-finals-excluded: 2 election(s) \| attribution-party: 2 election(s) \| attribution-entity: 1 election(s) | - |
| curs | george-simion | - | - | - | - | **unstable** | attribution-entity: tested | - |
| curs | udmr | tested | +0.53 | 0.534 | 0.534 | **unstable** | window-21: 2 election(s) \| early-finals-excluded: 2 election(s) \| attribution-entity: 2 election(s) | baseline: ep-2024 \| window-35: ep-2024 \| tau-5: ep-2024 \| tau-10: ep-2024 \| threshold-0.5: ep-2024 \| threshold-2: ep-2024 \| lt-0: ep-2024 \| lt-1: ep-2024 \| share-base-all-first: ep-2024 \| zero-floor-0.005: ep-2024 \| weighting-equal: ep-2024 \| bandwidth-7: ep-2024 \| bandwidth-21: ep-2024 \| max-gap-14: ep-2024 \| max-gap-42: ep-2024 \| regime-5: ep-2024 \| regime-20: ep-2024 \| regime-off: ep-2024 \| others-out-m3: ep-2024 \| result-domestic: ep-2024 \| campaign-domestic-only: ep-2024 \| rounds-combined: ep-2024 \| attribution-party: ep-2024 \| deff-1: ep-2024 \| deff-2: ep-2024 \| herding-min-polls-3: ep-2024 \| herding-min-polls-8: ep-2024 \| campaign-days-60: ep-2024 \| campaign-days-180: ep-2024 |
| curs | usr | tested | -2.62 | 0.402 | 0.459 | **unstable** | window-21: 1 election(s) \| early-finals-excluded: 1 election(s) \| attribution-entity: 1 election(s) | - |
| sociopol | aur | tested | +2.28 | 0.246 | 0.393 | **unstable** | attribution-party: 2 election(s) \| attribution-entity: 1 election(s) | window-21: parl-2024-cd, pres-2025-r1 \| early-finals-excluded: parl-2024-cd, pres-2025-r1 |
| sociopol | george-simion | - | - | - | - | **unstable** | attribution-entity: tested | - |
| sociopol | udmr | tested | -0.57 | 0.250 | 0.393 | **unstable** | attribution-entity: 2 election(s) | baseline: ep-2024 \| window-21: ep-2024, parl-2024-cd \| window-35: ep-2024 \| tau-5: ep-2024 \| tau-10: ep-2024 \| threshold-0.5: ep-2024 \| threshold-2: ep-2024 \| lt-0: ep-2024 \| lt-1: ep-2024 \| share-base-all-first: ep-2024 \| zero-floor-0.005: ep-2024 \| weighting-equal: ep-2024 \| bandwidth-7: ep-2024 \| bandwidth-21: ep-2024 \| max-gap-14: ep-2024 \| max-gap-42: ep-2024 \| regime-5: ep-2024 \| regime-20: ep-2024 \| regime-off: ep-2024 \| others-out-m3: ep-2024 \| result-domestic: ep-2024 \| campaign-domestic-only: ep-2024 \| early-finals-excluded: ep-2024, parl-2024-cd \| rounds-combined: ep-2024 \| attribution-party: ep-2024 \| deff-1: ep-2024 \| deff-2: ep-2024 \| herding-min-polls-3: ep-2024 \| herding-min-polls-8: ep-2024 \| campaign-days-60: ep-2024 \| campaign-days-180: ep-2024 |
| sociopol | usr | tested | -3.96 | 0.096 | 0.393 | **unstable** | attribution-entity: 1 election(s) | window-21: parl-2024-cd, pres-2025-r1 \| early-finals-excluded: parl-2024-cd, pres-2025-r1 |

### 7.8 Herding ratios across the grid

Herding ratios (M-3.4) recomputed for every variation. Rule: see section 7.2. At the baseline 17 of 116 units are evaluated and 2 flagged. `evaluated +` / `evaluated -`: units evaluated only in the variation / only in the baseline; `flag +` / `flag -`: units flagged only there; `max change` is the largest change of the ratio of a unit evaluated in both, in the unit named in `at`.

| variation | evaluated | flagged | lowest ratio | evaluated + | evaluated - | flag + | flag - | max change | at |
|---|---|---|---|---|---|---|---|---|---|
| share-base-all-first | 17 | 2 | 0.18 | - | - | - | - | 0.010 | pres-2025-r1/sociopol/george-simion |
| bandwidth-7 | 17 | 2 | 0.12 | - | - | - | - | 0.321 | pres-2024-r1/sociopol/hunor-kelemen |
| bandwidth-21 | 17 | 2 | 0.21 | - | - | - | - | 0.475 | pres-2024-r1/sociopol/mircea-geoana |
| max-gap-14 | 17 | 3 | 0.18 | - | - | pres-2025-r1/sociopol/victor-ponta | - | 0.981 | pres-2024-r1/sociopol/hunor-kelemen |
| max-gap-42 | 17 | 2 | 0.18 | - | - | - | - | 0.091 | pres-2025-r1/sociopol/george-simion |
| regime-5 | 12 | 3 | 0.26 | - | 5 units | pres-2024-r1/sociopol/cristian-diaconescu, pres-2024-r1/sociopol/mircea-geoana | pres-2024-r1/sociopol/marcel-ciolacu | 1.177 | pres-2024-r1/sociopol/mircea-geoana |
| regime-20 | 23 | 3 | 0.16 | 6 units | - | pres-2024-r1/verifield/marcel-ciolacu | - | 0.549 | pres-2024-r1/sociopol/mircea-geoana |
| regime-off | 28 | 7 | 0.10 | 11 units | - | 5 units | - | 2.978 | pres-2025-r1/sociopol/victor-ponta |
| campaign-domestic-only | 17 | 2 | 0.17 | - | - | - | - | 0.085 | pres-2024-r1/sociopol/mircea-geoana |
| deff-1 | 17 | 2 | 0.22 | - | - | - | - | 1.710 | pres-2025-r1/sociopol/elena-lasconi |
| deff-2 | 17 | 2 | 0.15 | - | - | - | - | 0.906 | pres-2025-r1/sociopol/elena-lasconi |
| herding-min-polls-3 | 59 | 13 | 0.11 | 42 units | - | 11 units | - | 0.000 | - |
| herding-min-polls-8 | 5 | 0 | 0.68 | - | 12 units | - | pres-2024-r1/sociopol/george-simion, pres-2024-r1/sociopol/marcel-ciolacu | 0.000 | - |
| campaign-days-60 | 5 | 1 | 0.08 | - | 12 units | pres-2025-r1/sociopol/victor-ponta | pres-2024-r1/sociopol/george-simion, pres-2024-r1/sociopol/marcel-ciolacu | 1.109 | pres-2025-r1/sociopol/george-simion |
| campaign-days-180 | 17 | 2 | 0.18 | - | - | - | - | 0.000 | - |

The other 16 variations (window-21, window-35, tau-5, tau-10, threshold-0.5, threshold-2, lt-0, lt-1, zero-floor-0.005, weighting-equal, others-out-m3, result-domestic, early-finals-excluded, rounds-combined, attribution-party, attribution-entity) leave every herding ratio, every evaluation and every flag as in the baseline.

Variations that flip a flag: max-gap-14 (pres-2025-r1/sociopol/victor-ponta added, - removed); regime-5 (pres-2024-r1/sociopol/cristian-diaconescu, pres-2024-r1/sociopol/mircea-geoana added, pres-2024-r1/sociopol/marcel-ciolacu removed); regime-20 (pres-2024-r1/verifield/marcel-ciolacu added, - removed); regime-off (5 units added, - removed); herding-min-polls-3 (11 units added, - removed); herding-min-polls-8 (- added, pres-2024-r1/sociopol/george-simion, pres-2024-r1/sociopol/marcel-ciolacu removed); campaign-days-60 (pres-2025-r1/sociopol/victor-ponta added, pres-2024-r1/sociopol/george-simion, pres-2024-r1/sociopol/marcel-ciolacu removed).

## 8. Sensitivity of the campaign verdicts

The M-3.5 verdicts (`sondaje campaign-accuracy`, ADR-0016) at the T-034 defaults and with one parameter changed at a time (T-036). A verdict describes where a house's polls fell relative to the official result (a systematic deviation or a statistical lean), never a motive. `flip`: a verdict in both runs, different; `lost`: a verdict in the baseline, `insufficient_data` in the variation; `new`: `insufficient_data` in the baseline, a verdict in the variation (not a flip). A baseline verdict is *stable* when no variation flips or loses it. The grid was fixed before it was run (T-036 Log). Tables: `uv run sondaje campaign-sensitivity` writes them to `build/campaign_sensitivity/`.

- 60 (house, party) verdicts in the baseline (constant_above 32, constant_below 17, close 3, unclear 8); 29 are the same in all 13 variations.
- curs/adu (ep-2024): constant_above in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- curs/alianta-aur (ep-2024): unclear in the baseline; close with `ref-n-500`; no verdict (insufficient_data) with `min-polls-4`.
- curs/psd-pnl (ep-2024): constant_above in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- curs/pusl (ep-2024): constant_above in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- curs/sos (ep-2024): close in the baseline; unclear with `half-life-14`, unclear with `ref-n-2000`; no verdict (insufficient_data) with `min-polls-4`.
- curs/udmr (ep-2024): constant_below in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- sociopol/adu (ep-2024): constant_above in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- sociopol/alianta-aur (ep-2024): constant_above in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- sociopol/psd-pnl (ep-2024): unclear in the baseline; constant_below with `half-life-56`, constant_below with `equal-weights`; no verdict (insufficient_data) with `min-polls-4`.
- sociopol/pusl (ep-2024): unclear in the baseline; constant_above with `half-life-14`; no verdict (insufficient_data) with `min-polls-4`.
- sociopol/reper (ep-2024): unclear in the baseline; close with `half-life-14`; no verdict (insufficient_data) with `min-polls-4`.
- sociopol/sos (ep-2024): constant_below in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- sociopol/udmr (ep-2024): constant_below in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- curs/aur (parl-2024-cd): unclear in the baseline; constant_below with `half-life-14`, constant_below with `half-life-56`, constant_below with `equal-weights`, close with `ref-n-500`, constant_below with `consistency-2/3`.
- curs/fd (parl-2024-cd): constant_above in the baseline; close with `band-min-2`.
- curs/usr (parl-2024-cd): constant_above in the baseline; unclear with `half-life-56`, unclear with `equal-weights`, unclear with `consistency-1`.
- atlasintel/calin-georgescu (pres-2024-r1): constant_below in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- atlasintel/cristian-diaconescu (pres-2024-r1): constant_above in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- atlasintel/elena-lasconi (pres-2024-r1): constant_below in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- atlasintel/george-simion (pres-2024-r1): constant_above in the baseline; close with `ref-n-500`; no verdict (insufficient_data) with `min-polls-4`.
- atlasintel/hunor-kelemen (pres-2024-r1): unclear in the baseline; close with `band-min-2`; no verdict (insufficient_data) with `min-polls-4`.
- atlasintel/marcel-ciolacu (pres-2024-r1): constant_above in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- atlasintel/mircea-geoana (pres-2024-r1): unclear in the baseline; constant_above with `half-life-14`, constant_above with `equal-weights`, constant_above with `result-domestic`; no verdict (insufficient_data) with `min-polls-4`.
- atlasintel/nicolae-ciuca (pres-2024-r1): constant_above in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- curs/george-simion (pres-2024-r1): constant_above in the baseline; unclear with `half-life-56`, unclear with `equal-weights`, unclear with `consistency-1`.
- curs/hunor-kelemen (pres-2024-r1): unclear in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- verifield/calin-georgescu (pres-2024-r1): constant_below in the baseline; no verdict (insufficient_data) with `min-polls-4`.
- verifield/elena-lasconi (pres-2024-r1): close in the baseline; unclear with `ref-n-2000`.
- verifield/hunor-kelemen (pres-2024-r1): constant_below in the baseline; close with `band-min-2`, close with `ref-n-500`.
- verifield/nicolae-ciuca (pres-2024-r1): constant_below in the baseline; close with `ref-n-500`.
- atlasintel/crin-antonescu (pres-2025-r1): constant_above in the baseline; unclear with `equal-weights`, unclear with `consistency-1`.
- New verdicts for units that are insufficient_data in the baseline (not flips): `min-polls-2` 13, `regimes-all` 3.
- Common miss: 16 of 20 baseline categories are the same in all 13 variations; aur (parl-2024-cd) mixed → ref-n-500: close; pnl (parl-2024-cd) mixed → ref-n-500: close; sos (parl-2024-cd) all_below → band-min-2: close | ref-n-500: close; crin-antonescu (pres-2025-r1) close → ref-n-2000: mixed.

### Verdict counts by variation

| variation | parameter | value | with a verdict | constant_above | constant_below | close | unclear | insufficient_data | flip | lost | new | common miss changed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | defaults | T-034 defaults | 60 | 32 | 17 | 3 | 8 | 72 | 0 | 0 | 0 | 0 |
| half-life-14 | half_life_days | 14 days | 60 | 34 | 18 | 3 | 5 | 72 | 5 | 0 | 0 | 0 |
| half-life-56 | half_life_days | 56 days | 60 | 30 | 19 | 3 | 8 | 72 | 4 | 0 | 0 | 0 |
| equal-weights | half_life_days | equal weights (infinite half-life) | 60 | 30 | 19 | 3 | 8 | 72 | 6 | 0 | 0 | 0 |
| band-min-0.5 | close_band_min_pp | 0.5 pp | 60 | 32 | 17 | 3 | 8 | 72 | 0 | 0 | 0 | 0 |
| band-min-2 | close_band_min_pp | 2 pp | 60 | 31 | 16 | 6 | 7 | 72 | 3 | 0 | 0 | 1 |
| ref-n-500 | close_ref_n | 500 | 60 | 31 | 15 | 8 | 6 | 72 | 5 | 0 | 0 | 3 |
| ref-n-2000 | close_ref_n | 2000 | 60 | 32 | 17 | 1 | 10 | 72 | 2 | 0 | 0 | 1 |
| consistency-2/3 | consistency_min | 2/3 | 60 | 32 | 18 | 3 | 7 | 72 | 1 | 0 | 0 | 0 |
| consistency-1 | consistency_min | 1 (every poll) | 60 | 29 | 17 | 3 | 11 | 72 | 3 | 0 | 0 | 0 |
| min-polls-2 | accuracy_min_polls | 2 | 73 | 36 | 21 | 3 | 13 | 59 | 0 | 0 | 13 | 0 |
| min-polls-4 | accuracy_min_polls | 4 | 37 | 23 | 11 | 2 | 1 | 95 | 0 | 23 | 0 | 0 |
| regimes-all | accuracy_regimes | all (other ballots too) | 63 | 34 | 17 | 3 | 9 | 69 | 0 | 0 | 3 | 0 |
| result-domestic | result_scope (M-1.4) | every poll vs. the domestic result | 60 | 33 | 17 | 3 | 7 | 68 | 1 | 0 | 0 | 0 |

### Baseline verdicts across the grid

| election | house | party | baseline | stable | changes (variation: verdict) |
|---|---|---|---|---|---|
| ep-2024 | curs | adu | constant_above | **depends** | min-polls-4: insufficient_data |
| ep-2024 | curs | alianta-aur | unclear | **depends** | ref-n-500: close \| min-polls-4: insufficient_data |
| ep-2024 | curs | psd-pnl | constant_above | **depends** | min-polls-4: insufficient_data |
| ep-2024 | curs | pusl | constant_above | **depends** | min-polls-4: insufficient_data |
| ep-2024 | curs | sos | close | **depends** | half-life-14: unclear \| ref-n-2000: unclear \| min-polls-4: insufficient_data |
| ep-2024 | curs | udmr | constant_below | **depends** | min-polls-4: insufficient_data |
| ep-2024 | sociopol | adu | constant_above | **depends** | min-polls-4: insufficient_data |
| ep-2024 | sociopol | alianta-aur | constant_above | **depends** | min-polls-4: insufficient_data |
| ep-2024 | sociopol | psd-pnl | unclear | **depends** | half-life-56: constant_below \| equal-weights: constant_below \| min-polls-4: insufficient_data |
| ep-2024 | sociopol | pusl | unclear | **depends** | half-life-14: constant_above \| min-polls-4: insufficient_data |
| ep-2024 | sociopol | reper | unclear | **depends** | half-life-14: close \| min-polls-4: insufficient_data |
| ep-2024 | sociopol | sos | constant_below | **depends** | min-polls-4: insufficient_data |
| ep-2024 | sociopol | udmr | constant_below | **depends** | min-polls-4: insufficient_data |
| parl-2024-cd | curs | aur | unclear | **depends** | half-life-14: constant_below \| half-life-56: constant_below \| equal-weights: constant_below \| ref-n-500: close \| consistency-2/3: constant_below |
| parl-2024-cd | curs | fd | constant_above | **depends** | band-min-2: close |
| parl-2024-cd | curs | pnl | constant_above | stable | - |
| parl-2024-cd | curs | psd | constant_above | stable | - |
| parl-2024-cd | curs | sos | close | stable | - |
| parl-2024-cd | curs | udmr | constant_below | stable | - |
| parl-2024-cd | curs | usr | constant_above | **depends** | half-life-56: unclear \| equal-weights: unclear \| consistency-1: unclear |
| pres-2024-r1 | atlasintel | calin-georgescu | constant_below | **depends** | min-polls-4: insufficient_data |
| pres-2024-r1 | atlasintel | cristian-diaconescu | constant_above | **depends** | min-polls-4: insufficient_data |
| pres-2024-r1 | atlasintel | elena-lasconi | constant_below | **depends** | min-polls-4: insufficient_data |
| pres-2024-r1 | atlasintel | george-simion | constant_above | **depends** | ref-n-500: close \| min-polls-4: insufficient_data |
| pres-2024-r1 | atlasintel | hunor-kelemen | unclear | **depends** | band-min-2: close \| min-polls-4: insufficient_data |
| pres-2024-r1 | atlasintel | marcel-ciolacu | constant_above | **depends** | min-polls-4: insufficient_data |
| pres-2024-r1 | atlasintel | mircea-geoana | unclear | **depends** | half-life-14: constant_above \| equal-weights: constant_above \| min-polls-4: insufficient_data \| result-domestic: constant_above |
| pres-2024-r1 | atlasintel | nicolae-ciuca | constant_above | **depends** | min-polls-4: insufficient_data |
| pres-2024-r1 | curs | cristian-diaconescu | constant_above | stable | - |
| pres-2024-r1 | curs | elena-lasconi | constant_below | stable | - |
| pres-2024-r1 | curs | george-simion | constant_above | **depends** | half-life-56: unclear \| equal-weights: unclear \| consistency-1: unclear |
| pres-2024-r1 | curs | hunor-kelemen | unclear | **depends** | min-polls-4: insufficient_data |
| pres-2024-r1 | curs | marcel-ciolacu | constant_above | stable | - |
| pres-2024-r1 | curs | mircea-geoana | constant_above | stable | - |
| pres-2024-r1 | curs | nicolae-ciuca | constant_above | stable | - |
| pres-2024-r1 | sociopol | cristian-diaconescu | constant_above | stable | - |
| pres-2024-r1 | sociopol | elena-lasconi | constant_below | stable | - |
| pres-2024-r1 | sociopol | george-simion | constant_above | stable | - |
| pres-2024-r1 | sociopol | hunor-kelemen | constant_below | stable | - |
| pres-2024-r1 | sociopol | marcel-ciolacu | constant_above | stable | - |
| pres-2024-r1 | sociopol | mircea-geoana | constant_above | stable | - |
| pres-2024-r1 | sociopol | nicolae-ciuca | constant_above | stable | - |
| pres-2024-r1 | verifield | calin-georgescu | constant_below | **depends** | min-polls-4: insufficient_data |
| pres-2024-r1 | verifield | cristian-diaconescu | constant_above | stable | - |
| pres-2024-r1 | verifield | elena-lasconi | close | **depends** | ref-n-2000: unclear |
| pres-2024-r1 | verifield | george-simion | constant_above | stable | - |
| pres-2024-r1 | verifield | hunor-kelemen | constant_below | **depends** | band-min-2: close \| ref-n-500: close |
| pres-2024-r1 | verifield | marcel-ciolacu | constant_above | stable | - |
| pres-2024-r1 | verifield | mircea-geoana | constant_above | stable | - |
| pres-2024-r1 | verifield | nicolae-ciuca | constant_below | **depends** | ref-n-500: close |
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
| half-life-14 | flip | close → unclear | 1 | curs/sos (ep-2024) |
| half-life-14 | flip | unclear → close | 1 | sociopol/reper (ep-2024) |
| half-life-14 | flip | unclear → constant_above | 2 | sociopol/pusl (ep-2024); atlasintel/mircea-geoana (pres-2024-r1) |
| half-life-14 | flip | unclear → constant_below | 1 | curs/aur (parl-2024-cd) |
| half-life-56 | flip | constant_above → unclear | 2 | curs/usr (parl-2024-cd); curs/george-simion (pres-2024-r1) |
| half-life-56 | flip | unclear → constant_below | 2 | sociopol/psd-pnl (ep-2024); curs/aur (parl-2024-cd) |
| equal-weights | flip | constant_above → unclear | 3 | curs/usr (parl-2024-cd); curs/george-simion (pres-2024-r1); atlasintel/crin-antonescu (pres-2025-r1) |
| equal-weights | flip | unclear → constant_above | 1 | atlasintel/mircea-geoana (pres-2024-r1) |
| equal-weights | flip | unclear → constant_below | 2 | sociopol/psd-pnl (ep-2024); curs/aur (parl-2024-cd) |
| band-min-2 | flip | constant_above → close | 1 | curs/fd (parl-2024-cd) |
| band-min-2 | flip | constant_below → close | 1 | verifield/hunor-kelemen (pres-2024-r1) |
| band-min-2 | flip | unclear → close | 1 | atlasintel/hunor-kelemen (pres-2024-r1) |
| ref-n-500 | flip | constant_above → close | 1 | atlasintel/george-simion (pres-2024-r1) |
| ref-n-500 | flip | constant_below → close | 2 | verifield/hunor-kelemen (pres-2024-r1); verifield/nicolae-ciuca (pres-2024-r1) |
| ref-n-500 | flip | unclear → close | 2 | curs/alianta-aur (ep-2024); curs/aur (parl-2024-cd) |
| ref-n-2000 | flip | close → unclear | 2 | curs/sos (ep-2024); verifield/elena-lasconi (pres-2024-r1) |
| consistency-2/3 | flip | unclear → constant_below | 1 | curs/aur (parl-2024-cd) |
| consistency-1 | flip | constant_above → unclear | 3 | curs/usr (parl-2024-cd); curs/george-simion (pres-2024-r1); atlasintel/crin-antonescu (pres-2025-r1) |
| min-polls-4 | lost | close → insufficient_data | 1 | curs/sos (ep-2024) |
| min-polls-4 | lost | constant_above → insufficient_data | 9 | curs/adu (ep-2024); curs/psd-pnl (ep-2024); curs/pusl (ep-2024); sociopol/adu (ep-2024); sociopol/alianta-aur (ep-2024); atlasintel/cristian-diaconescu (pres-2024-r1); atlasintel/george-simion (pres-2024-r1); atlasintel/marcel-ciolacu (pres-2024-r1); atlasintel/nicolae-ciuca (pres-2024-r1) |
| min-polls-4 | lost | constant_below → insufficient_data | 6 | curs/udmr (ep-2024); sociopol/sos (ep-2024); sociopol/udmr (ep-2024); atlasintel/calin-georgescu (pres-2024-r1); atlasintel/elena-lasconi (pres-2024-r1); verifield/calin-georgescu (pres-2024-r1) |
| min-polls-4 | lost | unclear → insufficient_data | 7 | curs/alianta-aur (ep-2024); sociopol/psd-pnl (ep-2024); sociopol/pusl (ep-2024); sociopol/reper (ep-2024); atlasintel/hunor-kelemen (pres-2024-r1); atlasintel/mircea-geoana (pres-2024-r1); curs/hunor-kelemen (pres-2024-r1) |
| result-domestic | flip | unclear → constant_above | 1 | atlasintel/mircea-geoana (pres-2024-r1) |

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
| pres-2024-r1 | cristian-diaconescu | all_above | stable | - |
| pres-2024-r1 | elena-lasconi | mixed | stable | - |
| pres-2024-r1 | george-simion | all_above | stable | - |
| pres-2024-r1 | hunor-kelemen | mixed | stable | - |
| pres-2024-r1 | marcel-ciolacu | all_above | stable | - |
| pres-2024-r1 | mircea-geoana | all_above | stable | - |
| pres-2024-r1 | nicolae-ciuca | mixed | stable | - |
| pres-2025-r1 | crin-antonescu | close | **depends** | ref-n-2000: mixed |
| pres-2025-r1 | elena-lasconi | all_above | stable | - |
| pres-2025-r1 | george-simion | all_below | stable | - |
| pres-2025-r1 | nicusor-dan | close | stable | - |
| pres-2025-r1 | victor-ponta | mixed | stable | - |
| pres-2025-r2 | george-simion | all_above | stable | - |
| pres-2025-r2 | nicusor-dan | all_below | stable | - |

## 9. Bias model (M-4.4, preliminary)

**Limits.** 92 final polls (one per house and election, M-1.6) from 4 houses in 5 elections give 60 (house, entity) estimates; 39 rest on a single (house, election) unit (`few_units`) and are mostly the prior pulled toward the miss all houses shared. 57 of 60 rest on 3 elections or fewer and are preliminary ([ADR-0007](../decisions/0007-mvp-scope.md)); with so few elections every estimate should be read as preliminary. Entities are identified by the party that nominated the candidate (M-4.5). The scales `tau` are shared by all entities, whatever their size, and the two candidates of a presidential round are mirror images of each other (`two_candidate_mirror`), so both count in the scales. The reference is the official result ([ADR-0016](../decisions/0016-official-result-as-primary-reference.md)).

`m` is the house's expected signed error against the official result, in pp (primary; positive: the entity was placed above its result). `b` is the part of it that is the house's own, net of the miss all houses shared; `gamma` is that common miss. Both describe a systematic deviation or statistical lean in the published final polls and say nothing about a motive ([ADR-0003](../decisions/0003-neutral-language.md)). The intervals are 90% credible intervals; `*` marks an interval that excludes 0.

**Result.** 20 of 60 `m` intervals exclude 0 and 0 of 60 `b` intervals do. Where `m` excludes 0 and `b` does not, the deviation is the one all houses shared rather than one particular to a house. Posterior scales (pp): `tau_b` median 1.79 [0.62, 2.64]; `tau_gamma` median 3.65 [2.85, 4.71]; `tau_eps` median 1.92 [1.31, 2.67]. Fit checks pass.

| house | entity | units | m (pp) | m 90% interval | P(m>0) | b (pp) | b 90% interval | status |
|---|---|---|---|---|---|---|---|---|
| atlasintel | aur | 4 | +0.5 | [-1.1, +2.0] | 0.69 | -0.4 | [-2.3, +1.4] | ok |
| atlasintel | calin-georgescu | 1 | -10.3* | [-13.5, -7.0] | 0.00 | -1.6 | [-4.8, +1.0] | few_units |
| atlasintel | crin-antonescu | 1 | +2.7 | [-0.2, +5.6] | 0.94 | +1.5 | [-0.9, +4.4] | few_units |
| atlasintel | cristian-diaconescu | 1 | +2.8* | [+0.4, +5.2] | 0.97 | +0.1 | [-2.2, +2.5] | few_units |
| atlasintel | drept | 1 | -0.1 | [-3.0, +2.8] | 0.47 | - | - | few_units |
| atlasintel | fd | 1 | +0.5 | [-2.1, +3.1] | 0.63 | -0.0 | [-2.5, +2.4] | few_units |
| atlasintel | mircea-geoana | 1 | +1.1 | [-1.4, +3.5] | 0.76 | -0.4 | [-2.9, +1.9] | few_units |
| atlasintel | nicusor-dan | 2 | -1.6 | [-3.8, +0.5] | 0.11 | +1.3 | [-0.8, +3.7] | ok |
| atlasintel | pnl | 2 | +2.2* | [+0.2, +4.2] | 0.96 | -0.0 | [-2.1, +2.1] | ok |
| atlasintel | pot | 1 | -1.0 | [-3.9, +2.1] | 0.29 | - | - | few_units |
| atlasintel | psd | 2 | +2.0 | [-0.4, +4.4] | 0.91 | -1.7 | [-4.2, +0.5] | ok |
| atlasintel | reper | 1 | +0.3 | [-2.6, +3.2] | 0.56 | - | - | few_units |
| atlasintel | sens | 1 | -0.3 | [-3.3, +2.6] | 0.42 | - | - | few_units |
| atlasintel | sos | 1 | -1.3 | [-3.9, +1.3] | 0.20 | -0.5 | [-3.0, +1.8] | few_units |
| atlasintel | udmr | 2 | -1.5 | [-3.4, +0.5] | 0.10 | -0.2 | [-2.4, +1.8] | ok |
| atlasintel | usr | 3 | +2.3* | [+0.5, +4.1] | 0.98 | +1.2 | [-0.7, +3.3] | ok |
| atlasintel | victor-ponta | 1 | +0.6 | [-2.2, +3.4] | 0.62 | -1.4 | [-4.3, +0.9] | few_units |
| curs | adu | 1 | +4.9* | [+2.0, +7.8] | 1.00 | +0.4 | [-2.1, +3.1] | few_units |
| curs | alianta-aur | 1 | +0.3 | [-2.9, +3.4] | 0.55 | -1.2 | [-4.2, +1.2] | few_units |
| curs | aur | 4 | -0.3 | [-2.0, +1.5] | 0.40 | -1.2 | [-3.3, +0.7] | ok |
| curs | crin-antonescu | 1 | +1.3 | [-1.5, +4.1] | 0.78 | +0.1 | [-2.4, +2.6] | few_units |
| curs | cristian-diaconescu | 1 | +2.3 | [-0.2, +4.7] | 0.94 | -0.4 | [-2.8, +1.9] | few_units |
| curs | fd | 1 | +0.7 | [-1.9, +3.4] | 0.68 | +0.2 | [-2.3, +2.7] | few_units |
| curs | mircea-geoana | 1 | +1.9 | [-0.6, +4.5] | 0.90 | +0.4 | [-1.9, +2.9] | few_units |
| curs | nicusor-dan | 2 | -3.6* | [-5.8, -1.5] | 0.00 | -0.7 | [-3.1, +1.4] | ok |
| curs | pnl | 2 | +4.6* | [+2.1, +7.0] | 1.00 | +2.4 | [-0.1, +5.2] | ok |
| curs | psd | 2 | +5.7* | [+3.2, +8.2] | 1.00 | +2.0 | [-0.3, +4.8] | ok |
| curs | psd-pnl | 1 | +2.7 | [-0.8, +6.1] | 0.90 | +1.4 | [-1.2, +4.5] | few_units |
| curs | pusl | 1 | +2.4 | [-0.3, +5.1] | 0.93 | +0.9 | [-1.5, +3.6] | few_units |
| curs | reper | 1 | -0.9 | [-3.6, +1.8] | 0.28 | -0.5 | [-3.1, +1.9] | few_units |
| curs | sos | 2 | -0.5 | [-2.6, +1.5] | 0.33 | +0.4 | [-1.7, +2.7] | ok |
| curs | udmr | 3 | -1.1 | [-2.8, +0.6] | 0.14 | +0.1 | [-1.9, +2.0] | ok |
| curs | usr | 3 | +0.6 | [-1.2, +2.3] | 0.71 | -0.5 | [-2.6, +1.4] | ok |
| curs | victor-ponta | 1 | +1.9 | [-0.8, +4.6] | 0.88 | -0.1 | [-2.6, +2.4] | few_units |
| sociopol | adu | 1 | +5.3* | [+2.3, +8.2] | 1.00 | +0.8 | [-1.7, +3.6] | few_units |
| sociopol | alianta-aur | 1 | +3.1 | [-0.2, +6.4] | 0.94 | +1.6 | [-0.9, +4.7] | few_units |
| sociopol | aur | 4 | +2.4* | [+0.5, +4.2] | 0.98 | +1.4 | [-0.5, +3.6] | ok |
| sociopol | crin-antonescu | 1 | -0.0 | [-3.1, +3.0] | 0.50 | -1.3 | [-4.2, +1.2] | few_units |
| sociopol | cristian-diaconescu | 1 | +4.0* | [+1.3, +6.6] | 0.99 | +1.3 | [-1.0, +4.0] | few_units |
| sociopol | mircea-geoana | 1 | +1.9 | [-0.6, +4.5] | 0.89 | +0.4 | [-1.9, +2.9] | few_units |
| sociopol | nicusor-dan | 2 | -3.8* | [-6.1, -1.5] | 0.00 | -0.9 | [-3.3, +1.3] | ok |
| sociopol | partidul-diaspora-unita | 1 | -1.3 | [-4.3, +1.7] | 0.22 | - | - | few_units |
| sociopol | pnl | 2 | +2.8* | [+0.7, +4.9] | 0.99 | +0.6 | [-1.5, +2.9] | ok |
| sociopol | psd | 2 | +5.4* | [+3.0, +7.9] | 1.00 | +1.8 | [-0.5, +4.5] | ok |
| sociopol | psd-pnl | 1 | +0.3 | [-3.2, +3.7] | 0.55 | -1.0 | [-4.0, +1.5] | few_units |
| sociopol | pusl | 1 | +1.1 | [-1.5, +3.8] | 0.76 | -0.5 | [-3.0, +2.0] | few_units |
| sociopol | reper | 1 | -0.1 | [-2.8, +2.6] | 0.48 | +0.4 | [-2.1, +2.9] | few_units |
| sociopol | sos | 2 | -1.4 | [-3.4, +0.7] | 0.13 | -0.4 | [-2.7, +1.7] | ok |
| sociopol | udmr | 3 | -1.8* | [-3.5, -0.0] | 0.05 | -0.6 | [-2.7, +1.3] | ok |
| sociopol | usr | 3 | +0.0 | [-1.8, +1.9] | 0.51 | -1.1 | [-3.3, +0.8] | ok |
| sociopol | victor-ponta | 1 | +4.1* | [+0.9, +7.3] | 0.98 | +2.1 | [-0.5, +5.2] | few_units |
| verifield | aur | 2 | +5.9* | [+3.6, +8.3] | 1.00 | +1.1 | [-1.0, +3.5] | ok |
| verifield | calin-georgescu | 1 | -9.4* | [-12.4, -6.3] | 0.00 | -0.7 | [-3.5, +1.8] | few_units |
| verifield | cristian-diaconescu | 1 | +2.3 | [-0.1, +4.7] | 0.94 | -0.4 | [-2.7, +1.9] | few_units |
| verifield | mircea-geoana | 1 | +1.5 | [-1.0, +3.9] | 0.84 | -0.0 | [-2.4, +2.3] | few_units |
| verifield | nicusor-dan | 1 | -7.0* | [-10.2, -3.8] | 0.00 | -1.2 | [-4.2, +1.3] | few_units |
| verifield | pnl | 1 | +2.0 | [-0.8, +4.9] | 0.88 | -1.8 | [-4.7, +0.6] | few_units |
| verifield | psd | 1 | +4.3* | [+1.6, +6.9] | 0.99 | -0.3 | [-2.8, +2.1] | few_units |
| verifield | udmr | 1 | -1.3 | [-3.8, +1.1] | 0.18 | -0.1 | [-2.5, +2.2] | few_units |
| verifield | usr | 1 | -1.6 | [-4.3, +1.2] | 0.17 | +1.4 | [-1.0, +4.2] | few_units |

`b` is empty where it is not identified (`not_identified`: no other house polled the entity in the election).

**Sensitivity to the priors and to `deff` (T-040, S1 to S11).** Read from `build/t070/bayes/prior_sensitivity_summary.csv` (written by `uv run sondaje bayes --sensitivity`; its baseline row matches).

One change at a time from the baseline; `tau_*` are posterior medians (pp); `m excl. 0` / `b excl. 0` count the intervals that exclude 0 and, in brackets, how many of those flags differ from the baseline; the last two columns are the largest change of a posterior mean (pp).

| variant | change | fit checks | tau_b | tau_gamma | tau_eps | m excl. 0 | b excl. 0 | max change of m | max change of b |
|---|---|---|---|---|---|---|---|---|---|
| baseline | baseline (D-2) | pass | 1.79 | 3.65 | 1.92 | 20 | 0 | 0.00 | 0.00 |
| S1 | tau_b ~ halfnormal(2.5) | pass | 1.73 | 3.65 | 1.95 | 20 | 0 | 0.11 | 0.11 |
| S2 | tau_b ~ halfnormal(10) | pass | 1.81 | 3.65 | 1.91 | 20 | 0 | 0.03 | 0.03 |
| S3 | tau_gamma ~ halfnormal(2.5) | pass | 1.79 | 3.53 | 1.93 | 20 | 0 | 0.10 | 0.06 |
| S4 | tau_gamma ~ halfnormal(10) | pass | 1.79 | 3.69 | 1.92 | 20 | 0 | 0.03 | 0.02 |
| S5 | both halfcauchy(2.5) | pass | 1.70 | 3.59 | 1.97 | 20 | 0 | 0.17 | 0.16 |
| S6 | both uniform(0, tau_max) | pass | 1.81 | 3.70 | 1.91 | 20 | 0 | 0.06 | 0.04 |
| S7 | deff = 1.0 | pass | 1.87 | 3.68 | 2.02 | 20 | 0 | 0.33 | 0.19 |
| S8 | deff = 2.0 | pass | 1.72 | 3.63 | 1.82 | 21 (1 differ) | 0 | 0.29 | 0.17 |
| S9 | tau_eps = 0 (M-4.4 as first written) | pass | 2.48 | 3.75 | 0.00 | 39 (19 differ) | 14 (14 differ) | 2.35 | 2.35 |
| S10 | tau_eps ~ halfnormal(2.5) | pass | 1.82 | 3.66 | 1.88 | 20 | 0 | 0.08 | 0.07 |
| S11 | tau_eps ~ halfnormal(10) | pass | 1.78 | 3.65 | 1.93 | 20 | 0 | 0.02 | 0.02 |

The variants that change which intervals exclude 0: S8 (deff = 2.0): 21 `m` and 0 `b` intervals exclude 0, against 20 and 0; S9 (tau_eps = 0 (M-4.4 as first written)): 39 `m` and 14 `b` intervals exclude 0, against 20 and 0. That variant is the model as M-4.4 first wrote it, with sampling error only. T-040 (D-7) found that the final-poll errors are larger than sampling error alone allows, so without the non-sampling term `tau_eps` the intervals are narrower than the data support. The default keeps `tau_eps` (T-040 D-7).

The other 9 variants (S1, S2, S3, S4, S5, S6, S7, S10, S11) move a posterior mean by at most 0.33 pp (`m`) and 0.19 pp (`b`).

## 10. Herding (M-3.4)

**Limits.** 116 (election, house, entity) units have campaign polls (M-3.2, up to 120 days before the vote; "others" is not evaluated). A unit needs at least 5 polls with a market of the other houses and a known sample size (one fewer per extra ballot regime); 17 reach it, in 2 houses (CURS (`curs`), Sociopol (`sociopol`)) and 2 elections (`pres-2024-r1`, `pres-2025-r1`): one evaluable house, so no comparison between houses is possible. 99 units are `insufficient_data` (`below_min_polls` 99); they have no ratio, and none is filled in. Where only the total sample size is published (`n_method = sample_size`), `n` is overstated, the expected variance is understated and the ratio is biased upward. The reference is the market of the other houses, which rests on 3 other houses at most (I-013).

`ratio` is the observed variance of the house's campaign poll shares over the variance that sampling (with the design effect) and the movement of the other houses' market allow. The flag is `ratio < 0.5`; the 90% interval is reported next to it, not folded in. A low ratio is a statistical pattern (polls varying less than expected); it can come from weighting to fixed targets, smoothing or a stable electorate, and says nothing about a motive ([ADR-0003](../decisions/0003-neutral-language.md)).

**Result.** 17 of 116 units evaluated, 2 flagged; the lowest ratio is 0.18 (`pres-2024-r1`, sociopol, george-simion, 90% interval [0.09, 0.66]). A ratio above 1 means the polls varied more than expected, for example when the house's deviation from the market changed over the campaign.

| election | house | entity | polls used/total | df | ratio | 90% interval | p low | q low | flag | notice | ratio over the grid | flagged in any variation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pres-2024-r1 | curs | elena-lasconi | 5/5 | 4 | 1.08 | [0.46, 6.08] | 0.636 | 1.000 | no | few_polls | 0.81 to 1.37 | no |
| pres-2024-r1 | curs | george-simion | 5/5 | 4 | 2.70 | [1.14, 15.19] | 0.971 | 1.000 | no | few_polls | 2.02 to 4.05 | no |
| pres-2024-r1 | curs | marcel-ciolacu | 5/5 | 4 | 3.23 | [1.36, 18.17] | 0.988 | 1.000 | no | few_polls | 2.42 to 4.84 | no |
| pres-2024-r1 | curs | mircea-geoana | 5/5 | 4 | 0.79 | [0.33, 4.47] | 0.471 | 1.000 | no | few_polls | 0.65 to 0.93 | no |
| pres-2024-r1 | curs | nicolae-ciuca | 5/5 | 4 | 1.14 | [0.48, 6.40] | 0.663 | 1.000 | no | few_polls | 1.00 to 1.44 | no |
| pres-2024-r1 | sociopol | cristian-diaconescu | 7/7 | 6 | 0.80 | [0.38, 2.93] | 0.429 | 1.000 | no | - | 0.26 to 1.20 | yes |
| pres-2024-r1 | sociopol | elena-lasconi | 7/7 | 6 | 0.78 | [0.37, 2.87] | 0.415 | 1.000 | no | - | 0.53 to 1.02 | no |
| pres-2024-r1 | sociopol | george-simion | 7/7 | 6 | 0.18 | [0.09, 0.66] | 0.017 | 0.296 | **yes** | - | 0.12 to 0.31 | yes |
| pres-2024-r1 | sociopol | hunor-kelemen | 7/7 | 6 | 1.78 | [0.85, 6.52] | 0.901 | 1.000 | no | - | 0.80 to 1.94 | no |
| pres-2024-r1 | sociopol | marcel-ciolacu | 7/7 | 6 | 0.25 | [0.12, 0.91] | 0.039 | 0.334 | **yes** | - | 0.21 to 0.56 | yes |
| pres-2024-r1 | sociopol | mircea-geoana | 7/7 | 6 | 1.56 | [0.74, 5.72] | 0.846 | 1.000 | no | - | 0.38 to 2.03 | yes |
| pres-2024-r1 | sociopol | nicolae-ciuca | 7/7 | 6 | 1.42 | [0.67, 5.20] | 0.796 | 1.000 | no | - | 1.22 to 1.87 | no |
| pres-2025-r1 | sociopol | crin-antonescu | 12/12 | 10 | 1.06 | [0.58, 2.69] | 0.610 | 1.000 | no | - | 0.37 to 1.27 | yes |
| pres-2025-r1 | sociopol | elena-lasconi | 12/12 | 10 | 3.86 | [2.11, 9.79] | 1.000 | 1.000 | no | - | 2.95 to 5.57 | no |
| pres-2025-r1 | sociopol | george-simion | 11/12 | 9 | 1.69 | [0.90, 4.56] | 0.914 | 1.000 | no | - | 0.58 to 2.41 | no |
| pres-2025-r1 | sociopol | nicusor-dan | 12/12 | 10 | 0.68 | [0.37, 1.72] | 0.253 | 1.000 | no | - | 0.10 to 0.86 | yes |
| pres-2025-r1 | sociopol | victor-ponta | 11/12 | 9 | 0.92 | [0.49, 2.48] | 0.489 | 1.000 | no | - | 0.08 to 3.89 | yes |

`p low` is the one-sided p-value for "less variation than expected" (chi-square, conservative with a trend) and `q low` its Benjamini-Hochberg q-value over the evaluated units (M-4.5). `ratio over the grid` is the range of the ratio over the variations of section 7.8 in which the unit is evaluated.

**Sensitivity.** The herding ratios are part of the grid of section 7 (`deff`, `bandwidth_days`, `herding_min_polls`, `campaign_days` and the other parameters); the units that gain or lose an evaluation and the flags that flip are in section 7.8.

## 11. Convergence (M-3.3)

**Limits.** 131 (election, house, entity) units have campaign polls; 21 are evaluable, in 2 houses (CURS (`curs`), Sociopol (`sociopol`)) and 2 elections (`pres-2024-r1`, `pres-2025-r1`). The early campaign is the polls more than 28 days before the vote, with at least 3 evaluated; the final quantity is the deviation of the house's final poll from the other houses' market. 110 units are `insufficient_data` (`few_polls` 51, `few_polls;final_poll_lacks_entity` 3, `few_polls;no_final_poll` 23, `no_early_polls` 27, `no_early_polls;final_no_reference` 5, `no_early_polls;final_poll_lacks_entity` 1); several reasons are joined with `;`. Nothing is filled in. The thresholds `c1` = 2 pp and `c2` = 0.33 are METHODOLOGY defaults and are not validated: there is no ground truth for convergence, so the calibration below reports counts and does not fit a threshold. With so few elections every result is preliminary.

The flag is raised when `|che_early| >= c1`, `|he_final_vs_market| <= c2 * |che_early|` and the 90% interval of `che_early` excludes 0 (owner decision 2026-11-30). It describes a pattern in the polls, an early deviation from the other houses' market that narrowed near the vote, and says nothing about why: opinion may have moved, the market may have moved, or the house may have changed its method ([ADR-0003](../decisions/0003-neutral-language.md)).

**Caveat (T-042 D-7).** With 3 or 4 houses, the market of a house is the average of the 2 or 3 others, so one house whose early deviation narrows also moves the market the other houses are compared with: a mirror pattern can appear in a house whose own polls did not change. `early_ref_houses` and `final_ref_houses` name the houses behind each market. A flag on "others" reflects how many options a house names; it stays in the output but does not count in the trust score (T-042 Q-4).

**Result.** 21 of 131 units evaluable, 2 flagged: sociopol on others in `pres-2025-r1`, sociopol on nicusor-dan in `pres-2025-r1`.

| election | house | entity | early polls | che early (pp) | 90% interval | final (pp) | ratio | p if constant | reference houses (early / final) | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| pres-2024-r1 | curs | others | 4 | +1.3 | [+0.3, +2.3] | +2.3 | 1.70 | 0.000 | atlasintel, sociopol, verifield / atlasintel, sociopol, verifield | no |
| pres-2024-r1 | curs | cristian-diaconescu | 3 | -1.8 | [-2.9, -0.7] | -1.4 | 0.80 | 0.000 | atlasintel, sociopol, verifield / atlasintel, sociopol, verifield | no |
| pres-2024-r1 | curs | elena-lasconi | 4 | -3.6 | [-5.3, -1.9] | -2.8 | 0.77 | 0.029 | atlasintel, sociopol, verifield / atlasintel, sociopol, verifield | no |
| pres-2024-r1 | curs | george-simion | 4 | -4.2 | [-6.0, -2.4] | -1.6 | 0.39 | 0.029 | atlasintel, sociopol, verifield / atlasintel, sociopol, verifield | no |
| pres-2024-r1 | curs | marcel-ciolacu | 4 | +5.6 | [+3.1, +8.0] | +2.1 | 0.38 | 0.017 | atlasintel, sociopol, verifield / atlasintel, sociopol, verifield | no |
| pres-2024-r1 | curs | mircea-geoana | 4 | +0.3 | [-2.5, +3.1] | -0.8 | 2.75 | 0.000 | atlasintel, sociopol, verifield / atlasintel, sociopol, verifield | no |
| pres-2024-r1 | curs | nicolae-ciuca | 4 | +8.0 | [+5.2, +10.7] | +5.2 | 0.65 | 0.000 | atlasintel, sociopol, verifield / atlasintel, sociopol, verifield | no |
| pres-2024-r1 | sociopol | others | 5 | -3.0 | [-3.8, -2.3] | -2.9 | 0.94 | 0.003 | atlasintel, curs, verifield / atlasintel, curs, verifield | no |
| pres-2024-r1 | sociopol | cristian-diaconescu | 5 | +2.6 | [+1.5, +3.8] | +3.9 | 1.49 | 0.061 | atlasintel, curs, verifield / atlasintel, curs, verifield | no |
| pres-2024-r1 | sociopol | elena-lasconi | 5 | -1.2 | [-2.7, +0.3] | -2.9 | 2.40 | 0.000 | atlasintel, curs, verifield / atlasintel, curs, verifield | no |
| pres-2024-r1 | sociopol | george-simion | 5 | +4.3 | [+2.7, +6.0] | +3.7 | 0.85 | 0.039 | atlasintel, curs, verifield / atlasintel, curs, verifield | no |
| pres-2024-r1 | sociopol | hunor-kelemen | 5 | -2.0 | [-2.9, -1.1] | -2.0 | 1.00 | 0.000 | atlasintel, curs, verifield / atlasintel, curs, verifield | no |
| pres-2024-r1 | sociopol | marcel-ciolacu | 5 | -0.5 | [-2.4, +1.5] | +3.0 | 6.52 | 0.000 | atlasintel, curs, verifield / atlasintel, curs, verifield | no |
| pres-2024-r1 | sociopol | mircea-geoana | 5 | -2.3 | [-4.5, -0.0] | -1.0 | 0.45 | 0.093 | atlasintel, curs, verifield / atlasintel, curs, verifield | no |
| pres-2024-r1 | sociopol | nicolae-ciuca | 5 | +1.9 | [-0.8, +4.6] | +2.9 | 1.55 | 0.000 | atlasintel, curs, verifield / atlasintel, curs, verifield | no |
| pres-2025-r1 | sociopol | others | 7 | -9.0 | [-11.8, -6.1] | -2.1 | 0.23 | 0.000 | atlasintel, curs, verifield / atlasintel, curs | **yes** |
| pres-2025-r1 | sociopol | crin-antonescu | 7 | -9.8 | [-12.9, -6.6] | -3.7 | 0.38 | 0.000 | atlasintel, curs, verifield / atlasintel, curs | no |
| pres-2025-r1 | sociopol | elena-lasconi | 7 | +4.3 | [+2.9, +5.8] | -2.6 | 0.60 | 0.002 | atlasintel, curs, verifield / atlasintel, curs | no |
| pres-2025-r1 | sociopol | george-simion | 6 | +6.5 | [+3.0, +10.0] | +3.6 | 0.56 | 0.020 | atlasintel, curs, verifield / atlasintel, curs | no |
| pres-2025-r1 | sociopol | nicusor-dan | 7 | -11.1 | [-14.3, -7.9] | -0.7 | 0.06 | 0.000 | atlasintel, curs, verifield / atlasintel, curs | **yes** |
| pres-2025-r1 | sociopol | victor-ponta | 6 | +12.2 | [+8.7, +15.8] | +5.4 | 0.44 | 0.000 | atlasintel, curs, verifield / atlasintel, curs | no |

`ratio` is `|final| / |che early|`; `p if constant` is the probability that the final poll's sampling noise alone would raise the flag if the house's deviation had stayed at `che early` until the vote.

### 11.1 Calibration grid

No threshold is fitted. The grid is 19 points: `c1` and `c2` over their documented values, then one change at a time from the defaults (the window, the final measure, the minimum of early polls, the interval condition and the ballot regime of the early polls). At the baseline 21 units are evaluable and 2 flagged; `expected if constant` is the number of flags that sampling noise alone would raise if every evaluable house's deviation had stayed constant.

| variation | value | evaluable | flagged | expected if constant | flagged only here | flagged only in baseline |
|---|---|---|---|---|---|---|
| baseline | METHODOLOGY defaults | 21 | 2 | 0.292 | - | - |
| c1-1_c2-0.2 | 1 pp, 0.2 | 21 | 1 | 0.269 | - | pres-2025-r1/sociopol/others |
| c1-1_c2-0.33 | 1 pp, 0.33 | 21 | 2 | 0.532 | - | - |
| c1-1_c2-0.5 | 1 pp, 0.5 | 21 | 7 | 1.129 | 5 units | - |
| c1-2_c2-0.2 | 2 pp, 0.2 | 21 | 1 | 0.135 | - | pres-2025-r1/sociopol/others |
| c1-2_c2-0.5 | 2 pp, 0.5 | 21 | 7 | 0.703 | 5 units | - |
| c1-3_c2-0.2 | 3 pp, 0.2 | 21 | 1 | 0.053 | - | pres-2025-r1/sociopol/others |
| c1-3_c2-0.33 | 3 pp, 0.33 | 21 | 2 | 0.139 | - | - |
| c1-3_c2-0.5 | 3 pp, 0.5 | 21 | 6 | 0.412 | pres-2024-r1/curs/george-simion, pres-2024-r1/curs/marcel-ciolacu, pres-2025-r1/sociopol/crin-antonescu, pres-2025-r1/sociopol/victor-ponta | - |
| c1-4_c2-0.2 | 4 pp, 0.2 | 21 | 1 | 0.041 | - | pres-2025-r1/sociopol/others |
| c1-4_c2-0.33 | 4 pp, 0.33 | 21 | 2 | 0.107 | - | - |
| c1-4_c2-0.5 | 4 pp, 0.5 | 21 | 6 | 0.314 | pres-2024-r1/curs/george-simion, pres-2024-r1/curs/marcel-ciolacu, pres-2025-r1/sociopol/crin-antonescu, pres-2025-r1/sociopol/victor-ponta | - |
| window-21 | 21 | 21 | 2 | 0.308 | - | - |
| window-35 | 35 | 21 | 2 | 0.284 | - | - |
| final-final_window_mean | final_window_mean | 21 | 1 | 0.152 | - | pres-2025-r1/sociopol/nicusor-dan |
| final-m25_he | m25_he | 18 | 2 | - | pres-2024-r1/curs/george-simion | pres-2025-r1/sociopol/others |
| min-early-2 | 2 | 54 | 3 | 0.775 | pres-2025-r1/atlasintel/nicusor-dan | - |
| no-early-interval | false (interval of che_early not required to exclude 0) | 21 | 2 | 0.292 | - | - |
| early-final-ballot | early polls of the final ballot only | 21 | 1 | 0.480 | - | pres-2025-r1/sociopol/others |

`c1` binds for some units: the smallest evaluable `|che_early|` is 0.3 pp. Over the (`c1`, `c2`) points, the number of flagged units is 1 at `c2` = 0.2, 2 at `c2` = 0.33, 6 to 7 at `c2` = 0.5. The defaults are kept: nothing in the grid is a reason to move them, and they were not chosen to flag or spare any house.

With `min_early_polls` = 2, 54 units are evaluable and pres-2025-r1/atlasintel/nicusor-dan is flagged in addition, in a house with no flag at the baseline: the pattern the caveat above describes (D-7), which this grid cannot tell apart from a change in that house's own polls.

Descriptive only (ADR-0003): a flag says that the house's early-campaign deviation from the other houses' market was large and that its final poll was much closer to that market. It does not say why: opinion may have moved, the market may have moved, or the house may have changed its method. With few houses, the market of one house is the average of the others, so a large early deviation of one house that narrows also moves the market the other houses are compared with (see early_ref_houses, final_ref_houses). The thresholds c1 and c2 are METHODOLOGY defaults and are not validated: there is no ground truth for convergence.

## 12. Trust score (M-5.1, provisional and internal)

**Limits.** The score is provisional and internal ([ADR-0007](../decisions/0007-mvp-scope.md), [ADR-0010](../decisions/0010-grades-and-card-framing.md)): a grade needs final polls in at least 3 elections, and every grade is provisional while the final polls cover few elections and the weights are not validated out of sample (M-5.2, M-5.4). The grades use 4 elections (`ep-2024`, `parl-2024-cd`, `pres-2025-r1`, `pres-2025-r2`); `pres-2024-r1` is in the descriptive sections above but in no input of the score (`graded_elections`, [ADR-0020](../decisions/0020-annulled-election-in-analysis.md)); variant G1 below grades it. 3 of 4 houses are rated (AtlasIntel (`atlasintel`), CURS (`curs`), Sociopol (`sociopol`)); the others have no grade yet. A percentile is a rank among the rated houses: with 3 houses it moves in steps of 25, and a grade says how a house ranks among them, not an absolute level. The weights (accuracy 35%, bias 30%, transparency 15%, behaviour 10%, track record 10%) are the M-5.1 defaults and are not validated (M-5.4). The behaviour component counts a flag only when every rated house could be evaluated: in the graded elections M-3.3 and M-3.4 are not evaluable for every rated house (sections 10 and 11), so no flag changes a score. The shrinkage keeps every score at or below its stated maximum (at most 78.6 here), so no house can reach grade A yet. Grades are provisional and internal, never final ratings.

| house | elections | score | max score | grade (provisional, internal) | certainty |
|---|---|---|---|---|---|
| atlasintel | 3 | 63.75 | 75.0 | C | medium |
| curs | 4 | 45.71 | 78.6 | D | medium |
| sociopol | 4 | 38.57 | 78.6 | F | medium |
| verifield | 1 | - | 62.5 | no grade yet | low |

Percentile among the rated houses (0 to 100, higher is closer to the result, more consistent in direction, more transparent) and, in brackets, the raw value (pp for accuracy and bias, a percentage of items for transparency, a penalty rate for behaviour, elections for the track record):

| house | accuracy (M-5.1a) | bias (M-5.1b) | transparency (M-5.1c) | behaviour (M-5.1d) | track record (M-5.1e) |
|---|---|---|---|---|---|
| atlasintel | 100 (-1.96) | 100 (3.21) | 50 (73.02) | 50 (0.00) | 0 (3.00) |
| curs | 0 (0.35) | 50 (4.17) | 100 (84.52) | 50 (0.00) | 75 (4.00) |
| sociopol | 50 (-0.16) | 0 (4.38) | 0 (72.22) | 50 (0.00) | 75 (4.00) |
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

12 variants, each changing one choice of the score: the election weights (R1 to R3), the accuracy measure (A1), the bias measure and the minimum of units (B1 to B3), the behaviour basis (H1, H2), the pool of houses (P1) and the component weights (W1), fixed before the results were seen (T-043 Log); and G1, every analysed election graded, the annulled round included (fixed by [ADR-0020](../decisions/0020-annulled-election-in-analysis.md) before this build). Each cell is the grade (and score) of the house under the variant; the baseline column is the default. 10 (variant, house) grades differ from the baseline.

| variant | change | atlasintel | curs | sociopol | verifield |
|---|---|---|---|---|---|
| baseline | defaults (T-043) | C (63.75) | D (45.71) | F (38.57) | no grade yet |
| R1 | equal election weights | C (63.75) | D (45.71) | F (38.57) | no grade yet |
| R2 | recency half-life 2 years | C (63.75) | D (45.71) | F (38.57) | no grade yet |
| R3 | recency half-life 8 years | C (63.75) | D (45.71) | F (38.57) | no grade yet |
| A1 | accuracy = recency-weighted mae_common | C (63.75) | D (45.71) | F (38.57) | no grade yet |
| B1 | bias over entities with >= 2 units | D (48.75) **changed** | D (54.29) | D (47.14) **changed** | no grade yet |
| B2 | bias = mean over elections of \|m\| x P(side) | C (56.25) | D (54.29) | F (38.57) | no grade yet |
| B3 | bias from b (net of the common miss) | C (56.25) | D (54.29) | F (38.57) | no grade yet |
| H1 | behaviour on evaluated units only | C (65.00) | D (47.14) | F (35.71) | no grade yet |
| H2 | behaviour strict | insufficient data **changed** | insufficient data **changed** | insufficient data **changed** | no grade yet |
| P1 | pool = every house with a value | C (67.50) | C (56.67) **changed** | D (51.90) **changed** | no grade yet |
| W1 | equal weights | C (55.00) | D (52.86) | D (41.43) **changed** | no grade yet |
| G1 | every analysis election graded (the annulled round counts; ADR-0020) | D (44.29) **changed** | D (45.31) | C (60.94) **changed** | no grade yet |

- atlasintel: the baseline grade (C) is the grade in 9 of 11 variants that give the house a grade.
- curs: the baseline grade (D) is the grade in 10 of 11 variants that give the house a grade.
- sociopol: the baseline grade (F) is the grade in 7 of 11 variants that give the house a grade.
- Under the variant(s) H2, no house gets a score: behaviour is not evaluable for every house, and nothing is imputed.

A grade that differs between variants shows how far the ranking among 3 houses depends on one choice of the score: a small difference between two inputs moves a house by a percentile step. The grades stay provisional and internal.

### 12.2 The annulled round graded (variant G1)

The default grades leave the annulled round out of every input of the score ([ADR-0020](../decisions/0020-annulled-election-in-analysis.md)). Variant G1 grades every analysed election: the round adds an election to `N` for each house with a final poll in it, and its common miss enters the bias model whose `m` feeds the bias component. The table shows how each grade, score and certainty level moves.

| house | elections (default) | elections (G1) | grade (default) | grade (G1) | certainty (default) | certainty (G1) |
|---|---|---|---|---|---|---|
| atlasintel | 3 | 4 | C (63.75) | D (44.29) **changed** | medium | medium |
| curs | 4 | 5 | D (45.71) | D (45.31) | medium | medium |
| sociopol | 4 | 5 | F (38.57) | C (60.94) **changed** | medium | medium |
| verifield | 1 | 2 | no grade yet | no grade yet | low | low |

## Files

`uv run sondaje report` writes, to `build/report/`: `variations.csv`, `rankings.csv`, `house_effects.csv`, `campaign_effects.csv`, `tests.csv`, `herding.csv`, `rank_stability.csv`, `he_stability.csv`, `che_stability.csv`, `test_stability.csv`, `herding_stability.csv`, `effect_sizes.csv`, `time_matched.csv`, `coverage.csv`, `inventory.csv`, and this summary as `first-analysis.md`. Every CSV is in long form with a `variation_id` column where it covers the grid. The tables of section 8 are written by `uv run sondaje campaign-sensitivity` to `build/campaign_sensitivity/`. Sections 9 to 12 are computed in the same run with the defaults of `uv run sondaje bayes`, `herding`, `convergence` and `trust`; their own tables are written by those commands to `build/bayes/`, `build/herding/`, `build/convergence/` and `build/trust/`. The prior sensitivity of section 9 is read from `build/bayes/prior_sensitivity_summary.csv`, written by `uv run sondaje bayes --sensitivity`.

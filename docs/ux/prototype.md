# Prototype dashboard (T-030, T-033, T-035, T-045, T-046)

> **Since T-052 this prototype is the public site's pre-launch mode.** The
> modes, the routes added for the public site, the host files, the route
> ledger, the right of reply on the card, the checks and the deploy are in
> [site.md](site.md). This file stays the reference for the screens and
> their display rules.

**Tasks:** T-030 (prototype), T-033 (visual summaries, key findings, Romanian
routes), T-035 (result first, ADR-0016), T-045 (provisional grades and the
pooled bias), T-046 (herding and convergence flags) · **Status:** internal prototype, for
owner review · **Related:**
ADR-0003, ADR-0008, ADR-0009, ADR-0010, ADR-0012, ADR-0013, ADR-0015,
ADR-0016, [storyboard.md](storyboard.md), [visual-language.md](visual-language.md),
[ADR-0017: static site from build/](../decisions/0017-static-site-from-build.md)

**Result first (T-035, ADR-0016).** The screens that judge a house compare its
polls with the **official result** (METHODOLOGY M-3.5,
`build/campaign_accuracy/`). The comparison with the other houses (M-2.5,
M-3.2, the heatmap) stays, as secondary context in collapsed sections and on
the heatmap screens.

**Grades and pooled bias (T-045).** The pollster card, the leaderboard and the
pooled final-poll page read `build/trust/` (M-5.1 to M-5.5, T-043) and
`build/bayes/` (M-4.4, T-040) as stored. Every grade is **provisional and
internal** (ADR-0007, ADR-0010, owner decision OI-2, 2026-12-01): a letter is
never shown without "provizorie" and its certainty level, every grade block
carries an "uz intern" label and `data-share="off"`, and the card still opens
with the balanced, result-anchored summary, not with the grade.

**Herding and convergence flags (T-046).** The timeline (campaign finding)
page, the final-poll finding page and the pollster card read
`build/herding/ratios.csv` (M-3.4, T-041) and `build/convergence/flags.csv`
(M-3.3, T-042) as stored. A flag **describes a pattern in the polls and never
says why** (ADR-0003). Every block starts from its limits (3 elections; at the
time of writing one evaluable house for each check), shows the stored reason of
every unit without an estimate ("date insuficiente: ..."; never a value, a zero
or an average), and carries, right under the flag, the D-7 caveat (with 3 or 4
houses the reference market is thin, and one house's convergence moves the
others' market) and the note that `c1` and `c2` are not validated. The "others"
bucket keeps its convergence flag, marked as not entering the grade (T-042 Q-4);
the herding table does not evaluate it, and the block says so.

An internal, clickable prototype that shows the **real MVP results** with the
T-031 visual language. It is the **living design**: the static mock-ups in
[mockups/](mockups/index.html) (T-031) keep fictitious data, and since T-037
the peer-first ones are marked superseded by the result-first design. It is
not public: pages carry `noindex`, there are no
share buttons, and every page carries the pre-launch banner. The Romanian
copy was reviewed by T-051 ([copy-guidelines.md](copy-guidelines.md)).

## Open it

From the repository root (or a worktree root):

```powershell
uv run sondaje site --serve
```

Then open **http://127.0.0.1:8000/**. The command runs the pipeline
(`uv run sondaje pipeline`: `prep`, `errors`, `relative`, `market`,
`significance`, `report`, `campaign-accuracy`, `bayes`, `convergence`,
`herding`, `trust`; one list in `src/sondaje/pipeline.py`) into
`build/`, writes the static site to `build/site/`, and serves it until
Ctrl+C. Useful options: `--skip-pipeline` (reuse the CSV tables already in
`build/`), `--port 8030`, `--output DIR`. Without `--serve` it only builds.
The pages use root-relative links, so open them through the server, not
with `file://`.

## How it is built

| Layer | Where | Rule |
|---|---|---|
| Pipeline output | `build/prep`, `build/errors`, `build/m3`, `build/relative`, `build/significance`, `build/report`, `build/campaign_accuracy`, `build/bayes`, `build/convergence`, `build/herding`, `build/trust` (the `tables` of each step in `src/sondaje/pipeline.py`) | The only source of figures. The site computes **no metric** and classifies nothing: grades, certainty, percentiles, flags and statuses are shown as stored. |
| Provenance | `data/polls/*/polls.csv` (`verified`, `document_id`), `archive_manifest.csv`, `inventory.csv`, `data/elections/*/results.csv` and `archive_manifest.csv` | Source links, verification level, sources page. Never typed by hand. |
| Registries | `data/registry/` | Names, colours, election dates; `pollster_affiliations.csv` listed next to a grade (shown, not scored, M-5.5). |
| Data layer | `src/sondaje/site/data.py`, `sources.py` | Loads, selects, joins. |
| View models | `src/sondaje/site/pages.py`, `result_first.py` (T-035), `trust_view.py` (T-045), `behaviour_view.py` (T-046) | Selects, sorts, counts and formats; applies the display rules below. |
| Charts | `src/sondaje/site/svg.py` | Inline SVG with `<title>` and `<desc>`; no JavaScript. |
| Copy | `src/sondaje/site/locale/ro.toml` | Every Romanian string; code refers to keys. |
| Templates, CSS | `src/sondaje/site/templates/`, `static/site.css` | `tokens.css` and `components.css` are copied unchanged from `docs/ux/mockups/`. |
| Routes | `src/sondaje/site/routes.py` | One module, keyed by registry IDs. |

## Screens and routes

Routes follow the T-032 URL scheme ([sharing.md](sharing.md) Part A, §4 and
§6) with the Romanian ASCII keywords of
[ADR-0015](../decisions/0015-romanian-url-keywords.md), built in one module
(`routes.py`). The measure and scope identifiers stay English in code and in
`build/` (`final`, `campaign`, `all`); `routes.py` maps them to `finale`,
`campanie` and `toate`. Comparison (`/comparatie/`), data downloads
(`/date/`), the journalist page (`/pentru-jurnalisti/`) and embeds
(`/incorporare/`) are not
generated yet.

Every screen opens with **a one-line conclusion** (serif) templated from
pipeline values, followed by its uncertainty: tags ("interval de 90%",
"fără interval încă", "certitudine scăzută", "puține sondaje", "indisponibil
încă", "fără notă deocamdată") and a short meta line (T-033).

| Screen | Route | What it shows first | Figures (build table) |
|---|---|---|---|
| Home | `/` | conclusion (every poll against the result; constant verdicts; common miss), counts, **4 key findings** (big number, one line, uncertainty, mini chart, link); since T-046 no "not available yet" list (the herding and convergence flags were the last items) | see *Key findings* below |
| Pollster index = leaderboard, per election, then the provisional grade | `/institute/` (election anchors `#<election_id>`, grades `#nota`) | the closest house at each election; per election an **accuracy chart**; the full table in a disclosure (Grade column: the stored grade, "provizorie", certainty); then **"Nota provizorie, pe toate alegerile"** (T-045): the houses with a grade in stored-score order, then those without a grade ("neclasat"), each with grade, certainty, score of the possible maximum, elections with a final poll and the sensitivity counts; "uz intern" callout; the components of each grade in a disclosure | `report/rankings.csv` (baseline, `n_elections`), `report/rank_stability.csv`, `errors/final_polls.csv`; `trust/scores.csv`, `trust/components.csv`, `trust/sensitivity.csv` |
| Pollster card | `/institute/<pollster_id>/` (election sections `#<election_id>`, pooled bias `#toate-alegerile`, behaviour `#comportament`, grade `#nota`, secondary `#comparatie`, polls `#poll-<poll_id>`) | **headline number** "k din n" (party verdicts that are a constant deviation from the result, out of those with a verdict), one line without a party, the grade badge beside it (letter, "Notă provizorie", certainty, "uz intern"); then per election: the **grid of every poll against the result**, one **verdict line per party**, the **final poll**; then **"Pe toate alegerile"**: the pooled `m̄` per party with its 90% interval, `P(sign)`, the number of elections and `b` as context (T-045); then **"Comportamentul în campanie"** (T-046): the limits, then per election the evaluated units (party, convergence flag with its early → final deviations, herding ratio with its interval, each linking to the timeline), the count of units without an estimate by stored reason, the D-7 caveat and the thresholds' status; then **"Nota provizorie: ce a contat"**: the explanation (one line per stored code of `explanations.csv`), the sensitivity counts, the components in a disclosure; then, collapsed, the comparison with the other houses (the T-033 `ra` headline and chart, final-poll and campaign house effects, tests), and the poll list. The "Transparență" stat shows the stored M-5.3 share; the "Tipare în campanie" stat shows the flags among the evaluated units | `campaign_accuracy/poll_deviations.csv` (with the stored `side`), `house_summary.csv`, `verdicts.csv`, `common_miss.csv`; `bayes/bias.csv`, `bayes/house_election_error.csv`; `herding/ratios.csv`, `herding/settings.csv`, `convergence/flags.csv`, `convergence/settings.csv`; `trust/scores.csv`, `components.csv`, `explanations.csv`, `sensitivity.csv`, `settings.csv`; secondary: `relative/relative_accuracy.csv`, `relative/house_effects.csv`, `report/house_effects.csv` (equal weights), `report/he_stability.csv`, `m3/effects.csv`, `report/che_stability.csv`, `significance/z_scores.csv`, `significance/tests.csv`, `report/coverage.csv`, `prep/polls.csv` |
| Elections | `/alegeri/` | dates and house counts; a compact accuracy chart per election (one scale for all) | `report/rankings.csv` |
| One election | `/alegeri/<election_id>/` | the **common miss** as the conclusion; **every house's polls against the result over time**, one small chart per party with its common-miss line; then the accuracy chart (`mae_common`, M-2.8) with the closest and furthest house; then the target plot | `campaign_accuracy/poll_deviations.csv` (`side`), `common_miss.csv`; `relative/house_effects.csv` (`s`, `r`, `e`), `significance/z_scores.csv` (`se`, `z`), `report/rankings.csv` |
| Heatmap | `/efecte-de-casa/` → redirects to `/efecte-de-casa/campanie/` | — | — |
| Heatmap, all elections, campaign | `/efecte-de-casa/campanie/` | no pooled value for the campaign: the M-4.4 model uses the final poll of each (house, election), so the page says so and points to the per-election M-3.5 verdicts; the heatmap of each election one below the other, each with its conclusion; nothing is combined (T-045 Decision 5) | as below |
| Pooled final polls against the result | `/efecte-de-casa/finale/` | the count of (house, entity) rows whose 90% interval of `m̄` excludes zero and the largest; a house × entity grid of `m̄` with its interval, `P(sign)` and `b` (net of the common miss) as context; `γ` per election and entity in a disclosure; links to the per-election maps (T-045 Decision 4) | `bayes/bias.csv`, `bayes/election_miss.csv`, `bayes/diagnostics.csv` (`converged`) |
| Heatmap, one election | `/efecte-de-casa/campanie/<election_id>/`, `/efecte-de-casa/finale/<election_id>/` | count of clear campaign deviations and the largest one with its interval (campaign); the largest final-poll `he`, "no interval yet" (final) | `relative/house_effects.csv`, `report/he_stability.csv`, equal-weight `he`; `m3/effects.csv` (`che`, 90% interval, status) |
| Single finding, final polls | `/constatari/<pollster_id>/<entity_id>/<election_id>/finale/` | `he` with the sensitivity range; the **convergence flag** of the same unit (T-046) with its D-7 caveat | `relative/house_effects.csv`, `report/he_stability.csv`, `significance/z_scores.csv`; `convergence/flags.csv` |
| Single finding, campaign (the timeline) | `/constatari/<pollster_id>/<entity_id>/<election_id>/campanie/` | `che` with its 90% interval; "few polls" prefix; the two flag slots (convergence M-3.3, herding M-3.4) as a short tag and, under the chart, one block each: the flag ("tipar găsit") or "fără tipar", the early → final deviations or the ratio with its 90% interval, the notices, the caveats and the limits; a unit without an estimate reads "date insuficiente" with its stored reason | `m3/campaign.csv`, `m3/deviations.csv`, `m3/market.csv`, `m3/effects.csv`, `prep/rows.csv` (post-vote polls, result); `convergence/flags.csv`, `herding/ratios.csv` |
| How we measure | `/metodologie/` (T-051: a "Pe scurt" summary, then five parts, result first; anchors by M-ID, for example `#m-3-5`, `#m-2-1`, `#m-2-5`, `#m-3-3`, `#m-4-4`, `#m-5-2`, every M-ID a section covers, plus `#pe-scurt`, `#tabel`, `#greseala-comuna`, `#alegeri`, `#sensibilitate`, `#verification`, `#not-available`, `#data`) | one section per number and flag the site shows, each with its body, its limits ("Limite:") and links to the exact METHODOLOGY.md sections on the public repository; thresholds from `campaign_accuracy/settings.csv`, `convergence/settings.csv`, `herding/settings.csv` and `trust/settings.csv` | one worked example from `relative/house_effects.csv`; `trust/settings.csv` |
| Sources | `/surse/` (anchor `#doc-<document_id>`) | documents and verified polls | provenance files only |

`entity_id` includes the common "others" bucket `_others` of M-2.8, which has
no registry row; its path segment is `altii` (T-052, sharing.md §4.1).

### Key findings on the home page (T-035, result first)

Each is selected, counted or formatted from one build table; none is a new
metric, and none ranks houses across elections. They replace the T-033
findings 2–4 (campaign deviations from the other houses, the largest
final-poll house effect, the cross-election tests), which stay on the
heatmap and pollster pages as secondary context.

| # | Finding | Number | Uncertainty shown | Chart | Link |
|---|---|---|---|---|---|
| 1 | Were they all wrong together? (the common miss) | rows of `campaign_accuracy/common_miss.csv` with `common_verdict` `all_above`/`all_below`, out of the rows not `insufficient_data`; the sentence names the one with the largest `|mean_final_e|` | "interval de 90%", "certitudine scăzută" (3–4 houses) | one bar per shared miss: `mean_final_e` with its 90% interval | the election page |
| 2 | Verdict per party | count of `campaign_accuracy/verdicts.csv` rows `constant_above`/`constant_below`, out of the rows with a verdict other than `insufficient_data`; counts of `close`, `unclear`, `insufficient_data` | "interval de 90%", "puține sondaje" when a row has the `few_polls` notice, "certitudine scăzută" | unit grid, one square per house × party in the verdict colours | `/institute/` |
| 3 | Largest constant deviation | the constant verdict with the largest `|mean_w|`, in the ADR-0016 wording | "interval de 90%" with the interval | that house's polls for that party over time | the pollster page, election anchor |
| 4 | How far the final polls were from the result | min–max of `mae_common` over the per-election rows of `report/rankings.csv` | "fără interval încă" | the accuracy chart of each election, one scale | `/institute/` |

## Display rules

These compare a pipeline value with a threshold. None of them produces a new
figure.

| Rule | Source |
|---|---|
| A bar or heat cell is solid/coloured only when the 90% interval of `che` excludes zero | visual-language.md §6 |
| Final-poll `he` has no interval yet: light bar, dotted range across the sensitivity grid (`he_stability` min/max), uncoloured cell | T-030 (Follow-ups) |
| The equal-weight `he` is shown when it differs from the recency-weighted one by more than 2 pp | owner decision 2026-11-28 (fix 10) |
| A target-plot mark is hollow when `|z| ≤ 1.96`; its whisker is `e ± 1.96·se` | M-4.1 |
| A cross-election test counts as a clear deviation when `t_q` or `sign_q` < 0.05 | M-4.5 |
| No grade below 3 elections with a final poll; certainty low/medium/high at N < 3, < 6, ≥ 6 | M-5.2, ADR-0010; since T-045 read from `trust/scores.csv` (`grade`, `grade_status`, `certainty`, `provisional`), never recomputed |
| A grade letter is shown only with "provizorie" (stored `provisional`) and its certainty, inside a block marked `data-grade` and `data-share="off"`; houses with a grade are listed by stored `score`, then the others as "neclasat"; a component without a value or a house without a score shows "indisponibil" with the stored reason | ADR-0007, ADR-0010, owner decision OI-2 (T-045) |
| A pooled `m̄` cell is coloured only when its stored 90% interval excludes zero; dashed outline for `few_units` (one election); `P(sign)` is the stored probability of the side of the stored mean; `b` is shown as context (or "indisponibil" with the stored `b_status`); a row with no estimate shows "indisponibil" and its reason | M-4.4, M-5.1b, visual-language.md §6 (T-045) |
| A herding or convergence flag is shown only as stored (`flag`, `status`): "tipar găsit" (a tag with a solid border, no colour that reads as good or bad; "semnal" until T-051), "fără tipar", or "date insuficiente" with the stored `reason` in words (several reasons joined with `;`); a unit absent from the table, and the "others" bucket for herding, say so. The convergence flag is always followed by the D-7 caveat and the "thresholds not validated" note in the same block; a flag on "others" is marked as not entering the grade (T-042 Q-4); in a two-candidate round the two flags are mirror images; the herding ratio is shown with its 90% interval and the stored notices (`few_polls`, `market_noise_unknown`, sample size only) | M-3.3, M-3.4, ADR-0003 (T-046; decisions in the task Log) |
| Heat colour steps: **three per side**, at 2 and 5 pp (under 2, 2 to 5, 5 and over), using ramp steps 2, 3 and 5 of `tokens.css` | visual-language.md §5 (T-033) |
| Counts and "largest" selections of campaign deviations leave out the common "others" bucket; the heatmap still shows its cells | T-033 |
| In the pollster card's secondary section (T-035), the T-033 headline counts elections with `ra` < 0 (closer to the result than the other houses' median) out of the elections with an `ra`; `ra` is drawn as neutral grey bars, never blue/orange, because it is not a direction of deviation | ADR-0010, visual-language §3.1–3.2 (T-033) |
| Accuracy bars (`mae_common`) are light: no interval yet | T-033 |
| Fewer than 3 polls on a timeline: dots only | storyboard §5 |
| **Grid cell side** (T-035, stored since T-036): the colour is the stored `poll_deviations.side` (`above` / `below` / `close`); the pipeline sets it with abs(`e`) ≤ band as close (edges included), using `house_summary.band` of the unit, else `common_miss.band` of the same election and party (`poll_deviations.band`, `band_source`); an `ok` row with no stored side (no band) → value without colour (dashed outline), never "close". The site does not classify | M-3.5 "close" band and per-poll side; ADR-0016 |
| A poll row whose status is not `ok` (another ballot, published after the vote, no fieldwork date) keeps its values but no colour, with its reason; alternative scenarios (`not_headline`) are left out of the grid and counted under it; the common "Alții" column is never coloured (no verdict) | M-3.5 (T-035) |
| The "Media" row and the verdict lines take the colour of the stored `verdict`; the magnitude shown is `mean_w`; parties the house never named are listed in one line | M-3.5, ADR-0016 (T-035) |
| A constant verdict (`constant_above` / `constant_below`) with `|mean_w|` < 3 p.p. reads "a pus constant {partid} **puțin** mai sus / mai jos decât rezultatul"; at 3 p.p. and above, the ADR-0016 wording (`SOFT_VERDICT_PP` in `result_first.py`; wording only, the category is unchanged) | owner decision 2026-11-30 (T-035) |
| The election chart over time shows only rows with status `ok` (the polls that enter the verdict), one shared y scale per election, the common-miss band | M-3.5 (T-035) |

Phones (≤ 40rem) get a narrower variant of the wider new charts, so their
text stays legible at 375 px. The ↗ source button keeps its small size in the
line of text; an invisible 44 × 44 px pseudo-element gives it the touch
target of visual-language §10.

## The 12 decisions of T-030

| # | Fix | Where in the prototype |
|---|---|---|
| 1 | 28-day final window | every label comes from `MethodologyConfig.window_days`; timeline band; docs updated |
| 2 | Balanced lead on the card | `/institute/<id>/`: since T-035 (ADR-0016, ADR-0010 amended) the lead is accuracy against the result: headline "k din n" party verdicts, one line without a party; the T-033 `ra` headline, campaign deviations and tests move to the collapsed comparison with the other houses |
| 3 | Provisional grades, none below 3 elections | grade badge: "Fără notă încă" (N < 3) or, since T-045, the stored letter as "Notă provizorie X" with the certainty and "uz intern" |
| 4 | Polls published after the vote | poll lists (tag + sunken row), timeline (cross), never a final poll |
| 5 | Lower verification level | "verificare redusă" tag, dashed ring on marks, note under figures and on the market |
| 6 | Campaign houses | "Ce alegeri contează" list and note on the card |
| 7 | No "Date fictive" banner on real data | `fixtures` flag; the real build shows a neutral prototype bar |
| 8 | Desktop two-column layout | checked at 961 and 1280 px (two columns) and 375 px (one column, no horizontal overflow) |
| 9 | Every number links to its source; sources page | ↗ popovers on poll values and official results; `/surse/` |
| 10 | Recency-weighted market, equal-weight value when > 2 pp apart | card table and final-poll heatmap |
| 11 | No ranking across elections | leaderboard per election; the home page and the elections index show per-election values (a min–max range, never a mean or a rank across elections). Lifted **for the trust score only** (T-043, T-045): the provisional grades are listed across elections on `/institute/#nota`, internal |
| 12 | Stable routes keyed by registry IDs, no share buttons | T-032 scheme with ADR-0015 keywords in `routes.py`; no share UI |

## Not available yet

Shown as "indisponibil încă", never estimated: a pooled value for the campaign
(the M-4.4 model uses final polls), a confidence interval for the final-poll
house effect, and the right of reply (T-053). Since T-045 the grade (T-043),
the cross-election model (M-4.4, T-040) and the transparency share (M-5.3) are
shown; since T-046 the herding (M-3.4, T-041) and convergence (M-3.3, T-042)
flags too, with "date insuficiente" and the stored reason for every unit that
has no estimate (at the time of writing 5 of 62 herding and 6 of 70
convergence units are evaluable, all for one house). The mean error of
all houses per entity (the "shared miss") is now shown as the common miss of
M-3.5 (T-035).

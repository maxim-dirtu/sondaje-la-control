# Prototype dashboard (T-030, T-033, T-035)

**Tasks:** T-030 (prototype), T-033 (visual summaries, key findings, Romanian
routes), T-035 (result first, ADR-0016) · **Status:** internal prototype, for
owner review · **Related:**
ADR-0003, ADR-0008, ADR-0009, ADR-0010, ADR-0012, ADR-0013, ADR-0015,
ADR-0016, [storyboard.md](storyboard.md), [visual-language.md](visual-language.md),
[draft ADR: static site from build/](../decisions/draft-static-site-from-build.md)

**Result first (T-035, ADR-0016).** The screens that judge a house compare its
polls with the **official result** (METHODOLOGY M-3.5,
`build/campaign_accuracy/`). The comparison with the other houses (M-2.5,
M-3.2, the heatmap) stays, as secondary context in collapsed sections and on
the heatmap screens.

An internal, clickable prototype that shows the **real MVP results** with the
T-031 visual language. It is the **living design**: the static mock-ups in
[mockups/](mockups/index.html) (T-031) keep fictitious data, and since T-037
the peer-first ones are marked superseded by the result-first design. It is
not public: pages carry `noindex`, there are no
share buttons, and the Romanian copy is a draft for T-051.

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
| Pipeline output | `build/prep`, `build/errors`, `build/m3`, `build/relative`, `build/significance`, `build/report`, `build/campaign_accuracy` | The only source of figures. The site computes **no metric**. |
| Provenance | `data/polls/*/polls.csv` (`verified`, `document_id`), `archive_manifest.csv`, `inventory.csv`, `data/elections/*/results.csv` and `archive_manifest.csv` | Source links, verification level, sources page. Never typed by hand. |
| Registries | `data/registry/` | Names, colours, election dates. |
| Data layer | `src/sondaje/site/data.py`, `sources.py` | Loads, selects, joins. |
| View models | `src/sondaje/site/pages.py`, `result_first.py` (T-035) | Selects, sorts, counts and formats; applies the display rules below. |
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
încă", "fără notă încă") and a short meta line (T-033).

| Screen | Route | What it shows first | Figures (build table) |
|---|---|---|---|
| Home | `/` | conclusion (every poll against the result; constant verdicts; common miss), counts, **4 key findings** (big number, one line, uncertainty, mini chart, link), "not available yet" list | see *Key findings* below |
| Pollster index = leaderboard, per election | `/institute/` (election anchors `#<election_id>`) | the closest house at each election; per election an **accuracy chart**; the full table in a disclosure | `report/rankings.csv` (baseline, `n_elections`), `report/rank_stability.csv`, `errors/final_polls.csv` |
| Pollster card | `/institute/<pollster_id>/` (election sections `#<election_id>`, secondary `#comparatie`, polls `#poll-<poll_id>`) | **headline number** "k din n" (party verdicts that are a constant deviation from the result, out of those with a verdict), one line without a party; then per election: the **grid of every poll against the result**, one **verdict line per party**, the **final poll**; then, collapsed, the comparison with the other houses (the T-033 `ra` headline and chart, final-poll and campaign house effects, tests), and the poll list | `campaign_accuracy/poll_deviations.csv` (with the stored `side`), `house_summary.csv`, `verdicts.csv`, `common_miss.csv`; secondary: `relative/relative_accuracy.csv`, `relative/house_effects.csv`, `report/house_effects.csv` (equal weights), `report/he_stability.csv`, `m3/effects.csv`, `report/che_stability.csv`, `significance/z_scores.csv`, `significance/tests.csv`, `report/coverage.csv`, `prep/polls.csv` |
| Elections | `/alegeri/` | dates and house counts; a compact accuracy chart per election (one scale for all) | `report/rankings.csv` |
| One election | `/alegeri/<election_id>/` | the **common miss** as the conclusion; **every house's polls against the result over time**, one small chart per party with its common-miss line; then the accuracy chart (`mae_common`, M-2.8) with the closest and furthest house; then the target plot | `campaign_accuracy/poll_deviations.csv` (`side`), `common_miss.csv`; `relative/house_effects.csv` (`s`, `r`, `e`), `significance/z_scores.csv` (`se`, `z`), `report/rankings.csv` |
| Heatmap | `/efecte-de-casa/` → redirects to `/efecte-de-casa/campanie/` | — | — |
| Heatmap, all elections | `/efecte-de-casa/campanie/`, `/efecte-de-casa/finale/` | the pooled value is "not available yet" (M-4.4, T-040); the heatmap of each election one below the other, each with its conclusion; nothing is combined | as below |
| Heatmap, one election | `/efecte-de-casa/campanie/<election_id>/`, `/efecte-de-casa/finale/<election_id>/` | count of clear campaign deviations and the largest one with its interval (campaign); the largest final-poll `he`, "no interval yet" (final) | `relative/house_effects.csv`, `report/he_stability.csv`, equal-weight `he`; `m3/effects.csv` (`che`, 90% interval, status) |
| Single finding, final polls | `/constatari/<pollster_id>/<entity_id>/<election_id>/finale/` | `he` with the sensitivity range | `relative/house_effects.csv`, `report/he_stability.csv`, `significance/z_scores.csv` |
| Single finding, campaign (the timeline) | `/constatari/<pollster_id>/<entity_id>/<election_id>/campanie/` | `che` with its 90% interval; "few polls" prefix | `m3/campaign.csv`, `m3/deviations.csv`, `m3/market.csv`, `m3/effects.csv`, `prep/rows.csv` (post-vote polls, result) |
| How we measure | `/metodologie/` (anchors by M-ID: `#m-3-5`, `#m-2-1`, `#m-1-3`, `#m-2-5`, `#m-3-2`, `#m-4`, `#m-5-2`, `#m-1-7`, plus `#tabel`, `#greseala-comuna`, `#verification`, `#not-available`, `#data`) | the verdict rule (with its thresholds from `campaign_accuracy/settings.csv`), how to read the grid, the common miss; then the T-030 sections | one worked example from `relative/house_effects.csv` |
| Sources | `/surse/` (anchor `#doc-<document_id>`) | documents and verified polls | provenance files only |

`entity_id` includes the common "others" bucket `_others` of M-2.8, which has
no registry row.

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
| No grade below 3 elections with a final poll; certainty low/medium/high at N < 3, < 6, ≥ 6 | M-5.2, ADR-0010 |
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
| 3 | Provisional grades, none below 3 elections | grade badge: "Fără notă încă" (N < 3) or "provizorie: indisponibilă încă" (score not computed until T-043) |
| 4 | Polls published after the vote | poll lists (tag + sunken row), timeline (cross), never a final poll |
| 5 | Lower verification level | "verificare redusă" tag, dashed ring on marks, note under figures and on the market |
| 6 | Campaign houses | "Ce alegeri contează" list and note on the card |
| 7 | No "Date fictive" banner on real data | `fixtures` flag; the real build shows a neutral prototype bar |
| 8 | Desktop two-column layout | checked at 961 and 1280 px (two columns) and 375 px (one column, no horizontal overflow) |
| 9 | Every number links to its source; sources page | ↗ popovers on poll values and official results; `/surse/` |
| 10 | Recency-weighted market, equal-weight value when > 2 pp apart | card table and final-poll heatmap |
| 11 | No ranking across elections | leaderboard per election only; the home page and the elections index show per-election values (a min–max range, never a mean or a rank across elections) |
| 12 | Stable routes keyed by registry IDs, no share buttons | T-032 scheme with ADR-0015 keywords in `routes.py`; no share UI |

## Not available yet

Shown as "indisponibil încă", never estimated: the grade (T-043), the
cross-election model (M-4.4, T-040), herding (M-3.4, T-041), the convergence
flag (M-3.3, T-042), the transparency score (M-5.3), a confidence interval for
the final-poll house effect, and the right of reply (T-053). The mean error of
all houses per entity (the "shared miss") is now shown as the common miss of
M-3.5 (T-035).

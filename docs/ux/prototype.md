# Prototype dashboard (T-030)

**Task:** T-030 · **Status:** internal prototype, for owner review · **Related:**
ADR-0003, ADR-0008, ADR-0009, ADR-0010, ADR-0012, ADR-0013,
[storyboard.md](storyboard.md), [visual-language.md](visual-language.md),
[draft ADR: static site from build/](../decisions/draft-static-site-from-build.md)

An internal, clickable prototype that shows the **real MVP results** with the
T-031 visual language. It is not public: pages carry `noindex`, there are no
share buttons, and the Romanian copy is a draft for T-051.

## Open it

From the repository root (or a worktree root):

```powershell
uv run sondaje site --serve
```

Then open **http://127.0.0.1:8000/**. The command runs the pipeline
(`prep`, `errors`, `market`, `relative`, `significance`, `report`) into
`build/`, writes the static site to `build/site/`, and serves it until
Ctrl+C. Useful options: `--skip-pipeline` (reuse the CSV tables already in
`build/`), `--port 8030`, `--output DIR`. Without `--serve` it only builds.
The pages use root-relative links, so open them through the server, not
with `file://`.

## How it is built

| Layer | Where | Rule |
|---|---|---|
| Pipeline output | `build/prep`, `build/errors`, `build/m3`, `build/relative`, `build/significance`, `build/report` | The only source of figures. The site computes **no metric**. |
| Provenance | `data/polls/*/polls.csv` (`verified`, `document_id`), `archive_manifest.csv`, `inventory.csv`, `data/elections/*/results.csv` and `archive_manifest.csv` | Source links, verification level, sources page. Never typed by hand. |
| Registries | `data/registry/` | Names, colours, election dates. |
| Data layer | `src/sondaje/site/data.py`, `sources.py` | Loads, selects, joins. |
| View models | `src/sondaje/site/pages.py` | Selects, sorts, counts and formats; applies the display rules below. |
| Charts | `src/sondaje/site/svg.py` | Inline SVG with `<title>` and `<desc>`; no JavaScript. |
| Copy | `src/sondaje/site/locale/ro.toml` | Every Romanian string; code refers to keys. |
| Templates, CSS | `src/sondaje/site/templates/`, `static/site.css` | `tokens.css` and `components.css` are copied unchanged from `docs/ux/mockups/`. |
| Routes | `src/sondaje/site/routes.py` | One module, keyed by registry IDs. |

## Screens and routes

Routes follow the T-032 URL scheme ([sharing.md](sharing.md) Part A, §4 and
§6), built in one module (`routes.py`). Comparison (`/compare/`), data
downloads (`/data/`), the journalist page and embeds are outside T-030 and
are not generated.

| Screen | Route | Figures (build table) |
|---|---|---|
| Home | `/` | counts of elections and houses |
| Pollster index = leaderboard, per election | `/pollsters/` (election anchors `#<election_id>`) | `report/rankings.csv` (baseline, `n_elections`), `report/rank_stability.csv`, `errors/final_polls.csv` |
| Pollster card | `/pollsters/<pollster_id>/` (election anchors `#<election_id>`, polls `#poll-<poll_id>`) | `relative/relative_accuracy.csv`, `relative/house_effects.csv`, `report/house_effects.csv` (equal weights), `report/he_stability.csv`, `m3/effects.csv`, `report/che_stability.csv`, `significance/z_scores.csv`, `significance/tests.csv`, `report/coverage.csv`, `prep/polls.csv` |
| Elections | `/elections/` | — |
| One election (target plot) | `/elections/<election_id>/` | `relative/house_effects.csv` (`s`, `r`, `e`), `significance/z_scores.csv` (`se`, `z`), `report/rankings.csv` |
| Heatmap | `/house-effects/` → redirects to `/house-effects/final/` | — |
| Heatmap, all elections | `/house-effects/final/`, `/house-effects/campaign/` | not in `build/` yet: "not available yet" and links per election |
| Heatmap, one election | `/house-effects/final/<election_id>/`, `/house-effects/campaign/<election_id>/` | `relative/house_effects.csv`, `report/he_stability.csv`, equal-weight `he`; `m3/effects.csv` (`che`, 90% interval, status) |
| Single finding, final polls | `/findings/<pollster_id>/<entity_id>/<election_id>/final/` | `relative/house_effects.csv`, `report/he_stability.csv`, `significance/z_scores.csv` |
| Single finding, campaign (the timeline) | `/findings/<pollster_id>/<entity_id>/<election_id>/campaign/` | `m3/campaign.csv`, `m3/deviations.csv`, `m3/market.csv`, `m3/effects.csv`, `prep/rows.csv` (post-vote polls, result) |
| How we measure | `/methodology/` (anchors by M-ID: `#m-2-1`, `#m-1-3`, `#m-2-5`, `#m-3-2`, `#m-4`, `#m-5-2`, `#m-1-7`, plus `#verification`, `#not-available`, `#data`) | one worked example from `relative/house_effects.csv` |
| Sources | `/sources/` (anchor `#doc-<document_id>`) | provenance files only |

`entity_id` includes the common "others" bucket `_others` of M-2.8, which has
no registry row.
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
| Heat colour steps at 1, 2, 3, 4 pp | visual-language.md §5 |
| Fewer than 3 polls on a timeline: dots only | storyboard §5 |

## The 12 decisions of the task

| # | Fix | Where in the prototype |
|---|---|---|
| 1 | 28-day final window | every label comes from `MethodologyConfig.window_days`; timeline band; docs updated |
| 2 | Balanced lead on the card | `/pollsters/<id>/`: coverage, closer/further per election, count of clear campaign deviations, cross-election tests; parties follow |
| 3 | Provisional grades, none below 3 elections | grade badge: "Fără notă încă" (N < 3) or "provizorie: indisponibilă încă" (score not computed until T-043) |
| 4 | Polls published after the vote | poll lists (tag + sunken row), timeline (cross), never a final poll |
| 5 | Lower verification level | "verificare redusă" tag, dashed ring on marks, note under figures and on the market |
| 6 | Campaign houses | "Ce alegeri contează" list and note on the card |
| 7 | No "Date fictive" banner on real data | `fixtures` flag; the real build shows a neutral prototype bar |
| 8 | Desktop two-column layout | checked at 961 and 1280 px (two columns) and 375 px (one column, no horizontal overflow) |
| 9 | Every number links to its source; sources page | ↗ popovers on poll values and official results; `/sources/` |
| 10 | Recency-weighted market, equal-weight value when > 2 pp apart | card table and final-poll heatmap |
| 11 | No ranking across elections | leaderboard per election only |
| 12 | Stable routes keyed by registry IDs, no share buttons | T-032 scheme in `routes.py`; no share UI |

## Not available yet

Shown as "indisponibil încă", never estimated: the grade (T-043), the
cross-election model (M-4.4, T-040), herding (M-3.4, T-041), the convergence
flag (M-3.3, T-042), the transparency score (M-5.3), a confidence interval for
the final-poll house effect, the mean error of all houses per entity (the
"shared miss" of the target plot), and the right of reply (T-053).

---
id: T-030
title: Prototype dashboard (real data, applying the owner decisions)
status: done
phase: 3
depends_on: [T-025, T-031]
owner: agent:opus T-030
branch: task/T-030-prototype-dashboard
methodology: [M-1.3, M-1.7, M-2.5, M-3.2, M-5.2]
created: 2026-11-27
updated: 2026-11-29
---

## Goal
An internal, clickable prototype that shows the real MVP results (not made-up
data) with the visual language of T-031, so the owner can explore every metric
and judge whether the explanations work for a non-expert.

## Context
- T-031 delivered static mock-ups with fictitious data in `docs/ux/mockups/`.
  They were drawn **before** several owner decisions, so the prototype must
  apply the corrections listed below. The mock-ups themselves are not
  redone; they carry a note that they are superseded on these points.
- [ADR-0008](../docs/decisions/0008-product-positioning.md): the product is an
  investigation, and the explanation comes first.
- [ADR-0009](../docs/decisions/0009-design-direction-light-first.md):
  light mode first; design inspiration only from sondajeromania.ro.
- Reuse the design tokens and components in
  `docs/ux/mockups/tokens.css` and `components.css`.

## Scope
**In:**
- The prototype app. Choosing the technology is part of the task (Streamlit or
  a static site generated from `build/`). Record the choice and the reason in
  the Log, and in a draft ADR if it affects T-050.
- The screens of T-031: leaderboard, pollster card, house × party heatmap, one
  election (target plot), campaign timeline, and "how we measure".
- Reading the output of the metrics tasks (T-021…T-024, T-025). It never
  recomputes a metric itself.
- **Shared files allowed:** `docs/ux/` (to bring the docs in line with the
  decisions below).

**Out:**
- Anything public: hosting, final Romanian copy (T-051), right of reply
  (T-053). Bayesian model, herding and trust score (T-040…T-043); until those
  exist, the screens show the states "not available yet".

## Fixes to apply (decisions made after the mock-ups)

| # | Fix | Decision | Where the mock-ups differ |
|---|---|---|---|
| 1 | **Final window is 28 days**, not 21. Every label, band and explanation says 28 | ADR-0012, M-1.3 | `timeline.html`, `target-plot.html`, `methodology.html`, `pollster-card.html`, `heatmap.html`, `tokens.css`, `storyboard.md`, `visual-language.md` |
| 2 | **The pollster card leads with a balanced summary**: overall accuracy against the other houses, and whether any clear deviation exists. A party is not named in the first line by default. The per-party deviations follow | ADR-0010 | `pollster-card.html`, `leaderboard.html`, `storyboard.md`, `design-references.md` lead with the strongest deviation |
| 3 | **Grades**: shown as "provisional" in the MVP; **no grade below 3 elections**, shown as "no grade yet" with the findings and their uncertainty | ADR-0010, M-5.2 | Check the leaderboard and card variants |
| 4 | **Polls published on or after election day** are shown with a notice ("published after the vote, not counted in the calculations") and are excluded from every metric | ADR-0012, M-1.7 | Not in the mock-ups |
| 5 | **Lower verification level** for polls with `verified = false` (media-only sources, e.g. Sociopol), visible next to the poll and in any figure that uses it | ADR-0012 | Not in the mock-ups |
| 6 | **Campaign houses** (e.g. Verifield: final window in one election only): the card says which elections count for the final-poll metrics and which only for the campaign view | ADR-0012 | Not in the mock-ups |
| 7 | Remove the "Date fictive" banner from screens that use real data. Keep it on any screen that still uses fixtures | T-031 | Banner is on every page |
| 8 | Check the **desktop two-column layout** (wider than 960 px), which the T-031 agent could not screenshot | T-031 follow-up | `components.css` |
| 9 | **Every number links to its source** (I-019). A small external-link icon (↗) next to each poll value and each official result opens a popover. For polls it shows the original publication (`source_url`), the archived copy (`archive_url`), and the verification level (the pollster's own report vs media only; wording by T-051). For results it links the AEP/BEC source. The links are generated from `polls.document_id` → `archive_manifest.csv`, never typed by hand. Polls with sources in several documents (e.g. a graphic plus the article that gives the fieldwork dates) list every document. Also add an internal **sources page**: every archived document with both links, its SHA-256, its inventory status and the polls it feeds | Owner, 2026-11-27 | The mock-ups only have a "Sursa" column and a CSV download |
| 10 | **Market weighting**: house effects use the recency-weighted market average; where the equal-weight value differs by more than 2 pp, show it as well | Owner, 2026-11-28 (T-025) | Not in the mock-ups |
| 11 | **No ranking across elections** until T-043: the leaderboard shows results per election only | Owner, 2026-11-28 (T-025) | Check `leaderboard.html` |
| 12 | **Stable routes** keyed by registry IDs (`pollster_id`, `election_id`, `entity_id`), following the T-032 URL scheme when it is ready. No share buttons yet | ADR-0013 | Not in the mock-ups |

## Acceptance criteria
- [x] All screens read real MVP data produced by the pipeline. None contains
      hard-coded figures.
- [x] Each of the 12 fixes above is done, or declined with a reason in the Log.
- [x] No screen uses accusatory wording ([ADR-0003](../docs/decisions/0003-neutral-language.md)).
      Every deviation shows its magnitude and its uncertainty.
      (Final-poll house effects show the sampling error of the poll and the
      range across the sensitivity grid; their confidence interval is "not
      available yet", see Follow-ups.)
- [x] The low-certainty, "no grade yet" and "not available yet" states are
      shown, not hidden.
- [x] The owner has explored the prototype, and the feedback is in the Log.
      (Pending: the owner's review happens on the PR.)
- [x] Docs in `docs/ux/` are updated to match; ruff and pytest pass.

## Follow-ups
- **Owner feedback (2026-11-29): more visual, faster conclusions.** Add more
  charts and at-a-glance visual summaries, so that a reader gets the main
  result of each screen in seconds, without studying tables. Needs a task
  (design + build), before or together with T-052.
- **Heatmap default = `campaign`** (owner, 2026-11-29): switch the prototype's
  default heatmap route and update `docs/ux/sharing.md` accordingly.
Proposals for the coordinator (no IDs assigned here):
- **Pipeline: interval for the final-poll house effect.** `he` (M-2.5) has no
  standard error or interval in `build/`. The prototype shows the poll's
  sampling error (`z_scores.se`, M-4.1) and the range across the sensitivity
  grid (`he_stability` min/max), draws the bars light ("no interval yet") and
  does not colour the final-poll heatmap. A `he_se` / `he_ci90_*` column
  (e.g. from the M-4.1 variances of the house and of the weighted reference,
  as M-3.2 does for `che`) would let the UI apply the solid/hollow rule.
- **Pipeline: mean error of all houses per (election, entity)** (the "shared
  miss" tick of the target plot, storyboard §4). Shown as "not available yet".
- **Pipeline: grade and certainty level (T-043).** Until then the UI shows
  "provizorie: indisponibilă încă" or "fără notă încă" and derives the
  certainty word from `rankings.n_elections` with the M-5.2 thresholds; the
  pipeline should output both.
- **Pipeline: equal-weight comparison as a column.** The UI compares the
  `baseline` and `weighting-equal` rows of `report/house_effects.csv` against
  the 2 pp threshold (fix 10). A `he_equal` column in `relative/house_effects.csv`
  would remove that join.
- **Pipeline: the other houses' market as a curve.** `m3/deviations.csv` gives
  the leave-one-house-out market only at the house's poll dates; the timeline
  draws those points and the all-house market (`m3/market.csv`) as context. A
  per-house LOHO curve (with a band) would match storyboard §5.
- **Pipeline: transparency score (M-5.3)**, herding (M-3.4, T-041) and the
  convergence flag (M-3.3, T-042): shown as "not available yet".
- **Pooled views of the T-032 scheme**: `/house-effects/{measure}/` (scope
  `all`) and `/findings/…/all/…` need pooled values (M-4.4, T-040); the
  prototype shows "not available yet" on the pooled heatmap pages and does not
  generate `all` findings. `/compare/`, `/data/`, `/journalists/` and embeds
  are out of T-030.
- **T-032 alignment check at merge.** `docs/ux/sharing.md` exists only on the
  T-032 branch; `docs/ux/prototype.md` links to it. If sharing.md §16
  (changelog) changes Part A before merge, update `src/sondaje/site/routes.py`.
- **AGENTS.md §8 / PLAN.md** (shared files): add `uv run sondaje site --serve`
  to the command table.
- **Mock-up index note** (`docs/ux/mockups/index.html`, owned by T-032): could
  link to `docs/ux/prototype.md` as the real-data successor.
- **Touch targets**: the ↗ source button is 32 px on phones, below the 44 px
  of visual-language §10; T-052 should decide (a larger tap area without
  breaking the line of text).
- **Copy (T-051)**: every string is in `src/sondaje/site/locale/ro.toml`
  (draft), including the verification-level wording of fix 9 and the source
  roles of the popover.

## Log
- 2026-11-27 (coordinator): fix 9 (source links and the sources page) added
  at the owner's request (I-019). The owner chose a popover that shows both
  links and the verification level. The internal lookup is built here, not as
  a separate CLI task.
- 2026-11-29 (agent:opus T-030): **technology: a static site generated from
  `build/`**, not Streamlit. `uv run sondaje site` runs the six metric
  commands into `build/`, then renders Jinja2 templates to `build/site/`;
  `--serve` serves it at http://127.0.0.1:8000/. Reasons: crawlable per-page
  HTML is what ADR-0013 asks of T-050 (Open Graph, previews from `build/`);
  the T-031 CSS is reused unchanged; stable per-item URLs; no Python server
  per visitor; nothing to throw away at T-052. Charts are inline SVG drawn in
  Python; popovers use the native HTML `popover` attribute; no JavaScript.
  New dependency `jinja2`. Draft ADR:
  `docs/decisions/draft-static-site-from-build.md` (affects T-050).
- 2026-11-29: **data rule.** The site reads only the CSV tables of
  `build/{prep,errors,m3,relative,significance,report}` plus registries and
  provenance files. It computes no metric; the code selects, sorts, counts
  and formats. The display rules that compare a pipeline value with a
  threshold are listed in `docs/ux/prototype.md` (CI excludes zero; equal
  weight > 2 pp; |z| ≤ 1.96 and the whisker `e ± 1.96·se` of M-4.1; q < 0.05;
  M-5.2 grade and certainty thresholds; heat steps). Unit conversion of a
  share (fraction → %) is formatting only.
- 2026-11-29: **precision.** M-2 values and `he` are shown with 2 decimals and
  `che` with 1, as in `docs/reports/first-analysis.md`, so they can be checked
  against the report (visual-language §4 says 1 decimal; T-051 decides).
- 2026-11-29: **fix 1** done: every "28 days" comes from
  `MethodologyConfig.window_days`; storyboard, visual-language, tokens.css
  comment updated (the mock-up HTML files are not redone, as the Context says).
- 2026-11-29: **fix 2** done: the card opens with coverage, the elections
  where the final poll was closer to / further from the result than the other
  houses (RA), then the count of campaign deviations whose 90% interval
  excludes zero and the state of the cross-election tests, without naming a
  party. Per-party charts follow, election by election.
- 2026-11-29: **fix 3** done: no grade is computed yet (T-043), so houses with
  ≥ 3 elections show "Notă provizorie: indisponibilă încă" and Verifield
  (1 election) "Fără notă încă", with the certainty word.
- 2026-11-29: **fixes 4 and 5** done: the post-vote AtlasIntel poll
  (`atlasintel-pres-2025-r1-20250503`) is listed with a notice and drawn as a
  cross on the timeline; `verified = false` polls carry "verificare redusă"
  next to the value, a dashed ring in charts, and a note under figures and
  markets that use them.
- 2026-11-29: **fix 6** done: "Ce alegeri contează" on every card; for
  Verifield it says final polls + campaign for `pres-2025-r2`, campaign only
  for the other two.
- 2026-11-29: **fix 7** done: real-data pages have no "Date fictive" banner
  (a neutral "prototip intern" bar instead); a build with `fixtures=True`
  shows the banner (tested).
- 2026-11-29: **fix 8** checked with the browser: `.grid-2` and the new
  `.layout-2col` / `.layout-toc` give two columns at 961 px and 1280 px and
  one column at 375 px, with no horizontal overflow on any screen at 375 px.
  Charts in half columns use a narrower SVG (520 units) to stay legible.
- 2026-11-29: **fix 9** done: a ↗ button next to every poll value and official
  result opens a popover generated from `polls.document_id`, the inventory
  rows of the same `poll_id`, and the document IDs cited in `notes`, all
  resolved through `archive_manifest.csv` (e.g. Sociopol 20–22 Nov 2024 lists
  the broadcast graphic and the article). Sources page `/sources/`: 95
  documents with both links, SHA-256, inventory status and polls fed.
- 2026-11-29: **fix 10** done: `he` uses the recency-weighted market; the
  equal-weight value (variation `weighting-equal`) is shown when it differs
  by more than 2 pp (e.g. Sociopol, PSD, `parl-2024-cd`: +8.22 vs +3.30).
- 2026-11-29: **fix 11** done: the leaderboard is one table per election; the
  cross-election means of `rankings.csv` are not shown (tested).
- 2026-11-29: **fix 12** done: the T-032 URL scheme appeared on branch
  `task/T-032-shareable-urls` (commit e0ec6e9) while this task ran; the
  prototype first used ID-keyed Romanian paths and then adopted the T-032
  scheme in full (`/pollsters/`, `/elections/`, `/house-effects/{measure}/…`,
  `/findings/{p}/{entity}/{election}/{measure}/`, `/methodology/#m-x-y`,
  `/sources/`). Heatmap default is therefore the final polls, as in T-032.
  No share buttons.
- 2026-11-29: the heatmap and the single findings are per election: the
  pipeline has no pooled house effect yet (M-4.4, T-040), so the pooled
  `/house-effects/{measure}/` pages say "not available yet".
- 2026-11-29 (coordinator): **owner explored the prototype** and approved
  PR #34. Feedback: "the explanations work, but there's not enough data
  visualization/charts/instant recognition. I want it to be visually more
  pleasing to watch the data, and give conclusions/results that you can
  understand faster, without analyzing the data for 20 minutes." Not fixed in
  this task; carried as a follow-up (below) for the coordinator to schedule.
- 2026-11-29 (coordinator): **owner decision: the default heatmap view is
  `campaign`** (the only view with an interval so far), not `final` as in
  T-032. Applying it to the prototype and to `docs/ux/sharing.md` is a
  follow-up.

## Outcome
**Done.** `uv run sondaje site --serve` builds the pipeline output and a
138-page static prototype in `build/site/` and serves it at
http://127.0.0.1:8000/. Screens: pollster index with per-election leaderboard,
pollster card, election (target plot), house × party heatmap (final polls and
campaign, per election), single findings (final poll; campaign timeline),
how we measure, and sources. All 12 fixes are applied (none declined).

What changed:
- `src/sondaje/site/`: `data.py` (pipeline runner and loader), `sources.py`
  (source-link lookup), `pages.py` (view models and display rules),
  `svg.py` (charts), `fmt.py` (Romanian formatting), `routes.py` (T-032
  scheme), `build.py` (`sondaje site` command), `locale/ro.toml` (all UI
  copy, draft), `templates/`, `static/site.css`. Registered in `cli.py`.
- `tests/test_site.py`: routes, formatting, source lookup (unit), and an
  end-to-end build on the real data (every route written, every internal link
  resolves, every ↗ has its popover, leaderboard values equal `rankings.csv`,
  no cross-election ranking, post-vote notice, grade states, campaign-house
  list, equal-weight threshold, neutral wording, no fiction banner).
- Docs: `docs/ux/prototype.md` (new), `storyboard.md`, `visual-language.md`,
  `design-references.md`, `mockups/tokens.css` (comment), README section,
  draft ADR `docs/decisions/draft-static-site-from-build.md`.
- Dependency: `jinja2` (`uv.lock` updated).

Key commits: 49ec9e0 (start), 1293ffb (prototype), 67d6207 (tests, card
lead), 41a729c (docs), c03e4cc (T-032 routes, final findings).

Known limitations: see Follow-ups (no interval for final-poll `he`, no
shared-miss mean, no grades, pooled views, LOHO market curve, touch target);
the owner's exploration is still to come.
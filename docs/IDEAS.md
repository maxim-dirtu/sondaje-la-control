# Idea Log

Ideas are captured here before they become decisions or tasks. IDs are stable.
Only the coordinator adds new IDs. Agents propose ideas in their task's
*Follow-ups* section.

**Status:** `captured` → `planned` (linked to T-/ADR-) → `done` | `rejected` (with reason)

| ID | Idea | Status | Links |
|---|---|---|---|
| I-001 | Rate pollsters on accuracy vs. actual results | planned | M-2, T-021, T-022 |
| I-002 | Detect systematic lean toward/against specific parties, separated from industry-wide misses | planned | M-2.5, M-4, T-022, T-040 |
| I-003 | Single trust score (0–100, A–F) with a certainty level | planned | M-5, T-043 |
| I-004 | Campaign-long house effect, not just final polls | planned | M-3.2, T-023 |
| I-005 | "Convergence" flag: lean during campaign, alignment just before the vote | planned | M-3.3, T-042 |
| I-006 | Herding detection (polls too stable for their sample size) | planned | M-3.4, T-041 |
| I-007 | "Adjusted poll": correct a new poll using the house's historical bias | planned | M-6, T-060 |
| I-008 | Transparency score (sample size, mode, wording, sponsor published?) | planned | M-5.3, T-005 |
| I-009 | Flag party-commissioned polls | planned | M-5.1d, T-005 |
| I-010 | Right of reply for pollsters before publishing ratings | planned | T-053 |
| I-011 | Compare polls to the domestic result (exclude diaspora) by default | planned | M-1.4 |
| I-012 | Visuals: diverging bar per party, house × party heatmap, target plot per election, timeline vs. market | planned | T-030, T-052 |
| I-013 | Reference market built from the toplines of *all* houses (index-level verification), so that house effects for the MVP houses don't depend on only 2–4 peers | captured | M-2.5, M-3.1, ADR-0007 |
| I-014 | Extract crosstabs (age, region, education…) from the archived reports | captured | ADR-0007 |
| I-015 | Automated discovery and extraction of polls (RSS, LLM-assisted, human-verified) to scale beyond the MVP | captured | T-065 |
| I-016 | Track a lean toward a *party* across election types by linking presidential candidates to the parties that supported them | planned | T-004 |
| I-017 | Scrape sondajeromania.ro (polls, linked documents, pollster pages) as a discovery source when scaling beyond the MVP. Check its terms/robots first, give attribution, and still verify every value against the original | captured | T-065, ADR-0007 |
| I-018 | Take design inspiration from sondajeromania.ro (visual design, design system, UX, light mode). Design only: none of its product logic or mechanisms | planned | ADR-0008, ADR-0009, T-031 |
| I-019 | Every number links to its source. An external-link icon (↗) next to each poll or result value opens the original publication, its archived copy (Web Archive), and the verification level. An internal sources page gives the team a fast lookup of every archived document. Links are generated from `polls.document_id` → `archive_manifest.csv`, never typed by hand | planned | T-030 (fix 9), T-052, ADR-0007, DATA_MODEL §5 |
| I-020 | Share-ready pages: a stable URL for every pollster, election, comparison and single finding, with page-specific social previews (Open Graph, 1200×630 image) and share actions (share menu, Facebook, WhatsApp, X, copy link) | planned | ADR-0013, T-032, T-055 |
| I-021 | "Share this finding": a generated image of one finding that keeps its uncertainty, provisional label and link back | planned | ADR-0013, T-032, T-055 |
| I-022 | Journalist toolkit: PNG/SVG and CSV exports with attribution first, interactive embeds later | planned | ADR-0013, ADR-0014, T-032, T-056 |
| I-023 | A "Pentru jurnaliști" page: how to cite, embed and download, the reuse terms (CC BY 4.0), the methodology, and a corrections/versioning policy | planned | ADR-0014, T-057 |
| I-024 | Measure shares and reuse (share clicks, downloads, embed copies, referrals). Method decided (PLAN Q6, 2026-12-02): host-level aggregate counts only, with no script and no cookies; share clicks are not counted | planned | ADR-0013, T-050, T-058 |
| I-025 | Outreach to journalists and publishers with curated example charts | captured | owner (not a task) |

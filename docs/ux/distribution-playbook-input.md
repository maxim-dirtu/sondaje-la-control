# Organic Distribution & Journalistic Reuse Playbook

> **Input, not a spec.** This is the owner's brainstorm (written with another LLM, 2026-11-29), kept for reference. It was written for "polling stations"; this project rates pollsters. What was adopted, and how, is in [ADR-0013](../decisions/0013-distribution-and-reuse.md) and [ADR-0014](../decisions/0014-licenses.md); where they differ, the ADRs win.
_UX and implementation guidance for polling-station accuracy analysis platform_

## 1. Purpose and product strategy

- This playbook defines requirements for integrating sharing, reusable visualizations, and journalist-oriented tools into the platform during UX and product implementation.
- The platform should not only be a destination for exploring polling-station accuracy. It should make its findings easy to share socially and easy for journalists, bloggers, researchers, and other publishers to reuse in their own work.
- Two primary growth channels:
• Public sharing: visitors share specific findings, comparisons, charts, stations, districts, or elections to Facebook and other channels with a meaningful preview and their own commentary.
• Editorial reuse: journalists and publishers use platform charts, graphics, datasets, and links in articles, blog posts, explainers, and analysis.
- Design for discovery and reuse without compromising methodological clarity, data integrity, accessibility, performance, or user trust.

## 2. Guiding principles

- Share the exact thing the user is looking at—not just the homepage.
- Make sharing a one- or two-action task. Do not require screenshots, cropping, or manual explanation.
- Make journalistic reuse frictionless: embed, export, download, cite, and link.
- Attribution and methodology should travel with content wherever practical.
- Reuse existing architecture and design system. Avoid broad rewrites or introducing a new framework solely for these features.
- Treat findings carefully. Avoid sensational framing, implying fraud, misconduct, or intent from a statistical deviation alone.
- Mobile-first: shared pages and embed previews must work well on mobile and social platforms.
- Provide accessible alternatives to charts (summaries, data tables, labels, keyboard access).

## 3. Feature scope and priorities

- Priority P0 — share-ready pages and previews: stable, unique URLs; Open Graph metadata; social preview images; Facebook share action; copy-link action; page-specific preview text; share image fallback.
- Priority P1 — journalist toolkit: responsive embeddable charts; embed code; downloadable PNG/SVG where technically suitable; CSV/data export where permitted; attribution and source/methodology links.
- Priority P2 — editorial infrastructure: journalist landing page; methodology and data-source documentation; last-updated information; stable identifiers and URLs; corrections/versioning policy where applicable.
- Priority P3 — outreach support: curated example visualizations, editorial-use terms, and a contact/help route. Outreach itself is outside this UX build unless separately assigned.

## 4. Public sharing UX requirements

- Provide share controls on meaningful shareable entities: individual polling stations, station comparisons, district/region analyses, election pages, rankings, and individual visualizations. Avoid cluttering every minor UI element.
- Recommended actions: Share (native share sheet when available), Facebook share, Copy link. WhatsApp may be included if consistent with product goals; additional networks are optional.
- Sharing must preserve state when relevant. A comparison URL should encode or reference the selected stations and comparison settings; reopening it should recreate the same comparison.
- Do not make the user share the homepage when they are sharing a specific finding.
- Show clear success feedback after copying. If a native share API is unavailable, fall back to copy-link and platform-specific share links where feasible.
- Allow users to optionally add their own commentary in the external platform; do not prefill claims that overstate what the metric establishes.

## 5. Open Graph / social preview requirements

- Every public shareable URL should return crawlable, server-rendered metadata where required by the platform. Avoid relying exclusively on client-side JavaScript for metadata because social crawlers may not execute it.
- Metadata should include page-specific title, description, canonical URL, content type, and preview image. Use Open Graph and relevant Twitter/X card metadata as appropriate.
- Preview imagery should be generated or selected contextually: station pages show a concise station-specific metric or key chart; comparisons show the compared entities and meaningful result; district/region pages show their summary; rankings show a ranking context; election pages show the election identity and relevant summary.
- Use a consistent brand treatment, legible typography, strong contrast, and a clean layout. Avoid tiny charts, dense tables, misleading scales, or excessive decorative elements in social images.
- Create fallback OG metadata and image for any page where custom imagery is unavailable. Use a predictable image aspect ratio compatible with major social previews (commonly 1200×630) and verify rendering/caching.
- Do not expose private, unreviewed, or non-public data through social preview endpoints. Social images and metadata must reflect only the public page's permitted content.

## 6. Share image / share package

- Provide a Share this finding action where a user has reached a meaningful finding or visualization.
- Where feasible, offer a generated share graphic that summarizes the finding and contains the platform brand, a concise descriptive title, the relevant visualization or key statistic, and a short source/site mark or URL.
- Offer download image (PNG; SVG if appropriate) and copy link. Consider a prewritten neutral caption as optional convenience, editable by the user.
- Share graphics should avoid loaded or accusatory language. Labels should describe the measured comparison accurately and should not imply electoral fraud, deliberate manipulation, or causation unless independently substantiated.
- Keep the graphic readable on common social-feed display sizes. Provide a standard image version and a high-resolution download if practical.

## 7. Journalist / publisher toolkit

- Create an obvious Embed or Use in article action for suitable visualizations, not for every UI component.
- Embeds should have dedicated, stable URLs (for example /embed/chart/{stable-id}) that render only the visualization and necessary attribution, with no full site navigation or unrelated UI.
- Embed code should use a responsive iframe or another supported embedding mechanism. Include reasonable default dimensions, lazy loading, a descriptive title/accessibility label, and safe iframe attributes. The embed host should control sizing and allow responsive behavior.
- Embed behavior: provide a responsive visualization; optional interaction only when useful; clear source/credit; link back to the full interactive view; methodology/source link; data update date or relevant timestamp.
- Provide a copy-embed-code action and a preview. Validate the code in common CMS/editor environments and mobile widths.
- Embeds should not require login for public charts. Do not embed private, unpublished, or restricted data. Consider restrictive embed policies and rate limiting.
- Allow a chart to be embedded as a static or interactive visualization where possible. If a chart cannot be safely or reliably embedded, provide an alternative graphic export and link.

## 8. Export and data reuse

- For eligible charts, offer publication-ready exports: PNG (baseline requirement) and SVG (when rendering/library supports clean SVG).
- Offer CSV export for underlying data when allowed and useful. Exported data should include column headers, units/definitions, election/area context, and source/methodology references where feasible.
- Exported graphics should include a discreet attribution footer or a source/credit line that can be enabled/disabled only if the editorial license permits it. Default to attribution included.
- Provide a short, copyable attribution string and a canonical link to the original visualization.
- Maintain consistency between on-screen data, embeds, exported images, and CSV. They must use the same validated source data and metric calculations; avoid separately hardcoded values.

## 9. Journalist landing page

- Create a dedicated 'For journalists' or 'Media & data reuse' page linked from a discoverable location (footer and/or main navigation, depending on site structure).
- Explain at a glance: free editorial-use options; how to embed; download graphics; access datasets; cite the platform; find methodology and data sources; contact/report an issue.
- Do not promise unrestricted rights before the platform's license/terms are decided. State clear reuse conditions and restrictions for commercial use, redistribution, modification, attribution, and third-party material.
- Provide a small curated set of exemplary charts and a simple quick-start flow for editors who may not be technical.

## 10. Trust, methodology, and responsible presentation

- Every reusable visualization must make the metric understandable. Include or link a concise definition of 'accuracy' and the comparison baseline/reference used.
- Include election name, geographic context, relevant data-source information, and last-updated date where applicable.
- Provide a methodology page and attach a methodology link to station pages, comparisons, embeds, and exports.
- Make clear that a statistical difference or deviation is not, by itself, evidence of fraud, wrongdoing, or intent. Use neutral titles, labels, and captions.
- Document missing-data treatment, uncertainty or limitations, calculation method, and whether values are official, derived, estimated, or provisional.
- Keep stable citations/URLs so articles can link to the exact analysis they used. Establish a corrections/update process if the underlying data or methodology changes.

## 11. Technical considerations (implementation-agnostic)

- Stable routes: ensure each shareable page and comparison has a stable, canonical URL. Avoid URLs dependent only on temporary UI state.
- Metadata: generate page-specific Open Graph metadata server-side or in the platform's server-rendering layer; verify crawler compatibility.
- OG images: generate from validated page data, use caching and predictable dimensions, and ensure image endpoints are publicly fetchable by social crawlers. Handle missing/invalid entities with fallback images.
- Embeds: create a dedicated public embed route; validate requested chart/entity IDs; avoid exposing server secrets or internal APIs; set appropriate content security, permissions, and iframe policies. Define which origins can embed if restrictions are needed.
- Share URLs: use platform-supported share intents/URLs; do not rely on third-party SDKs unnecessarily. Include copy-link fallback.
- Exports: generate from the same visualization/data source; sanitize and validate exported data; label units and source; ensure performance and memory limits.
- Analytics: instrument share-button clicks, copy-link success where measurable, embed-code copies, image downloads, CSV downloads, and embed view events. Respect consent/privacy rules; avoid collecting unnecessary personal data.
- Accessibility: keyboard-accessible controls; descriptive titles/alt text; color-safe charts; data table or text summary; clear focus and feedback states.
- Performance: lazy-load embeds where appropriate; optimize preview images; cache metadata and OG assets; avoid slowing core data exploration.

## 12. UX components and states to design

- Share control: default, expanded menu, native-share success/cancel, copied-link confirmation, fallback state.
- Share graphic modal or panel: preview, image download, copy link, optional caption, network share action.
- Embed panel: live preview, code snippet, copy confirmation, size/responsive options if needed, attribution preview, limitations or unavailable state.
- Export controls: PNG/SVG/CSV options with loading, success, and error states.
- Journalist page: clear benefit statement, sample embeds/exports, usage terms, methodology and contact links.
- Empty/error states: unsupported embed, missing chart data, export failure, stale or unavailable data; offer a useful fallback such as direct link or CSV where available.

## 13. Acceptance criteria

- Sharing a station/comparison/chart URL opens the same content and selection on another device or browser.
- Shared URLs have correct title, description, canonical URL, and page-specific image when inspected by social-preview tools.
- OG images are legible, correctly sized, not clipped, and accurately reflect the page data.
- Copy link and share actions work and provide clear feedback/fallbacks.
- Public chart embeds can be copied and rendered in a separate test page; they are responsive and show attribution and a source link.
- Image exports look publication-ready and include context/credit; CSV exports have headers, units, and sufficient context.
- Methodology/source information is discoverable from share pages, embeds, and exports.
- Core share and embed UX is usable on mobile, desktop, keyboard, and screen-reader-supported paths.
- Metrics shown in page, share image, embed, and export match the canonical calculation/data.
- Claims and labels remain neutral and do not imply wrongdoing from statistical deviation alone.

## 14. Suggested implementation sequence

- Step 1: Identify shareable page types and define stable URL patterns.
- Step 2: Design share controls and page-specific OG preview templates; implement metadata and social crawler verification.
- Step 3: Implement dynamic share-image generation with fallback and caching.
- Step 4: Add share actions (native share where supported, Facebook share, copy link; other networks optional).
- Step 5: Establish canonical chart rendering and a dedicated embed route.
- Step 6: Build embed preview/code-copy UX and verify embeds in a standalone test page and common CMSs.
- Step 7: Add PNG/SVG/CSV export, attribution, and methodology context.
- Step 8: Publish journalist toolkit page and editorial-use policy.
- Step 9: Instrument events, review metrics, and iterate based on real usage.

## 15. Success metrics

- Sharing: share-button engagement, copy-link actions, outbound share clicks, referral sessions from social platforms, and landing-page engagement from shared URLs.
- Journalist reuse: embed-code copies, embed views, image exports, CSV downloads, referrals from external articles, and repeat usage of the toolkit.
- Quality: preview rendering success rate, embed load/error rate, export success rate, page performance, and data consistency incidents.
- Interpret metrics carefully: a share click is not the same as a completed post; embed-code copy is not proof of publication. Use measurable proxies and avoid overstating attribution.

## 16. Non-goals / guardrails

- This playbook does not require full article syndication or copying third-party articles.
- It does not require a general-purpose social publishing scheduler.
- It does not require a complex journalist account system for public content; avoid introducing login barriers unless a clear need exists.
- It does not authorize reuse of third-party copyrighted images or content. Review rights for data, imagery, and source material separately.
- It does not prescribe a technology stack. Agents should adapt these requirements to the existing codebase, architecture, component library, and deployment constraints.
- Do not redesign unrelated product areas or implement speculative features outside the agreed scope.

## 17. Agent instructions

- Before implementation, inspect the current routes, data model, chart components, rendering approach, design system, SEO/metadata handling, and deployment constraints.
- Propose a short implementation plan and identify dependencies before changing architecture. Keep changes incremental and aligned with existing conventions.
- Do not invent metric definitions, values, election context, legal licensing terms, or data sources. Use existing validated platform data and ask for clarification when product decisions are missing.
- Keep the share, embed, and export representations consistent with the canonical data and calculations.
- Document new routes, components, endpoints, environment/configuration needs, caching, and any security/privacy considerations.
- Add tests for URL state restoration, metadata generation, share image generation, embed rendering, export output, and edge/error cases as applicable.
- Where a requirement cannot be implemented in the current stack, explain the limitation and propose the smallest viable alternative rather than silently dropping it.

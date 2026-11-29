# ADR-0013: Shareable findings and journalist reuse: principles

- **Status:** Accepted
- **Date:** 2026-11-29 (owner decisions given in chat with the coordinator)
- **Related:** I-019, I-020…I-025, ADR-0003, ADR-0007, ADR-0008, ADR-0010,
  ADR-0014, T-030, T-032, T-050, T-054, T-055…T-058; input:
  [docs/ux/distribution-playbook-input.md](../ux/distribution-playbook-input.md)

## Context
The owner wants the platform to grow through organic reach: visitors sharing a
specific finding on social networks, and journalists reusing charts and data
in their articles. A brainstorm playbook (kept as input, not as a spec) lists
the usual tools: share-ready URLs with social previews, share images, embeds,
exports, and a journalist page. It was written for "polling stations"; here the
shareable items are pollsters, elections, and the findings about them.

The risk is specific to this product. A finding taken out of context ("X
favours party Y") can travel without its uncertainty, its provisional status,
or the right of reply, and read as an accusation ([ADR-0003](0003-neutral-language.md)).

## Decision
1. **Share the exact thing.** Every shareable item has a stable, canonical URL
   keyed by registry IDs that never change (`pollster_id`, `election_id`,
   `entity_id`; DATA_MODEL registries are append-only). Comparisons encode
   their selection in the URL. The shareable items are the pollster card, the
   election page, the house × party heatmap, a comparison of pollsters, and a
   single finding (one house, one party, one election or campaign).
2. **Caveats travel with the content.** Every share image, embed and export
   carries, next to the number: its uncertainty, the certainty or
   "provisional" label (ADR-0010, ADR-0007), the comparison baseline in one
   line, the data date, and a link back to the full view and the methodology.
   A format that cannot carry them is not offered.
3. **Neutral by construction.** Titles, labels and any prefilled caption come
   from the same reviewed copy as the site (T-051) and describe the measured
   deviation only. Prefilled captions are optional and editable.
4. **One source of numbers.** Pages, previews, images, embeds and CSVs are all
   generated from the same build output (`build/`), never typed by hand.
5. **Attribution by default**, under the licenses of ADR-0014.
6. **Order of delivery:** static images and CSV first; interactive (iframe)
   embeds later. Share actions: the device's share menu, Facebook, WhatsApp,
   X, and copy link. No third-party share SDKs.
7. **Nothing is shareable before launch.** Sharing and embeds go live with the
   public site, after the right of reply (T-053) and the legal review (T-054),
   which also covers share images, captions and the reuse terms.
8. **No login** for public content.
9. **Measurement of shares and reuse is open** (PLAN Q6): full analytics with
   consent, cookieless aggregate counts, or none. Decided with T-050.

## Consequences
- Phase 3 designs the URL scheme and the share/embed UX (T-032) alongside the
  prototype (T-030), so that the prototype's routes do not need to be redone.
- The web stack (T-050) must produce per-page Open Graph metadata readable by
  crawlers that do not run JavaScript, and generate preview images (1200×630)
  from build data. A static site generated from `build/` meets this.
- Share images are harder to design: they must stay legible on a phone while
  carrying the caveats of point 2.
- Outreach to journalists stays with the owner; it is not a task.

## Alternatives considered
- **Everything in Phase 5:** simpler now, but the prototype's routes and
  screens would likely be reworked. Rejected by the owner.
- **Interactive embeds first:** richer, but harder to make work in every
  CMS and harder to keep the caveats visible. Deferred.
- **Share the homepage or a screenshot only:** loses the finding and its
  context. Rejected.

# ADR-0017: The prototype is a static site generated from build/

- **Status:** Accepted for the prototype (draft from T-030, numbered 2026-12-02).
  The public stack is decided by T-050, which may adopt or replace this generator.
- **Date:** 2026-11-29
- **Related:** ADR-0005, ADR-0008, ADR-0009, ADR-0013, T-030, T-032, T-050, T-052, T-055

## Context
T-030 had to choose the technology of the internal prototype: Streamlit, or a
static site generated from the pipeline output in `build/`. The choice affects
T-050 (public web stack), because ADR-0013 asks for crawlable per-page metadata
and preview images generated from `build/`, and because the prototype's routes
should not have to be redone (ADR-0013 point 1).

Constraints from the task and the ADRs:
- the prototype reads only the pipeline output and never recomputes a metric;
- the T-031 design system (`tokens.css`, `components.css`) is reused unchanged;
- Romanian copy lives in a locale file, never in logic;
- stable routes keyed by registry IDs; every number links to its source.

## Decision
- The prototype is a **static site generator** in the Python package:
  `uv run sondaje site` runs the metric commands into `build/`, then renders
  HTML pages from their CSV output with Jinja2 templates into `build/site/`;
  `--serve` serves them on http://127.0.0.1:8000/ with the standard library.
- Charts are **inline SVG** drawn in Python from the build values; the source
  popovers use the native HTML `popover` attribute. The prototype needs **no
  JavaScript** and no third-party front-end assets.
- One directory per route (`/pollsters/<pollster_id>/index.html`), following
  the T-032 URL scheme (`docs/ux/sharing.md`), with all routes built in one
  module. Redirects (`/house-effects/` → `/house-effects/final/`) are static
  pages with a meta refresh and a canonical link; a host-level 301 is for T-050.
- New runtime dependency: `jinja2` (with `markupsafe`).

## Consequences
- Every page is plain HTML that a crawler can read without running JavaScript.
  Per-page Open Graph tags and preview images (T-055) can be added in the same
  generator, from the same build output (ADR-0013 point 4).
- The views are pre-rendered: switching election, view or house is a link to
  another page, not an in-page control. Interactions that need state (hover
  highlighting across rows, a heatmap side panel) are left out of the
  prototype; T-052 can add small progressive-enhancement scripts.
- The number of pages grows with houses × entities × elections (138 pages for
  the MVP data, built in a few seconds).
- T-050 can adopt this generator for the public site, or replace it; either
  way the data layer (`sondaje.site.data`, `sources`) and the view models are
  reusable.

## Alternatives considered
- **Streamlit:** fast to write and interactive, but it needs a running Python
  server for every visitor, renders through JavaScript (no crawlable pages or
  per-page metadata), has its own widget styling that fights the T-031 design
  system, and its URLs are not stable per item. It would be thrown away at
  T-052.
- **A JavaScript framework (Astro, Next.js, Eleventy) reading `build/`:** a
  likely candidate for T-050, but it adds a Node tool chain and a second
  language to the repository before the stack is decided. Deferred to T-050.

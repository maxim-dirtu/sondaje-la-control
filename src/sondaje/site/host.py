"""Host files of the site: ``_redirects``, ``_headers``, ``robots.txt`` and ``sitemap.xml``.

Cloudflare Pages reads ``_redirects`` and ``_headers`` from the root of the upload
(ADR-0019 D8; the rules below are the contract checked in the T-050 spike):

- **Redirects:** one static ``301`` per generated directory (``/institute/alfa`` →
  ``/institute/alfa/``), and the default heatmap ``/efecte-de-casa`` and ``/efecte-de-casa/`` →
  ``/efecte-de-casa/campanie/`` in one hop. Without a rule, Pages answers 308. At most
  :data:`MAX_REDIRECTS` static rules: above that, the largest route families (comparisons, then
  findings) are left to the host's 308, and the build fails if that is still not enough.
- **Headers:** one block per URL pattern (wrangler keeps only the last block of a repeated
  pattern), the cache rules of the D8 table, the security headers on every response, and
  ``X-Robots-Tag`` by mode (D4). The content security policy allows only the site's own origin
  (``default-src 'self'``): no page can load a third-party resource.
- **robots.txt / sitemap.xml:** pre-launch disallows everything and writes no sitemap; public mode
  allows everything and lists every canonical URL (D4).
"""

from collections.abc import Iterable
from xml.sax.saxutils import escape

from sondaje.site import routes
from sondaje.site.modes import SiteConfig

MAX_REDIRECTS = 2000
"""Cloudflare Pages: at most 2,000 static redirects (read 2026-12-02, ADR-0019 D2)."""
MAX_HEADER_RULES = 100
"""Cloudflare Pages: at most 100 header rules."""
MAX_FILES = 20000
"""Cloudflare Pages: at most 20,000 files per deployment."""
FALLBACK_FAMILIES: tuple[str, ...] = (routes.COMPARE, routes.FINDINGS)
"""Route families left to the host's own 308 when the 301 rules would exceed the limit."""

CSP = "; ".join(
    (
        "default-src 'self'",
        "img-src 'self' data:",
        "style-src 'self'",
        "script-src 'self'",
        "font-src 'self'",
        "connect-src 'self'",
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "form-action 'none'",
        "object-src 'none'",
    )
)
"""ADR-0019 D8, without ``style-src-attr 'unsafe-inline'``: the pages carry no inline style
attribute (T-052 removed them), and no inline script."""
SECURITY_HEADERS: tuple[tuple[str, str], ...] = (
    ("Content-Security-Policy", CSP),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
)
HTML_CACHE = "public, max-age=0, must-revalidate"
ASSET_CACHE = "public, max-age=31536000, immutable"
PAGE_ASSET_CACHE = "public, max-age=86400"
NOINDEX_ALL = "noindex, nofollow"


class HostLimitError(ValueError):
    """A host limit (redirects, header rules, files) would be exceeded."""


def redirects(directories: Iterable[str]) -> str:
    """``_redirects``: the default heatmap in one hop, then one 301 per directory route."""
    target = routes.heatmap(routes.DEFAULT_MEASURE)
    rules = [
        (routes.HOUSE_EFFECTS.rstrip("/"), target),
        (routes.HOUSE_EFFECTS, target),
    ]
    dirs = sorted({d for d in directories if d != routes.HOME and d != routes.HOUSE_EFFECTS})
    for family in (None, *FALLBACK_FAMILIES):
        if family is not None:
            dirs = [d for d in dirs if not d.startswith(family)]
        if len(rules) + len(dirs) <= MAX_REDIRECTS:
            break
    else:
        raise HostLimitError(
            f"{len(rules) + len(dirs)} static redirects even without "
            f"{', '.join(FALLBACK_FAMILIES)}; the host allows {MAX_REDIRECTS}"
        )
    rules += [(d.rstrip("/"), d) for d in dirs]
    return "".join(f"{source} {target} 301\n" for source, target in rules)


def _block(pattern: str, lines: Iterable[str]) -> str:
    return pattern + "\n" + "".join(f"  {line}\n" for line in lines)


def headers(config: SiteConfig) -> str:
    """``_headers`` for the mode of ``config`` (each pattern once, ADR-0019 D8)."""
    everything = [f"Cache-Control: {HTML_CACHE}", *(f"{k}: {v}" for k, v in SECURITY_HEADERS)]
    if not config.public:
        everything.append(f"X-Robots-Tag: {NOINDEX_ALL}")
    blocks = [
        _block("/*", everything),
        _block("/assets/*", ["! Cache-Control", f"Cache-Control: {ASSET_CACHE}"]),
        _block("/*.png", ["! Cache-Control", f"Cache-Control: {PAGE_ASSET_CACHE}"]),
        _block("/*.svg", ["! Cache-Control", f"Cache-Control: {PAGE_ASSET_CACHE}"]),
        _block(
            "/*.csv",
            [
                "! Cache-Control",
                f"Cache-Control: {PAGE_ASSET_CACHE}",
                "! Content-Type",
                "Content-Type: text/csv; charset=utf-8",
            ],
        ),
    ]
    if config.public and config.custom_domain:
        blocks += [
            _block("https://:project.pages.dev/*", ["X-Robots-Tag: noindex"]),
            _block("https://:version.:project.pages.dev/*", ["X-Robots-Tag: noindex"]),
        ]
    if len(blocks) > MAX_HEADER_RULES:
        raise HostLimitError(f"{len(blocks)} header rules; the host allows {MAX_HEADER_RULES}")
    return "\n".join(blocks)


def robots(config: SiteConfig) -> str:
    if not config.public:
        return "User-agent: *\nDisallow: /\n"
    return f"User-agent: *\nAllow: /\n\nSitemap: {config.absolute('/sitemap.xml')}\n"


def sitemap(config: SiteConfig, canonical_routes: Iterable[str]) -> str:
    """Every canonical page URL (public mode only), in a stable order."""
    urls = "".join(
        f"  <url><loc>{escape(config.absolute(route))}</loc></url>\n"
        for route in sorted(set(canonical_routes))
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}</urlset>\n"
    )

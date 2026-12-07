"""Build modes of the site, its public origin and its data version (ADR-0019 D1, D3, D4).

One generator builds two sites from the same ``build/``:

- ``prelaunch`` (the default, so that a missing flag never publishes): the preview that the owner
  and, by invitation, the pollsters open before the launch. Every page carries
  ``noindex, nofollow`` and the pre-launch banner; grades keep the "uz intern" tag; there is no
  sitemap, no share control and no ``og:*`` tag; ``robots.txt`` disallows everything.
- ``public``: the launched site (T-059). No banner, grades shown by name as provisional with
  their certainty and the house's right-of-reply state (Q4), the sitemap and the canonical URLs.

All internal links stay root-relative; only the absolute URLs (``<link rel="canonical">``,
``sitemap.xml``, the attribution string) use ``origin``, so a new domain is a rebuild with a new
``--origin`` (Q1).

``data_date`` and ``data_version`` come from :mod:`sondaje.replies.version` (T-053), so that the
pages and the right-of-reply notices carry the same value. A public build refuses a dirty work
tree and a shallow clone (ADR-0019 D3); a pre-launch build from a dirty tree gets ``-dirty``.
"""

import datetime as dt
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from sondaje.replies import version as version_module

PRELAUNCH = "prelaunch"
PUBLIC = "public"
MODES: tuple[str, ...] = (PRELAUNCH, PUBLIC)
DEFAULT_MODE = PRELAUNCH
DEFAULT_ORIGIN = "https://sondaje-la-control.pages.dev"
"""The host's default domain of the Pages project (docs/deploy.md step 2) until the domain of Q1
is chosen; the deploy workflow passes the repository variable ``SITE_ORIGIN`` when it is set."""
PAGES_DEV = ".pages.dev"

_ORIGIN = re.compile(r"^https?://[a-z0-9.-]+(:\d+)?$")


class ModeError(ValueError):
    """The build cannot run in the mode asked for (unknown mode, bad origin, dirty tree)."""


def check_origin(origin: str) -> str:
    """``https://host`` without a path or a trailing slash."""
    if not _ORIGIN.match(origin):
        raise ModeError(
            f"--origin must look like https://host, without a path or a trailing slash: {origin!r}"
        )
    return origin


@dataclass(frozen=True)
class SiteConfig:
    """Everything that differs between two builds of the same ``build/`` tables."""

    mode: str = DEFAULT_MODE
    origin: str = DEFAULT_ORIGIN
    data_date: str = ""
    """ISO date of the last commit that changed ``data/`` (``data/replies/`` left out)."""
    data_version: str = ""
    """``{data_date}.{short hash}``, with ``-dirty`` for a pre-launch build of a dirty tree."""
    generated: dt.date = field(default_factory=dt.date.today)
    """The day the pages were generated (the pre-launch banner names it)."""

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ModeError(f"unknown mode {self.mode!r}; expected one of {', '.join(MODES)}")
        check_origin(self.origin)

    @property
    def public(self) -> bool:
        return self.mode == PUBLIC

    @property
    def custom_domain(self) -> bool:
        """True once ``origin`` is not the host's default ``*.pages.dev`` domain (ADR-0019 D8)."""
        return not self.origin.endswith(PAGES_DEV)

    def absolute(self, route: str) -> str:
        """``https://{origin}{route}`` (sharing.md §6, ``absolute(path)``)."""
        if not route.startswith("/"):
            raise ValueError(f"routes start with '/': {route!r}")
        return f"{self.origin}{route}"


def _git(repo: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", *args], cwd=repo, capture_output=True, check=False, timeout=60
        )
    except OSError as exc:
        raise ModeError(f"cannot run git: {exc}") from exc
    if result.returncode != 0:
        raise ModeError(result.stderr.decode("utf-8", "replace").strip() or "git failed")
    return result.stdout.decode("utf-8").strip()


def repository_root(path: Path) -> Path:
    """The root of the git work tree that holds ``path``."""
    return Path(_git(path, "rev-parse", "--show-toplevel"))


def resolve(
    mode: str = DEFAULT_MODE,
    origin: str = DEFAULT_ORIGIN,
    *,
    data_dir: Path = Path("data"),
    generated: dt.date | None = None,
) -> SiteConfig:
    """The :class:`SiteConfig` of a build of the repository that holds ``data_dir``.

    Raises :class:`ModeError` for a public build from a dirty work tree or a shallow clone: its
    ``data_version`` would not name a commit that anyone can rebuild (ADR-0019 D3, D9).
    """
    if mode not in MODES:
        raise ModeError(f"unknown mode {mode!r}; expected one of {', '.join(MODES)}")
    check_origin(origin)
    repo = repository_root(data_dir.resolve())
    try:
        date = version_module.data_date(repo)
        value = version_module.data_version(repo)
    except version_module.VersionError as exc:
        raise ModeError(f"cannot compute data_version: {exc}") from exc
    if mode == PUBLIC:
        if value.endswith(version_module.DIRTY):
            raise ModeError(
                "a public build needs a clean work tree (commit or stash the changes): "
                f"data_version would be {value}"
            )
        if _git(repo, "rev-parse", "--is-shallow-repository") == "true":
            raise ModeError(
                "a public build needs the full history (fetch-depth: 0), not a shallow clone"
            )
    return SiteConfig(
        mode=mode,
        origin=origin,
        data_date=date,
        data_version=value,
        generated=generated or dt.date.today(),
    )

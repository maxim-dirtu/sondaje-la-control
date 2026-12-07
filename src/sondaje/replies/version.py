"""``data_version`` of a build, as ADR-0019 D3 defines it (sharing.md §9).

``data_date`` is the date of the last commit that changed ``data/``, leaving out
``data/replies/`` and ``data/changelog/``: the right-of-reply record and the public changelog
(T-057) are not analysis data, and recording a notice or a changelog entry must not change the
data date that the pages show. ``data_version`` is
``{data_date}.{short hash of HEAD}``, with ``-dirty`` when the work tree has uncommitted
changes. A notice is never recorded from a dirty build (R-114). The site generator (T-052)
should use this function so that pages and notices carry the same value.
"""

import subprocess
from pathlib import Path

DIRTY = "-dirty"
EXCLUDED_FROM_DATA_DATE: tuple[str, ...] = ("data/replies", "data/changelog")


class VersionError(RuntimeError):
    """git is missing, or the directory is not in a repository."""


def _git(repo: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", *args], cwd=repo, capture_output=True, check=False, timeout=60
        )
    except OSError as exc:
        raise VersionError(f"cannot run git: {exc}") from exc
    if result.returncode != 0:
        raise VersionError(result.stderr.decode("utf-8", "replace").strip() or "git failed")
    return result.stdout.decode("utf-8").strip()


def data_date(repo: Path) -> str:
    """``YYYY-MM-DD`` of the last commit that changed ``data/``, without the excluded paths."""
    excluded = [f":(exclude){p}" for p in EXCLUDED_FROM_DATA_DATE]
    value = _git(repo, "log", "-1", "--format=%cs", "--", "data/", *excluded)
    if not value:
        raise VersionError("no commit changed data/")
    return value


def data_version(repo: Path) -> str:
    """``{data_date}.{git rev-parse --short=7 HEAD}``, plus ``-dirty`` for a dirty work tree."""
    short = _git(repo, "rev-parse", "--short=7", "HEAD")
    dirty = DIRTY if _git(repo, "status", "--porcelain", "--untracked-files=no") else ""
    return f"{data_date(repo)}.{short}{dirty}"

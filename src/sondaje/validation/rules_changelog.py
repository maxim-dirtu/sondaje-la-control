"""Rules of the public changelog: R-95…R-99 (DATA_MODEL.md §12.3, T-057)."""

from sondaje import changelog, replies, wording
from sondaje.schema import CHANGES
from sondaje.validation.model import Dataset, Reporter, ValidationConfig

LAUNCH = "launch"


def run(dataset: Dataset, config: ValidationConfig, reporter: Reporter) -> None:
    data_file = dataset.changelog.get(CHANGES.name)
    if data_file is None:
        return
    shown = data_file.display_path
    excluded = wording.load()
    last_published = None
    pending_seen = False
    for index, row in enumerate(data_file.rows):
        line = row.line
        published = row.get_date("published_date")
        version = row.get_str("data_version")
        if row.is_empty("published_date") != row.is_empty("data_version"):
            reporter.error(
                shown,
                line,
                "R-95",
                "published_date and data_version are set together (both empty while pending)",
            )
        if version is not None:
            if not replies.DATA_VERSION_RE.match(version):
                reporter.error(
                    shown,
                    line,
                    "R-95",
                    f"data_version {version!r} is not '<YYYY-MM-DD>.<commit hash>' of a clean "
                    "build",
                )
            elif published is not None and version[:10] > published.isoformat():
                reporter.error(
                    shown,
                    line,
                    "R-95",
                    f"the data date of {version} is after published_date {published}",
                )
        if published is not None and published > config.reference_date:
            reporter.error(
                shown, line, "R-95", f"published_date {published} is after the reference date"
            )
        summary = row.get_str("summary")
        if summary is not None:
            hits = excluded.scan(summary)
            if hits:
                reporter.error(shown, line, "R-96", wording.describe(hits).replace("\n", "; "))
        pages = changelog.split_pages(row.raw.get("pages", ""))
        for page in pages:
            if not changelog.PAGE_RE.match(page):
                reporter.error(
                    shown, line, "R-97", f"{page!r} is not a route of the site (e.g. /alegeri/)"
                )
        if len(set(pages)) != len(pages):
            reporter.error(shown, line, "R-97", "a page is listed twice")
        if row.get_str("change_type") == LAUNCH and index != 0:
            reporter.error(shown, line, "R-98", "the launch entry is the first row, and only one")
        if published is None:
            pending_seen = True
        else:
            if pending_seen:
                reporter.warning(
                    shown, line, "R-99", "a published entry after a pending one: keep file order"
                )
            if last_published is not None and published < last_published:
                reporter.warning(
                    shown,
                    line,
                    "R-99",
                    f"published_date {published} is before the previous entry's {last_published}",
                )
            last_published = published

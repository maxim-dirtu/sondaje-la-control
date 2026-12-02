"""Rules of the right-of-reply record: R-110…R-119 (DATA_MODEL.md §11.5, T-053)."""

import datetime as dt

from sondaje import replies, wording
from sondaje.replies.findings import FINAL_POLL, POLLS_ONLY
from sondaje.schema import NOTIFIED_FINDINGS, REPLIES
from sondaje.validation.loader import UTF8_BOM, display_path
from sondaje.validation.model import Dataset, Reporter, Row, ValidationConfig

SINGLE_KINDS = ("grade", "grade_status", "provisional", "certainty", "score", "n_elections")
"""Finding kinds without a key: one row per notice at most."""
REQUIRED_KINDS = ("grade_status", "provisional", "n_elections")
"""Every snapshot has these rows (a grade, a certainty or a score may be absent)."""
ANSWER_SUFFIX = ".answer.txt"
TEXT_SUFFIX = ".txt"


def _notice_rows(dataset: Dataset) -> tuple[str, list[Row]]:
    data_file = dataset.replies.get(REPLIES.name)
    if data_file is None:
        return "", []
    return data_file.display_path, data_file.rows


def check_notices(dataset: Dataset, config: ValidationConfig, reporter: Reporter) -> None:
    """R-110…R-114 and R-119 on ``replies.csv``."""
    shown, rows = _notice_rows(dataset)
    for row in rows:
        line = row.line
        identifier = row.get_str("notice_id")
        pollster_id = row.get_str("pollster_id")
        sent = row.get_date("notice_date")
        deadline = row.get_date("deadline")
        status = row.get_str("status")
        if (
            identifier
            and pollster_id
            and sent
            and not replies.notice_id_matches(identifier, pollster_id, sent)
        ):
            reporter.error(
                shown,
                line,
                "R-110",
                f"notice_id {identifier!r} should be "
                f"{replies.notice_id(pollster_id, sent)!r} (optionally with -<suffix>)",
            )
        if sent and deadline:
            shortest = replies.default_deadline(sent)
            longest = shortest + dt.timedelta(days=replies.MAX_EXTENSION_DAYS)
            if not shortest <= deadline <= longest:
                reporter.error(
                    shown,
                    line,
                    "R-111",
                    f"deadline {deadline} must be between {shortest} ({replies.PERIOD_DAYS} days "
                    f"after the notice) and {longest} (one extension of at most "
                    f"{replies.MAX_EXTENSION_DAYS} days)",
                )
            elif deadline != shortest and row.is_empty("notes"):
                reporter.warning(
                    shown, line, "R-111", "an extended deadline needs the request date in notes"
                )
        reply_columns = ("reply_date", "reply_types", "published")
        if status == "replied":
            for column in reply_columns:
                if row.is_empty(column):
                    reporter.error(shown, line, "R-112", f"status 'replied' needs {column}")
        elif status is not None:
            for column in (*reply_columns, "acknowledged_date"):
                if not row.is_empty(column):
                    reporter.error(
                        shown, line, "R-112", f"{column} is set but status is {status!r}"
                    )
        if status == "no_reply" and deadline and deadline >= config.reference_date:
            reporter.error(
                shown, line, "R-112", f"status 'no_reply' before the period ends ({deadline})"
            )
        reply_date = row.get_date("reply_date")
        if reply_date and sent and reply_date < sent:
            reporter.error(shown, line, "R-112", f"reply_date {reply_date} is before notice_date")
        if reply_date and reply_date > config.reference_date:
            reporter.error(shown, line, "R-112", f"reply_date {reply_date} is in the future")
        reminder = row.get_date("reminder_date")
        if reminder and sent and deadline and not sent < reminder <= deadline:
            reporter.error(
                shown, line, "R-113", f"reminder_date {reminder} is not within the period"
            )
        acknowledged = row.get_date("acknowledged_date")
        if acknowledged and reply_date and acknowledged < reply_date:
            reporter.error(
                shown, line, "R-113", f"acknowledged_date {acknowledged} is before reply_date"
            )
        version = row.get_str("data_version")
        if version is not None and not replies.DATA_VERSION_RE.match(version):
            reporter.error(
                shown,
                line,
                "R-114",
                f"data_version {version!r} is not '<YYYY-MM-DD>.<commit hash>' of a clean build",
            )
        if status == "open" and deadline and deadline < config.reference_date:
            reporter.warning(
                shown, line, "R-119", f"the period ended on {deadline}; set status to the outcome"
            )


def check_snapshots(dataset: Dataset, reporter: Reporter) -> None:
    """R-115, R-116: every notice has its snapshot, and every snapshot row has its notice."""
    shown_notices, notice_rows = _notice_rows(dataset)
    notices = {
        identifier: row
        for row in notice_rows
        if (identifier := row.get_str("notice_id")) is not None
    }
    data_file = dataset.replies.get(NOTIFIED_FINDINGS.name)
    findings = data_file.rows if data_file else []
    shown = data_file.display_path if data_file else ""
    kinds_per_notice: dict[str, list[str]] = {}
    for row in findings:
        identifier, kind = row.get_str("notice_id"), row.get_str("kind")
        if identifier is None or kind is None:
            continue
        kinds_per_notice.setdefault(identifier, []).append(kind)
        notice = notices.get(identifier)
        if notice is None:
            reporter.error(
                shown, row.line, "R-115", f"notice_id {identifier!r} not found in replies.csv"
            )
        elif row.get_str("pollster_id") != notice.get_str("pollster_id"):
            reporter.error(
                shown, row.line, "R-115", "pollster_id differs from the notice's pollster_id"
            )
        if (kind in SINGLE_KINDS) != row.is_empty("key"):
            expected = "empty" if kind in SINGLE_KINDS else "set"
            reporter.error(shown, row.line, "R-116", f"key must be {expected} for kind {kind!r}")
        if kind == "election" and row.get_str("value") not in (FINAL_POLL, POLLS_ONLY):
            reporter.error(
                shown, row.line, "R-116", f"an election row's value is {FINAL_POLL} or {POLLS_ONLY}"
            )
    for identifier, notice in notices.items():
        kinds = kinds_per_notice.get(identifier, [])
        missing = [k for k in REQUIRED_KINDS if k not in kinds]
        if missing:
            reporter.error(
                shown_notices,
                notice.line,
                "R-115",
                f"the snapshot of {identifier} in notified_findings.csv lacks {', '.join(missing)}",
            )


def check_texts(dataset: Dataset, reporter: Reporter) -> None:
    """R-117, R-118: the reply texts under ``replies/texts/``."""
    _, notice_rows = _notice_rows(dataset)
    notices = {r.get_str("notice_id"): r for r in notice_rows if r.get_str("notice_id")}
    house_texts: set[str] = set()
    excluded = wording.load()
    for path in sorted(dataset.reply_texts):
        shown = display_path(path)
        answer = path.name.endswith(ANSWER_SUFFIX)
        identifier = path.name[: -len(ANSWER_SUFFIX if answer else TEXT_SUFFIX)]
        notice = notices.get(identifier)
        if notice is None:
            reporter.error(shown, None, "R-117", f"no notice {identifier!r} in replies.csv")
            continue
        if notice.get_str("status") != "replied":
            reporter.error(shown, None, "R-117", f"notice {identifier} has no recorded reply")
        content = path.read_bytes()
        if content.startswith(UTF8_BOM) or b"\r" in content or not content.endswith(b"\n"):
            reporter.error(
                shown, None, "R-117", "UTF-8 without BOM, LF line endings, final newline"
            )
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            reporter.error(shown, None, "R-117", "not valid UTF-8")
            continue
        if not text.strip():
            reporter.error(shown, None, "R-117", "empty text")
        if answer:
            types = notice.typed.get("reply_types") or ()
            if "methodological_objection" not in types:
                reporter.warning(
                    shown, None, "R-118", "an answer without a methodological objection"
                )
            hits = excluded.scan(text)
            if hits:
                reporter.error(shown, None, "R-118", wording.describe(hits).replace("\n", "; "))
            continue
        house_texts.add(identifier)
        words = replies.word_count(text)
        if notice.get_bool("published") and words > replies.MAX_STATEMENT_WORDS:
            reporter.error(
                shown,
                None,
                "R-117",
                f"{words} words; the site shows at most {replies.MAX_STATEMENT_WORDS} "
                "(ask the house for a shorter version or a link)",
            )
    shown_notices, _ = _notice_rows(dataset)
    for identifier, notice in notices.items():
        if (
            notice.get_bool("published")
            and identifier not in house_texts
            and notice.is_empty("reply_url")
        ):
            reporter.error(
                shown_notices,
                notice.line,
                "R-117",
                f"published = true needs texts/{identifier}.txt or a reply_url",
            )


def run(dataset: Dataset, config: ValidationConfig, reporter: Reporter) -> None:
    check_notices(dataset, config, reporter)
    check_snapshots(dataset, reporter)
    check_texts(dataset, reporter)

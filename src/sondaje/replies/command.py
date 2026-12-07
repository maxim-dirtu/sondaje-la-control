"""``sondaje reply-notice``, ``reply-check`` and ``reply-letter`` (docs/RIGHT_OF_REPLY.md §9).

- ``reply-notice`` prepares one notice per house from the current build: the snapshot of its
  findings and the notification and reminder letters, in ``build/replies/<notice_id>/``. With
  ``--record`` (run once the owner has sent the letters, with ``--date`` the sending date) it
  appends the notices and their snapshots to ``data/replies/``.
- ``reply-check`` compares the build with the last notified snapshot of every house and lists
  the changes, material ones first. The exit code is 1 on a material change. With
  ``--publication`` it is the gate of a public deploy (T-059): every house in the build has been
  notified and no notice's period is still open.
- ``reply-letter`` renders one of the three letters for a recorded notice (for example the
  acknowledgement, once the reply is recorded).
"""

import argparse
import csv
import datetime as dt
import io
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from sondaje import replies
from sondaje.replies import findings as fnd
from sondaje.replies import record as rec
from sondaje.replies.letters import PROCEDURE_URL, Letter, Letters, Notice
from sondaje.replies.version import DIRTY, VersionError, data_version
from sondaje.schema import NOTIFIED_FINDINGS, REPLIES
from sondaje.site.fmt import Locale

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

KINDS = ("initial", "update")


class ReplyError(RuntimeError):
    """A notice cannot be prepared or recorded; the message says why."""


def _iso_date(value: str) -> dt.date:
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a YYYY-MM-DD date: {value!r}") from None


def pollster_names(data_dir: Path) -> dict[str, str]:
    """``pollster_id`` → registry ``short_name``, the name the site's cards use (``CURS``)."""
    path = data_dir / "registry" / "pollsters.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return {
            row["pollster_id"]: row["short_name"] or row["name"] for row in csv.DictReader(handle)
        }


# --- reply-check ---------------------------------------------------------------------------------


@dataclass
class HouseCheck:
    pollster_id: str
    last_notice: str | None
    changes: list[fnd.Change] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def material(self) -> list[fnd.Change]:
        return [c for c in self.changes if c.material]


def check(
    build_dir: Path, data_dir: Path, date: dt.date, publication: bool = False
) -> list[HouseCheck]:
    """Compare the build with the last notice of every house (RIGHT_OF_REPLY.md §8).

    A problem fails the check: a material change since the last notice; with ``publication``
    also a house that was never notified, or a notice whose period is still open on ``date``
    (the deadline day is part of the period).
    """
    snapshots = fnd.build_snapshots(build_dir)
    record = rec.load(data_dir)
    results = []
    for pollster_id in sorted(snapshots.keys() | record.pollsters()):
        last = record.last_notice(pollster_id)
        house = HouseCheck(pollster_id, last["notice_id"] if last else None)
        results.append(house)
        if last is None:
            if publication:
                house.problems.append("never notified: send the notification before publication")
            else:
                house.notes.append("not notified yet")
            continue
        house.changes = fnd.compare(
            pollster_id, record.snapshot(last["notice_id"]), snapshots.get(pollster_id, [])
        )
        if house.material:
            house.problems.append(
                f"{len(house.material)} material change(s) since {last['notice_id']}: "
                "send an update notice (sondaje reply-notice --kind update) before publication"
            )
        for notice in record.notices_of(pollster_id):
            deadline = dt.date.fromisoformat(notice["deadline"])
            sent = dt.date.fromisoformat(notice["notice_date"])
            if publication and date <= deadline:
                house.problems.append(
                    f"the period of {notice['notice_id']} is open until {deadline}"
                )
            if notice["status"] == rec.WAITING_STATUS and date > deadline:
                house.notes.append(
                    f"{notice['notice_id']}: the period ended on {deadline}; set status to "
                    "'replied' or 'no_reply'"
                )
            reminder_due = sent + dt.timedelta(days=replies.REMINDER_AFTER_DAYS)
            if (
                notice["status"] == rec.WAITING_STATUS
                and not notice["reminder_date"]
                and reminder_due <= date <= deadline
            ):
                house.notes.append(
                    f"{notice['notice_id']}: the reminder is due (since {reminder_due})"
                )
    return results


def run_check(args: argparse.Namespace) -> int:
    try:
        results = check(
            args.build_dir, args.data_dir, args.date or dt.date.today(), args.publication
        )
    except (fnd.MissingBuildFile, ValueError) as exc:
        print(f"reply-check: {exc}", file=sys.stderr)
        return 1
    out = _stdout()
    for house in results:
        notice = house.last_notice or "no notice"
        out.write(f"{house.pollster_id} (last notice: {notice})\n")
        for change in house.changes:
            if change.material or args.verbose:
                out.write(f"  {change.describe()}\n")
        minor = len(house.changes) - len(house.material)
        if minor and not args.verbose:
            out.write(f"  {minor} minor change(s) (--verbose lists them)\n")
        for problem in house.problems:
            out.write(f"  FAIL: {problem}\n")
        for note in house.notes:
            out.write(f"  note: {note}\n")
    failed = sum(bool(h.problems) for h in results)
    out.write(f"reply-check: {failed} house(s) failing of {len(results)}\n")
    return 1 if failed else 0


# --- reply-notice --------------------------------------------------------------------------------


@dataclass
class Prepared:
    row: dict[str, str]
    findings: list[fnd.Finding]
    notification: Letter
    reminder: Letter
    changes: list[fnd.Change]


def prepare(
    *,
    build_dir: Path,
    data_dir: Path,
    preview_url: str,
    brand: str,
    notice_date: dt.date,
    version: str,
    pollsters: list[str] | None = None,
    kind: str | None = None,
    letters: Letters | None = None,
) -> list[Prepared]:
    """One notice per house: the notice row, its snapshot and its two outgoing letters."""
    letters = letters or Letters.load()
    snapshots = fnd.build_snapshots(build_dir)
    min_elections = fnd.min_grade_elections(build_dir)
    names = pollster_names(data_dir)
    record = rec.load(data_dir)
    existing = {row["notice_id"] for row in record.notices}
    chosen = pollsters or sorted(snapshots)
    unknown = [p for p in chosen if p not in snapshots]
    if unknown:
        raise ReplyError(f"not in build/trust/scores.csv: {', '.join(unknown)}")
    prepared = []
    for pollster_id in chosen:
        last = record.last_notice(pollster_id)
        house_kind = kind or ("update" if last else "initial")
        if house_kind == "initial" and last is not None:
            raise ReplyError(
                f"{pollster_id} was notified already ({last['notice_id']}): use --kind update"
            )
        if house_kind == "update" and last is None:
            raise ReplyError(f"{pollster_id} has no earlier notice: use --kind initial")
        changes: list[fnd.Change] = []
        if last is not None:
            changes = fnd.compare(
                pollster_id, record.snapshot(last["notice_id"]), snapshots[pollster_id]
            )
            if not any(c.material for c in changes):
                raise ReplyError(
                    f"{pollster_id}: no material change since {last['notice_id']}; "
                    "no notice is needed"
                )
        identifier = replies.notice_id(pollster_id, notice_date)
        if identifier in existing:
            raise ReplyError(f"notice {identifier} exists already")
        deadline = replies.default_deadline(notice_date)
        notice = Notice(
            pollster_id=pollster_id,
            pollster=names.get(pollster_id, pollster_id),
            kind=house_kind,
            data_version=version,
            notice_date=notice_date,
            deadline=deadline,
            preview_url=preview_url,
            brand=brand,
            previous_notice_date=dt.date.fromisoformat(last["notice_date"]) if last else None,
        )
        categories = [c.category for c in changes if c.material]
        prepared.append(
            Prepared(
                row=rec.notice_row(
                    notice_id=identifier,
                    pollster_id=pollster_id,
                    kind=house_kind,
                    data_version=version,
                    notice_date=notice_date,
                    deadline=deadline,
                    source_url=PROCEDURE_URL,
                ),
                findings=snapshots[pollster_id],
                notification=letters.notification(
                    notice, snapshots[pollster_id], min_elections, categories
                ),
                reminder=letters.reminder(notice),
                changes=changes,
            )
        )
    return prepared


def record_notices(prepared: list[Prepared], data_dir: Path, letters: Letters) -> None:
    """Append the notices and their snapshots to ``data/replies/`` (after the letters are sent)."""
    if not letters.reviewed:
        raise ReplyError(
            "the letters have not passed T-054 stage 1, or a text changed after the review "
            "(letters_ro.toml [review] status and reviewed_digest); "
            "nothing is recorded or sent before that"
        )
    for item in prepared:
        version = item.row["data_version"]
        if version.endswith(DIRTY) or not replies.DATA_VERSION_RE.match(version):
            raise ReplyError(f"data_version {version!r}: a notice needs a clean, committed build")
    directory = data_dir / rec.DIRECTORY
    rec.append(directory / REPLIES.filename, REPLIES, [p.row for p in prepared])
    rec.append(
        directory / NOTIFIED_FINDINGS.filename,
        NOTIFIED_FINDINGS,
        [
            row
            for p in prepared
            for row in rec.finding_rows(p.row["notice_id"], p.row["pollster_id"], p.findings)
        ],
    )


def _write_files(item: Prepared, out_dir: Path) -> Path:
    folder = out_dir / item.row["notice_id"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "notification.txt").write_text(item.notification.text(), encoding="utf-8")
    (folder / "reminder.txt").write_text(item.reminder.text(), encoding="utf-8")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["kind", "key", "value"])
    writer.writerows([f.kind, f.key, f.value] for f in item.findings)
    (folder / "findings.csv").write_text(buffer.getvalue(), encoding="utf-8")
    return folder


def run_notice(args: argparse.Namespace) -> int:
    out = _stdout()
    letters = Letters.load()
    try:
        version = args.data_version or data_version(Path.cwd())
        prepared = prepare(
            build_dir=args.build_dir,
            data_dir=args.data_dir,
            preview_url=args.preview_url,
            brand=args.brand or Locale.load("ro")("site.brand"),
            notice_date=args.date or dt.date.today(),
            version=version,
            pollsters=args.pollster,
            kind=args.kind,
            letters=letters,
        )
        for item in prepared:
            folder = _write_files(item, args.out)
            row = item.row
            reminder = dt.date.fromisoformat(row["notice_date"]) + dt.timedelta(
                days=replies.REMINDER_AFTER_DAYS
            )
            out.write(
                f"{row['notice_id']}: {row['notice_kind']}, data_version {row['data_version']}, "
                f"reminder on {reminder}, deadline {row['deadline']}; "
                f"letters in {folder.as_posix()}\n"
            )
            for change in item.changes:
                if change.material:
                    out.write(f"  {change.describe()}\n")
        if not letters.reviewed:
            out.write("DRAFT: the letters have not passed T-054 stage 1; do not send them.\n")
        if args.record:
            record_notices(prepared, args.data_dir, letters)
            directory = (args.data_dir / rec.DIRECTORY).as_posix()
            out.write(f"recorded {len(prepared)} notice(s) in {directory}\n")
        else:
            out.write("not recorded: rerun with --record once the letters are sent\n")
    except (ReplyError, VersionError, fnd.MissingBuildFile, ValueError) as exc:
        print(f"reply-notice: {exc}", file=sys.stderr)
        return 1
    return 0


# --- reply-letter --------------------------------------------------------------------------------


def render(
    kind: str,
    notice_id: str,
    *,
    data_dir: Path,
    build_dir: Path,
    preview_url: str,
    brand: str,
    letters: Letters | None = None,
) -> Letter:
    """One letter for a recorded notice, from the record and its stored snapshot."""
    letters = letters or Letters.load()
    record = rec.load(data_dir)
    row = record.notice(notice_id)
    pollster_id = row["pollster_id"]
    earlier = [r for r in record.notices_of(pollster_id) if r["notice_id"] != notice_id]
    earlier = [r for r in earlier if r["notice_date"] <= row["notice_date"]]
    previous = earlier[-1] if earlier else None
    notice = Notice(
        pollster_id=pollster_id,
        pollster=pollster_names(data_dir).get(pollster_id, pollster_id),
        kind="initial" if row["notice_kind"] == "initial" else "update",
        data_version=row["data_version"],
        notice_date=dt.date.fromisoformat(row["notice_date"]),
        deadline=dt.date.fromisoformat(row["deadline"]),
        preview_url=preview_url,
        brand=brand,
        previous_notice_date=dt.date.fromisoformat(previous["notice_date"]) if previous else None,
    )
    if kind == "reminder":
        return letters.reminder(notice)
    if kind == "notification":
        snapshot = record.snapshot(notice_id)
        categories: list[str] = []
        if previous is not None:
            changes = fnd.compare(pollster_id, record.snapshot(previous["notice_id"]), snapshot)
            categories = [c.category for c in changes if c.material]
        return letters.notification(
            notice, snapshot, fnd.min_grade_elections(build_dir), categories
        )
    if row["status"] != "replied" or not row["reply_date"]:
        raise ReplyError(f"{notice_id}: record the reply first (status 'replied', reply_date)")
    text = record.text_path(notice_id)
    words = replies.word_count(text.read_text(encoding="utf-8")) if text.is_file() else None
    return letters.acknowledgement(
        notice,
        dt.date.fromisoformat(row["reply_date"]),
        [t for t in row["reply_types"].split(";") if t],
        words,
    )


def run_letter(args: argparse.Namespace) -> int:
    try:
        letter = render(
            args.kind,
            args.notice_id,
            data_dir=args.data_dir,
            build_dir=args.build_dir,
            preview_url=args.preview_url or "",
            brand=args.brand or Locale.load("ro")("site.brand"),
        )
    except (ReplyError, KeyError, fnd.MissingBuildFile, ValueError) as exc:
        print(f"reply-letter: {exc}", file=sys.stderr)
        return 1
    folder = args.out / args.notice_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{args.kind}.txt"
    path.write_text(letter.text(), encoding="utf-8")
    out = _stdout()
    out.write(letter.text())
    out.write(f"\n(written to {path.as_posix()})\n")
    if not Letters.load().reviewed:
        out.write("DRAFT: the letters have not passed T-054 stage 1; do not send them.\n")
    return 0


# --- registration --------------------------------------------------------------------------------


def _stdout() -> io.TextIOBase:
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(encoding="utf-8", errors="backslashreplace")
    return out


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--build-dir", type=Path, default=Path("build"), help="default: build")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="default: data")


def register(subparsers: "Subparsers") -> None:
    notice = subparsers.add_parser(
        "reply-notice",
        help="Prepare (and with --record, record) right-of-reply notices (T-053).",
        description=(
            "Prepare one right-of-reply notice per house from the current build: the snapshot of "
            "its findings and the notification and reminder letters, written to "
            "build/replies/<notice_id>/. With --record, append the notices and snapshots to "
            "data/replies/ (only after the owner has sent the letters, with --date the sending "
            "date). See docs/RIGHT_OF_REPLY.md."
        ),
    )
    _common(notice)
    notice.add_argument("--preview-url", required=True, help="origin of the pre-launch preview")
    notice.add_argument("--pollster", action="append", help="one house (repeatable; default: all)")
    notice.add_argument("--kind", choices=KINDS, help="default: initial, or update after a notice")
    notice.add_argument("--date", type=_iso_date, help="sending date (default: today)")
    notice.add_argument("--data-version", help="default: computed from git (ADR-0019 D3)")
    notice.add_argument("--brand", help="default: site.brand of the locale")
    notice.add_argument(
        "--out", type=Path, default=Path("build/replies"), help="default: build/replies"
    )
    notice.add_argument("--record", action="store_true", help="append to data/replies/")
    notice.set_defaults(handler=run_notice)

    check_parser = subparsers.add_parser(
        "reply-check",
        help="Compare the build with the last right-of-reply notice of every house (T-053).",
        description=(
            "List what changed in every house's findings since its last notice, material changes "
            "first (docs/RIGHT_OF_REPLY.md §8). The exit code is 1 on a material change; with "
            "--publication also if a house was never notified or a period is still open."
        ),
    )
    _common(check_parser)
    check_parser.add_argument("--publication", action="store_true", help="gate a public deploy")
    check_parser.add_argument("--date", type=_iso_date, help="'today' (default: today)")
    check_parser.add_argument("--verbose", action="store_true", help="also list minor changes")
    check_parser.set_defaults(handler=run_check)

    letter = subparsers.add_parser(
        "reply-letter",
        help="Render a right-of-reply letter for a recorded notice (T-053).",
        description="Render one of the three letters of docs/RIGHT_OF_REPLY.md §4 for a notice.",
    )
    _common(letter)
    letter.add_argument("kind", choices=("notification", "reminder", "acknowledgement"))
    letter.add_argument("notice_id")
    letter.add_argument("--preview-url", help="origin of the pre-launch preview")
    letter.add_argument("--brand", help="default: site.brand of the locale")
    letter.add_argument(
        "--out", type=Path, default=Path("build/replies"), help="default: build/replies"
    )
    letter.set_defaults(handler=run_letter)

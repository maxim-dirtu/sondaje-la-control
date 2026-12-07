"""The pre-launch wording scan of generated public text (T-054 point a).

``sondaje wording-scan`` renders public texts with the values of the current ``build/`` and
checks the filled-in text, not only the templates:

- **excluded words and characters** of ``excluded_words.toml`` (:mod:`sondaje.wording`);
- **a grade without its labels**: every grade letter carries "provizorie" (ADR-0010; the MVP has
  no final grade) and its certainty in the same line (copy-guidelines §8);
- **a number without its uncertainty**: a value in percentage points needs an interval, "≈",
  or the "no interval" wording in the same line (copy-guidelines §5);
- **a contact detail** (an email address or a Romanian phone number): contact details never
  enter generated text or the repository (RIGHT_OF_REPLY.md §10);
- **an unfilled value**: a placeholder left in braces, or ``None`` / ``nan``;
- **a dangling linker**: ``{n:de}`` with no noun after it ("peste limita de 300 de.").

Stage 1 of T-054 covers the three right-of-reply letters (every variant, for every house of the
build) and the card's reply copy (``locale/ro.toml`` ``[reply]``, ``grade.reply_line``). T-055
adds the share previews (source ``previews``: ``og:title``, ``og:description``, the caption,
``og:image:alt`` and the text drawn into every ``og.png``). Stage 2
adds the pages, the share images and the exports as further *sources*: a source is a function
that yields :class:`Text` items, and every check runs on every item. The check words come from
the site locale, so that a change of wording there changes the scan with it.
"""

import argparse
import datetime as dt
import re
import sys
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from sondaje import replies, wording
from sondaje.replies import findings as fnd
from sondaje.replies.command import pollster_names
from sondaje.replies.letters import Letters, Notice, strings_of
from sondaje.replies.version import VersionError, data_version
from sondaje.site.fmt import Locale

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

PREVIEW_URL = "https://prelaunch.example.pages.dev"
"""A stand-in origin: the scan checks the wording, not the deploy."""

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\d)(?:\+40|0040|0)\s?[237]\d{1,2}[\s./-]?\d{3}[\s./-]?\d{3,4}(?!\d)")
LEFTOVER = re.compile(r"\{[^{}\n]*\}|[{}]|(?<![^\W\d_])(?:None|nan|NaN)(?![^\W\d_])")
POINTS = re.compile(r"\d(?:[\d.]*\d)?(?:,\d+)?\s*p\.p\.")
DANGLING_DE = re.compile(r"\d+ de(?=\s*(?:[.,;:!?)]|$))", re.MULTILINE)
"""``{n:de}`` with no noun after it ("limita de 300 de."): the linker needs its noun."""
UNCERTAINTY_MARKERS = ("interval", "\u2248", "\u2026", "nu se poate deosebi de zero", "marja")
"""Wording that gives a number its uncertainty (copy-guidelines §3 and §5)."""


@dataclass(frozen=True)
class Text:
    """One generated public text: where it comes from, and the text as a reader gets it."""

    source: str
    text: str
    placeholders: bool = False
    """True for a template whose ``{name}`` placeholders are left in on purpose."""


@dataclass(frozen=True)
class Issue:
    source: str
    check: str
    found: str
    detail: str

    def __str__(self) -> str:
        return f"{self.source}: [{self.check}] {self.found!r}: {self.detail}"


# --- checks -----------------------------------------------------------------------------------


class Checker:
    def __init__(self, site: Locale | None = None, words: wording.ExcludedWords | None = None):
        self.site = site or Locale.load("ro")
        self.words = words or wording.load()
        provisional, final = self.site("grade.label"), self.site("grade.label_final")
        self.provisional = _label_regex(provisional)
        self.any_grade = _label_regex(final)
        self.certainty = [self.site(f"states.certainty_{c}") for c in ("low", "medium", "high")]

    def check(self, item: Text) -> list[Issue]:
        issues = [
            Issue(item.source, "excluded", hit.found, str(hit))
            for hit in self.words.scan(item.text, placeholders=item.placeholders)
        ]
        if item.placeholders:
            return issues
        for line in item.text.splitlines():
            issues += self._line(item.source, line)
        issues += [
            Issue(item.source, "contact", m.group(0), "no contact detail in generated text")
            for regex in (EMAIL, PHONE)
            for m in regex.finditer(item.text)
        ]
        issues += [
            Issue(item.source, "unfilled", m.group(0), "a value was not filled in")
            for m in LEFTOVER.finditer(item.text)
        ]
        issues += [
            Issue(item.source, "linker", m.group(0), "'{n:de}' needs the noun after it")
            for m in DANGLING_DE.finditer(item.text)
        ]
        return issues

    def _line(self, source: str, line: str) -> list[Issue]:
        issues = []
        labelled = [m.span() for m in self.provisional.finditer(line)]
        for m in self.any_grade.finditer(line):
            if not any(a <= m.start() and m.end() <= b for a, b in labelled):
                issues.append(
                    Issue(source, "grade", m.group(0), "a grade needs 'provizorie' (ADR-0010)")
                )
        if labelled and not any(c in line for c in self.certainty):
            issues.append(
                Issue(source, "grade", line.strip(), "a grade needs its certainty in the line")
            )
        lowered = line.lower()
        if POINTS.search(line) and not any(m in lowered for m in UNCERTAINTY_MARKERS):
            issues.append(
                Issue(source, "uncertainty", line.strip(), "a value in p.p. needs its interval")
            )
        return issues

    def run(self, texts: Iterable[Text]) -> list[Issue]:
        return [issue for item in texts for issue in self.check(item)]


def _label_regex(template: str) -> re.Pattern[str]:
    """A grade label template ("Notă provizorie {grade}") as a regex for any grade letter."""
    before, _, after = template.partition("{grade}")
    words = r"\s+".join(re.escape(w) for w in before.split())
    tail = re.escape(after.strip())
    return re.compile(rf"(?<![^\W\d_])(?i:{words})\s+[A-F](?![^\W\d_]){tail}")


# --- sources: the right-of-reply letters (stage 1) --------------------------------------------


@dataclass(frozen=True)
class LetterSettings:
    build_dir: Path
    data_dir: Path
    notice_date: dt.date
    data_version: str
    preview_url: str = PREVIEW_URL
    brand: str = ""


def letter_texts(settings: LetterSettings, letters: Letters | None = None) -> Iterator[Text]:
    """Every variant of the three letters, for every house of the build, filled in.

    Per house: the initial and the update notification (the update names every part of the card
    that can change), the reminder, an acknowledgement of the three reply types with a text
    before the deadline, one of "no comment", and one of a too-long statement after the
    deadline. Then the card's reply copy for the house, and the templates themselves.
    """
    letters = letters or Letters.load()
    site = letters.site
    brand = settings.brand or site("site.brand")
    snapshots = fnd.build_snapshots(settings.build_dir)
    min_elections = fnd.min_grade_elections(settings.build_dir)
    names = pollster_names(settings.data_dir)
    every_part = list(dict.fromkeys(fnd.CATEGORY.values()))
    every_type = ["data_correction", "methodological_objection", "statement"]
    for pollster_id, house in sorted(snapshots.items()):
        notice = Notice(
            pollster_id=pollster_id,
            pollster=names.get(pollster_id, pollster_id),
            kind="initial",
            data_version=settings.data_version,
            notice_date=settings.notice_date,
            deadline=replies.default_deadline(settings.notice_date),
            preview_url=settings.preview_url,
            brand=brand,
        )
        update = Notice(
            **{
                **notice.__dict__,
                "kind": "update",
                "previous_notice_date": settings.notice_date - dt.timedelta(days=30),
            }
        )
        early = settings.notice_date + dt.timedelta(days=3)
        late = notice.deadline + dt.timedelta(days=2)
        rendered = {
            "notification": letters.notification(notice, house, min_elections),
            "notification-update": letters.notification(update, house, min_elections, every_part),
            "reminder": letters.reminder(notice),
            "acknowledgement": letters.acknowledgement(notice, early, every_type, 120),
            "acknowledgement-no-comment": letters.acknowledgement(notice, early, ["no_comment"]),
            "acknowledgement-late-long": letters.acknowledgement(
                notice, late, ["statement"], replies.MAX_STATEMENT_WORDS + 100
            ),
        }
        for name, letter in rendered.items():
            yield Text(f"{pollster_id}/{name}", letter.text())
        yield Text(f"{pollster_id}/card-reply", card_reply(site, notice, early, late))
    yield Text("letters_ro.toml", "\n".join(strings_of(letters.strings)), placeholders=True)
    yield Text("ro.toml [reply]", "\n".join(strings_of(site.raw("reply"))), placeholders=True)


CARD_KEYS = ("grade.reply_line", "grade.reply_link")
"""The grade block's reply copy; every key of ``[reply]`` follows (RIGHT_OF_REPLY.md §6)."""


def card_reply(site: Locale, notice: Notice, early: dt.date, late: dt.date) -> str:
    """The card's reply copy for one house, every state filled in as T-052 will render it."""
    values = {
        "name": notice.pollster,
        "date": site.date(early.isoformat()),
        "data_date": site.date(notice.data_date),
        "deadline": site.date(notice.deadline.isoformat()),
    }
    lines = []
    for key in (*CARD_KEYS, *(f"reply.{k}" for k in site.raw("reply"))):
        if key == "reply.received_late":
            lines.append(site(key, **{**values, "date": site.date(late.isoformat())}))
        else:
            lines.append(site(key, **values))
    return "\n".join(lines) + "\n"


SOURCES: dict[str, Callable[[LetterSettings], Iterator[Text]]] = {"letters": letter_texts}
"""The scanned sources by name. Stage 2 of T-054 adds pages, images and exports here."""


def preview_texts(settings: LetterSettings) -> Iterator[Text]:
    """Every share preview of the public site, filled in from the build (T-055).

    Per shareable page and once for the generic preview: ``og:title``, ``og:description``, the
    caption of the share control, ``og:image:alt`` and the text drawn into ``og.png``, one line
    per unit a reader sees together. Then the templates of ``[preview]`` and ``[caption]``.
    """
    from sondaje.site.data import load_site_data
    from sondaje.site.modes import DEFAULT_ORIGIN, PUBLIC, SiteConfig
    from sondaje.site.pages import SiteBuilder

    site = Locale.load("ro")
    date = settings.data_version[:10] if settings.data_version[:4].isdigit() else ""
    config = SiteConfig(
        mode=PUBLIC, origin=DEFAULT_ORIGIN, data_date=date, data_version=settings.data_version
    )
    builder = SiteBuilder(
        load_site_data(settings.build_dir, settings.data_dir), site, config=config
    )
    generic = False
    for page in builder.pages():
        share = page.share
        if share is None or (not share.shareable and generic):
            continue
        generic = generic or not share.shareable
        name = share.route if share.shareable else "/ (generic)"
        yield Text(f"preview{name}", share.scan_text())
    for section in ("preview", "caption"):
        yield Text(
            f"ro.toml [{section}]", "\n".join(strings_of(site.raw(section))), placeholders=True
        )


SOURCES["previews"] = preview_texts


# --- command ----------------------------------------------------------------------------------


def write_texts(texts: list[Text], out: Path) -> None:
    """Write each filled-in text to ``out/<source>.txt`` (the adversarial review reads these)."""
    for item in texts:
        if item.placeholders:
            continue
        path = out / f"{item.source}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(item.text, encoding="utf-8")


def run(args: argparse.Namespace) -> int:
    try:
        version = args.data_version or data_version(Path.cwd())
    except VersionError as exc:
        print(f"wording-scan: {exc}", file=sys.stderr)
        return 1
    settings = LetterSettings(
        build_dir=args.build_dir,
        data_dir=args.data_dir,
        notice_date=args.date or dt.date.today(),
        data_version=version,
    )
    try:
        texts = [t for name in args.source or list(SOURCES) for t in SOURCES[name](settings)]
    except fnd.MissingBuildFile as exc:
        print(f"wording-scan: {exc}", file=sys.stderr)
        return 1
    if args.out:
        write_texts(texts, args.out)
    issues = Checker().run(texts)
    out = sys.stdout
    if hasattr(out, "reconfigure"):
        out.reconfigure(encoding="utf-8", errors="backslashreplace")
    for issue in issues:
        out.write(f"{issue}\n")
    rendered = sum(1 for t in texts if not t.placeholders)
    out.write(
        f"wording-scan: {len(texts)} text(s) ({rendered} filled in, "
        f"{len(texts) - rendered} template file(s)), {len(issues)} issue(s)\n"
    )
    return 1 if issues else 0


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "wording-scan",
        help="Scan generated public text for excluded words and missing labels (T-054).",
        description=(
            "Render the public texts with the values of the current build and scan the filled-in "
            "text: excluded words and characters (excluded_words.toml), a grade without "
            "'provizorie' and its certainty, a value in p.p. without its interval, a contact "
            "detail, an unfilled value. Stage 1 of T-054 covers the right-of-reply letters and "
            "the card's reply copy; T-055 adds the share previews (og: text and the text of "
            "every og.png). The exit code is 1 on any issue. Run 'sondaje pipeline' first."
        ),
    )
    parser.add_argument("--build-dir", type=Path, default=Path("build"), help="default: build")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="default: data")
    parser.add_argument("--source", action="append", choices=sorted(SOURCES), help="default: all")
    parser.add_argument("--date", type=dt.date.fromisoformat, help="notice date (default: today)")
    parser.add_argument("--data-version", help="default: computed from git (ADR-0019 D3)")
    parser.add_argument(
        "--out", type=Path, help="also write every filled-in text under this folder"
    )
    parser.set_defaults(handler=run)

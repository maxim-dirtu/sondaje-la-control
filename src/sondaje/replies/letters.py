"""The three right-of-reply texts and their rendering (docs/RIGHT_OF_REPLY.md §4).

The Romanian texts live in ``letters_ro.toml`` next to this module (copy-guidelines §1: no
Romanian in code). Every placeholder is filled here from the record (``data/replies/``), the
notified snapshot and the procedure's parameters, so that a letter never carries a number or a
date typed by hand. Dates and the grade wording come from the site locale (``site/locale``), so
that a letter says exactly what the card says.
"""

import datetime as dt
import hashlib
import json
import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from sondaje import replies
from sondaje.replies.findings import Finding
from sondaje.replies.version import DIRTY
from sondaje.site import routes
from sondaje.site.fmt import Locale

REPO_URL = "https://github.com/maxim-dirtu/sondaje-la-control"
PROCEDURE_URL = f"{REPO_URL}/blob/main/docs/RIGHT_OF_REPLY.md"
REVIEW_PASSED = "passed"
SITE_KEYS = (
    "site.brand",
    "grade.label",
    "grade.label_final",
    "grade.insufficient",
    "states.no_grade",
    "states.no_grade_reason",
    "states.certainty_low",
    "states.certainty_medium",
    "states.certainty_high",
    "common.list_sep",
    "common.list_and",
    "common.months",
    "common.count_linker",
    "common.na",
)
"""The site locale strings that a letter can contain (the card's grade wording, lists, dates)."""


def data_url(pollster_id: str, ref: str = "main") -> str:
    """The house's poll files on the public repository (polls, toplines, sources) at ``ref``."""
    return f"{REPO_URL}/tree/{ref}/data/polls/{pollster_id}"


def spec_url(ref: str = "main") -> str:
    """METHODOLOGY.md on the public repository at ``ref``."""
    return f"{REPO_URL}/blob/{ref}/docs/METHODOLOGY.md"


@dataclass(frozen=True)
class Letter:
    subject: str
    body: str

    def text(self) -> str:
        """The letter as the owner copies it into an email: the subject line, then the body."""
        return f"Subject: {self.subject}\n\n{self.body.rstrip()}\n"


@dataclass(frozen=True)
class Notice:
    """The values of one notice that the letters use."""

    pollster_id: str
    pollster: str
    kind: str
    data_version: str
    notice_date: dt.date
    deadline: dt.date
    preview_url: str
    brand: str
    previous_notice_date: dt.date | None = None

    @property
    def data_date(self) -> str:
        return self.data_version.split(".", 1)[0]

    @property
    def ref(self) -> str:
        """The commit of ``data_version``, so that the data and spec links show what was sent."""
        _, _, commit = self.data_version.partition(".")
        return commit.removesuffix(DIRTY) or "main"

    @property
    def pollster_url(self) -> str:
        return self.preview_url.rstrip("/") + routes.pollster(self.pollster_id)

    @property
    def methodology_url(self) -> str:
        return self.preview_url.rstrip("/") + routes.METHODOLOGY


class Letters:
    """``letters_ro.toml`` with the site locale for dates and grade wording."""

    def __init__(self, strings: dict[str, Any], site: Locale | None = None) -> None:
        self.strings = strings
        self.t = Locale(strings)
        self.site = site or Locale.load("ro")

    @classmethod
    def load(cls, path: Path | None = None) -> "Letters":
        if path is None:
            text = resources.files("sondaje.replies").joinpath("letters_ro.toml").read_text("utf-8")
        else:
            text = path.read_text(encoding="utf-8")
        return cls(tomllib.loads(text))

    @property
    def reviewed(self) -> bool:
        """Whether T-054 stage 1 passed these exact texts.

        ``[review] status`` is "passed" and ``reviewed_digest`` is the :meth:`texts_digest` of the
        current texts, so that a text changed after the review counts as not reviewed.
        """
        review = self.strings.get("review", {})
        return (
            review.get("status") == REVIEW_PASSED
            and review.get("reviewed_digest") == self.texts_digest()
        )

    def texts_digest(self) -> str:
        """SHA-256 of every text a letter can contain: ``letters_ro.toml`` without ``[review]``
        and the :data:`SITE_KEYS` of the site locale."""
        letters = {key: value for key, value in self.strings.items() if key != "review"}
        site = {key: self.site.raw(key) for key in SITE_KEYS}
        payload = json.dumps({"letters": letters, "site": site}, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    # --- shared values -------------------------------------------------------------------------

    def _common(self, notice: Notice) -> dict[str, Any]:
        date = self.site.date
        return {
            "brand": notice.brand,
            "pollster": notice.pollster,
            "preview_url": notice.preview_url,
            "pollster_url": notice.pollster_url,
            "methodology_url": notice.methodology_url,
            "spec_url": spec_url(notice.ref),
            "data_url": data_url(notice.pollster_id, notice.ref),
            "procedure_url": PROCEDURE_URL,
            "data_version": notice.data_version,
            "data_date": date(notice.data_date),
            "notice_date": date(notice.notice_date.isoformat()),
            "deadline": date(notice.deadline.isoformat()),
            "period_days": replies.PERIOD_DAYS,
            "extension_days": replies.MAX_EXTENSION_DAYS,
            "answer_days": replies.ANSWER_DAYS,
            "late_days": replies.LATE_STATEMENT_DAYS,
            "check_days": replies.EDIT_CHECK_WORKING_DAYS,
            "max_words": replies.MAX_STATEMENT_WORDS,
        }

    def join(self, items: list[str]) -> str:
        if len(items) <= 1:
            return "".join(items)
        sep, last = self.site("common.list_sep"), self.site("common.list_and")
        return sep.join(items[:-1]) + last + items[-1]

    def grade_line(self, notice: Notice, findings: Iterable[Finding], min_elections: int) -> str:
        """The card's grade wording (copy-guidelines §8): never a letter without "provizorie"."""
        values = {f.kind: f.value for f in findings if not f.key}
        status = values.get("grade_status")
        if status == "graded" and "grade" in values:
            key = "grade.label" if values.get("provisional") == "true" else "grade.label_final"
            return self.t(
                "grade_line.graded",
                label=self.site(key, grade=values["grade"]),
                certainty=self.site(f"states.certainty_{values['certainty']}"),
                pollster=notice.pollster,
                n=int(values.get("n_elections", "0")),
            )
        if status == "no_grade_yet":
            reason = self.site(
                "states.no_grade_reason",
                min=min_elections,
                name=notice.pollster,
                n=int(values.get("n_elections", "0")),
            )
            return self.t("grade_line.no_grade", label=self.site("states.no_grade"), reason=reason)
        return self.t("grade_line.other", label=self.site("grade.insufficient"))

    # --- the three texts -----------------------------------------------------------------------

    def notification(
        self,
        notice: Notice,
        findings: Iterable[Finding],
        min_elections: int,
        changed_categories: Iterable[str] = (),
    ) -> Letter:
        values = self._common(notice)
        findings = list(findings)
        values["grade_line"] = self.grade_line(notice, findings, min_elections)
        graded = any(f.kind == "grade_status" and f.value == "graded" for f in findings)
        values["grade_note"] = self.t(
            "grade_note.graded" if graded else "grade_note.ungraded", **values
        )
        if notice.kind == "initial":
            subject = self.t("notification.subject_initial", **values)
            context = self.t("notification.context_initial", **values)
        else:
            if notice.previous_notice_date is None:
                raise ValueError("an update notice needs the date of the previous notice")
            parts = list(dict.fromkeys(changed_categories))
            if not parts:
                raise ValueError("an update notice needs at least one material change")
            subject = self.t("notification.subject_update", **values)
            context = self.t(
                "notification.context_update",
                **values,
                previous_notice_date=self.site.date(notice.previous_notice_date.isoformat()),
                changes=self.join([self.t(f"notification.change.{c}") for c in parts]),
            )
        return Letter(subject, self.t("notification.body", **values, context=context))

    def reminder(self, notice: Notice) -> Letter:
        values = self._common(notice)
        return Letter(self.t("reminder.subject", **values), self.t("reminder.body", **values))

    def acknowledgement(
        self,
        notice: Notice,
        reply_date: dt.date,
        reply_types: Iterable[str],
        statement_words: int | None = None,
    ) -> Letter:
        values = self._common(notice)
        reply_types = list(reply_types)
        if "no_comment" in reply_types and len(reply_types) > 1:
            raise ValueError("'no_comment' cannot be acknowledged together with another reply type")
        values["reply_date"] = self.site.date(reply_date.isoformat())
        answer_by = reply_date + dt.timedelta(days=replies.ANSWER_DAYS)
        values["answer_by"] = self.site.date(answer_by.isoformat())
        paragraphs = [self.t("acknowledgement.intro", **values)]
        for reply_type in reply_types:
            key = reply_type
            if reply_type == "statement" and (statement_words or 0) > replies.MAX_STATEMENT_WORDS:
                key = "statement_too_long"
            paragraphs.append(
                self.t(f"acknowledgement.{key}", **values, words=statement_words or 0)
            )
        late = reply_date > notice.deadline
        paragraphs.append(
            self.t(
                "acknowledgement.closing_late" if late else "acknowledgement.closing_open", **values
            )
        )
        paragraphs.append(self.t("acknowledgement.closing", **values))
        body = "\n".join(paragraphs[:-2]) + "\n\n" + "\n\n".join(paragraphs[-2:])
        return Letter(self.t("acknowledgement.subject", **values), body)


def strings_of(node: object) -> list[str]:
    """Every string of a TOML table (for the wording scan)."""
    if isinstance(node, str):
        return [node]
    if isinstance(node, Mapping):
        return [s for value in node.values() for s in strings_of(value)]
    if isinstance(node, list):
        return [s for value in node for s in strings_of(value)]
    return []

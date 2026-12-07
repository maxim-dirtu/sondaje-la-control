"""The right-of-reply section of a pollster card (T-053 slot spec, docs/RIGHT_OF_REPLY.md §6).

The card section "the house's reply" (``grade.reply_link``, anchor ``#replica``) reads the public
record in ``data/replies/`` (DATA_MODEL.md §11) as stored: the newest notice of the house drives
the state, older notices with a reply are listed under ``reply.earlier``. States:

- ``replied`` with ``published = true``: the reply date (``reply.received``, or
  ``reply.received_late`` after the deadline), then the house's own text, verbatim, with its line
  breaks, as a quotation (``<blockquote class="reply-text">``: the wording scan leaves it out,
  because the house's words are not our copy, copy-guidelines §6), and ``reply.house_link`` when
  the house published it. With a ``.answer.txt``, the house's text is an objection and our answer
  follows (``reply.objection_title``, ``reply.answer_title``; the answer's date is
  ``acknowledged_date``, else ``reply_date``);
- ``replied`` with ``published = false``: ``reply.no_text``;
- ``open``: ``reply.open``, in pre-launch mode only (T-054 adversarial finding 22: a public
  build is gated by ``reply-check --publication``, so an open period is never published);
- ``no_reply``: ``reply.no_reply``.

A house without a notice has no section, and its grade block carries no ``grade.reply_line``
(the line says the house received the results, which only a notice makes true).
"""

from functools import cached_property
from typing import TYPE_CHECKING, Any

from sondaje.replies import record as reply_record
from sondaje.site import routes

if TYPE_CHECKING:
    from sondaje.site.pages import SiteBuilder

REPLIED = "replied"
OPEN = "open"
NO_REPLY = "no_reply"


def _true(value: str) -> bool:
    return value.strip().lower() == "true"


class ReplyViews:
    """Mixin of :class:`~sondaje.site.pages.SiteBuilder` for the right-of-reply record."""

    @cached_property
    def reply_record(self: "SiteBuilder") -> reply_record.Record:
        return reply_record.load(self.data.data_dir)

    def _reply_text(self: "SiteBuilder", notice_id: str, answer: bool = False) -> str:
        path = self.reply_record.text_path(notice_id, answer=answer)
        if not path.is_file():
            return ""
        return path.read_text(encoding="utf-8").replace("\r\n", "\n").strip("\n")

    def _reply_item(self: "SiteBuilder", notice: dict[str, str]) -> dict[str, Any] | None:
        t = self.t
        name = self.house_label(notice["pollster_id"])
        status = notice["status"]
        deadline = t.date(notice["deadline"])
        item: dict[str, Any] = {
            "notice_id": notice["notice_id"],
            "status": status,
            "line": "",
            "text": "",
            "answer": "",
            "answer_title": "",
            "link": "",
            "link_label": "",
        }
        if status == OPEN:
            if self.config.public:
                return None
            item["line"] = t("reply.open", deadline=deadline)
        elif status == NO_REPLY:
            item["line"] = t("reply.no_reply", deadline=deadline)
        elif status == REPLIED:
            date = t.date(notice["reply_date"])
            if not _true(notice.get("published", "")):
                item["line"] = t("reply.no_text", date=date)
                return item
            if notice["reply_date"] > notice["deadline"]:
                item["line"] = t("reply.received_late", date=date, deadline=deadline)
            else:
                item["line"] = t(
                    "reply.received",
                    date=date,
                    data_date=t.date(notice["data_version"].split(".", 1)[0]),
                )
            item["text"] = self._reply_text(notice["notice_id"])
            answer = self._reply_text(notice["notice_id"], answer=True)
            if answer:
                item["answer"] = answer
                item["answer_title"] = t(
                    "reply.answer_title",
                    date=t.date(notice.get("acknowledged_date") or notice["reply_date"]),
                )
            if notice.get("reply_url"):
                item["link"] = notice["reply_url"]
                item["link_label"] = t("reply.house_link", name=name)
        else:
            return None
        return item

    def reply_section(self: "SiteBuilder", pollster_id: str) -> dict[str, Any] | None:
        """The card's ``#replica`` section, or None when the house has no notice to show."""
        notices = list(reversed(self.reply_record.notices_of(pollster_id)))
        if not notices:
            return None
        current = self._reply_item(notices[0])
        earlier = [
            item
            for item in (self._reply_item(n) for n in notices[1:])
            if item is not None and item["status"] == REPLIED
        ]
        if current is None and not earlier:
            return None
        return {
            "anchor": routes.REPLY_ANCHOR,
            "current": current,
            "earlier": earlier,
            "procedure": routes.repository_file("docs/RIGHT_OF_REPLY.md"),
        }

    def reply_line(self: "SiteBuilder", pollster_id: str) -> str:
        """``grade.reply_line`` in public mode, for a house that was notified."""
        if not self.config.public or not self.reply_record.notices_of(pollster_id):
            return ""
        return self.t("grade.reply_line", name=self.house_label(pollster_id))

    def replied_houses(self: "SiteBuilder") -> list[dict[str, str]]:
        """Cards with a section to show, for the corrections slot of ``/pentru-jurnalisti/``."""
        return [
            {
                "house": self.house_label(pid),
                "route": f"{routes.pollster(pid)}#{routes.REPLY_ANCHOR}",
            }
            for pid in self.data.pollster_ids
            if self.reply_section(pid) is not None
        ]

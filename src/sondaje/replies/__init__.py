"""The right of reply for pollsters (T-053; docs/RIGHT_OF_REPLY.md).

Before a house's findings and provisional grade are published, the house receives them and can
reply. This package holds what the procedure needs in code:

- the procedure's fixed parameters (below), shared by the commands and by ``sondaje validate``;
- :mod:`sondaje.replies.findings`: the snapshot of one house's findings in ``build/`` and the
  comparison of a build with the last notified snapshot (what counts as a material change);
- :mod:`sondaje.replies.letters`: the three Romanian texts (``letters_ro.toml``) and their
  rendering with values from the record and the build;
- :mod:`sondaje.replies.version`: ``data_version`` as ADR-0019 D3 defines it;
- :mod:`sondaje.replies.command`: ``sondaje reply-notice``, ``reply-check`` and ``reply-letter``.

The record itself is ``data/replies/`` (DATA_MODEL.md §11). Contact details never enter it.
"""

import datetime as dt
import re

PERIOD_DAYS = 14
"""Calendar days from the notice to the deadline (RIGHT_OF_REPLY.md §3, decision 1)."""

REMINDER_AFTER_DAYS = 7
"""The single reminder goes out this many days after the notice, if there is no reply yet."""

MAX_EXTENSION_DAYS = 7
"""A house may ask once, before the deadline, for at most this many extra days."""

ANSWER_DAYS = 10
"""We answer a methodological objection within this many calendar days of receiving it."""

LATE_STATEMENT_DAYS = 7
"""A statement received after the deadline is published within this many calendar days of
receipt, or at the launch if the site is not public yet (RIGHT_OF_REPLY.md §3; owner, PR #63)."""

EDIT_CHECK_WORKING_DAYS = 3
"""Working days a house has to check its statement after personal data are removed, unless it
confirms sooner (RIGHT_OF_REPLY.md §5.3; owner, PR #63)."""

MAX_STATEMENT_WORDS = 300
"""The longest house text that the site shows (RIGHT_OF_REPLY.md §5, decision 3)."""

DATA_VERSION_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\.[0-9a-f]{7,40}$")
"""``{data_date}.{short hash}`` (ADR-0019 D3); a ``-dirty`` build is never notified."""

SUFFIX_RE = re.compile(r"^[a-z0-9]+$")


def default_deadline(notice_date: dt.date) -> dt.date:
    return notice_date + dt.timedelta(days=PERIOD_DAYS)


def notice_id(pollster_id: str, notice_date: dt.date, suffix: str | None = None) -> str:
    """``<pollster_id>-<YYYYMMDD>[-<suffix>]`` (DATA_MODEL.md §11.2, R-110)."""
    base = f"{pollster_id}-{notice_date:%Y%m%d}"
    return f"{base}-{suffix}" if suffix else base


def notice_id_matches(value: str, pollster_id: str, notice_date: dt.date) -> bool:
    """Whether ``value`` is the notice ID of this house and date, with or without a suffix."""
    base = notice_id(pollster_id, notice_date)
    if value == base:
        return True
    return value.startswith(f"{base}-") and bool(SUFFIX_RE.match(value[len(base) + 1 :]))


def word_count(text: str) -> int:
    """Words as a reader counts them: runs of letters or digits (``p.p.`` is one word)."""
    return len(re.findall(r"[^\W_]+(?:[.'\u2019-][^\W_]+)*", text))

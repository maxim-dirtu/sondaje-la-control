"""Pages of the public URL scheme beyond the prototype screens (T-052).

- the **pooled single finding** ``/constatari/{p}/{lean}/toate/finale/`` (sharing.md §4.1, the
  T-045 Follow-up): one page per row of ``build/bayes/bias.csv``, with the stored ``m̄``, its 90%
  interval and ``P(side)``, ``b`` as context, and the per-election ``m`` and ``gamma`` of
  ``house_election_error.csv`` (T-052 Decision 2: the per-election ``m`` lives here, not on the
  card). A row without an estimate shows its stored reason, never a number (§4.2);
- the **comparisons** ``/comparatie/{p1}/…/`` for every canonical selection of 2 to 4 houses with
  a card (sharing.md §5), and the picker ``/comparatie/`` that lists them (no script: every
  choice is a link to a canonical URL);
- the 404 page, the notice of a retired URL (sharing.md §2), the production
  **placeholder** (ADR-0019 D3) and the page ``/pentru-jurnalisti/`` (T-057: reuse terms, how
  to cite, corrections and the right of reply, the public changelog, contact).

As everywhere on the site, values are read as stored; nothing here computes a metric.
"""

import itertools
from typing import TYPE_CHECKING, Any

import pandas as pd

from sondaje import changelog, replies
from sondaje.schema import CHANGE_TYPES, CHANGES
from sondaje.site import routes
from sondaje.site.result_first import _f, _present
from sondaje.site.trust_view import ESTIMATED, FEW_UNITS

if TYPE_CHECKING:
    from sondaje.site.pages import Page, SiteBuilder, SourceLinks

NOT_FOUND_FILE = "404.html"
CC_BY_DEED = "https://creativecommons.org/licenses/by/4.0/deed.ro"
"""The Romanian summary of CC BY 4.0 on the Creative Commons site (ADR-0014)."""
VERDICT_ORDER: tuple[str, ...] = (
    "constant_above",
    "constant_below",
    "close",
    "unclear",
    "insufficient_data",
)


class PublicPages:
    """Mixin of :class:`~sondaje.site.pages.SiteBuilder` for the pages listed above."""

    def _links(self: "SiteBuilder") -> "SourceLinks":
        from sondaje.site.pages import SourceLinks

        return SourceLinks(self.index, self.t)

    # --- pooled single findings -----------------------------------------------------------------

    def pooled_findings(self: "SiteBuilder") -> list["Page"]:
        if not self.bias_converged():
            return []
        return [self.pooled_finding(row) for _, row in self.data.bias.iterrows()]

    def pooled_finding(self: "SiteBuilder", row: pd.Series) -> "Page":
        t, data = self.t, self.data
        pid, lean = str(row["pollster_id"]), str(row["lean_id"])
        house = self.house_label(pid)
        entity = self.lean_label(lean, str(row["entities"]))
        cell = self.bias_cell(row, house)
        estimated = str(row["status"]) in ESTIMATED and _f(row["m_mean"]) is not None
        n = int(row["n_units"])
        if estimated:
            side, p = self.side_probability(row)
            values = {
                "n": n,
                "house": house,
                "party": entity,
                "value": t.number(abs(float(row["m_mean"])), 1),
                "low": t.signed(row["m_ci90_low"], 1),
                "high": t.signed(row["m_ci90_high"], 1),
            }
            if cell.get("clear"):
                finding = t(
                    "preview.metric_pooled",
                    side=t(f"preview.pooled_side_{side}"),
                    p=t.number(p, 2),
                    **values,
                )
            else:
                values["value"] = self.pp(row["m_mean"], 1)
                finding = t("preview.metric_pooled_ns", **values)
            tags = ["ci", "low"] + (["few"] if str(row["status"]) == FEW_UNITS else [])
        else:
            reason = self.reason_text(row["reason"]) or self.reason_text(row["status"])
            finding = t("pooled_finding.none", reason=reason)
            tags = ["na"]
        if _f(row["b_mean"]) is not None:
            b_text = t(
                "pooled_finding.b_body",
                value=self.pp(row["b_mean"], 1),
                interval=t.interval(row["b_ci90_low"], row["b_ci90_high"]),
            )
        else:
            b_text = t("pooled_finding.b_none", reason=self.reason_text(row["b_status"]))
        errors = data.house_election_error
        errors = errors[(errors["pollster_id"] == pid) & (errors["lean_id"] == lean)]
        order = {e: i for i, e in enumerate(data.election_ids)}
        errors = errors.assign(_o=errors["election_id"].map(order)).sort_values(["_o", "entity_id"])
        miss = data.election_miss
        per_election = []
        for _, err in errors.iterrows():
            ok = str(err["status"]) in ESTIMATED and _f(err["m_mean"]) is not None
            gamma = miss[(miss["election_id"] == err["election_id"]) & (miss["lean_id"] == lean)]
            gamma_ok = (
                not gamma.empty
                and str(gamma.iloc[0]["status"]) in ESTIMATED
                and _f(gamma.iloc[0]["gamma_mean"]) is not None
            )
            per_election.append(
                {
                    "election": self.election_label(str(err["election_id"])),
                    "route": routes.election(str(err["election_id"])),
                    "entity": self.entity_label(str(err["entity_id"])),
                    "swatch": self.entity_colour(str(err["entity_id"])),
                    "error": self.pp(err["e"], 1) if _present(err["e"]) else t("common.na"),
                    "m": self.pp(err["m_mean"], 1) if ok else t("common.not_available_short"),
                    "m_interval": t.interval(err["m_ci90_low"], err["m_ci90_high"])
                    if ok
                    else self.reason_text(err["reason"]),
                    "gamma": self.pp(gamma.iloc[0]["gamma_mean"], 1)
                    if gamma_ok
                    else t("common.not_available_short"),
                    "gamma_interval": t.interval(
                        gamma.iloc[0]["gamma_ci90_low"], gamma.iloc[0]["gamma_ci90_high"]
                    )
                    if gamma_ok
                    else "",
                }
            )
        route = routes.finding(pid, lean, routes.SCOPE_ALL, "final")
        return self._page(
            route,
            "pooled_finding.html.j2",
            "heatmap",
            f"{house} · {entity} · {t('pooled.title')}",
            self._links(),
            house=house,
            house_route=routes.pollster(pid),
            entity=entity,
            swatch=self.entity_colour(lean),
            finding=finding,
            tags=tags,
            meta=t(
                "pooled_finding.meta",
                n=t.count(n, "common.elections_one", "common.elections_many"),
            ),
            cell=cell,
            b_text=b_text,
            per_election=per_election,
            annulled_notice=t("pooled_finding.annulled")
            if any(self.annulled_caveat(str(e)) for e in errors["election_id"])
            else "",
            grid_route=routes.heatmap("final"),
        )

    # --- comparisons ------------------------------------------------------------------------------

    def comparison_sets(self: "SiteBuilder") -> list[tuple[str, ...]]:
        """Every canonical selection of 2 to 4 houses with a card (sharing.md §5)."""
        ids = sorted(self.data.pollster_ids)
        return [
            combo
            for k in range(routes.MIN_COMPARE, routes.MAX_COMPARE + 1)
            for combo in itertools.combinations(ids, k)
        ]

    def _verdict_counts(self: "SiteBuilder", election_id: str, pollster_id: str) -> list[str]:
        t, verdicts = self.t, self.data.verdicts
        rows = verdicts[
            (verdicts["election_id"] == election_id)
            & (verdicts["pollster_id"] == pollster_id)
            & (verdicts["entity_id"] != routes.OTHERS)
        ]
        counts = rows["verdict"].value_counts()
        return [
            t("compare.verdict_count", label=t(f"verdict.label_{v}"), n=int(counts[v]))
            for v in VERDICT_ORDER
            if v in counts and int(counts[v])
        ]

    def compare_page(self: "SiteBuilder", houses: tuple[str, ...]) -> "Page":
        t, data = self.t, self.data
        names = self.join([self.house_label(p) for p in houses])
        blocks = []
        for election_id in data.election_ids:
            ranks = data.baseline_rankings(election_id).set_index("pollster_id")
            polls = data.polls[data.polls["election_id"] == election_id]
            rows = []
            for pid in houses:
                has_polls = not polls[polls["pollster_id"] == pid].empty
                rank = ranks.loc[pid] if pid in ranks.index else None
                rows.append(
                    {
                        "house": self.house_label(pid),
                        "route": routes.pollster(pid),
                        "has_polls": has_polls,
                        "final": self.days(rank["days_before"])
                        if rank is not None
                        else self.last_eligible(election_id, pid),
                        "has_final": rank is not None,
                        "mae_common": t.number(rank["mae_common"], 2) if rank is not None else "",
                        "k_common": int(rank["k_common"]) if rank is not None else 0,
                        "ra": self.pp(rank["ra"]) if rank is not None else "",
                        "verdicts": self._verdict_counts(election_id, pid),
                    }
                )
            if not any(r["has_polls"] for r in rows):
                continue
            blocks.append(
                {
                    "election_id": election_id,
                    "label": self.election_label(election_id),
                    "route": routes.election(election_id),
                    "rows": rows,
                }
            )
        return self._page(
            routes.compare(*houses),
            "compare.html.j2",
            "pollsters",
            t("compare.title", houses=names),
            self._links(),
            houses=[
                {
                    "name": self.house_label(p),
                    "route": routes.pollster(p),
                    "grade": self.grade_state(p),
                }
                for p in houses
            ],
            names=names,
            conclusion=t("compare.conclusion", houses=names),
            blocks=blocks,
        )

    def compare_picker(self: "SiteBuilder") -> "Page":
        t = self.t
        sets = self.comparison_sets()
        groups = []
        for k in range(routes.MIN_COMPARE, routes.MAX_COMPARE + 1):
            items = [
                {
                    "label": self.join([self.house_label(p) for p in combo]),
                    "route": routes.compare(*combo),
                }
                for combo in sets
                if len(combo) == k
            ]
            if items:
                groups.append({"title": t("compare.picker_size", k=k), "links": items})
        return self._page(
            routes.COMPARE,
            "compare_picker.html.j2",
            "pollsters",
            t("compare.picker_title"),
            self._links(),
            conclusion=t(
                "compare.picker_conclusion", n=len(sets), houses=len(self.data.pollster_ids)
            ),
            groups=groups,
        )

    def compare_with(self: "SiteBuilder", pollster_id: str) -> list[tuple[str, str]]:
        """The "compare with" links of a card: the canonical pair with each other house (§5)."""
        return [
            (self.house_label(other), routes.compare(pollster_id, other))
            for other in self.data.pollster_ids
            if other != pollster_id
        ]

    # --- special pages ----------------------------------------------------------------------------

    def index_links(self: "SiteBuilder") -> list[tuple[str, str]]:
        t = self.t
        return [
            (t("nav.home"), routes.HOME),
            (t("nav.pollsters"), routes.POLLSTERS),
            (t("nav.elections"), routes.ELECTIONS),
            (t("nav.heatmap"), routes.heatmap(routes.DEFAULT_MEASURE)),
            (t("nav.methodology"), routes.METHODOLOGY),
        ]

    def not_found(self: "SiteBuilder") -> "Page":
        page = self._page(
            f"/{NOT_FOUND_FILE}",
            "not_found.html.j2",
            "",
            self.t("notfound.title"),
            self._links(),
            indexes=self.index_links(),
            pollster_ids=" ".join(self.data.pollster_ids),
            noindex=True,
        )
        page.context["canonical"] = ""
        page.file = NOT_FOUND_FILE
        page.sitemap = False
        return page

    def retired(self: "SiteBuilder", route: str) -> "Page":
        page = self._page(
            route,
            "retired.html.j2",
            "",
            self.t("retired.title"),
            self._links(),
            indexes=self.index_links(),
            changes=f"{routes.JOURNALISTS}#{routes.CHANGES_ANCHOR}",
            noindex=True,
        )
        page.sitemap = False
        # A notice is not the item that was shared: it gets the generic preview (T-055).
        self.use_generic_share(page)
        return page

    def placeholder(self: "SiteBuilder") -> "Page":
        page = self._page(
            routes.HOME, "placeholder.html.j2", "", self.t("site.placeholder_title"), self._links()
        )
        page.sitemap = False
        return page

    def journalists(self: "SiteBuilder") -> "Page":
        """``/pentru-jurnalisti/`` (sharing.md §12; T-057): reuse terms, how to cite, what the
        numbers mean, examples, data and method, corrections and the right of reply, the public
        changelog (``#modificari``, Decision 2) and the contact route (Decision 3)."""
        t, data, config = self.t, self.data, self.config
        brand = t("site.brand")
        date = t.date(config.data_date) if config.data_date else t.date(self.generated.isoformat())
        commit = self._version_commit(config.data_version)
        elections = data.election_ids
        examples = []
        if elections:
            examples.append(
                (
                    t("journalists.example_election", election=self.election_label(elections[-1])),
                    routes.election(elections[-1]),
                )
            )
        examples += [
            (t("pooled.title"), routes.heatmap("final")),
            (t("heatmap.title"), routes.heatmap(routes.DEFAULT_MEASURE)),
        ]
        sections = [
            ("despre", "about_title"),
            ("citare", "cite_title"),
            ("licenta", "licence_title"),
            ("cifre", "numbers_title"),
            ("exemple", "examples_title"),
            ("date", "data_title"),
            (routes.CORRECTIONS_ANCHOR, "corrections_title"),
            (routes.CHANGES_ANCHOR, "changes_title"),
            ("contact", "contact_title"),
        ]
        return self._page(
            routes.JOURNALISTS,
            "journalists.html.j2",
            "",
            t("journalists.title"),
            self._links(),
            toc=[(anchor, t(f"journalists.{key}")) for anchor, key in sections],
            cite_model=t(
                "reuse.attribution_text",
                brand=brand,
                title=t("journalists.cite_slot_title"),
                date=t("journalists.cite_slot_date"),
                url=t("journalists.cite_slot_url"),
            ),
            cite_example=t(
                "reuse.attribution_text",
                brand=brand,
                title=t("pooled.title"),
                date=date,
                url=config.absolute(routes.heatmap("final")),
            ),
            cite_short=t(
                "journalists.cite_short",
                brand=brand,
                host=config.origin.split("://", 1)[-1],
                date=date,
            ),
            version_link=routes.repository_tree(commit) if commit else "",
            numbers=[
                t("journalists.numbers_interval"),
                t("journalists.numbers_certainty", min=self.min_grade_elections()),
                t("journalists.numbers_baseline"),
                t("journalists.numbers_date"),
                t("journalists.numbers_link"),
            ],
            examples=examples,
            corrections=[
                t("journalists.how_answer", days=changelog.ACKNOWLEDGE_DAYS),
                t("journalists.how_check"),
                t("journalists.how_correct", days=changelog.CORRECTION_DAYS),
                t("journalists.how_reply", days=replies.PERIOD_DAYS),
                t("journalists.how_history"),
            ],
            kinds=[
                (t(f"changelog.type_{kind}"), t(f"changelog.about_{kind}"))
                for kind in CHANGE_TYPES
                if kind != "launch"
            ],
            reply_body=t("journalists.reply_body", days=replies.PERIOD_DAYS),
            changes=self.changelog_rows(),
            corrections_anchor=routes.CORRECTIONS_ANCHOR,
            changes_anchor=routes.CHANGES_ANCHOR,
            replied=self.replied_houses(),
            procedure=routes.repository_file("docs/RIGHT_OF_REPLY.md"),
            repository=routes.REPOSITORY_URL,
            data_files=routes.repository_tree("main", "data"),
            data_dictionary=routes.repository_file("docs/DATA_MODEL.md"),
            changelog_file=routes.repository_file(f"data/{changelog.DIRECTORY}/{CHANGES.filename}"),
            cc_deed=CC_BY_DEED,
            issues=routes.ISSUES_URL,
            new_issue=routes.NEW_ISSUE_URL,
        )

    @staticmethod
    def _version_commit(version: str) -> str:
        """The commit of a ``data_version`` (``{date}.{hash}``), or "" for a dirty or no build."""
        if not replies.DATA_VERSION_RE.match(version or ""):
            return ""
        return version.split(".", 1)[1]

    def changelog_rows(self: "SiteBuilder") -> list[dict[str, Any]]:
        """``data/changelog/changelog.csv``, newest first. A pending entry (no
        ``published_date`` yet) goes online with the next public deploy: the public build that
        carries it is that deploy, so it shows the build's own version; the preview shows
        ``changelog.pending``."""
        t, config = self.t, self.config
        rows = []
        for change in reversed(changelog.load(self.data.data_dir)):
            if change.pending:
                date = t("changelog.pending_public" if config.public else "changelog.pending")
                version = config.data_version if config.public else ""
            else:
                date, version = t.date(change.published_date), change.data_version
            commit = self._version_commit(version)
            rows.append(
                {
                    "anchor": f"{routes.CHANGES_ANCHOR}-{change.change_id}",
                    "date": date,
                    "type": t(f"changelog.type_{change.change_type}"),
                    "summary": change.summary,
                    "version": version,
                    "version_link": routes.repository_tree(commit) if commit else "",
                    "pages": [
                        (t("nav.home") if page == routes.HOME else page, page)
                        for page in change.pages
                    ],
                }
            )
        return rows

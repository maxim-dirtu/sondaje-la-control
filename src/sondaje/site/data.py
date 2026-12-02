"""Data layer of the prototype: run the pipeline into ``build/`` and load its output.

The prototype reads only:

- the CSV tables written to ``build/`` by the metric commands of :data:`sondaje.pipeline.PIPELINE`
  (the steps that list ``tables``: ``prep``, ``errors``, ``relative``, ``market``,
  ``significance``, ``report``, ``campaign-accuracy``, ``bayes``, ``convergence``, ``herding``
  and ``trust``);
- the canonical registries (``data/registry/``) for names and colours, and the recorded
  affiliations listed next to a grade;
- the canonical provenance files (``polls.csv`` for ``verified`` and ``document_id``,
  ``archive_manifest.csv``, ``inventory.csv``, ``results.csv``) for the source links.

It never computes a metric: every figure shown comes from a column of a build table. The
loaders below only select, join and sort rows. Rows of elections outside the analysis scope
(``MethodologyConfig.analysis_elections``, T-061) are left out of every provenance table.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from sondaje.config import MethodologyConfig
from sondaje.pipeline import PIPELINE, PipelineError, PipelineStep, run_pipeline

__all__ = ["PIPELINE", "PipelineError", "PipelineStep", "run_pipeline"]

BASELINE = "baseline"
EQUAL_WEIGHTING = "weighting-equal"
"""Variation of ``build/report`` with equal market weights (M-2.8, owner decision 2026-11-28)."""
ALL_ELECTIONS = "all"
OTHERS = "_others"
"""The common "others" bucket of M-2.8 and M-3 (no registry entity)."""


def _read(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise PipelineError(f"missing pipeline output {path}; run without --skip-pipeline")
    return pd.read_csv(path, keep_default_na=True)


def _read_text(path: Path) -> pd.DataFrame:
    """Canonical CSVs: every cell as text, empty cells as ''."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def _concat_text(paths: Sequence[Path]) -> pd.DataFrame:
    frames = [_read_text(p) for p in sorted(paths)]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def _bool(series: pd.Series) -> pd.Series:
    return series.map(lambda v: str(v).strip().lower() == "true").astype(bool)


def _settings(table: pd.DataFrame) -> dict[str, str]:
    """A ``settings.csv`` (``parameter``, ``value``) as a dictionary of the stored text."""
    return {str(k): str(v) for k, v in zip(table["parameter"], table["value"], strict=True)}


def _in_scope(
    frame: pd.DataFrame, config: MethodologyConfig, *, keep_unassigned: bool = False
) -> pd.DataFrame:
    """Rows of ``frame`` whose ``election_id`` is in the analysis scope (T-061); with
    ``keep_unassigned``, also the rows without an election (excluded inventory rows)."""
    if frame.empty or "election_id" not in frame.columns:
        return frame
    keep = frame["election_id"].map(config.in_analysis)
    if keep_unassigned:
        keep = keep | frame["election_id"].eq("")
    return frame[keep].reset_index(drop=True)


def _scoped_manifests(
    manifests: pd.DataFrame,
    polls: pd.DataFrame,
    inventories: pd.DataFrame,
    config: MethodologyConfig,
) -> pd.DataFrame:
    """Poll documents, without those used only for elections outside the analysis scope
    (T-061): a document stays when a poll or an inventory row of the scope (or an inventory row
    without an election) cites it, or when nothing cites it."""
    if manifests.empty:
        return manifests
    cited: dict[str, bool] = {}
    for frame in (polls, inventories):
        if frame.empty:
            continue
        for document_id, election_id in zip(
            frame["document_id"], frame["election_id"], strict=True
        ):
            if document_id:
                shown = election_id == "" or config.in_analysis(election_id)
                cited[document_id] = cited.get(document_id, False) or shown
    keep = manifests["document_id"].map(lambda doc: cited.get(doc, True))
    return manifests[keep].reset_index(drop=True)


@dataclass(frozen=True)
class Registry:
    pollsters: pd.DataFrame
    elections: pd.DataFrame
    entities: pd.DataFrame

    def pollster_name(self, pollster_id: str) -> str:
        row = self.pollsters.loc[self.pollsters["pollster_id"] == pollster_id]
        return pollster_id if row.empty else str(row.iloc[0]["short_name"] or row.iloc[0]["name"])

    def election_row(self, election_id: str) -> pd.Series:
        row = self.elections.loc[self.elections["election_id"] == election_id]
        if row.empty:
            raise KeyError(election_id)
        return row.iloc[0]

    def entity_row(self, entity_id: str) -> pd.Series | None:
        row = self.entities.loc[self.entities["entity_id"] == entity_id]
        return None if row.empty else row.iloc[0]


@dataclass(frozen=True)
class SiteData:
    """Every table the prototype shows, loaded from ``build/`` and ``data/``."""

    build_dir: Path
    data_dir: Path
    config: MethodologyConfig
    registry: Registry
    # build/prep
    polls: pd.DataFrame
    rows: pd.DataFrame
    # build/errors
    final_polls: pd.DataFrame
    entity_errors: pd.DataFrame
    # build/m3
    campaign: pd.DataFrame
    market: pd.DataFrame
    deviations: pd.DataFrame
    campaign_effects: pd.DataFrame
    # build/relative
    house_effects: pd.DataFrame
    relative_accuracy: pd.DataFrame
    comparison_sets: pd.DataFrame
    # build/significance
    z_scores: pd.DataFrame
    tests: pd.DataFrame
    # build/report (baseline rows, plus the equal-weight house effects)
    rankings: pd.DataFrame
    house_effects_equal: pd.DataFrame
    rank_stability: pd.DataFrame
    he_stability: pd.DataFrame
    che_stability: pd.DataFrame
    coverage: pd.DataFrame
    inventory_summary: pd.DataFrame
    # build/campaign_accuracy (M-3.5, the primary result-anchored view of ADR-0016)
    poll_deviations: pd.DataFrame
    house_summary: pd.DataFrame
    common_miss: pd.DataFrame
    verdicts: pd.DataFrame
    accuracy_settings: dict[str, str]
    # build/bayes (M-4.4: the pooled bias against the result, T-040)
    bias: pd.DataFrame
    house_election_error: pd.DataFrame
    election_miss: pd.DataFrame
    bayes_diagnostics: dict[str, str]
    # build/trust (M-5.1 to M-5.5: the provisional grade, T-043)
    trust_scores: pd.DataFrame
    trust_components: pd.DataFrame
    trust_explanations: pd.DataFrame
    trust_settings: dict[str, str]
    trust_sensitivity: pd.DataFrame
    # build/herding and build/convergence (M-3.4 and M-3.3 flags, T-041, T-042, shown by T-046)
    herding_ratios: pd.DataFrame
    herding_settings: dict[str, str]
    convergence_flags: pd.DataFrame
    convergence_settings: dict[str, str]
    # data/ (provenance only)
    canonical_polls: pd.DataFrame
    poll_manifests: pd.DataFrame
    election_manifests: pd.DataFrame
    inventories: pd.DataFrame
    results: pd.DataFrame
    affiliations: pd.DataFrame
    """``data/registry/pollster_affiliations.csv``: listed next to a grade, never scored (M-5.5)."""

    # --- selections -------------------------------------------------------------------------

    @property
    def election_ids(self) -> list[str]:
        """Elections with pipeline output, in date order (within the analysis scope, T-061)."""
        present = set(self.polls["election_id"])
        elections = self.registry.elections
        elections = elections[
            elections["election_id"].isin(present)
            & elections["election_id"].map(self.config.in_analysis)
        ]
        return list(elections.sort_values("election_date")["election_id"])

    @property
    def pollster_ids(self) -> list[str]:
        return sorted(set(self.polls["pollster_id"]))

    def baseline_rankings(self, election_id: str) -> pd.DataFrame:
        ranks = self.rankings[self.rankings["election_id"] == election_id]
        return ranks.sort_values(["rank_ra", "pollster_id"])

    def elections_with_final_poll(self, pollster_id: str) -> int | None:
        """``n_elections`` of the cross-election row of ``rankings.csv`` (None if absent)."""
        row = self.rankings[
            (self.rankings["election_id"] == ALL_ELECTIONS)
            & (self.rankings["pollster_id"] == pollster_id)
        ]
        return None if row.empty else int(row.iloc[0]["n_elections"])

    def verified(self, poll_id: str) -> bool | None:
        row = self.canonical_polls.loc[self.canonical_polls["poll_id"] == poll_id]
        return None if row.empty else bool(row.iloc[0]["verified"].lower() == "true")

    def canonical_poll(self, poll_id: str) -> pd.Series | None:
        row = self.canonical_polls.loc[self.canonical_polls["poll_id"] == poll_id]
        return None if row.empty else row.iloc[0]

    def entity_order(self, election_id: str) -> list[str]:
        """Entities of an election in a stable display order.

        The common comparison set of M-2.8 first, in its own order (by result), then the other
        entities of the campaign tables in order of appearance, the common "others" last.
        """
        order: list[str] = []
        sets = self.comparison_sets[self.comparison_sets["election_id"] == election_id]
        if not sets.empty:
            order += [e for e in str(sets.iloc[0]["common_entities"]).split(";") if e]
        for table in (self.house_effects, self.campaign_effects):
            for entity in table.loc[table["election_id"] == election_id, "entity_id"]:
                if entity not in order and entity != OTHERS:
                    order.append(entity)
        return [*order, OTHERS]


def load_registry(data_dir: Path, config: MethodologyConfig | None = None) -> Registry:
    """The registries; the elections are those of the analysis scope (T-061)."""
    registry = data_dir / "registry"
    return Registry(
        pollsters=_read_text(registry / "pollsters.csv"),
        elections=_in_scope(_read_text(registry / "elections.csv"), config or MethodologyConfig()),
        entities=_read_text(registry / "entities.csv"),
    )


def load_site_data(build_dir: Path, data_dir: Path) -> SiteData:
    """Load the pipeline output under ``build_dir`` and the provenance files under ``data_dir``."""
    tables: dict[str, dict[str, pd.DataFrame]] = {}
    for step in PIPELINE:
        tables[step.subdir] = {
            name: _read(build_dir / step.subdir / f"{name}.csv") for name in step.tables
        }
    prep, errors, m3 = tables["prep"], tables["errors"], tables["m3"]
    relative, significance, report = tables["relative"], tables["significance"], tables["report"]
    accuracy = tables["campaign_accuracy"]
    deviations = accuracy["poll_deviations"].copy()
    deviations["final_poll"] = _bool(deviations["final_poll"])
    deviations["is_others"] = _bool(deviations["is_others"])
    settings = accuracy["settings"]
    accuracy_settings = {
        str(k): str(v) for k, v in zip(settings["parameter"], settings["value"], strict=True)
    }
    bayes, trust = tables["bayes"], tables["trust"]
    diagnostics = bayes["diagnostics"]
    bayes_diagnostics = {
        str(k): str(v) for k, v in zip(diagnostics["name"], diagnostics["value"], strict=True)
    }
    trust_settings_table = trust["settings"]
    trust_settings = {
        str(k): str(v)
        for k, v in zip(
            trust_settings_table["parameter"], trust_settings_table["value"], strict=True
        )
    }
    trust_components = trust["components"].copy()
    trust_components["reason"] = trust_components["reason"].fillna("")
    trust_explanations = trust["explanations"].sort_values(["pollster_id", "order"])
    herding, convergence = tables["herding"], tables["convergence"]
    affiliations_path = data_dir / "registry" / "pollster_affiliations.csv"
    affiliations = _read_text(affiliations_path) if affiliations_path.exists() else pd.DataFrame()

    polls = prep["polls"].copy()
    for column in ("published_after_vote", "eligible", "in_window", "final_poll", "headline"):
        polls[column] = _bool(polls[column])
    rows = prep["rows"].copy()
    for column in ("published_after_vote", "eligible", "in_window", "final_poll", "headline"):
        rows[column] = _bool(rows[column])

    rankings = report["rankings"]
    rankings = rankings[rankings["variation_id"] == BASELINE].reset_index(drop=True)
    report_he = report["house_effects"]
    equal = report_he[report_he["variation_id"] == EQUAL_WEIGHTING].reset_index(drop=True)

    config = MethodologyConfig()
    poll_dirs = sorted(p for p in (data_dir / "polls").iterdir() if p.is_dir())
    # Election files outside the analysis scope (T-061) are not shown.
    election_dirs = sorted(
        p for p in (data_dir / "elections").iterdir() if p.is_dir() and config.in_analysis(p.name)
    )
    all_polls = _concat_text([d / "polls.csv" for d in poll_dirs if (d / "polls.csv").exists()])
    canonical_polls = _in_scope(all_polls, config)
    poll_manifests = _concat_text(
        [d / "archive_manifest.csv" for d in poll_dirs if (d / "archive_manifest.csv").exists()]
    )
    if not poll_manifests.empty:
        poll_manifests["pollster_id"] = [
            next((d.name for d in poll_dirs if doc.startswith(f"{d.name}-")), "")
            for doc in poll_manifests["document_id"]
        ]
    election_manifests = pd.concat(
        [
            _read_text(d / "archive_manifest.csv").assign(election_id=d.name)
            for d in election_dirs
            if (d / "archive_manifest.csv").exists()
        ]
        or [pd.DataFrame()],
        ignore_index=True,
    )
    all_inventories = pd.concat(
        [
            _read_text(d / "inventory.csv").assign(pollster_id=d.name)
            for d in poll_dirs
            if (d / "inventory.csv").exists()
        ]
        or [pd.DataFrame()],
        ignore_index=True,
    )
    inventories = _in_scope(all_inventories, config, keep_unassigned=True)
    poll_manifests = _scoped_manifests(poll_manifests, all_polls, all_inventories, config)
    results = _concat_text(
        [d / "results.csv" for d in election_dirs if (d / "results.csv").exists()]
    )

    return SiteData(
        build_dir=build_dir,
        data_dir=data_dir,
        config=config,
        registry=load_registry(data_dir, config),
        polls=polls,
        rows=rows,
        final_polls=errors["final_polls"],
        entity_errors=errors["entity_errors"],
        campaign=m3["campaign"],
        market=m3["market"],
        deviations=m3["deviations"],
        campaign_effects=m3["effects"],
        house_effects=relative["house_effects"],
        relative_accuracy=relative["relative_accuracy"],
        comparison_sets=relative["comparison_sets"],
        z_scores=significance["z_scores"],
        tests=significance["tests"],
        rankings=rankings,
        house_effects_equal=equal,
        rank_stability=report["rank_stability"],
        he_stability=report["he_stability"],
        che_stability=report["che_stability"],
        coverage=report["coverage"],
        inventory_summary=report["inventory"],
        poll_deviations=deviations,
        house_summary=accuracy["house_summary"],
        common_miss=accuracy["common_miss"],
        verdicts=accuracy["verdicts"],
        accuracy_settings=accuracy_settings,
        bias=bayes["bias"],
        house_election_error=bayes["house_election_error"],
        election_miss=bayes["election_miss"],
        bayes_diagnostics=bayes_diagnostics,
        trust_scores=trust["scores"],
        trust_components=trust_components,
        trust_explanations=trust_explanations.reset_index(drop=True),
        trust_settings=trust_settings,
        trust_sensitivity=trust["sensitivity"],
        herding_ratios=herding["ratios"],
        herding_settings=_settings(herding["settings"]),
        convergence_flags=convergence["flags"],
        convergence_settings=_settings(convergence["settings"]),
        canonical_polls=canonical_polls,
        poll_manifests=poll_manifests,
        election_manifests=election_manifests,
        inventories=inventories,
        results=results,
        affiliations=affiliations,
    )

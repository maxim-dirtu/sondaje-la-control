"""Sensitivity of the campaign verdicts to the M-3.5 parameters (T-036; METHODOLOGY M-3.5).

One command, ``sondaje campaign-sensitivity``, runs :func:`sondaje.metrics.accuracy_campaign.
analyze` at the T-034 defaults and once for each variation of :func:`campaign_grid` (one
parameter at a time from the defaults, as the T-025 grid of ``sondaje report``), and compares
every (election, house, named entity) verdict and every common-miss category with the
baseline. ``sondaje report`` reuses :func:`run_grid` and :func:`render_markdown` for the
section "Sensitivity of the campaign verdicts" of ``docs/reports/first-analysis.md``.

This module computes **no metric itself**: every verdict comes from :func:`analyze` called
with the parameters of the variation; the module only compares the categories. Change rules
(T-036 decision 4):

- ``flip``: the unit has a verdict other than ``insufficient_data`` in the baseline and in
  the variation, and the two differ (for example ``constant_above`` → ``unclear``);
- ``lost``: a verdict in the baseline, ``insufficient_data`` in the variation;
- ``new``: ``insufficient_data`` in the baseline, a verdict in the variation (for example
  with fewer polls required). A new verdict is not a flip and is reported separately.

A baseline verdict is *stable* when no variation flips or loses it. The common miss
(``common_verdict``) is compared the same way. A unit that is ``insufficient_data`` stays so:
nothing is imputed.

Wording is neutral (ADR-0003): a verdict describes where a house's polls fell relative to the
result (a systematic deviation or a statistical lean), never a motive.
"""

import argparse
import io
import math
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from sondaje.config import MethodologyConfig
from sondaje.metrics.accuracy_campaign import (
    INSUFFICIENT,
    VERDICTS,
    CampaignAccuracyConfig,
    analyze,
)
from sondaje.prep import Prepared, PrepError, prepare

if TYPE_CHECKING:
    from sondaje.cli import Subparsers

BASELINE = "baseline"
"""``variation_id`` of the run at the T-034 defaults."""
FLIP = "flip"
LOST = "lost"
NEW = "new"
CHANGES: tuple[str, ...] = (FLIP, LOST, NEW)
"""Kinds of change of a verdict between the baseline and a variation (module docstring)."""

VARIATION_COLUMNS: tuple[str, ...] = ("variation_id", "parameter", "value")
VERDICT_COLUMNS: tuple[str, ...] = (
    "variation_id",
    "election_id",
    "pollster_id",
    "entity_id",
    "verdict",
    "reason",
    "n_used",
    "mean_w",
    "ci90_low",
    "ci90_high",
    "band",
    "share_above_w",
    "share_below_w",
    "final_e",
)
"""Columns of ``verdicts.csv``: the M-3.5 verdicts of every run, long form."""
COMMON_COLUMNS: tuple[str, ...] = (
    "variation_id",
    "election_id",
    "entity_id",
    "common_verdict",
    "n_houses",
    "n_above",
    "n_below",
    "mean_final_e",
    "ci90_low",
    "ci90_high",
    "band",
)
"""Columns of ``common_miss.csv``: the common miss of every run, long form."""
CHANGE_COLUMNS: tuple[str, ...] = (
    "variation_id",
    "parameter",
    "value",
    "election_id",
    "pollster_id",
    "entity_id",
    "baseline",
    "verdict",
    "change",
)
"""Columns of ``changes.csv``: one row per (variation, unit) whose verdict differs."""
TRANSITION_COLUMNS: tuple[str, ...] = (
    "variation_id",
    "parameter",
    "value",
    "change",
    "baseline",
    "verdict",
    "n",
    "units",
)
"""Columns of ``transitions.csv``: per variation, the count of each direction of change."""
SUMMARY_COLUMNS: tuple[str, ...] = (
    "variation_id",
    "parameter",
    "value",
    "n_evaluated",
    *VERDICTS,
    "n_flip",
    "n_lost",
    "n_new",
    "n_common_changed",
    "flipped",
    "common_changed",
)
"""Columns of ``variation_summary.csv``: one row per run."""
STABILITY_COLUMNS: tuple[str, ...] = (
    "election_id",
    "pollster_id",
    "entity_id",
    "baseline",
    "stable",
    "n_flip",
    "n_lost",
    "n_new",
    "changed_by",
)
"""Columns of ``stability.csv``: one row per unit with a verdict in at least one run."""
COMMON_STABILITY_COLUMNS: tuple[str, ...] = (
    "election_id",
    "entity_id",
    "baseline",
    "stable",
    "n_changed",
    "changed_by",
)
"""Columns of ``common_stability.csv``: one row per (election, entity) evaluated in a run."""

OUTPUT_FILES: tuple[str, ...] = (
    "variations.csv",
    "verdicts.csv",
    "common_miss.csv",
    "changes.csv",
    "transitions.csv",
    "variation_summary.csv",
    "stability.csv",
    "common_stability.csv",
    "campaign-sensitivity.md",
)

_UNIT = ["election_id", "pollster_id", "entity_id"]
_COMMON_UNIT = ["election_id", "entity_id"]


@dataclass(frozen=True)
class CampaignVariation:
    """One run of the M-3.5 grid: every parameter at its T-034 default except one.

    ``config`` is passed to :func:`analyze`; ``methodology`` to :func:`prepare` (only the
    ``result_scope`` variation changes it).
    """

    variation_id: str
    parameter: str
    value: str
    config: CampaignAccuracyConfig = field(default_factory=CampaignAccuracyConfig)
    methodology: MethodologyConfig = field(default_factory=MethodologyConfig)


def campaign_grid() -> tuple[CampaignVariation, ...]:
    """The baseline and the one-at-a-time variations of T-036 (decision 3, fixed in advance)."""
    c, m = CampaignAccuracyConfig(), MethodologyConfig()
    return (
        CampaignVariation(BASELINE, "defaults", "T-034 defaults"),
        CampaignVariation(
            "half-life-14", "half_life_days", "14 days", replace(c, half_life_days=14.0)
        ),
        CampaignVariation(
            "half-life-56", "half_life_days", "56 days", replace(c, half_life_days=56.0)
        ),
        CampaignVariation(
            "equal-weights",
            "half_life_days",
            "equal weights (infinite half-life)",
            replace(c, half_life_days=math.inf),
        ),
        CampaignVariation(
            "band-min-0.5", "close_band_min_pp", "0.5 pp", replace(c, close_band_min_pp=0.5)
        ),
        CampaignVariation(
            "band-min-2", "close_band_min_pp", "2 pp", replace(c, close_band_min_pp=2.0)
        ),
        CampaignVariation("ref-n-500", "close_ref_n", "500", replace(c, close_ref_n=500.0)),
        CampaignVariation("ref-n-2000", "close_ref_n", "2000", replace(c, close_ref_n=2000.0)),
        CampaignVariation(
            "consistency-2/3", "consistency_min", "2/3", replace(c, consistency_min=2.0 / 3.0)
        ),
        CampaignVariation(
            "consistency-1", "consistency_min", "1 (every poll)", replace(c, consistency_min=1.0)
        ),
        CampaignVariation("min-polls-2", "accuracy_min_polls", "2", replace(c, min_polls=2)),
        CampaignVariation("min-polls-4", "accuracy_min_polls", "4", replace(c, min_polls=4)),
        CampaignVariation(
            "regimes-all", "accuracy_regimes", "all (other ballots too)", replace(c, regimes="all")
        ),
        CampaignVariation(
            "result-domestic",
            "result_scope (M-1.4)",
            "every poll vs. the domestic result",
            methodology=replace(m, result_scope="domestic"),
        ),
    )


@dataclass(frozen=True)
class CampaignSensitivity:
    """Every table of the M-3.5 sensitivity run (one ``variation_id`` per run)."""

    variations: pd.DataFrame
    verdicts: pd.DataFrame
    common: pd.DataFrame
    changes: pd.DataFrame
    transitions: pd.DataFrame
    summary: pd.DataFrame
    stability: pd.DataFrame
    common_stability: pd.DataFrame

    def tables(self) -> dict[str, pd.DataFrame]:
        """The CSV tables, by file stem (:data:`OUTPUT_FILES`)."""
        return {
            "variations": self.variations,
            "verdicts": self.verdicts,
            "common_miss": self.common,
            "changes": self.changes,
            "transitions": self.transitions,
            "variation_summary": self.summary,
            "stability": self.stability,
            "common_stability": self.common_stability,
        }


def classify_change(baseline: str, verdict: str) -> str:
    """``flip``, ``lost``, ``new`` or ``""`` (no change); see the module docstring."""
    if baseline == verdict:
        return ""
    if baseline == INSUFFICIENT:
        return NEW
    if verdict == INSUFFICIENT:
        return LOST
    return FLIP


def _label(row: pd.Series | dict, house: bool = True) -> str:
    who = f"{row['pollster_id']}/{row['entity_id']}" if house else str(row["entity_id"])
    return f"{who} ({row['election_id']})"


def _compare(
    runs: pd.DataFrame, keys: list[str], column: str, variations: pd.DataFrame
) -> pd.DataFrame:
    """One row per (variation, unit) with the baseline and the variation's category."""
    base = runs[runs["variation_id"] == BASELINE][[*keys, column]]
    base = base.rename(columns={column: "baseline"})
    others = runs[runs["variation_id"] != BASELINE][["variation_id", *keys, column]]
    grid = variations[variations["variation_id"] != BASELINE][["variation_id"]]
    units = base[keys].merge(others[keys], how="outer").drop_duplicates()
    frame = grid.merge(units, how="cross")
    frame = frame.merge(base, on=keys, how="left").merge(
        others, on=["variation_id", *keys], how="left"
    )
    frame["baseline"] = frame["baseline"].fillna(INSUFFICIENT)
    frame = frame.rename(columns={column: "verdict"})
    frame["verdict"] = frame["verdict"].fillna(INSUFFICIENT)
    frame["change"] = [
        classify_change(b, v) for b, v in zip(frame["baseline"], frame["verdict"], strict=True)
    ]
    return frame.merge(variations, on="variation_id", how="left")


def run_grid(
    prepare_fn: Callable[[MethodologyConfig], Prepared],
    grid: Sequence[CampaignVariation] | None = None,
) -> CampaignSensitivity:
    """Run :func:`analyze` for the baseline and every variation of ``grid``.

    ``prepare_fn`` returns the prepared bundle (M-1) for a methodology configuration, so that
    ``sondaje report`` can pass its cache. The first variation must be the baseline.
    """
    grid = tuple(grid) if grid is not None else campaign_grid()
    if not grid or grid[0].variation_id != BASELINE:
        raise ValueError(f"the grid must start with the {BASELINE!r} variation")
    variations = pd.DataFrame(
        [(v.variation_id, v.parameter, v.value) for v in grid], columns=list(VARIATION_COLUMNS)
    )
    verdict_frames, common_frames = [], []
    for variation in grid:
        result = analyze(prepare_fn(variation.methodology), variation.config)
        verdict_frames.append(
            result.verdicts.assign(variation_id=variation.variation_id)[list(VERDICT_COLUMNS)]
        )
        common_frames.append(
            result.common.assign(variation_id=variation.variation_id)[list(COMMON_COLUMNS)]
        )
    verdicts = pd.concat(verdict_frames, ignore_index=True)
    common = pd.concat(common_frames, ignore_index=True)

    compared = _compare(verdicts, _UNIT, "verdict", variations)
    changes = compared[compared["change"] != ""].sort_values(
        ["variation_id", *_UNIT], key=_grid_order(variations)
    )
    changes = changes[list(CHANGE_COLUMNS)].reset_index(drop=True)
    common_compared = _compare(common, _COMMON_UNIT, "common_verdict", variations)

    transitions = _transitions(changes, variations)
    summary = _summary(verdicts, changes, common_compared, variations)
    stability = _stability(verdicts, compared)
    common_stability = _common_stability(common, common_compared)
    return CampaignSensitivity(
        variations=variations,
        verdicts=verdicts,
        common=common,
        changes=changes,
        transitions=transitions,
        summary=summary,
        stability=stability,
        common_stability=common_stability,
    )


def _grid_order(variations: pd.DataFrame) -> Callable[[pd.Series], pd.Series]:
    order = {v: i for i, v in enumerate(variations["variation_id"])}

    def key(column: pd.Series) -> pd.Series:
        return column.map(order) if column.name == "variation_id" else column

    return key


def _transitions(changes: pd.DataFrame, variations: pd.DataFrame) -> pd.DataFrame:
    records = []
    for (variation_id, change, baseline, verdict), rows in changes.groupby(
        ["variation_id", "change", "baseline", "verdict"], sort=False
    ):
        records.append(
            {
                "variation_id": variation_id,
                "change": change,
                "baseline": baseline,
                "verdict": verdict,
                "n": len(rows),
                "units": "; ".join(_label(r) for _, r in rows.iterrows()),
            }
        )
    frame = pd.DataFrame.from_records(
        records, columns=["variation_id", "change", "baseline", "verdict", "n", "units"]
    )
    frame = frame.merge(variations, on="variation_id", how="left")
    order = {v: i for i, v in enumerate(variations["variation_id"])}
    frame = frame.assign(
        _v=frame["variation_id"].map(order), _c=frame["change"].map(CHANGES.index)
    ).sort_values(["_v", "_c", "baseline", "verdict"])
    return frame[list(TRANSITION_COLUMNS)].reset_index(drop=True)


def _summary(
    verdicts: pd.DataFrame,
    changes: pd.DataFrame,
    common_compared: pd.DataFrame,
    variations: pd.DataFrame,
) -> pd.DataFrame:
    records = []
    for variation in variations.itertuples(index=False):
        vid = variation.variation_id
        run = verdicts[verdicts["variation_id"] == vid]
        counts = run["verdict"].value_counts()
        own = changes[changes["variation_id"] == vid]
        common = common_compared[
            (common_compared["variation_id"] == vid) & (common_compared["change"] != "")
        ]
        flipped = own[own["change"].isin((FLIP, LOST))]
        records.append(
            {
                "variation_id": vid,
                "parameter": variation.parameter,
                "value": variation.value,
                "n_evaluated": int((run["verdict"] != INSUFFICIENT).sum()),
                **{name: int(counts.get(name, 0)) for name in VERDICTS},
                "n_flip": int((own["change"] == FLIP).sum()),
                "n_lost": int((own["change"] == LOST).sum()),
                "n_new": int((own["change"] == NEW).sum()),
                "n_common_changed": len(common),
                "flipped": "; ".join(
                    f"{_label(r)}: {r['baseline']} → {r['verdict']}"
                    for _, r in flipped.iterrows()
                ),
                "common_changed": "; ".join(
                    f"{_label(r, house=False)}: {r['baseline']} → {r['verdict']}"
                    for _, r in common.iterrows()
                ),
            }
        )
    return pd.DataFrame.from_records(records, columns=list(SUMMARY_COLUMNS))


def _stability(verdicts: pd.DataFrame, compared: pd.DataFrame) -> pd.DataFrame:
    evaluated = verdicts[verdicts["verdict"] != INSUFFICIENT][_UNIT].drop_duplicates()
    records = []
    base = verdicts[verdicts["variation_id"] == BASELINE].set_index(_UNIT)["verdict"]
    for unit in evaluated.sort_values(_UNIT).itertuples(index=False):
        key = tuple(unit)
        rows = compared[
            (compared["election_id"] == unit.election_id)
            & (compared["pollster_id"] == unit.pollster_id)
            & (compared["entity_id"] == unit.entity_id)
            & (compared["change"] != "")
        ]
        baseline = str(base.get(key, INSUFFICIENT))
        n_flip = int((rows["change"] == FLIP).sum())
        n_lost = int((rows["change"] == LOST).sum())
        records.append(
            {
                "election_id": unit.election_id,
                "pollster_id": unit.pollster_id,
                "entity_id": unit.entity_id,
                "baseline": baseline,
                "stable": pd.NA if baseline == INSUFFICIENT else n_flip + n_lost == 0,
                "n_flip": n_flip,
                "n_lost": n_lost,
                "n_new": int((rows["change"] == NEW).sum()),
                "changed_by": " | ".join(
                    f"{r['variation_id']}: {r['verdict']}" for _, r in rows.iterrows()
                ),
            }
        )
    frame = pd.DataFrame.from_records(records, columns=list(STABILITY_COLUMNS))
    frame["stable"] = frame["stable"].astype("boolean")
    return frame


def _common_stability(common: pd.DataFrame, compared: pd.DataFrame) -> pd.DataFrame:
    evaluated = common[common["common_verdict"] != INSUFFICIENT][_COMMON_UNIT].drop_duplicates()
    base = common[common["variation_id"] == BASELINE].set_index(_COMMON_UNIT)["common_verdict"]
    records = []
    for unit in evaluated.sort_values(_COMMON_UNIT).itertuples(index=False):
        rows = compared[
            (compared["election_id"] == unit.election_id)
            & (compared["entity_id"] == unit.entity_id)
            & (compared["change"] != "")
        ]
        baseline = str(base.get(tuple(unit), INSUFFICIENT))
        records.append(
            {
                "election_id": unit.election_id,
                "entity_id": unit.entity_id,
                "baseline": baseline,
                "stable": pd.NA if baseline == INSUFFICIENT else rows.empty,
                "n_changed": len(rows),
                "changed_by": " | ".join(
                    f"{r['variation_id']}: {r['verdict']}" for _, r in rows.iterrows()
                ),
            }
        )
    frame = pd.DataFrame.from_records(records, columns=list(COMMON_STABILITY_COLUMNS))
    frame["stable"] = frame["stable"].astype("boolean")
    return frame


def build_sensitivity(
    data_dir: Path, grid: Sequence[CampaignVariation] | None = None
) -> CampaignSensitivity:
    """:func:`run_grid` on ``data_dir``, preparing the data once per methodology config."""
    cache: dict[str, Prepared] = {}

    def prepared(config: MethodologyConfig) -> Prepared:
        key = repr(config)
        if key not in cache:
            cache[key] = prepare(data_dir, config)
        return cache[key]

    return run_grid(prepared, grid)


# --- Markdown -------------------------------------------------------------------------------


def _cell(value: object) -> str:
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return "-"
    return str(value).replace("|", "\\|") if str(value) != "" else "-"


def _md_table(frame: pd.DataFrame) -> str:
    lines = [
        "| " + " | ".join(str(c) for c in frame.columns) + " |",
        "|" + "|".join("---" for _ in frame.columns) + "|",
    ]
    lines += [
        "| " + " | ".join(_cell(v) for v in row) + " |" for row in frame.itertuples(index=False)
    ]
    return "\n".join(lines) + "\n"


def key_findings(sens: CampaignSensitivity) -> list[str]:
    """Plain sentences: which baseline verdicts are stable and which depend on a parameter."""
    lines = []
    stability = sens.stability
    base = stability[stability["baseline"] != INSUFFICIENT]
    stable = base[base["stable"].fillna(False).astype(bool)]
    n_var = len(sens.variations) - 1
    counts = base["baseline"].value_counts()
    lines.append(
        f"{len(base)} (house, party) verdicts in the baseline ("
        + ", ".join(f"{name} {int(counts.get(name, 0))}" for name in VERDICTS[:-1])
        + f"); {len(stable)} are the same in all {n_var} variations."
    )
    for _, row in base[~base["stable"].fillna(False).astype(bool)].iterrows():
        changes = [c for c in str(row["changed_by"]).split(" | ") if c]
        moved = [c for c in changes if not c.endswith(f": {INSUFFICIENT}")]
        lost = [c.split(":")[0] for c in changes if c.endswith(f": {INSUFFICIENT}")]
        text = f"{_label(row)}: {row['baseline']} in the baseline"
        if moved:
            text += "; " + ", ".join(
                f"{c.split(': ')[1]} with `{c.split(': ')[0]}`" for c in moved
            )
        if lost:
            text += "; no verdict (insufficient_data) with " + ", ".join(f"`{v}`" for v in lost)
        lines.append(text + ".")
    new = sens.changes[sens.changes["change"] == NEW]
    if not new.empty:
        per = new.groupby("variation_id", sort=False).size()
        lines.append(
            "New verdicts for units that are insufficient_data in the baseline (not flips): "
            + ", ".join(f"`{v}` {n}" for v, n in per.items())
            + "."
        )
    common = sens.common_stability
    base_common = common[common["baseline"] != INSUFFICIENT]
    unstable = base_common[~base_common["stable"].fillna(False).astype(bool)]
    lines.append(
        f"Common miss: {len(base_common) - len(unstable)} of {len(base_common)} baseline "
        f"categories are the same in all {n_var} variations"
        + (
            "; "
            + "; ".join(
                f"{_label(r, house=False)} {r['baseline']} → {r['changed_by']}"
                for _, r in unstable.iterrows()
            )
            if not unstable.empty
            else ""
        )
        + "."
    )
    return lines


def render_markdown(sens: CampaignSensitivity, level: int = 3) -> str:
    """The section "Sensitivity of the campaign verdicts" (sub-headings at ``level``)."""
    h = "#" * level
    out = io.StringIO()
    out.write(
        "The M-3.5 verdicts (`sondaje campaign-accuracy`, ADR-0016) at the T-034 defaults and "
        "with one parameter changed at a time (T-036). A verdict describes where a house's "
        "polls fell relative to the official result (a systematic deviation or a statistical "
        "lean), never a motive. `flip`: a verdict in both runs, different; `lost`: a verdict "
        "in the baseline, `insufficient_data` in the variation; `new`: `insufficient_data` in "
        "the baseline, a verdict in the variation (not a flip). A baseline verdict is "
        "*stable* when no variation flips or loses it. The grid was fixed before it was run "
        "(T-036 Log). Tables: `uv run sondaje campaign-sensitivity` writes them to "
        "`build/campaign_sensitivity/`.\n\n"
    )
    out.writelines(f"- {line}\n" for line in key_findings(sens))
    out.write(f"\n{h} Verdict counts by variation\n\n")
    summary = sens.summary
    view = pd.DataFrame(
        {
            "variation": summary["variation_id"],
            "parameter": summary["parameter"],
            "value": summary["value"],
            "with a verdict": summary["n_evaluated"],
            **{name: summary[name] for name in VERDICTS},
            "flip": summary["n_flip"],
            "lost": summary["n_lost"],
            "new": summary["n_new"],
            "common miss changed": summary["n_common_changed"],
        }
    )
    out.write(_md_table(view))
    out.write(f"\n{h} Baseline verdicts across the grid\n\n")
    stab = sens.stability
    base = stab[stab["baseline"] != INSUFFICIENT]
    if base.empty:
        out.write("No unit has a verdict in the baseline.\n")
    else:
        out.write(
            _md_table(
                pd.DataFrame(
                    {
                        "election": base["election_id"],
                        "house": base["pollster_id"],
                        "party": base["entity_id"],
                        "baseline": base["baseline"],
                        "stable": base["stable"].map({True: "stable", False: "**depends**"}),
                        "changes (variation: verdict)": base["changed_by"],
                    }
                )
            )
        )
    out.write(f"\n{h} Direction of the changes\n\n")
    moves = sens.transitions[sens.transitions["change"].isin((FLIP, LOST))]
    if moves.empty:
        out.write("No baseline verdict changes in any variation.\n")
    else:
        out.write(
            _md_table(
                pd.DataFrame(
                    {
                        "variation": moves["variation_id"],
                        "change": moves["change"],
                        "from → to": moves["baseline"] + " → " + moves["verdict"],
                        "n": moves["n"],
                        "units": moves["units"],
                    }
                )
            )
        )
    out.write(f"\n{h} New verdicts (insufficient_data in the baseline)\n\n")
    new = sens.transitions[sens.transitions["change"] == NEW]
    if new.empty:
        out.write("No variation gives a verdict to a unit that has none in the baseline.\n")
    else:
        out.write(
            _md_table(
                pd.DataFrame(
                    {
                        "variation": new["variation_id"],
                        "verdict": new["verdict"],
                        "n": new["n"],
                        "units": new["units"],
                    }
                )
            )
        )
    out.write(f"\n{h} Common miss across the grid\n\n")
    common = sens.common_stability
    if common.empty:
        out.write("No (election, party) has a common-miss category in any run.\n")
    else:
        out.write(
            _md_table(
                pd.DataFrame(
                    {
                        "election": common["election_id"],
                        "party": common["entity_id"],
                        "baseline": common["baseline"],
                        "stable": common["stable"].map(
                            {True: "stable", False: "**depends**"}, na_action="ignore"
                        ),
                        "changes (variation: category)": common["changed_by"],
                    }
                )
            )
        )
    return out.getvalue()


def write_outputs(sens: CampaignSensitivity, output: Path) -> list[Path]:
    """Write the CSV tables and ``campaign-sensitivity.md`` to ``output``."""
    output.mkdir(parents=True, exist_ok=True)
    written = []
    for name, frame in sens.tables().items():
        path = output / f"{name}.csv"
        frame.to_csv(path, index=False, lineterminator="\n")
        written.append(path)
    path = output / "campaign-sensitivity.md"
    text = "# Sensitivity of the campaign verdicts (METHODOLOGY M-3.5)\n\n" + render_markdown(
        sens, level=2
    )
    path.write_text(text, encoding="utf-8", newline="\n")
    written.append(path)
    return written


def register(subparsers: "Subparsers") -> None:
    parser = subparsers.add_parser(
        "campaign-sensitivity",
        help="Sensitivity of the campaign verdicts to the M-3.5 parameters (T-036).",
        description=(
            "Run the campaign accuracy of METHODOLOGY M-3.5 at the defaults and with one "
            "parameter changed at a time (half-life, close band, consistency, minimum polls, "
            "ballot regimes, result scope), and report which verdicts and common-miss "
            "categories change. Writes " + ", ".join(OUTPUT_FILES) + " to the output directory."
        ),
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"), help="data directory (default: data)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build") / "campaign_sensitivity",
        help="output directory (default: build/campaign_sensitivity)",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    out = sys.stdout
    if isinstance(out, io.TextIOWrapper):
        out.reconfigure(errors="backslashreplace")
    try:
        sens = build_sensitivity(args.data_dir)
    except (PrepError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    out.writelines(f"- {line}\n" for line in key_findings(sens))
    write_outputs(sens, args.output)
    out.write(f"wrote {', '.join(OUTPUT_FILES)} to {args.output}\n")
    return 0

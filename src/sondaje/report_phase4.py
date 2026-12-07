"""Phase 4 sections of the first-analysis report (T-046; METHODOLOGY M-3.3, M-3.4, M-4.4, M-5.1).

Sections 9 to 12 of ``docs/reports/first-analysis.md``: the Bayesian bias model, herding,
the convergence flag with its calibration grid, and the trust score with its sensitivity table.
This module computes **no metric itself**: it calls the public functions of
:mod:`sondaje.stats.bayes`, :mod:`sondaje.metrics.herding`, :mod:`sondaje.metrics.convergence`,
:mod:`sondaje.metrics.accuracy_campaign` and :mod:`sondaje.metrics.trust` with their defaults
(the same calls as the ``bayes``, ``herding``, ``convergence``, ``trust`` commands), and
formats their tables. The trust score reads the tables of the other commands; here they are
passed in memory (written and read back as strings, as ``sondaje trust`` reads its CSV files),
so that the report depends on ``data/`` only.

The prior sensitivity of the bias model (``sondaje bayes --sensitivity``, about 85 s) is **not**
recomputed: its summary table is read from ``<build>/bayes/prior_sensitivity_summary.csv`` when
that file exists and its baseline row agrees with this run (T-046 D-1).

Every section states its limits first and says how many units are evaluable. A unit without an
estimate is counted with its stored reason, never filled (ADR-0007). Wording is neutral
(ADR-0003): a flag describes a pattern in the polls, never why.
"""

import io
import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from sondaje.config import MethodologyConfig
from sondaje.metrics import accuracy_campaign
from sondaje.metrics import herding as herding_module
from sondaje.metrics import trust as trust_module
from sondaje.metrics.convergence import NOTE as CONVERGENCE_NOTE
from sondaje.metrics.convergence import STATUS_INSUFFICIENT as CONVERGENCE_INSUFFICIENT
from sondaje.metrics.convergence import (
    Convergence,
    calibration_grid,
    compute_convergence,
)
from sondaje.metrics.herding import STATUS_INSUFFICIENT as HERDING_INSUFFICIENT
from sondaje.metrics.herding import STATUS_OK as HERDING_OK
from sondaje.metrics.market import MarketConfig
from sondaje.metrics.trust import TrustInputError, TrustResult
from sondaje.prep import OTHERS, Prepared
from sondaje.report import BASELINE, _cell, _md_table
from sondaje.stats.bayes import (
    SENSITIVITY_SUMMARY_COLUMNS,
    BayesResult,
    BayesSettings,
    compute_bayes,
    needs_graded_fit,
)

if TYPE_CHECKING:
    from sondaje.report import Report, Run

PRIOR_SENSITIVITY_FILE = Path("bayes") / "prior_sensitivity_summary.csv"
"""Where ``sondaje bayes --sensitivity`` writes the table the report reads, under the build dir."""
BASELINE_VARIANT = "baseline"
"""``variant`` of the baseline row of that table."""
TAU_TOLERANCE = 0.005
"""pp: largest difference of a posterior median for the file's baseline to count as this run's."""
MAX_LISTED_UNITS = 4
"""A list of units longer than this is shown as a count (the full list is in the CSV)."""


@dataclass(frozen=True)
class Phase4:
    """The results of sections 9 to 12, at the METHODOLOGY defaults."""

    bayes: BayesResult
    prior_sensitivity: pd.DataFrame | None
    """The summary of ``bayes --sensitivity`` (:data:`SENSITIVITY_SUMMARY_COLUMNS`), or None."""
    prior_sensitivity_note: str
    """Where the summary came from, or why the report does not include it."""
    herding: herding_module.Herding
    convergence: Convergence
    calibration: pd.DataFrame
    """The convergence calibration grid (``build/convergence/calibration_grid.csv``)."""
    trust: TrustResult | None
    trust_note: str
    """Empty, or why the trust score could not be computed from this data."""


# --- Computation ----------------------------------------------------------------------------


def _excludes_zero(low: pd.Series, high: pd.Series) -> pd.Series:
    return ((low > 0) | (high < 0)).where(low.notna() & high.notna(), other=False).astype(bool)


def read_prior_sensitivity(
    build_dir: Path | None, bayes: BayesResult
) -> tuple[pd.DataFrame | None, str]:
    """The prior-sensitivity summary under ``build_dir`` and a note on its source.

    The file is used only when its columns are those of :data:`SENSITIVITY_SUMMARY_COLUMNS`
    and its baseline row agrees with ``bayes`` (the counts of intervals that exclude 0 and the
    posterior medians of the scales); otherwise it may come from other data or settings and is
    left out, with the reason in the note.
    """
    command = "`uv run sondaje bayes --sensitivity`"
    if build_dir is None:
        return None, f"not part of this run (no build directory given); run {command}."
    path = build_dir / PRIOR_SENSITIVITY_FILE
    if not path.is_file():
        return None, f"not part of this run (no `{path.as_posix()}`); run {command}."
    table = pd.read_csv(path, keep_default_na=False)
    if list(table.columns) != list(SENSITIVITY_SUMMARY_COLUMNS):
        return None, f"`{path.as_posix()}` has other columns than expected; run {command}."
    rows = table[table["variant"] == BASELINE_VARIANT]
    bias = bayes.bias
    diag = bayes.diagnostics.set_index("name")["value"]
    expected = {
        "n_m_excludes_0": int(_excludes_zero(bias["m_ci90_low"], bias["m_ci90_high"]).sum()),
        "n_b_excludes_0": int(_excludes_zero(bias["b_ci90_low"], bias["b_ci90_high"]).sum()),
    }
    medians = {
        "tau_b_median": float(diag.get("tau_b_posterior_median", math.nan)),
        "tau_gamma_median": float(diag.get("tau_gamma_posterior_median", math.nan)),
        "tau_eps_median": float(diag.get("tau_eps_posterior_median", 0.0)),
    }
    agrees = len(rows) == 1 and all(int(rows.iloc[0][k]) == v for k, v in expected.items())
    agrees = agrees and all(
        abs(float(rows.iloc[0][k]) - v) <= TAU_TOLERANCE for k, v in medians.items()
    )
    if not agrees:
        return None, (
            f"`{path.as_posix()}` does not match this run's baseline (other data or settings); "
            f"run {command}."
        )
    return table, f"read from `{path.as_posix()}` (written by {command}; its baseline row matches)."


def _as_strings(frame: pd.DataFrame) -> pd.DataFrame:
    """``frame`` as ``sondaje trust`` reads a CSV table: strings, empty cells as ``""``."""
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False, lineterminator="\n", date_format="%Y-%m-%d")
    buffer.seek(0)
    return pd.read_csv(buffer, dtype=str, keep_default_na=False)


def _trust_inputs(
    data_dir: Path, tables: dict[str, pd.DataFrame], config: MethodologyConfig
) -> trust_module.TrustInputs:
    """The inputs of :func:`sondaje.metrics.trust.analyze`: ``tables`` (in memory), the
    registries and the ``polls.csv`` files of ``data_dir`` (as :func:`~trust.load_inputs`)."""
    read = {key: _as_strings(frame) for key, frame in tables.items()}
    missing = []
    for key, rel in trust_module.DATA_INPUTS.items():
        path = data_dir / rel
        if path.is_file():
            read[key] = trust_module._read(path)
        else:
            missing.append(str(path))
    poll_files = sorted((data_dir / "polls").glob("*/polls.csv"))
    if not poll_files:
        missing.append(str(data_dir / "polls" / "*" / "polls.csv"))
    if missing:
        raise TrustInputError("missing input(s): " + "; ".join(missing))
    polls = pd.concat([trust_module._read(path) for path in poll_files], ignore_index=True)
    return trust_module.scoped_inputs(read, polls, config)


def compute_phase4(
    run: "Run",
    data_dir: Path,
    build_dir: Path | None,
    prepare_window: Callable[[int], Prepared],
) -> Phase4:
    """The bias model, herding, convergence (with its calibration grid) and trust score.

    ``run`` is the baseline run of the report. Each result is what the command of the same name
    gives at the defaults (tested): the report adds no metric and no parameter.
    """
    prepared, metrics = run.prepared, run.metrics
    market = MarketConfig()
    campaign = accuracy_campaign.analyze(prepared)
    bayes = compute_bayes(
        metrics,
        prepared.config,
        BayesSettings(),
        nominations=prepared.nominations,
        common_miss=campaign.common,
    )
    sensitivity, sensitivity_note = read_prior_sensitivity(build_dir, bayes)
    herding = herding_module.analyze(prepared, market)
    convergence = compute_convergence(prepared, market)
    calibration = calibration_grid(prepared, market, prepare_window=prepare_window)
    trust: TrustResult | None = None
    trust_note = ""
    graded_bayes = bayes
    if needs_graded_fit(metrics, prepared.config):
        graded_bayes = compute_bayes(
            metrics,
            prepared.config,
            BayesSettings(),
            nominations=prepared.nominations,
            common_miss=campaign.common,
            graded_only=True,
        )
    tables = {
        "final_polls": metrics.final_polls,
        "relative_accuracy": run.relative.relative_accuracy,
        "bias": graded_bayes.bias,
        "house_election_error": graded_bayes.house_election_error,
        "bayes_diagnostics": graded_bayes.diagnostics,
        "bias_all": bayes.bias,
        "house_election_error_all": bayes.house_election_error,
        "bayes_diagnostics_all": bayes.diagnostics,
        "convergence": convergence.flags,
        "herding": herding.ratios,
        "verdicts": campaign.verdicts,
    }
    try:
        trust = trust_module.analyze(_trust_inputs(data_dir, tables, prepared.config))
    except (TrustInputError, KeyError, ValueError) as exc:
        trust_note = f"not computed from this data: {exc}"
    return Phase4(
        bayes=bayes,
        prior_sensitivity=sensitivity,
        prior_sensitivity_note=sensitivity_note,
        herding=herding,
        convergence=convergence,
        calibration=calibration,
        trust=trust,
        trust_note=trust_note,
    )


# --- Formatting helpers ---------------------------------------------------------------------


def _missing(value: object) -> bool:
    return value is None or value is pd.NA or (isinstance(value, float) and math.isnan(value))


def _f(value: object, spec: str = "+.1f") -> str:
    return "-" if _missing(value) else format(float(value), spec)  # type: ignore[arg-type]


def _interval(low: object, high: object, spec: str = "+.1f") -> str:
    return "-" if _missing(low) or _missing(high) else f"[{_f(low, spec)}, {_f(high, spec)}]"


def _entity(entity: str) -> str:
    return "others" if entity == OTHERS else entity


def _units(text: object) -> str:
    """A ``;``-separated list of ``election/house/entity`` units, as short text."""
    if not isinstance(text, str) or not text:
        return "-"
    units = text.split(";")
    if len(units) > MAX_LISTED_UNITS:
        return f"{len(units)} units"
    return ", ".join(unit.replace("/" + OTHERS, "/others") for unit in units)


def _reasons(frame: pd.DataFrame, column: str = "reason") -> str:
    counts = frame[column].replace("", "(no reason stored)").value_counts().sort_index()
    return ", ".join(f"`{reason}` {n}" for reason, n in counts.items())


def _names(houses: list[str], report: "Report") -> str:
    names = report.pollster_names
    return ", ".join(f"{names.get(h, h)} (`{h}`)" for h in houses)


def _plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else many or one + 's'}"


def _checked(frame: pd.DataFrame, column: str) -> pd.Series:
    return frame[column].fillna(False).astype(bool)


def key_figures(report: "Report") -> list[str]:
    """The lines of the "Key figures" list that come from Phase 4."""
    p4 = report.phase4
    assert p4 is not None
    bias = p4.bayes.bias
    excl_m = _excludes_zero(bias["m_ci90_low"], bias["m_ci90_high"])
    excl_b = _excludes_zero(bias["b_ci90_low"], bias["b_ci90_high"])
    lines = [
        f"Bias model (M-4.4, preliminary): {int(excl_m.sum())} of {len(bias)} `m` intervals "
        f"and {int(excl_b.sum())} of {len(bias)} `b` intervals exclude 0 (section 9)."
    ]
    ratios, flags = p4.herding.ratios, p4.convergence.flags
    h_ok, c_ok = ratios[ratios["status"] == HERDING_OK], flags[flags["status"] == "ok"]
    lines.append(
        f"Herding (M-3.4): {len(h_ok)} of {len(ratios)} units evaluable, "
        f"{int(_checked(h_ok, 'flag').sum())} flagged; convergence (M-3.3): {len(c_ok)} of "
        f"{len(flags)} evaluable, {int(_checked(c_ok, 'flag').sum())} flagged (sections 10, 11)."
    )
    if p4.trust is not None:
        scores = p4.trust.scores
        graded = scores[scores["grade_status"] == trust_module.GRADED]
        lines.append(
            f"Trust score (M-5.1, provisional and internal): {len(graded)} of {len(scores)} "
            "houses have a grade; the others have no grade yet (section 12)."
        )
    return lines


# --- 9. Bias model --------------------------------------------------------------------------


def render_bias(report: "Report") -> str:
    """Section 9: the hierarchical Bayesian bias model (M-4.4) and its prior sensitivity."""
    p4 = report.phase4
    assert p4 is not None
    result = p4.bayes
    bias = result.bias
    diag = result.diagnostics.set_index("name")["value"]
    out = io.StringIO()
    n_units = int(diag.get("n_units", 0))
    n_houses, n_elections = int(diag.get("n_houses", 0)), int(diag.get("n_elections", 0))
    n_few = int((bias["status"] == "few_units").sum())
    excl_m = _excludes_zero(bias["m_ci90_low"], bias["m_ci90_high"])
    excl_b = _excludes_zero(bias["b_ci90_low"], bias["b_ci90_high"])
    n_prelim = int(bias["preliminary"].astype(str).str.lower().eq("true").sum())
    out.write(
        f"**Limits.** {_plural(n_units, 'final poll')} (one per house and election, M-1.6) from "
        f"{_plural(n_houses, 'house')} in {_plural(n_elections, 'election')} give "
        f"{len(bias)} (house, entity) estimates; {n_few} rest on a single (house, election) "
        "unit (`few_units`) and are mostly the prior pulled toward the miss all houses shared. "
        f"{n_prelim} of {len(bias)} rest on 3 elections or fewer and are preliminary "
        "([ADR-0007](../decisions/0007-mvp-scope.md)); with so few elections every estimate "
        "should be read as preliminary. Entities are identified by the party that "
        "nominated the candidate (M-4.5). The scales `tau` are shared by all entities, whatever "
        "their size, and the two candidates of a presidential round are mirror images of each "
        "other (`two_candidate_mirror`), so both count in the scales. The reference is the "
        "official result "
        "([ADR-0016](../decisions/0016-official-result-as-primary-reference.md)).\n\n"
    )
    out.write(
        "`m` is the house's expected signed error against the official result, in pp "
        "(primary; positive: the entity was placed above its result). `b` is the part of it "
        "that is the house's own, net of the miss all houses shared; `gamma` is that common "
        "miss. Both describe a systematic deviation or statistical lean in the published "
        "final polls and say nothing about a motive "
        "([ADR-0003](../decisions/0003-neutral-language.md)). The intervals are 90% credible "
        "intervals; `*` marks an interval that excludes 0.\n\n"
    )
    out.write(
        f"**Result.** {int(excl_m.sum())} of {len(bias)} `m` intervals exclude 0 and "
        f"{int(excl_b.sum())} of {len(bias)} `b` intervals do. "
    )
    if excl_m.any() and not excl_b.any():
        out.write(
            "Where `m` excludes 0 and `b` does not, the deviation is the one all houses "
            "shared rather than one particular to a house. "
        )
    diagnostics_ok = str(diag.get("converged", "")).lower() == "true"
    out.write(
        "Posterior scales (pp): "
        + "; ".join(
            f"`{name}` median {float(diag[f'{name}_posterior_median']):.2f} "
            f"[{float(diag[f'{name}_posterior_ci90_low']):.2f}, "
            f"{float(diag[f'{name}_posterior_ci90_high']):.2f}]"
            for name in ("tau_b", "tau_gamma", "tau_eps")
            if f"{name}_posterior_median" in diag
        )
        + f". Fit checks {'pass' if diagnostics_ok else 'do not all pass'}.\n\n"
    )
    ordered = bias.sort_values(["pollster_id", "lean_id"])
    table = pd.DataFrame(
        {
            "house": ordered["pollster_id"],
            "entity": ordered["lean_id"].map(_entity),
            "units": ordered["n_units"],
            "m (pp)": [
                f"{_f(m)}{'*' if excluded else ''}"
                for m, excluded in zip(
                    ordered["m_mean"],
                    _excludes_zero(ordered["m_ci90_low"], ordered["m_ci90_high"]),
                    strict=True,
                )
            ],
            "m 90% interval": [
                _interval(low, high)
                for low, high in zip(ordered["m_ci90_low"], ordered["m_ci90_high"], strict=True)
            ],
            "P(m>0)": ordered["p_m_positive"],
            "b (pp)": [
                f"{_f(b)}{'*' if excluded else ''}"
                for b, excluded in zip(
                    ordered["b_mean"],
                    _excludes_zero(ordered["b_ci90_low"], ordered["b_ci90_high"]),
                    strict=True,
                )
            ],
            "b 90% interval": [
                _interval(low, high)
                for low, high in zip(ordered["b_ci90_low"], ordered["b_ci90_high"], strict=True)
            ],
            "status": ordered["status"],
        }
    )
    out.write(_md_table(table, {"P(m>0)": ".2f", "units": ".0f"}))
    out.write(
        "\n`b` is empty where it is not identified (`not_identified`: no other house polled the "
        "entity in the election).\n\n"
    )
    out.write("**Sensitivity to the priors and to `deff` (T-040, S1 to S11).** ")
    out.write(f"{p4.prior_sensitivity_note[0].upper()}{p4.prior_sensitivity_note[1:]}\n\n")
    summary = p4.prior_sensitivity
    if summary is not None:
        base = summary[summary["variant"] == BASELINE_VARIANT].iloc[0]
        view = pd.DataFrame(
            {
                "variant": summary["variant"],
                "change": summary["description"],
                "fit checks": summary["converged"].map(
                    lambda v: "pass" if str(v).lower() == "true" else "do not pass"
                ),
                "tau_b": summary["tau_b_median"],
                "tau_gamma": summary["tau_gamma_median"],
                "tau_eps": summary["tau_eps_median"],
                "m excl. 0": [
                    f"{n} ({c} differ)" if c else str(n)
                    for n, c in zip(summary["n_m_excludes_0"], summary["n_m_changed"], strict=True)
                ],
                "b excl. 0": [
                    f"{n} ({c} differ)" if c else str(n)
                    for n, c in zip(summary["n_b_excludes_0"], summary["n_b_changed"], strict=True)
                ],
                "max change of m": summary["max_abs_change_m"],
                "max change of b": summary["max_abs_change_b"],
            }
        )
        out.write(
            "One change at a time from the baseline; `tau_*` are posterior medians (pp); "
            "`m excl. 0` / `b excl. 0` count the intervals that exclude 0 and, in "
            "brackets, how many of those flags differ from the baseline; the last two columns "
            "are the largest change of a posterior mean (pp).\n\n"
        )
        out.write(
            _md_table(
                view,
                dict.fromkeys(("tau_b", "tau_gamma", "tau_eps"), ".2f")
                | dict.fromkeys(("max change of m", "max change of b"), ".2f"),
            )
        )
        changed = summary[
            (summary["variant"] != BASELINE_VARIANT)
            & ((summary["n_m_changed"] > 0) | (summary["n_b_changed"] > 0))
        ]
        if changed.empty:
            out.write("\nNo variant changes which intervals exclude 0.\n")
        else:
            parts = [
                f"{row.variant} ({row.description}): {row.n_m_excludes_0} `m` and "
                f"{row.n_b_excludes_0} `b` intervals exclude 0, against "
                f"{base['n_m_excludes_0']} and {base['n_b_excludes_0']}"
                for row in changed.itertuples(index=False)
            ]
            out.write(
                "\nThe variants that change which intervals exclude 0: " + "; ".join(parts) + ". "
            )
            if changed["description"].str.contains("tau_eps = 0").any():
                out.write(
                    "That variant is the model as M-4.4 first wrote it, with sampling error "
                    "only. T-040 (D-7) found that the final-poll errors are larger than "
                    "sampling error alone allows, so without the non-sampling term `tau_eps` "
                    "the intervals are narrower than the data support. The default keeps "
                    "`tau_eps` (T-040 D-7)."
                )
            out.write("\n")
        steady = summary[
            (summary["variant"] != BASELINE_VARIANT)
            & (summary["n_m_changed"] == 0)
            & (summary["n_b_changed"] == 0)
        ]
        if len(steady):
            out.write(
                f"\nThe other {len(steady)} variants ({', '.join(steady['variant'])}) move a "
                f"posterior mean by at most {float(steady['max_abs_change_m'].max()):.2f} pp "
                f"(`m`) and {float(steady['max_abs_change_b'].max()):.2f} pp (`b`).\n"
            )
    return out.getvalue()


# --- 10. Herding ----------------------------------------------------------------------------


def render_herding(report: "Report") -> str:
    """Section 10: the variance ratio of the campaign polls (M-3.4) and its sensitivity."""
    p4 = report.phase4
    assert p4 is not None
    ratios = p4.herding.ratios
    config = p4.herding.config
    ok = ratios[ratios["status"] == HERDING_OK]
    insufficient = ratios[ratios["status"] == HERDING_INSUFFICIENT]
    flagged = ok[_checked(ok, "flag")]
    houses, elections = sorted(set(ok["pollster_id"])), sorted(set(ok["election_id"]))
    out = io.StringIO()
    out.write(
        f"**Limits.** {len(ratios)} (election, house, entity) units have campaign polls "
        f'(M-3.2, up to {config.campaign_days} days before the vote; "others" is not '
        f"evaluated). A unit needs at least {config.herding_min_polls} polls with a market of "
        "the other houses and a known sample size (one fewer per extra ballot regime); "
        f"{len(ok)} reach it, in {_plural(len(houses), 'house')} "
        f"({_names(houses, report) if houses else 'none'}) and "
        f"{_plural(len(elections), 'election')} "
        f"({', '.join(f'`{e}`' for e in elections) or 'none'})"
        + (
            ": one evaluable house, so no comparison between houses is possible. "
            if len(houses) == 1
            else ". "
        )
        + f"{len(insufficient)} units are `insufficient_data` "
        f"({_reasons(insufficient)}); they have no ratio, and none is filled in. Where only "
        "the total sample size is published (`n_method = sample_size`), `n` is overstated, the "
        "expected variance is understated and the ratio is biased upward. The reference is the "
        "market of the other houses, which rests on 3 other houses at most (I-013).\n\n"
    )
    out.write(
        "`ratio` is the observed variance of the house's campaign poll shares over the "
        "variance that sampling (with the design effect) and the movement of the other houses' "
        f"market allow. The flag is `ratio < {config.herding_flag:g}`; the 90% interval is "
        "reported next to it, not folded in. A low ratio is a statistical pattern (polls "
        "varying less than expected); it can come from weighting to fixed targets, smoothing "
        "or a stable electorate, and says nothing about a motive "
        "([ADR-0003](../decisions/0003-neutral-language.md)).\n\n"
    )
    out.write(f"**Result.** {len(ok)} of {len(ratios)} units evaluated, {len(flagged)} flagged")
    if len(ok):
        low = ok.loc[ok["ratio"].astype(float).idxmin()]
        out.write(
            f"; the lowest ratio is {float(low['ratio']):.2f} (`{low['election_id']}`, "
            f"{low['pollster_id']}, {_entity(low['entity_id'])}, 90% interval "
            f"{_interval(low['ci90_low'], low['ci90_high'], '.2f')})"
        )
    out.write(
        ". A ratio above 1 means the polls varied more than expected, for example when the "
        "house's deviation from the market changed over the campaign.\n\n"
    )
    if len(ok):
        stability = report.herding
        stability = stability[stability["status"] == HERDING_OK].assign(
            unit=lambda f: f["election_id"] + "/" + f["pollster_id"] + "/" + f["entity_id"]
        )
        span = stability.groupby("unit")["ratio"].agg(["min", "max"])
        flagged_any = stability.groupby("unit")["flag"].apply(lambda s: bool(_checked_series(s)))
        table = pd.DataFrame(
            {
                "election": ok["election_id"],
                "house": ok["pollster_id"],
                "entity": ok["entity_id"].map(_entity),
                "polls used/total": [
                    f"{u}/{n}" for u, n in zip(ok["n_used"], ok["n_polls"], strict=True)
                ],
                "df": ok["df"],
                "ratio": ok["ratio"],
                "90% interval": [
                    _interval(low, high, ".2f")
                    for low, high in zip(ok["ci90_low"], ok["ci90_high"], strict=True)
                ],
                "p low": ok["p_low"],
                "q low": ok["q_low"],
                "flag": _checked(ok, "flag").map({True: "**yes**", False: "no"}),
                "notice": ok["notice"].replace("", "-"),
            }
        )
        units = (ok["election_id"] + "/" + ok["pollster_id"] + "/" + ok["entity_id"]).tolist()
        table["ratio over the grid"] = [
            f"{span.loc[u, 'min']:.2f} to {span.loc[u, 'max']:.2f}" if u in span.index else "-"
            for u in units
        ]
        table["flagged in any variation"] = [
            "yes" if flagged_any.get(u, False) else "no" for u in units
        ]
        out.write(_md_table(table, {"df": ".0f", "ratio": ".2f", "p low": ".3f", "q low": ".3f"}))
        out.write(
            '\n`p low` is the one-sided p-value for "less variation than expected" '
            "(chi-square, conservative with a trend) and `q low` its Benjamini-Hochberg "
            "q-value over the evaluated units (M-4.5). `ratio over the grid` is the range of "
            "the ratio over the variations of section 7.8 in which the unit is evaluated.\n\n"
        )
    out.write(
        "**Sensitivity.** The herding ratios are part of the grid of section 7 (`deff`, "
        "`bandwidth_days`, `herding_min_polls`, `campaign_days` and the other parameters); "
        "the units that gain or lose an evaluation and the flags that flip are in section 7.8.\n"
    )
    return out.getvalue()


def _checked_series(series: pd.Series) -> bool:
    return bool(series.fillna(False).astype(bool).any())


def render_herding_grid(report: "Report") -> str:
    """Section 7.8: the herding ratios across the sensitivity grid, and the units that flip."""
    stability = report.herding_stability
    base = stability[stability["variation_id"] == BASELINE]
    if base.empty:
        return "No herding ratio is computed in this run.\n"
    base_row = base.iloc[0]
    out = io.StringIO()
    out.write(
        "Herding ratios (M-3.4) recomputed for every variation. Rule: see section 7.2. "
        f"At the baseline {int(base_row['n_evaluated'])} of {int(base_row['n_units'])} units are "
        f"evaluated and {int(base_row['n_flagged'])} flagged. `evaluated +` / `evaluated -`: "
        "units evaluated only in the variation / only in the baseline; `flag +` / `flag -`: "
        "units flagged only there; `max change` is the largest change of the ratio of a unit "
        "evaluated in both, in the unit named in `at`.\n\n"
    )
    names = report.variations.set_index("variation_id")
    named = {"deff", "bandwidth_days", "herding_min_polls", "campaign_days"}
    parameter = names["parameter"].str.split(" ").str[0]
    shown = stability[
        (stability["variation_id"] != BASELINE)
        & (stability["changed"] | stability["variation_id"].map(parameter).isin(named))
    ]
    unchanged = stability[
        (stability["variation_id"] != BASELINE)
        & ~stability["variation_id"].isin(shown["variation_id"])
    ]
    view = pd.DataFrame(
        {
            "variation": shown["variation_id"],
            "evaluated": shown["n_evaluated"],
            "flagged": shown["n_flagged"],
            "lowest ratio": shown["min_ratio"],
            "evaluated +": shown["evaluated_added"].map(_units),
            "evaluated -": shown["evaluated_dropped"].map(_units),
            "flag +": shown["flag_added"].map(_units),
            "flag -": shown["flag_removed"].map(_units),
            "max change": shown["max_abs_d_ratio"],
            "at": shown["d_ratio_at"].replace("", "-"),
        }
    )
    out.write(
        _md_table(
            view, {"evaluated": ".0f", "flagged": ".0f", "lowest ratio": ".2f", "max change": ".3f"}
        )
    )
    if len(unchanged):
        out.write(
            f"\nThe other {len(unchanged)} variations "
            f"({', '.join(unchanged['variation_id'])}) leave every herding ratio, every "
            "evaluation and every flag as in the baseline.\n"
        )
    flips = stability[stability["flag_added"].ne("") | stability["flag_removed"].ne("")]
    if flips.empty:
        out.write("\nNo variation flips a herding flag.\n")
    else:
        out.write(
            "\nVariations that flip a flag: "
            + "; ".join(
                f"{row.variation_id} ({_units(row.flag_added)} added, "
                f"{_units(row.flag_removed)} removed)"
                for row in flips.itertuples(index=False)
            )
            + ".\n"
        )
    return out.getvalue()


# --- 11. Convergence ------------------------------------------------------------------------


def _short_units(text: object) -> str:
    return _units(text)


def _short_units(text: object) -> str:
    return _units(text)


def render_convergence(report: "Report") -> str:
    """Section 11: the convergence flag (M-3.3) and its calibration grid."""
    p4 = report.phase4
    assert p4 is not None
    result = p4.convergence
    flags = result.flags
    ok = flags[flags["status"] == "ok"]
    insufficient = flags[flags["status"] == CONVERGENCE_INSUFFICIENT]
    flagged = ok[_checked(ok, "flag")]
    houses, elections = sorted(set(ok["pollster_id"])), sorted(set(ok["election_id"]))
    out = io.StringIO()
    out.write(
        f"**Limits.** {len(flags)} (election, house, entity) units have campaign polls; "
        f"{len(ok)} are evaluable, in {_plural(len(houses), 'house')} "
        f"({_names(houses, report) if houses else 'none'}) and "
        f"{_plural(len(elections), 'election')} "
        f"({', '.join(f'`{e}`' for e in elections) or 'none'}). The early "
        f"campaign is the polls more than {result.window_days} days before the vote, with at "
        f"least {result.min_early_polls} evaluated; the final quantity is the deviation of the "
        "house's final poll from the other houses' market. "
        f"{len(insufficient)} units are `insufficient_data` ({_reasons(insufficient)}); "
        "several reasons are joined with `;`. Nothing is filled in. The thresholds "
        f"`c1` = {result.c1:g} pp and `c2` = {result.c2:g} are METHODOLOGY defaults and are not "
        "validated: there is no ground truth for convergence, so the calibration below "
        "reports counts and does not fit a threshold. With so few elections every result is "
        "preliminary.\n\n"
    )
    out.write(
        "The flag is raised when `|che_early| >= c1`, `|he_final_vs_market| <= c2 * "
        "|che_early|` and the 90% interval of `che_early` excludes 0 (owner decision "
        "2026-11-30). It describes a pattern in the polls, an early deviation from the other "
        "houses' market that narrowed near the vote, and says nothing about why: opinion may "
        "have moved, the market may have moved, or the house may have changed its method "
        "([ADR-0003](../decisions/0003-neutral-language.md)).\n\n"
    )
    out.write(
        "**Caveat (T-042 D-7).** With 3 or 4 houses, the market of a house is the average of "
        "the 2 or 3 others, so one house whose early deviation narrows also moves the market "
        "the other houses are compared with: a mirror pattern can appear in a house whose own "
        "polls did not change. `early_ref_houses` and `final_ref_houses` name the houses behind "
        'each market. A flag on "others" reflects how many options a house names; it stays '
        "in the output but does not count in the trust score (T-042 Q-4).\n\n"
    )
    out.write(
        f"**Result.** {len(ok)} of {len(flags)} units evaluable, {len(flagged)} flagged"
        + (
            ": "
            + ", ".join(
                f"{row.pollster_id} on {_entity(row.entity_id)} in `{row.election_id}`"
                for row in flagged.itertuples(index=False)
            )
            if len(flagged)
            else ""
        )
        + ".\n\n"
    )
    if len(ok):
        table = pd.DataFrame(
            {
                "election": ok["election_id"],
                "house": ok["pollster_id"],
                "entity": ok["entity_id"].map(_entity),
                "early polls": ok["n_early"],
                "che early (pp)": ok["che_early"],
                "90% interval": [
                    _interval(low, high)
                    for low, high in zip(
                        ok["che_early_ci90_low"], ok["che_early_ci90_high"], strict=True
                    )
                ],
                "final (pp)": ok["he_final_vs_market"],
                "ratio": ok["ratio"],
                "p if constant": ok["p_flag_if_constant"],
                "reference houses (early / final)": [
                    f"{early.replace(',', ', ').replace(';', ', ') or '-'} / "
                    f"{final.replace(',', ', ').replace(';', ', ') or '-'}"
                    for early, final in zip(
                        ok["early_ref_houses"].fillna(""),
                        ok["final_ref_houses"].fillna(""),
                        strict=True,
                    )
                ],
                "flag": _checked(ok, "flag").map({True: "**yes**", False: "no"}),
            }
        )
        out.write(
            _md_table(
                table,
                {
                    "early polls": ".0f",
                    "che early (pp)": "+.1f",
                    "final (pp)": "+.1f",
                    "ratio": ".2f",
                    "p if constant": ".3f",
                },
            )
        )
        out.write(
            "\n`ratio` is `|final| / |che early|`; `p if constant` is the probability that the "
            "final poll's sampling noise alone would raise the flag if the house's deviation had "
            "stayed at `che early` until the vote.\n\n"
        )
    grid = p4.calibration
    out.write("### 11.1 Calibration grid\n\n")
    if grid.empty:
        out.write("The grid is empty in this run.\n")
        return out.getvalue()
    base = grid[grid["variation_id"] == BASELINE].iloc[0]
    out.write(
        f"No threshold is fitted. The grid is {len(grid)} points: `c1` and `c2` over "
        "their documented values, then one change at a time from the defaults (the window, the "
        "final measure, the minimum of early polls, the interval condition and the ballot "
        "regime of the early polls). At the baseline "
        f"{int(base['n_evaluable'])} units are evaluable and {int(base['n_flagged'])} flagged; "
        "`expected if constant` is the number of flags that sampling noise alone would raise "
        "if every evaluable house's deviation had stayed constant.\n\n"
    )
    view = pd.DataFrame(
        {
            "variation": grid["variation_id"],
            "value": grid["value"],
            "evaluable": grid["n_evaluable"],
            "flagged": grid["n_flagged"],
            "expected if constant": grid["expected_if_constant"],
            "flagged only here": grid["added_vs_baseline"].map(_units),
            "flagged only in baseline": grid["removed_vs_baseline"].map(_units),
        }
    )
    out.write(
        _md_table(view, {"evaluable": ".0f", "flagged": ".0f", "expected if constant": ".3f"})
    )
    varied = grid[grid["variation_id"] != BASELINE]
    if len(ok):
        smallest = float(ok["che_early"].abs().min())
        if smallest >= float(grid["c1"].max()):
            out.write(
                f"\n`c1` does not bind on this data: every evaluable `|che_early|` is at least "
                f"{smallest:.1f} pp. "
            )
        else:
            out.write(
                f"\n`c1` binds for some units: the smallest evaluable `|che_early|` is "
                f"{smallest:.1f} pp. "
            )
    else:
        out.write("\n")
    thresholds = grid[
        grid["variation_id"].str.startswith("c1-") | (grid["variation_id"] == BASELINE)
    ]
    counts = thresholds.groupby("c2")["n_flagged"].apply(
        lambda s: str(int(s.min())) if s.min() == s.max() else f"{int(s.min())} to {int(s.max())}"
    )
    out.write(
        "Over the (`c1`, `c2`) points, the number of flagged units is "
        + ", ".join(f"{count} at `c2` = {c2:g}" for c2, count in counts.items())
        + ". The defaults are kept: nothing in the grid is a reason to move them, and they were "
        "not chosen to flag or spare any house.\n"
    )
    mirror = varied[varied["variation_id"].str.startswith("min-early")]
    flagged_houses = set(flagged["pollster_id"])
    for row in mirror.itertuples(index=False):
        added = [unit for unit in str(row.added_vs_baseline).split(";") if unit]
        if not added:
            continue
        other_houses = [unit for unit in added if unit.split("/")[1] not in flagged_houses]
        out.write(
            f"\nWith `min_early_polls` = {row.min_early_polls}, {row.n_evaluable} units are "
            f"evaluable and {_units(row.added_vs_baseline)} is flagged in addition"
            + (
                ", in a house with no flag at the baseline: the pattern the caveat above "
                "describes (D-7), which this grid cannot tell apart from a change in that "
                "house's own polls"
                if other_houses
                else ""
            )
            + ".\n"
        )
    out.write("\n" + CONVERGENCE_NOTE + "\n")
    return out.getvalue()


# --- 12. Trust score ------------------------------------------------------------------------


COMPONENT_LABELS: dict[str, str] = {
    "relative_accuracy": "accuracy (M-5.1a)",
    "systematic_bias": "bias (M-5.1b)",
    "transparency": "transparency (M-5.1c)",
    "behaviour": "behaviour (M-5.1d)",
    "track_record": "track record (M-5.1e)",
}


def _grade_cell(row: object) -> str:
    grade = getattr(row, "grade", None)
    if _missing(grade) or grade == "":
        return str(getattr(row, "grade_status", "-")).replace("_", " ")
    return f"{grade} ({float(row.score):.2f})"  # type: ignore[attr-defined]


def render_trust(report: "Report") -> str:
    """Section 12: the provisional trust score (M-5.1) and its sensitivity table."""
    p4 = report.phase4
    assert p4 is not None
    out = io.StringIO()
    if p4.trust is None:
        out.write(
            "**Limits.** The trust score is not computed in this run: "
            f"{p4.trust_note}. Nothing is filled in.\n"
        )
        return out.getvalue()
    result = p4.trust
    scores, components = result.scores, result.components
    graded = scores[scores["grade_status"] == trust_module.GRADED]
    pool = sorted(graded["pollster_id"])
    settings = result.settings.set_index("parameter")["value"]
    graded_elections = [e for e in str(settings.get("graded_elections", "")).split(";") if e]
    analysed = sorted(set(report.baseline.prepared.polls["election_id"]))
    outside = [e for e in analysed if e not in graded_elections]
    max_score = pd.to_numeric(graded["max_score"], errors="coerce").max()
    flag_parts = components[
        (components["component"] == "behaviour")
        & (components["level"] == "part")
        & components["part"].isin(["convergence", "herding"])
    ]
    flags_out_of_basis = not flag_parts.empty and bool(
        (flag_parts["status"] == trust_module.STATUS_NOT_IN_BASIS).all()
    )
    out.write(
        f"**Limits.** The score is provisional and internal ([ADR-0007](../decisions/"
        "0007-mvp-scope.md), [ADR-0010](../decisions/0010-grades-and-card-framing.md)): "
        f"a grade needs final polls in at least {settings.get('min_elections_for_grade', '3')} "
        "elections, and every grade is provisional while the final polls cover few elections "
        "and the weights are not validated out of sample (M-5.2, M-5.4). "
        + (
            f"The grades use {_plural(len(graded_elections), 'election')} "
            f"({', '.join(f'`{e}`' for e in graded_elections)}); "
            f"{', '.join(f'`{e}`' for e in outside)} is in the descriptive sections above but "
            "in no input of the score (`graded_elections`, "
            "[ADR-0020](../decisions/0020-annulled-election-in-analysis.md)); variant G1 below "
            "grades it. "
            if outside and graded_elections
            else ""
        )
        + f"{len(pool)} of {len(scores)} houses are rated "
        f"({_names(pool, report) if pool else 'none'}); the others have no grade yet. "
        "A percentile is a rank among the rated houses: with 3 houses it moves in steps of "
        "25, and a grade says how a house ranks among them, not an absolute level. The weights "
        "(accuracy 35%, bias 30%, transparency 15%, behaviour 10%, track record 10%) are the "
        "M-5.1 defaults and are not validated (M-5.4). The behaviour component counts a flag "
        "only when every rated house could be evaluated"
        + (
            ": in the graded elections M-3.3 and M-3.4 are not evaluable for every rated house "
            "(sections 10 and 11), so no flag changes a score"
            if flags_out_of_basis
            else ""
        )
        + ". The shrinkage keeps "
        "every score at or below its stated maximum"
        + (
            f" (at most {max_score:.1f} here), so no house can reach grade A yet"
            if not _missing(max_score)
            else ""
        )
        + ". Grades are provisional and internal, never final ratings.\n\n"
    )
    table = pd.DataFrame(
        {
            "house": scores["pollster_id"],
            "elections": scores["n_elections"],
            "score": scores["score"],
            "max score": scores["max_score"],
            "grade (provisional, internal)": [
                grade if not _missing(grade) and grade != "" else status.replace("_", " ")
                for grade, status in zip(scores["grade"], scores["grade_status"], strict=True)
            ],
            "certainty": scores["certainty"],
        }
    )
    out.write(_md_table(table, {"elections": ".0f", "score": ".2f", "max score": ".1f"}))
    top = components[components["level"] == "component"]
    cells: dict[str, list[str]] = {"house": list(scores["pollster_id"])}
    for key, label in COMPONENT_LABELS.items():
        column = []
        for house in scores["pollster_id"]:
            row = top[(top["pollster_id"] == house) & (top["component"] == key)]
            if row.empty:
                column.append("-")
                continue
            item = row.iloc[0]
            if item["status"] == trust_module.STATUS_OK:
                column.append(
                    f"{float(item['percentile']):.0f} ({_cell(item['raw_value'], '.2f')})"
                )
            else:
                column.append(str(item["status"]).replace("_", " "))
        cells[label] = column
    out.write(
        "\nPercentile among the rated houses (0 to 100, higher is closer to the result, more "
        "consistent in direction, more transparent) and, in brackets, the raw value (pp for "
        "accuracy and bias, a percentage of items for transparency, a penalty rate for "
        "behaviour, elections for the track record):\n\n"
    )
    out.write(_md_table(pd.DataFrame(cells)))
    parts = components[
        (components["component"] == "behaviour")
        & (components["level"] == "part")
        & components["part"].isin(["convergence", "herding"])
    ]
    if not parts.empty:
        view = pd.DataFrame(
            {
                "house": parts["pollster_id"],
                "part": parts["part"],
                "units": parts["inputs"],
                "status": parts["status"],
                "reason": parts["reason"].replace("", "-"),
            }
        )
        out.write(
            "\nThe behaviour flags behind M-5.1d, per house (`not_in_basis`: the flag is shown "
            "but not scored, because not every rated house is evaluable):\n\n"
        )
        out.write(_md_table(view))
    out.write("\n### 12.1 Sensitivity of the grades\n\n")
    sensitivity = result.sensitivity
    if sensitivity is None or sensitivity.empty:
        out.write("The sensitivity table is not part of this run.\n")
        return out.getvalue()
    variants = list(dict.fromkeys(sensitivity["variant"]))
    changed = sensitivity[sensitivity["grade_changed"].astype(bool)]
    scope_variant = trust_module.SCOPE_VARIANT[0]
    out.write(
        f"{len(variants)} variants, each changing one choice of the score: "
        "the election weights (R1 to R3), the accuracy measure (A1), the bias measure and the "
        "minimum of units (B1 to B3), the behaviour basis (H1, H2), the pool of houses (P1) "
        "and the component weights (W1), fixed before the results were seen (T-043 Log)"
        + (
            f"; and {scope_variant}, every analysed election graded, the annulled round "
            "included (fixed by [ADR-0020](../decisions/0020-annulled-election-in-analysis.md) "
            "before this build)"
            if scope_variant in variants
            else ""
        )
        + ". Each cell is the grade (and score) of the house "
        "under the variant; the baseline column is the default. "
        f"{len(changed)} (variant, house) grades differ from the baseline.\n\n"
    )
    houses = list(scores["pollster_id"])
    rows = [
        {"variant": "baseline", "change": "defaults (T-043)"}
        | {house: _grade_cell(row) for house, row in _by_house(scores).items()}
    ]
    for variant in variants:
        subset = sensitivity[sensitivity["variant"] == variant]
        rows.append(
            {"variant": variant, "change": subset.iloc[0]["description"]}
            | {
                row.pollster_id: _grade_cell(row)
                + (" **changed**" if bool(row.grade_changed) else "")
                for row in subset.itertuples(index=False)
            }
        )
    view = pd.DataFrame.from_records(rows, columns=["variant", "change", *houses]).fillna("-")
    out.write(_md_table(view))
    out.write("\n")
    for house in pool:
        subset = sensitivity[
            (sensitivity["pollster_id"] == house) & (sensitivity["grade_status"] == "graded")
        ]
        base_grade = scores.loc[scores["pollster_id"] == house, "grade"].iloc[0]
        same = int((subset["grade"] == base_grade).sum())
        out.write(
            f"- {house}: the baseline grade ({base_grade}) is the grade in {same} of "
            f"{len(subset)} variants that give the house a grade.\n"
        )
    strict = sensitivity[sensitivity["grade_status"] == "insufficient_data"]
    if len(strict):
        out.write(
            f"- Under the variant(s) {', '.join(sorted(set(strict['variant'])))}, no house gets a "
            "score: behaviour is not evaluable for every house, and nothing is imputed.\n"
        )
    out.write(
        "\nA grade that differs between variants shows how far the ranking among 3 houses "
        "depends on one choice of the score: a small difference between two inputs moves a "
        "house by a percentile step. The grades stay provisional and internal.\n"
    )
    out.write(_render_scope_variant(sensitivity, scores))
    return out.getvalue()


def _render_scope_variant(sensitivity: pd.DataFrame, scores: pd.DataFrame) -> str:
    """Section 12.2: the default next to variant G1 (ADR-0020), with ``N`` and certainty."""
    name = trust_module.SCOPE_VARIANT[0]
    rows = sensitivity[sensitivity["variant"] == name]
    if rows.empty:
        return ""
    base = _by_house(scores)
    out = io.StringIO()
    out.write(f"\n### 12.2 The annulled round graded (variant {name})\n\n")
    out.write(
        "The default grades leave the annulled round out of every input of the score "
        "([ADR-0020](../decisions/0020-annulled-election-in-analysis.md)). Variant "
        f"{name} grades every analysed election: the round adds an election to `N` for each "
        "house with a final poll in it, and its common miss enters the bias model whose `m` "
        "feeds the bias component. The table shows how each grade, score and certainty level "
        "moves.\n\n"
    )
    records = []
    for row in rows.itertuples(index=False):
        default = base.get(row.pollster_id)
        records.append(
            {
                "house": row.pollster_id,
                "elections (default)": getattr(default, "n_elections", "-"),
                f"elections ({name})": row.n_elections,
                "grade (default)": _grade_cell(default) if default is not None else "-",
                f"grade ({name})": _grade_cell(row)
                + (" **changed**" if bool(row.grade_changed) else ""),
                "certainty (default)": getattr(default, "certainty", "-"),
                f"certainty ({name})": row.certainty,
            }
        )
    out.write(_md_table(pd.DataFrame.from_records(records)))
    return out.getvalue()


def _by_house(scores: pd.DataFrame) -> dict[str, object]:
    return {row.pollster_id: row for row in scores.itertuples(index=False)}

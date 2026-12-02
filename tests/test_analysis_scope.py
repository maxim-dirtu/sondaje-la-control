"""The analysis scope (T-061): elections in ``data/`` outside ``analysis_elections`` change no
output. The fixture adds an out-of-scope European election to the DATA_MODEL §10 example:
registry row, results, an election manifest, a poll with its document, and inventory rows (one
of them on a document that an in-scope poll also uses)."""

import shutil
from pathlib import Path
from typing import Any

import pytest

from conftest import FIXTURES, DataDir
from sondaje import config as config_module
from sondaje.pipeline import run_pipeline
from sondaje.prep import prepare
from sondaje.site.data import load_site_data
from sondaje.site.sources import SourceIndex
from sondaje.validation.model import Severity

IN_SCOPE = ("parl-2099-cd",)
OUT = "ep-2099"
EURO_URL = "https://example.org/exemplar/euro-2099.pdf"
RESULTS_URL = "https://example.org/aep/ep-2099/rezultate.csv"
OUT_POLL = "exemplar-ep-2099-20990601"


def _provenance(url: str, source_type: str = "official") -> list[str]:
    return [url, source_type, "2099-06-20", "true", ""]


def add_out_of_scope_election(data: DataDir) -> None:
    """A complete, valid election outside :data:`IN_SCOPE`, with a poll and inventory rows."""
    header, rows = data.read("registry/elections.csv")
    registry_row = [OUT, "european", "european_parliament", "1", "2099-06-07", "EP 2099", "held"]
    rows.append([*registry_row, *_provenance("https://example.org/bec/ep-2099")])
    data.write("registry/elections.csv", header, rows)

    header, _ = data.read("elections/parl-2099-cd/results.csv")
    votes = {"alfa": (600, 40), "beta": (400, 60)}
    results = []
    for index, scope in enumerate(("domestic", "diaspora", "total")):
        for entity, (domestic, diaspora) in votes.items():
            count = (domestic, diaspora, domestic + diaspora)[index]
            results.append([OUT, scope, entity, str(count), *_provenance(RESULTS_URL)])
    data.write(f"elections/{OUT}/results.csv", header, results)
    header, _ = data.read("elections/parl-2099-cd/results_totals.csv")
    totals = [
        [OUT, scope, "", "", str(valid), "", *_provenance(RESULTS_URL)]
        for scope, valid in (("domestic", 1000), ("diaspora", 100), ("total", 1100))
    ]
    data.write(f"elections/{OUT}/results_totals.csv", header, totals)
    header, rows = data.read("elections/parl-2099-cd/archive_manifest.csv")
    manifest = list(rows[0])
    manifest[0], manifest[7] = f"{OUT}-doc-001", RESULTS_URL
    data.write(f"elections/{OUT}/archive_manifest.csv", header, [manifest])

    polls = "polls/exemplar/polls.csv"
    data.append_copy(
        polls,
        2,
        poll_id=OUT_POLL,
        election_id=OUT,
        fieldwork_start="2099-05-28",
        fieldwork_end="2099-06-01",
        published_date="2099-06-02",
        sample_size_expressed="",
        document_id="exemplar-doc-002",
        source_url=EURO_URL,
        retrieved_at="2099-06-03",
    )
    header, rows = data.read("polls/exemplar/poll_results.csv")
    for order, (label, entity, share) in enumerate(
        (("Partidul Alfa", "alfa", "55"), ("Partidul Beta", "beta", "45")), start=1
    ):
        row = dict(zip(header, rows[0], strict=True))
        row.update(
            poll_id=OUT_POLL,
            share_base="expressed_option",
            option_order=str(order),
            option_label=label,
            entity_id=entity,
            share_raw=share,
            source_url=EURO_URL,
            retrieved_at="2099-06-03",
        )
        rows.append([row[column] for column in header])
    data.write("polls/exemplar/poll_results.csv", header, rows)
    data.append_copy(
        "polls/exemplar/archive_manifest.csv",
        2,
        document_id="exemplar-doc-002",
        title="Sondaj europarlamentare 2099",
        published_date="2099-06-02",
        archive_url=f"https://web.archive.org/web/20990602120000/{EURO_URL}",
        sha256="0" * 64,
        raw_path="data/raw/polls/exemplar/exemplar-doc-002.pdf",
        source_url=EURO_URL,
        retrieved_at="2099-06-03",
    )
    inventory = "polls/exemplar/inventory.csv"
    data.append_copy(
        inventory,
        2,
        publication_url=EURO_URL,
        election_id=OUT,
        fieldwork_start="2099-05-28",
        fieldwork_end="2099-06-01",
        published_date="2099-06-02",
        document_id="exemplar-doc-002",
        poll_id=OUT_POLL,
        source_url=EURO_URL,
        retrieved_at="2099-06-03",
    )
    # The in-scope report also carries an out-of-scope question (archived, not extracted yet).
    data.append_copy(inventory, 2, election_id=OUT, status="archived", poll_id="")
    data.append_copy(
        inventory,
        3,
        publication_url="https://example.org/stiri/euro-2099",
        election_id=OUT,
        status="found",
        exclusion_reason="",
        poll_id="",
        source_url="https://example.org/stiri/euro-2099",
    )


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """The whole metric pipeline and the site's data layer, run at the same paths on the
    example data without and with the out-of-scope election (scope = :data:`IN_SCOPE`)."""
    work = tmp_path_factory.mktemp("scope")
    data_dir, build_dir = work / "data", work / "build"
    out: dict[str, Any] = {}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(config_module, "DEFAULT_ANALYSIS_ELECTIONS", IN_SCOPE)
        for name in ("without", "with"):
            shutil.rmtree(data_dir, ignore_errors=True)
            shutil.rmtree(build_dir, ignore_errors=True)
            shutil.copytree(FIXTURES / "example", data_dir)
            if name == "with":
                add_out_of_scope_election(DataDir(data_dir))
                errors = [i for i in DataDir(data_dir).issues() if i.severity is Severity.ERROR]
                assert errors == []
            run_pipeline(data_dir, build_dir)
            out[name] = (_tree(build_dir), load_site_data(build_dir, data_dir))
        out["data"] = work / "data-with"
        shutil.copytree(data_dir, out["data"])
    return out


def test_an_out_of_scope_election_changes_no_build_table(runs) -> None:
    without, with_ = runs["without"][0], runs["with"][0]
    assert sorted(with_) == sorted(without)
    assert [name for name in without if with_[name] != without[name]] == []
    assert "report/inventory.csv" in without


def test_the_site_sources_ignore_an_out_of_scope_election(runs) -> None:
    def view(site):
        index = SourceIndex(
            site.canonical_polls,
            site.poll_manifests,
            site.inventories,
            site.results,
            site.election_manifests,
        )
        return index.documents(), list(site.registry.elections["election_id"]), site.election_ids

    documents, registry, elections = view(runs["with"][1])
    assert (documents, registry, elections) == view(runs["without"][1])
    assert OUT not in {d.owner_id for d in documents}
    assert "exemplar-doc-002" not in {d.document.document_id for d in documents}


def test_the_whole_scope_includes_the_election(runs) -> None:
    data_dir = runs["data"]
    prepared = prepare(data_dir, config_module.MethodologyConfig(analysis_elections=None))
    assert OUT_POLL in set(prepared.polls["poll_id"])
    scoped = prepare(data_dir, config_module.MethodologyConfig(analysis_elections=IN_SCOPE))
    assert OUT_POLL not in set(scoped.polls["poll_id"])

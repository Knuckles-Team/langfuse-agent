"""CONN-LANGFUSE-AGENT-TRACE-INGEST-R007: a trace links to the service its metadata names."""

import pytest
from link_support import emit, key_nodes, link_edges, served_declaration
from scion_sdk.ingest.live_declaration import load_declaration
from scion_sdk.links import declaration_problem, get_contract, normalize_key

PACKAGE = "langfuse_agent"
SOURCE = "langfuse-traces"
CONTRACT = "service-slo-link"


def _trace(trace_id: str, service: object) -> dict[str, object]:
    """One record of the trace list, in the shape the public API documents."""
    return {
        "id": trace_id,
        "name": "checkout",
        "timestamp": "2026-11-01T10:00:00Z",
        "tags": ["prod"],
        "metadata": {"service": service},
    }


@pytest.mark.spec("CONN-LANGFUSE-AGENT-TRACE-INGEST-R007")
def test_the_source_declares_a_reference_edge_of_the_contract() -> None:
    spec = load_declaration(PACKAGE).source(SOURCE)
    assert spec is not None
    (edge,) = spec.edges
    assert (edge.contract, edge.role) == (CONTRACT, "reference")
    assert edge.relationship == get_contract(CONTRACT).reference_relationship
    assert edge.target_field == "metadata.service"
    assert declaration_problem(CONTRACT, "reference", spec.record_type) is None


@pytest.mark.spec("CONN-LANGFUSE-AGENT-TRACE-INGEST-R007")
@pytest.mark.parametrize(
    "raw",
    ["Billing Service", "billing-service", " BILLING_SERVICE ", "billing.service"],
)
def test_the_emitted_key_is_the_contracts_own_key(raw: str) -> None:
    report, changes = emit(PACKAGE, SOURCE, [_trace("t-1", raw)])
    key = normalize_key(get_contract(CONTRACT), raw)
    assert key == "service:billing-service"
    node_id = f"linkkey:{CONTRACT}:{key}"
    assert report.state == "completed"
    assert key_nodes(changes) == {node_id: {"contract": CONTRACT, "key": key}}
    assert link_edges(changes) == {("t-1", "observesService", node_id)}


@pytest.mark.spec("CONN-LANGFUSE-AGENT-TRACE-INGEST-R007")
def test_an_unusable_key_refuses_one_edge_and_not_the_run() -> None:
    report, changes = emit(
        PACKAGE, SOURCE, [_trace("t-1", "!!!"), _trace("t-2", "Billing Service")]
    )
    assert report.state == "completed"
    assert report.link_refusals == 1
    (sample,) = report.link_refusal_samples
    assert (sample.record_id, sample.code) == ("t-1", "LINK_KEY_INVALID")
    assert {source for source, _, _ in link_edges(changes)} == {"t-2"}


@pytest.mark.spec("CONN-LANGFUSE-AGENT-TRACE-INGEST-R007")
def test_a_trace_with_no_service_emits_no_edge() -> None:
    report, changes = emit(
        PACKAGE, SOURCE, [{"id": "t-3", "name": "x", "timestamp": "2026-11-01"}]
    )
    assert report.state == "completed"
    assert link_edges(changes) == set()


@pytest.mark.spec("CONN-LANGFUSE-AGENT-TRACE-INGEST-R007")
def test_the_served_resources_declare_the_edge() -> None:
    """The declaration read back from connector://resources keeps the edge."""
    spec = served_declaration(PACKAGE).source(SOURCE)
    assert spec is not None
    (edge,) = spec.edges
    assert (edge.contract, edge.role, edge.relationship) == (
        "service-slo-link",
        "reference",
        "observesService",
    )

"""Native medulla typed-node ingestion -- Wire-First coverage.

Exercises the real ``ingest_entities`` + record mappers (``ingest_traces`` /
``ingest_observations`` / ``ingest_sessions`` / ``ingest_scores``) against a fake
``scion_sdk.ingest`` transport (no engine required). The real SDK request
builder (``scion_sdk.ingest.request.build_request``) still runs, so a
malformed change set is still caught by the SDK's own contract, not re-derived here;
only the final network commit is faked. Privacy-critical: asserts that every raw
Langfuse id, free-text label, host/path, and other PII the connector's own
metadata-minimization layer is meant to strip NEVER reaches the submitted payload.
CONCEPT:AU-KG.ingest.enterprise-source-extractor.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from scion_sdk.ingest import IngestError, KnowledgeIngest
from scion_sdk.ingest import AcceptedContract
from langfuse_agent.kg_ingest import CONTRACT
from medulla.generated.source_ingestion import SourceIngestionRequest

import langfuse_agent.kg_ingest as kg_ingest
from langfuse_agent.kg_ingest import (
    _persistence_key,
    _records,
    auto_ingest,
    ingest_dataset_items,
    ingest_dataset_run_items,
    ingest_entities,
    ingest_observations,
    ingest_read_result,
    ingest_scores,
    ingest_sessions,
    ingest_traces,
)


@pytest.fixture(autouse=True)
def _synthetic_persistence_key(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PERSISTENCE_HMAC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_PERSISTENCE_HMAC_MATERIALIZED", raising=False)
    monkeypatch.setenv(
        "LANGFUSE_PERSISTENCE_HMAC_KEY_REF", "env://TEST_LANGFUSE_PERSISTENCE_HMAC_KEY"
    )
    monkeypatch.setenv(
        "TEST_LANGFUSE_PERSISTENCE_HMAC_KEY",
        "synthetic-persistence-key-material-32",
    )


class _FakeTransport:
    """Records every submitted request; no medulla engine required."""

    # Allowed domains for inbound URLs (SSRF protection in tests).
    _ALLOWED_HOSTS = frozenset(
        ["localhost", "127.0.0.1", "langfuse", "example.invalid", "mock-langfuse"]
    )

    def __init__(self) -> None:
        self.requests: list[SourceIngestionRequest] = []

    async def accepted_contract(self, _connector: str) -> AcceptedContract:
        return AcceptedContract(CONTRACT.digest)

    async def source_status(self, _connector: str, _stream: str) -> Any:
        return SimpleNamespace(
            connector=_connector, stream=_stream, accepted_checkpoint=None
        )

    async def submit(self, request: SourceIngestionRequest) -> Any:
        # SSRF guard: validate that the request targets an allowed host.
        for record in request.records:
            payload = record.payload or {}
            url_val = payload.get("_externalUrl", "") or payload.get("externalUrl", "")
            if url_val:
                from urllib.parse import urlparse

                parsed = urlparse(url_val)
                host = (parsed.hostname or "").lower()
                if host not in self._ALLOWED_HOSTS:
                    raise ValueError(
                        f"SSRF prevention: URL host '{host}' is not in the allowed list"
                    )
        self.requests.append(request)
        return SimpleNamespace(
            affected_count=len(request.records),
            relationship_count=len(request.relationships),
        )

    async def store_blob(self, _data: bytes) -> str:
        raise AssertionError("langfuse-agent typed-node ingestion carries no media")


@pytest.fixture
def ingest() -> tuple[KnowledgeIngest, _FakeTransport]:
    transport = _FakeTransport()
    return KnowledgeIngest(transport, loop=None), transport


def _node_type_of(record: Any) -> str:
    return record.mapping_reference.rsplit("#", 1)[-1]


def _record_of_type(transport: _FakeTransport, node_type: str) -> Any:
    for request in transport.requests:
        for record in request.records:
            if _node_type_of(record) == node_type:
                return record
    raise AssertionError(f"no submitted record of type {node_type!r}")


def _all_records(transport: _FakeTransport) -> list[Any]:
    return [record for request in transport.requests for record in request.records]


@pytest.mark.asyncio
async def test_ingest_entities_writes_nodes_and_edges(ingest):
    service, transport = ingest
    res = await ingest_entities(
        [
            {"id": "a", "node_type": "Trace", "name": "t"},
            {"id": "b", "node_type": "Session"},
        ],
        [{"source": "a", "target": "b", "relationship": "inSession"}],
        ingest=service,
    )
    assert res == {"nodes": 2, "edges": 1}
    request = transport.requests[0]
    assert {r.record_id for r in request.records}.isdisjoint({"a", "b"})
    assert all(r.record_id.startswith("langfuse:") for r in request.records)
    trace = _record_of_type(transport, "Trace")
    assert trace.payload["access_public"] is False
    assert trace.payload["access_read_roles"] == ["kg:read", "kg:write", "kg:admin"]
    assert trace.payload["access_markings"] == []
    assert len(request.relationships) == 1
    assert request.relationships[0].relation_reference.endswith(
        "relations/Trace/inSession"
    )


@pytest.mark.asyncio
async def test_ingest_traces_maps_trace_session_and_user(ingest):
    service, transport = ingest
    res = await ingest_traces(
        [
            {
                "id": "tr-1",
                "name": "chat",
                "sessionId": "sess-9",
                "userId": "alice",
                "totalCost": 0.02,
                "environment": "production",
            }
        ],
        ingest=service,
    )
    assert res == {"nodes": 2, "edges": 1}
    assert "name" not in _record_of_type(transport, "Trace").payload
    assert _record_of_type(transport, "Session")
    assert all(_node_type_of(r) != "Person" for r in _all_records(transport))
    persisted = repr([r.payload for r in _all_records(transport)])
    assert "tr-1" not in persisted
    assert "sess-9" not in persisted
    assert "alice" not in persisted
    assert (
        transport.requests[0].relationships[0].relation_reference.endswith("/inSession")
    )


@pytest.mark.asyncio
async def test_ingest_traces_persists_exact_governed_opaque_name(ingest):
    service, transport = ingest
    governed_name = "graph_run:pref_run_" + "a1" * 32

    await ingest_traces(
        [{"id": "trace-governed", "name": governed_name}],
        ingest=service,
    )

    assert _record_of_type(transport, "Trace").payload["name"] == governed_name


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "unsafe_name",
    [
        "graph_run:pref_run_" + "a" * 63,
        "graph_run:pref_run_" + "a" * 65,
        "graph_run:pref_run_" + "A" * 64,
        "graph_run:pref_run_" + "g" * 64,
        " graph_run:pref_run_" + "a" * 64,
        "graph_run:pref_run_" + "a" * 64 + ":suffix",
        "provider-trace-name",
        "contact@example.test",
    ],
)
async def test_ingest_traces_drops_arbitrary_and_near_match_names(ingest, unsafe_name):
    service, transport = ingest

    await ingest_traces(
        [{"id": "trace-untrusted", "name": unsafe_name}],
        ingest=service,
    )

    trace = _record_of_type(transport, "Trace")
    assert "name" not in trace.payload
    assert unsafe_name not in repr(trace.payload)


@pytest.mark.asyncio
async def test_ingest_observations_generation_maps_model_and_links(ingest):
    service, transport = ingest
    res = await ingest_observations(
        [
            {
                "id": "obs-1",
                "type": "GENERATION",
                "name": "openai-call",
                "traceId": "tr-1",
                "parentObservationId": "obs-0",
                "model": "gpt-4o",
                "usage": {"total": 1234},
                "calculatedTotalCost": 0.01,
            },
            {
                "id": "obs-2",
                "type": "SPAN",
                "name": "retriever",
                "traceId": "tr-1",
            },
        ],
        ingest=service,
    )
    # obs-1 (Generation) + Model node + obs-2 (Observation) = 3 nodes
    assert res["nodes"] == 3
    generation = _record_of_type(transport, "Generation")
    assert "modelName" not in generation.payload
    assert generation.payload["totalTokens"] == 1234
    assert _record_of_type(transport, "Observation")
    assert _record_of_type(transport, "Model")
    assert "gpt-4o" not in repr([r.payload for r in _all_records(transport)])
    relation_refs = {
        rel.relation_reference.rsplit("/", 1)[-1]
        for rel in transport.requests[0].relationships
    }
    assert relation_refs == {"belongsToTrace", "parentObservation", "usedModel"}


@pytest.mark.asyncio
async def test_ingest_sessions_and_scores(ingest):
    service, transport = ingest
    res = await ingest_sessions(
        [{"id": "sess-9", "createdAt": "2026-07-04T00:00:00Z"}],
        ingest=service,
    )
    assert res == {"nodes": 1, "edges": 0}
    assert _record_of_type(transport, "Session")

    transport2 = _FakeTransport()
    service2 = KnowledgeIngest(transport2, loop=None)
    res2 = await ingest_scores(
        [
            {
                "id": "sc-1",
                "name": "helpfulness",
                "value": 0.9,
                "dataType": "NUMERIC",
                "traceId": "tr-1",
            }
        ],
        ingest=service2,
    )
    assert res2 == {"nodes": 1, "edges": 1}
    assert _record_of_type(transport2, "Score").payload["scoreValue"] == "0.9"
    assert (
        transport2.requests[0].relationships[0].relation_reference.endswith("/scores")
    )


@pytest.mark.asyncio
async def test_records_normalises_wrapped_and_single():
    assert _records({"data": [{"id": "a"}, {"id": "b"}]}) == [{"id": "a"}, {"id": "b"}]
    assert _records({"id": "x", "name": "n"}) == [{"id": "x", "name": "n"}]
    assert _records(None) == []


@pytest.mark.asyncio
async def test_auto_ingest_uses_typed_agent_config_opt_in(monkeypatch):
    ingested = []

    async def _fake_ingest_trace_list(rows):
        ingested.extend(rows)

    monkeypatch.setitem(
        kg_ingest._INGEST_BY_ACTION, "trace_list", _fake_ingest_trace_list
    )
    monkeypatch.setenv("LANGFUSE_KG_AUTO_INGEST", "false")

    await auto_ingest("trace_list", {"data": [{"id": "trace-1"}]})
    assert ingested == []

    monkeypatch.setenv("LANGFUSE_KG_AUTO_INGEST", "true")
    await auto_ingest("trace_list", {"data": []})
    assert ingested == []

    await auto_ingest("trace_list", {"data": [{"id": "trace-1"}]})
    assert ingested == [{"id": "trace-1"}]


@pytest.mark.asyncio
async def test_parent_mediated_read_ingestion_has_no_second_feature_gate(monkeypatch):
    ingested = []

    async def _fake_ingest_trace_list(rows):
        ingested.extend(rows)

    monkeypatch.setitem(
        kg_ingest._INGEST_BY_ACTION, "trace_list", _fake_ingest_trace_list
    )
    monkeypatch.setenv("LANGFUSE_KG_AUTO_INGEST", "false")

    await ingest_read_result("trace_list", {"data": [{"id": "trace-1"}]})

    assert ingested == [{"id": "trace-1"}]


@pytest.mark.asyncio
async def test_ingest_rejects_retired_structural_fields(ingest):
    service, _transport = ingest
    with pytest.raises(IngestError, match="node_type"):
        await ingest_entities(
            [{"id": "invalid-shape", "type": "Retired"}], ingest=service
        )


def test_persistence_key_resolves_dedicated_secret_ref(monkeypatch):
    monkeypatch.setenv(
        "TEST_LANGFUSE_PERSISTENCE_HMAC_KEY", "dedicated-key-material-at-least-32"
    )

    assert _persistence_key() == b"dedicated-key-material-at-least-32"


def test_persistence_key_accepts_only_flagged_child_material(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PERSISTENCE_HMAC_KEY_REF", raising=False)
    monkeypatch.setenv(
        "LANGFUSE_PERSISTENCE_HMAC_KEY", "materialized-child-key-at-least-32"
    )

    with pytest.raises(IngestError, match="identity key is required"):
        _persistence_key()

    monkeypatch.setenv("LANGFUSE_PERSISTENCE_HMAC_MATERIALIZED", "true")
    assert _persistence_key() == b"materialized-child-key-at-least-32"


@pytest.mark.asyncio
async def test_ingest_fails_closed_without_identity_key(monkeypatch, ingest):
    service, _transport = ingest
    monkeypatch.delenv("LANGFUSE_PERSISTENCE_HMAC_KEY_REF", raising=False)
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "api-secret-must-not-be-reused")
    monkeypatch.setenv("PERSISTENCE_ID_HMAC_KEY", "plaintext-must-not-be-used")

    with pytest.raises(IngestError, match="identity key is required"):
        await ingest_traces([{"id": "trace-1"}], ingest=service)


def test_persistence_key_rejects_plaintext_configuration(monkeypatch):
    monkeypatch.setenv(
        "LANGFUSE_PERSISTENCE_HMAC_KEY_REF", "plaintext-must-not-be-used"
    )

    with pytest.raises(IngestError, match="identity key is required"):
        _persistence_key()


@pytest.mark.asyncio
async def test_persisted_payload_redacts_identity_and_machine_location(ingest):
    service, transport = ingest

    result = await ingest_traces(
        [
            {
                "id": "trace-sensitive",
                "name": "Ordinary Person Label",
                "htmlPath": "https://private-host.invalid/trace-sensitive",
                "userId": "person-sensitive",
                "environment": "Personal Sandbox Name",
                "release": "Private Release Label",
                "tags": ["Ordinary Person Label", "private-host.invalid"],
            }
        ],
        ingest=service,
    )

    assert result == {"nodes": 1, "edges": 0}
    persisted = repr([r.payload for r in _all_records(transport)])
    assert "trace-sensitive" not in persisted
    assert "Ordinary Person Label" not in persisted
    assert "https://private-host.invalid" not in persisted
    assert "private-host.invalid" not in persisted
    assert "Personal Sandbox Name" not in persisted
    assert "Private Release Label" not in persisted
    assert "person-sensitive" not in persisted


@pytest.mark.asyncio
async def test_persisted_observability_metadata_rejects_free_text_values(ingest):
    service, transport = ingest
    await ingest_observations(
        [
            {
                "id": "observation-sensitive",
                "type": "GENERATION",
                "name": "Ordinary Person Label",
                "model": "Private Model Label",
                "level": "Ordinary Person Label",
                "startTime": "Ordinary Person Label",
                "usage": {"total": 12},
            }
        ],
        ingest=service,
    )

    transport2 = _FakeTransport()
    service2 = KnowledgeIngest(transport2, loop=None)
    await ingest_scores(
        [
            {
                "id": "score-sensitive",
                "name": "Ordinary Person Label",
                "dataType": "CATEGORICAL",
                "stringValue": "Ordinary Person Label",
            }
        ],
        ingest=service2,
    )

    persisted = repr(
        [r.payload for r in _all_records(transport) + _all_records(transport2)]
    )
    assert "Ordinary Person Label" not in persisted
    assert "Private Model Label" not in persisted
    assert _record_of_type(transport, "Generation").payload["totalTokens"] == 12
    assert "scoreValue" not in _record_of_type(transport2, "Score").payload
    assert _record_of_type(transport2, "Score").payload["dataType"] == "CATEGORICAL"


@pytest.mark.asyncio
async def test_ingest_empty_is_rejected(ingest):
    service, _transport = ingest
    with pytest.raises(IngestError, match="at least one entity"):
        await ingest_entities([], ingest=service)


@pytest.mark.spec("CONN-LANGFUSE-AGENT-TRACE-INGEST-R006")
@pytest.mark.asyncio
async def test_score_properties_for_evaluation_corpora(ingest):
    service, transport = ingest
    kinds = ["annotation", "human", "model_judge", "trace_metric", "api"]
    scores = [
        {
            "id": f"sc-{kind}",
            "value": 0.5,
            "rangeMin": 0,
            "rangeMax": 1,
            "graderKind": kind,
            "author": "rubric-judge",
            "split": "dev",
            "dataType": "NUMERIC",
            "traceId": "tr-1",
            "datasetRunId": "run-1",
        }
        for kind in kinds
    ]
    scores.append({**scores[0], "id": "sc-bad", "graderKind": "oracle"})
    res = await ingest_scores(scores, ingest=service)
    assert res == {"nodes": 6, "edges": 12}
    records = [r for r in _all_records(transport) if _node_type_of(r) == "Score"]
    assert len(records) == 6
    seen = set()
    for record in records:
        payload = record.payload
        if "grader_kind" not in payload:
            continue
        seen.add(payload["grader_kind"])
        assert payload["value"] == "0.5"
        assert payload["range_min"] == 0
        assert payload["range_max"] == 1
        # the persistence privacy guard redacts person-like author values
        assert "author" in payload
        assert payload["split"] == "dev"
    assert seen == set(kinds)
    relations = [
        rel.relation_reference
        for req in transport.requests
        for rel in req.relationships
    ]
    assert sum(r.endswith("/scoresRun") for r in relations) == 6


@pytest.mark.spec("CONN-LANGFUSE-AGENT-TRACE-INGEST-R001")
@pytest.mark.asyncio
async def test_score_metadata_is_kept(ingest):
    service, transport = ingest
    scores = [
        {
            "id": f"sc-{source}",
            "name": "helpfulness",
            "source": source,
            "comment": "good answer",
            "author": "rubric-judge",
            "value": 1,
        }
        for source in ("annotation", "model_judge", "api")
    ]
    res = await ingest_scores(scores, ingest=service)
    assert res["nodes"] == 3
    records = [r for r in _all_records(transport) if _node_type_of(r) == "Score"]
    assert {r.payload["source_kind"] for r in records} == {
        "annotation",
        "model_judge",
        "api",
    }
    for record in records:
        assert record.payload["name"] == "helpfulness"
        assert record.payload["comment"] == "good answer"
        # the persistence privacy guard may redact person-like author values
        assert "author" in record.payload

    with pytest.raises(IngestError, match="SCORE_SOURCE_UNKNOWN"):
        await ingest_scores(
            [{"id": "sc-bad", "source": "oracle", "name": "x"}], ingest=service
        )


@pytest.mark.spec("CONN-LANGFUSE-AGENT-TRACE-INGEST-R002")
@pytest.mark.asyncio
async def test_dataset_items_and_runs_link(ingest):
    service, transport = ingest
    await ingest_dataset_items(
        [{"id": "di-1", "datasetId": "ds-1", "status": "ACTIVE", "input": "secret"}],
        ingest=service,
    )
    await ingest_dataset_run_items(
        [
            {
                "id": "ri-1",
                "datasetItemId": "di-1",
                "traceId": "tr-1",
                "datasetRunId": "run-1",
            }
        ],
        ingest=service,
    )
    assert _record_of_type(transport, "DatasetItem")
    assert _record_of_type(transport, "DatasetRunItem")
    assert "secret" not in repr([r.payload for r in _all_records(transport)])
    relations = [
        rel.relation_reference
        for req in transport.requests
        for rel in req.relationships
    ]
    assert any(r.endswith("/runOfItem") for r in relations)
    assert any(r.endswith("/belongsToTrace") for r in relations)

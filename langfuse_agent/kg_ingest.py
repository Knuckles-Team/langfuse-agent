"""Native medulla ingestion for Langfuse records (typed graph nodes).

CONCEPT:AU-KG.ingest.enterprise-source-extractor. The langfuse-agent connector natively
pushes its observability data into the ONE medulla knowledge graph as **typed OWL
nodes** (``:Trace``, ``:Observation``, ``:Generation``, ``:Session``, ``:Score``,
``:Dataset``, ``:Prompt``, ``:Model``) plus links through ``scion_sdk.ingest`` --
the generated ``SourceIngest`` client, not a local ingestion helper. Node ids follow
``langfuse:<class>:<externalId>``; ``node_type`` on each entity
matches a class federated by ``langfuse_agent.ontology``.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from scion_sdk.adapters.document_sources import access_properties
from scion_sdk.config import setting

# SDK gap: scion_sdk has no equivalent of scion_sdk.protocols
# .source_connectors.base.ExternalAccess (a per-record ACL stamped onto every
# ingested node's payload). The SDK's manifest-level PermissionsSpec.read_roles
# (scion_sdk/manifest/model.py) is a *static, connector-wide*
# declaration, not a *per-record* runtime ACL the write path can stamp -- a
# materially different mechanism, not a drop-in replacement. Kept on
# scion_sdk pending an SDK-side per-record ACL primitive.
from scion_sdk.contracts import ExternalAccess
from scion_sdk.credentials.references import SecretReferenceError
from scion_sdk.credentials.resolution import resolve_secret_reference
from scion_sdk.credentials.resolver import CredentialUnavailableError
from scion_sdk.ingest import (
    ChangeSet,
    ContractSource,
    Entity,
    IngestError,
    KnowledgeIngest,
    Relationship,
    current_ingest,
)
from scion_sdk.privacy import PersistencePrivacyGuard

_UNSAFE_ID_FIELDS = frozenset(
    {
        "externaltoolid",
        "observationid",
        "sessionid",
        "sourcetraceid",
        "traceid",
        "userid",
    }
)
_OBSERVABILITY_PERSISTENCE_POLICY: dict[str, tuple[str, frozenset[str]]] = {
    "trace": ("Trace", frozenset({"name", "timestamp", "latency", "totalcost"})),
    "session": ("Session", frozenset({"timestamp"})),
    "observation": (
        "Observation",
        frozenset({"observationtype", "starttime", "endtime", "level"}),
    ),
    "generation": (
        "Generation",
        frozenset(
            {
                "observationtype",
                "starttime",
                "endtime",
                "level",
                "totaltokens",
                "totalcost",
            }
        ),
    ),
    "model": ("Model", frozenset()),
    "score": (
        "Score",
        frozenset(
            {
                "scorevalue",
                "value",
                "rangemin",
                "rangemax",
                "graderkind",
                "author",
                "split",
                "datatype",
                "timestamp",
                "name",
                "sourcekind",
                "comment",
            }
        ),
    ),
    "datasetitem": ("DatasetItem", frozenset({"status", "timestamp"})),
    "datasetrunitem": ("DatasetRunItem", frozenset({"timestamp"})),
}
_NUMERIC_FIELDS = frozenset(
    {
        "latency",
        "rangemax",
        "rangemin",
        "scorevalue",
        "totalcost",
        "totaltokens",
        "value",
    }
)
_LABEL_FIELDS = frozenset({"author", "split"})
_MAX_COMMENT_CHARS = 500
#: Score fields whose free-form value is bounded here and sanitized by the guard.
_SCORE_NAME_FIELD = "name"
_SCORE_COMMENT_FIELD = "comment"
_LABEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_TIMESTAMP_FIELDS = frozenset({"endtime", "starttime", "timestamp"})
_ENUM_FIELDS = {
    "datatype": frozenset({"BOOLEAN", "CATEGORICAL", "NUMERIC"}),
    "graderkind": frozenset(
        {"annotation", "api", "human", "model_judge", "trace_metric"}
    ),
    "sourcekind": frozenset({"annotation", "api", "model_judge"}),
    "status": frozenset({"ACTIVE", "ARCHIVED"}),
    "level": frozenset({"DEBUG", "DEFAULT", "ERROR", "WARNING"}),
    "observationtype": frozenset({"EVENT", "GENERATION", "SPAN"}),
}
_ISO_TIMESTAMP_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})$"
)
_GOVERNED_TRACE_NAME_RE = re.compile(r"^graph_run:pref_run_[a-f0-9]{64}$")
_METADATA_ACCESS = ExternalAccess(
    is_public=False,
    read_roles=["kg:read", "kg:write", "kg:admin"],
)


def _field_name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").casefold())


def _safe_name_value(value: Any) -> str | None:
    rendered = str(value or "")
    return rendered if _GOVERNED_TRACE_NAME_RE.fullmatch(rendered) else None


def _safe_numeric_value(field: str, value: Any) -> Any | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        finite = math.isfinite(float(value))
    except (OverflowError, ValueError):
        return None
    if not finite:
        return None
    return str(value) if field in {"scorevalue", "value"} else value


def _safe_timestamp_value(value: Any) -> str | None:
    if isinstance(value, datetime):
        value = value.isoformat()
    elif isinstance(value, date):
        return None
    rendered = str(value or "")
    return rendered if _ISO_TIMESTAMP_RE.fullmatch(rendered) else None


def _safe_enum_value(field: str, value: Any) -> str | None:
    allowed = _ENUM_FIELDS.get(field)
    if allowed is None:
        return None
    rendered = str(value or "").upper()
    for member in allowed:
        if member.upper() == rendered:
            return member
    return None


def _safe_label_value(value: Any) -> str | None:
    rendered = str(value or "")
    return rendered if _LABEL_RE.fullmatch(rendered) else None


def _safe_observability_value(field: str, value: Any) -> Any | None:
    """Validate one metadata-only value before durable graph persistence."""

    if field == "name":
        return _safe_name_value(value)
    if field in _NUMERIC_FIELDS:
        return _safe_numeric_value(field, value)
    if field in _TIMESTAMP_FIELDS:
        return _safe_timestamp_value(value)
    if field in _LABEL_FIELDS:
        return _safe_label_value(value)
    return _safe_enum_value(field, value)


def _persistence_key() -> bytes:
    """Resolve the dedicated identity-HMAC key without credential fallback."""
    materialized = str(
        setting("LANGFUSE_PERSISTENCE_HMAC_MATERIALIZED", "") or ""
    ).strip().casefold() in {"1", "true", "yes", "on"}
    try:
        value = (
            str(setting("LANGFUSE_PERSISTENCE_HMAC_KEY", "") or "")
            if materialized
            else resolve_secret_reference(
                setting("LANGFUSE_PERSISTENCE_HMAC_KEY_REF", None)
            )
        )
    except (SecretReferenceError, CredentialUnavailableError, TypeError):
        value = ""
    encoded = value.encode("utf-8")
    if (
        len(encoded) < 32
        or len(encoded) > 16_384
        or any(ord(character) < 32 for character in value)
    ):
        raise IngestError("Langfuse persistence identity key is required") from None
    return encoded


def _opaque_id(kind: str, raw_id: str, key: bytes) -> str:
    parts = raw_id.split(":")
    namespace = parts[1] if len(parts) >= 3 and parts[0] == "langfuse" else kind
    normalized = re.sub(r"[^a-z0-9]+", "-", namespace.casefold()).strip("-")
    normalized = normalized or "entity"
    digest = hmac.new(
        key,
        raw_id.encode(),
        hashlib.sha256,
    ).hexdigest()
    return f"langfuse:{normalized}:{digest[:32]}"


def _entity_payload_fields(
    entity: dict[str, Any], allowed_fields: frozenset[str]
) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    is_score = str(entity.get("node_type") or "").casefold() == "score"
    for key_name, value in entity.items():
        field = _field_name(key_name)
        if field not in allowed_fields:
            continue
        if is_score and field == _SCORE_NAME_FIELD:
            safe_value = _safe_label_value(value)
        elif is_score and field == _SCORE_COMMENT_FIELD:
            rendered = str(value or "").strip()
            safe_value = rendered[:_MAX_COMMENT_CHARS] or None
        else:
            safe_value = _safe_observability_value(field, value)
        if safe_value is not None:
            payload[key_name] = safe_value
    return payload


def _entity_payload_passthrough(entity: dict[str, Any], raw_id: str) -> dict[str, Any]:
    payload = {
        key_name: value
        for key_name, value in entity.items()
        if key_name != "id" and _field_name(key_name) not in _UNSAFE_ID_FIELDS
    }
    raw_suffix = raw_id.rsplit(":", 1)[-1]
    if str(payload.get("name") or "") == raw_suffix:
        payload.pop("name", None)
    return payload


def _prepared_entity(
    entity: dict[str, Any], key: bytes, guard: PersistencePrivacyGuard
) -> tuple[str, dict[str, Any]] | None:
    """Return ``(raw_id, sanitized clean entity)``, or ``None`` to skip this entity."""

    raw_id = str(entity.get("id") or "")
    entity_type = str(entity.get("node_type") or "Entity")
    if not raw_id or entity_type.casefold() in {"person", "user"}:
        return None
    policy = _OBSERVABILITY_PERSISTENCE_POLICY.get(entity_type.casefold())
    if policy is not None:
        entity_type, allowed_fields = policy
        payload = _entity_payload_fields(entity, allowed_fields)
    else:
        payload = _entity_payload_passthrough(entity, raw_id)
    safe_id = _opaque_id(entity_type, raw_id, key)
    clean, _ = guard.sanitize(payload)
    if not isinstance(clean, dict):
        return None
    clean["id"] = safe_id
    clean["node_type"] = entity_type
    # The projection contains only the bounded metadata allowlist above.
    # Give authenticated graph readers an explicit, tenant-scoped ACL;
    # absence would quarantine the row and make the safe projection
    # unreadable even to the Arbora parent that governed the write.
    clean.update(access_properties(_METADATA_ACCESS))
    return raw_id, clean


def _prepared_entities(
    entities: list[dict[str, Any]], key: bytes, guard: PersistencePrivacyGuard
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    prepared: list[dict[str, Any]] = []
    id_map: dict[str, str] = {}
    for entity in entities:
        result = _prepared_entity(entity, key, guard)
        if result is None:
            continue
        raw_id, clean = result
        prepared.append(clean)
        id_map[raw_id] = clean["id"]
    return prepared, id_map


def _relationship_touches_person(raw_source: str, raw_target: str) -> bool:
    return any(
        marker in value.casefold()
        for value in (raw_source, raw_target)
        for marker in (":person:", ":user:")
    )


def _resolved_relationship_endpoint(
    raw_id: str, id_map: dict[str, str], key: bytes
) -> str | None:
    return id_map.get(raw_id) or (_opaque_id("Entity", raw_id, key) if raw_id else None)


def _prepared_relationship(
    relationship: dict[str, Any],
    id_map: dict[str, str],
    key: bytes,
    guard: PersistencePrivacyGuard,
) -> dict[str, Any] | None:
    raw_source = str(relationship.get("source") or "")
    raw_target = str(relationship.get("target") or "")
    if _relationship_touches_person(raw_source, raw_target):
        return None
    source = _resolved_relationship_endpoint(raw_source, id_map, key)
    target = _resolved_relationship_endpoint(raw_target, id_map, key)
    if not source or not target:
        return None
    relation_type, _ = guard.sanitize_text(str(relationship.get("relationship")))
    return {"source": source, "target": target, "relationship": relation_type}


def _prepared_relationships(
    relationships: list[dict[str, Any]] | None,
    id_map: dict[str, str],
    key: bytes,
    guard: PersistencePrivacyGuard,
) -> list[dict[str, Any]]:
    safe_relationships: list[dict[str, Any]] = []
    for relationship in relationships or []:
        prepared = _prepared_relationship(relationship, id_map, key, guard)
        if prepared is not None:
            safe_relationships.append(prepared)
    return safe_relationships


def _prepare_for_persistence(
    entities: list[dict[str, Any]],
    relationships: list[dict[str, Any]] | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Minimize metadata and replace every external identity with an HMAC.

    Automatic observability nodes use a strict structural/time/numeric
    allowlist. Free-form labels, tags, locations, model names, release fields,
    environments, and categorical score text are not persisted.
    """
    key = _persistence_key()
    guard = PersistencePrivacyGuard()
    prepared, id_map = _prepared_entities(entities, key, guard)
    safe_relationships = _prepared_relationships(relationships, id_map, key, guard)
    return prepared, safe_relationships


#: The local declaration the engine must have accepted: the connector's mappings.
_DECLARATION = Path(__file__).parent / "ontology" / "mappings" / "source.yaml"

#: The contract every binding of this connector runs under; its digest is the
#: SHA-256 of the shipped mapping declaration, so a changed declaration is
#: refused (``contract_not_accepted``) until the engine accepts the new one.
CONTRACT = ContractSource(digest=hashlib.sha256(_DECLARATION.read_bytes()).hexdigest())

_BINDING = CONTRACT.bind("langfuse-mcp", "langfuse")

_RESERVED_ENTITY_KEYS = frozenset({"id", "node_type"})
_RESERVED_RELATIONSHIP_KEYS = frozenset({"source", "target", "relationship"})


def _to_entity(record: dict[str, Any]) -> Entity:
    properties = {
        key: value for key, value in record.items() if key not in _RESERVED_ENTITY_KEYS
    }
    return Entity(
        id=record.get("id"), node_type=record.get("node_type"), properties=properties
    )


def _to_relationship(record: dict[str, Any]) -> Relationship:
    properties = {
        key: value
        for key, value in record.items()
        if key not in _RESERVED_RELATIONSHIP_KEYS
    }
    return Relationship(
        source=record["source"],
        target=record["target"],
        relationship=record["relationship"],
        properties=properties or None,
    )


async def ingest_entities(
    entities: list[dict[str, Any]],
    relationships: list[dict[str, Any]] | None = None,
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Sanitize and write canonical nodes and relationships via the SDK ingest facade."""
    prepared, safe_relationships = _prepare_for_persistence(entities, relationships)
    if not prepared:
        raise IngestError("ingest_entities needs at least one entity")
    # The SDK's own request builder only requires a node_type be present -- it does
    # not reject a lingering retired "type" alias the way scion_sdk' native
    # ingest did. Keep that fail-closed canonical-key contract here explicitly.
    for entity in prepared:
        if "type" in entity or not entity.get("node_type"):
            raise IngestError("ingest_entities nodes require canonical node_type")
    change_set = ChangeSet(
        entities=tuple(_to_entity(entity) for entity in prepared),
        relationships=tuple(
            _to_relationship(relationship) for relationship in safe_relationships
        ),
    )
    service = ingest or current_ingest()
    receipt = await service.submit(_BINDING, change_set)
    return {"nodes": receipt.affected_count, "edges": receipt.relationship_count}


async def ingest_documents(
    docs: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Write text records as ``:Document`` nodes (semantic-search fodder).

    Each doc: ``{"id":..., "text":..., "title"?:..., "source_uri"?:..., ...props}``.
    Documents pass through the same privacy guard before ingestion.
    """
    prepared: list[dict[str, Any]] = []
    for doc in docs or []:
        did = doc.get("id")
        text = doc.get("text") or doc.get("content")
        if not did or not text:
            continue
        node = {k: v for k, v in doc.items() if k != "content" and v is not None}
        node["id"] = did
        node["node_type"] = "Document"
        node["text"] = text
        prepared.append(node)
    return await ingest_entities(prepared, ingest=ingest)


# --------------------------------------------------------------------------- #
# Record -> entity mappers (thin; the txn dance lives above / in the primitive)
# --------------------------------------------------------------------------- #


def _records(resp: Any) -> list[dict[str, Any]]:
    """Normalise a Langfuse API response into a list of plain record dicts."""
    if resp is None:
        return []
    data = resp
    if isinstance(resp, dict):
        # list endpoints wrap rows under "data"; single-object endpoints are the record
        data = resp.get("data", resp) if "data" in resp else resp
    if isinstance(data, dict):
        data = [data]
    out: list[dict[str, Any]] = []
    for r in data or []:
        if r is None:
            continue
        out.append(r.model_dump() if hasattr(r, "model_dump") else r)
    return out


async def ingest_traces(
    traces: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Map traces to opaque, metadata-minimized ``:Trace``/``:Session`` nodes."""
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    for tr in traces or []:
        tid = tr.get("id")
        if not tid:
            continue
        node_id = f"langfuse:trace:{tid}"
        entities.append(
            {
                "id": node_id,
                "node_type": "Trace",
                "name": tr.get("name"),
                "timestamp": tr.get("timestamp"),
                "latency": tr.get("latency"),
                "totalCost": tr.get("totalCost"),
                "externalToolId": str(tid),
            }
        )
        sid = tr.get("sessionId")
        if sid:
            entities.append(
                {
                    "id": f"langfuse:session:{sid}",
                    "node_type": "Session",
                }
            )
            relationships.append(
                {
                    "source": node_id,
                    "target": f"langfuse:session:{sid}",
                    "relationship": "inSession",
                }
            )
    return await ingest_entities(entities, relationships, ingest=ingest)


def _usage_total(obs: dict[str, Any]) -> Any:
    usage = obs.get("usage") or {}
    if isinstance(usage, dict):
        return usage.get("total") or usage.get("totalTokens")
    return None


def _observation_node(
    obs: dict[str, Any], node_id: str, is_generation: bool
) -> dict[str, Any]:
    node = {
        "id": node_id,
        "node_type": "Generation" if is_generation else "Observation",
        "observationType": obs.get("type"),
        "startTime": obs.get("startTime"),
        "endTime": obs.get("endTime"),
        "level": obs.get("level"),
        "externalToolId": str(obs.get("id")),
    }
    if is_generation:
        node["totalTokens"] = _usage_total(obs)
        node["totalCost"] = obs.get("calculatedTotalCost") or obs.get("totalCost")
    return node


def _observation_relationships(
    obs: dict[str, Any], node_id: str, is_generation: bool
) -> list[dict[str, Any]]:
    relationships: list[dict[str, Any]] = []
    trace_id = obs.get("traceId")
    if trace_id:
        relationships.append(
            {
                "source": node_id,
                "target": f"langfuse:trace:{trace_id}",
                "relationship": "belongsToTrace",
            }
        )
    parent = obs.get("parentObservationId")
    if parent:
        relationships.append(
            {
                "source": node_id,
                "target": f"langfuse:observation:{parent}",
                "relationship": "parentObservation",
            }
        )
    model = obs.get("model")
    if is_generation and model:
        relationships.append(
            {
                "source": node_id,
                "target": f"langfuse:model:{model}",
                "relationship": "usedModel",
            }
        )
    return relationships


def _observation_model_entity(
    obs: dict[str, Any], is_generation: bool
) -> dict[str, Any] | None:
    model = obs.get("model")
    if is_generation and model:
        return {"id": f"langfuse:model:{model}", "node_type": "Model"}
    return None


async def ingest_observations(
    observations: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Map observation records → ``:Observation`` / ``:Generation`` nodes (+ links).

    ``type=GENERATION`` records become ``:Generation`` (with model/token/cost fields);
    all others become ``:Observation``. Links each to its ``:Trace`` (belongsToTrace),
    parent observation (parentObservation) and, for generations, its ``:Model``.
    """
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    for obs in observations or []:
        oid = obs.get("id")
        if not oid:
            continue
        node_id = f"langfuse:observation:{oid}"
        is_generation = (obs.get("type") or "").upper() == "GENERATION"
        entities.append(_observation_node(obs, node_id, is_generation))
        relationships.extend(_observation_relationships(obs, node_id, is_generation))
        model_entity = _observation_model_entity(obs, is_generation)
        if model_entity is not None:
            entities.append(model_entity)
    return await ingest_entities(entities, relationships, ingest=ingest)


async def ingest_sessions(
    sessions: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Map session records → ``:Session`` nodes."""
    entities: list[dict[str, Any]] = []
    for sess in sessions or []:
        sid = sess.get("id")
        if not sid:
            continue
        entities.append(
            {
                "id": f"langfuse:session:{sid}",
                "node_type": "Session",
                "timestamp": sess.get("createdAt"),
                "externalToolId": str(sid),
            }
        )
    return await ingest_entities(entities, ingest=ingest)


def _first(record: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if record.get(key) is not None:
            return record[key]
    return None


#: Langfuse names a model-judge score source ``EVAL``.
_SCORE_SOURCE_ALIASES = {"eval": "model_judge"}


def _score_source_kind(record: dict[str, Any]) -> str | None:
    """Return the closed-set source kind of a score, or refuse an unknown one."""
    raw = _first(record, "sourceKind", "source_kind", "source")
    if raw is None:
        return None
    rendered = str(raw).strip().casefold()
    rendered = _SCORE_SOURCE_ALIASES.get(rendered, rendered)
    if rendered not in _ENUM_FIELDS["sourcekind"]:
        raise IngestError(f"SCORE_SOURCE_UNKNOWN: unknown score source kind {raw!r}")
    return rendered


async def ingest_scores(
    scores: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Map score records → ``:Score`` nodes (+ ``scores`` / ``belongsToTrace`` links)."""
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    for sc in scores or []:
        sid = sc.get("id")
        if not sid:
            continue
        source_kind = _score_source_kind(sc)
        node_id = f"langfuse:score:{sid}"
        entities.append(
            {
                "id": node_id,
                "node_type": "Score",
                "name": sc.get("name"),
                "source_kind": source_kind,
                "comment": sc.get("comment"),
                "scoreValue": sc.get("value"),
                "value": sc.get("value"),
                "range_min": _first(sc, "rangeMin", "range_min"),
                "range_max": _first(sc, "rangeMax", "range_max"),
                "grader_kind": _first(sc, "graderKind", "grader_kind"),
                "author": _first(sc, "author", "authorUserId"),
                "split": sc.get("split"),
                "dataType": sc.get("dataType"),
                "timestamp": sc.get("timestamp"),
                "externalToolId": str(sid),
            }
        )
        tid = sc.get("traceId")
        if tid:
            relationships.append(
                {
                    "source": node_id,
                    "target": f"langfuse:trace:{tid}",
                    "relationship": "scores",
                }
            )
        oid = sc.get("observationId")
        if oid:
            relationships.append(
                {
                    "source": node_id,
                    "target": f"langfuse:observation:{oid}",
                    "relationship": "scores",
                }
            )
        rid = _first(sc, "datasetRunId", "runId")
        if rid:
            relationships.append(
                {
                    "source": node_id,
                    "target": f"langfuse:datasetrun:{rid}",
                    "relationship": "scoresRun",
                }
            )
    return await ingest_entities(entities, relationships, ingest=ingest)


async def ingest_dataset_items(
    items: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Map dataset items to ``:DatasetItem`` nodes linked to their ``:Dataset``.

    Item input and output payloads are free-form and are never persisted.
    """
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    for item in items or []:
        iid = item.get("id")
        if not iid:
            continue
        node_id = f"langfuse:datasetitem:{iid}"
        entities.append(
            {
                "id": node_id,
                "node_type": "DatasetItem",
                "status": item.get("status"),
                "timestamp": _first(item, "createdAt", "timestamp"),
                "externalToolId": str(iid),
            }
        )
        did = item.get("datasetId")
        if did:
            relationships.append(
                {
                    "source": node_id,
                    "target": f"langfuse:dataset:{did}",
                    "relationship": "inDataset",
                }
            )
    return await ingest_entities(entities, relationships, ingest=ingest)


async def ingest_dataset_run_items(
    run_items: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Map dataset-run items to ``:DatasetRunItem`` nodes.

    Each run item links its ``:DatasetItem`` (``runOfItem``) and its ``:Trace``
    (``belongsToTrace``), and its ``:DatasetRun`` (``inRun``) when known.
    """
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    for ri in run_items or []:
        rid = ri.get("id")
        if not rid:
            continue
        node_id = f"langfuse:datasetrunitem:{rid}"
        entities.append(
            {
                "id": node_id,
                "node_type": "DatasetRunItem",
                "timestamp": _first(ri, "createdAt", "timestamp"),
                "externalToolId": str(rid),
            }
        )
        for field, prefix, relation in (
            ("datasetItemId", "datasetitem", "runOfItem"),
            ("traceId", "trace", "belongsToTrace"),
            ("datasetRunId", "datasetrun", "inRun"),
        ):
            target = ri.get(field)
            if target:
                relationships.append(
                    {
                        "source": node_id,
                        "target": f"langfuse:{prefix}:{target}",
                        "relationship": relation,
                    }
                )
    return await ingest_entities(entities, relationships, ingest=ingest)


# Dispatch used by the observability tool to auto-ingest read results.
_INGEST_BY_ACTION = {
    "trace_list": ingest_traces,
    "trace_get": ingest_traces,
    "observations_get_many": ingest_observations,
    "sessions_list": ingest_sessions,
    "scores_get_many": ingest_scores,
    "dataset_items_list": ingest_dataset_items,
    "dataset_run_items_list": ingest_dataset_run_items,
}


async def auto_ingest(action: str, result: Any) -> None:
    """Opt-in standalone ingestion of a read result.

    When this provider is mounted by Arbora, the child flag is forced off and
    Arbora calls :func:`ingest_read_result` under the authenticated parent
    ``GraphSession``. This standalone gate remains useful for a directly served
    network provider whose request middleware has already minted graph authority.
    """
    if not setting("LANGFUSE_KG_AUTO_INGEST", False):
        return
    await ingest_read_result(action, result)


async def ingest_read_result(action: str, result: Any) -> None:
    """Ingest one supported API read under the caller's existing authority.

    This function never synthesizes identity and has no configuration bypass.
    The ingest boundary still requires a verified ambient ``GraphSession`` and
    surfaces every write failure to its caller.
    """

    fn = _INGEST_BY_ACTION.get(action)
    if fn is None:
        return
    records = _records(result)
    if not records:
        return
    await fn(records)

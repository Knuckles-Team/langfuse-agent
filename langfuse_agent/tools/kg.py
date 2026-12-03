"""Native knowledge-graph ingestion tools for langfuse-agent (Wire-First surface).

CONCEPT:AU-KG.ingest.enterprise-source-extractor. Exposes an explicit MCP tool that lists
Langfuse observability records via the real client and natively pushes them into the ONE
medulla knowledge graph as typed OWL nodes (:Trace / :Observation / :Generation /
:Session / :Score). Best-effort: returns ``{"ingested": None}`` when no engine is reachable.
"""

from collections.abc import Awaitable, Callable
from typing import Any

from fastmcp import FastMCP
from pydantic import Field
from scion_sdk.mcp.action_dispatch import parse_json_object

from langfuse_agent.auth import get_client
from langfuse_agent.kg_ingest import (
    _records,
    ingest_dataset_items,
    ingest_dataset_run_items,
    ingest_observations,
    ingest_scores,
    ingest_sessions,
    ingest_traces,
)

_IngestFn = Callable[..., Awaitable[dict[str, int]]]
_INGESTERS: dict[str, tuple[_IngestFn, str]] = {
    "traces": (ingest_traces, "trace_list"),
    "observations": (ingest_observations, "observations_get_many"),
    "sessions": (ingest_sessions, "sessions_list"),
    "scores": (ingest_scores, "scores_get_many"),
    "dataset_items": (ingest_dataset_items, "dataset_items_list"),
    "dataset_run_items": (ingest_dataset_run_items, "dataset_run_items_list"),
}


def register_langfuse_kg_tools(mcp: FastMCP):
    """Register native KG ingestion tools.

    CONCEPT:AU-KG.ingest.enterprise-source-extractor.
    """

    @mcp.tool(tags={"langfuse"})
    async def langfuse_ingest(
        kind: str = Field(
            default="traces",
            description="Record kind to ingest: traces, observations, sessions, scores, dataset_items, dataset_run_items (run items need dataset_id and run_name in params_json).",
        ),
        limit: int = Field(default=50, description="Max records to list and ingest."),
        params_json: str = Field(
            default="{}",
            description="JSON string of extra list filters passed to the client method.",
        ),
    ) -> Any:
        """Natively ingest Langfuse records into medulla as typed nodes.

        Lists records of ``kind`` via the langfuse client and pushes them (with their
        :Session/:Person/:Trace/:Model links) into the knowledge graph via the fast
        engine client. Best-effort: ``{"ingested": None}`` when no engine is reachable.
        CONCEPT:AU-KG.ingest.enterprise-source-extractor.
        """
        if kind not in _INGESTERS:
            raise ValueError(f"Unknown kind. Expected one of: {sorted(_INGESTERS)}.")
        ingest_fn, method_name = _INGESTERS[kind]
        kwargs = parse_json_object(params_json)
        kwargs.setdefault("limit", limit)
        client = get_client()

        method = getattr(client, method_name)
        resp = method(**kwargs)
        records = _records(resp)
        result = await ingest_fn(records)
        return {"kind": kind, "listed": len(records), "ingested": result}

    return None

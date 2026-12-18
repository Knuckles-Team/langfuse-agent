# Usage — API / CLI / MCP

`langfuse-agent` exposes the same capability three ways: as **MCP tools** an agent
calls, as a **Python API** (`LangfuseApi`) the operator import, and as a **CLI**. The complete
tool surface and ecosystem role are in [Overview](overview.md).

## As an MCP server

Once [deployed](deployment.md), the catalog contains 2 action-routed tools and 81
one-to-one API tools (83 in all). The default `intent` surface keeps those exact tools out of
the initial model context and discloses them on demand. Reads work with the platform
connection and a valid API key pair; each domain is toggled with its `*_TOOL`
setting.

| Group | Tools |
|---|---|
| Observability | `langfuse_trace_list`, `langfuse_trace_get`, `langfuse_observations_get_many`, `langfuse_scores_get_many`, `langfuse_sessions_list`, `langfuse_metrics_get` |
| Datasets | `langfuse_datasets_list`, `langfuse_datasets_get`, `langfuse_dataset_items_list`, `langfuse_dataset_run_items_list` |
| Prompts & Models | `langfuse_prompts_list`, `langfuse_prompts_get`, `langfuse_models_list`, `langfuse_models_get` |
| Management | `langfuse_projects_get`, `langfuse_organizations_get_organization_memberships`, `langfuse_comments_get`, `langfuse_health_health` |
| Annotation queues | `langfuse_annotation_queues_list_queues`, `langfuse_annotation_queues_get_queue` |
| OpenTelemetry | `langfuse_opentelemetry_export_traces` |

Example agent prompts that map onto these tools:

- *"List the most recent traces for this project"* → `langfuse_trace_list`
- *"Show the scores attached to trace `<id>`"* → `langfuse_scores_get_many`
- *"What datasets are configured?"* → `langfuse_datasets_list`

## As a Python API

`LangfuseApi` is a Requests-based facade composed from the per-domain clients.
The constructor receives a materialized project key pair only inside the trusted
runtime boundary. Application configuration keeps the corresponding references
in `AgentConfig`.

```python
from langfuse_agent.auth import get_client

# Inside the provider child, after Arbora has privately materialized its refs.
api = get_client()

# Reads
health = api.health_health()  # service health
traces = api.trace_list()  # recent traces
datasets = api.datasets_list()  # configured datasets
sessions = api.sessions_list()  # session records
scores = api.scores_get_many()  # evaluation scores
```

Do not place key values in Python source. Arbora resolves
`LANGFUSE_PUBLIC_KEY_REF` and `LANGFUSE_SECRET_KEY_REF` in its parent process,
then starts the provider child with only the materialized values it needs.

## As a CLI

The package installs two console scripts:

```bash
# MCP server
langfuse-mcp --transport streamable-http --host 127.0.0.1 --port 8004

# A2A agent server (Pydantic-AI graph agent + web UI)
langfuse-agent --provider openai --model-id gpt-4o
```

Both receive runtime configuration from their process supervisor. The native
Arbora path uses secret references and remains inactive when either credential
reference is absent. The full configuration surface is documented in
[`.env.example`](https://github.com/Knuckles-Team/langfuse-agent/blob/main/.env.example)
and on the [Deployment](deployment.md#canonical-configuration) page.

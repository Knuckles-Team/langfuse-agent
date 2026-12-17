# Langfuse

[Pages](https://knuckles-team.github.io/langfuse-agent/) | [Canopy](https://knuckles-team.github.io/architecture/#repo=langfuse-agent) | [Organization](https://knuckles-team.github.io/)

[![PyPI](https://img.shields.io/pypi/v/langfuse-agent)](https://pypi.org/project/langfuse-agent/) [![License](https://img.shields.io/pypi/l/langfuse-agent)](LICENSE) [![CI](https://github.com/Knuckles-Team/langfuse-agent/actions/workflows/connector.yml/badge.svg)](https://github.com/Knuckles-Team/langfuse-agent/actions/workflows/connector.yml)

Inspect and manage what your AI applications record in Langfuse: traces, scores, datasets, prompts, review queues and metrics.

## What you can ask

- Show the most recent traces and tell me which ones took longest.
- What is the current production version of the 'support-reply' prompt, and which labels does it have?
- Create a dataset called 'regression-set' and add these three question and answer pairs to it.

## Use it through Arbora

```bash
arbora plugin install --harness <harness>
```

`<harness>` is one of `claude-code`, `opencode`, `codex`, `grok`. Then ask your harness to find the tools: `find(intent="Langfuse tools")`. Arbora serves this connector as the fleet server `langfuse-agent`.

If `find` does not list the tools, the connector is not enabled in your Arbora yet. Ask the operator of your Arbora to enable `langfuse-agent`, or start it yourself as below.

Without Arbora, install the package and start the server yourself:

```bash
pip install langfuse-agent
LANGFUSE_PUBLIC_KEY=pk-lf-your-public-key LANGFUSE_SECRET_KEY=sk-lf-your-secret-key langfuse-agent --transport stdio
```

## Example

Returns the most recent traces in your Langfuse project; nothing is changed.

```python
act(
    op="fleet.call",
    params={
        "server": "langfuse-agent",
        "tool": "langfuse_trace_list",
        "arguments": {},
    },
)
```

## Tools by purpose

83 tools; 43 only read and change nothing. The last column names every tool that changes or removes data.

| Purpose | What you can do | Tools that change or remove data |
|---|---|---|
| Traces and sessions | List and read traces, sessions and observations, delete traces, and send traces in OpenTelemetry format. | `langfuse_opentelemetry_export_traces`, `langfuse_trace_delete`, `langfuse_trace_delete_multiple` |
| Scores | Record quality scores on traces and read them, and manage the score definitions. | `langfuse_score_configs_create`, `langfuse_score_configs_update`, `langfuse_scores_create` |
| Metrics | Query aggregate figures such as counts, latency and cost over observations or scores. | none |
| Datasets | Create datasets and their items, record experiment runs against them and read the results. | `langfuse_dataset_items_create`, `langfuse_dataset_items_delete`, `langfuse_dataset_run_items_create`, `langfuse_datasets_create`, `langfuse_datasets_delete_run` |
| Prompts | List and read prompts, publish new versions, move labels between versions and delete prompts. | `langfuse_prompt_version_update`, `langfuse_prompts_create`, `langfuse_prompts_delete` |
| Annotation queues | Set up review queues, add items to them, assign reviewers and update items. | `langfuse_annotation_queues_create_queue`, `langfuse_annotation_queues_create_queue_assignment`, `langfuse_annotation_queues_create_queue_item`, `langfuse_annotation_queues_delete_queue_assignment`, `langfuse_annotation_queues_delete_queue_item`, `langfuse_annotation_queues_update_queue_item` |
| Comments and media | Read and write comments on traces and other objects, and manage media records and upload links. | `langfuse_comments_create`, `langfuse_media_get_upload_url`, `langfuse_media_patch` |
| Models and LLM connections | Manage the model price definitions and the stored connections to LLM providers. | `langfuse_llm_connections_upsert`, `langfuse_models_create`, `langfuse_models_delete` |
| Projects and API keys | Read, create, update and delete projects and their API keys (organisation-scoped key needed for most). | `langfuse_projects_create`, `langfuse_projects_create_api_key`, `langfuse_projects_delete`, `langfuse_projects_delete_api_key`, `langfuse_projects_update` |
| Organisation and users | Manage organisation and project memberships, API keys and user accounts through the SCIM user directory. | `langfuse_organizations_delete_organization_membership`, `langfuse_organizations_delete_project_membership`, `langfuse_organizations_update_organization_membership`, `langfuse_organizations_update_project_membership`, `langfuse_scim_create_user`, `langfuse_scim_delete_user` |
| Blob storage export | Set up, check and remove the export of your data to blob storage. | `langfuse_blob_storage_integrations_delete_blob_storage_integration`, `langfuse_blob_storage_integrations_upsert_blob_storage_integration` |
| Health and privacy posture | Check that the Langfuse API and database respond, and see whether prompt and response content is being kept. | none |
| Knowledge graph | Load Langfuse records into the knowledge graph as typed nodes. | `langfuse_ingest` |

## Settings

| Setting | Required | What it does |
|---|---|---|
| `LANGFUSE_PUBLIC_KEY` | yes | The public key of your Langfuse project. |
| `LANGFUSE_SECRET_KEY` | yes | The secret key of your Langfuse project. |
| `LANGFUSE_HOST` | no | Address of your Langfuse server; defaults to Langfuse Cloud. |
| `LANGFUSE_BASE_URL` | no | Same as the host setting; wins when both are set. |
| `LANGFUSE_CAPTURE_CONTENT` | no | Set to true to keep prompt and response content; off by default. |
| `LANGFUSE_REQUEST_TIMEOUT_SECONDS` | no | How long to wait for Langfuse before giving up. |

Transport, port, TLS profile and telemetry settings that every connector shares come from the SDK (`SCION_*` and `MCP_*`; see the scion-sdk documentation). Secrets are never written to logs.

## Development

```bash
scripts/bootstrap.sh
uv run pytest
```

Architecture and the full environment-variable reference are in [`docs/`](docs/).

## License

MIT. See [LICENSE](LICENSE).

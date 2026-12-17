# CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT — The connector serves its packaged content

Part: conn.infra.langfuse-agent — langfuse-agent

Owner: langfuse-agent. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `langfuse-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Why a new spec

The specs of this repository were read; none owns this capability. This spec states it for this connector only.

## Scope and interfaces

In scope: the rows of [requirements.md](requirements.md). Out of scope: the SDK modules and the engine, which own the shared capabilities.

## User Scenarios & Testing

### User Story 1 - The connector serves its packaged content (Priority: P1)

The `langfuse-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

**Acceptance Scenarios**:

1. **Given** the connector is configured, **When** the behaviour of row `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R001` (default content) is exercised, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.

### Edge Cases

- If `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R001` is not met, its proving test fails: default content.

## Requirements

- **FR-001**: Default content. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R001`.
- **FR-002**: Evaluation engineer agent: turn traces into scored datasets that grade model output reliably. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R006`.
- **FR-003**: Langfuse operator agent. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R007`.
- **FR-004**: Platform administrator agent: administer Langfuse projects, keys, storage and access. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R008`.
- **FR-005**: Prompt engineer agent: version prompts and model definitions safely and promote them by label. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R009`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R001`.
- **SC-002**: The prompt `langfuse-agent-evaluation-engineer` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R006`.
- **SC-003**: The prompt `langfuse-agent-operator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R007`.
- **SC-004**: The prompt `langfuse-agent-platform-administrator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R008`.
- **SC-005**: The prompt `langfuse-agent-prompt-engineer` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R009`.

## Assumptions

- The external system is reachable with operator-supplied credentials.
- The SDK and engine contracts the rows cite are at the floors declared in `pyproject.toml`.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R001` | [plan.md](plan.md) | T-001 | [test-spec.md](test-spec.md) |
| FR-002 | `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R006` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
| FR-003 | `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R007` | [plan.md](plan.md) | T-003 | [test-spec.md](test-spec.md) |
| FR-004 | `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R008` | [plan.md](plan.md) | T-004 | [test-spec.md](test-spec.md) |
| FR-005 | `CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R009` | [plan.md](plan.md) | T-005 | [test-spec.md](test-spec.md) |

## Cross-connector use cases

### CQ-1 Which business services produce traces?

Joins Trace from langfuse-agent with CmdbBusinessService from servicenow-api and FactSheet from leanix-agent.

- Join keys: the shared service key `service:{name}` of the service-slo-link contract; the business service name is the anchor and the trace metadata service is the reference.
- OWL: `langfuse:observesService` is a sub-property of `core:observesService` with domain `Trace` and range `core:LinkKey`; the engine derives the join over `hasLinkKey`.
- SHACL: each Trace has at most one observesService; the key matches `service:[a-z0-9-]+`.
- UQL: match (s:CmdbBusinessService)-[:hasLinkKey]->(k:LinkKey)<-[:observesService]-(t:Trace) return s.name, count(t)

### CQ-2 Which traced services have no uptime monitor?

Joins Trace from langfuse-agent with UptimeMonitor from uptime-kuma-agent and Deployment from container-manager-mcp.

- Join keys: the shared service key `service:{name}`; the deployment service name is the anchor.
- OWL: `core:observesService` is derived over the key for both observing classes; a service with no UptimeMonitor reference is the open case.
- SHACL: a key node has a contract and a key property, both strings, and at least one anchor.
- UQL: match (p:Deployment)-[:hasLinkKey]->(k:LinkKey)<-[:observesService]-(t:Trace) where not exists ((m:UptimeMonitor)-[:observesService]->(k)) return p.name

### CQ-3 Which services have traces and a dashboard?

Joins Trace from langfuse-agent with Dashboard from grafana-mcp and FactSheet from leanix-agent.

- Join keys: the shared service key `service:{name}`; the fact sheet name is the anchor.
- OWL: `core:observesService` links each observing record to the same key node as the fact sheet.
- SHACL: a trace whose metadata has no service emits no key edge.
- UQL: match (f:FactSheet)-[:hasLinkKey]->(k:LinkKey)<-[:observesService]-(t:Trace), (k)<-[:observesService]-(d:Dashboard) return f.name, count(t), d.title

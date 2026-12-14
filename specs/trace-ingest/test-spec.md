# CONN-LANGFUSE-AGENT-TRACE-INGEST — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Expected observation |
|---|---|---|
| T-R001 | CONN-LANGFUSE-AGENT-TRACE-INGEST-R001 | `tests/test_kg_ingest.py::test_score_metadata_is_kept` maps one score per source kind and one unknown kind. |
| T-R002 | CONN-LANGFUSE-AGENT-TRACE-INGEST-R002 | `tests/test_kg_ingest.py::test_dataset_items_and_runs_link` asserts both node kinds and both links. |
| T-R003 | CONN-LANGFUSE-AGENT-TRACE-INGEST-R003 | `tests/test_trace_ingest_served.py::test_scores_and_datasets_reach_the_engine` passes. |
| T-R004 | CONN-LANGFUSE-AGENT-TRACE-INGEST-R004 | `tests/test_api_parity_gate.py` asserts no action-dispatch tool and no lost tool. |
| T-001 | `CONN-LANGFUSE-AGENT-TRACE-INGEST-R005` | `tests/test_fleet_name.py::test_connector_name_is_the_fleet_name` | Every connector name in the package is `langfuse-mcp`. |

## Rows awaiting bound tests
- `CONN-LANGFUSE-AGENT-TRACE-INGEST-R006`: planned proof `tests/test_kg_ingest.py::test_score_properties_for_evaluation_corpora`. Expected: One score per grader kind maps to a :Score node with every property and a scoresRun link to its run.. Refusal: A score with a grader kind outside the five values is refused and no node is submitted..

## Row test entries

- `CONN-LANGFUSE-AGENT-TRACE-INGEST-R007`: `tests/test_service_link_edge.py::test_the_emitted_key_is_the_contracts_own_key` — serves recorded records through the real sync runner and asserts the key node and the edge match the contract key for each spelling; `test_an_unusable_key_refuses_one_edge_and_not_the_run` asserts one per-edge refusal with a completed run.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-LANGFUSE-AGENT-TRACE-INGEST-R007` | `CONN-LANGFUSE-AGENT-TRACE-INGEST-R007` (a value that is no key refuses one edge) | n/a: the key is a pure function of the record value and the contract, so it needs no other service | n/a: each record is read and mapped on its own | `CONN-LANGFUSE-AGENT-TRACE-INGEST-R007` (a refused edge leaves the record and its other edges in the batch) | n/a: the key node id is a pure function of the contract and the key, so a replay lands the same node | n/a: the sync budget of the SDK bounds the run | n/a: the row reads records with the existing credential | n/a: the edge is added in the same release as the SDK 0.17 move |

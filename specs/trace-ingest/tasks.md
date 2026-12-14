# CONN-LANGFUSE-AGENT-TRACE-INGEST — Implementation tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

Each task line reads `- [ ] T001 [P] [US1] <ID>-R012.4 description`. Order is producer first.

- [ ] T001 [US1] CONN-LANGFUSE-AGENT-TRACE-INGEST-R001 Score metadata is kept.
- [ ] T002 [US1] CONN-LANGFUSE-AGENT-TRACE-INGEST-R002 Datasets and dataset runs are ingested.
- [ ] T003 [US1] CONN-LANGFUSE-AGENT-TRACE-INGEST-R003 Hot-path proof.
- [ ] T004 [US1] CONN-LANGFUSE-AGENT-TRACE-INGEST-R004 Action-dispatch tools split.
- [x] T005 [US1] CONN-LANGFUSE-AGENT-TRACE-INGEST-R005 Fleet name.
- [x] T006 [US1] CONN-LANGFUSE-AGENT-TRACE-INGEST-R006 Score properties for evaluation corpora.
- [x] T007 [US1] CONN-LANGFUSE-AGENT-TRACE-INGEST-R007 Emit the service-slo-link reference edge for traces: declare it, declare the property, and bind the tests.

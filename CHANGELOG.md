# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- The trace source links each trace to the service named in its metadata through the `service-slo-link` contract (reference edge `observesService`) (CONN-LANGFUSE-AGENT-TRACE-INGEST-R007).

### Changed
- Moved to scion-sdk 0.17.

## [2.3.11] - 2026-12-03

### Changed
- Keep score name, source kind, comment and author; refuse unknown source kinds with SCORE_SOURCE_UNKNOWN. Ingest dataset items and dataset run items with their links.

## [2.3.10] - 2026-12-03

### Changed
- Require scion-sdk 0.14.1. The server starts under the SDK's served-security profile and its owner-approval check.

## [2.3.9] - 2026-11-12

### Changed
- The hand-written `action`-routed tools `langfuse_observability`, `langfuse_datasets`, `langfuse_management` and `langfuse_prompts_models` are removed. Every Langfuse operation is served as one typed tool per `LangfuseApi` method (`langfuse_trace_list`, `langfuse_scores_get_many`, `langfuse_prompts_get`, ...); the privacy posture read is its own tool, `langfuse_runtime_posture`, and `langfuse_ingest` stays. The opt-in `LANGFUSE_KG_AUTO_INGEST` ingest after a read tool no longer runs inside the read tools; call `langfuse_ingest`, or let the platform ingest read results.
- Declare tool-use contracts, prompt and skill links, data locations and business roles; ship an operator and three business-role agent prompts in place of the placeholder specialist prompt; root every ontology class in a core class.
- Require `scion-sdk>=0.9.0,<0.10.0`.

## [2.3.8] - 2026-10-30

### Changed
- Require `scion-sdk>=0.6.4,<0.7.0`; `uv.lock` relocked.

## [2.3.7] - 2026-10-30

### Changed
- Require scion-sdk>=0.6.3.

## [2.3.6] - 2026-10-27

### Added
- Add the packaged development skill and canonical Pages spec dashboard wiring.

## [2.3.5] - 2026-10-24

### Changed
- Central connector migration: requires `agent-connector-sdk>=0.5.4`; server bootstrap, version, containers, ontology artifacts, security scaffold and pre-commit config are provided centrally.

## [2.3.4] - 2026-10-23

### Changed
- Requires `agent-connector-sdk>=0.4.1`; data sources are declared in code (`connector_sources`).

## [2.3.3] - 2026-10-22

### Changed
- The connector declares its fleet identity and serves its packaged skills, prompts and ontology by default (`agent-connector-sdk` 0.3.18).

## [2.3.2] - 2026-10-22

### Changed
- Release version bump.

## [2.3.1] - 2026-10-18

### Changed
- `agent-connector-sdk` 0.3.6: the action-routed `langfuse_*` tools resolve to their per-operation tools; no action-dispatch tool is served.

## [2.3.0] - 2026-10-18

### Changed
- One typed, annotated MCP tool per API operation on `agent-connector-sdk` 0.3.0; the condensed action tools leave the surface.

## [2.2.0] - 2026-10-17

### Changed
- SDK-only release: depends on `agent-connector-sdk[mcp]>=0.2.1`; no agent-utilities dependency.

## [1.0.3] - 2026-07-17

### Fixed
- Enforce a closed, metadata-only projection for governed GraphOS trace
  certification so connector results and automatic ingestion cannot expose
  trace input, output, or free-form metadata.

## [1.0.2] - 2026-07-15

### Added
- Governed connector metadata, ontology/SHACL assets, mappings, migrations,
  schema fingerprints, and privacy-safe certification fixtures.
- One complete `langfuse-agent-operations` skill; specialized prompt,
  dataset, and trace procedures remain explicit workflows without duplicating
  activation guidance.

### Changed
- Require the current Agent Utilities 1.27 runtime and its full Epistemic Graph
  authority for MCP and agent deployments.
- Consume endpoint, credential-reference, proxy, and TLS inputs only through
  runtime configuration; distributable assets contain no environment profile.

### Fixed
- Harden MCP ingestion, API verification, configuration sanitization, and
  privacy boundaries so runtime paths, credentials, and local identity are not
  materialized into connector records or documentation.

## [0.1.7] - 2026-04-29

### Added
- Initial release

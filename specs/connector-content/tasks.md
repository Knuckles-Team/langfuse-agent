# CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT — Implementation tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

Each task line reads `- [ ] T001 [P] [US1] <ID>-R012.4 description`. Order is producer first.

- [x] T001 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R001 Default content.
- [x] T002 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R002 Run on the scion-sdk the connector declares: bind the installed-version test.
- [ ] T003 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.1 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `EvaluationRules` group's 5 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_evaluationrules_is_served` (planned).
- [ ] T004 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.2 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `Evaluators` group's 6 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_evaluators_is_served` (planned).
- [ ] T005 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.3 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `Experiments` group's 2 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_experiments_is_served` (planned).
- [ ] T006 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.4 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `Feedback` group's 1 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_feedback_is_served` (planned).
- [ ] T007 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.5 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `LlmConnections` group's 2 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_llmconnections_is_served` (planned).
- [ ] T008 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.6 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `Models` group's 1 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_models_is_served` (planned).
- [ ] T009 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.7 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `OrganizationModels` group's 1 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_organizationmodels_is_served` (planned).
- [ ] T010 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.8 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `Organizations` group's 9 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_organizations_is_served` (planned).
- [ ] T011 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.9 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `Scim` group's 8 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_scim_is_served` (planned).
- [ ] T012 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.10 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `Scores` group's 1 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_scores_is_served` (planned).
- [ ] T013 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.11 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `Skills` group's 7 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_skills_is_served` (planned).
- [ ] T014 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.12 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `UnstableBillableUnits` group's 1 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_unstablebillableunits_is_served` (planned).
- [ ] T015 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.13 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `UnstableDashboardWidgets` group's 5 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_unstabledashboardwidgets_is_served` (planned).
- [ ] T016 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.14 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `UnstableDashboards` group's 8 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_unstabledashboards_is_served` (planned).
- [ ] T017 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.15 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the `UnstableTopics` group's 8 operations are served; bound test `tests/test_surface_contracts.py::test_tag_group_unstabletopics_is_served` (planned).
- [ ] T018 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R003.16 Regenerate the client and the served surface from the pinned Langfuse openapi.yml so the 4 method-mismatched bindings match the spec's methods; bound test `tests/test_surface_contracts.py::test_method_mismatches_are_reconciled` (planned).
- [ ] T019 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R004 Serve the surface through the package aggregator: keep the declaration module as the re-export, keep the served surface byte-identical and bind the differential test.
- [ ] T020 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R005 Cover every declared requirement in the wheel license catalog and bind the SBOM test.
- [ ] T021 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R006 Evaluation engineer agent: turn traces into scored datasets that grade model output reliably.
- [ ] T022 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R007 Langfuse operator agent.
- [ ] T023 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R008 Platform administrator agent: administer Langfuse projects, keys, storage and access.
- [ ] T024 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R009 Prompt engineer agent: version prompts and model definitions safely and promote them by label.
- [ ] T025 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R010 The connector declares what it provides to the core.
- [ ] T026 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R011 Every hand-written tool states its effect: read, write or destructive.
- [x] T027 [US1] CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R012 The documentation states the served tool surface.

"""What Langfuse provides to the core (SCION-CONNECTOR-CONTROL-R075.9).

Declared in typed code; the served ``connector://resources`` is derived from it.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import (
    CapabilityClaim,
    ConnectorDeclaration,
    DashboardCard,
)
from scion_sdk.manifest.connector_profile import (
    ConnectorProfile,
    ProfileExample,
    ProfilePurpose,
    ProfileSetting,
)

PROFILE = ConnectorProfile(
    sentence=(
        "Inspect and manage what your AI applications record in Langfuse: traces, "
        "scores, datasets, prompts, review queues and metrics."
    ),
    asks=(
        "Show the most recent traces and tell me which ones took longest.",
        "What is the current production version of the 'support-reply' prompt, and which labels does it have?",
        "Create a dataset called 'regression-set' and add these three question and answer pairs to it.",
    ),
    example=ProfileExample(
        tool="langfuse_trace_list",
        arguments={},
        text="Returns the most recent traces in your Langfuse project; nothing is changed.",
    ),
    purposes=(
        ProfilePurpose(
            purpose="Traces and sessions",
            can_do="List and read traces, sessions and observations, delete traces, and send traces in OpenTelemetry format.",
            tools=(
                "langfuse_trace_*",
                "langfuse_sessions_*",
                "langfuse_observations_*",
                "langfuse_opentelemetry_*",
            ),
        ),
        ProfilePurpose(
            purpose="Scores",
            can_do="Record quality scores on traces and read them, and manage the score definitions.",
            tools=("langfuse_scores_*", "langfuse_score_configs_*"),
        ),
        ProfilePurpose(
            purpose="Metrics",
            can_do="Query aggregate figures such as counts, latency and cost over observations or scores.",
            tools=("langfuse_metrics_get",),
        ),
        ProfilePurpose(
            purpose="Datasets",
            can_do="Create datasets and their items, record experiment runs against them and read the results.",
            tools=(
                "langfuse_datasets_*",
                "langfuse_dataset_items_*",
                "langfuse_dataset_run_items_*",
            ),
        ),
        ProfilePurpose(
            purpose="Prompts",
            can_do="List and read prompts, publish new versions, move labels between versions and delete prompts.",
            tools=("langfuse_prompt*",),
        ),
        ProfilePurpose(
            purpose="Annotation queues",
            can_do="Set up review queues, add items to them, assign reviewers and update items.",
            tools=("langfuse_annotation_queues_*",),
        ),
        ProfilePurpose(
            purpose="Comments and media",
            can_do="Read and write comments on traces and other objects, and manage media records and upload links.",
            tools=("langfuse_comments_*", "langfuse_media_*"),
        ),
        ProfilePurpose(
            purpose="Models and LLM connections",
            can_do="Manage the model price definitions and the stored connections to LLM providers.",
            tools=("langfuse_models_*", "langfuse_llm_connections_*"),
        ),
        ProfilePurpose(
            purpose="Projects and API keys",
            can_do="Read, create, update and delete projects and their API keys (organisation-scoped key needed for most).",
            tools=("langfuse_projects_*",),
        ),
        ProfilePurpose(
            purpose="Organisation and users",
            can_do="Manage organisation and project memberships, API keys and user accounts through the SCIM user directory.",
            tools=("langfuse_organizations_*", "langfuse_scim_*"),
        ),
        ProfilePurpose(
            purpose="Blob storage export",
            can_do="Set up, check and remove the export of your data to blob storage.",
            tools=("langfuse_blob_storage_integrations_*",),
        ),
        ProfilePurpose(
            purpose="Health and privacy posture",
            can_do="Check that the Langfuse API and database respond, and see whether prompt and response content is being kept.",
            tools=("langfuse_health_health", "langfuse_runtime_posture"),
        ),
        ProfilePurpose(
            purpose="Knowledge graph",
            can_do="Load Langfuse records into the knowledge graph as typed nodes.",
            tools=("langfuse_ingest",),
        ),
    ),
    settings=(
        ProfileSetting(
            name="LANGFUSE_PUBLIC_KEY",
            required=True,
            meaning="The public key of your Langfuse project.",
            example="pk-lf-your-public-key",
        ),
        ProfileSetting(
            name="LANGFUSE_SECRET_KEY",
            required=True,
            meaning="The secret key of your Langfuse project.",
            example="sk-lf-your-secret-key",
        ),
        ProfileSetting(
            name="LANGFUSE_HOST",
            required=False,
            meaning="Address of your Langfuse server; defaults to Langfuse Cloud.",
            example="https://langfuse.example.com",
        ),
        ProfileSetting(
            name="LANGFUSE_BASE_URL",
            required=False,
            meaning="Same as the host setting; wins when both are set.",
        ),
        ProfileSetting(
            name="LANGFUSE_CAPTURE_CONTENT",
            required=False,
            meaning="Set to true to keep prompt and response content; off by default.",
        ),
        ProfileSetting(
            name="LANGFUSE_REQUEST_TIMEOUT_SECONDS",
            required=False,
            meaning="How long to wait for Langfuse before giving up.",
        ),
    ),
)

DECLARATION = ConnectorDeclaration(
    title="Langfuse",
    profile=PROFILE,
    capabilities=(
        CapabilityClaim(id="telemetry", tool="langfuse_metrics_get"),
        CapabilityClaim(id="traces", tool="langfuse_trace_get"),
    ),
    dashboard=DashboardCard(
        widget_type="langfuse",
        name="Langfuse",
        category="Observability",
        icon="line-chart",
        env_prefix="LANGFUSE",
    ),
)

"""What Langfuse provides to the core (SCION-CONNECTOR-CONTROL-R075.9).

Declared in typed code; the served ``connector://resources`` is derived from it.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import (
    CapabilityClaim,
    ConnectorDeclaration,
    DashboardCard,
)

DECLARATION = ConnectorDeclaration(
    title="Langfuse",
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

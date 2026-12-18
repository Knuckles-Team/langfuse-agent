"""Keep public deployment examples independent of private environments."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_IPV4 = re.compile(
    r"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|"
    r"172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b"
)
ENVIRONMENT_DNS = re.compile(r"(?i)\b(?:[A-Za-z0-9-]+\.)+(?:arpa|local)(?=[:/\s\"'])")
MACHINE_HOME = re.compile(
    r"(?i)(?:[A-Z]:[\\/]Users[\\/](?![<%$])[^\\/\s]+|"
    r"/(?:home|Users)/(?![<%$])[^/\s]+|"
    r"/mnt/[A-Z]/Users/(?![<%$])[^/\s]+)"
)


def test_public_deployment_examples_are_environment_neutral() -> None:
    for relative in ("README.md", "docs/deployment.md", "docs/installation.md"):
        content = (ROOT / relative).read_text(encoding="utf-8")
        assert PRIVATE_IPV4.search(content) is None, relative
        assert ENVIRONMENT_DNS.search(content) is None, relative
        assert MACHINE_HOME.search(content) is None, relative


def _served_tool_names() -> set[str]:
    import asyncio

    from scion_sdk.connector import build_server

    mcp = build_server("langfuse_agent", command_args=[])[1]
    return {tool.name for tool in asyncio.run(mcp.list_tools())}


@pytest.mark.spec("CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R012")
def test_the_docs_state_the_served_tool_total_and_name_only_served_tools() -> None:
    served = _served_tool_names()
    action_routed = {"langfuse_ingest", "langfuse_runtime_posture"}
    assert action_routed <= served
    total, typed = len(served), len(served - action_routed)
    assert (total, typed) == (83, 81)

    # The generated README states the served total and names only served tools.
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"{total} tools;" in readme
    named = set(re.findall(r"`(langfuse_[a-z0-9_]+)`", readme))
    assert named
    assert named <= served, sorted(named - served)

    # The hand-written pages state the same counts and name only served tools.
    stated = f"{len(action_routed)} action-routed and {typed} one-to-one"
    usage = (ROOT / "docs" / "usage.md").read_text(encoding="utf-8")
    index = (ROOT / "docs" / "index.md").read_text(encoding="utf-8")
    assert f"{len(action_routed)} action-routed tools and {typed}\none-to-one" in usage
    assert f"({total} in all)" in usage
    assert stated in index
    for page in (usage, index):
        named = set(re.findall(r"`(langfuse_[a-z0-9_]+)`", page))
        assert named <= served, sorted(named - served)
    assert re.findall(r"`(langfuse_[a-z0-9_]+)`", usage)


def test_local_documentation_links_resolve() -> None:
    pattern = re.compile(r"!?\[[^]]*\]\(([^)\n]+)\)")
    for page in [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]:
        for raw in pattern.findall(page.read_text(encoding="utf-8")):
            target = raw.strip().split(maxsplit=1)[0].strip("<>").split("#", 1)[0]
            if not target or "://" in target or target.startswith(("#", "/")):
                continue
            assert (page.parent / target).resolve().exists(), f"{page}: {target}"

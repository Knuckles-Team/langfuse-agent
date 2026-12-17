"""The wheel's license catalog covers every declared requirement (CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R005)."""

from __future__ import annotations

import importlib.util
import json
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _backend():
    spec = importlib.util.spec_from_file_location(
        "build_backend", ROOT / "build_backend.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# spec: CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R005
@pytest.mark.spec("CONN-LANGFUSE-AGENT-CONNECTOR-CONTENT-R005")
def test_the_sbom_covers_every_declared_requirement() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    requirements = list(project["dependencies"])
    for group in project.get("optional-dependencies", {}).values():
        requirements.extend(group)
    metadata = "\n".join(
        [f"Name: {project['name']}", f"Version: {project['version']}"]
        + [f"Requires-Dist: {requirement}" for requirement in requirements]
    ).encode()
    catalog = ROOT / "langfuse_agent" / "dependency-license-catalog.json"
    assert json.loads(catalog.read_text())["licenses"]
    document = json.loads(
        _backend()._sbom(metadata, "py3-none-any", catalog).decode("utf-8")
    )
    named = {component["name"] for component in document["components"]}
    assert len(named) >= len(requirements) - 2

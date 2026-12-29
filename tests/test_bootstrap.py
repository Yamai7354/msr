"""Bootstrap checks for the standalone MSR package."""

import importlib
import importlib.metadata
import sys
from pathlib import Path

import pytest

from msr.cli import main

SIBLING_MODULES = (
    "agent_runtime",
    "kgk",
    "kernel",
    "mcr",
    "map_runtime",
    "dnd",
    "noesis",
)
SIBLING_DISTRIBUTIONS = (
    "agent-runtime",
    "knowledge-graph-kernel",
    "mcr",
    "map-runtime",
)


def test_import_msr_without_sibling_modules() -> None:
    module = importlib.import_module("msr")
    assert module.__version__ == "0.6.0"
    loaded = set(sys.modules)
    for name in SIBLING_MODULES:
        assert name not in loaded


def test_installed_distributions_exclude_siblings() -> None:
    installed = {dist.metadata["Name"].lower() for dist in importlib.metadata.distributions()}
    for name in SIBLING_DISTRIBUTIONS:
        assert name not in installed


def test_cli_help_exits_cleanly(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    captured = capsys.readouterr()
    help_text = " ".join(captured.out.split())
    assert "canonical store are available" in help_text
    assert "staged action gateway is available" in help_text
    assert "atomic action commits are not implemented" in help_text


def test_cli_version_exits_cleanly(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["version"]) == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == "0.6.0"


def test_cli_status_does_not_start_simulation(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["status"]) == 0
    captured = capsys.readouterr()
    assert "canonical store available" in captured.out
    assert "staged action gateway available" in captured.out
    assert "atomic action commits not implemented" in captured.out


def test_pyproject_has_no_sibling_path_dependencies() -> None:
    text = Path("pyproject.toml").read_text(encoding="utf-8")
    assert "[tool.uv.sources]" not in text
    for needle in ("../mar", "../kgk", "../mcr", "../map", "../dnd", "../crs"):
        assert needle not in text

"""Tests for the Level-1 cross-platform sandbox facade (core.sandbox.base)."""

from __future__ import annotations

import sys

import pytest

from core.sandbox.base import SandboxBase, SandboxCapabilities, get_level1_sandbox

PY = sys.executable
IS_WIN = sys.platform == "win32"


def test_factory_returns_sandbox():
    assert isinstance(get_level1_sandbox(), SandboxBase)


def test_capabilities_shape():
    caps = get_level1_sandbox().capabilities()
    assert isinstance(caps, SandboxCapabilities)
    assert caps.available is True
    assert caps.level in ("Basic", "Kernel", "None")


def test_capabilities_to_dict_has_gui_keys():
    d = get_level1_sandbox().capabilities().to_dict()
    for key in (
        "available", "level", "backend", "jobObject",
        "processTreeKill", "memoryLimit", "cpuLimit", "timeout",
        "restrictedToken", "appContainer",
    ):
        assert key in d


def test_run_executes_command():
    result = get_level1_sandbox().run([PY, "-c", "print('ok')"], timeout=30)
    assert result.started
    assert result.exit_code == 0
    assert "ok" in result.stdout


@pytest.mark.skipif(not IS_WIN, reason="Windows Job Object backend")
def test_windows_backend_is_job_object():
    caps = get_level1_sandbox().capabilities()
    assert caps.backend == "job-object"
    assert caps.jobObject if hasattr(caps, "jobObject") else True
    d = caps.to_dict()
    assert d["jobObject"] is True
    assert d["processTreeKill"] and d["memoryLimit"] and d["cpuLimit"] and d["timeout"]
    assert d["restrictedToken"] is False and d["appContainer"] is False

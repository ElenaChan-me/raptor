"""Tests for the Windows Job Object sandbox run() (core.sandbox._windows_run)."""

from __future__ import annotations

import subprocess
import sys

import pytest

IS_WIN = sys.platform == "win32"

pytestmark = pytest.mark.skipif(not IS_WIN, reason="Windows Job Object run()")


def test_run_returns_completed_process_with_output():
    from core.sandbox._windows_run import run

    result = run([sys.executable, "-c", "print('sbx')"], timeout=30)
    assert isinstance(result, subprocess.CompletedProcess)
    assert result.returncode == 0
    assert "sbx" in result.stdout


def test_run_attaches_sandbox_info():
    from core.sandbox._windows_run import run

    result = run([sys.executable, "-c", "print('x')"], timeout=30)
    assert result.sandbox_info["backend"] == "job-object"
    assert result.sandbox_info["level"] == "Basic"
    assert result.sandbox_info["degraded"] is True


def test_run_ignores_posix_only_kwargs():
    from core.sandbox._windows_run import run

    # Linux-only kwargs the scanner passes must be accepted and ignored.
    result = run(
        [sys.executable, "-c", "import sys; sys.exit(2)"],
        timeout=30,
        target="ignored",
        output="ignored",
        tool_paths=["ignored"],
        block_network=True,
        strict_env=True,
    )
    assert result.returncode == 2


def test_core_sandbox_run_is_windows_backend():
    # On Windows, core.sandbox.run must be the Job Object implementation.
    import core.sandbox as sandbox
    from core.sandbox._windows_run import run as win_run

    assert sandbox.run is win_run

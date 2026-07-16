"""Tests for get_safe_env() cross-platform environment handling."""

from __future__ import annotations

import sys

import pytest

from core.config import RaptorConfig

IS_WIN = sys.platform == "win32"


def test_child_env_forces_utf8():
    env = RaptorConfig.get_safe_env()
    assert env.get("PYTHONUTF8") == "1"
    assert env.get("PYTHONIOENCODING") == "utf-8"


def test_child_env_is_unbuffered():
    assert RaptorConfig.get_safe_env().get("PYTHONUNBUFFERED") == "1"


def test_windows_essentials_are_allowlisted():
    # Present regardless of OS; only meaningful on Windows.
    essentials = {
        "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT",
        "TEMP", "TMP", "LOCALAPPDATA", "APPDATA", "USERPROFILE",
    }
    assert essentials <= RaptorConfig.SAFE_ENV_ALLOWLIST


@pytest.mark.skipif(not IS_WIN, reason="Windows child interpreter needs SystemRoot")
def test_systemroot_passes_through_on_windows(monkeypatch):
    import os

    if "SYSTEMROOT" in os.environ:
        env = RaptorConfig.get_safe_env()
        # SystemRoot must survive the allowlist so child interpreters init.
        assert "SYSTEMROOT" in env

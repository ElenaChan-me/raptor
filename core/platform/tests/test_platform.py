"""Tests for the core.platform OS abstraction."""

from __future__ import annotations

import io
import sys

import pytest

from core.platform import force_utf8_stdio, get_platform, is_windows
from core.platform.base import PlatformBase
from core.platform.linux import LinuxPlatform
from core.platform.macos import MacOSPlatform
from core.platform.windows import WindowsPlatform

IS_WIN = sys.platform == "win32"


def test_get_platform_matches_host():
    plat = get_platform()
    assert isinstance(plat, PlatformBase)
    if IS_WIN:
        assert plat.name == "windows"
    elif sys.platform == "darwin":
        assert plat.name == "macos"
    else:
        assert plat.name == "linux"


def test_get_platform_is_cached():
    assert get_platform() is get_platform()


def test_is_windows_matches_host():
    assert is_windows() == IS_WIN


def test_user_name_is_nonempty_string():
    assert isinstance(get_platform().user_name(), str)
    assert get_platform().user_name() != ""


def test_python_executable_is_usable():
    exe = get_platform().python_executable()
    assert isinstance(exe, str) and exe
    if IS_WIN:
        assert exe == sys.executable  # 'python3' is not a Windows command
    else:
        assert exe == "python3"


def test_total_ram_mb_is_positive():
    assert get_platform().total_ram_mb() > 0


def test_devnull_is_os_null_device():
    import os

    assert get_platform().devnull() == os.devnull


def test_summary_has_expected_keys():
    summary = get_platform().summary()
    for key in ("platform", "user", "userId", "isAdmin", "integrityLevel"):
        assert key in summary


def test_force_utf8_stdio_is_safe_and_idempotent():
    # Must not raise even when stdio is a plain StringIO (non-reconfigurable).
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
    try:
        force_utf8_stdio()
        force_utf8_stdio()
    finally:
        sys.stdout, sys.stderr = old_out, old_err


class TestPosixPlatforms:
    """Linux/macOS share POSIX UID/admin semantics."""

    @pytest.mark.parametrize("cls", [LinuxPlatform, MacOSPlatform])
    def test_names(self, cls):
        assert cls().name in ("linux", "macos")

    @pytest.mark.skipif(IS_WIN, reason="os.getuid is POSIX-only")
    def test_user_id_is_int_on_posix(self):
        import os

        assert LinuxPlatform().user_id() == os.getuid()


@pytest.mark.skipif(not IS_WIN, reason="Windows-only platform behaviour")
class TestWindowsPlatform:
    def test_user_id_is_none(self):
        assert WindowsPlatform().user_id() is None

    def test_is_admin_returns_bool(self):
        assert isinstance(WindowsPlatform().is_admin(), bool)

    def test_integrity_level_is_known_label(self):
        level = WindowsPlatform().integrity_level()
        assert level in {"Untrusted", "Low", "Medium", "High", "System", "unknown"}

    def test_factory_returns_windows(self):
        assert isinstance(get_platform(), WindowsPlatform)

"""Tests for the core.filesystem OS abstraction."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from core.filesystem import get_filesystem
from core.filesystem.base import FilesystemBase

IS_WIN = sys.platform == "win32"


def test_factory_returns_filesystem():
    fs = get_filesystem()
    assert isinstance(fs, FilesystemBase)


def test_factory_is_cached():
    assert get_filesystem() is get_filesystem()


def test_home_and_temp_are_dirs():
    fs = get_filesystem()
    assert fs.home_dir().exists()
    assert fs.temp_dir().exists()


def test_app_dirs_are_paths_under_a_root():
    fs = get_filesystem()
    data = fs.app_data_dir("RaptorStudio")
    cache = fs.app_cache_dir("RaptorStudio")
    assert isinstance(data, Path)
    assert isinstance(cache, Path)
    assert "RaptorStudio" in str(data)


def test_ensure_dir_creates(tmp_path):
    target = tmp_path / "a" / "b" / "c"
    created = get_filesystem().ensure_dir(target)
    assert created.is_dir()


def test_remove_tree_deletes_readonly(tmp_path):
    import os
    import stat

    root = tmp_path / "tree"
    (root / "sub").mkdir(parents=True)
    f = root / "sub" / "ro.txt"
    f.write_text("x")
    os.chmod(f, stat.S_IREAD)  # read-only: the Windows rmtree failure mode
    get_filesystem().remove_tree(root)
    assert not root.exists()


class TestPosixBackendsPortableLogic:
    """The POSIX backends' path logic has no syscalls, so it is testable on
    any OS (the actual POSIX process spawn is exercised on the Ubuntu CI leg).
    """

    def test_linux_xdg_dirs(self, monkeypatch):
        from core.filesystem.linux import LinuxFilesystem

        monkeypatch.setenv("XDG_DATA_HOME", "/xdg/data")
        monkeypatch.setenv("XDG_CACHE_HOME", "/xdg/cache")
        fs = LinuxFilesystem()
        assert str(fs.app_data_dir("app")).replace("\\", "/").endswith("/xdg/data/app")
        assert (
            str(fs.app_cache_dir("app")).replace("\\", "/").endswith("/xdg/cache/app")
        )

    def test_linux_xdg_fallback(self, monkeypatch):
        from core.filesystem.linux import LinuxFilesystem

        monkeypatch.delenv("XDG_DATA_HOME", raising=False)
        monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
        fs = LinuxFilesystem()
        assert "app" in str(fs.app_data_dir("app"))
        assert "app" in str(fs.app_cache_dir("app"))

    def test_macos_dirs(self):
        from core.filesystem.macos import MacOSFilesystem

        fs = MacOSFilesystem()
        assert "Application Support" in str(fs.app_data_dir("app"))
        assert "Caches" in str(fs.app_cache_dir("app"))

    def test_base_defaults(self, tmp_path):
        from core.filesystem.linux import LinuxFilesystem

        fs = LinuxFilesystem()
        f = tmp_path / "x"
        f.write_text("hi")
        fs.make_executable(f)  # base default chmod; portable
        assert fs.long_path(str(f)) == str(f)  # base default = fspath


@pytest.mark.skipif(not IS_WIN, reason="Windows filesystem specifics")
class TestWindowsFilesystem:
    def test_app_data_under_localappdata(self):
        import os

        fs = get_filesystem()
        root = os.environ.get("LOCALAPPDATA", "")
        assert str(fs.app_data_dir("RaptorStudio")).startswith(root)

    def test_make_executable_is_noop(self, tmp_path):
        f = tmp_path / "x.txt"
        f.write_text("hi")
        # Must not raise on Windows (no executable bit).
        get_filesystem().make_executable(f)

    def test_long_path_prefix(self):
        out = get_filesystem().long_path("C:/Users/test/file.txt")
        assert out.startswith("\\\\?\\")

    def test_long_path_idempotent(self):
        fs = get_filesystem()
        once = fs.long_path("C:/Users/test/file.txt")
        assert fs.long_path(once) == once

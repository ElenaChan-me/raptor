"""Filesystem abstraction base.

Centralises host-specific filesystem concerns (home, temp, per-app data
directories, executable bits, long-path handling) so callers use one API and
never hardcode POSIX paths. Everything is :class:`pathlib.Path`-based.

Defaults here are portable (``Path.home()`` / ``tempfile.gettempdir()``);
subclasses override only what differs per OS.
"""

from __future__ import annotations

import os
import tempfile
from abc import ABC
from pathlib import Path


class FilesystemBase(ABC):
    """Portable filesystem facade with sensible cross-platform defaults."""

    name: str = "unknown"

    def home_dir(self) -> Path:
        """User home directory."""
        return Path.home()

    def temp_dir(self) -> Path:
        """System temporary directory."""
        return Path(tempfile.gettempdir())

    def app_data_dir(self, app: str) -> Path:
        """Per-user writable data directory for ``app``.

        POSIX default: ``~/.local/share/<app>`` (XDG-ish). Windows overrides to
        ``%LOCALAPPDATA%\\<app>``.
        """
        return self.home_dir() / ".local" / "share" / app

    def app_cache_dir(self, app: str) -> Path:
        """Per-user cache directory for ``app``."""
        return self.home_dir() / ".cache" / app

    def make_executable(self, path: os.PathLike) -> None:
        """Mark ``path`` executable where the OS has an executable bit."""
        p = Path(path)
        mode = p.stat().st_mode
        p.chmod(mode | 0o111)

    def long_path(self, path: os.PathLike) -> str:
        """Return a path string safe for long paths (no-op off Windows)."""
        return os.fspath(path)

    def ensure_dir(self, path: os.PathLike) -> Path:
        """Create ``path`` (and parents) if missing; return it."""
        p = Path(path)
        p.mkdir(parents=True, exist_ok=True)
        return p

    def remove_tree(self, path: os.PathLike) -> None:
        """Recursively delete a directory tree.

        POSIX default is a plain ``shutil.rmtree``. Windows overrides to clear
        read-only bits (git objects are read-only there, so rmtree hits
        ``WinError 5``).
        """
        import shutil

        shutil.rmtree(path)

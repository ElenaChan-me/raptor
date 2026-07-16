"""Windows filesystem implementation.

Uses ``%LOCALAPPDATA%`` for per-user data/cache, treats the executable bit as a
no-op (Windows has none), and offers ``\\\\?\\`` long-path prefixing to escape
the legacy ``MAX_PATH`` limit.
"""

from __future__ import annotations

import os
from pathlib import Path

from .base import FilesystemBase


class WindowsFilesystem(FilesystemBase):
    """Windows filesystem facade."""

    name = "windows"

    def _local_app_data(self) -> Path:
        root = os.environ.get("LOCALAPPDATA")
        if root:
            return Path(root)
        return self.home_dir() / "AppData" / "Local"

    def app_data_dir(self, app: str) -> Path:
        return self._local_app_data() / app

    def app_cache_dir(self, app: str) -> Path:
        # Windows has no separate cache root; nest under the app data dir.
        return self._local_app_data() / app / "Cache"

    def make_executable(self, path: os.PathLike) -> None:
        # No executable bit on Windows; runnability is by extension/association.
        return None

    def long_path(self, path: os.PathLike) -> str:
        p = os.path.abspath(os.fspath(path))
        if p.startswith("\\\\?\\"):
            return p
        if p.startswith("\\\\"):
            # UNC path: \\server\share -> \\?\UNC\server\share
            return "\\\\?\\UNC\\" + p[2:]
        return "\\\\?\\" + p

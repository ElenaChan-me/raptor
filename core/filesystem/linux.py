"""Linux filesystem implementation (XDG base directories)."""

from __future__ import annotations

import os
from pathlib import Path

from .base import FilesystemBase


class LinuxFilesystem(FilesystemBase):
    """Linux filesystem facade honouring XDG_* environment variables."""

    name = "linux"

    def app_data_dir(self, app: str) -> Path:
        root = os.environ.get("XDG_DATA_HOME") or str(
            self.home_dir() / ".local" / "share"
        )
        return Path(root) / app

    def app_cache_dir(self, app: str) -> Path:
        root = os.environ.get("XDG_CACHE_HOME") or str(self.home_dir() / ".cache")
        return Path(root) / app

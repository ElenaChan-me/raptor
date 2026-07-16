"""macOS filesystem implementation (Application Support / Caches)."""

from __future__ import annotations

from pathlib import Path

from .base import FilesystemBase


class MacOSFilesystem(FilesystemBase):
    """macOS filesystem facade using the standard Library locations."""

    name = "macos"

    def app_data_dir(self, app: str) -> Path:
        return self.home_dir() / "Library" / "Application Support" / app

    def app_cache_dir(self, app: str) -> Path:
        return self.home_dir() / "Library" / "Caches" / app

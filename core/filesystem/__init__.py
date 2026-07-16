"""Filesystem abstraction (factory).

Call :func:`get_filesystem` to obtain the host filesystem facade instead of
hardcoding paths or branching on the OS.
"""

from __future__ import annotations

from typing import Optional

from core.platform import get_platform

from .base import FilesystemBase

_INSTANCE: Optional[FilesystemBase] = None


def get_filesystem() -> FilesystemBase:
    """Return the cached filesystem facade for the current host."""
    global _INSTANCE
    if _INSTANCE is None:
        name = get_platform().name
        if name == "windows":
            from .windows import WindowsFilesystem

            _INSTANCE = WindowsFilesystem()
        elif name == "macos":
            from .macos import MacOSFilesystem

            _INSTANCE = MacOSFilesystem()
        else:
            from .linux import LinuxFilesystem

            _INSTANCE = LinuxFilesystem()
    return _INSTANCE


__all__ = ["FilesystemBase", "get_filesystem"]

"""OS platform abstraction (factory).

Common code should call :func:`get_platform` instead of branching on
``os.name`` / ``platform.system()``. The concrete implementation is chosen once
and cached; per-OS modules are imported lazily so a host never imports another
OS's code.

Example::

    from core.platform import get_platform

    plat = get_platform()
    if plat.user_id() == 0:  # None on Windows — never raises
        ...
"""

from __future__ import annotations

import platform as _platform
from typing import Optional

from .base import PlatformBase

_INSTANCE: Optional[PlatformBase] = None


def get_platform() -> PlatformBase:
    """Return the cached platform facade for the current host."""
    global _INSTANCE
    if _INSTANCE is None:
        _INSTANCE = _build()
    return _INSTANCE


def _build() -> PlatformBase:
    system = _platform.system()
    if system == "Windows":
        from .windows import WindowsPlatform

        return WindowsPlatform()
    if system == "Darwin":
        from .macos import MacOSPlatform

        return MacOSPlatform()
    # Default to Linux/POSIX for Linux and any other POSIX host.
    from .linux import LinuxPlatform

    return LinuxPlatform()


def is_windows() -> bool:
    """Convenience: ``True`` on Windows hosts."""
    return get_platform().name == "windows"


__all__ = ["PlatformBase", "get_platform", "is_windows"]

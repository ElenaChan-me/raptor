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


def force_utf8_stdio() -> None:
    """Force UTF-8 encoding on stdout/stderr.

    Windows consoles default to a legacy codepage (e.g. cp932) that cannot
    encode the glyphs RAPTOR prints (``✓``/``✗``/box drawing), raising
    ``UnicodeEncodeError``. Reconfiguring to UTF-8 is a no-op where stdio is
    already UTF-8 (Linux/macOS), so this is safe to call unconditionally at
    process start. Best effort — never raises.
    """
    import sys

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        except (AttributeError, ValueError, OSError):
            # Redirected to a non-reconfigurable stream (pipe/StringIO): ignore.
            pass


__all__ = ["PlatformBase", "get_platform", "is_windows", "force_utf8_stdio"]

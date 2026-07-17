"""Windows platform implementation.

Provides Windows answers for the platform surface: no POSIX UID, admin detection
via the shell API, and integrity-level reporting via the process token. Uses
``pywin32`` (preferred over raw ``ctypes``); every probe degrades gracefully to a
safe default if the query fails, so importing this module never raises.
"""

from __future__ import annotations

from typing import Optional

from .base import PlatformBase

# Map the integrity-level RID (top sub-authority of the integrity SID) to a name.
_INTEGRITY_LEVELS = [
    (0x4000, "System"),
    (0x3000, "High"),
    (0x2000, "Medium"),
    (0x1000, "Low"),
    (0x0000, "Untrusted"),
]


class WindowsPlatform(PlatformBase):
    """Windows host facade."""

    name = "windows"

    def user_id(self) -> Optional[int]:
        # Windows has no POSIX numeric UID; callers must handle ``None``.
        return None

    def is_admin(self) -> bool:
        try:
            from win32com.shell import shell  # type: ignore

            return bool(shell.IsUserAnAdmin())
        except Exception:
            return False

    def python_executable(self) -> str:
        # 'python3' is not a Windows command; use the running interpreter.
        import sys

        return sys.executable

    def total_ram_mb(self) -> int:
        try:
            import win32api  # type: ignore

            total_phys = win32api.GlobalMemoryStatusEx()["TotalPhys"]
            return int(total_phys // (1024 * 1024))
        except Exception:
            return 32768

    def integrity_level(self) -> Optional[str]:
        try:
            import win32api  # type: ignore
            import win32con  # type: ignore
            import win32security  # type: ignore

            token = win32security.OpenProcessToken(
                win32api.GetCurrentProcess(), win32con.TOKEN_QUERY
            )
            sid, _attributes = win32security.GetTokenInformation(
                token, win32security.TokenIntegrityLevel
            )
            # Integrity SIDs look like ``S-1-16-<rid>``; the trailing RID
            # encodes the level (0x2000 == Medium, 0x3000 == High, ...).
            string_sid = win32security.ConvertSidToStringSid(sid)
            rid = int(string_sid.rsplit("-", 1)[-1])
            for threshold, label in _INTEGRITY_LEVELS:
                if rid >= threshold:
                    return label
            return "Untrusted"
        except Exception:
            return "unknown"

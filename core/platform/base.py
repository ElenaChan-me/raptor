"""Platform abstraction base.

Defines the OS-facing surface RAPTOR needs (user identity, admin/root
detection, device paths, Windows integrity metadata) so business logic never
branches on ``os.name`` / ``platform.system()`` directly. Concrete
implementations live in :mod:`core.platform.linux`, :mod:`core.platform.macos`
and :mod:`core.platform.windows`; the active one is chosen by
:func:`core.platform.get_platform`.

The base class provides cross-platform defaults (``getpass``/``os.devnull``);
subclasses override only what genuinely differs. This is additive — it does not
change any existing Linux/macOS behaviour.
"""

from __future__ import annotations

import getpass
import os
from abc import ABC, abstractmethod
from typing import Optional


class PlatformBase(ABC):
    """Abstract host-platform facade.

    Subclasses must declare :attr:`name` and implement the genuinely
    OS-specific probes. Everything with a portable stdlib answer is
    implemented here.
    """

    #: Short platform identifier: ``"linux"`` / ``"macos"`` / ``"windows"``.
    name: str = "unknown"

    def user_name(self) -> str:
        """Return the current user's login name.

        Portable replacement for ``pwd.getpwuid(os.getuid()).pw_name`` and
        ``os.getlogin()``; works on every OS including Windows.
        """
        try:
            return getpass.getuser()
        except Exception:
            return "unknown"

    @abstractmethod
    def user_id(self) -> Optional[int]:
        """Return the numeric UID, or ``None`` where the concept is absent.

        Windows has no POSIX UID, so it returns ``None``; callers must not
        assume an integer (this replaces bare ``os.getuid()`` sites).
        """
        raise NotImplementedError

    @abstractmethod
    def is_admin(self) -> bool:
        """Return ``True`` if running with elevated privileges.

        POSIX: effective UID 0. Windows: member of the Administrators group /
        elevated token.
        """
        raise NotImplementedError

    def devnull(self) -> str:
        """Return the null device path (``/dev/null`` or ``NUL``)."""
        return os.devnull

    def python_executable(self) -> str:
        """Command used to spawn a Python-interpreter subprocess.

        POSIX default is ``"python3"`` (unchanged behaviour). Windows has no
        ``python3`` command, so it overrides with the running interpreter.
        """
        return "python3"

    def total_ram_mb(self) -> int:
        """Total physical RAM in MB, or a conservative fallback.

        POSIX default via ``os.sysconf``; Windows overrides (no ``sysconf``).
        """
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            return pages * page_size // (1024 * 1024)
        except (AttributeError, ValueError, OSError):
            return 32768

    def integrity_level(self) -> Optional[str]:
        """Windows integrity level (``"Low"``/``"Medium"``/``"High"``...).

        ``None`` on non-Windows platforms.
        """
        return None

    def protection_level(self) -> Optional[str]:
        """Windows process protection level, if any. ``None`` elsewhere."""
        return None

    def summary(self) -> dict:
        """Return a JSON-serialisable snapshot for ``doctor``/GUI use."""
        return {
            "platform": self.name,
            "user": self.user_name(),
            "userId": self.user_id(),
            "isAdmin": self.is_admin(),
            "integrityLevel": self.integrity_level(),
        }

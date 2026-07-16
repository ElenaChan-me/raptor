"""macOS platform implementation.

macOS is POSIX for the purposes RAPTOR needs here, so it shares the Linux
UID/admin semantics. Kept as a distinct class so macOS-specific behaviour can be
added later without touching the Linux path.
"""

from __future__ import annotations

import os
from typing import Optional

from .base import PlatformBase


class MacOSPlatform(PlatformBase):
    """macOS (Darwin) host facade."""

    name = "macos"

    def user_id(self) -> Optional[int]:
        return os.getuid()

    def is_admin(self) -> bool:
        return os.geteuid() == 0

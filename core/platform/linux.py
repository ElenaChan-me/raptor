"""Linux platform implementation.

Thin wrappers over the POSIX behaviour RAPTOR already relies on. No behaviour
change versus the pre-fork code — this simply routes existing calls through the
abstraction so common code stops branching on the OS.
"""

from __future__ import annotations

import os
from typing import Optional

from .base import PlatformBase


class LinuxPlatform(PlatformBase):
    """POSIX/Linux host facade."""

    name = "linux"

    def user_id(self) -> Optional[int]:
        return os.getuid()

    def is_admin(self) -> bool:
        return os.geteuid() == 0

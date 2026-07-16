"""macOS Level-1 sandbox backend.

Shares the POSIX process-group + rlimit behaviour with Linux. RAPTOR's Seatbelt
based isolation remains the primary path on macOS and is unaffected by this
facade.
"""

from __future__ import annotations

from .base import SandboxCapabilities
from .linux import LinuxSandbox


class MacOSSandbox(LinuxSandbox):
    """POSIX Level-1 sandbox for macOS."""

    def capabilities(self) -> SandboxCapabilities:
        caps = super().capabilities()
        return caps

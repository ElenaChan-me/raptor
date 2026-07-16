"""macOS process backend.

macOS shares the POSIX process-group/``setrlimit`` semantics, so it reuses
:class:`core.process.linux.PosixProcess`. Kept as its own class so macOS-specific
tweaks can be added without touching the Linux path.
"""

from __future__ import annotations

from .linux import PosixProcess


class MacOSProcess(PosixProcess):
    """macOS managed process (POSIX semantics)."""

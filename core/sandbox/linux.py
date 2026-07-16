"""Linux Level-1 sandbox backend (process group + rlimits).

Provides the portable "Basic" sandbox on Linux via
:class:`core.process.linux.PosixProcess` (new session + ``killpg`` + rlimits).
RAPTOR's richer Landlock/seccomp/namespace kernel sandbox remains the primary
isolation path on Linux and is unaffected by this facade.
"""

from __future__ import annotations

from typing import Mapping, Optional, Sequence

from core.process import ProcessResult
from core.process.linux import PosixProcess

from .base import SandboxBase, SandboxCapabilities


class LinuxSandbox(SandboxBase):
    """Process-group + rlimit Level-1 sandbox."""

    def capabilities(self) -> SandboxCapabilities:
        return SandboxCapabilities(
            available=True,
            level="Basic",
            backend="process-group+rlimit",
            process_tree_kill=True,
            memory_limit=True,
            cpu_limit=True,
            timeout=True,
        )

    def run(
        self,
        argv: Sequence[str],
        *,
        cwd: Optional[str] = None,
        env: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
        memory_bytes: Optional[int] = None,
        cpu_seconds: Optional[float] = None,
    ) -> ProcessResult:
        return PosixProcess(
            argv,
            cwd=cwd,
            env=env,
            timeout=timeout,
            memory_bytes=memory_bytes,
            cpu_seconds=cpu_seconds,
        ).run()

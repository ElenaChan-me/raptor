"""Windows Level-1 sandbox backend (Job Object).

Confines untrusted commands to a Windows Job Object via
:class:`core.process.windows.WindowsProcess`: process-tree containment + forced
tree kill, memory cap, CPU-time cap and wall-clock timeout. This is the "Basic"
level; Restricted Token / AppContainer isolation is Level 2 (future).
"""

from __future__ import annotations

from typing import Mapping, Optional, Sequence

from core.process import ProcessResult
from core.process.windows import WindowsProcess

from .base import SandboxBase, SandboxCapabilities


class WindowsSandbox(SandboxBase):
    """Job Object based Level-1 sandbox."""

    def capabilities(self) -> SandboxCapabilities:
        return SandboxCapabilities(
            available=True,
            level="Basic",
            backend="job-object",
            process_tree_kill=True,
            memory_limit=True,
            cpu_limit=True,
            timeout=True,
            restricted_token=False,
            app_container=False,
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
        return WindowsProcess(
            argv,
            cwd=cwd,
            env=env,
            timeout=timeout,
            memory_bytes=memory_bytes,
            cpu_seconds=cpu_seconds,
        ).run()

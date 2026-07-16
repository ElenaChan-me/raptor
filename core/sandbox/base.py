"""Level-1 cross-platform sandbox facade.

This is a *portable minimum* sandbox abstraction added for the Windows port. It
sits alongside — and does not replace — RAPTOR's existing Linux/macOS kernel
sandbox (``context.py`` etc.). Its job is to give every OS a common
``run untrusted argv with resource limits + forced tree kill`` primitive plus a
machine-readable capability report for ``doctor``/GUI.

Backends:
* Windows → Job Object (``core.sandbox.windows.WindowsSandbox``) — "Basic" level.
* Linux/macOS → process group + rlimits (``linux``/``macos``) — "Basic" level;
  the richer kernel sandbox remains available separately.

Level-2 (Restricted Token, AppContainer, Low Integrity, ...) is future work.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from core.process import ProcessResult


@dataclass
class SandboxCapabilities:
    """Machine-readable description of what a sandbox backend enforces."""

    available: bool
    level: str  # "None" | "Basic" (Level 1) | "Kernel"
    backend: str  # "job-object" | "process-group+rlimit" | "none"
    process_tree_kill: bool = False
    memory_limit: bool = False
    cpu_limit: bool = False
    timeout: bool = False
    restricted_token: bool = False  # Level 2 (Windows)
    app_container: bool = False  # Level 2 (Windows)

    def to_dict(self) -> dict:
        """JSON-serialisable form for ``doctor --json`` / the GUI."""
        return {
            "available": self.available,
            "level": self.level,
            "backend": self.backend,
            "jobObject": self.backend == "job-object",
            "processTreeKill": self.process_tree_kill,
            "memoryLimit": self.memory_limit,
            "cpuLimit": self.cpu_limit,
            "timeout": self.timeout,
            "restrictedToken": self.restricted_token,
            "appContainer": self.app_container,
        }


class SandboxBase(ABC):
    """Abstract Level-1 sandbox: run a command under resource limits."""

    @abstractmethod
    def capabilities(self) -> SandboxCapabilities:
        """Report what this backend can enforce on the current host."""
        raise NotImplementedError

    @abstractmethod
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
        """Run ``argv`` confined by the backend, returning its result."""
        raise NotImplementedError


def get_level1_sandbox() -> SandboxBase:
    """Return the Level-1 sandbox backend for the current OS."""
    from core.platform import get_platform

    name = get_platform().name
    if name == "windows":
        from .windows import WindowsSandbox

        return WindowsSandbox()
    if name == "macos":
        from .macos import MacOSSandbox

        return MacOSSandbox()
    from .linux import LinuxSandbox

    return LinuxSandbox()

"""Cross-platform process execution contract.

Defines the process lifecycle RAPTOR's Windows work needs — start, wait,
cancel, timeout, exit code, captured stdout/stderr — without leaking OS
specifics into callers. Concrete backends: :class:`core.process.windows.WindowsProcess`
(Job Object based) and :class:`core.process.linux.PosixProcess` (POSIX process
group). All stdio is decoded as UTF-8 (never cp932).
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence


@dataclass
class ProcessResult:
    """Outcome of a process execution."""

    started: bool
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False
    killed: bool = False
    duration_seconds: float = 0.0
    #: Backend-specific limits that fired (e.g. ``{"memory": True}``).
    limits_hit: dict = field(default_factory=dict)

    @property
    def succeeded(self) -> bool:
        """True if the process started and exited zero without being killed."""
        return (
            self.started
            and not self.timed_out
            and not self.killed
            and self.exit_code == 0
        )


class ProcessBase(ABC):
    """Abstract managed process with optional resource limits.

    One instance drives one execution. Call :meth:`start` then :meth:`wait`,
    or the :meth:`run` convenience. :meth:`cancel` force-terminates the whole
    process tree.
    """

    def __init__(
        self,
        argv: Sequence[str],
        *,
        cwd: Optional[str] = None,
        env: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
        memory_bytes: Optional[int] = None,
        cpu_seconds: Optional[float] = None,
    ) -> None:
        self.argv = list(argv)
        self.cwd = cwd
        self.timeout = timeout
        self.memory_bytes = memory_bytes
        self.cpu_seconds = cpu_seconds
        self._env = self._build_env(env)
        self._exit_code: Optional[int] = None

    @staticmethod
    def _build_env(env: Optional[Mapping[str, str]]) -> dict:
        """Return the child environment, always forcing UTF-8 stdio."""
        base = dict(os.environ if env is None else env)
        # UTF-8 everywhere; never cp932 (matches the project-wide policy).
        base["PYTHONUTF8"] = "1"
        base["PYTHONIOENCODING"] = "utf-8"
        return base

    @property
    def exit_code(self) -> Optional[int]:
        """Exit code once known, else ``None``."""
        return self._exit_code

    @abstractmethod
    def start(self) -> None:
        """Launch the process (non-blocking)."""
        raise NotImplementedError

    @abstractmethod
    def wait(self) -> ProcessResult:
        """Block until exit or timeout, returning the result."""
        raise NotImplementedError

    @abstractmethod
    def cancel(self) -> None:
        """Force-terminate the process and its whole tree."""
        raise NotImplementedError

    def run(self) -> ProcessResult:
        """Convenience: :meth:`start` then :meth:`wait`."""
        self.start()
        return self.wait()

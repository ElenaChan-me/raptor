"""POSIX process backend (Linux/macOS).

Runs the child in its own session/process group (``start_new_session=True``) so
the whole tree can be signalled, and applies memory/CPU caps via
``resource.setrlimit`` in a ``preexec_fn``. This mirrors RAPTOR's existing POSIX
behaviour and is never imported on Windows.
"""

from __future__ import annotations

import os
import signal
import subprocess
import time
from typing import Callable, Optional

from .base import ProcessBase, ProcessResult


class PosixProcess(ProcessBase):
    """A child process confined to its own POSIX process group."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._proc: Optional[subprocess.Popen] = None
        self._start_error: Optional[str] = None

    def start(self) -> None:
        try:
            self._proc = subprocess.Popen(
                self.argv,
                cwd=self.cwd,
                env=self._env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="replace",
                start_new_session=True,
                preexec_fn=self._make_preexec(),
            )
        except OSError as exc:
            self._start_error = str(exc)
            self._proc = None

    def _make_preexec(self) -> Optional[Callable[[], None]]:
        memory_bytes = self.memory_bytes
        cpu_seconds = self.cpu_seconds
        if not memory_bytes and not cpu_seconds:
            return None

        def _apply_limits() -> None:
            import resource  # POSIX-only; safe inside preexec_fn

            if memory_bytes:
                resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
            if cpu_seconds:
                seconds = int(cpu_seconds)
                resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds))

        return _apply_limits

    def wait(self) -> ProcessResult:
        if self._proc is None:
            return ProcessResult(
                started=False,
                exit_code=-1,
                stdout="",
                stderr=self._start_error or "process did not start",
            )

        start = time.monotonic()
        timed_out = False
        try:
            stdout, stderr = self._proc.communicate(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            self.cancel()
            stdout, stderr = self._proc.communicate()

        exit_code = self._proc.returncode if self._proc.returncode is not None else -1
        self._exit_code = exit_code
        duration = time.monotonic() - start

        limits_hit = {"timeout": True} if timed_out else {}
        return ProcessResult(
            started=True,
            exit_code=exit_code,
            stdout=stdout or "",
            stderr=stderr or "",
            timed_out=timed_out,
            killed=timed_out,
            duration_seconds=duration,
            limits_hit=limits_hit,
        )

    def cancel(self) -> None:
        if self._proc is None:
            return
        try:
            # Signal the whole process group started by start_new_session.
            os.killpg(os.getpgid(self._proc.pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                self._proc.kill()
            except Exception:
                pass

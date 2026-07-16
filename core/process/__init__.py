"""Cross-platform managed process execution (factory).

Use :func:`run` for a one-shot execution, or :func:`get_process_class` to build
and drive a process yourself (start/wait/cancel). The right OS backend is chosen
lazily so a host never imports another platform's code.

Example::

    from core.process import run

    result = run(["python", "-c", "print('hi')"], timeout=10)
    print(result.exit_code, result.stdout)
"""

from __future__ import annotations

from typing import Mapping, Optional, Sequence, Type

from core.platform import get_platform

from .base import ProcessBase, ProcessResult


def get_process_class() -> Type[ProcessBase]:
    """Return the managed-process class for the current OS."""
    name = get_platform().name
    if name == "windows":
        from .windows import WindowsProcess

        return WindowsProcess
    if name == "macos":
        from .macos import MacOSProcess

        return MacOSProcess
    from .linux import PosixProcess

    return PosixProcess


def run(
    argv: Sequence[str],
    *,
    cwd: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
    timeout: Optional[float] = None,
    memory_bytes: Optional[int] = None,
    cpu_seconds: Optional[float] = None,
) -> ProcessResult:
    """Run ``argv`` to completion under the platform's managed process."""
    process = get_process_class()(
        argv,
        cwd=cwd,
        env=env,
        timeout=timeout,
        memory_bytes=memory_bytes,
        cpu_seconds=cpu_seconds,
    )
    return process.run()


__all__ = ["ProcessBase", "ProcessResult", "get_process_class", "run"]

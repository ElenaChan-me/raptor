"""Windows sandbox ``run()`` — Level-1 Job Object execution.

Drop-in replacement for :func:`core.sandbox.context.run` on Windows. The POSIX
kernel sandbox (namespaces / Landlock / seccomp) cannot engage on Windows, so
this runs the command inside a Windows **Job Object** instead
(process-tree kill + memory/CPU/timeout caps) and returns a
``subprocess.CompletedProcess``-compatible object.

Linux-only keyword arguments the scanner passes (``target``, ``output``,
``tool_paths``, ``block_network``, ``proxy_hosts``, ``strict_env`` …) are
accepted and ignored — isolation here is the Job Object, not the kernel. This
keeps the caller (packages/static-analysis/scanner.py) unchanged and OS-agnostic.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Mapping, Optional, Sequence

from core.process.windows import WindowsProcess


class WindowsRunResult(subprocess.CompletedProcess):
    """CompletedProcess plus the ``sandbox_info`` the POSIX sandbox attaches.

    Keeps callers that read ``result.sandbox_info`` working unchanged. The
    Windows Level-1 sandbox has no namespace/Landlock telemetry, so the dict
    describes the Job Object backend and marks isolation as degraded.
    """

    def __init__(self, args, returncode, stdout, stderr, sandbox_info):
        super().__init__(args, returncode, stdout, stderr)
        self.sandbox_info = sandbox_info


def run(
    cmd: Sequence[str],
    *,
    cwd: Optional[object] = None,
    env: Optional[Mapping[str, str]] = None,
    timeout: Optional[float] = None,
    memory_bytes: Optional[int] = None,
    **_ignored: object,
) -> subprocess.CompletedProcess:
    """Run ``cmd`` under a Job Object; return a CompletedProcess.

    Signature-compatible with ``core.sandbox.run`` for the arguments the
    scanner uses; all other (POSIX-only) kwargs are accepted and ignored.
    """
    working_dir = str(cwd) if isinstance(cwd, (str, Path)) else None
    process = WindowsProcess(
        list(cmd),
        cwd=working_dir,
        env=env,
        timeout=timeout,
        memory_bytes=memory_bytes,
    )
    result = process.run()
    sandbox_info = {
        "backend": "job-object",
        "level": "Basic",
        "degraded": True,
        "timed_out": result.timed_out,
    }
    return WindowsRunResult(
        list(cmd),
        result.exit_code,
        result.stdout,
        result.stderr,
        sandbox_info,
    )

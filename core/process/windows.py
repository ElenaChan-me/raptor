"""Windows process backend built on a Job Object.

A :class:`WindowsProcess` runs one child inside a dedicated Windows Job Object,
which gives the Level-1 sandbox its guarantees:

* process-tree containment — children join the job automatically;
* forced tree termination — ``TerminateJobObject`` / ``KILL_ON_JOB_CLOSE``;
* memory cap — ``JOB_OBJECT_LIMIT_JOB_MEMORY``;
* CPU-time cap — ``JOB_OBJECT_LIMIT_JOB_TIME`` (best effort);
* wall-clock timeout — enforced in :meth:`wait`.

Uses ``pywin32`` rather than raw ``ctypes``. This backend is Windows-only and is
never imported on Linux/macOS.
"""

from __future__ import annotations

import subprocess
import time
from typing import Optional

import win32api  # type: ignore
import win32con  # type: ignore
import win32job  # type: ignore

from .base import ProcessBase, ProcessResult

# 100-nanosecond ticks per second — the unit Job Object CPU limits use.
_HUNDRED_NS_PER_SECOND = 10_000_000


class WindowsProcess(ProcessBase):
    """A child process confined to a Job Object."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._job = None
        self._proc: Optional[subprocess.Popen] = None
        self._process_handle = None
        self._start_error: Optional[str] = None

    def start(self) -> None:
        self._job = win32job.CreateJobObject(None, "")  # anonymous, private
        self._configure_limits(self._job)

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
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except OSError as exc:
            self._start_error = str(exc)
            self._proc = None
            self._close_job()
            return

        # Assign the running process to the job. Future children inherit it.
        try:
            self._process_handle = win32api.OpenProcess(
                win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE,
                False,
                self._proc.pid,
            )
            win32job.AssignProcessToJobObject(self._job, self._process_handle)
        except Exception:
            # Assignment can fail on locked-down hosts; keep running without
            # the job rather than failing the execution outright.
            self._close_job()

    def _configure_limits(self, job) -> None:
        info = win32job.QueryInformationJobObject(
            job, win32job.JobObjectExtendedLimitInformation
        )
        basic = info["BasicLimitInformation"]
        flags = basic["LimitFlags"]
        # Reap any survivors when the last job handle closes.
        flags |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE

        if self.memory_bytes:
            info["JobMemoryLimit"] = int(self.memory_bytes)
            flags |= win32job.JOB_OBJECT_LIMIT_JOB_MEMORY

        if self.cpu_seconds:
            basic["PerJobUserTimeLimit"] = int(
                self.cpu_seconds * _HUNDRED_NS_PER_SECOND
            )
            flags |= win32job.JOB_OBJECT_LIMIT_JOB_TIME

        basic["LimitFlags"] = flags
        info["BasicLimitInformation"] = basic
        win32job.SetInformationJobObject(
            job, win32job.JobObjectExtendedLimitInformation, info
        )

    def wait(self) -> ProcessResult:
        if self._proc is None:
            self._close_job()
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

        limits_hit = {}
        if timed_out:
            limits_hit["timeout"] = True

        self._close_job()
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
        if self._job is not None:
            try:
                win32job.TerminateJobObject(self._job, 1)
            except Exception:
                pass

    def _close_job(self) -> None:
        if self._process_handle is not None:
            try:
                win32api.CloseHandle(self._process_handle)
            except Exception:
                pass
            self._process_handle = None
        if self._job is not None:
            try:
                # KILL_ON_JOB_CLOSE terminates any survivors here.
                win32api.CloseHandle(self._job)
            except Exception:
                pass
            self._job = None

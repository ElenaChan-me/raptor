"""Tests for the core.process managed-process backends.

Cross-platform behaviour (exit code, stdout capture, timeout, UTF-8) runs on
every OS via the factory. Job Object internals are asserted Windows-only.
"""

from __future__ import annotations

import sys
import time

import pytest

from core.process import ProcessResult, get_process_class, run

PY = sys.executable
IS_WIN = sys.platform == "win32"


def test_basic_run_captures_stdout_and_exit_zero():
    result = run([PY, "-c", "print('hello')"], timeout=30)
    assert result.started
    assert result.exit_code == 0
    assert result.succeeded
    assert "hello" in result.stdout


def test_nonzero_exit_code():
    result = run([PY, "-c", "import sys; sys.exit(3)"], timeout=30)
    assert result.exit_code == 3
    assert not result.succeeded


def test_utf8_stdout_is_decoded():
    result = run([PY, "-c", "print('unicode-✓')"], timeout=30)
    assert "✓" in result.stdout


def test_stderr_is_captured():
    result = run([PY, "-c", "import sys; sys.stderr.write('boom')"], timeout=30)
    assert "boom" in result.stderr


def test_timeout_kills_process():
    start = time.monotonic()
    result = run([PY, "-c", "import time; time.sleep(30)"], timeout=2)
    elapsed = time.monotonic() - start
    assert result.timed_out
    assert result.killed
    assert result.limits_hit.get("timeout") is True
    assert elapsed < 15  # killed well before the 30s sleep


def test_start_failure_returns_not_started():
    result = run(["definitely-not-a-real-binary-xyz"], timeout=10)
    assert not result.started
    assert result.exit_code == -1


def test_process_result_succeeded_semantics():
    ok = ProcessResult(started=True, exit_code=0, stdout="", stderr="")
    assert ok.succeeded
    assert not ProcessResult(started=False, exit_code=0, stdout="", stderr="").succeeded
    assert not ProcessResult(started=True, exit_code=1, stdout="", stderr="").succeeded
    assert not ProcessResult(
        started=True, exit_code=0, stdout="", stderr="", killed=True
    ).succeeded


@pytest.mark.skipif(not IS_WIN, reason="Job Object is Windows-only")
class TestWindowsJobObject:
    def test_memory_limit_makes_big_alloc_fail(self):
        result = run(
            [PY, "-c", "b = bytearray(400 * 1024 * 1024)"],
            timeout=30,
            memory_bytes=100 * 1024 * 1024,
        )
        # The child cannot commit 400MB under a 100MB job cap -> non-zero exit.
        assert not result.succeeded

    def test_process_tree_is_killed_on_cancel(self):
        import os

        marker = os.path.join(os.environ["TEMP"], "rw_treekill_pid.txt")
        if os.path.exists(marker):
            os.remove(marker)
        code = (
            "import subprocess,sys,time;"
            "c=subprocess.Popen([sys.executable,'-c','import time;time.sleep(120)']);"
            "open(r'{m}','w').write(str(c.pid));"
            "time.sleep(120)"
        ).format(m=marker.replace("\\", "\\\\"))
        proc = get_process_class()([PY, "-c", code], timeout=60)
        proc.start()
        time.sleep(3)
        grandchild = int(open(marker).read().strip())
        assert _alive(grandchild)
        proc.cancel()
        proc.wait()
        time.sleep(1)
        assert not _alive(grandchild)


def _alive(pid: int) -> bool:
    import win32api  # type: ignore
    import win32con  # type: ignore
    import win32process  # type: ignore

    try:
        handle = win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION, False, pid)
    except Exception:
        return False
    still_active = win32process.GetExitCodeProcess(handle) == 259
    win32api.CloseHandle(handle)
    return still_active

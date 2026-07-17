# Windows Support — Architecture

How native-Windows support is structured. The guiding rule: **additive and
responsibility-scoped**. Linux/macOS behaviour is unchanged; OS branches live
behind small abstraction packages, never scattered through business logic.

## Layers

```
core/platform/     Who am I?      user identity, admin/root, integrity level, UTF-8, devnull
core/process/      Run a process  start/wait/cancel/timeout/exit + resource limits
core/filesystem/   Where do I write?  home/temp/app-data/cache, exec bit, long paths
core/sandbox/      Run it safely   Level-1 cross-platform sandbox (base + per-OS backends)
```

Each package follows the same shape:

```
<pkg>/
  base.py       # abstract contract + portable defaults
  linux.py      # POSIX/Linux backend
  macos.py      # macOS backend (often subclasses linux)
  windows.py    # Windows backend (pywin32)
  __init__.py   # factory: picks the backend for the host, lazily + cached
```

## Factory pattern (no scattered OS checks)

Callers never write `if os.name == ...`. They ask a factory:

```python
from core.platform  import get_platform       # get_platform().user_id()  -> int | None
from core.process   import run                 # run(argv, timeout=..., memory_bytes=...)
from core.filesystem import get_filesystem     # get_filesystem().app_data_dir("app")
from core.sandbox.base import get_level1_sandbox
```

Factories import the per-OS module **lazily**, so a host never imports another
OS's backend (e.g. Windows never imports `process/linux.py`, which uses
`os.killpg`; Linux never imports `process/windows.py`, which imports `win32job`).

## Level-1 sandbox (Windows)

`core/sandbox/windows.py` → `core/process/windows.py` runs untrusted commands in
a Windows **Job Object**:

| Guarantee            | Mechanism                                             |
|----------------------|-------------------------------------------------------|
| Process-tree kill    | `TerminateJobObject` + `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` |
| Memory cap           | `JOB_OBJECT_LIMIT_JOB_MEMORY`                         |
| CPU-time cap         | `JOB_OBJECT_LIMIT_JOB_TIME` (best effort)             |
| Wall-clock timeout   | `communicate(timeout)` → tree kill                    |

`SandboxCapabilities.to_dict()` is the machine-readable report surfaced by
`doctor --json` (schema: `docs/json-schema/doctor.schema.json`). This is **Level
1** — no Restricted Token / AppContainer / Low-Integrity (Level 2, future).

The existing Linux kernel sandbox (`context.py`, `landlock.py`, `seccomp.py`,
namespaces) is untouched and remains the primary isolation path on Linux/macOS.
The Level-1 facade is a portable minimum that also gives Windows a real sandbox.

### All CLI modes share the Windows execution base

`scan`, `sca`, `web` and `agentic` all reach the OS through the same four layers
(Platform / Process / Filesystem / Sandbox) — no per-mode Windows code. Child
processes go through `core.sandbox.run` (→ Job Object on Windows); the child
interpreter comes from `get_platform().python_executable()`; temp-dir cleanup
uses `get_filesystem().remove_tree()`. A mode "works on Windows" once its
POSIX-only calls are guarded or routed through these layers — the execution
substrate is already OS-agnostic.

### `scan` execution on Windows

The scanner (`packages/static-analysis/scanner.py`) runs Semgrep through
`core.sandbox.run`. On Windows that name is bound to `core/sandbox/_windows_run.py`
(a `subprocess.CompletedProcess`-compatible wrapper over `WindowsProcess`), so
Semgrep runs **inside a Job Object** — no scanner changes, no scattered OS checks.
POSIX-only kwargs the scanner passes (`target`, `tool_paths`, `block_network`, …)
are accepted and ignored; the Job Object provides the isolation. The result
carries a `sandbox_info` dict (`backend: job-object`, `degraded: true`) for
callers that read it. Semgrep itself runs natively on Windows (1.170+).

## Relationship to the existing sandbox package

`core/sandbox/__init__.py` eagerly imports the POSIX kernel-sandbox internals
(`preexec` → `resource`). A single guarded import in `preexec.py`
(`try: import resource`) lets `import core.sandbox` succeed on Windows without
changing any Linux code path. The new `base.py`/`windows.py`/`linux.py`/`macos.py`
files are additive and self-contained.

## Encoding

UTF-8 is forced everywhere (`core.platform.force_utf8_stdio()` at the CLI entry;
`PYTHONUTF8`/`PYTHONIOENCODING` injected into spawned children by
`RaptorConfig.get_safe_env()`). cp932 is never used.

## Adding a new OS backend

1. Add `<pkg>/<os>.py` implementing the `base.py` contract.
2. Add a branch to the `<pkg>/__init__.py` factory.
3. Add capability reporting for `doctor`.

No business-logic files change.

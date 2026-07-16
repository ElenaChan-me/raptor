# Phase 1 — OS-Dependency Inventory (Windows port analysis)

Analysis of the RAPTOR codebase (2063 Python files, ~656k LoC) to locate every
OS-dependent surface that blocks native Windows execution. **No code is changed
in this phase** — this is the map that Phase 2 (abstraction) and Phase 3/4
(Windows implementation) will work from.

Goal: run RAPTOR natively on Windows (Python only, no WSL/Docker/Cygwin) while
keeping Linux and macOS fully working. Additions only; no deletions of Linux code.

## How the code already handles multi-OS

RAPTOR is **not** single-OS today — it already supports Linux **and** macOS and
carries a partial abstraction we should extend rather than replace:

- Per-OS spawn backends as separate files, dispatched at runtime:
  `core/sandbox/_spawn.py` (Linux), `core/sandbox/_macos_spawn.py` (macOS).
- Runtime dispatch via `sys.platform == "darwin"` branches in
  `core/sandbox/context.py` (e.g. lines 85, 771, 786, 799).
- Capability/feature reporting already exists (`unavailable_features` set in
  `core/startup/init.py`, "unavailable reason" tests such as
  `core/sandbox/tests/test_mount_unavailable_reason.py`,
  `test_audit_degraded_marker.py`). This is the hook a degraded-but-honest
  Windows sandbox plugs into.
- Small self-contained platform probes already exist as a model to copy:
  `packages/frida/platform.py` (`detect_host()` → `HostInfo`),
  `packages/sca/platform_matrix/matrix.py`.

**Conclusion:** Windows should be added as a third backend + a small central
platform layer, following the existing macOS precedent. There is no need for a
rewrite, and OS branches should not be scattered further — they belong behind
the abstraction (Phase 2).

## Severity legend

- 🔴 **Blocker** — import-time or startup crash; nothing runs on Windows.
- 🟠 **Feature-gating** — a whole mode/feature is Linux-only (sandbox isolation).
- 🟡 **Portability** — works with a small shim (locking, paths, perms).
- 🟢 **Cosmetic/robustness** — encoding, log formatting.

---

## A. Linux-only stdlib modules 🔴 / 🟡

These modules do not exist in CPython on Windows; a top-level `import` crashes the
whole process.

| Module | Representative sites | Impact |
|--------|----------------------|--------|
| `resource` | `core/sandbox/preexec.py:17` (**module-top → 🔴 crashes `scan`/`agentic`**), `core/sandbox/_spawn.py:240,1330`, `_macos_spawn.py:360`, `_landlock_audit.py:448` | rlimits |
| `fcntl` | `core/annotations/storage.py:47`, `core/coverage/store.py:46`, `core/coverage/record.py:308`, `core/inventory/__init__.py:126`, `core/inventory/reach_verdict_log.py:46`, `core/llm/scorecard/scorecard.py:50`, `core/sandbox/_proxy_bridge.py:13`, `core/sandbox/netns_coordinator.py:64`, `core/sandbox/context.py:238` | advisory file locking 🟡 |
| `pwd` | `core/build/toolchain.py:204` (home-dir resolution; already has a fallback intent) | 🟡 |
| `grp` | (paired with `pwd` in a few spots) | 🟡 |
| `termios` | test-only so far (`core/sandbox/tests/test_audit_filter.py`) | 🟢 |
| `pty` / `tty` | interactive PTY paths | 🟡 |

Note: several of these are already imported lazily / guarded (e.g.
`core/annotations/storage.py:47` `import fcntl  # POSIX`,
`core/coverage/record.py:308` `import fcntl as _fcntl` inside a function). Those
are the easy wins — they only need a Windows branch at the guard.

## B. Process / UID / GID primitives 🔴 / 🟠

Unix process-model calls with no Windows equivalent.

- `os.getuid` / `os.geteuid` / `os.getgid` / `os.getegid`:
  - `core/startup/init.py:381` `if os.getuid() == 0` — **🔴 crashes `doctor`** (first blocker hit at runtime).
  - `core/startup/init.py:101`, `core/inventory/_reach_cache.py:236,240` (file-owner check),
    `core/llm/dispatcher/server.py:327`, `core/run/safe_io.py:85`,
    `core/sandbox/_spawn.py:394,1107,1450,1451`, `core/sandbox/netns_coordinator.py:112,113`,
    `packages/describe/package_manager.py:83` (root check before `sudo`).
- `os.fork`, `os.setsid`, `os.killpg`, `os.getpgid`:
  - `core/sandbox/_spawn.py` (929, 1035, 1224, 1278, 1490), `_landlock_audit.py` (329, 379, 442),
    `core/sandbox/probes.py:345`, `landlock.py:139`, `seccomp.py:267`, `ptrace_probe.py:189`.
  - `packages/static-analysis/scanner.py:1341` `os.killpg(os.getpgid(pid), SIGKILL)` — process-group kill on scanner timeout (portable alternative needed 🟠).
- `os.unshare` (namespaces): `core/sandbox/_spawn.py` — Linux-only, no Windows analogue (🟠).

## C. Kernel-level sandbox 🟠 (the hard part)

`core/sandbox/` is a full Linux-kernel isolation stack. None of these primitives
exist on Windows:

- **Landlock LSM** — `core/sandbox/landlock.py`, `_landlock_audit.py`.
- **seccomp-bpf** — `core/sandbox/seccomp.py`.
- **Namespaces** (user/mount/net/pid) via `unshare`/`CLONE_NEW*` —
  `core/sandbox/_spawn.py`, `mount_ns.py`, `mount.py`, `netns_coordinator.py`,
  `probes.py`.
- **ptrace** syscall tracing — `core/sandbox/tracer.py`, `ptrace_probe.py`,
  `_landlock_audit.py`.
- **`/proc`, `/sys` introspection**, `prctl`, `PR_SET_NO_NEW_PRIVS`, `CAP_*`.

This is what actually isolates untrusted build/exploit/fuzz execution. Windows has
*different* primitives (Job Objects, Restricted Tokens, AppContainer/low-integrity,
WFP for network) — a faithful port is a large, separate effort.

**Recommended Phase-2/3 posture:** a `_windows_spawn.py` backend providing a
**degraded sandbox** — plain `subprocess` execution with the isolation that *is*
cheaply available on Windows (Job Object for process-tree kill + memory/CPU caps,
new-process-group) — and honest capability reporting through the existing
`unavailable_features` / degraded-marker mechanism, so operators see reduced
isolation instead of a false sense of safety. Full AppContainer isolation is a
later milestone, not a Phase-3 requirement.

## D. Signals 🟡

- `signal.SIGKILL` (`packages/static-analysis/scanner.py:1341`, sandbox) — on
  Windows `SIGKILL` is absent; use `SIGTERM`/`TerminateProcess`/Job-Object kill.
- `signal.SIGCHLD`, `SIGUSR1/2`, `SIGHUP`, `SIGWINCH`, `signal.alarm` — Unix-only.
- `start_new_session=True` (`raptor_agentic.py:512,1966,2020`,
  `core/sandbox/context.py`, `packages/exploit_feasibility/context.py:1276`) —
  accepted on Windows by CPython (maps to a new process group), so mostly OK, but
  the **`preexec_fn=`** paired with it (`core/sandbox/context.py:1331-1338`,
  `landlock.py`, `seccomp.py`) is **Unix-only** and must be gated.

## E. Linux filesystem paths 🟡

Hardcoded POSIX paths (should route through the platform layer / `pathlib`):

- `/dev/null` for git env isolation: `raptor_agentic.py:1576-1577`,
  `core/config/__init__.py:654-655` (`GIT_CONFIG_GLOBAL=/dev/null`). On Windows use
  `os.devnull` (`NUL`).
- **cgroup v2** CPU-quota detection: `core/tuning/__init__.py:122,136,137`
  (`/sys/fs/cgroup/cpu.max`, `cpu.cfs_quota_us`) — Linux container tuning; Windows
  needs a fallback to `os.cpu_count()` (🟡, non-fatal if guarded).
- `/proc/...` reads: `packages/frida/platform.py:73` (ptrace_scope; already
  `os.path.exists`-guarded 🟢), `.devcontainer/test_devcontainer.py` (test).
- Test fixtures using `/etc/passwd`, `/usr/bin/...` — test-only, low priority.

## F. subprocess / shell 🟡

- `shell=True`: almost entirely **test fixtures** and the sandbox's own *rejection*
  logic (`core/sandbox/context.py:1281-1291` rejects `shell=True` by design). Not a
  Windows blocker, but any real `shell=True` must be audited for `cmd.exe` vs `sh`.
- `preexec_fn=`: Unix-only (see D) — the main subprocess portability issue.
- External Unix tools invoked via subprocess (`sudo`, `chmod`, `uname`, `ln`,
  `readelf`, `nm`, `objdump`, etc.) — concentrated in `packages/sca`,
  `packages/binary_analysis`, `packages/describe`. Most are feature-specific and can
  be gated/skipped on Windows initially.

## G. Advisory file locking (`fcntl`) 🟡

Cross-process file locks use `fcntl.flock`/`lockf`:
`core/coverage/store.py`, `core/coverage/record.py`, `core/annotations/storage.py`,
`core/inventory/reach_verdict_log.py`, `core/inventory/__init__.py`,
`core/llm/scorecard/scorecard.py`. Windows equivalent: `msvcrt.locking` or the
`portalocker`/`filelock` pattern — a clean single shim (`platform/filelock.py`).

## H. Permissions / stat 🟡

- `os.chmod`, `os.access`, `os.umask`, `stat.S_*`, `os.symlink`,
  `st_uid` ownership checks (`core/startup/init.py` "tighten perms",
  `core/inventory/_reach_cache.py`). POSIX-mode bits are largely inert on Windows;
  ownership checks need `getpass.getuser()`/SID or to be skipped.

## I. Encoding 🟢 (already observed at runtime)

RAPTOR prints Unicode (`✗`, `✓`, box chars) and defaults to the console codepage;
on a Japanese Windows host this raises `UnicodeEncodeError: 'cp932' codec...`
(seen in `doctor`). Fix: force UTF-8 for stdio (`PYTHONUTF8=1` /
`sys.stdout.reconfigure(encoding="utf-8")`) — the GUI already sets `PYTHONUTF8=1`,
but the CLI should be self-sufficient.

---

## Immediate runtime blockers (ordered)

Observed by actually running the venv Python on Windows:

1. `core/startup/init.py:381` `os.getuid()` → `doctor` crashes (`AttributeError`).
2. `core/sandbox/preexec.py:17` `import resource` (module top) → `scan`/`agentic`
   crash (`ModuleNotFoundError: No module named 'resource'`).
3. cp932 `UnicodeEncodeError` when printing status glyphs.

Fixing #1–#3 is the smallest change that gets *some* mode (`doctor`, then `scan`
in degraded mode) running natively.

## Hotspot ranking (where the work is)

1. `core/sandbox/**` — ~90% of the hard OS coupling (Categories B, C, D). Needs a
   Windows backend + capability gating.
2. `core/startup/init.py` — startup/doctor UID + env checks (Category B, blocker #1).
3. `core/tuning/__init__.py` — cgroup CPU detection (Category E).
4. `core/coverage`, `core/annotations`, `core/inventory` — `fcntl` locking (G).
5. `core/build/toolchain.py` — `pwd`/`grp` home resolution (A).
6. `core/config/__init__.py`, `raptor_agentic.py` — `/dev/null` git env (E).
7. `packages/**` — feature-specific external tools; gate per feature (F).

## Proposed Phase-2 abstraction (for approval before coding)

Follow the existing macOS precedent; keep OS branches out of business logic.

```
core/platform/
    __init__.py     # detect(): "linux" | "macos" | "windows"; exports the active impl
    base.py         # ABC: getuid(), user_name(), file_lock(), devnull(), rlimits(),
                    #      cpu_quota(), spawn_backend(), sandbox_capabilities()
    linux.py        # thin wrappers over today's behaviour (no behaviour change)
    macos.py        # existing darwin specifics
    windows.py      # Windows implementations (getpass, msvcrt.locking, NUL, Job Object)
```

- `core/sandbox/` gains `_windows_spawn.py` and a `sys.platform == "win32"` arm in
  `context.py`'s existing backend dispatch (mirroring the `darwin` arm).
- Linux/macOS code paths are **untouched**; Windows is purely additive.
- All Windows gaps are surfaced through the existing `unavailable_features` /
  degraded-marker channel so `doctor` reports them.

This keeps the upstream diff minimal and upstream-mergeable (PR-friendly).
```

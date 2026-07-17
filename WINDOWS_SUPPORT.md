# Windows Support

RAPTOR targets Linux and macOS today. This fork adds **native Windows** support
(Python only — no WSL, Docker, Cygwin, or Git-Bash) as an additive layer, without
removing or breaking the Linux/macOS code paths.

Status is tracked per phase. This document is updated at the end of each phase.

## Support status

| Area | Linux | macOS | Windows |
|------|:-----:|:-----:|:-------:|
| `doctor` (text) | ✅ | ✅ | ✅ exits 0 |
| `doctor --json` (GUI report) | ✅ | ✅ | ✅ |
| `scan` full run (Semgrep → JSON + SARIF, exit codes) | ✅ | ✅ | ✅ |
| `sca` full run (deps → findings.json / SBOM / SARIF) | ✅ | ✅ | ✅ |
| `agentic` full run (scan + SCA + dedup + analysis) | ✅ | ✅ | ✅ |
| `agentic --validate` (validation pipeline) | ✅ | ✅ | ✅ |
| `web` scan | ✅ | ✅ | ✅ |
| CodeQL analysis (`--codeql`) | ✅ | ✅ | 🚧 next |
| LLM analysis in `agentic` (needs API key) | ✅ | ✅ | ✅ (key-gated, as Linux) |
| Level-1 sandbox (Job Object) | n/a | n/a | ✅ |
| Kernel sandbox isolation | ✅ (Landlock/seccomp/ns) | ⚠️ partial (Seatbelt) | ❌ Level 2 (future) |
| UTF-8 stdio (no cp932) | ✅ | ✅ | ✅ |

Legend: ✅ working · ⚠️ partial · 🚧 in progress · ❌ not available.

## Architecture (OS abstraction)

Windows support is additive and isolated behind responsibility-scoped layers so
common code never branches on the OS:

```
core/platform/    user identity, admin/root, integrity level, UTF-8, devnull
core/process/     managed process: start/wait/cancel/timeout/exit + WindowsProcess (Job Object)
core/filesystem/  home/temp/app-data/cache, exec bit, long paths (pathlib)
core/sandbox/     base.py + windows.py/linux.py/macos.py — Level-1 cross-platform sandbox
```

Each package has `base.py` + `linux.py` / `macos.py` / `windows.py` and a factory
that selects the backend lazily (`get_platform()`, `get_process_class()`,
`get_filesystem()`, `get_level1_sandbox()`). No `if os.name`/`platform.system()`
scattered through business logic.

## Level-1 sandbox (Windows)

Untrusted commands run inside a Windows **Job Object**
(`core/sandbox/windows.py` → `core/process/windows.py`, via `pywin32`):

* process-tree containment + forced tree kill (`TerminateJobObject` /
  `KILL_ON_JOB_CLOSE`);
* memory cap (`JOB_OBJECT_LIMIT_JOB_MEMORY`);
* CPU-time cap (`JOB_OBJECT_LIMIT_JOB_TIME`, best effort);
* wall-clock timeout.

Reported by `doctor --json`:

```json
{
  "platform": "Windows",
  "sandbox": {
    "available": true, "level": "Basic", "jobObject": true,
    "memoryLimit": true, "cpuLimit": true,
    "restrictedToken": false, "appContainer": false
  }
}
```

**This is Level 1** — no Restricted Token / AppContainer / Low-Integrity / WDAC /
Hyper-V isolation. Do not run untrusted targets on Windows expecting Linux-grade
containment. Those are Level 2 (future).

## `scan` on Windows

`raptor.py scan` runs to completion natively and produces Linux-equivalent
artifacts:

- **Semgrep** (1.170+) runs natively on Windows and is executed **inside the
  Level-1 Job Object sandbox** (`core.sandbox.run` dispatches to the Windows
  Job Object backend; namespaces/Landlock are POSIX-only).
- **JSON** metrics and **SARIF 2.1.0** (`combined.sarif`) are generated
  identically to Linux (same scanner code path).
- **Exit codes** are the shared scanner's (`0` success, `4` all-Semgrep-failed),
  so they match Linux.
- Semgrep must be on `PATH` (same requirement as Linux). CodeQL is separate
  (`--no-codeql` for a Semgrep-only scan).

## All CLI modes on Windows

Every CLI mode runs through the same Windows execution base (Platform / Process /
Filesystem / Sandbox). Child processes are spawned under the **Job Object**
(`core.sandbox.run` → Windows backend), output is UTF-8, and exit codes come from
the shared mode handlers, so they match Linux.

- `scan`, `sca`, `web` run out of the box.
- `agentic` (and `agentic --validate`) complete after routing the child
  interpreter and temp-dir cleanup through the platform/filesystem layers and
  guarding a few POSIX-only calls (`O_NOFOLLOW`, `fcntl`).
- `validate` is **not** a `raptor.py` mode (RAPTOR itself says so); the validation
  pipeline runs via `agentic --validate`.
- The credential-isolation dispatcher uses Unix domain sockets on Linux; on
  Windows it falls back to **env-direct** credential propagation (the tool's own
  built-in fallback). A named-pipe/TCP-loopback dispatcher is future work.

### Residual POSIX dependencies (not hit by the CLI modes on Windows)

- `core/sandbox/netns_coordinator.py`, `_proxy_bridge.py` — `fcntl` for the Linux
  network-namespace proxy; only imported on the Linux sandbox path.
- `socket.AF_UNIX` credential dispatcher — env-direct fallback active on Windows.

## Phase progress

- **Phase 1 — Analysis (done).**
  [`docs/windows/PHASE1_OS_DEPENDENCY_INVENTORY.md`](docs/windows/PHASE1_OS_DEPENDENCY_INVENTORY.md).
- **Phase 2 — OS abstraction + Level-1 sandbox + doctor (done).** `core/platform`,
  `core/process` (Job Object), `core/filesystem`, `core/sandbox` Level-1; `doctor`
  runs natively (exit 0) with `--json`; `scan` launches; UTF-8 forced everywhere.
- **Phase 3 — all CLI modes (done).** `scan`/`sca`/`web`/`agentic` run to
  completion via the Job Object; guarded remaining POSIX-only calls.
- **Phase 4 — Linux parity + PR prep (done).** Parity harness
  (`test/windows_parity/`), determinism proof, and
  [`docs/windows/COMPATIBILITY_REPORT.md`](docs/windows/COMPATIBILITY_REPORT.md).
- Next — CodeQL on Windows, named-pipe credential dispatcher, Level-2 isolation.

## Known issues (native Windows, current)

- Full `scan`/`sca`/`agentic` execution is not yet wired to the Level-1 sandbox
  (the scanner *launches*; end-to-end Semgrep-under-sandbox is Phase 3).
- The kernel-sandbox modules (`context.py`, `landlock.py`, …) remain POSIX-only;
  `core.sandbox` imports on Windows but those specific backends are inert.

## Limitations & design constraints

- Windows support is **additive**: no Linux/macOS code deleted; OS branches live
  behind `core/platform` etc., not scattered inline.
- UTF-8 is forced for all stdio (parent and spawned children); cp932 is never used.
- All paths go through `pathlib` / the filesystem layer.
- Diffs kept minimal to remain upstream-mergeable; uses `pywin32` (not raw ctypes).

## Future work (Level 2+)

- Restricted Token / AppContainer / Low-Integrity isolation toward Linux parity.
- Full Windows execution path for all scan modes.
- CI matrix (GitHub Actions) running the suite on Ubuntu **and** Windows.

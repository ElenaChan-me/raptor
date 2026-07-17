# Changelog

Notable changes to this fork. The base RAPTOR version is unchanged
(`RaptorConfig.VERSION`); the fork marker uses SemVer build metadata so
compatibility is explicit: `3.0.0+windows.1`.

## [3.0.0+windows.4] — Linux parity verification + PR prep

No behaviour change. Adds the parity harness and evidence for the Draft PR.

### Added
- `test/windows_parity/` — sample repos (clean / vulns / SCA) and
  `parity_compare.py` (normalised, order-independent SARIF comparison with
  documented environment-field exclusions).
- `docs/windows/COMPATIBILITY_REPORT.md` — Windows results, determinism proof,
  parity method, difference classification, performance.
- CI `modes` job prints a cross-OS parity fingerprint (Ubuntu + Windows) and runs
  `scan`/`sca`/`agentic` on the committed samples.

### Verified (Windows)
- Sample B: 6 deterministic findings; two runs → identical `sha256` (100% match).
- Sample A: 0 findings. SCA Sample C: 28 findings (3 critical/5 high/19 med/1 low).
- SARIF 2.1.0 structurally valid; `doctor --json` validates against its schema.

## [3.0.0+windows.3] — all CLI modes on Windows

`sca`, `web` and `agentic` (incl. `agentic --validate`) now run to completion on
Windows, alongside `scan`. All modes spawn children under the Job Object and
produce Linux-equivalent JSON/artifacts and exit codes.

### Added
- `core/platform` `python_executable()` (POSIX `python3` / Windows interpreter).
- `core/filesystem` `remove_tree()` (Windows clears read-only git objects).
- CI: `sca` and `agentic` end-to-end parity steps (Ubuntu + Windows).
- Tests for `python_executable()` and `remove_tree()`.

### Fixed (Windows only; POSIX unchanged)
- `raptor_agentic.py` — spawn the child interpreter via the platform layer
  (`"python3"` is not a Windows command → exit 9009) and clean git temp dirs via
  the filesystem layer (`WinError 5` on read-only git objects).
- `core/inventory/{builder,_reach_cache,reach_verdict_log}.py` — guard
  `O_NOFOLLOW` / `fcntl` (POSIX-only).
- `core/llm/scorecard/scorecard.py` — guard `fcntl` import + flock (lock-free on
  Windows).

### Notes
- `validate` is not a `raptor.py` mode; the pipeline runs via `agentic --validate`.
- CodeQL and a named-pipe credential dispatcher remain future work.

## [3.0.0+windows.2] — native Windows `scan`

`raptor.py scan` now runs to completion on Windows, producing Linux-equivalent
JSON + SARIF and exit codes. Semgrep runs inside the Level-1 Job Object sandbox.

### Added
- `core/sandbox/_windows_run.py` — Windows `run()` backed by the Job Object;
  `core.sandbox.run` dispatches to it on Windows.
- `core/platform` `total_ram_mb()` (POSIX sysconf / Windows GlobalMemoryStatusEx).
- CI `scan` job (Ubuntu + Windows): a real Semgrep scan must exit 0 with SARIF.
- Unit tests for the Windows sandbox `run()`.

### Fixed (Windows only; POSIX unchanged)
- `core/run/safe_io.py` — skip POSIX ownership/mode checks where there is no
  POSIX uid (`os.geteuid` is POSIX-only).
- `core/hash/__init__.py` — `getattr(os, "O_NOFOLLOW", 0)` fallback (like the
  existing `O_CLOEXEC` handling).
- `core/tuning/__init__.py` — RAM detection via the platform layer (`os.sysconf`
  is POSIX-only).

## [3.0.0+windows.1] — native Windows support

Additive Windows support. **No Linux/macOS behaviour changed**; existing CLI
options are unchanged.

### Added
- `core/platform/` — OS abstraction: user identity, admin/root detection,
  Windows integrity level, UTF-8 forcing, null device.
- `core/process/` — managed process (start/wait/cancel/timeout/exit, UTF-8),
  with a Windows **Job Object** backend (process-tree kill, memory cap, CPU-time
  cap) and a POSIX process-group backend.
- `core/filesystem/` — home/temp/app-data/cache dirs, executable bit, Windows
  long-path handling (`pathlib`).
- `core/sandbox/` — Level-1 cross-platform sandbox (`base.py` + `windows.py` /
  `linux.py` / `macos.py`) with machine-readable `SandboxCapabilities`.
- `doctor --json` — GUI-facing report (platform, version, supported/unsupported
  features, sandbox), plus a Windows platform section in the text output.
  JSON Schema: `docs/json-schema/doctor.schema.json`.
- CI: `.github/workflows/windows-support.yml` (Ubuntu + Windows × Python
  3.10–3.13: smoke commands, py_compile, pytest, ruff, black, mypy).
- Docs: `WINDOWS_SUPPORT.md`, `docs/windows/{ARCHITECTURE,MIGRATION,PHASE1_OS_DEPENDENCY_INVENTORY}.md`.
- Windows unit tests for platform/process/filesystem/sandbox/doctor/env.

### Fixed (Windows only; POSIX unchanged)
- `core/sandbox/preexec.py` — guard POSIX `import resource` so `core.sandbox`
  imports on Windows.
- `core/startup/init.py` — route root check through the platform layer
  (`os.getuid` is POSIX-only), use `shutil.disk_usage` instead of `os.statvfs`,
  no-op POSIX permission tightening on Windows, report the Job Object sandbox.
- `core/config/__init__.py` — allowlist Windows-essential env vars (SystemRoot,
  etc.) so child interpreters initialise; force child UTF-8. Unblocks `scan`.
- `raptor.py` — force UTF-8 stdio at entry (no cp932 crashes).

### Not included (Level 2, future)
- Restricted Token / AppContainer / Low-Integrity / WDAC / Hyper-V isolation.
- Full Windows execution wiring for `scan` / `sca` / `agentic` (they *launch*;
  end-to-end runs are the next phase).

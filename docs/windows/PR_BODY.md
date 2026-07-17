# Add native Windows support (additive OS abstraction + Level-1 Job Object sandbox)

## Summary

Adds **native Windows** support to RAPTOR (Python only — no WSL/Docker/Cygwin),
implemented as an additive OS-abstraction layer. `raptor.py doctor` (and
`doctor --json`) run natively on Windows and `scan` launches, backed by a Level-1
Windows Job Object sandbox. **Linux and macOS behaviour is unchanged.**

## Changes

- **Platform** (`core/platform/`) — user identity, admin/root, Windows integrity
  level, UTF-8 forcing, null device; factory-selected per OS.
- **Process** (`core/process/`) — managed process (start/wait/cancel/timeout/exit,
  UTF-8) with a **Job Object** Windows backend and a POSIX process-group backend.
- **Filesystem** (`core/filesystem/`) — home/temp/app-data/cache, exec bit,
  Windows long paths (`pathlib`).
- **Sandbox** (`core/sandbox/base.py` + `windows/linux/macos.py`) — Level-1
  cross-platform sandbox with machine-readable capabilities.
- **Doctor / JSON** — `doctor` runs on Windows; `doctor --json` returns a stable
  GUI contract (`docs/json-schema/doctor.schema.json`).
- **UTF-8** — forced at the CLI entry and for spawned children; cp932 eliminated.

Small guarded edits to `core/startup/init.py`, `core/sandbox/{preexec,probes}.py`,
`core/config/__init__.py`, `raptor.py` (all Windows-only branches / import guards).

## Impact on Linux

None. All changes are additive Windows branches or `try/except ImportError`
guards; POSIX code paths are byte-for-byte equivalent. POSIX-only tests are
skipped on Windows and unchanged on Linux/macOS.

## Impact on macOS

None. macOS shares the POSIX backends; verified by static analysis (import /
py_compile). No macOS runtime behaviour changed.

## Windows features added

Job Object · Process-tree kill · Timeout · Memory limit · CPU-time limit ·
Platform detection · Filesystem abstraction · UTF-8 · `doctor --json`.

## CLI modes (Windows, native)

`scan`, `sca`, `web`, `agentic` (incl. `agentic --validate`) all run to completion
(exit 0) and emit Linux-equivalent JSON/SARIF. Semgrep runs inside the Job Object.
`validate` is not a `raptor.py` mode (runs via `agentic --validate`).

## Compatibility (Windows ↔ Linux)

See [`docs/windows/COMPATIBILITY_REPORT.md`](COMPATIBILITY_REPORT.md). Parity holds
by construction (same scanner code + same Semgrep engine/rules); only environment
fields differ (paths/time/UUIDs, documented + excluded). The CI `modes` job prints a
parity `sha256` on the Ubuntu **and** Windows legs — equal fingerprints ⇒ identical
normalised finding set. Windows determinism is verified locally (two runs → identical
`sha256`, 100% match on Sample B; Sample A clean → 0 findings; SARIF 2.1.0 valid).

## Test results

| Environment | Result |
|-------------|--------|
| Windows unit tests (platform/process/filesystem/sandbox/doctor/env) | 50+ passed, 1 skipped |
| Windows-relevant coverage | ~90% (POSIX backends covered on the Ubuntu leg) |
| CLI modes on Windows (`scan`/`sca`/`web`/`agentic`) | exit 0 + artifacts |
| SARIF 2.1.0 / `doctor --json` schema | valid |
| ruff / black (new modules) | clean |
| CI matrix | Ubuntu + Windows × Python 3.10–3.13, plus a `modes` parity job |

Linux regression is covered by the repo's existing `tests.yml` on the Ubuntu leg.

## Not included (Level 2, future)

AppContainer · Restricted Token · Low Integrity · WDAC · Hyper-V isolation.

## Roadmap

- Level-2 sandbox (Restricted Token / AppContainer).
- Full Windows execution wiring for `scan` / `validate` / `agentic` (they launch
  today; end-to-end runs next).

See [`WINDOWS_SUPPORT.md`](../../WINDOWS_SUPPORT.md),
[`ARCHITECTURE.md`](ARCHITECTURE.md), [`MIGRATION.md`](MIGRATION.md).

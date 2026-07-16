# Windows Support

RAPTOR targets Linux and macOS today. This fork adds **native Windows** support
(Python only — no WSL, Docker, Cygwin, or Git-Bash) as an additive layer, without
removing or breaking the Linux/macOS code paths.

Status is tracked per phase. This document is updated at the end of each phase.

## Support status

| Area | Linux | macOS | Windows |
|------|:-----:|:-----:|:-------:|
| CLI parsing / help / JSON / SARIF output | ✅ | ✅ | ⏳ planned |
| `doctor` | ✅ | ✅ | 🚧 blocked by `os.getuid` (Phase 3) |
| `scan` (Semgrep static analysis) | ✅ | ✅ | 🚧 blocked by `import resource` (Phase 3) |
| `sca` (dependency analysis) | ✅ | ✅ | ⏳ planned |
| `agentic` / `validate` | ✅ | ✅ | ⏳ planned |
| `web` | ✅ | ✅ | ⏳ planned |
| Kernel sandbox isolation | ✅ (Landlock/seccomp/ns) | ⚠️ partial (Seatbelt) | ❌ degraded (see below) |

Legend: ✅ working · ⚠️ partial · 🚧 in progress · ⏳ planned · ❌ not available.

## Phase progress

- **Phase 1 — Analysis (done).** Full OS-dependency inventory:
  [`docs/windows/PHASE1_OS_DEPENDENCY_INVENTORY.md`](docs/windows/PHASE1_OS_DEPENDENCY_INVENTORY.md).
- Phase 2 — OS abstraction layer (`core/platform/`). *pending approval.*
- Phase 3 — Windows implementations of `resource`/`pwd`/`fcntl`/`getuid`/paths.
- Phase 4 — Windows-native replacements (psutil/getpass/msvcrt/Job Objects).

## Not yet supported on Windows

- **Kernel-level sandbox isolation.** The Linux sandbox uses Landlock, seccomp-bpf,
  and user/mount/net/pid namespaces; macOS uses Seatbelt. Windows has none of these.
  The planned Windows backend runs untrusted code in a **degraded sandbox** (plain
  subprocess + Job Object for process-tree kill and memory/CPU caps) and reports the
  reduced isolation honestly via the existing capability channel. **Do not run
  untrusted targets on Windows expecting Linux-grade containment.**
- Namespace/ptrace-based probes, mount-namespace filesystem masking, netns proxy
  enforcement.
- Feature paths that shell out to Unix-only tools (`readelf`, `nm`, `objdump`,
  `sudo`, …) — gated off on Windows until per-feature Windows equivalents land.

## Known issues (native Windows, current)

1. `doctor` aborts: `AttributeError: module 'os' has no attribute 'getuid'`
   (`core/startup/init.py:381`).
2. `scan`/`agentic` abort at import: `ModuleNotFoundError: No module named 'resource'`
   (`core/sandbox/preexec.py:17`).
3. `UnicodeEncodeError: 'cp932' codec ...` when printing status glyphs on a
   Japanese Windows console (stdio not forced to UTF-8).

## Limitations & design constraints

- Windows support is **additive**: no Linux/macOS code is deleted; OS branches live
  behind `core/platform/` and the sandbox backend dispatch, not scattered inline.
- UTF-8 is forced for all stdio/log output on every OS; cp932 is never used.
- All paths go through `pathlib` / the platform layer — no hardcoded POSIX paths.
- Diffs are kept minimal to remain upstream-mergeable.

## Future work

- AppContainer / low-integrity / Restricted-Token isolation to raise the Windows
  sandbox from "degraded" toward Linux parity.
- GUI machine-facing CLI flags (`--json`, `--progress`, `--quiet`, `--machine`) for
  RAPTOR Studio integration.
- CI matrix (GitHub Actions) running the suite on Ubuntu **and** Windows.

# Windows Support — Migration Guide

For contributors touching OS-dependent code. When you hit a POSIX-only API,
route it through the abstraction instead of adding an inline `if os.name` branch.
This keeps the Windows port working and the diff reviewable.

## Patterns

| POSIX-only construct | Portable replacement |
|----------------------|----------------------|
| `os.getuid()` / `os.geteuid() == 0` | `core.platform.get_platform().user_id()` / `.is_admin()` |
| `pwd.getpwuid(...).pw_name`, `os.getlogin()` | `get_platform().user_name()` |
| `os.statvfs(p).f_bavail * f_frsize` | `shutil.disk_usage(p).free` |
| `"/dev/null"` | `get_platform().devnull()` (or `os.devnull`) |
| Home / temp / config dirs | `core.filesystem.get_filesystem()` |
| `subprocess` + `preexec_fn` + `os.killpg` | `core.process.run(...)` / `get_process_class()` |
| Sandboxed subprocess execution | `core.sandbox.base.get_level1_sandbox().run(...)` |
| `import resource` / `fcntl` at module top | guard: `try: import resource\nexcept ImportError: resource = None` |
| Printing `✓`/`✗` to the console | ensure `force_utf8_stdio()` ran (CLI entry does this) |

## Rules

1. **Additive only.** Do not delete or rewrite the Linux/macOS path. Windows is a
   new branch behind a factory, or a guarded import.
2. **No scattered OS checks.** If you find yourself writing `platform.system()`
   in business logic, move the decision into the relevant `core/<pkg>` backend.
3. **Guard, don't remove, POSIX imports.** A top-level `import resource` breaks
   Windows at import time. Wrap it; the POSIX call sites are only reached on POSIX.
4. **POSIX-only tests** get `@unittest.skipIf(sys.platform == "win32", ...)` (or
   the pytest equivalent) — they must still run and pass on Linux/macOS.
5. **UTF-8 always.** Never rely on the console default codepage; never emit cp932.

## Example (before → after)

```python
# before — crashes on Windows (no os.getuid)
if os.getuid() == 0:
    warn("running as root")

# after — portable
from core.platform import get_platform
if get_platform().is_admin():
    warn("running as root/administrator")
```

## Where the Windows-specific code lives

All of it is under `core/platform`, `core/process`, `core/filesystem`,
`core/sandbox/{base,windows,linux,macos}.py`, plus small guarded edits in
`core/startup/init.py`, `core/startup/doctor.py`, `core/sandbox/probes.py`,
`core/sandbox/preexec.py`, `core/config/__init__.py`, and `raptor.py`. See
[`ARCHITECTURE.md`](ARCHITECTURE.md) and
[`PHASE1_OS_DEPENDENCY_INVENTORY.md`](PHASE1_OS_DEPENDENCY_INVENTORY.md).

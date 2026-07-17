# Windows ↔ Linux parity harness

Fixtures and tooling to prove the Windows port returns the **same analysis
results** as Linux — the substantive finding fields, with environment-specific
fields excluded.

## Samples

| Sample | Purpose | Mode |
|--------|---------|------|
| `samples/sample_a_clean` | clean project (empty finding set) | `scan` |
| `samples/sample_b_vulns` | eval/exec/shell/pickle/yaml/SQLi/path-traversal | `scan` |
| `samples/sample_c_sca` | vulnerable pinned deps | `sca` |
| (Sample D — web) | any URL, e.g. `http://example.com` | `web` |
| (Sample E — large) | any large repo; performance only | `scan` |

## Why parity holds by construction

Windows and Linux run the **same scanner code** and the **same Semgrep engine +
rules** (pinned version). A finding (ruleId, message, line, severity) is a
function of *(rules, file bytes)* — not the OS. So the finding **set** is
identical across OSes; only environment fields differ.

## Comparison method (`parity_compare.py`)

`normalize()` reduces a SARIF file to a canonical, order-independent finding set,
**excluding** fields that legitimately differ by environment:

Excluded (documented, not a mismatch):
- `artifactLocation.uri` → **basename only** (drive letters, `\` vs `/`, absolute
  prefixes, and temp-clone dirs differ by OS).
- timestamps, run/tool GUIDs, `invocation.workingDirectory`, temp dir names.
- result ordering (findings are compared as a set).

Kept (must match): `ruleId`, `level`, `message.text`, `region.startLine`.

Usage:

```bash
# Canonical fingerprint (+ sha256) of one SARIF file
python test/windows_parity/parity_compare.py fingerprint out/scan_.../combined.sarif

# Match rate between two SARIF files (e.g. Linux vs Windows)
python test/windows_parity/parity_compare.py compare linux.sarif windows.sarif
```

The CI `windows-support.yml` runs `scan` on the Ubuntu and Windows legs; the
fingerprints are directly comparable with this tool.

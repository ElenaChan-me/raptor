# Windows ↔ Linux Compatibility Report

Evidence that the Windows port returns the **same analysis results** as Linux.

## Scope & honesty note

This report was produced on a **Windows host**. RAPTOR's Linux support is unchanged
(additive-only port), so parity is argued from two facts and made **empirically
checkable** by the CI matrix and the parity tool:

1. Windows and Linux run the **same scanner code** and the **same Semgrep engine +
   pinned rules**. A finding — `ruleId`, `message`, `startLine`, severity — is a
   pure function of *(rules, file bytes)*, not the OS.
2. Only **environment fields** differ (absolute paths, `\` vs `/`, drive letters,
   temp-clone dirs, timestamps, UUIDs, PIDs, result ordering). These are excluded
   by the documented normalisation.

The **empirical cross-OS number** is produced by `windows-support.yml`: the `modes`
job runs the same scan on the Ubuntu and Windows legs and prints a parity
fingerprint (`sha256`) via `test/windows_parity/parity_compare.py`. Equal
fingerprints ⇒ identical normalised finding set ⇒ 100% parity. This host could not
run the Ubuntu leg locally; no Linux numbers are fabricated here.

## CI parity gate (`windows-support.yml` → `parity-check`)

The `modes` job runs the same `scan` on Ubuntu and Windows and uploads each leg's
`combined.sarif`. The `parity-check` job downloads both and runs
`parity_compare.py compare`, printing **PARITY PASS** or **PARITY FAILED** and
failing the workflow on any mismatch. The numbers below are filled **only** from an
actual CI run — do not populate from local/expected values.

```
Environment
  Ubuntu:  Findings: <from CI>   ExitCode: <from CI>
  Windows: Findings: <from CI>   ExitCode: <from CI>
Comparison
  Missing: <from CI>   Extra: <from CI>   Match: <from CI>%
```

Status: **pending first CI run** (this branch has not yet been pushed — see the
report at the end of this phase). No cross-OS match rate is asserted until CI runs.

## Method

- Fixtures: `test/windows_parity/samples/` (A clean, B vulns, C SCA).
- Same version, same options, same repo on both OSes.
- Comparison: `parity_compare.py normalize()` → canonical, order-independent finding
  set. **Excluded** (not a mismatch): `artifactLocation.uri` → basename, timestamps,
  run/tool GUIDs, `workingDirectory`, temp dirs, PIDs, ordering. **Kept**: `ruleId`,
  `level`, `message.text`, `startLine`.

## Windows results (measured on this host)

### scan — Sample B (intentional vulnerabilities)

6 findings, identical across two runs (determinism ⇒ the exclusion rules are correct):

| file | line | rule |
|------|-----:|------|
| vulns.py | 19 | eval-detected |
| vulns.py | 23 | exec-detected |
| vulns.py | 27 | subprocess-shell-true |
| vulns.py | 31 | avoid-pickle |
| vulns.py | 40 | formatted-sql-query |
| vulns.py | 40 | sqlalchemy-execute-raw-query |

- Parity fingerprint (both Windows runs): `sha256 28e13a4ccd1bb6ecae14db6580c31d9f72acefb64e1ac6a25aafff345d878ab9`
- Run 1 vs Run 2: **100.00% match** (common 6, only-A 0, only-B 0).

### scan — Sample A (clean)

0 findings (as expected).

### sca — Sample C (vulnerable deps)

28 finding entries (26 advisories + 2 hygiene): **3 critical / 5 high / 19 medium /
1 low**. Deterministic — a function of the pinned deps and OSV data, OS-independent.

### web / agentic

`web` and `agentic` (incl. `agentic --validate`) exit 0 and emit their reports.

### Format validity

- **SARIF 2.1.0**: structural validation PASS (`version`, `$schema`, `tool.driver`,
  each result has `ruleId`/`message`/`locations`).
- **JSON**: `doctor --json` validates against `docs/json-schema/doctor.schema.json`
  (checked in tests).

### Exit codes

From the **shared** mode handlers (identical to Linux): scan `0` success / `4`
all-Semgrep-failed; sca/web/agentic `0` on completion.

## Difference classification (all excluded from the match)

| Category | Example | Handling |
|----------|---------|----------|
| Path separator | `vulns.py` vs `vulns.py` (`\` vs `/`) | basename normalisation |
| Drive / absolute prefix | `C:\...\vulns.py` vs `/home/.../vulns.py` | basename normalisation |
| Temp clone dir | `raptor_git_<rand>` | basename normalisation |
| Timestamp | run dir name, report `timestamp` | excluded |
| UUID / PID | run dir `pid…`, tool GUIDs | excluded |
| Result ordering | pack scheduling | set comparison |

No **substantive** (rule/line/message/severity) difference is expected or observed;
Windows Semgrep is the same engine/version as Linux.

## Performance (Windows, tiny fixtures)

| Mode | wall | dominated by |
|------|-----:|--------------|
| scan | ~26s | Semgrep (16 packs) startup |
| sca | ~8s | OSV network lookups |
| agentic | ~45s | scan + SCA + dedup + analysis |
| web | ~7.5s | crawl |

Job Object overhead is process-creation only (ms-scale). Linux timings are produced
by the CI Ubuntu leg; the OS delta is expected to be startup-cost only (Semgrep and
network dominate wall time on both).

## Reproduce the empirical cross-OS match

```bash
# On Linux and on Windows, same version/options/repo:
python raptor.py scan --repo test/windows_parity/samples/sample_b_vulns --no-codeql
python test/windows_parity/parity_compare.py fingerprint out/scan_*/combined.sarif
# The two sha256 values must be equal. Or diff directly:
python test/windows_parity/parity_compare.py compare linux.sarif windows.sarif
```

## Known limitations

- CodeQL not yet wired on Windows (`--no-codeql`).
- LLM analysis in `agentic` is API-key-gated (same as Linux).
- Credential-isolation dispatcher uses env-direct fallback on Windows (Unix-socket
  → named-pipe/TCP-loopback is future work).

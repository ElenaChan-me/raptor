"""Normalize and compare SARIF outputs for Windows ↔ Linux parity.

Reduces a SARIF file to a canonical, order-independent finding set with
environment-specific fields excluded (see README), so the same scan on different
OSes yields the same fingerprint. Pure stdlib; runs identically on any OS.

Commands:
    fingerprint <sarif>          print canonical findings + sha256
    compare <sarif_a> <sarif_b>  print match rate + differences
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any, Dict, List, Tuple


def _basename(uri: str) -> str:
    """Return the final path component, OS-independently.

    Excludes drive letters, absolute prefixes and `\\` vs `/` separators — all
    of which legitimately differ between Windows and Linux.
    """
    if not uri:
        return ""
    # Try both separators; take the shorter (more-stripped) tail.
    posix_tail = PurePosixPath(uri.replace("\\", "/")).name
    win_tail = PureWindowsPath(uri).name
    return posix_tail or win_tail or uri


def normalize(sarif_path: str) -> List[Dict[str, Any]]:
    """Reduce a SARIF file to a sorted list of canonical findings."""
    with open(sarif_path, encoding="utf-8") as handle:
        sarif = json.load(handle)

    findings: List[Dict[str, Any]] = []
    for run in sarif.get("runs", []):
        for result in run.get("results", []):
            loc = (result.get("locations") or [{}])[0]
            phys = loc.get("physicalLocation", {})
            region = phys.get("region", {})
            uri = phys.get("artifactLocation", {}).get("uri", "")
            message = result.get("message", {})
            findings.append(
                {
                    "ruleId": result.get("ruleId", ""),
                    "level": result.get("level"),
                    "message": (message.get("text") or "").strip(),
                    "file": _basename(uri),
                    "startLine": region.get("startLine"),
                }
            )

    findings.sort(key=lambda f: (f["file"], f["startLine"] or 0, f["ruleId"]))
    return findings


def fingerprint(sarif_path: str) -> Tuple[List[Dict[str, Any]], str]:
    findings = normalize(sarif_path)
    blob = json.dumps(findings, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return findings, hashlib.sha256(blob).hexdigest()


def _key(f: Dict[str, Any]) -> Tuple:
    return (f["file"], f["startLine"], f["ruleId"], f["message"])


def compare(path_a: str, path_b: str) -> int:
    a = normalize(path_a)
    b = normalize(path_b)
    set_a = {_key(f) for f in a}
    set_b = {_key(f) for f in b}
    common = set_a & set_b
    only_a = set_a - set_b
    only_b = set_b - set_a
    union = set_a | set_b
    rate = 100.0 if not union else 100.0 * len(common) / len(union)

    print(f"A ({path_a}): {len(set_a)} findings")
    print(f"B ({path_b}): {len(set_b)} findings")
    print(f"common: {len(common)}  only-A: {len(only_a)}  only-B: {len(only_b)}")
    print(f"match rate: {rate:.2f}%")
    for label, items in (("only-A", only_a), ("only-B", only_b)):
        for item in sorted(items):
            print(f"  [{label}] {item}")
    return 0 if not only_a and not only_b else 1


def main(argv: List[str]) -> int:
    if len(argv) >= 2 and argv[0] == "fingerprint":
        findings, digest = fingerprint(argv[1])
        print(json.dumps(findings, indent=2, ensure_ascii=False))
        print(f"sha256: {digest}")
        return 0
    if len(argv) >= 3 and argv[0] == "compare":
        return compare(argv[1], argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

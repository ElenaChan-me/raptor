"""Sample A — a clean Python module (no intended findings).

Used to confirm scan produces the same (empty) finding set on Windows and Linux.
"""

from __future__ import annotations


def add(a: int, b: int) -> int:
    return a + b


def greet(name: str) -> str:
    return f"hello, {name}"


if __name__ == "__main__":
    print(greet("world"))
    print(add(2, 3))

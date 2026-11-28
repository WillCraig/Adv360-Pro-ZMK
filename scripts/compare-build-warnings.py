#!/usr/bin/env python3
"""Fail when a branch build log contains a warning the baseline log does not."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

WARNING = re.compile(r"warning:", re.IGNORECASE)
FILE_WARNING = re.compile(
    r"(?P<file>[^\s:]+\.[A-Za-z0-9]+):(?P<line>\d+):(?:\d+:)?\s*(?P<msg>warning:.*)$",
    re.IGNORECASE,
)


def normalize(line: str) -> str | None:
    text = line.strip()
    if not WARNING.search(text):
        return None
    match = FILE_WARNING.search(text)
    if match:
        name = Path(match.group("file")).name
        return f"{name}:{match.group('line')}: {match.group('msg').strip()}"
    tail = WARNING.split(text, maxsplit=1)[1].strip()
    return f"warning: {tail}"


def collect(path: Path) -> list[str]:
    found: list[str] = []
    for line in path.read_text(errors="replace").splitlines():
        item = normalize(line)
        if item is not None:
            found.append(item)
    return found


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("branch", type=Path)
    args = parser.parse_args(argv)
    baseline = collect(args.baseline)
    branch = collect(args.branch)
    baseline_set = set(baseline)
    new = sorted({item for item in branch if item not in baseline_set})
    print(f"baseline warning lines: {len(baseline)} ({len(baseline_set)} unique)")
    print(f"branch warning lines:   {len(branch)} ({len(set(branch))} unique)")
    print(f"new warnings:           {len(new)}")
    for item in new:
        print(f"  {item}")
    if new:
        print("FAIL")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

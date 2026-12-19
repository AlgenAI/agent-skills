#!/usr/bin/env python3
"""Copy shared code into every skill that uses it, or check that the copies match.

Usage: python scripts/sync_shared.py [--check]

A skill folder must work on its own (installers copy one folder), so each skill that runs the
scanner ships its own copy of shared/privacy_scan/ under scripts/privacy_scan/ (and of
shared/report_html/, the HTML report renderer, under scripts/report_html/, and of
shared/cloud_read/, the read-only AWS helper, under scripts/cloud_read/). Edit only the
canonical copy in shared/, then run this script. --check changes nothing and exits 1 when a copy
differs, is missing a file or has an extra one. Standard library only.
"""

from __future__ import annotations

import argparse
import filecmp
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARED = {"privacy_scan": os.path.join("scripts", "privacy_scan"),
          "cloud_read": os.path.join("scripts", "cloud_read"),
          "report_html": os.path.join("scripts", "report_html")}
SKIP = {"__pycache__", ".DS_Store"}


def files_under(base: str) -> set[str]:
    found = set()
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for name in filenames:
            if name not in SKIP and not name.endswith(".pyc"):
                found.add(os.path.relpath(os.path.join(dirpath, name), base))
    return found


def targets() -> list[tuple[str, str]]:
    """(canonical dir, skill copy dir) for every skill whose scripts/scan.py uses shared code."""
    out = []
    skills = os.path.join(ROOT, "skills")
    for skill in sorted(os.listdir(skills)):
        if not os.path.isfile(os.path.join(skills, skill, "scripts", "scan.py")):
            continue
        for name, rel in SHARED.items():
            out.append((os.path.join(ROOT, "shared", name), os.path.join(skills, skill, rel)))
    return out


def differences(src: str, dst: str) -> list[str]:
    a, b = files_under(src), files_under(dst) if os.path.isdir(dst) else set()
    problems = [f"missing: {f}" for f in sorted(a - b)]
    problems += [f"extra: {f}" for f in sorted(b - a)]
    problems += [f"differs: {f}" for f in sorted(a & b)
                 if not filecmp.cmp(os.path.join(src, f), os.path.join(dst, f), shallow=False)]
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="report differences, change nothing")
    a = ap.parse_args()
    status = 0
    for src, dst in targets():
        rel = os.path.relpath(dst, ROOT)
        problems = differences(src, dst)
        if a.check:
            for p in problems:
                print(f"{rel}: {p}", file=sys.stderr)
            status |= bool(problems)
        elif problems:
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*SKIP, "*.pyc"))
            print(f"synced {rel}")
    if a.check and not status:
        print("shared code: every copy matches")
    return status


if __name__ == "__main__":
    sys.exit(main())

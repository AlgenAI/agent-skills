#!/usr/bin/env python3
"""Build dist/<skill>.zip for every skill in skills/, for upload to Claude.ai and other agents.

Usage: python scripts/build.py [--check]
--check also verifies that each zip holds exactly the skill's files, byte for byte.

Standard library only; runs the same on Linux, macOS and Windows. Zips are reproducible:
entries are sorted, use forward slashes, and carry a fixed timestamp and permissions.
"""

from __future__ import annotations

import argparse
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {"__pycache__"}
SKIP_FILES = {".DS_Store", "Thumbs.db", "desktop.ini"}
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def skill_files(skill_dir: str) -> list[tuple[str, str]]:
    """(absolute path, archive name) for every file of a skill, sorted."""
    base = os.path.dirname(skill_dir)
    found = []
    for dirpath, dirnames, filenames in os.walk(skill_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name in SKIP_FILES or name.endswith(".pyc"):
                continue
            path = os.path.join(dirpath, name)
            arc = os.path.relpath(path, base).replace(os.sep, "/")
            found.append((path, arc))
    return sorted(found, key=lambda x: x[1])


def build(skill_dir: str, zip_path: str) -> None:
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path, arc in skill_files(skill_dir):
            info = zipfile.ZipInfo(arc, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if arc.endswith((".py", ".sh")) else 0o644
            info.external_attr = (0o100000 | mode) << 16
            with open(path, "rb") as f:
                zf.writestr(info, f.read())


def check(skill_dir: str, zip_path: str) -> list[str]:
    expected = {arc: path for path, arc in skill_files(skill_dir)}
    problems = []
    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        for arc in sorted(names - expected.keys()):
            problems.append(f"extra in zip: {arc}")
        for arc, path in sorted(expected.items()):
            if arc not in names:
                problems.append(f"missing from zip: {arc}")
                continue
            with open(path, "rb") as f:
                if zf.read(arc) != f.read():
                    problems.append(f"differs: {arc}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="verify each zip against its source")
    a = ap.parse_args()
    dist = os.path.join(ROOT, "dist")
    os.makedirs(dist, exist_ok=True)
    status = 0
    skills = os.path.join(ROOT, "skills")
    for name in sorted(os.listdir(skills)):
        skill_dir = os.path.join(skills, name)
        if not os.path.isfile(os.path.join(skill_dir, "SKILL.md")):
            continue
        zip_path = os.path.join(dist, f"{name}.zip")
        build(skill_dir, zip_path)
        if a.check:
            for problem in check(skill_dir, zip_path):
                print(f"dist/{name}.zip: {problem}", file=sys.stderr)
                status = 1
        print(f"built dist/{name}.zip")
    return status


if __name__ == "__main__":
    sys.exit(main())

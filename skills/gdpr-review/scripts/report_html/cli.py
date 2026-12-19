"""Command line for the report renderer; each skill's scripts/render_report.py calls main()."""

from __future__ import annotations

import argparse
import os
import re
import sys

from .render import render_file


def skill_version(skill_dir: str) -> str:
    try:
        with open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8") as f:
            head = f.read(4096)
    except OSError:
        return ""
    m = re.search(r'^\s+version:\s*"?([\w.+-]+)"?\s*$', head, re.M)
    return m.group(1) if m else ""


def inside_git_worktree(path: str) -> str | None:
    """The working tree that holds path, found by looking for .git; no program is started."""
    cur = os.path.dirname(os.path.abspath(path))
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def main(skill: str, skill_dir: str, argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="render_report.py",
        description="Render a review report (Markdown) as one self-contained HTML page in "
                    "Algen's style. Reads the report, writes only the output file.")
    ap.add_argument("report", help="the Markdown report written with references/report-template.md")
    ap.add_argument("-o", "--output", help="where to write the page (default: the report's path "
                                           "with .html)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing output file")
    a = ap.parse_args(argv)

    src = os.path.abspath(a.report)
    dst = os.path.abspath(a.output or os.path.splitext(src)[0] + ".html")
    if not os.path.isfile(src):
        print(f"error: no such report: {src}", file=sys.stderr)
        return 2
    if dst == src:
        print("error: the output would replace the report", file=sys.stderr)
        return 2
    if os.path.exists(dst) and not a.force:
        print(f"error: {dst} exists; pass --force to overwrite it", file=sys.stderr)
        return 2
    tree = inside_git_worktree(dst)
    if tree:
        print(f"note: {dst} is inside the git working tree {tree}; do not commit it there "
              "unless the user asked for that", file=sys.stderr)
    try:
        notes = render_file(src, dst, skill, skill_version(skill_dir))
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for note in notes:
        print(f"note: {note}", file=sys.stderr)
    print(dst)
    return 0

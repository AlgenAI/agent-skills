"""Command line: python3 scan.py <repo> [options]."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

from . import profile
from .core import scan
from .report import to_md
from .workers import default_jobs

DESCRIPTION = "Read-only scanner for a {title} review: lists leads, not findings."


def load_patterns(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("expected an object with 'pii' and/or 'third_parties'")
    extra = {}
    for key in ("pii", "third_parties"):
        kinds = data.get(key, {})
        if not isinstance(kinds, dict):
            raise ValueError(f"{key} must be an object of kind -> regex")
        for pat in kinds.values():
            re.compile(pat)
        extra[key] = kinds
    return extra


def main(profile_name: str = "dpdp") -> int:
    prof = profile.use(profile_name)
    ap = argparse.ArgumentParser(description=DESCRIPTION.format(title=prof.title))
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--max", type=int, default=12, help="items per list")
    ap.add_argument("--patterns", help="JSON file with extra 'pii' / 'third_parties' kinds")
    ap.add_argument("--no-git", action="store_true",
                    help="ignore git entirely (no tracked status, no history)")
    ap.add_argument("--git-history", action="store_true",
                    help="also sweep git history with a hardened git; trusted repositories only")
    ap.add_argument("--jobs", type=int, default=default_jobs(),
                    help=f"worker processes (default {default_jobs()}; 1 = no workers)")
    ap.add_argument("--list-detectors", action="store_true",
                    help="list the registered detectors and exit")
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if a.list_detectors:
        from .detectors import REGISTRY
        for d in REGISTRY:
            doc = (sys.modules[type(d).__module__].__doc__ or "").strip().split("\n\n")[0]
            print(f"{d.name}: {' '.join(doc.split())}")
        return 0
    if not os.path.isdir(a.repo):
        print(f"not a directory: {a.repo}", file=sys.stderr)
        return 2
    try:
        extra = load_patterns(a.patterns) if a.patterns else None
    except (OSError, ValueError, re.error) as e:
        print(f"bad --patterns file: {e}", file=sys.stderr)
        return 2
    result = scan(a.repo, a.max, extra, use_git=not a.no_git,
                  git_history=a.git_history and not a.no_git, jobs=max(1, a.jobs),
                  profile_name=prof.name)
    print(json.dumps(result, indent=2) if a.format == "json" else to_md(result))
    return 0

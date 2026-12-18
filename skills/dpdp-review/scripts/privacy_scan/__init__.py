"""privacy_scan: the read-only scanner behind each skill's scripts/scan.py.

Shared by every skill in this repository. The canonical copy is shared/privacy_scan/; each
skill ships an identical copy (python3 scripts/sync_shared.py writes them, and a test fails
when they differ). Edit the canonical copy only.

Layout (each module says what it holds):
    files.py          safe reading: which files, no symlinks, no pipes, FileInfo
    gitread.py        tracked files from .git/index; the opt-in hardened history sweep
    profile.py        the law a scan is for: report title, redaction identifiers, log thresholds
    kinds.py          personal-data kinds and third-party services (add entries here)
    data_files.py     data files, secrets files, .gitignore exceptions, public files
    analyse.py        the generic per-file pass, then every detector
    routes_python.py  FastAPI / Starlette / Flask routes, read with ast
    detectors/        one module per framework, ecosystem or concern (add new ones here)
    core.py           scan(): merge, finish, cap
    report.py         the markdown report
    cli.py            the command line
"""

from .core import LIST_KEYS, scan
from .gitread import git_tracked
from .report import to_md
from .workers import PARALLEL_MIN_FILES

__all__ = ["LIST_KEYS", "PARALLEL_MIN_FILES", "git_tracked", "scan", "to_md"]

"""dpdp_scan: the read-only scanner behind scripts/scan.py.

Layout (each module says what it holds):
    files.py          safe reading: which files, no symlinks, no pipes, FileInfo
    gitread.py        tracked files from .git/index; the opt-in hardened history sweep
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

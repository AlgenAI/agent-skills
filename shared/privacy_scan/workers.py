"""Worker-process settings shared by the file and route passes."""

from __future__ import annotations

import os


def default_jobs() -> int:
    return max(1, min(os.cpu_count() or 1, 8))


PARALLEL_MIN_FILES = 200  # below this, starting worker processes costs more than it saves

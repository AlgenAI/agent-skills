#!/usr/bin/env python3
"""Read-only scanner for a GDPR review: lists leads, not findings.

Walks a repository and reports where these appear: personal-data fields, git-tracked data files
that may hold real people's data, third-party services (processors), privacy-relevant config
switches (content capture in tracing, retention left unset, token validation turned off,
consent flags defaulting on, tokens in URLs), infrastructure settings (log retention, backups,
encryption, secrets in plain environment values, regions), tables that deletion code never
names, scheduled jobs, personal-looking emails in source and git history, redaction coverage of
common EU identifiers, statements that data is never deleted, logging of personal data, browser
storage and browser-side processors, external scripts without integrity, routes with no visible
auth, files served publicly, deletion and consent code, and secrets. Every hit is a place to
read; none is evidence on its own.

Standard library only. It never writes inside the repository, never follows symlinks or opens
anything but regular files, never prints secret values or personal data (only counts, host
names, file names and variable names), and never runs code from the repository. Tracked status
comes from reading `.git/index` in Python: no git process is started unless you ask for the
history sweep with --git-history, which runs a hardened `git log` (see `git()`) and should be
used only on repositories you trust, because git reads the repository's own configuration.

    python3 scan.py <repo> [--format md|json] [--max N] [--patterns extra.json]
                           [--no-git] [--git-history] [--jobs N] [--list-detectors]

The code is the privacy_scan package next to this file, shared with this repository's other
skills (edit the canonical copy in shared/privacy_scan/, then run scripts/sync_shared.py). This
file selects the GDPR profile. Framework- and ecosystem-specific checks are detectors in
privacy_scan/detectors/ (one module each; its __init__ says how to add one).

--patterns adds kinds for a sector or product without editing this file. Patterns are matched
against the lower-cased line, so write them in lower case. For example
    {"pii": {"booking_ref": "booking_?(ref|id)"}, "third_parties": {"crm": "acmecrm"}}
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:  # also when run with python3 -I, which leaves the script dir out
    sys.path.insert(0, _HERE)

from privacy_scan import LIST_KEYS, PARALLEL_MIN_FILES, git_tracked, scan, to_md  # noqa: E402,F401
from privacy_scan.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main("gdpr"))

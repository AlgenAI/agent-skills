#!/usr/bin/env python3
"""Render a DPDP review report (Markdown) as one self-contained HTML page in Algen's style.

    python3 render_report.py <report.md> [-o <report.html>] [--force]

The Markdown report stays the record; the page presents it for readers who will not open
Markdown, or who want to print it to PDF. Everything in the report is HTML-escaped, the page has
no script and loads nothing from the network (a Content-Security-Policy blocks it), and it adds
no score or count the report does not state. It reads the report and writes only the output
file, by default next to the report. Standard library only.

The code is the report_html package next to this file, shared with this repository's other
skills (edit the canonical copy in shared/report_html/, then run scripts/sync_shared.py).
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:  # also when run with python3 -I, which leaves the script dir out
    sys.path.insert(0, _HERE)

from report_html.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main("dpdp-review", os.path.dirname(_HERE)))

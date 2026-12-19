"""Render a review report written in Markdown (references/report-template.md) as one HTML page.

The Markdown report stays the record: later reviews (`diff`, `verify`) read it, and the evals
grade it. This package only presents it, in Algen's style, for readers who will not open a
Markdown file (a privacy officer, counsel, management) or who want to print it to PDF.

Safety, because a report quotes code from the repository it reviewed:
- Every piece of text is HTML-escaped before any formatting is applied; no raw HTML from the
  report reaches the page.
- Links keep only http, https and mailto targets and in-page anchors; anything else becomes text.
- The page carries no script, loads nothing from the network (no web fonts, no CDN), and says so
  in a Content-Security-Policy that blocks every request except inline styles and data: images.
- It adds nothing the Markdown does not say: counts stay counts, and no score is computed.

Standard library only. Markdown supported: what the report template uses (headings, paragraphs,
lists with wrapped lines, tables, fenced code, block quotes, rules, `code`, **bold**, *italic*,
links).
"""

from __future__ import annotations

from .render import render, render_file

__all__ = ["render", "render_file"]

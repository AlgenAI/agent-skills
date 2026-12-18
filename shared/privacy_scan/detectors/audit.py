"""Audit or request-logging middleware that reads request bodies: are the bodies stored, and
for how long (C3, C6)?"""

from __future__ import annotations

import re

from .base import Detector

# Audit or request-logging middleware that keeps request bodies (C6, C3).
AUDIT_PATH = re.compile(r"audit|middleware|interceptor|request_?log", re.I)
AUDIT_WORD = re.compile(r"audit|log", re.I)
REQUEST_BODY = re.compile(r"\brequest\.(body|get_json|data\b|stream\b)|await\s+request\.(body|json|"
                          r"form|text)\s*\(|\breq\.body\b|ctx\.request\.body|"
                          r"request\.clone\s*\(\s*\)\s*\.(json|text)|getBody\s*\(")


class AuditMiddleware(Detector):
    name = "audit-middleware"
    lists = ("audit_bodies",)
    sections = ((165, "Audit or request-logging middleware that reads request bodies (C3, C6: "
                      "are bodies stored?)", "audit_bodies"),)

    def wants(self, f) -> bool:
        return bool(AUDIT_PATH.search(f.rel)) and bool(AUDIT_WORD.search(f.text))

    def file(self, f, r: dict) -> None:
        r["audit_bodies"] += [f"{f.rel}:{i}" for i, line in enumerate(f.lines, 1)
                              if REQUEST_BODY.search(line)]

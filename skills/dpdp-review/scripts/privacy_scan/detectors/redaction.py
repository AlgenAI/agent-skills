"""Redaction or masking code, and whether it covers the identifiers the active profile names
(Indian identifiers for DPDP, common EU identifiers for GDPR), itself or through names it
imports (C1, G2, N5)."""

from __future__ import annotations

import re

from .. import profile
from .base import Detector

# Redaction code; which identifiers it must cover comes from the active profile.
REDACT_WORD = re.compile(r"redact|mask|scrub|sanitiz|anonymi[sz]|\bpii\b", re.I)
REGEX_DEF = re.compile(r"re\.compile\(|new RegExp\(|Pattern\.compile\(|regexp\.MustCompile|"
                       r"=\s*/[^/\n]{4,}/[gimsuy]*\s*[;,)]")
IMPORT_NAMES = re.compile(r"^\s*from\s+\S+\s+import\s+\(?([^)\n]+)|^\s*import\s+\{([^}]+)\}\s*from|"
                          r"^\s*(?:const|let|var)\s+\{([^}]+)\}\s*=\s*require\(", re.M)


class Redaction(Detector):
    name = "redaction"

    def wants(self, f) -> bool:
        return bool(REGEX_DEF.search(f.text)) and (
            bool(REDACT_WORD.search(f.name)) or len(REDACT_WORD.findall(f.text)) >= 5)

    def file(self, f, r: dict) -> None:
        text = f.text
        imported = " ".join(next(g for g in m.groups() if g) for m in IMPORT_NAMES.finditer(text))
        prof = profile.active()
        missing = [k for k, pat in prof.redact_coverage.items()
                   if not pat.search(text) and not prof.redact_imported[k].search(imported)]
        delegated = sorted({n.strip().split(" as ")[0] for n in imported.split(",")
                            if REDACT_WORD.search(n)})
        if missing and delegated:
            r["redaction_coverage"].append(
                f"{f.rel}: uses imported {', '.join(delegated[:4])}; check that it covers "
                f"{', '.join(missing)}")
        elif missing:
            r["redaction_coverage"].append(
                f"{f.rel}: redaction or masking patterns; no sign of {', '.join(missing)}")

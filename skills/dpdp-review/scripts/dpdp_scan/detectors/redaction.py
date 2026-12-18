"""Redaction or masking code, and whether it covers Indian identifiers (Aadhaar, PAN, mobile)
itself or through names it imports (C1, G2, N5)."""

from __future__ import annotations

import re

from .base import Detector

# Redaction code and its coverage of Indian identifiers (C1, G2, N5).
REDACT_WORD = re.compile(r"redact|mask|scrub|sanitiz|anonymi[sz]|\bpii\b", re.I)
REGEX_DEF = re.compile(r"re\.compile\(|new RegExp\(|Pattern\.compile\(|regexp\.MustCompile|"
                       r"=\s*/[^/\n]{4,}/[gimsuy]*\s*[;,)]")
REDACT_COVERAGE = {
    "Aadhaar": re.compile(r"aadhaa?r|uidai|verhoeff|\\d\{4\}[^\n]{0,16}\\d\{4\}[^\n]{0,16}"
                          r"\\d\{4\}|\[2-9\]\\d\{3\}", re.I),
    "PAN": re.compile(r"\bpan\b|\[A-Z\]\{5\}\[0-9\]\{4\}|\[A-Z\]\{5\}\\d\{4\}"),
    "Indian mobile": re.compile(r"\+91|\\\+91|\[6-9\]\\d\{9\}|\[6-9\]\\d\{4\}|\[6-9\]\[0-9\]\{9\}"),
}
# The same coverage, recognised in the names a file imports from its own redaction module.
REDACT_IMPORTED = {
    "Aadhaar": re.compile(r"aadhaa?r|uidai", re.I),
    "PAN": re.compile(r"(^|[^a-z])pan([^a-z]|$)", re.I),
    "Indian mobile": re.compile(r"phone|mobile|msisdn", re.I),
}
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
        missing = [k for k, pat in REDACT_COVERAGE.items()
                   if not pat.search(text) and not REDACT_IMPORTED[k].search(imported)]
        delegated = sorted({n.strip().split(" as ")[0] for n in imported.split(",")
                            if REDACT_WORD.search(n)})
        if missing and delegated:
            r["redaction_coverage"].append(
                f"{f.rel}: uses imported {', '.join(delegated[:4])}; check that it covers "
                f"{', '.join(missing)}")
        elif missing:
            r["redaction_coverage"].append(
                f"{f.rel}: redaction or masking patterns; no sign of {', '.join(missing)}")

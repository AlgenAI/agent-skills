"""The law a scan is run for. Everything else in this package is law-neutral.

A profile changes only labels and thresholds: the report title, which identifiers redaction
code should cover, and whether short log retention is itself a lead. The checklist IDs that
lead texts cite (A1, C4, G3 ...) mean the same concern in every skill's checklist; a test checks
that every ID the scanner cites exists in each skill's checklist.

Adding a law: add a Profile below, give its skill a scripts/scan.py that passes the name to
cli.main(), and make sure its checklist defines every ID the scanner cites.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Profile:
    name: str
    title: str  # used in the report heading and --help
    # Log retention in days below which a set retention is itself a lead; None reports every
    # set retention as a value to compare with the retention schedule.
    log_min_days: int | None
    log_short_text: str  # appended right after "<n> days"
    # Identifiers redaction code should cover: label -> pattern in the redaction code itself,
    # and label -> pattern in names the file imports from its own redaction module.
    redact_coverage: dict = field(default_factory=dict)
    redact_imported: dict = field(default_factory=dict)
    redact_title: str = ""


DPDP = Profile(
    name="dpdp",
    title="DPDP",
    log_min_days=365,
    log_short_text=", under one year (C4)",
    redact_coverage={
        "Aadhaar": re.compile(r"aadhaa?r|uidai|verhoeff|\\d\{4\}[^\n]{0,16}\\d\{4\}[^\n]{0,16}"
                              r"\\d\{4\}|\[2-9\]\\d\{3\}", re.I),
        "PAN": re.compile(r"\bpan\b|\[A-Z\]\{5\}\[0-9\]\{4\}|\[A-Z\]\{5\}\\d\{4\}"),
        "Indian mobile": re.compile(r"\+91|\\\+91|\[6-9\]\\d\{9\}|\[6-9\]\\d\{4\}|"
                                    r"\[6-9\]\[0-9\]\{9\}"),
    },
    redact_imported={
        "Aadhaar": re.compile(r"aadhaa?r|uidai", re.I),
        "PAN": re.compile(r"(^|[^a-z])pan([^a-z]|$)", re.I),
        "Indian mobile": re.compile(r"phone|mobile|msisdn", re.I),
    },
    redact_title="Redaction or masking code without Indian identifiers (C1, G2, N5)",
)

GDPR = Profile(
    name="gdpr",
    title="GDPR",
    log_min_days=None,
    log_short_text=" (C4, E1; compare with the documented retention period)",
    redact_coverage={
        "email address": re.compile(r"email|e-mail|@\[|\\S\+@|\[\^@|\w\+@|@\\w|@\(", re.I),
        "phone number": re.compile(r"phone|mobile|msisdn|\\\+|\[\+\]|\\\(\?\\\+", re.I),
        "IBAN": re.compile(r"\biban\b|\[A-Z\]\{2\}\\d\{2\}|\[A-Z\]\{2\}\[0-9\]\{2\}", re.I),
        "national ID": re.compile(r"national_?id|\bnin\b|\bbsn\b|\bnif\b|\bnie\b|\bdni\b|"
                                  r"codice_?fiscale|steuer_?id|\bpesel\b|personnummer|"
                                  r"\bcnp\b|\bssn\b|social_?security|insee|\bnir\b", re.I),
    },
    redact_imported={
        "email address": re.compile(r"e_?mail", re.I),
        "phone number": re.compile(r"phone|mobile|msisdn", re.I),
        "IBAN": re.compile(r"iban|bank", re.I),
        "national ID": re.compile(r"national|ssn|tax_?id|identity", re.I),
    },
    redact_title="Redaction or masking code without common EU identifiers (C1, G2, N5)",
)

PROFILES = {p.name: p for p in (DPDP, GDPR)}
_active = DPDP


def use(name: str) -> Profile:
    """Select the profile for this process (and, through the worker initialiser, its workers)."""
    global _active
    if name not in PROFILES:
        raise ValueError(f"unknown profile {name!r}; known: {', '.join(sorted(PROFILES))}")
    _active = PROFILES[name]
    return _active


def active() -> Profile:
    return _active

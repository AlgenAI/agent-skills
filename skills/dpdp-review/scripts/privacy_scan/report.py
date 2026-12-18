"""The markdown report. Sections come from the core (CORE_SECTIONS) and from each registered
detector (Detector.sections), ordered by their number."""

from __future__ import annotations

from . import profile
from .detectors import REGISTRY

#: (order, title, key). Detectors slot their sections between these numbers.
CORE_SECTIONS = [
    (10, "Files scanned that git does not track (local or generated; leads in them are tagged "
         "[not in git])", "untracked_scanned"),
    (20, "Tracked data files with person-like content (C6; open each, never copy values)",
     "tracked_data"),
    (30, ".gitignore exceptions that force files into git (C6)", "gitignore_exceptions"),
    (40, "Possible secrets (C1; values not shown)", "secrets"),
    (50, "Personal-looking email addresses at consumer mail domains, counts only (C6)",
     "personal_emails"),
    (60, "Infrastructure settings: log retention, backups, encryption, secrets in plain values, "
         "audit trail, missing logging (C1, C3, C4, C5)", "iac_risks"),
    (70, "Regions named: compare across repositories and with the residency statement (G3)",
     "regions"),
    (80, "Tables with personal columns never named by deletion or retention code (E3; "
         "ON DELETE CASCADE followed, generic deletes not)", "tables_not_in_deletion"),
    (90, "Scheduled jobs: check which ones erase anything (E2)", "scheduled_jobs"),
    (100, "Redaction or masking code (title from the profile; C1, G2, N5)",
     "redaction_coverage"),
    (110, "Privacy-relevant config switches (B2, B7, C1, C2, C6, E, M)", "config_risks"),
    (120, "Statements that data is never deleted (E2, E3; check against code)", "never_deleted"),
    (130, "Routes with no auth signal in their own file (C2; check app-level auth)",
     "routes_no_auth"),
    (140, "App-level auth middleware or router dependencies (C2)", "auth_middleware"),
    (150, "Files served publicly by a static host (C2; compare with in-app gates)",
     "public_files"),
    (160, "Log or print calls near personal data (C6)", "logs_with_pii"),
]


def sections() -> list[tuple[str, str]]:
    found = list(CORE_SECTIONS) + [s for d in REGISTRY for s in d.sections]
    prof = profile.active()
    return [(prof.redact_title if key == "redaction_coverage" else title, key)
            for _, title, key in sorted(found, key=lambda s: s[0])]


def to_md(r: dict) -> str:
    git_note = ("tracked files read from the index" if r["git"]
                else "not available (tracked status not checked)")
    history = r["git_history"]
    history_note = "swept" if history == "swept" else f"not swept ({history})"
    lines = [f"# {profile.active().title} scan (leads only: read each file before reporting)", "",
             f"Files scanned: {r['files_scanned']}. Git: {git_note}; history {history_note}. "
             f"Routes found: {r['routes_total']}.", "",
             "\"Not detected\" means this scanner found nothing, not that nothing exists.", ""]
    if r.get("detector_errors"):
        lines += ["## Scanner errors (some leads are missing)", ""]
        lines += [f"- {x}" for x in r["detector_errors"]] + [""]
    lines += ["## Personal data by kind", ""]
    for kind, v in sorted(r["pii_by_kind"].items(), key=lambda kv: -kv[1]["files"]):
        lines.append(f"- **{kind}**: {v['files']} files; " + ", ".join(v["top"]))
    if not r["pii_by_kind"]:
        lines.append("- not detected")
    lines += ["", "## Third-party services (possible processors, G1)", ""]
    for kind, files in sorted(r["third_parties"].items()):
        lines.append(f"- **{kind}**: " + ", ".join(files))
    if not r["third_parties"]:
        lines.append("- not detected")
    for title, key in sections():
        lines += ["", f"## {title}", ""]
        items = r[key]
        lines += [f"- {x}" for x in items] if items else ["- not detected"]
        if r[key + "_total"] > len(items):
            lines.append(f"- ... {r[key + '_total'] - len(items)} more (raise --max)")
    for d in REGISTRY:
        lines += d.markdown(r)
    for title, key in [("Deletion and retention code (E)", "deletion_code"),
                       ("Consent and rights code (B, F)", "consent_code")]:
        lines += ["", f"## {title}", ""]
        lines += [f"- {x}" for x in r[key]] if r[key] else ["- not detected"]
    return "\n".join(lines) + "\n"

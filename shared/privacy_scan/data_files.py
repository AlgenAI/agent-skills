"""Files that may hold people's data or secrets: tracked data files, .env and key files,
.gitignore exceptions and files a static host serves. Counts only, never values."""

from __future__ import annotations

import os
import re
from collections import defaultdict

from .files import SKIP_DIRS, inside, is_regular, read_text, split_lines
from .gitread import git_ever_committed
from .kinds import CONSUMER_EMAIL

SECRET_FILE = re.compile(r"(^|/)(\.env(\.[\w-]+)?|[\w.-]+\.env|id_rsa|.*\.pem|.*\.p12|.*\.pfx|"
                         r"credentials\.json|service[-_]account.*\.json)$")
SECRET_LINE = re.compile(r"(AKIA[0-9A-Z]{16}|-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----|"
                         r"(?<![A-Za-z0-9_-])sk-(ant-)?[A-Za-z0-9_-]{20,}|"
                         r"xox[baprs]-[A-Za-z0-9-]{10,})")
# NAME=value (.env, shell) or NAME: value (YAML), any case.
SECRET_VAR = re.compile(r"^\s*(?:export\s+)?[\"']?([A-Za-z][A-Za-z0-9_.-]*?(?:key|secret|token|"
                        r"password|passwd|passphrase|_pass|dsn|private|credentials?)"
                        r"[A-Za-z0-9_.-]*)[\"']?\s*[=:]\s*(\S+)", re.I)
EXAMPLE_ENV = re.compile(r"\.(example|sample|template|dist)$")
# Tracked data files (C6): fixtures, dumps and exports that may hold real people's data.
DATA_EXT = {".json", ".jsonl", ".ndjson", ".xml", ".csv", ".tsv", ".xlsx", ".xls", ".ods",
            ".db", ".sqlite", ".sqlite3", ".parquet", ".txt", ".dump", ".bak", ".log", ".sql",
            ".gz", ".zip", ".pdf", ".docx", ".doc", ".vcf", ".eml", ".msg"}
BINARY_DATA_EXT = {".xlsx", ".xls", ".ods", ".db", ".sqlite", ".sqlite3", ".parquet", ".gz",
                   ".zip", ".pdf", ".docx", ".doc", ".msg"}
DATA_SKIP = re.compile(r"(^|/)(package(-lock)?\.json|tsconfig[\w.]*\.json|composer\.(json|lock)|"
                       r"\.eslintrc\.json|manifest\.json|requirements[\w.-]*\.txt|"
                       r"(robots|LICENSE|CHANGELOG|README)[\w.]*|openapi\.json|"
                       r"[\w.-]*\.(schema|config)\.json|renovate\.json|"
                       r"(migrations?|alembic)/.*\.sql)$", re.I)
SNIFF_EMAIL = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@"
                         r"(?:[A-Za-z0-9-]{1,63}\.){1,8}[A-Za-z]{2,24}")
# Reserved for examples and tests (RFC 2606, RFC 6761) or obviously not a person's inbox.
SNIFF_EMAIL_IGNORE = re.compile(r"@((?:[\w-]+\.)*example(\.[a-z]{2,}){0,2}|[\w.-]*\.(invalid|test|"
                                r"local|localhost|example)|localhost|users\.noreply\.github\.com|"
                                r"mailinator\.com)$", re.I)
# Placeholder phone numbers: one digit repeated, or a run like 9876543210.
PLACEHOLDER_PHONE = re.compile(r"(\d)\1{8,}|9876543210|1234567890|0123456789")
# A record (line) that pairs a capitalised full name with a consumer-domain address: real
# people look like this; fixtures usually do not.
NAME_IN_RECORD = re.compile(r"\b[A-Z][a-z]{1,20} [A-Z][a-z]{1,20}\b")
SNIFF_PHONE = re.compile(r"(?<![\w.:-])(?:\+?91[-\s]?)?[6-9]\d{9}(?![\w.:-])|"
                         r"(?<![\w.:-])\+\d{1,3}[-\s]?\d{6,12}(?![\w.:-])")
SNIFF_PERSON_KEY = re.compile(r"[\s\"'<,]\s*(first_?name|last_?name|full_?name|staff_?id|"
                              r"employee_?(id|name)|patient|student|customer_?name|"
                              r"dob|date_?of_?birth|aadhaa?r|pan_?no|mobile|phone|email)\b",
                              re.I)
# A JSON string value that looks like a person's name ("Asha Rao"): counted, never shown.
SNIFF_NAME_VALUE = re.compile(r":\s*\"([A-Z][A-Za-z'.-]{1,30}(?: [A-Z][A-Za-z'.-]{0,30}){1,3})\"")
PEOPLE_FILE = re.compile(r"staff|employee|crew|user|customer|patient|people|person|member|"
                         r"contact|roster|candidate|student|passenger|applicant|subscriber", re.I)
PUBLIC_DIRS = ("public", "static", "www", "wwwroot")
ASSET_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".avif", ".woff",
             ".woff2", ".ttf", ".otf", ".eot", ".css", ".map", ".mp3", ".mp4", ".webm", ".wav",
             ".js", ".mjs"}


def sniff_data_file(path: str) -> str:
    """Counts of person-like values in a data file. Never returns the values."""
    ext = os.path.splitext(path)[1].lower()
    try:
        size = os.path.getsize(path)
    except OSError:
        return "unreadable"
    if ext in BINARY_DATA_EXT:
        return f"binary, {size} bytes: open it to check" if size else ""
    text = read_text(path)
    if text is None:
        return f"large or binary, {size} bytes: open it to check"
    found = [m.group(0) for m in SNIFF_EMAIL.finditer(text)]
    emails = sum(1 for e in found if not SNIFF_EMAIL_IGNORE.search(e))
    reserved = len(found) - emails
    phones = sum(1 for m in SNIFF_PHONE.finditer(text)
                 if not PLACEHOLDER_PHONE.search(re.sub(r"\D", "", m.group(0))))
    pairs = sum(1 for line in text.split("\n")
                if "@" in line and CONSUMER_EMAIL.search(line) and NAME_IN_RECORD.search(line))
    keys = len(SNIFF_PERSON_KEY.findall(text))
    names = len(SNIFF_NAME_VALUE.findall(text)) if ext in {".json", ".jsonl", ".ndjson"} else 0
    names = names if names >= 5 else 0
    people_name = bool(PEOPLE_FILE.search(os.path.basename(path)))
    if not (emails or phones or keys or names or people_name):
        return ""
    note = f"emails {emails}, phone-like {phones}, person-like keys {keys}"
    if names:
        note += f", name-like values {names}"
    if people_name:
        note += ", file name suggests people"
    if pairs:
        note += f"; LOOKS REAL: {pairs} records pair a name with a consumer-domain email"
    elif reserved and not emails and not phones:
        note += f"; looks synthetic: {reserved} addresses at reserved domains (example.*, *.test)"
    return note


def describe_secret_file(root: str, path: str, rel: str, tracked: set | None,
                         history: bool = False) -> str:
    names = set()
    for line in split_lines(read_text(path) or ""):
        m = SECRET_VAR.match(line)
        if m and m.group(2).strip("'\"") not in {"", "changeme", "<redacted>", '""', "''"}:
            names.add(m.group(1))
    if tracked is None:
        status = "git status unknown"
    elif rel in tracked:
        status = "TRACKED in git"
    elif not history:
        status = "not tracked (history not checked: run with --git-history)"
    elif git_ever_committed(root, rel):
        status = "untracked now but IN GIT HISTORY"
    else:
        status = "not tracked, not in history"
    shown = ", ".join(sorted(names)[:12])
    return f"{rel}: {status}" + (f"; secret-like variables set: {shown}" if shown else "")


# A file name that may itself be personal data ("Asha Rao CV.pdf", "asha_rao_resume.docx").
NAME_LIKE_FILE = re.compile(r"[A-Z][a-z]+[ _.-]+[A-Z][a-z]+")  # case-sensitive: "Asha Rao"


PERSONAL_DOC_FILE = re.compile(r"resume|résumé|(^|[ _.-])cv($|[ _.-])|curriculum|aadhaa?r|"
                               r"passport|payslip", re.I)


GROUP_DATA_FILES = 5


def tracked_data_files(root: str, tracked: set | None) -> list[str]:
    """Git-tracked data files with person-like content. File names that may name a person are
    masked, and a directory with many hits is reported once with totals."""
    if tracked is None:
        return []
    hits: dict = defaultdict(list)
    for rel in sorted(tracked):
        if any(part in SKIP_DIRS for part in rel.split("/")[:-1]):
            continue
        if os.path.splitext(rel)[1].lower() not in DATA_EXT or DATA_SKIP.search(rel):
            continue
        path = os.path.join(root, *rel.split("/"))
        if not inside(root, path) or not is_regular(path):
            continue
        note = sniff_data_file(path)
        if note:
            hits[os.path.dirname(rel)].append((rel, note))
    out = []
    for folder, files in sorted(hits.items()):
        if len(files) >= GROUP_DATA_FILES:
            exts = sorted({os.path.splitext(r)[1].lower() or "(none)" for r, _ in files})
            out.append(f"{folder or '.'}/ ({len(files)} data files with person-like content: "
                       f"{', '.join(exts)}; open the folder)")
            continue
        for rel, note in files:
            base = os.path.basename(rel)
            stem = os.path.splitext(base)[0]
            if NAME_LIKE_FILE.search(stem) or PERSONAL_DOC_FILE.search(stem):
                rel = f"{folder + '/' if folder else ''}<file name withheld: may name a person>" \
                      f"{os.path.splitext(base)[1]}"
            out.append(f"{rel} ({note})")
    return out


def gitignore_exceptions(root: str) -> list[str]:
    found = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".venv")]
        if ".gitignore" in filenames:
            path = os.path.join(dirpath, ".gitignore")
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            for i, line in enumerate(split_lines(read_text(path) or ""), 1):
                if line.startswith("!"):
                    found.append(f"{rel}:{i} {line.strip()}")
    return found


def public_files(root: str) -> list[str]:
    """Files a static host serves to anyone: everything under public/ and similar, minus assets."""
    counts: dict = defaultdict(int)
    for top_dir in PUBLIC_DIRS:
        base = os.path.join(root, top_dir)
        if not os.path.isdir(base) or os.path.islink(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                ext = os.path.splitext(name)[1].lower()
                if ext in ASSET_EXT:
                    continue
                sub = "/".join(os.path.relpath(dirpath, root).replace(os.sep, "/").split("/")[:3])
                counts[f"{sub}/*{ext or ' (no extension)'}"] += 1
    return [f"{k} ({v})" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])]

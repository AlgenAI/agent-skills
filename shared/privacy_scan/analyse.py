"""The per-file pass, run in worker processes: personal-data kinds, third-party services,
consumer email addresses, tables and deletion code, regions, config switches, statements
about deletion, logging, consent and deletion code, secrets; then every registered detector."""

from __future__ import annotations

import ast
import re
import sys
from collections import defaultdict

from . import profile
from .data_files import SECRET_LINE
from .detectors import REGISTRY
from .files import FileInfo, read_text
from .kinds import CONSUMER_EMAIL, PII, THIRD_PARTY
from .routes_python import py_func_summary, py_module_assigns, py_mounts_in
from .workers import PARALLEL_MIN_FILES

LOG_CALL = re.compile(r"\b(log(ger)?\.(debug|info|warning|warn|error|exception|critical)|"
                      r"logging\.\w+|print\(|console\.(log|info|warn|error)|puts |fmt\.Print)")
LOG_PII = re.compile(r"email|phone|mobile|aadhaa?r|pan\b|passport|resume|address|dob|"
                     r"request\.(body|json|form)|payload|prompt|question|answer|\.name\b|"
                     r"full_?name|\bip\b|client_?ip", re.I)
# A child-process call that captures its output (capture_output=...) is not content capture.
SUBPROCESS_CAPTURE = re.compile(r"\bcapture_output\s*=\s*\w+")
# A database or service on this host: TLS off matters far less there.
LOCAL_HOST = re.compile(r"localhost|127\.0\.0\.1|\[?::1\]?|host=/|@/|%2f|unix:|\.sock\b", re.I)
CONFIG_HINT = re.compile(r"trac|telemetry|otel|span|observab|langfuse|langsmith|content|"
                         r"capture|send_default_pii|log_|retention|expir|ttl|verify|tenant|"
                         r"sslmode|rejectunauthorized|tls_reject|microsoftonline|consent|opt_?in|"
                         r"marketing|newsletter|promotional|subscri|_enabled|token=|otp=|code=")
# Config switches and statements that change what leaves the system or how long it stays.
CONFIG_RISK = [
    ("content capture in tracing or logs (C6, M4)",
     re.compile(r"(trac(e|ing)|telemetry|otel|span|observab|langfuse|langsmith)\w{0,40}?_?"
                r"(content|prompts?|inputs?|outputs?|payloads?|bod(y|ies)|messages?)\w{0,40}"
                r"[\"']?\s*[=:]\s*[\"']?(true|1|yes|on)\b|"
                r"(include_content|capture_(message_)?content|capture_(prompts?|inputs?|"
                r"outputs?|messages?)|log_(prompts?|payloads?|request_bod(y|ies)))[\"']?"
                r"\s*[=:]\s*[\"']?(true|1|yes|on)\b|send_default_pii\s*=\s*True", re.I)),
    ("retention or expiry left unset or zero (E1, E2)",
     re.compile(r"(?:(?<![a-z])(?:retention|expiry|expire_after|(?-i:ttl))|"
                r"(?-i:(?<=[a-z])Ttl|(?<![A-Z])TTL))"
                r"(?!\w*_(warning|message|label|text|hint|note|error|title)\b)\w{0,40}"
                r"(\s*=\s*|[\"']?:\s*)[\"']?(None|null|~|0(?![.\d])|-1(?![.\d])|never|"
                r"forever|inf)\b", re.I)),
    ("token validation turned off (C2)",
     re.compile(r"[\"']?verify_(iss|aud|signature|exp)[\"']?\s*[=:]\s*False|"
                r"verify_signature[\"']?\s*:\s*false", re.I)),
    ("identity provider accepts any tenant (C2)",
     re.compile(r"login\.microsoftonline\.com/(common|organizations)\b|"
                r"tenant\w{0,20}[\"']?\s*[=:]\s*[\"'](common|organizations)[\"']|"
                r"(tenant|authority)\w{0,20}[^\n]{0,80}(\bget\w*\(|\bdefault\b|\bor\b|\?\?|\|\|)"
                r"[^\n]{0,60}[\"'](common|organizations)[\"']", re.I)),
    ("TLS verification or database TLS turned off (C1)",
     re.compile(r"\bverify\s*=\s*False\b|sslmode\s*=\s*(disable|allow)\b|"
                r"rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['\"]?0",
                re.I)),
    ("consent or optional-purpose flag defaults to on (B2, B7)",
     re.compile(r"(consent|opt_?in|marketing|newsletter|promotional|"
                r"(?:email|mail|newsletter|marketing|sms|whatsapp)_?subscri\w*|"
                r"subscri\w*?_(?:to_)?(?:newsletter|marketing|emails?|updates|offers|mailing\w*|sms)|"
                r"_emails?_enabled|"
                r"tracking_enabled|analytics_enabled)\w*[\"']?[^\n]{0,120}?"
                r"(\bdefault\s*=\s*True\b|server_default\s*=\s*(sa\.)?(true\(\)|text\(\s*"
                r"[\"'](true|1)|[\"'](true|1)[\"'])|\bdefault\s+(true|1)\b|\bdefault:\s*true\b|"
                r"@default\(true\))", re.I)),
    ("consent flag set to true by code (B2, B3)",
     re.compile(r"\.\w*(consent|opt_?in)\w*\s*=\s*(True|true)\b")),
    ("one-time token in URL query string (C6)",
     re.compile(r"[?&](token|reset_token|verify_token|verification_token|otp|magic_token|"
                r"login_token|code)=(\{|\$\{|[\"'`]\s*\+|%s|<%|\{\{)", re.I)),
]
NEVER_DELETED = re.compile(r"never (be )?(deleted|purged|erased|removed)(?! (without|unless|"
                           r"until|before|by mistake))|nothing is (ever )?"
                           r"deleted|kept forever|keeps? forever|retain(ed)? indefinitely|"
                           r"kept,? never deleted|archiv\w* (instead of|rather than) delet|"
                           r"no retention (limit|policy)", re.I)
DELETION = re.compile(r"\b(delete|purge|erase|anonymi[sz]e|redact|retention|ttl|expire[sd]?|"
                      r"cleanup|soft_?delete|deleted_at|lifecycle)\b", re.I)
CONSENT = re.compile(r"consent|privacy_?notice|withdraw|opt_?(in|out)|grievance|"
                     r"data_?protection|dpdp|gdpr|data_?subject|dsar|nominee|nominat", re.I)
# A file that is mostly a list of string literals (domain lists, word lists): kind patterns
# match its words, not personal data fields, so it is not counted in "personal data by kind".
LITERAL_LINE = re.compile(r"""^\s*["'][^"'\n]{1,80}["']\s*,?\s*$""")
REGION = re.compile(r"\b(region|aws_region|aws_default_region|location)\b[\"']?\s*[=:]\s*"
                    r"[\"']?((?:af|ap|ca|eu|il|me|mx|sa|us)-(?:gov-)?[a-z]+-\d|"
                    r"(?:asia|europe|us|northamerica|southamerica|australia|me|africa)-"
                    r"[a-z]+\d)\b", re.I)
REGION_LITERAL = re.compile(r"[\"']((?:af|ap|ca|eu|il|me|mx|sa|us)-(?:gov-)?(?:north|south|east|"
                            r"west|central|northeast|southeast|northwest|southwest)-\d)[\"']")
# Tables (E3): defined by raw SQL, Alembic or ORM, compared with names used in deletion code.
TABLE_DEF = re.compile(r"create\s+table\s+(?:if\s+not\s+exists\s+)?[\"'`]?(?:\w+\.)?[\"'`]?"
                       r"(\w+)|\bcreate_table\(\s*[\"'](\w+)|__tablename__\s*=\s*[\"'](\w+)|"
                       r"@@map\(\s*\"(\w+)\"|@Table\(\s*name\s*=\s*\"(\w+)\"", re.I)
CLASS_LINE = re.compile(r"^\s*(?:export\s+)?(?:class|model)\s+(\w+)")
DELETION_LINE = re.compile(r"\b(delete|deleted|deleting|purge\w*|erase\w*|truncate|"
                           r"drop_partition|detach\s+partition|retention\w*|anonymi[sz]\w*|"
                           r"redact\w*|cleanup|clean_up|expire\w*)\b|delete_?from|\.delete\(",
                           re.I)
DELETION_PATH = re.compile(r"delet|purg|erasure|eras|retention|cleanup|housekeep|gdpr|dpdp|"
                           r"privacy|lifecycle", re.I)
MIGRATION_PATH = re.compile(r"(^|/)(migrations?|alembic|versions|schema|ddl)/|\.sql$", re.I)
DELETE_CALL = re.compile(r"\bdelete\s+from\b|\.delete\(|\bdelete\(|\bpurge\w*\(|\berase\w*\(|"
                         r"\btruncate\b|\bdrop_partition|\bdetach\s+partition", re.I)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
TABLE_SKIP = {"alembic_version", "schema_migrations", "migrations", "django_migrations",
              "knex_migrations", "flyway_schema_history", "_prisma_migrations"}
# Personal columns: a person's data, or a reference to a person (E3).
PERSON_REF = re.compile(r"\b\w*(user|candidate|applicant|person|customer|employee|member|patient|"
                        r"student|principal|owner|author|actor|subject|guest|contact)_?id\b|"
                        r"ip_?address|user_?agent|created_by|uploaded_by", re.I)
CASCADE_FK = re.compile(r"[\"'](\w+)\.\w+[\"'][^\n]{0,160}?ondelete\s*=\s*[\"']cascade|"
                        r"references\s+[\"'`]?(?:\w+\.)?[\"'`]?(\w+)[^,\n]{0,120}?"
                        r"on\s+delete\s+cascade", re.I)
COLUMN_LINE = re.compile(r"\bColumn\s*\(|mapped_column\s*\(|^\s*[\"'`]?\w+[\"'`]?\s+(?:int|integer|"
                         r"bigint|smallint|serial|bigserial|text|varchar|char|uuid|bool|boolean|"
                         r"timestamp|timestamptz|date|jsonb?|numeric|decimal|float|double|real|"
                         r"bytea|blob|inet)\b|^\s*\w+\s+(String|Int|BigInt|Boolean|DateTime|Json|"
                         r"Float|Decimal|Bytes)\b", re.I)

#: Lead lists every file result carries. Detectors add their own (Detector.lists).
CORE_LISTS = ("never_deleted", "config_risks", "logs_with_pii", "secrets", "routes_no_auth",
              "auth_middleware", "scheduled_jobs", "iac_risks", "redaction_coverage", "routes",
              "detector_errors")
ALL_LISTS = CORE_LISTS + tuple(k for d in REGISTRY for k in d.lists if k not in CORE_LISTS)

_PATTERNS: dict = {}


def _init_patterns(extra: dict | None, profile_name: str = "dpdp") -> None:
    profile.use(profile_name)
    """Compile the kind patterns once per process (the main one, or each worker)."""
    extra = extra or {}
    # Kind patterns are lower-case and run on the lower-cased line: much faster than re.I.
    _PATTERNS["pii"] = {k: re.compile(v) for k, v in {**PII, **extra.get("pii", {})}.items()}
    _PATTERNS["third"] = {k: re.compile(v) for k, v in
                          {**THIRD_PARTY, **extra.get("third_parties", {})}.items()}


def new_result(rel: str) -> dict:
    r: dict = {
        "rel": rel, "tree": None, "pii": defaultdict(int), "third": set(), "personal_emails": 0,
        "del_file": False, "deletion_words": set(), "deletion_hits": 0, "tables": [],
        "regions": defaultdict(set), "deletion_code": 0, "consent_code": 0, "routes_total": 0,
        "flags": set(),
    }
    for key in ALL_LISTS:
        r[key] = []
    return r


def analyse_file(path: str, rel: str) -> dict | None:
    """Everything the scan learns from one file's text. Self-contained, so it can run in a
    worker process; scan() merges the results in file order, which keeps the output identical
    whatever the number of workers."""
    text = read_text(path)
    if text is None:
        return None
    f = FileInfo(rel, text)
    r = new_result(rel)
    pii_re, third_re = _PATTERNS["pii"], _PATTERNS["third"]
    is_doc, test, lines = f.is_doc, f.test, f.lines
    if f.is_py and not test:
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            tree = None
        if tree is not None:  # small summaries, not the tree: cheap to send between processes
            r["tree"] = {"assigns": py_module_assigns(tree), "funcs": py_func_summary(tree),
                         "mounts": py_mounts_in(tree)}
    literal = sum(1 for x in lines if LITERAL_LINE.match(x))
    data_list = len(lines) >= 100 and literal >= 0.8 * len(lines)
    in_migration = bool(MIGRATION_PATH.search(rel))
    del_file = (bool(DELETION_PATH.search(rel)) and not in_migration
                and not test and len(DELETE_CALL.findall(text)) >= 3)
    r["del_file"] = del_file
    if del_file:
        r["deletion_words"].update(w.lower() for w in IDENT.findall(text))
    current_class = ""
    for i, line in enumerate(lines, 1):
        low = line.lower()
        if not data_list:
            for kind, pat in pii_re.items():
                if pat.search(low):
                    r["pii"][kind] += 1
        for kind, pat in third_re.items():
            if kind not in r["third"] and pat.search(low):
                r["third"].add(kind)
        if "@" in line and not data_list:
            r["personal_emails"] += sum(1 for _ in CONSUMER_EMAIL.finditer(line))
        if test:
            continue
        if not is_doc:
            cm = CLASS_LINE.match(line)
            if cm:
                current_class = cm.group(1)
            tm = TABLE_DEF.search(line)
            if tm:
                name = next(g for g in tm.groups() if g).lower()
                r["tables"].append([name, f"{rel}:{i}", current_class.lower()
                                    if "__tablename__" in line or "@@map" in line else "", i])
            if not del_file and not in_migration and DELETION_LINE.search(line):
                r["deletion_words"].update(w.lower() for w in IDENT.findall(line))
                if DELETE_CALL.search(line):
                    r["deletion_hits"] += 1
            for gm in REGION.finditer(line):
                r["regions"][gm.group(2).lower()].add(rel)
            if f.is_iac:
                for gm in REGION_LITERAL.finditer(line):
                    r["regions"][gm.group(1).lower()].add(rel)
        if NEVER_DELETED.search(line):
            r["never_deleted"].append(f"{rel}:{i}")
        if CONFIG_HINT.search(low):
            for label, pat in CONFIG_RISK:
                probe = SUBPROCESS_CAPTURE.sub("", line) if label.startswith("content") else line
                if not pat.search(probe):
                    continue
                if label.startswith("TLS") and LOCAL_HOST.search(line):
                    continue  # a database or service on this host
                r["config_risks"].append(f"{rel}:{i} {label}")
        if is_doc:
            continue
        if LOG_CALL.search(line) and LOG_PII.search(line):
            r["logs_with_pii"].append(f"{rel}:{i}")
        if DELETION.search(line):
            r["deletion_code"] += 1
        if CONSENT.search(line):
            r["consent_code"] += 1
        if SECRET_LINE.search(line):
            r["secrets"].append(f"{rel}:{i} (secret-like value; not printed)")
    _table_details(r, lines, pii_re)
    for d in REGISTRY:
        if (test and not d.include_tests) or (is_doc and not d.include_docs):
            continue
        try:
            if d.wants(f):
                d.file(f, r)
        except Exception as exc:  # noqa: BLE001 - one detector's bug must not stop the scan
            r["detector_errors"].append(f"{rel}: detector {d.name} failed "
                                        f"({type(exc).__name__}); its leads for this file are "
                                        f"missing")
    return r


def _table_details(r: dict, lines: list, pii_re: dict) -> None:
    """For each table defined in the file: how many columns its definition shows, whether any
    is personal, and which tables it cascades from on delete."""
    starts = [t[3] for t in r["tables"]]
    for n, t in enumerate(r["tables"]):
        end = starts[n + 1] - 1 if n + 1 < len(starts) else min(len(lines), t[3] + 80)
        first = t[3] - 1
        if t[2]:  # an ORM class: its columns may come before __tablename__
            while first > 0 and not CLASS_LINE.match(lines[first]):
                first -= 1
        block = lines[first:end]
        body = "\n".join(block)
        columns = sum(1 for x in block if COLUMN_LINE.search(x))
        personal = bool(PERSON_REF.search(body)) or any(
            pat.search(body.lower()) for pat in pii_re.values())
        cascades = sorted({(c.group(1) or c.group(2)).lower() for c in CASCADE_FK.finditer(body)})
        t[3] = (columns, personal, cascades)


def _analyse_item(item: tuple) -> dict | None:
    return analyse_file(*item)


def analyse_all(items: list, jobs: int, extra: dict | None, profile_name: str = "dpdp") -> list:
    """analyse_file over every item, in order: in worker processes when there are enough files
    and the platform allows it, otherwise (or on any failure to start workers) in this one."""
    _init_patterns(extra, profile_name)
    if jobs > 1 and len(items) >= PARALLEL_MIN_FILES:
        try:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(max_workers=jobs, initializer=_init_patterns,
                                     initargs=(extra, profile_name)) as ex:
                return list(ex.map(_analyse_item, items, chunksize=16))
        except Exception as exc:  # noqa: BLE001 - sandboxes may forbid processes; fall back
            print(f"scan.py: worker processes unavailable ({type(exc).__name__}); "
                  f"scanning in one process", file=sys.stderr)
    return [analyse_file(path, rel) for path, rel in items]

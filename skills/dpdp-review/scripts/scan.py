#!/usr/bin/env python3
"""Read-only scanner for a DPDP review: lists leads, not findings.

Walks a repository and reports where these appear: personal-data fields, git-tracked data files
that may hold real people's data, third-party services (processors), privacy-relevant config
switches (content capture in tracing, retention left unset, token validation turned off,
consent flags defaulting on, tokens in URLs), infrastructure settings (log retention, backups,
encryption, secrets in plain environment values, regions), tables that deletion code never
names, scheduled jobs, personal-looking emails in source and git history, redaction coverage of
Indian identifiers, statements that data is never deleted, logging of personal data, browser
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
                           [--no-git] [--git-history] [--jobs N]

--patterns adds kinds for a sector or product without editing this file. Patterns are matched
against the lower-cased line, so write them in lower case. For example
    {"pii": {"booking_ref": "booking_?(ref|id)"}, "third_parties": {"crm": "acmecrm"}}
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import stat
import struct
import subprocess
import sys
from collections import defaultdict
from urllib.parse import urlsplit

SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "env", "__pycache__", ".next", "dist", "build",
    "out", "target", "vendor", ".mypy_cache", ".pytest_cache", ".ruff_cache", "coverage",
    ".terraform", ".idea", ".vscode", "site-packages", ".turbo", ".cache",
    ".aws-sam", "cdk.out", ".serverless", ".svelte-kit", ".nuxt", ".output", ".vercel",
}
CODE_EXT = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".go", ".rb", ".php",
    ".cs", ".rs", ".swift", ".dart", ".sql", ".prisma", ".graphql", ".yaml", ".yml", ".toml",
    ".json", ".env", ".ini", ".cfg", ".conf", ".tf", ".html", ".htm", ".vue", ".svelte", ".sh", ".md",
    ".template", ".tpl", ".example", ".sample", ".j2", ".tfvars", ".properties",
}
MAX_BYTES = 1_000_000

# Personal-data kinds. Sensitive kinds first: they raise severity in the review. Patterns avoid
# bare words that are common in code for other reasons (uid, signature, fingerprint, health).
PII = {
    "aadhaar": r"aadhaa?r|\buidai\b",
    "pan": r"\bpan_?(no|number|card)\b|\bpan\b(?=\s*[:=])",
    "passport": r"passport",
    "bank": r"bank_?account|account_?number|\bifsc\b|\bupi_?id\b|\biban\b|card_?number",
    "salary": r"salary|\bctc\b|payslip|payroll",
    "health": r"\bmedicals?\b|medical_|health_?(record|condition|data|history|insurance|info)|"
              r"diagnos(is|es|ed)(?![a-z])|disabilit|blood_?group|allerg|prescription|"
              r"sick_?leave|pregnan",
    "biometric_photo": r"biometric|face_?(id|scan|image|embedding|match)|"
                       r"fingerprint_?(scan|image|template|data)|\bphoto(graph)?s?\b|"
                       r"profile_?(pic|photo|image)|selfie|"
                       r"\b(e|digital|wet|scanned)_?signature|signature_?(image|file|url|blob)",
    "child": r"\bminors\b|is_?minor|minor_?(age|consent)|guardian_?(name|consent|id)|"
             r"parent(al)?_?consent|under_?18|is_?child|child_?(name|dob|age)",
    "religion_caste": r"religion|\bcaste\b|community_category",
    "dob_age": r"date_?of_?birth|\bdob\b|birth_?date",
    "location": r"latitude|longitude|geoloc|\bgps\b",
    "contact": r"\bemail\b|e_?mail_?address|\bphone\b|mobile_?(no|number)?\b|whatsapp|"
               r"\baddress\b",
    "person_name": r"first_?name|last_?name|full_?name|surname|given_?name",
    "employee_hr": r"employee_?(id|code|no|number)|staff_?(id|code|no)|\bemp_?(id|code)\b|"
                   r"\broster|leave_?(type|balance|request)|resign|terminat(ion|ed)_?date|"
                   r"appraisal|performance_?review|attendance",
    "customer_ids": r"customer_?(id|name|number)|client_?(id|name)|member(ship)?_?(id|no)|"
                    r"loyalty_?(id|number)|account_?holder",
    "identity_other": r"voter_?id|driving_?licen[cs]e|\bssn\b|national_?id",
    "free_text_docs": r"resume|résumé|\bcv\b|cover_?letter|transcript",
    "network_ids": r"ip_?address|user_?agent|device_?id|advertising_?id|\bgaid\b|\bidfa\b",
}
THIRD_PARTY = {
    "llm": r"anthropic|openai|bedrock|vertexai|generativeai|mistral|cohere|groq|together\.ai|"
           r"litellm",
    "speech": r"deepgram|assemblyai|elevenlabs|audio\.transcriptions|audio\.speech|"
              r"speech_?to_?text|text_?to_?speech|polly",
    "email_sms": r"sendgrid|mailgun|\bses\b|smtp|twilio|msg91|textlocal|gupshup|whatsapp|"
                 r"graph\.microsoft\.com|gmail",
    "storage": r"boto3|\bs3\b|cloudfront|azure\.storage|google\.cloud\.storage|cloudinary|"
               r"onedrive|sharepoint|dropbox|firebase",
    "analytics": r"gtag|google-analytics|googletagmanager|mixpanel|@amplitude|amplitude\.(com|"
                 r"init|getinstance)|segment\.(io|com)|hotjar|clarity\.ms|posthog|heap\.io|"
                 r"fullstory|logrocket|facebook\.net|fbq\(|react-ga|reactga\.|datalayer\.push|"
                 r"[\"'`](g-[a-z0-9]{10}|aw-\d{9,11})[\"'`/]|connect\.facebook|"
                 r"linkedin\.com/insight|snap\.licdn",
    "observability": r"sentry|datadog|newrelic|honeycomb|opentelemetry|otlp|logtail|"
                     r"bugsnag|langfuse|langsmith|helicone|traceloop|arize|openlit|"
                     r"wandb|weave\.init",
    "esign_kyc": r"docusign|zoho\s*sign|zohosign|leegality|digio|signzy|idfy|authbridge|"
                 r"digilocker|karza",
    "payments": r"razorpay|stripe|paytm|cashfree|payu|phonepe",
    "calendar_crm": r"googleapis\.com/calendar|calendar\.google|hubspot|salesforce|zoho\.(com|in)",
    "identity_provider": r"login\.microsoftonline|\bmsal|auth0|okta|cognito|keycloak|"
                         r"accounts\.google\.com|firebase/auth",
    "captcha_fonts": r"challenges\.cloudflare\.com|turnstile|recaptcha|hcaptcha|"
                     r"fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit",
    "chat_webhooks": r"hooks\.slack\.com|slack_?webhook|discord(app)?\.com/api/webhooks|"
                     r"outlook\.office\.com/webhook|webhook\.office\.com",
}

LOG_CALL = re.compile(r"\b(log(ger)?\.(debug|info|warning|warn|error|exception|critical)|"
                      r"logging\.\w+|print\(|console\.(log|info|warn|error)|puts |fmt\.Print)")
LOG_PII = re.compile(r"email|phone|mobile|aadhaa?r|pan\b|passport|resume|address|dob|"
                     r"request\.(body|json|form)|payload|prompt|question|answer|\.name\b|"
                     r"full_?name|\bip\b|client_?ip", re.I)

# Browser side (C6, C8, J1, G1).
CLIENT_STORE = re.compile(r"(localStorage|sessionStorage|\bstorage|localforage)\.setItem\s*\(|"
                          r"indexedDB\.open\s*\(|document\.cookie\s*=")
KEY_HAS_IDENTITY = re.compile(r"setItem\s*\(\s*`[^`]*\$\{[^}]*(email|phone|user|name)[^}]*\}|"
                              r"setItem\s*\([^,]*\+\s*\w*(email|phone|user|name)", re.I)
TOKEN_IN_STORAGE = re.compile(r"(localStorage|sessionStorage)\.setItem\s*\(\s*['\"`]"
                              r"[^'\"`]*(token|jwt|auth|session|api_?key|secret)", re.I)
# Client state libraries that persist to localStorage (zustand persist, redux-persist).
PERSIST_STORE = re.compile(r"\bpersist\s*\(|createJSONStorage\s*\(|persistReducer\s*\(")
JS_EXT = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte")
BROWSER_PROCESSOR = re.compile(r"webkitSpeechRecognition|new\s+SpeechRecognition|"
                               r"speechSynthesis\.speak|navigator\.geolocation|getUserMedia")
XSS_SINK = re.compile(r"dangerouslySetInnerHTML|\.innerHTML\s*=|\bv-html\b|"
                      r"bypassSecurityTrust")
# A <script> or <link> tag (bounded, so a huge unclosed tag cannot backtrack), then its URL.
# Only the host name is ever printed: a URL can carry credentials or keys.
EXTERNAL_TAG = re.compile(r"<(script|link)\b([^<>]{0,4000})>", re.I)
TAG_URL = re.compile(r"\b(?:src|href)\s*=\s*[\"']((?:https?:)?//[^\"'\s]{1,2000})[\"']", re.I)
# Front-end frameworks whose pages are built from JS, not .html files (CSP lives in their config).
WEB_APP_FILE = re.compile(r"(^|/)(next\.config\.\w+|vite\.config\.\w+|nuxt\.config\.\w+|"
                          r"svelte\.config\.\w+|angular\.json|remix\.config\.\w+|"
                          r"astro\.config\.\w+|gatsby-config\.\w+)$")
CSP = re.compile(r"Content-Security-Policy", re.I)
CSP_SCRIPT_SRC = re.compile(r"script-src\s+([^;\"`\n]{1,200})", re.I)
CONFIG_HINT = re.compile(r"trac|telemetry|otel|span|observab|langfuse|langsmith|content|"
                         r"capture|send_default_pii|log_|retention|expir|ttl|verify|tenant|"
                         r"sslmode|rejectunauthorized|tls_reject|microsoftonline|consent|opt_?in|"
                         r"marketing|newsletter|promotional|subscri|_enabled|token=|otp=|code=")
BROWSER_HINT = re.compile(r"setItem|indexedDB|cookie|Speech|geolocation|getUserMedia|innerHTML|"
                          r"InnerHTML|v-html|bypassSecurity|persist|createJSONStorage")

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
     re.compile(r"(consent|opt_?in|marketing|newsletter|promotional|subscri\w*|_emails?_enabled|"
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
                     r"data_?protection|dpdp|nominee|nominat", re.I)

# Routes (C2).
OPEN_BY_DESIGN = re.compile(r" (GET|HEAD|API_ROUTE|ADD_API_ROUTE) (/|(/[\w.{}-]+)*/(health\w*|"
                            r"ready\w*|live\w*|ping|healthcheck|status))$", re.I)
AUTH_NAME = re.compile(r"auth|user|login|permission|\bperm|token|session|require|verify|guard|"
                       r"role|scope|principal|current|api_?key|bearer|admin|protect|access|"
                       r"security|jwt|oauth|claims|identity|signed|service_?key", re.I)
PY_ROUTE_METHODS = {"get", "post", "put", "patch", "delete", "api_route", "route", "websocket",
                    "head", "options"}
JS_ROUTE = re.compile(r"\b(app|router|\w+Router|server|api)\.(get|post|put|patch|delete|all)"
                      r"\(\s*(['\"`])([^'\"`]+)\3\s*,(.*)")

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
SNIFF_EMAIL_IGNORE = re.compile(r"@(example\.(com|org|net)|[\w.-]*\.(invalid|test|local|example)"
                                r"|localhost|users\.noreply\.github\.com)$", re.I)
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

TEST_PART = re.compile(r"(^|/)(tests?|__tests__|spec|specs|e2e|cypress|playwright)/|"
                       r"(^|/)test_[^/]*\.py$|_test\.(py|go)$|\.(test|spec)\.[jt]sx?$")


# Personal-looking addresses at consumer mail domains in source, tests and history (C6).
CONSUMER_EMAIL = re.compile(r"[a-z0-9._%+-]{1,64}@(gmail|googlemail|yahoo|ymail|hotmail|outlook|"
                            r"live|msn|icloud|me|aol|proton|protonmail|rediffmail|zoho|gmx)"
                            r"\.(com|in|co\.in|co\.uk|me|net)\b", re.I)
CONSUMER_EMAIL_GIT = (r"[a-z0-9._%+-]+@(gmail|googlemail|yahoo|ymail|hotmail|outlook|live|icloud|"
                      r"aol|proton|protonmail|rediffmail|zoho)\.(com|in|me)")

# A file that is mostly a list of string literals (domain lists, word lists): kind patterns
# match its words, not personal data fields, so it is not counted in "personal data by kind".
LITERAL_LINE = re.compile(r"""^\s*["'][^"'\n]{1,80}["']\s*,?\s*$""")

# Infrastructure as code (C1, C4, C5, G3).
IAC_EXT = (".tf", ".tf.json", ".yml", ".yaml", ".json", ".template", ".tfvars")
LOG_RETENTION = re.compile(r"\b(retention_in_days|retentionindays|retention_days|"
                           r"log_retention_days|logretentiondays)\b[\"']?\s*[=:]\s*[\"']?(\d+)",
                           re.I)
IAC_RISK = [
    ("backups turned off (C5)",
     re.compile(r"\b(backup_retention_period|backupretentionperiod)\b[\"']?\s*[=:]\s*[\"']?0\b",
                re.I)),
    ("storage encryption turned off (C1)",
     re.compile(r"\b(storage_encrypted|storageencrypted|encrypted)\b[\"']?\s*[=:]\s*[\"']?false\b",
                re.I)),
    ("bucket or log store can be destroyed with its contents (C4, C5)",
     re.compile(r"\bforce_destroy\s*=\s*true\b|autoDeleteObjects\s*:\s*true", re.I)),
    ("database deletion protection off (C5)",
     re.compile(r"\b(deletion_protection|deletionprotection)\b[\"']?\s*[=:]\s*[\"']?false\b",
                re.I)),
    ("database or bucket publicly accessible (C1, C2)",
     re.compile(r"\bpublicly_accessible\s*=\s*true\b|\bpubliclyaccessible\b[\"']?\s*:\s*true\b|"
                r"acl\s*=\s*[\"']public-read", re.I)),
]
# A secret-named variable given as a plain value in a container or task definition.
PLAIN_ENV_SECRET = re.compile(
    r"[\"']?name[\"']?\s*[=:]\s*[\"']([A-Z][A-Z0-9_]*(PASSWORD|SECRET|PRIVATE_KEY|API_KEY|"
    r"ENCRYPTION_KEY|ACCESS_KEY|TOKEN|DSN|CREDENTIALS?)[A-Z0-9_]*)[\"']\s*,?\s*[\"']?value[\"']?"
    r"\s*[=:]")
DB_RESOURCE = re.compile(r"resource\s+\"(aws_db_instance|aws_rds_cluster)\"")
AUDIT_TRAIL = re.compile(r"aws_cloudtrail|AWS::CloudTrail|google_logging_project_sink|"
                         r"azurerm_monitor_diagnostic_setting", re.I)
AWS_PROVIDER = re.compile(r"provider\s+\"aws\"|hashicorp/aws")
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

# Scheduled jobs (E2).
SCHEDULE = re.compile(r"schedule_expression|ScheduleExpression|aws_scheduler_schedule|"
                      r"aws_cloudwatch_event_rule|beat_schedule|crontab\(|\.add_job\(|"
                      r"@scheduled_job|BackgroundScheduler|AsyncIOScheduler|node-cron|"
                      r"cron\.schedule\(|^\s*-\s*cron:\s|@Scheduled\(|@repeat_every|"
                      r"CronJob\b|kind:\s*CronJob|\"schedule\"\s*:\s*\"")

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


def is_test(rel: str) -> bool:
    return bool(TEST_PART.search(rel))


def is_regular(path: str) -> bool:
    """A regular file, not a symlink, pipe, socket or device (a pipe would block a read)."""
    try:
        return stat.S_ISREG(os.lstat(path).st_mode)
    except OSError:
        return False


def inside(root: str, path: str) -> bool:
    """True when the real path (all symlinks resolved, parents included) stays under root."""
    real = os.path.realpath(path)
    return real == root or real.startswith(root.rstrip(os.sep) + os.sep)


def iter_files(root: str):
    """(path, rel, read_content) for every regular file: content is read for code and config;
    other files are yielded only so their names can be checked (key files, for instance)."""
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames
                             if d not in SKIP_DIRS and not d.startswith(".venv"))
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            if not is_regular(path):
                continue
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            ext = os.path.splitext(name)[1].lower()
            content = (ext in CODE_EXT or name.startswith(".env") or name.endswith(".env")
                       or name in {"Dockerfile", "Procfile"})
            yield path, rel, content


def read_bytes(path: str, limit: int = MAX_BYTES) -> bytes | None:
    """Read a regular file of at most `limit` bytes without following a symlink or blocking on
    a pipe: lstat first, open with O_NOFOLLOW and O_NONBLOCK where the platform has them, and
    check the opened descriptor is still a regular file."""
    if not is_regular(path):
        return None
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit:
            return None
        with os.fdopen(fd, "rb", closefd=False) as f:
            return f.read(limit + 1)
    except OSError:
        return None
    finally:
        os.close(fd)


def read_text(path: str) -> str | None:
    raw = read_bytes(path)
    if raw is None or len(raw) > MAX_BYTES:
        return None
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    if raw[:3] == b"\xef\xbb\xbf":
        raw = raw[3:]
    if b"\x00" in raw[:4096]:
        return None
    return raw.decode("utf-8", errors="replace")


# ---------------------------------------------------------------------------------------- git

def split_lines(text: str) -> list[str]:
    """Lines as an editor numbers them: split on \\n only (str.splitlines also splits on form
    feeds and other separators, which shifts line numbers), dropping a trailing \\r."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [x[:-1] if x.endswith("\r") else x for x in lines]


def git_dir(root: str) -> str | None:
    """The repository's git directory, from .git or a `gitdir:` file (worktrees, submodules)."""
    dot = os.path.join(root, ".git")
    if os.path.isdir(dot) and not os.path.islink(dot):
        return dot
    raw = read_bytes(dot, 4096)
    if raw and raw.startswith(b"gitdir:"):
        target = raw[7:].decode("utf-8", errors="replace").strip()
        target = os.path.normpath(os.path.join(root, target))
        return target if os.path.isdir(target) else None
    return None


def git_tracked(root: str) -> set[str] | None:
    """Paths in the git index, read in Python: no git process, so nothing the repository
    configures (hooks, fsmonitor, filters, signature programs) can run. Supports index versions
    2-4 with SHA-1 or SHA-256 object names. Returns None when there is no index or it uses a
    feature this reader does not follow (split index)."""
    gdir = git_dir(root)
    if gdir is None:
        return None
    if any(n.startswith("sharedindex.") for n in os.listdir(gdir)):
        return None
    config = (read_bytes(os.path.join(gdir, "config"), 1_000_000) or b"").lower()
    hash_len = 32 if re.search(rb"objectformat\s*=\s*sha256", config) else 20
    data = read_bytes(os.path.join(gdir, "index"), 512 * 1024 * 1024)
    if not data or len(data) < 12 or data[:4] != b"DIRC":
        return None
    version, count = struct.unpack(">II", data[4:12])
    if version not in (2, 3, 4):
        return None
    paths: set[str] = set()
    pos, prev = 12, b""
    fixed = 40 + hash_len  # ctime, mtime, dev, ino, mode, uid, gid, size, then the object name
    try:
        for _ in range(count):
            start = pos
            flags = struct.unpack(">H", data[pos + fixed:pos + fixed + 2])[0]
            pos += fixed + 2
            if version >= 3 and flags & 0x4000:
                pos += 2  # extended flags
            if version == 4:
                byte = data[pos]  # bytes to drop from the previous path: git's varint
                pos += 1
                strip = byte & 0x7F
                while byte & 0x80:
                    strip += 1
                    byte = data[pos]
                    pos += 1
                    strip = (strip << 7) + (byte & 0x7F)
                end = data.index(b"\0", pos)
                name = prev[:len(prev) - strip] + data[pos:end]
                pos = end + 1
            else:
                end = data.index(b"\0", pos)
                name = data[pos:end]
                pos = start + ((end - start + 8) & ~7)
            prev = name
            paths.add(name.decode("utf-8", errors="replace"))
    except (struct.error, ValueError, IndexError):
        return None
    return paths


def find_git(root: str) -> str | None:
    """git from PATH by absolute path, never from the current directory or the scanned
    repository (Windows would otherwise run a git.exe committed at the repository root)."""
    names = ["git.exe", "git.cmd"] if os.name == "nt" else ["git"]
    cwd = os.path.realpath(os.getcwd())
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry or not os.path.isabs(entry) or os.path.realpath(entry) == cwd:
            continue
        for name in names:
            cand = os.path.join(entry, name)
            if os.path.isfile(cand) and os.access(cand, os.X_OK) and not inside(root, cand):
                return cand
    return None


# Settings that would let the repository's own configuration start a program during
# `git log`, overridden on the command line (which takes precedence over every config file).
GIT_SAFE_CONFIG = [
    "core.fsmonitor=false", f"core.hooksPath={os.devnull}", "core.untrackedCache=false",
    "log.showSignature=false", f"gpg.program={os.devnull}", f"gpg.ssh.program={os.devnull}",
    f"gpg.x509.program={os.devnull}", "protocol.allow=never", f"core.sshCommand={os.devnull}",
    f"core.gitProxy={os.devnull}", "credential.helper=", f"core.askPass={os.devnull}",
    f"core.alternateRefsCommand={os.devnull}", "diff.external=", "core.pager=cat",
]


def history_refused(root: str) -> str:
    """Why the history sweep will not run on this repository, or "" when it may."""
    gdir = git_dir(root)
    if gdir is None:
        return "not a git repository"
    config = (read_bytes(os.path.join(gdir, "config"), 1_000_000) or b"").lower()
    if re.search(rb"partialclone|promisor\s*=\s*true", config):
        return "partial clone: reading history could fetch from a remote"
    return ""


def git(root: str, *args: str) -> str | None:
    """Run a read-only git command for the opt-in history sweep. git is found by absolute path
    outside the repository; the environment is stripped of GIT_* variables; lazy fetching,
    network protocols, hooks, fsmonitor, signature programs, pagers and external diff are
    switched off on the command line; text conversion is disabled per command."""
    exe = find_git(root)
    if exe is None:
        return None
    cmd = [exe]
    for item in GIT_SAFE_CONFIG:
        cmd += ["-c", item]
    cmd += ["-C", root, *args]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_PAGER="cat", GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_LAZY_FETCH="1", GIT_CONFIG_NOSYSTEM="1", GIT_ASKPASS=os.devnull,
               SSH_ASKPASS=os.devnull, GIT_PROTOCOL_FROM_USER="0")
    try:
        res = subprocess.run(cmd, capture_output=True, timeout=120, env=env, check=False,
                             stdin=subprocess.DEVNULL, cwd=os.path.dirname(exe))
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    return res.stdout.decode("utf-8", errors="replace")


def git_ever_committed(root: str, rel: str) -> bool:
    out = git(root, "log", "--all", "--no-show-signature", "--no-textconv", "--no-ext-diff",
              "--format=%h", "-n", "1", "--", rel)
    return bool(out and out.strip())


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
    emails = sum(1 for m in SNIFF_EMAIL.finditer(text)
                 if not SNIFF_EMAIL_IGNORE.search(m.group(0)))
    phones = len(SNIFF_PHONE.findall(text))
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
    return note


# ------------------------------------------------------------------------------------- routes

def _names_in(node: ast.AST) -> set[str]:
    return ({n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
            | {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)})


def _has_auth_depends(node: ast.AST, aliases: frozenset | set = frozenset()) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            fn = ast.unparse(n.func).split(".")[-1]
            if fn in {"Depends", "Security"} and n.args:
                arg = n.args[0]
                if AUTH_NAME.search(ast.unparse(arg)) or _names_in(arg) & aliases:
                    return True
    return False


def py_auth_aliases(trees: dict) -> set[str]:
    """Module-level names that stand for auth: X = Depends(get_current_user),
    READ = RequiresPermission("x"), CurrentUser = Annotated[User, Depends(...)]."""
    aliases: set[str] = set()
    for _ in range(3):  # resolve short chains (A = Requires(...); B = Depends(A))
        before = len(aliases)
        for tree in trees.values():
            for node in getattr(tree, "body", []):
                if isinstance(node, ast.Assign):
                    targets, value = node.targets, node.value
                elif isinstance(node, ast.AnnAssign) and node.value is not None:
                    targets, value = [node.target], node.value
                else:
                    continue
                auth_call = (isinstance(value, ast.Call)
                             and AUTH_NAME.search(ast.unparse(value.func).split(".")[-1]))
                if auth_call or _has_auth_depends(value, aliases):
                    aliases |= {t.id for t in targets if isinstance(t, ast.Name)}
        if len(aliases) == before:
            break
    return aliases


AUTH_BODY_CALL = re.compile(r"^(require_\w+|authenticate\w*|authori[sz]e\w*|verify_\w+|"
                            r"check_\w*(auth|perm|access|token|signature|key)\w*|"
                            r"compare_digest|validate_\w*(token|signature|key)\w*)$", re.I)


def _raises_unauthorised(fn: ast.AST) -> bool:
    """True when a function raises or returns 401 or 403 itself (an inline auth check)."""
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and any(
                kw.arg == "status_code" and re.search(r"\b(401|403)\b|HTTP_40[13]",
                                                      ast.unparse(kw.value))
                for kw in n.keywords):
            return True
        if isinstance(n, ast.Raise) and n.exc is not None:
            text = ast.unparse(n.exc)
            if re.search(r"\b(401|403)\b|HTTP_401|HTTP_403|Unauthori[sz]ed|Forbidden|"
                         r"PermissionDenied|AuthenticationFailed", text):
                return True
    return False


def _body_authed(fn: ast.AST, aliases: set[str]) -> bool:
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            name = ast.unparse(n.func).split(".")[-1]
            if AUTH_BODY_CALL.match(name) or name in aliases:
                return True
    return _raises_unauthorised(fn)


def py_func_summary(tree: ast.AST) -> list[tuple[str, bool, frozenset]]:
    """(name, raises 401/403 itself, names it calls) for each module-level function: all that
    py_auth_helpers needs, small enough to send back from a worker process."""
    out = []
    for node in getattr(tree, "body", []):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            calls = frozenset(ast.unparse(n.func).split(".")[-1] for n in ast.walk(node)
                              if isinstance(n, ast.Call))
            out.append((node.name, _raises_unauthorised(node), calls))
    return out


def py_auth_helpers(summaries: list) -> set[str]:
    """Module-level functions that raise 401 or 403, or call one that does: calling one is an
    auth check. Followed by name across modules, a few levels deep. Takes py_func_summary
    output for every module."""
    funcs = [f for summary in summaries for f in summary]
    helpers = {name for name, raises, _ in funcs if raises}
    for _ in range(3):
        before = len(helpers)
        for name, _, calls in funcs:
            if name not in helpers and calls & helpers:
                helpers.add(name)
        if len(helpers) == before:
            break
    return helpers


def py_module_assigns(tree: ast.AST) -> ast.Module:
    """The module-level assignments only: what py_auth_aliases reads."""
    body = [n for n in getattr(tree, "body", []) if isinstance(n, (ast.Assign, ast.AnnAssign))]
    return ast.Module(body=body, type_ignores=[])


def _deps_authed(call: ast.Call, aliases: set[str]) -> bool:
    return any(kw.arg == "dependencies" and (_has_auth_depends(kw.value, aliases)
                                             or bool(_names_in(kw.value) & aliases))
               for kw in call.keywords)


def _str_kw(call: ast.Call, *names: str) -> str:
    for kw in call.keywords:
        if (kw.arg in names and isinstance(kw.value, ast.Constant)
                and isinstance(kw.value.value, str)):
            return kw.value.value
    return ""


def module_stem(rel: str) -> str:
    parts = rel[:-3].split("/") if rel.endswith(".py") else rel.split("/")
    return parts[-2] if parts[-1] == "__init__" and len(parts) > 1 else parts[-1]


def py_include_prefixes(trees: dict) -> dict:
    """(module name, router variable) -> prefix given where another module mounts that router:
    app.include_router(users.router, prefix="/api/users") or
    app.register_blueprint(bp, url_prefix=...). Imports are followed by module name only, so a
    name used by two modules may get the wrong prefix; the file and line stay exact."""
    found: dict = {}
    for tree in trees.values():
        for key, prefix in py_mounts_in(tree):
            found.setdefault(key, prefix)
    return found


def py_mounts_in(tree: ast.AST) -> list[tuple[tuple, str]]:
    """The include_router / register_blueprint prefixes one module sets, in source order."""
    found: list = []
    imports: dict = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            last = (node.module or "").split(".")[-1]
            for alias in node.names:
                imports[alias.asname or alias.name] = (last, alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name.split(".")[-1]] = (
                    alias.name.split(".")[-1], None)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("include_router", "register_blueprint")
                and node.args):
            continue
        prefix = _str_kw(node, "prefix", "url_prefix")
        arg, key = node.args[0], None
        if not prefix:
            continue
        if isinstance(arg, ast.Attribute) and isinstance(arg.value, ast.Name):
            mod = imports.get(arg.value.id)
            stem = (mod[1] or mod[0]) if mod else arg.value.id
            key = (stem, arg.attr)
        elif isinstance(arg, ast.Name) and arg.id in imports:
            key = imports[arg.id]
        if key and key[1]:
            found.append((key, prefix))
    return found


def py_routes(rel: str, tree: ast.AST, aliases: set[str],
              mounts: dict | None = None) -> tuple[list, list, list]:
    """Return (all routes, routes with no auth signal, auth middleware sites) for one module.
    Paths carry the router's own prefix (APIRouter(prefix=...), Blueprint(url_prefix=...)) and
    the prefix it is mounted with elsewhere (py_include_prefixes)."""
    mounts = mounts or {}
    stem = module_stem(rel)
    authed_routers: set[str] = set()
    router_prefix: dict = {}
    middleware: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            if _deps_authed(node.value, aliases):
                authed_routers |= {t.id for t in node.targets if isinstance(t, ast.Name)}
            own = _str_kw(node.value, "prefix", "url_prefix")
            for t in node.targets:
                if isinstance(t, ast.Name):
                    router_prefix[t.id] = mounts.get((stem, t.id), "") + own
        if isinstance(node, ast.Call):
            fn = ast.unparse(node.func)
            if fn.endswith("add_middleware") and node.args and AUTH_NAME.search(
                    ast.unparse(node.args[0])):
                middleware.append(f"{rel}:{node.lineno} add_middleware")
            if fn.endswith("include_router") and _deps_authed(node, aliases):
                middleware.append(f"{rel}:{node.lineno} include_router with dependencies")
        if isinstance(node, ast.ClassDef) and AUTH_NAME.search(node.name) and any(
                "Middleware" in ast.unparse(b) for b in node.bases):
            middleware.append(f"{rel}:{node.lineno} class {node.name}")

    def func_authed(fn) -> bool:
        args = fn.args
        parts = list(args.defaults) + [d for d in args.kw_defaults if d is not None]
        parts += [a.annotation for a in args.args + args.kwonlyargs if a.annotation is not None]
        return (any(_has_auth_depends(p, aliases) or _names_in(p) & aliases for p in parts)
                or _body_authed(fn, aliases))

    routes, unauth = [], []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            route_decos, other_auth = [], False
            for d in node.decorator_list:
                call = d if isinstance(d, ast.Call) else None
                target = call.func if call else d
                if isinstance(target, ast.Attribute) and target.attr in PY_ROUTE_METHODS and call:
                    route_decos.append((target, call))
                elif AUTH_NAME.search(ast.unparse(target)):
                    other_auth = True
            for target, call in route_decos:
                path = ast.unparse(call.args[0]).strip("'\"") if call.args else "?"
                owner = target.value.id if isinstance(target.value, ast.Name) else ""
                path = router_prefix.get(owner, mounts.get((stem, owner), "")) + path
                authed = (other_auth or ast.unparse(target.value) in authed_routers
                          or func_authed(node) or _deps_authed(call, aliases))
                label = f"{rel}:{node.lineno} {target.attr.upper()} {path}"
                routes.append(label)
                if not authed:
                    unauth.append(label)
        elif isinstance(node, ast.Call) and ast.unparse(node.func).endswith("add_api_route"):
            path = ast.unparse(node.args[0]).strip("'\"") if node.args else "?"
            label = f"{rel}:{node.lineno} add_api_route {path}"
            routes.append(label)
            if not _deps_authed(node, aliases):
                unauth.append(label)
    return routes, unauth, middleware


# --------------------------------------------------------------------------------------- scan

_PATTERNS: dict = {}


def _init_patterns(extra: dict | None) -> None:
    """Compile the kind patterns once per process (the main one, or each worker)."""
    extra = extra or {}
    # Kind patterns are lower-case and run on the lower-cased line: much faster than re.I.
    _PATTERNS["pii"] = {k: re.compile(v) for k, v in {**PII, **extra.get("pii", {})}.items()}
    _PATTERNS["third"] = {k: re.compile(v) for k, v in
                          {**THIRD_PARTY, **extra.get("third_parties", {})}.items()}


def _external_resources(rel: str, text: str) -> list[str]:
    found = []
    for m in EXTERNAL_TAG.finditer(text):
        um = TAG_URL.search(m.group(2))
        if not um:
            continue
        url = um.group(1)
        host = urlsplit(url if not url.startswith("//") else "https:" + url).hostname or "?"
        line = text.count("\n", 0, m.start()) + 1
        sri = "integrity" in m.group(2).lower()
        found.append(f"{rel}:{line} {m.group(1).lower()} from {host}"
                     + ("" if sri else " (no integrity attribute)"))
    return found


def analyse_file(path: str, rel: str) -> dict | None:
    """Everything the scan learns from one file's text. Self-contained (it needs only the
    module's patterns), so it can run in a worker process; scan() merges the results in file
    order, which keeps the output identical whatever the number of workers."""
    text = read_text(path)
    if text is None:
        return None
    pii_re, third_re = _PATTERNS["pii"], _PATTERNS["third"]
    is_doc = rel.endswith(".md")
    test = is_test(rel)
    r: dict = {
        "rel": rel, "tree": None, "html": rel.endswith((".html", ".htm")),
        "web_app_file": bool(WEB_APP_FILE.search(rel)), "external_resources": [],
        "csp_found": [], "pii": defaultdict(int), "third": set(), "personal_emails": 0,
        "del_file": False, "deletion_words": set(), "deletion_hits": 0, "iac_audit": False,
        "iac_aws": False, "db_resource": False, "redaction_coverage": [], "tables": [],
        "regions": defaultdict(set), "deletion_code": 0, "consent_code": 0, "routes_total": 0,
        "routes_no_auth": [], "secrets": [],
    }
    for key in ("scheduled_jobs", "iac_risks", "never_deleted", "config_risks", "logs_with_pii",
                "client_storage", "storage_key_identity", "token_in_storage",
                "browser_processors", "xss_sinks"):
        r[key] = []
    if rel.endswith(".py") and not test:
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            tree = None
        if tree is not None:  # small summaries, not the tree: cheap to send between processes
            r["tree"] = {"assigns": py_module_assigns(tree), "funcs": py_func_summary(tree),
                         "mounts": py_mounts_in(tree)}
    if r["html"]:
        r["external_resources"] = _external_resources(rel, text)
    if CSP.search(text):
        m = CSP_SCRIPT_SRC.search(text)
        r["csp_found"].append(rel + (f": script-src {m.group(1).strip()}" if m else ""))
    lines = split_lines(text)
    literal = sum(1 for x in lines if LITERAL_LINE.match(x))
    data_list = len(lines) >= 100 and literal >= 0.8 * len(lines)
    is_iac = rel.endswith(IAC_EXT) and not is_doc
    is_js = rel.endswith(JS_EXT)
    in_migration = bool(MIGRATION_PATH.search(rel))
    del_file = (bool(DELETION_PATH.search(rel)) and not in_migration
                and not test and len(DELETE_CALL.findall(text)) >= 3)
    r["del_file"] = del_file
    if del_file:
        r["deletion_words"].update(w.lower() for w in IDENT.findall(text))
    if is_iac:
        r["iac_audit"] = bool(AUDIT_TRAIL.search(text))
        r["iac_aws"] = bool(AWS_PROVIDER.search(text))
        r["db_resource"] = bool(DB_RESOURCE.search(text)) and not re.search(
            r"deletion_protection\s*=\s*true", text, re.I)
    if (not is_doc and not test and REGEX_DEF.search(text)
            and (REDACT_WORD.search(os.path.basename(rel))
                 or len(REDACT_WORD.findall(text)) >= 5)):
        missing = [k for k, pat in REDACT_COVERAGE.items() if not pat.search(text)]
        if missing:
            r["redaction_coverage"].append(
                f"{rel}: redaction or masking patterns; no sign of {', '.join(missing)}")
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
                r["tables"].append((name, f"{rel}:{i}", current_class.lower()
                                    if "__tablename__" in line or "@@map" in line else ""))
            if not del_file and not in_migration and DELETION_LINE.search(line):
                r["deletion_words"].update(w.lower() for w in IDENT.findall(line))
                if DELETE_CALL.search(line):
                    r["deletion_hits"] += 1
            if SCHEDULE.search(line):
                r["scheduled_jobs"].append(f"{rel}:{i}")
        if is_iac:
            rm = LOG_RETENTION.search(line)
            if rm and int(rm.group(2)) < 365:
                r["iac_risks"].append(
                    f"{rel}:{i} log retention {rm.group(2)} days, under one year (C4)")
            for label, pat in IAC_RISK:
                if pat.search(line):
                    r["iac_risks"].append(f"{rel}:{i} {label}")
            em = PLAIN_ENV_SECRET.search(line)
            if em:
                r["iac_risks"].append(
                    f"{rel}:{i} secret-named variable {em.group(1)} set as a plain value (C1)")
        if not is_doc:
            for gm in REGION.finditer(line):
                r["regions"][gm.group(2).lower()].add(rel)
            if is_iac:
                for gm in REGION_LITERAL.finditer(line):
                    r["regions"][gm.group(1).lower()].add(rel)
        if NEVER_DELETED.search(line):
            r["never_deleted"].append(f"{rel}:{i}")
        if CONFIG_HINT.search(low):
            for label, pat in CONFIG_RISK:
                if pat.search(line):
                    r["config_risks"].append(f"{rel}:{i} {label}")
        if is_doc:
            continue
        if LOG_CALL.search(line) and LOG_PII.search(line):
            r["logs_with_pii"].append(f"{rel}:{i}")
        if BROWSER_HINT.search(line):
            if CLIENT_STORE.search(line):
                r["client_storage"].append(f"{rel}:{i}")
            elif is_js and PERSIST_STORE.search(line):
                r["client_storage"].append(f"{rel}:{i} (persisted client state)")
            if KEY_HAS_IDENTITY.search(line):
                r["storage_key_identity"].append(f"{rel}:{i}")
            if TOKEN_IN_STORAGE.search(line):
                r["token_in_storage"].append(f"{rel}:{i}")
            if BROWSER_PROCESSOR.search(line):
                r["browser_processors"].append(f"{rel}:{i}")
            if XSS_SINK.search(line):
                r["xss_sinks"].append(f"{rel}:{i}")
        if DELETION.search(line):
            r["deletion_code"] += 1
        if CONSENT.search(line):
            r["consent_code"] += 1
        m = None if rel.endswith(".py") else JS_ROUTE.search(line)
        if m:
            r["routes_total"] += 1
            before_handler = re.split(r"async|function|=>|\(\s*req", m.group(5))[0]
            if not AUTH_NAME.search(before_handler):
                r["routes_no_auth"].append(f"{rel}:{i} {m.group(2).upper()} {m.group(4)}")
        if SECRET_LINE.search(line):
            r["secrets"].append(f"{rel}:{i} (secret-like value; not printed)")
    return r


def _analyse_item(item: tuple) -> dict | None:
    return analyse_file(*item)


_ROUTE_CONTEXT: dict = {}


def _init_routes(aliases: set, mounts: dict) -> None:
    _ROUTE_CONTEXT["aliases"], _ROUTE_CONTEXT["mounts"] = aliases, mounts


def _routes_item(item: tuple) -> tuple:
    path, rel = item
    text = read_text(path)
    try:
        tree = ast.parse(text) if text is not None else None
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        tree = None
    if tree is None:
        return [], [], []
    return py_routes(rel, tree, _ROUTE_CONTEXT["aliases"], _ROUTE_CONTEXT["mounts"])


def routes_all(items: list, jobs: int, aliases: set, mounts: dict) -> list:
    """py_routes for every Python module, in order, in worker processes when worthwhile."""
    _init_routes(aliases, mounts)
    if jobs > 1 and len(items) >= PARALLEL_MIN_FILES // 2:
        try:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(max_workers=jobs, initializer=_init_routes,
                                     initargs=(aliases, mounts)) as ex:
                return list(ex.map(_routes_item, items, chunksize=8))
        except Exception:  # noqa: BLE001 - sandboxes may forbid processes; fall back
            pass
    return [_routes_item(item) for item in items]


def default_jobs() -> int:
    return max(1, min(os.cpu_count() or 1, 8))


PARALLEL_MIN_FILES = 200  # below this, starting worker processes costs more than it saves


def analyse_all(items: list, jobs: int, extra: dict | None) -> list:
    """analyse_file over every item, in order: in worker processes when there are enough files
    and the platform allows it, otherwise (or on any failure to start workers) in this one."""
    _init_patterns(extra)
    if jobs > 1 and len(items) >= PARALLEL_MIN_FILES:
        try:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(max_workers=jobs, initializer=_init_patterns,
                                     initargs=(extra,)) as ex:
                return list(ex.map(_analyse_item, items, chunksize=16))
        except Exception as exc:  # noqa: BLE001 - sandboxes may forbid processes; fall back
            print(f"scan.py: worker processes unavailable ({type(exc).__name__}); "
                  f"scanning in one process", file=sys.stderr)
    return [analyse_file(path, rel) for path, rel in items]


def scan(root: str, cap: int, extra: dict | None = None, use_git: bool = True,
         git_history: bool = False, jobs: int = 1) -> dict:
    root = os.path.realpath(root)
    out: dict = {
        "pii_by_kind": defaultdict(lambda: defaultdict(int)),
        "third_parties": defaultdict(set),
        "config_risks": [], "never_deleted": [], "logs_with_pii": [],
        "client_storage": [], "storage_key_identity": [], "token_in_storage": [],
        "browser_processors": [], "xss_sinks": [], "external_resources": [],
        "csp_found": [], "deletion_code": defaultdict(int), "consent_code": defaultdict(int),
        "routes_total": 0, "routes_no_auth": [], "auth_middleware": [],
        "secrets": [], "files_scanned": 0,
        "personal_emails": defaultdict(int), "iac_risks": [], "scheduled_jobs": [],
        "redaction_coverage": [],
    }
    regions: dict = defaultdict(set)
    tables: dict = {}
    deletion_words: set = set()
    iac_text_has_audit = iac_aws = has_deletion_file = web_app = False
    db_resources: list = []
    deletion_hits = 0
    tracked = git_tracked(root) if use_git else None
    refused = history_refused(root) if (use_git and git_history) else "not requested"
    history = not refused
    py_modules: dict = {}  # rel -> summary from analyse_file
    paths: dict = {}

    items = []
    for path, rel, content in iter_files(root):
        if SECRET_FILE.search(rel) and not EXAMPLE_ENV.search(rel):
            out["secrets"].append(describe_secret_file(root, path, rel, tracked, history))
        if content:
            items.append((path, rel))
            paths[rel] = path

    for r in analyse_all(items, jobs, extra):
        if r is None:
            continue
        rel = r["rel"]
        out["files_scanned"] += 1
        if r["tree"] is not None:
            py_modules[rel] = r["tree"]
        web_app |= r["html"] or r["web_app_file"]
        out["external_resources"] += r["external_resources"]
        out["csp_found"] += r["csp_found"]
        for kind, n in r["pii"].items():
            out["pii_by_kind"][kind][rel] += n
        for kind in sorted(r["third"]):
            out["third_parties"][kind].add(rel)
        if r["personal_emails"]:
            out["personal_emails"][rel] += r["personal_emails"]
        has_deletion_file |= r["del_file"]
        deletion_words |= r["deletion_words"]
        deletion_hits += r["deletion_hits"]
        iac_text_has_audit |= r["iac_audit"]
        iac_aws |= r["iac_aws"]
        if r["db_resource"]:
            db_resources.append(rel)
        for name, where, cls in r["tables"]:
            if name not in TABLE_SKIP and name not in tables:
                tables[name] = (where, cls)
        for region, files in r["regions"].items():
            regions[region] |= files
        if r["deletion_code"]:
            out["deletion_code"][rel] += r["deletion_code"]
        if r["consent_code"]:
            out["consent_code"][rel] += r["consent_code"]
        out["routes_total"] += r["routes_total"]
        for key in ("redaction_coverage", "scheduled_jobs", "iac_risks", "never_deleted",
                    "config_risks", "logs_with_pii", "client_storage", "storage_key_identity",
                    "token_in_storage", "browser_processors", "xss_sinks", "routes_no_auth",
                    "secrets"):
            out[key] += r[key]

    aliases = (py_auth_aliases({rel: m["assigns"] for rel, m in py_modules.items()})
               | py_auth_helpers([m["funcs"] for m in py_modules.values()]))
    mounts: dict = {}
    for m in py_modules.values():
        for key, prefix in m["mounts"]:
            mounts.setdefault(tuple(key), prefix)
    route_items = [(paths[rel], rel) for rel in py_modules]
    for routes, unauth, middleware in routes_all(route_items, jobs, aliases, mounts):
        out["routes_total"] += len(routes)
        out["routes_no_auth"] += unauth
        out["auth_middleware"] += middleware
    open_routes = [x for x in out["routes_no_auth"] if OPEN_BY_DESIGN.search(x)]
    out["routes_no_auth"] = [x for x in out["routes_no_auth"] if not OPEN_BY_DESIGN.search(x)]
    if open_routes:
        out["routes_no_auth"].append(f"(plus {len(open_routes)} root or health routes, "
                                     f"open by design)")

    for rel in db_resources:
        out["iac_risks"].append(f"{rel}: database resource without deletion_protection = true (C5)")
    if iac_aws and not iac_text_has_audit:
        out["iac_risks"].append("no cloud audit trail (CloudTrail or similar) defined in "
                                "infrastructure code (C3, C4)")
    out["regions"] = [f"{r}: {', '.join(sorted(files)[:6])}" for r, files in sorted(regions.items())]
    if tables and not has_deletion_file and deletion_hits < 3:
        out["tables_not_in_deletion"] = [
            f"{len(tables)} tables defined here and no deletion or retention module found: "
            f"compare them with the deletion code in the other repositories"]
    elif deletion_words:
        out["tables_not_in_deletion"] = [
            f"{name} (defined at {where})" for name, (where, cls) in sorted(tables.items())
            if name not in deletion_words and (not cls or cls not in deletion_words)]
    else:
        out["tables_not_in_deletion"] = []
    out["personal_emails"] = [f"{k} ({v})" for k, v in
                              sorted(out["personal_emails"].items(), key=lambda kv: -kv[1])]
    if history and tracked is not None:
        hist = git(root, "log", "--all", "--no-show-signature", "--no-textconv", "--no-ext-diff",
                   "-i", "-E", f"-G{CONSUMER_EMAIL_GIT}", "--format=%h")
        if hist and hist.strip():
            n = len(hist.split())
            out["personal_emails"].append(
                f"git history: {n} commit(s) add or remove consumer-domain email addresses "
                f"(git log -i -E -G '<pattern>' to locate; values not shown)")
    out["tracked_data"] = tracked_data_files(root, tracked)
    out["gitignore_exceptions"] = gitignore_exceptions(root)
    out["public_files"] = public_files(root)
    out["git"] = tracked is not None
    out["git_history"] = "swept" if history else refused
    out["web_app"] = web_app
    return finalize(out, cap)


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


def top(counter: dict, cap: int) -> list:
    return [f"{k} ({v})" for k, v in sorted(counter.items(), key=lambda kv: -kv[1])[:cap]]


LIST_KEYS = ["tracked_data", "gitignore_exceptions", "secrets", "config_risks", "never_deleted",
             "routes_no_auth", "auth_middleware", "public_files", "logs_with_pii",
             "client_storage", "storage_key_identity", "token_in_storage", "browser_processors",
             "xss_sinks", "external_resources", "personal_emails", "iac_risks", "regions",
             "tables_not_in_deletion", "scheduled_jobs", "redaction_coverage"]


def finalize(out: dict, cap: int) -> dict:
    result = {
        "files_scanned": out["files_scanned"],
        "git": out["git"],
        "git_history": out["git_history"],
        "web_app": out["web_app"],
        "routes_total": out["routes_total"],
        "csp_found": sorted(set(out["csp_found"]))[:cap],
        "pii_by_kind": {k: {"files": len(v), "top": top(v, cap)}
                        for k, v in out["pii_by_kind"].items()},
        "third_parties": {k: sorted(v)[:cap] for k, v in sorted(out["third_parties"].items())},
        "deletion_code": top(out["deletion_code"], cap),
        "consent_code": top(out["consent_code"], cap),
    }
    for key in LIST_KEYS:
        result[key] = out[key][: cap * 3]
        result[key + "_total"] = len(out[key])
    return result


# ------------------------------------------------------------------------------------- output

SECTIONS = [
    ("Tracked data files with person-like content (C6; open each, never copy values)",
     "tracked_data"),
    (".gitignore exceptions that force files into git (C6)", "gitignore_exceptions"),
    ("Possible secrets (C1; values not shown)", "secrets"),
    ("Personal-looking email addresses at consumer mail domains, counts only (C6)",
     "personal_emails"),
    ("Infrastructure settings: log retention, backups, encryption, secrets in plain values, "
     "audit trail (C1, C3, C4, C5)", "iac_risks"),
    ("Regions named: compare across repositories and with the residency statement (G3)",
     "regions"),
    ("Tables never named by deletion or retention code (E3; cascades and generic deletes "
     "not followed)", "tables_not_in_deletion"),
    ("Scheduled jobs: check which ones erase anything (E2)", "scheduled_jobs"),
    ("Redaction or masking code without Indian identifiers (C1, G2, N5)", "redaction_coverage"),
    ("Privacy-relevant config switches (B2, B7, C1, C2, C6, E, M)", "config_risks"),
    ("Statements that data is never deleted (E2, E3; check against code)", "never_deleted"),
    ("Routes with no auth signal in their own file (C2; check app-level auth)",
     "routes_no_auth"),
    ("App-level auth middleware or router dependencies (C2)", "auth_middleware"),
    ("Files served publicly by a static host (C2; compare with in-app gates)", "public_files"),
    ("Log or print calls near personal data (C6)", "logs_with_pii"),
    ("Browser storage writes (C6, C8)", "client_storage"),
    ("Browser storage keys built from identity (C6, C8)", "storage_key_identity"),
    ("Auth tokens in web storage (C8)", "token_in_storage"),
    ("Browser features that send data to a cloud service or capture devices (G1, C8)",
     "browser_processors"),
    ("HTML injection sinks (C7, C8)", "xss_sinks"),
    ("External scripts and stylesheets (G1, J1, C8)", "external_resources"),
]


def to_md(r: dict) -> str:
    git_note = ("tracked files read from the index" if r["git"]
                else "not available (tracked status not checked)")
    history = r["git_history"]
    history_note = "swept" if history == "swept" else f"not swept ({history})"
    lines = ["# DPDP scan (leads only: read each file before reporting)", "",
             f"Files scanned: {r['files_scanned']}. Git: {git_note}; history {history_note}. "
             f"Routes found: {r['routes_total']}.", "",
             "\"Not detected\" means this scanner found nothing, not that nothing exists.", "",
             "## Personal data by kind", ""]
    for kind, v in sorted(r["pii_by_kind"].items(), key=lambda kv: -kv[1]["files"]):
        lines.append(f"- **{kind}**: {v['files']} files; " + ", ".join(v["top"]))
    if not r["pii_by_kind"]:
        lines.append("- not detected")
    lines += ["", "## Third-party services (possible processors, G1)", ""]
    for kind, files in sorted(r["third_parties"].items()):
        lines.append(f"- **{kind}**: " + ", ".join(files))
    if not r["third_parties"]:
        lines.append("- not detected")
    for title, key in SECTIONS:
        lines += ["", f"## {title}", ""]
        items = r[key]
        lines += [f"- {x}" for x in items] if items else ["- not detected"]
        if r[key + "_total"] > len(items):
            lines.append(f"- ... {r[key + '_total'] - len(items)} more (raise --max)")
    if r["web_app"]:
        lines += ["", "## Content-Security-Policy (C8)", ""]
        lines += ([f"- set in {x}" for x in r["csp_found"]] if r["csp_found"] else
                  ["- not detected in the repository (check the host or CDN config)"])
    for title, key in [("Deletion and retention code (E)", "deletion_code"),
                       ("Consent and rights code (B, F)", "consent_code")]:
        lines += ["", f"## {title}", ""]
        lines += [f"- {x}" for x in r[key]] if r[key] else ["- not detected"]
    return "\n".join(lines) + "\n"


def load_patterns(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("expected an object with 'pii' and/or 'third_parties'")
    extra = {}
    for key in ("pii", "third_parties"):
        kinds = data.get(key, {})
        if not isinstance(kinds, dict):
            raise ValueError(f"{key} must be an object of kind -> regex")
        for pat in kinds.values():
            re.compile(pat)
        extra[key] = kinds
    return extra


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--max", type=int, default=12, help="items per list")
    ap.add_argument("--patterns", help="JSON file with extra 'pii' / 'third_parties' kinds")
    ap.add_argument("--no-git", action="store_true",
                    help="ignore git entirely (no tracked status, no history)")
    ap.add_argument("--git-history", action="store_true",
                    help="also sweep git history with a hardened git; trusted repositories only")
    ap.add_argument("--jobs", type=int, default=default_jobs(),
                    help=f"worker processes (default {default_jobs()}; 1 = no workers)")
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not os.path.isdir(a.repo):
        print(f"not a directory: {a.repo}", file=sys.stderr)
        return 2
    try:
        extra = load_patterns(a.patterns) if a.patterns else None
    except (OSError, ValueError, re.error) as e:
        print(f"bad --patterns file: {e}", file=sys.stderr)
        return 2
    result = scan(a.repo, a.max, extra, use_git=not a.no_git,
                  git_history=a.git_history and not a.no_git, jobs=max(1, a.jobs))
    print(json.dumps(result, indent=2) if a.format == "json" else to_md(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())

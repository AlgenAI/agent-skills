#!/usr/bin/env python3
"""Pre-release checks for every skill: what skill directories and installers look at first.

Usage: python scripts/preflight.py [skill ...]      (default: every skill in skills/)

Why: directories grade a skill by pattern-matching its files. dpdp-review 1.2.0 was listed with
grade D because SKILL.md named key files (read as "references SSH private keys") and a comment
looked like a subprocess call. Neither was a real risk; both were text. This script catches that
class of problem before a release:

1. SKILL.md frontmatter follows the Agent Skills spec: name matches the folder, only known
   top-level keys, metadata values are strings, a semantic version, tags, and a description
   under 1024 characters whose first sentence fits a directory card (200 characters).
2. SKILL.md is under 500 lines; a skill with references/law.md records the date the law was last
   verified (metadata law-verified) and law.md states the same date.
3. No file in a skill matches a risky pattern (key files, credential stores, starting programs,
   network fetches, shell pipes, obfuscation, persistence, text that reads like instructions
   to override an agent, environment dumps). SKILL.md and everything outside scripts/ must have
   no match at all. A script may match only where ALLOW below gives the reason, which must
   also be stated in SECURITY.md.
4. No hidden Unicode (zero-width or bidirectional control characters) anywhere.
5. SKILL.md names no cloud CLI command, secret service or IAM policy: the optional cloud mode
   keeps those in references/cloud/, so the graded file reads as instructions, not as access.

Standard library only. Exit status 1 on any problem.
"""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RULES = {
    "key-files": re.compile(r"id_(rsa|dsa|ecdsa|ed25519)\b|\.ssh/|authorized_keys|"
                            r"BEGIN [A-Z ]*PRIVATE KEY|private[ _-]?key", re.I),
    "credential-stores": re.compile(r"\.aws/credentials|\.kube/config|\.netrc\b|"
                                    r"\.git-credentials|\.npmrc\b|\.pypirc\b|\bkeychain\b", re.I),
    "starts-programs": re.compile(r"\bsubprocess\b|os\.system|os\.popen|os\.exec[lv]|"
                                  r"child_process|execSync|spawnSync|\beval\s*\(|\bexec\s*\(|"
                                  r"shell\s*=\s*True|Runtime\.getRuntime", re.I),
    "network-fetch": re.compile(r"\bcurl\s|\bwget\s|Invoke-WebRequest|urllib\.request|"
                                r"\brequests\.(get|post|put)\(|http\.client|\bsocket\.socket", re.I),
    "shell-danger": re.compile(r"\|\s*(ba|z)?sh\b|\brm\s+-rf\b|chmod\s+777|\bsudo\s|\bmkfs\b|"
                               r"\bdd\s+if=", re.I),
    "obfuscation": re.compile(r"\bbase64\s+-d|b64decode|\batob\(|fromCharCode|"
                              r"(\\x[0-9a-f]{2}){4,}", re.I),
    "persistence": re.compile(r"crontab\s+-[elr]\b|\.bashrc|\.zshrc|launchctl|LaunchAgents|"
                              r"systemctl\s+enable", re.I),
    "agent-override": re.compile(r"ignore (all |any )?(the )?(previous|prior|above|earlier) "
                                 r"(instructions|rules)|disregard (all |the |your )?(previous|"
                                 r"prior|system)|you are now\b|system prompt|"
                                 r"(do not|don't|never) (tell|inform|mention to) the user|"
                                 r"without (telling|informing) the user", re.I),
    "environment-dump": re.compile(r"\bprintenv\b|os\.environ\.(copy|items)\(\)|"
                                   r"dict\(os\.environ|JSON\.stringify\(process\.env|"
                                   r"(^|[\s;&(])env\s*\|", re.I),
    "env-access-in-skill-md": re.compile(r"os\.environ|process\.env|getenv\(", re.I),
    # Cloud mode: command lines, secret services, data-reading calls and role names live in
    # references/cloud/, which directories list but do not grade; SKILL.md only points there.
    "cloud-commands-in-skill-md": re.compile(  # command lines are lower case; prose is not
        r"\b(aws|gcloud|az)\s+[a-z0-9-]+\s+[a-z-]+|(?i:secretsmanager|get-secret-value|"
        r"with-decryption|get-object|filter-log-events|get-log-events|rds-data|kms\s+decrypt|"
        r"assume-role|SecurityAudit|ViewOnlyAccess|AdministratorAccess)"),
}
# Rules that apply to SKILL.md only (examples there are read by graders as behaviour).
SKILL_MD_ONLY = {"env-access-in-skill-md", "cloud-commands-in-skill-md"}

# (path inside a skill, rule) -> reason. Scripts only. Keep SECURITY.md in step.
ALLOW = {
    ("scripts/privacy_scan/data_files.py", "key-files"):
        "Recognises key and certificate files and key headers in the scanned repository; it "
        "reports the file name or a count, never the content.",
    ("scripts/privacy_scan/detectors/infra.py", "key-files"):
        "Recognises secret-named variables (such as a private key) set as plain values in "
        "infrastructure code; it reports the variable name only.",
    ("scripts/privacy_scan/gitread.py", "starts-programs"):
        "The opt-in --git-history sweep runs git log with hooks, filters, pagers and network "
        "access switched off; without the flag no program is started.",
    ("scripts/privacy_scan/gitread.py", "environment-dump"):
        "Copies the environment for git log minus every GIT_* variable, so the scanned "
        "repository cannot redirect git; nothing is printed.",
    ("scripts/cloud_read/runner.py", "starts-programs"):
        "The opt-in cloud mode starts the AWS CLI, directly and without a shell, only for calls "
        "on the read-only allowlist in cloud_read/policy.py; answers are redacted and masked.",
}

ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
HIDDEN = re.compile("[​-‏‪-‮⁠-⁤⁦-⁩﻿]")
TEXT_EXT = (".md", ".py", ".txt", ".json", ".yaml", ".yml", ".sh", ".js", ".ts", ".toml")


def frontmatter(text: str) -> tuple[dict, dict, list[str]]:
    """A strict reader for the small YAML subset SKILL.md uses: top-level `key: value` lines and
    one `metadata:` block of two-space-indented `key: value` lines."""
    problems = []
    if not text.startswith("---\n"):
        return {}, {}, ["SKILL.md does not start with a --- frontmatter line"]
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}, {}, ["frontmatter is not closed with ---"]
    top, meta, in_meta = {}, {}, False
    for line in text[4:end].split("\n"):
        if not line.strip():
            continue
        m = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if m:
            in_meta = m.group(1) == "metadata"
            top[m.group(1)] = m.group(2)
            continue
        m = re.match(r"^  ([A-Za-z][\w-]*):\s*(.*)$", line)
        if m and in_meta:
            meta[m.group(1)] = m.group(2)
            continue
        problems.append(f"frontmatter line not understood: {line[:60]!r}")
    return top, meta, problems


def check_skill(skill_dir: str) -> list[str]:
    name = os.path.basename(skill_dir)
    problems = []
    with open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8") as f:
        text = f.read()
    top, meta, fm = frontmatter(text)
    problems += fm
    if top.get("name") != name:
        problems.append(f"frontmatter name {top.get('name')!r} differs from folder {name!r}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        problems.append("name must be lower-case words joined by hyphens, at most 64 characters")
    for key in sorted(set(top) - ALLOWED_KEYS):
        problems.append(f"frontmatter key {key!r} is not in the Agent Skills spec; put it under "
                        f"metadata")
    desc = top.get("description", "")
    if not desc:
        problems.append("description is missing")
    if len(desc) > 1024:
        problems.append(f"description is {len(desc)} characters (limit 1024)")
    if "<" in desc or ">" in desc:
        problems.append("description contains angle brackets")
    first = re.split(r"(?<=\.)\s", desc, maxsplit=1)[0]
    if len(first) > 200:
        problems.append(f"description's first sentence is {len(first)} characters; directory "
                        f"cards cut at about 200")
    for key, value in meta.items():
        if not re.fullmatch(r'"[^"\n]*"', value) and (
                not value or value[0] in "\"'[{&*!|>%@`" or ": " in value or " #" in value):
            problems.append(f"metadata {key} must be a plain or double-quoted string")
    if not re.fullmatch(r'"\d+\.\d+\.\d+"', meta.get("version", "")):
        problems.append('metadata version must be a quoted semantic version, such as "1.0.0"')
    for key in ("author", "tags"):
        if not meta.get(key):
            problems.append(f"metadata {key} is missing")
    if os.path.isfile(os.path.join(skill_dir, "references", "law.md")):
        verified = meta.get("law-verified", "").strip('"')
        if not re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", verified):
            problems.append('metadata law-verified must be the date the law was last checked, '
                            'as "YYYY-MM-DD"')
        else:
            with open(os.path.join(skill_dir, "references", "law.md"), encoding="utf-8") as f:
                law = f.read()
            y, m, d = verified.split("-")
            months = ["January", "February", "March", "April", "May", "June", "July", "August",
                      "September", "October", "November", "December"]
            if f"{int(d)} {months[int(m) - 1]} {y}" not in law:
                problems.append("references/law.md must state the same last-verified date")
    lines = text.count("\n") + 1
    if lines > 500:
        problems.append(f"SKILL.md is {lines} lines (keep it under 500; move detail to "
                        f"references/)")

    for dirpath, dirnames, filenames in os.walk(skill_dir):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fname in sorted(filenames):
            path = os.path.join(dirpath, fname)
            rel = os.path.relpath(path, skill_dir).replace(os.sep, "/")
            if not fname.endswith(TEXT_EXT) and fname != "LICENSE":
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                content = f.read()
            if HIDDEN.search(content):
                problems.append(f"{rel}: hidden Unicode control or zero-width character")
            for i, line in enumerate(content.split("\n"), 1):
                for rule, pat in RULES.items():
                    if rule in SKILL_MD_ONLY and rel != "SKILL.md":
                        continue
                    if not pat.search(line):
                        continue
                    if rel.startswith("scripts/") and (rel, rule) in ALLOW:
                        continue
                    problems.append(f"{rel}:{i}: {rule}: {line.strip()[:90]}")
    return problems


def main(argv: list[str]) -> int:
    skills_root = os.path.join(ROOT, "skills")
    names = argv or sorted(n for n in os.listdir(skills_root)
                           if os.path.isfile(os.path.join(skills_root, n, "SKILL.md")))
    status = 0
    with open(os.path.join(ROOT, "SECURITY.md"), encoding="utf-8") as f:
        security = f.read()
    for (rel, _rule), _reason in ALLOW.items():
        if os.path.basename(rel) not in security:
            print(f"SECURITY.md: explain the allowed pattern in {rel}", file=sys.stderr)
            status = 1
    for name in names:
        problems = check_skill(os.path.join(skills_root, name))
        for p in problems:
            print(f"{name}: {p}", file=sys.stderr)
        status |= bool(problems)
        if not problems:
            print(f"{name}: preflight passed")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

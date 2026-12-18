"""Infrastructure and deployment code: Terraform, CloudFormation and other YAML or JSON
templates, container task definitions, docker compose and Caddy. Log retention, backups,
encryption, public access, secrets in plain values, and logging that is missing (C1, C3, C4,
C5)."""

from __future__ import annotations

import re

from .. import profile
from .base import Detector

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
# Logging that infrastructure should define (C3, C4).
LOG_GROUP = re.compile(r"aws_cloudwatch_log_group|AWS::Logs::LogGroup|awslogs-group|"
                       r"log_group_name|LogGroupName|logConfiguration", re.I)
COMPOSE_FILE = re.compile(r"(^|/)(docker-)?compose[\w.-]*\.ya?ml$")
CADDY_FILE = re.compile(r"(^|/)Caddyfile[\w.-]*$")
CADDY_LOG = re.compile(r"(?m)^\s*log(\s|\{|$)")


class Infrastructure(Detector):
    name = "infrastructure"

    def file(self, f, r: dict) -> None:
        rel, text = f.rel, f.text
        if LOG_GROUP.search(text):
            r["flags"].add("log_group")
        if CADDY_FILE.search(rel) and not CADDY_LOG.search(text):
            r["iac_risks"].append(f"{rel}: no log directive, so no access log is kept (C3, C4)")
        if COMPOSE_FILE.search(rel) and re.search(r"(?m)^services\s*:", text) and not re.search(
                r"(?m)^\s+logging\s*:", text):
            r["iac_risks"].append(f"{rel}: no logging: block on any service (default json-file "
                                  f"driver, no rotation or retention set) (C4)")
        if not f.is_iac:
            return
        if AUDIT_TRAIL.search(text):
            r["flags"].add("cloud_audit_trail")
        if AWS_PROVIDER.search(text):
            r["flags"].add("aws")
        for i, line in enumerate(f.lines, 1):
            rm = LOG_RETENTION.search(line)
            if rm:
                days, prof = int(rm.group(2)), profile.active()
                if prof.log_min_days is None or days < prof.log_min_days:
                    r["iac_risks"].append(
                        f"{rel}:{i} log retention {days} days{prof.log_short_text}")
            for label, pat in IAC_RISK:
                if pat.search(line):
                    r["iac_risks"].append(f"{rel}:{i} {label}")
            em = PLAIN_ENV_SECRET.search(line)
            if em:
                r["iac_risks"].append(
                    f"{rel}:{i} secret-named variable {em.group(1)} set as a plain value (C1)")
        if DB_RESOURCE.search(text) and not re.search(r"deletion_protection\s*=\s*true", text,
                                                      re.I):
            r["iac_risks"].append(
                f"{rel}: database resource without deletion_protection = true (C5)")

    def finish(self, out: dict, repo) -> None:
        if "aws" in repo.flags and "cloud_audit_trail" not in repo.flags:
            out["iac_risks"].append("no cloud audit trail (CloudTrail or similar) defined in "
                                    "infrastructure code (C3, C4)")
        if "aws" in repo.flags and "log_group" not in repo.flags:
            out["iac_risks"].append("no log group defined in infrastructure code: where do "
                                    "application logs go, and for how long? (C3, C4)")

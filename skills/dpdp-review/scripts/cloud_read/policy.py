"""Which AWS calls the cloud mode may make: an allowlist, not a denylist.

A call runs only if its service and operation are listed here. Every listed operation returns
configuration or metadata. Never listed, on purpose: calls that return stored data (S3 objects
and object listings, log events and queries, table items, queue messages, stream records, user
directories, credential reports), secret values (secret store values, parameters, decryption,
instance passwords, console output, user data), anything that runs code or opens a session,
and anything that changes the account. A call the review needs that is not here is a gap to
report, not a reason to go around this file.
"""

from __future__ import annotations

ALLOWED: dict[str, set[str]] = {
    "sts": {"get-caller-identity"},
    "iam": {"get-account-summary", "get-account-password-policy", "list-account-aliases",
            "list-attached-user-policies", "list-attached-role-policies", "list-user-policies",
            "list-role-policies", "list-groups-for-user", "list-attached-group-policies",
            "list-group-policies"},
    "organizations": {"describe-organization"},
    "ec2": {"describe-regions", "describe-instances", "describe-volumes", "describe-snapshots",
            "describe-snapshot-attribute", "get-ebs-encryption-by-default",
            "get-ebs-default-kms-key-id", "describe-security-groups",
            "describe-network-interfaces", "describe-vpcs", "describe-flow-logs",
            "describe-vpc-endpoints", "describe-images"},
    "s3api": {"list-buckets", "get-bucket-location", "get-public-access-block",
              "get-bucket-policy-status", "get-bucket-policy", "get-bucket-acl",
              "get-bucket-ownership-controls", "get-bucket-encryption", "get-bucket-versioning",
              "get-bucket-lifecycle-configuration", "get-bucket-logging",
              "get-bucket-replication", "get-object-lock-configuration", "get-bucket-tagging"},
    "s3control": {"get-public-access-block"},
    "rds": {"describe-db-instances", "describe-db-clusters", "describe-db-snapshots",
            "describe-db-cluster-snapshots", "describe-db-snapshot-attributes",
            "describe-db-cluster-snapshot-attributes", "describe-db-parameter-groups",
            "describe-db-cluster-parameter-groups", "describe-db-parameters",
            "describe-db-cluster-parameters", "describe-option-groups",
            "describe-db-instance-automated-backups", "describe-db-proxies",
            "describe-global-clusters", "describe-export-tasks"},
    "docdb": {"describe-db-clusters"},
    "redshift": {"describe-clusters", "describe-logging-status"},
    "dynamodb": {"list-tables", "describe-table", "describe-continuous-backups",
                 "describe-time-to-live", "list-backups", "list-exports"},
    "elasticache": {"describe-replication-groups", "describe-cache-clusters",
                    "describe-serverless-caches", "describe-snapshots"},
    "memorydb": {"describe-clusters"},
    "opensearch": {"list-domain-names", "describe-domain"},
    "logs": {"describe-log-groups", "describe-account-policies", "describe-subscription-filters",
             "describe-metric-filters", "get-data-protection-policy"},
    "cloudtrail": {"describe-trails", "list-trails", "get-trail", "get-trail-status",
                   "get-event-selectors", "list-event-data-stores"},
    "configservice": {"describe-configuration-recorders",
                      "describe-configuration-recorder-status", "describe-delivery-channels",
                      "describe-configuration-aggregators"},
    "securityhub": {"describe-hub", "get-enabled-standards"},
    "guardduty": {"list-detectors", "get-detector"},
    "macie2": {"get-macie-session", "get-finding-statistics"},
    "accessanalyzer": {"list-analyzers"},
    "backup": {"list-backup-plans", "get-backup-plan", "list-backup-vaults",
               "describe-backup-vault"},
    "secretsmanager": {"list-secrets", "describe-secret"},
    "ssm": {"describe-parameters"},
    "kms": {"list-keys", "list-aliases", "describe-key", "get-key-rotation-status"},
    "lambda": {"list-functions", "get-function-configuration", "list-function-url-configs",
               "get-function-url-config", "get-policy"},
    "ecs": {"list-clusters", "describe-clusters", "list-services", "describe-services",
            "list-task-definitions", "list-task-definition-families",
            "describe-task-definition"},
    "ecr": {"describe-repositories", "get-repository-policy", "get-lifecycle-policy",
            "get-registry-scanning-configuration", "describe-images"},
    "eks": {"list-clusters", "describe-cluster"},
    "apprunner": {"list-services", "describe-service"},
    "elasticbeanstalk": {"describe-environments", "describe-configuration-settings"},
    "elbv2": {"describe-load-balancers", "describe-load-balancer-attributes",
              "describe-listeners"},
    "elb": {"describe-load-balancers", "describe-load-balancer-attributes"},
    "cloudfront": {"list-distributions", "get-distribution-config"},
    "apigateway": {"get-rest-apis", "get-stages"},
    "apigatewayv2": {"get-apis", "get-stages"},
    "sqs": {"list-queues", "get-queue-attributes"},
    "sns": {"list-topics"},
    "kinesis": {"list-streams", "describe-stream-summary"},
    "firehose": {"list-delivery-streams", "describe-delivery-stream"},
    "cognito-idp": {"list-user-pools", "describe-user-pool"},
    "bedrock": {"get-model-invocation-logging-configuration", "list-inference-profiles",
                "list-guardrails"},
    "cloudformation": {"list-stacks", "describe-stacks"},
    "resourcegroupstaggingapi": {"get-resources"},
    "sagemaker": {"list-notebook-instances", "describe-notebook-instance"},
    "lightsail": {"get-instances", "get-relational-databases", "get-buckets",
                  "get-load-balancers", "get-container-services", "get-disks",
                  "get-instance-port-states"},
}

# Answers that can carry environment values, parameter values or credentials. The runner
# fetches them as full JSON (no --query, no text output) so redaction sees every field.
VALUE_BEARING = {
    ("lambda", "list-functions"), ("lambda", "get-function-configuration"),
    ("ecs", "describe-task-definition"), ("apprunner", "describe-service"),
    ("elasticbeanstalk", "describe-configuration-settings"),
    ("cloudformation", "describe-stacks"), ("firehose", "describe-delivery-stream"),
    ("sagemaker", "describe-notebook-instance"), ("lightsail", "get-container-services"),
}

# Account-wide services: one call, not one per region.
GLOBAL = {"sts", "iam", "organizations", "cloudfront", "s3control"}
GLOBAL_OPS = {("s3api", "list-buckets")}

# Options that redirect the CLI, read local files, print request details, or change the answer's
# format (answers are always JSON, so redaction sees every field).
REFUSED_OPTIONS = {"--output", "--endpoint-url", "--debug", "--cli-input-json", "--cli-input-yaml",
                   "--generate-cli-skeleton", "--ca-bundle", "--no-verify-ssl",
                   "--cli-binary-format", "--cli-connect-timeout", "--color"}
# Given to the helper itself, not passed through. The command line takes these for the helper
# wherever they appear, so this refusal guards only callers of the Python API (Runner.call).
OWN_OPTIONS = {"--region", "--profile"}
# Parameter values that make the CLI read a file or fetch a URL.
REFUSED_VALUE_PREFIXES = ("file://", "fileb://", "http://", "https://")

# An operation that is safe only with one attribute.
ATTRIBUTE_RULES = {("ec2", "describe-snapshot-attribute"): ("--attribute",
                                                            {"createVolumePermission"})}


def _option_name(token: str) -> str:
    return token.split("=", 1)[0]


def _value_of(args: list[str], option: str) -> str | None:
    for i, tok in enumerate(args):
        if tok == option and i + 1 < len(args):
            return args[i + 1]
        if tok.startswith(option + "="):
            return tok.split("=", 1)[1]
    return None


def check(service: str, operation: str, args: list[str]) -> list[str]:
    """Reasons to refuse this call; an empty list means it may run."""
    reasons = []
    if operation not in ALLOWED.get(service, set()):
        reasons.append(f"{service} {operation} is not on the read-only allowlist "
                       f"(run the helper's `allowed` command to see it)")
    for tok in args:
        name = _option_name(tok)
        if name in REFUSED_OPTIONS:
            reasons.append(f"option {name} is refused" + (
                " (answers are always JSON)" if name == "--output" else ""))
        elif name in OWN_OPTIONS:
            reasons.append(f"give {name} to the helper (before the service), not to the call")
        value = tok.split("=", 1)[1] if tok.startswith("--") and "=" in tok else tok
        if value.lower().startswith(REFUSED_VALUE_PREFIXES):
            reasons.append("parameter values that read a file or a URL are refused")
    if (service, operation) in VALUE_BEARING:
        for tok in args:
            if _option_name(tok) == "--query":
                reasons.append(f"{service} {operation} can return secret values: the helper "
                               f"returns it as redacted JSON, so --query is refused for it")
                break
    rule = ATTRIBUTE_RULES.get((service, operation))
    if rule:
        value = _value_of(args, rule[0])
        if value not in rule[1]:
            reasons.append(f"{service} {operation} runs only with {rule[0]} "
                           f"{' or '.join(sorted(rule[1]))}")
    return sorted(set(reasons), key=reasons.index)


def is_global(service: str, operation: str) -> bool:
    return service in GLOBAL or (service, operation) in GLOBAL_OPS

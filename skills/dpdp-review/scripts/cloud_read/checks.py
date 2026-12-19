"""Account-wide checks built from allowed calls: the region sweep, open firewall groups and
task-definition revisions. Each returns a JSON-ready dict; nothing here starts a program except
through Runner.call()."""

from __future__ import annotations

import re

from .runner import Runner

SECRET_NAME_RX = re.compile(r"pass(word|wd)?|secret|token|api[_-]?key|private|credential|"
                            r"(^|_)key($|_)|dsn|database_url|db_url|conn(ection)?_?str|"
                            r"jwt|signing|salt", re.I)
OPEN_V4, OPEN_V6 = "0.0.0.0/0", "::/0"
ACTIVE_STACK = ["CREATE_COMPLETE", "UPDATE_COMPLETE", "UPDATE_ROLLBACK_COMPLETE",
                "ROLLBACK_COMPLETE", "IMPORT_COMPLETE", "CREATE_FAILED", "UPDATE_ROLLBACK_FAILED",
                "DELETE_FAILED"]


def _get(data, *path, default=None):
    for p in path:
        if not isinstance(data, dict):
            return default
        data = data.get(p)
    return default if data is None else data


def _list(data, *path) -> list:
    v = _get(data, *path, default=[])
    return v if isinstance(v, list) else []


def _short(error: str) -> str:
    m = re.search(r"\(([A-Za-z]+)\)", error)
    if m:
        return m.group(1)
    if "Could not connect" in error or "endpoint" in error.lower():
        return "not available in this region"
    return error[:120]


# (label, service, operation, args, summarise(data) -> value or None when empty)
def _instances(d):
    rows = [i for r in _list(d, "Reservations") for i in _list(r, "Instances")]
    return [{"id": i.get("InstanceId"), "state": _get(i, "State", "Name")} for i in rows] or None


def _db_instances(d):
    return [{"id": i.get("DBInstanceIdentifier"), "engine": i.get("Engine"),
             "public": i.get("PubliclyAccessible"), "encrypted": i.get("StorageEncrypted"),
             "backupDays": i.get("BackupRetentionPeriod"),
             "replicaOf": i.get("ReadReplicaSourceDBInstanceIdentifier"),
             "created": i.get("InstanceCreateTime")}
            for i in _list(d, "DBInstances")] or None


def _db_clusters(d):
    return [{"id": c.get("DBClusterIdentifier"), "engine": c.get("Engine"),
             "encrypted": c.get("StorageEncrypted"), "cloneGroup": c.get("CloneGroupId"),
             "created": c.get("ClusterCreateTime")} for c in _list(d, "DBClusters")] or None


def _ids(path, key):
    def f(d):
        return [x.get(key) if isinstance(x, dict) else x for x in _list(d, *path)] or None
    return f


def _count(path):
    def f(d):
        n = len(_list(d, *path))
        return n or None
    return f


SWEEP = [
    ("ec2 instances", "ec2", "describe-instances", [], _instances),
    ("ebs volumes", "ec2", "describe-volumes", [],
     lambda d: {"count": len(_list(d, "Volumes")),
                "unencrypted": sum(1 for v in _list(d, "Volumes") if not v.get("Encrypted"))}
     if _list(d, "Volumes") else None),
    ("ebs encryption by default", "ec2", "get-ebs-encryption-by-default", [],
     lambda d: _get(d, "EbsEncryptionByDefault")),
    ("ebs snapshots (own)", "ec2", "describe-snapshots", ["--owner-ids", "self"],
     _count(["Snapshots"])),
    ("rds instances", "rds", "describe-db-instances", [], _db_instances),
    ("rds clusters", "rds", "describe-db-clusters", [], _db_clusters),
    ("rds manual snapshots", "rds", "describe-db-snapshots", ["--snapshot-type", "manual"],
     _ids(["DBSnapshots"], "DBSnapshotIdentifier")),
    ("rds cluster manual snapshots", "rds", "describe-db-cluster-snapshots",
     ["--snapshot-type", "manual"], _ids(["DBClusterSnapshots"], "DBClusterSnapshotIdentifier")),
    ("dynamodb tables", "dynamodb", "list-tables", [], _ids(["TableNames"], None)),
    ("elasticache replication groups", "elasticache", "describe-replication-groups", [],
     lambda d: [{"id": g.get("ReplicationGroupId"), "atRest": g.get("AtRestEncryptionEnabled"),
                 "inTransit": g.get("TransitEncryptionEnabled")}
                for g in _list(d, "ReplicationGroups")] or None),
    ("elasticache clusters", "elasticache", "describe-cache-clusters", [],
     lambda d: [{"id": c.get("CacheClusterId"), "engine": c.get("Engine"),
                 "group": c.get("ReplicationGroupId"),
                 "atRest": c.get("AtRestEncryptionEnabled"),
                 "inTransit": c.get("TransitEncryptionEnabled")}
                for c in _list(d, "CacheClusters")] or None),
    ("opensearch domains", "opensearch", "list-domain-names", [],
     _ids(["DomainNames"], "DomainName")),
    ("redshift clusters", "redshift", "describe-clusters", [],
     _ids(["Clusters"], "ClusterIdentifier")),
    ("lambda functions", "lambda", "list-functions", [], _ids(["Functions"], "FunctionName")),
    ("ecs clusters", "ecs", "list-clusters", [], _ids(["clusterArns"], None)),
    ("ecs task definition families", "ecs", "list-task-definition-families",
     ["--status", "ALL"], _ids(["families"], None)),
    ("eks clusters", "eks", "list-clusters", [], _ids(["clusters"], None)),
    ("ecr repositories", "ecr", "describe-repositories", [],
     lambda d: [{"name": r.get("repositoryName"),
                 "scanOnPush": _get(r, "imageScanningConfiguration", "scanOnPush"),
                 "tagMutability": r.get("imageTagMutability")}
                for r in _list(d, "repositories")] or None),
    ("load balancers", "elbv2", "describe-load-balancers", [],
     lambda d: [{"name": lb.get("LoadBalancerName"), "scheme": lb.get("Scheme"),
                 "type": lb.get("Type")} for lb in _list(d, "LoadBalancers")] or None),
    ("api gateway rest apis", "apigateway", "get-rest-apis", [], _ids(["items"], "name")),
    ("api gateway http apis", "apigatewayv2", "get-apis", [], _ids(["Items"], "Name")),
    ("sqs queues", "sqs", "list-queues", [], _count(["QueueUrls"])),
    ("kinesis streams", "kinesis", "list-streams", [], _ids(["StreamNames"], None)),
    ("log groups", "logs", "describe-log-groups", [],
     lambda d: {"count": len(_list(d, "logGroups")),
                "noRetention": sum(1 for g in _list(d, "logGroups")
                                   if not g.get("retentionInDays"))}
     if _list(d, "logGroups") else None),
    ("cloudformation stacks", "cloudformation", "list-stacks",
     ["--stack-status-filter", *ACTIVE_STACK],
     lambda d: [{"name": s.get("StackName"), "status": s.get("StackStatus"),
                 "updated": s.get("LastUpdatedTime") or s.get("CreationTime")}
                for s in _list(d, "StackSummaries")] or None),
    ("secrets (names)", "secretsmanager", "list-secrets", [],
     lambda d: [{"name": s.get("Name"), "rotation": bool(s.get("RotationEnabled")),
                 "lastAccessed": s.get("LastAccessedDate")}
                for s in _list(d, "SecretList")] or None),
    ("ssm plain-text parameters with secret-like names", "ssm", "describe-parameters", [],
     lambda d: [p.get("Name") for p in _list(d, "Parameters")
                if p.get("Type") == "String" and SECRET_NAME_RX.search(str(p.get("Name")))]
     or None),
    ("guardduty", "guardduty", "list-detectors", [],
     lambda d: "on" if _list(d, "DetectorIds") else "off"),
    ("config recorder", "configservice", "describe-configuration-recorder-status", [],
     lambda d: "recording" if any(r.get("recording") for r in
                                  _list(d, "ConfigurationRecordersStatus")) else "off"),
    ("security hub", "securityhub", "describe-hub", [], lambda d: "on" if d else "off"),
    ("bedrock invocation logging", "bedrock", "get-model-invocation-logging-configuration", [],
     lambda d: _get(d, "loggingConfig") or None),
    ("backup plans", "backup", "list-backup-plans", [],
     _ids(["BackupPlansList"], "BackupPlanName")),
    ("lightsail instances", "lightsail", "get-instances", [],
     lambda d: [{"name": i.get("name"), "state": _get(i, "state", "name"),
                 "publicIp": bool(i.get("publicIpAddress")),
                 "openPorts": [f"{p.get('protocol')} {p.get('fromPort')}-{p.get('toPort')}"
                               for p in _list(i, "networking", "ports")
                               if "0.0.0.0/0" in (p.get("cidrs") or [])]}
                for i in _list(d, "instances")] or None),
    ("lightsail databases", "lightsail", "get-relational-databases", [],
     lambda d: [{"name": x.get("name"), "engine": x.get("engine"),
                 "public": x.get("publiclyAccessible"),
                 "backups": x.get("backupRetentionEnabled")}
                for x in _list(d, "relationalDatabases")] or None),
    ("lightsail buckets", "lightsail", "get-buckets", [],
     lambda d: [{"name": b.get("name"), "access": _get(b, "accessRules", "getObject")}
                for b in _list(d, "buckets")] or None),
    ("tagged resources", "resourcegroupstaggingapi", "get-resources", [],
     _count(["ResourceTagMappingList"])),
]
# Results that do not by themselves mean a region is in use.
NOT_USAGE = {"ebs encryption by default", "guardduty", "config recorder", "security hub",
             "bedrock invocation logging"}


def sweep(runner: Runner, regions: list[str], workers: int = 8) -> dict:
    def one(region):
        found, errors = {}, {}
        for label, service, op, args, summarise in SWEEP:
            res = runner.call(service, op, args, region)
            if not res.ok:
                short = _short(res.error)
                if service == "securityhub" and short in {"InvalidAccessException",
                                                          "ResourceNotFoundException"}:
                    found[label] = "off"
                else:
                    errors[label] = short
                continue
            try:
                value = summarise(res.raw if isinstance(res.raw, dict) else {})
            except (AttributeError, TypeError):
                value = None
            if value not in (None, [], {}):
                found[label] = value
        in_use = sorted(k for k in found if k not in NOT_USAGE)
        return {"in_use": bool(in_use), "resources": found, "errors": errors}

    per_region = runner.each_region(regions, one, workers)
    account = {}
    for label, service, op, args in [
            ("cloudtrail trails", "cloudtrail", "describe-trails", ["--include-shadow-trails"]),
            ("organization", "organizations", "describe-organization", []),
            ("iam summary", "iam", "get-account-summary", [])]:
        res = runner.call(service, op, args, regions[0] if regions else "us-east-1")
        account[label] = res.as_json()
    trails = _list(account.get("cloudtrail trails"), "trailList")
    account["cloudtrail trails"] = [_trail(runner, t) for t in trails] if trails else (
        account["cloudtrail trails"] if isinstance(account["cloudtrail trails"], dict)
        and "error" in account["cloudtrail trails"] else "none")
    buckets = _bucket_regions(runner, regions[0] if regions else "us-east-1", workers)
    return {"regions_checked": regions, "account": account, "s3_buckets_by_region": buckets,
            "regions": per_region,
            "regions_in_use": [r for r, v in per_region.items() if v["in_use"]]
            + sorted(r for r in set(buckets) - set(regions) - {"error"}
                     if not r.startswith("unknown"))}


def _trail(runner: Runner, t: dict) -> dict:
    status = runner.call("cloudtrail", "get-trail-status", ["--name", str(t.get("TrailARN"))],
                         t.get("HomeRegion"))
    return {"name": t.get("Name"), "home": t.get("HomeRegion"),
            "multiRegion": t.get("IsMultiRegionTrail"),
            "organization": t.get("IsOrganizationTrail"), "bucket": t.get("S3BucketName"),
            "logging": _get(status.raw, "IsLogging") if status.ok else _short(status.error)}


def _bucket_regions(runner: Runner, region: str, workers: int) -> dict:
    res = runner.call("s3api", "list-buckets", [], region)
    if not res.ok:
        return {"error": _short(res.error)}
    names = [b.get("Name") for b in _list(res.raw, "Buckets") if b.get("Name")]

    def loc(name):
        r = runner.call("s3api", "get-bucket-location", ["--bucket", name], region)
        if not r.ok:
            return "unknown (" + _short(r.error) + ")"
        return _get(r.raw, "LocationConstraint") or "us-east-1"

    out: dict = {}
    for name, where in runner.each_region(names, loc, workers).items():
        out.setdefault(where, []).append(name)
    return out


def _open_rules(group: dict) -> list:
    rules = []
    for perm in _list(group, "IpPermissions"):
        v4 = any(r.get("CidrIp") == OPEN_V4 for r in _list(perm, "IpRanges"))
        v6 = any(r.get("CidrIpv6") == OPEN_V6 for r in _list(perm, "Ipv6Ranges"))
        if not (v4 or v6):
            continue
        proto = str(perm.get("IpProtocol"))
        if proto == "-1":
            ports = "all traffic (every protocol and port)"
        elif perm.get("FromPort") in (None, -1) or (perm.get("FromPort") == 0
                                                    and perm.get("ToPort") == 65535):
            ports = f"{proto}: all ports"
        elif perm.get("FromPort") == perm.get("ToPort"):
            ports = f"{proto} {perm.get('FromPort')}"
        else:
            ports = f"{proto} {perm.get('FromPort')}-{perm.get('ToPort')}"
        rules.append({"ports": ports, "source": " and ".join(
            s for s, on in ((OPEN_V4, v4), (OPEN_V6, v6)) if on)})
    return rules


def _attachment(eni: dict) -> str:
    att = eni.get("Attachment") or {}
    kind = eni.get("InterfaceType") or "interface"
    if att.get("InstanceId"):
        return f"ec2 instance {att['InstanceId']}"
    owner = eni.get("RequesterId") or ""
    desc = str(eni.get("Description") or "")
    for word, name in (("RDSNetworkInterface", "rds database"), ("ELB ", "load balancer"),
                       ("ElastiCache", "elasticache"), ("Lambda", "lambda"),
                       ("arn:aws:ecs", "ecs task"), ("EFS", "efs"), ("VPC Endpoint",
                                                                       "vpc endpoint")):
        if word in desc:
            return f"{name}: {desc[:80]}"
    return f"{kind} {desc[:60] or owner}".strip()


def firewalls(runner: Runner, regions: list[str], workers: int = 8) -> dict:
    def one(region):
        res = runner.call("ec2", "describe-security-groups", [], region)
        if not res.ok:
            return {"error": _short(res.error)}
        open_groups = [(g, _open_rules(g)) for g in _list(res.raw, "SecurityGroups")]
        open_groups = [(g, r) for g, r in open_groups if r]
        if not open_groups:
            return {"open_groups": []}
        enis = runner.call("ec2", "describe-network-interfaces", [], region)
        by_group: dict = {}
        for eni in _list(enis.raw, "NetworkInterfaces") if enis.ok else []:
            for g in _list(eni, "Groups"):
                by_group.setdefault(g.get("GroupId"), []).append(_attachment(eni))
        rows = []
        for g, rules in open_groups:
            attached = by_group.get(g.get("GroupId"), [])
            rows.append({"id": g.get("GroupId"), "name": g.get("GroupName"),
                         "vpc": g.get("VpcId"), "open": rules,
                         "attached_to": attached if enis.ok else "unknown (" +
                         _short(enis.error) + ")",
                         "in_use": bool(attached) if enis.ok else None})
        return {"open_groups": rows}
    return runner.each_region(regions, one, workers)


def task_definitions(runner: Runner, regions: list[str], limit: int = 300,
                     workers: int = 4) -> dict:
    """Every revision, active and inactive: inactive revisions stay readable until deleted."""
    def one(region):
        arns, errors = [], []
        for status in ("ACTIVE", "INACTIVE"):
            res = runner.call("ecs", "list-task-definitions", ["--status", status], region)
            if res.ok:
                arns += [(a, status) for a in _list(res.raw, "taskDefinitionArns")]
            else:
                errors.append(_short(res.error))
        if not arns:
            return {"revisions": 0, "errors": errors} if errors else {"revisions": 0}
        families: dict = {}
        for arn, status in arns[:limit]:
            res = runner.call("ecs", "describe-task-definition", ["--task-definition", arn],
                              region)
            fam_rev = arn.rsplit("/", 1)[-1]
            family = fam_rev.rsplit(":", 1)[0]
            f = families.setdefault(family, {"active": 0, "inactive": 0,
                                             "revisions_with_plain_secret_names": {}})
            f["active" if status == "ACTIVE" else "inactive"] += 1
            if not res.ok:
                continue
            plain = sorted({e.get("name") for c in _list(res.raw, "taskDefinition",
                                                          "containerDefinitions")
                            for e in _list(c, "environment")
                            if SECRET_NAME_RX.search(str(e.get("name")))})
            if plain:
                f["revisions_with_plain_secret_names"][fam_rev + f" ({status.lower()})"] = plain
        out = {"revisions": len(arns), "families": families}
        if len(arns) > limit:
            out["not_checked"] = len(arns) - limit
        return out
    return runner.each_region(regions, one, workers)

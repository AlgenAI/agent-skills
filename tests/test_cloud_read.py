"""The read-only AWS helper (shared/cloud_read): allowlist, redaction, masking and the checks.

No test contacts AWS: the runner is pointed at a small Python fake of the AWS CLI that records
every call and answers from a table.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "shared"))

from cloud_read import checks, policy  # noqa: E402
from cloud_read.runner import Runner, mask_text, redact  # noqa: E402

ACCOUNT = "123456789012"
FAKE = r'''
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_AWS_LOG"], "a", encoding="utf-8") as f:
    f.write(" ".join(args) + "\n")
region = args[args.index("--region") + 1] if "--region" in args else "none"
key = " ".join(args[:2])
answers = json.loads(os.environ["FAKE_AWS_ANSWERS"])
ans = answers.get(f"{key}@{region}", answers.get(key))
if ans is None:
    print("{}")
elif isinstance(ans, str) and ans.startswith("ERROR"):
    sys.stderr.write("An error occurred (" + ans[6:] + ") when calling: " + region + "\n")
    sys.exit(254)
else:
    print(json.dumps(ans))
'''


class FakeAws:
    def __init__(self, answers: dict):
        self.dir = tempfile.mkdtemp()
        self.script = os.path.join(self.dir, "fake_aws.py")
        self.log = os.path.join(self.dir, "calls.log")
        with open(self.script, "w", encoding="utf-8") as f:
            f.write(FAKE)
        open(self.log, "w").close()
        self.answers = {"sts get-caller-identity": {
            "Account": ACCOUNT, "Arn": f"arn:aws:sts::{ACCOUNT}:assumed-role/Audit/me",
            "UserId": "AROAX:me"}, **answers}
        self._env = {}

    def __enter__(self):
        for k, v in (("FAKE_AWS_LOG", self.log),
                     ("FAKE_AWS_ANSWERS", json.dumps(self.answers))):
            self._env[k] = os.environ.get(k)
            os.environ[k] = v
        return self

    def __exit__(self, *exc):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.dir, ignore_errors=True)

    def runner(self) -> Runner:
        r = Runner([sys.executable, self.script])
        assert r.identity().ok
        return r

    def calls(self) -> list[str]:
        with open(self.log, encoding="utf-8") as f:
            return [ln.strip() for ln in f if ln.strip()]


class PolicyTest(unittest.TestCase):
    def test_allowlist_has_no_change_or_data_operations(self):
        verbs = ("create", "put", "update", "delete", "modify", "enable", "disable", "tag",
                 "untag", "start", "stop", "reboot", "attach", "detach", "authorize", "revoke",
                 "restore", "copy", "run", "invoke", "send", "receive", "execute", "decrypt",
                 "scan", "query", "assume", "register", "deregister", "import", "export-")
        for svc, ops in policy.ALLOWED.items():
            for op in ops:
                self.assertTrue(op.startswith(("describe-", "list-", "get-")), (svc, op))
                self.assertFalse(op.split("-")[0] in verbs, (svc, op))
        forbidden = {("s3api", "get-object"), ("s3api", "list-objects-v2"),
                     ("logs", "get-log-events"), ("logs", "filter-log-events"),
                     ("logs", "get-query-results"), ("dynamodb", "get-item"),
                     ("secretsmanager", "get-secret-value"), ("ssm", "get-parameter"),
                     ("ssm", "get-parameters-by-path"), ("ssm", "get-parameter-history"),
                     ("ec2", "get-password-data"), ("ec2", "get-console-output"),
                     ("ec2", "describe-instance-attribute"), ("lambda", "get-function"),
                     ("ecr", "get-authorization-token"), ("ecr", "get-login-password"),
                     ("iam", "get-credential-report"), ("iam", "list-users"),
                     ("cognito-idp", "list-users"), ("cloudtrail", "lookup-events"),
                     ("organizations", "list-accounts"), ("sts", "get-session-token"),
                     ("athena", "get-query-results"), ("kinesis", "get-records"),
                     ("securityhub", "get-findings")}
        for svc, op in forbidden:
            self.assertTrue(policy.check(svc, op, []), (svc, op))

    def test_refusals(self):
        self.assertEqual(policy.check("s3api", "list-buckets", []), [])
        for svc, op, args, word in [
                ("s3api", "list-buckets", ["--endpoint-url", "http://x"], "endpoint"),
                ("s3api", "list-buckets", ["--endpoint-url=http://x"], "endpoint"),
                ("rds", "describe-db-parameters", ["--db-parameter-group-name",
                                                   "file:///etc/passwd"], "file"),
                ("s3api", "list-buckets", ["--debug"], "debug"),
                ("s3api", "list-buckets", ["--region", "eu-west-1"], "helper"),
                ("lambda", "list-functions", ["--query", "Functions[].Environment"], "redacted"),
                ("ecs", "describe-task-definition", ["--output=text"], "JSON"),
                ("s3api", "list-buckets", ["--output", "text"], "JSON"),
                ("ec2", "describe-snapshot-attribute", ["--attribute", "productCodes"],
                 "createVolumePermission"),
                ("ec2", "terminate-instances", [], "allowlist")]:
            reasons = policy.check(svc, op, args)
            self.assertTrue(reasons and any(word in r for r in reasons), (svc, op, reasons))
        self.assertEqual(policy.check("ec2", "describe-snapshot-attribute",
                                      ["--attribute", "createVolumePermission"]), [])


class RedactMaskTest(unittest.TestCase):
    def test_redact_keeps_names_drops_values(self):
        data = {"Functions": [{"FunctionName": "f", "Environment": {"Variables": {
            "DB_PASSWORD": "hunter2", "MODE": "prod"}}}],
            "containerDefinitions": [{"environment": [{"name": "API_TOKEN", "value": "t0k"}],
                                      "secrets": [{"name": "DB", "valueFrom": "arn:x"}]}],
            "Stacks": [{"Parameters": [{"ParameterKey": "DbPass", "ParameterValue": "pw"},
                                       {"ParameterKey": "VpcId", "ParameterValue": "vpc-9"}]}],
            "Parameters": [{"ParameterName": "rds.force_ssl", "ParameterValue": "0"}],
            "OptionSettings": [
                {"Namespace": "aws:elasticbeanstalk:application:environment",
                 "OptionName": "SECRET_KEY", "Value": "abc"},
                {"Namespace": "aws:autoscaling:asg", "OptionName": "MinSize", "Value": "1"}],
            "HttpEndpointDestinationDescription": {"EndpointConfiguration": {
                "AccessKey": "k3y", "Url": "https://x"}},
            "MasterUserSecret": {"SecretArn": "arn:aws:secretsmanager:x", "SecretStatus": "ok"},
            "LaunchTemplateData": {"UserData": "IyEvYmluL3No"}}
        text = json.dumps(redact(data))
        for secret in ("hunter2", '"prod"', "t0k", '"pw"', '"abc"', "k3y", "IyEvYmluL3No"):
            self.assertNotIn(secret, text)
        for kept in ("DB_PASSWORD", "MODE", "API_TOKEN", "arn:x", "DbPass", "rds.force_ssl",
                     '"ParameterValue": "0"', "SECRET_KEY", '"Value": "1"',
                     "arn:aws:secretsmanager:x", "https://x", "vpc-9"):
            self.assertIn(kept, text)

    def test_mask(self):
        text = (f'{{"Arn": "arn:aws:iam::{ACCOUNT}:role/x", "OwnerId": "210987654321", '
                f'"Bucket": "tfstate-{ACCOUNT}-ap-south-1", "StoredBytes": 109876543210, '
                f'"Other": "arn:aws:s3:::b", "Peer": "arn:aws:ec2:ap-south-1:555566667777:vpc/v", '
                f'"Owner": "ops.lead@example.com"}}')
        out = mask_text(text, {ACCOUNT})
        for gone in (ACCOUNT, "210987654321", "555566667777", "ops.lead@example.com"):
            self.assertNotIn(gone, out)
        for kept in ("****9012", "tfstate-****9012-ap-south-1", "****4321", "****7777",
                     "109876543210", "<email>"):
            self.assertIn(kept, out)


class RunnerTest(unittest.TestCase):
    def test_refused_call_starts_nothing(self):
        with FakeAws({}) as fake:
            r = fake.runner()
            before = len(fake.calls())
            res = r.call("secretsmanager", "get-secret-value", ["--secret-id", "db"])
            self.assertFalse(res.ok)
            self.assertIn("refused", res.error)
            self.assertEqual(len(fake.calls()), before)

    def test_answers_are_redacted_and_masked(self):
        answers = {"lambda list-functions": {"Functions": [{
            "FunctionName": f"fn-{ACCOUNT}", "FunctionArn":
            f"arn:aws:lambda:ap-south-1:{ACCOUNT}:function:fn",
            "Environment": {"Variables": {"KEY": "CANARY"}}}]},
            "s3api list-buckets": "ERROR:AccessDenied"}
        with FakeAws(answers) as fake:
            r = fake.runner()
            res = r.call("lambda", "list-functions", [], "ap-south-1")
            text = json.dumps(res.data)
            self.assertNotIn("CANARY", text)
            self.assertNotIn(ACCOUNT, text)
            self.assertIn("fn-****9012", text)
            err = r.call("s3api", "list-buckets", [], "ap-south-1")
            self.assertFalse(err.ok)
            self.assertIn("AccessDenied", err.error)
            last = fake.calls()[-1]
            self.assertIn("--output json", last)
            self.assertIn("--region ap-south-1", last)

    def test_firewalls_report_all_traffic_and_attachment(self):
        answers = {
            "ec2 describe-security-groups": {"SecurityGroups": [
                {"GroupId": "sg-all", "GroupName": "db", "IpPermissions": [
                    {"IpProtocol": "-1", "IpRanges": [{"CidrIp": "0.0.0.0/0"}]}]},
                {"GroupId": "sg-v6", "GroupName": "web", "IpPermissions": [
                    {"IpProtocol": "tcp", "FromPort": 5432, "ToPort": 5432,
                     "Ipv6Ranges": [{"CidrIpv6": "::/0"}]}]},
                {"GroupId": "sg-closed", "GroupName": "ok", "IpPermissions": [
                    {"IpProtocol": "tcp", "FromPort": 443, "ToPort": 443,
                     "IpRanges": [{"CidrIp": "10.0.0.0/8"}]}]}]},
            "ec2 describe-network-interfaces": {"NetworkInterfaces": [
                {"Description": "RDSNetworkInterface", "Groups": [{"GroupId": "sg-all"}]}]}}
        with FakeAws(answers) as fake:
            out = checks.firewalls(fake.runner(), ["ap-south-1"])["ap-south-1"]["open_groups"]
        by_id = {g["id"]: g for g in out}
        self.assertEqual(set(by_id), {"sg-all", "sg-v6"})
        self.assertIn("all traffic", by_id["sg-all"]["open"][0]["ports"])
        self.assertTrue(by_id["sg-all"]["in_use"])
        self.assertIn("rds", by_id["sg-all"]["attached_to"][0])
        self.assertEqual(by_id["sg-v6"]["open"][0], {"ports": "tcp 5432", "source": "::/0"})
        self.assertFalse(by_id["sg-v6"]["in_use"])

    def test_task_definitions_include_inactive_revisions_names_only(self):
        arn = f"arn:aws:ecs:ap-south-1:{ACCOUNT}:task-definition/api:"
        answers = {
            "ecs list-task-definitions": {"taskDefinitionArns": [arn + "3"]},
            "ecs describe-task-definition": {"taskDefinition": {"containerDefinitions": [
                {"environment": [{"name": "DB_PASSWORD", "value": "CANARY"},
                                 {"name": "LOG_LEVEL", "value": "info"}]}]}}}
        with FakeAws(answers) as fake:
            out = checks.task_definitions(fake.runner(), ["ap-south-1"])["ap-south-1"]
            statuses = [c for c in fake.calls() if "list-task-definitions" in c]
        self.assertTrue(any("INACTIVE" in c for c in statuses))
        fam = out["families"]["api"]
        self.assertEqual((fam["active"], fam["inactive"]), (1, 1))
        self.assertIn(["DB_PASSWORD"], fam["revisions_with_plain_secret_names"].values())
        self.assertNotIn("CANARY", json.dumps(out))

    def test_sweep_finds_regions_and_security_services(self):
        answers = {
            "rds describe-db-instances@eu-west-1": {"DBInstances": [
                {"DBInstanceIdentifier": "dev-copy", "PubliclyAccessible": True}]},
            "securityhub describe-hub": "ERROR:InvalidAccessException",
            "cloudtrail describe-trails": {"trailList": []},
            "s3api list-buckets": {"Buckets": [{"Name": "b1"}]},
            "s3api get-bucket-location": {"LocationConstraint": "eu-west-1"}}
        with FakeAws(answers) as fake:
            out = checks.sweep(fake.runner(), ["ap-south-1", "eu-west-1"])
        self.assertEqual(out["regions_in_use"], ["eu-west-1"])
        self.assertEqual(out["account"]["cloudtrail trails"], "none")
        self.assertEqual(out["regions"]["ap-south-1"]["resources"]["security hub"], "off")
        self.assertEqual(out["s3_buckets_by_region"], {"eu-west-1": ["b1"]})


class FollowUpTest(unittest.TestCase):
    def test_masked_names_go_back_to_aws_unmasked(self):
        bucket = f"alb-logs-{ACCOUNT}"
        answers = {"s3api list-buckets": {"Buckets": [{"Name": bucket}]},
                   "s3api get-bucket-location": {"LocationConstraint": "ap-south-1"}}
        with FakeAws(answers) as fake:
            r = fake.runner()
            out = r.clean_obj(checks.sweep(r, ["ap-south-1"]))
            calls = fake.calls()
            self.assertTrue(any(f"--bucket {bucket}" in c for c in calls), calls)
            self.assertEqual(out["s3_buckets_by_region"], {"ap-south-1": ["alb-logs-****9012"]})
            self.assertNotIn(ACCOUNT, json.dumps(out))
            # an agent passes back what it was shown
            r.call("elbv2", "describe-load-balancer-attributes", [
                "--load-balancer-arn",
                "arn:aws:elasticloadbalancing:ap-south-1:****9012:loadbalancer/app/x/1"])
            self.assertIn(f":{ACCOUNT}:loadbalancer", fake.calls()[-1])

    def test_not_configured_is_a_state_not_an_error(self):
        answers = {"s3api get-public-access-block": "ERROR:NoSuchPublicAccessBlockConfiguration",
                   "organizations describe-organization":
                       "ERROR:AWSOrganizationsNotInUseException",
                   "s3api get-bucket-policy": "ERROR:AccessDenied"}
        with FakeAws(answers) as fake:
            r = fake.runner()
            pab = r.call("s3api", "get-public-access-block", ["--bucket", "b"])
            self.assertEqual(pab.as_json()["state"], "not set")
            org = r.call("organizations", "describe-organization", [])
            self.assertEqual(org.as_json()["state"], "not in an organization")
            denied = r.call("s3api", "get-bucket-policy", ["--bucket", "b"])
            self.assertIn("AccessDenied", denied.as_json()["error"])

    def test_identity_sees_group_policies(self):
        from cloud_read.cli import _identity_summary
        answers = {"sts get-caller-identity": {
            "Account": ACCOUNT, "Arn": f"arn:aws:iam::{ACCOUNT}:user/dev"},
            "iam list-attached-user-policies": {"AttachedPolicies": [
                {"PolicyName": "IAMUserChangePassword"}]},
            "iam list-groups-for-user": {"Groups": [{"GroupName": "admins"}]},
            "iam list-attached-group-policies": {"AttachedPolicies": [
                {"PolicyName": "AdministratorAccess"}]}}
        with FakeAws(answers) as fake:
            r = Runner([sys.executable, fake.script])
            ident = r.identity()
            out = r.clean_obj(_identity_summary(r, ident))
        self.assertIn("AdministratorAccess", out["attached_policies"])
        self.assertIn("change and read everything", out["warning"])
        self.assertEqual(out["groups"], ["admins"])
        self.assertNotIn(ACCOUNT, json.dumps(out))


class CliTest(unittest.TestCase):
    def test_stray_arguments_are_refused(self):
        from cloud_read.cli import main
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = main("dpdp-review", ["sweep", "--out-dir /tmp/x"])
        self.assertEqual(code, 2)
        self.assertIn("unrecognised", err.getvalue())

    def test_cli_must_be_aws(self):
        from cloud_read.cli import main
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                main("dpdp-review", ["identity", "--cli", sys.executable])
        self.assertIn("aws", str(ctx.exception.code))

    def test_allowed_lists_value_bearing(self):
        from cloud_read.cli import main
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main("dpdp-review", ["allowed"]), 0)
        listing = json.loads(buf.getvalue())
        self.assertIn("describe-trails", listing["cloudtrail"])
        self.assertIn("lambda list-functions", listing["_returned_as_redacted_json"])


if __name__ == "__main__":
    unittest.main()

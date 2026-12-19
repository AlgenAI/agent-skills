"""Runs allowed AWS CLI calls and cleans their answers: redaction first, then account masking.

The only module of the package that starts a program: the AWS CLI, directly (no shell), with
arguments that policy.check() has accepted. The answer is redacted and masked before it leaves
this module.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

from .policy import check

REDACTED = "<redacted>"
ACCOUNT_RX = re.compile(r"(?<!\d)\d{12}(?!\d)")
ARN_ACCOUNT_RX = re.compile(r"(arn:aws[\w-]*:[\w-]*:[\w-]*:)(\d{12})(?=[:/])")
ACCOUNT_FIELD_RX = re.compile(r'("[\w-]*(?:Account|account|Owner|owner)[\w-]*"\s*:\s*")(\d{12})(")')
EMAIL_RX = re.compile(r"[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
SECRET_KEY_RX = re.compile(r"password|passwd|secret|token|credential|apikey|api_key|accesskey",
                           re.I)
SECRET_KEY_SAFE_SUFFIX = re.compile(r"(arn|id|ids|name|names|status|type|enabled|version|"
                                    r"date|time|config|configuration|options|rotation|"
                                    r"rotationenabled|kmskeyid|length)$", re.I)
ENV_LISTS = {"environment", "environmentvariables", "environmentfiles"}
ENV_DICTS = {"variables", "runtimeenvironmentvariables", "environmentvariables"}
# A CloudFormation parameter whose name looks like it holds a secret (NoEcho ones already come
# back as ****); other parameters (VPC IDs, names, sizes) stay readable.
SECRET_PARAM_RX = re.compile(r"pass|secret|token|api_?key|private|credential|auth|dsn|signing|"
                             r"salt|key$", re.I)
MASKED_RX = re.compile(r"\*{4}(\d{4})")
# Error codes that mean "this is not configured", not "access denied".
NOT_CONFIGURED = {
    "NoSuchPublicAccessBlockConfiguration": "not set", "NoSuchBucketPolicy": "not set",
    "NoSuchLifecycleConfiguration": "not set", "NoSuchTagSet": "not set",
    "ServerSideEncryptionConfigurationNotFoundError": "not set",
    "ReplicationConfigurationNotFoundError": "not set",
    "ObjectLockConfigurationNotFoundError": "not set",
    "OwnershipControlsNotFoundError": "not set", "NoSuchEntity": "not set",
    "RepositoryPolicyNotFoundException": "not set", "LifecyclePolicyNotFoundException": "not set",
    "InvalidAccessException": "off (not subscribed)",
    "AWSOrganizationsNotInUseException": "not in an organization",
    "ResourceNotFoundException": "not found",
}
ERROR_CODE_RX = re.compile(r"\(([A-Za-z]+)\)")


def mask_account(account: str) -> str:
    return "****" + account[-4:]


def mask_text(text: str, accounts: set[str] | None = None) -> str:
    """Mask the given account IDs anywhere (also inside names), account IDs in ARNs and account
    or owner fields, and e-mail addresses."""
    for acct in sorted(accounts or (), key=len, reverse=True):
        if ACCOUNT_RX.fullmatch(acct):
            text = text.replace(acct, mask_account(acct))
    text = ARN_ACCOUNT_RX.sub(lambda m: m.group(1) + mask_account(m.group(2)), text)
    text = ACCOUNT_FIELD_RX.sub(lambda m: m.group(1) + mask_account(m.group(2)) + m.group(3),
                                text)
    return EMAIL_RX.sub("<email>", text)


def _secret_key(key: str) -> bool:
    return bool(SECRET_KEY_RX.search(key)) and not SECRET_KEY_SAFE_SUFFIX.search(key)


def redact(obj):
    """Replace environment values, parameter values, user data and secret-named string fields
    with <redacted>; keep every name."""
    if isinstance(obj, list):
        return [redact(v) for v in obj]
    if not isinstance(obj, dict):
        return obj
    out = {}
    for key, value in obj.items():
        low = key.lower()
        if low in ENV_DICTS and isinstance(value, dict):
            out[key] = {k: REDACTED for k in value}
        elif low in ENV_LISTS and isinstance(value, list):
            out[key] = [{k: (REDACTED if k.lower() == "value" else redact(v))
                         for k, v in item.items()} if isinstance(item, dict) else REDACTED
                        for item in value]
        elif low == "optionsettings" and isinstance(value, list):
            out[key] = [dict(item, Value=REDACTED)
                        if isinstance(item, dict) and "environment" in str(item.get("Namespace"))
                        and "Value" in item else redact(item) for item in value]
        elif low in {"userdata", "resolvedvalue"} or (
                low == "parametervalue" and SECRET_PARAM_RX.search(str(obj.get("ParameterKey")))):
            out[key] = REDACTED  # secret-named stack parameters; RDS parameters stay
        elif isinstance(value, str) and _secret_key(key) and value:
            out[key] = REDACTED
        else:
            out[key] = redact(value)
    return out


def find_cli(path: str | None) -> list[str]:
    """The AWS CLI to start. A path given by the user must name an aws executable."""
    if path:
        base = os.path.basename(path).lower()
        if os.path.splitext(base)[0] != "aws" or base.endswith(".py"):
            raise SystemExit(f"--cli must point to the AWS CLI (a file named aws), not {path!r}")
        if not os.path.isfile(path):
            raise SystemExit(f"--cli: {path} does not exist")
        return [os.path.abspath(path)]
    found = shutil.which("aws")
    if not found:
        raise SystemExit("the AWS CLI (aws) is not on the PATH; install it or pass --cli")
    return [found]


class Result:
    """data is what may be shown (redacted and masked); raw is redacted but not masked, for the
    helper's own follow-up calls only (a masked name or ARN cannot be passed back to AWS)."""

    def __init__(self, ok: bool, data=None, text: str = "", error: str = "", raw=None,
                 state: str = ""):
        self.ok, self.data, self.text, self.error = ok, data, text, error
        self.raw = data if raw is None else raw
        self.state = state

    def as_json(self):
        if self.state:
            return {"state": self.state, "code": self.error}
        if self.ok:
            return self.data if self.data is not None else self.text
        return {"error": self.error}


class Runner:
    """cli is the command that starts the AWS CLI, as a list (tests pass a Python fake)."""

    def __init__(self, cli: list[str], profile: str | None = None, timeout: int = 120):
        self.cli, self.profile, self.timeout = cli, profile, timeout
        self.accounts: set[str] = set()
        # The CLI must never wait on a pager or an interactive prompt.
        os.environ["AWS_PAGER"] = ""
        os.environ["AWS_CLI_AUTO_PROMPT"] = "off"

    def _start(self, cmd: list[str]) -> tuple[int, str, str]:
        try:
            proc = subprocess.run(self.cli + cmd, stdin=subprocess.DEVNULL, capture_output=True,
                                  timeout=self.timeout, check=False)
        except subprocess.TimeoutExpired:
            return 124, "", f"timed out after {self.timeout} s"
        return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
                proc.stderr.decode("utf-8", "replace"))

    def clean(self, text: str) -> str:
        return mask_text(text, self.accounts)

    def clean_obj(self, obj):
        """Mask a JSON-ready value built from raw answers, before it is printed or saved."""
        return json.loads(self.clean(json.dumps(obj, default=str)))

    def unmask(self, arg: str) -> str:
        """****1234 in an argument back to the confirmed account ending in 1234."""
        def back(m):
            full = [a for a in self.accounts if a.endswith(m.group(1))]
            return full[0] if len(full) == 1 else m.group(0)
        return MASKED_RX.sub(back, arg)

    def call(self, service: str, operation: str, args: list[str] | None = None,
             region: str | None = None) -> Result:
        args = list(args or [])
        reasons = check(service, operation, args)
        if reasons:
            return Result(False, error="refused: " + "; ".join(reasons))
        if "self" in args and service == "s3control":  # --account-id self
            if not self.accounts:
                return Result(False, error="confirm the identity first")
            args = [next(iter(self.accounts)) if a == "self" else a for a in args]
        args = [self.unmask(a) for a in args]
        cmd = [service, operation, *args, "--output", "json"]
        if region:
            cmd += ["--region", region]
        if self.profile:
            cmd += ["--profile", self.profile]
        code, out, err = self._start(cmd)
        if code != 0:
            first = next((ln.strip() for ln in err.splitlines() if ln.strip()), f"exit {code}")
            m = ERROR_CODE_RX.search(first)
            if m and m.group(1) in NOT_CONFIGURED:
                return Result(True, data={}, error=m.group(1), state=NOT_CONFIGURED[m.group(1)])
            return Result(False, error=self.clean(first[:300]))
        text = out.strip()
        if not text:
            return Result(True, data={})
        try:
            data = json.loads(text)
        except ValueError:
            return Result(True, text=self.clean(text))
        data = redact(data)
        return Result(True, data=self.clean_obj(data), raw=data)

    def identity(self) -> Result:
        reasons = check("sts", "get-caller-identity", [])
        assert not reasons
        cmd = ["sts", "get-caller-identity", "--output", "json"]
        if self.profile:
            cmd += ["--profile", self.profile]
        code, out, err = self._start(cmd)
        if code != 0:
            first = next((ln.strip() for ln in err.splitlines() if ln.strip()), f"exit {code}")
            return Result(False, error=mask_text(first[:300]))
        try:
            raw = json.loads(out)
        except ValueError:
            return Result(False, error="sts get-caller-identity did not return JSON")
        acct = str(raw.get("Account", ""))
        if ACCOUNT_RX.fullmatch(acct):
            self.accounts.add(acct)
        return Result(True, data=json.loads(self.clean(json.dumps(raw))))

    def regions(self, default_region: str | None) -> tuple[list[str], str]:
        """Regions enabled for the account; falls back to us-east-1 to ask when none is set."""
        res = self.call("ec2", "describe-regions", [], default_region or "us-east-1")
        if not res.ok:
            return [], res.error
        names = sorted(r.get("RegionName") for r in (res.data or {}).get("Regions", [])
                       if isinstance(r, dict) and r.get("RegionName"))
        return names, ""

    def each_region(self, regions: list[str], fn, workers: int = 8) -> dict:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            results = list(pool.map(fn, regions))
        return dict(zip(regions, results))

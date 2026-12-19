"""Command line for the read-only AWS helper; each skill's scripts/cloud_read.py calls main()."""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import tempfile

from . import checks
from .policy import ALLOWED, VALUE_BEARING, is_global
from .runner import Runner, find_cli

COMMANDS = {
    "identity": "who is signed in (account masked) and whether the identity looks read-only",
    "regions": "regions enabled for the account",
    "call": "one allowed call: call <service> <operation> [its options]",
    "sweep": "inventory of every enabled region: data stores, compute, deployments, "
             "security services, bucket regions, trails",
    "firewalls": "security groups open to the internet, with protocol, ports and what each "
                 "is attached to, in every region",
    "task-definitions": "every ECS task-definition revision, active and inactive, with plain "
                        "environment entries whose names look secret (names only)",
    "allowed": "the allowlist of calls",
}


def _print(obj) -> None:
    text = json.dumps(obj, indent=1, ensure_ascii=False, default=str)
    try:
        sys.stdout.write(text + "\n")
    except UnicodeEncodeError:  # a Windows console without UTF-8
        sys.stdout.write(text.encode("ascii", "replace").decode("ascii") + "\n")


def _save(name: str, obj, out_dir: str | None) -> str:
    folder = out_dir or os.path.join(tempfile.gettempdir(), "algen-cloud-read")
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(folder, f"{name}-{stamp}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False, default=str)
    return path


def _policy_names(res, key: str = "AttachedPolicies") -> list:
    items = (res.raw or {}).get(key, []) if res.ok and isinstance(res.raw, dict) else []
    return [p.get("PolicyName") if isinstance(p, dict) else p for p in items]


def _identity_summary(runner: Runner, res) -> dict:
    """Built from the raw answer (names are needed for follow-up calls); masked by the caller."""
    data = res.raw or {}
    arn = str(data.get("Arn", ""))
    out = {"account": data.get("Account"), "arn": arn}
    attached, inline, unreadable = [], [], []

    def collect(op, flag, name, key="AttachedPolicies", into=attached):
        r = runner.call("iam", op, [flag, name])
        if r.ok:
            into.extend(_policy_names(r, key))
        else:
            unreadable.append(f"{op}: {r.error[:80]}")
        return r

    if ":assumed-role/" in arn:
        role = arn.split(":assumed-role/", 1)[1].split("/", 1)[0]
        out["kind"], out["role"] = "assumed role (temporary credentials)", role
        collect("list-attached-role-policies", "--role-name", role)
        collect("list-role-policies", "--role-name", role, "PolicyNames", inline)
    elif ":user/" in arn:
        user = arn.split(":user/", 1)[1].rsplit("/", 1)[-1]
        out["kind"] = "IAM user (long-lived credentials)"
        collect("list-attached-user-policies", "--user-name", user)
        collect("list-user-policies", "--user-name", user, "PolicyNames", inline)
        groups = runner.call("iam", "list-groups-for-user", ["--user-name", user])
        names = [g.get("GroupName") for g in (groups.raw or {}).get("Groups", [])
                 ] if groups.ok else []
        if not groups.ok:
            unreadable.append(f"list-groups-for-user: {groups.error[:80]}")
        out["groups"] = names
        for g in names:
            collect("list-attached-group-policies", "--group-name", g)
            collect("list-group-policies", "--group-name", g, "PolicyNames", inline)
    elif arn.endswith(":root"):
        out["kind"] = "root user"
    else:
        out["kind"] = "other"
    if out["kind"] not in ("root user", "other"):
        out["attached_policies"] = sorted(set(attached))
        out["inline_policies"] = sorted(set(inline))
        if unreadable:
            out["not_readable"] = unreadable
    broad = {"AdministratorAccess", "PowerUserAccess", "IAMFullAccess"} & set(attached)
    if out["kind"] == "root user" or broad:
        out["warning"] = ("this identity can change and read everything; the helper still "
                          "makes only allowlisted read calls, but a read-only role is the "
                          "safer way to run the review")
    elif out["kind"].startswith("IAM user"):
        out["warning"] = ("an IAM user with long-lived keys; prefer a read-only role through "
                          "single sign-on")
    if (inline or unreadable) and "warning" in out:
        out["warning"] += ("; inline or unreadable policies were not inspected, so broader "
                           "rights than listed are possible")
    elif inline or unreadable:
        out["warning"] = ("inline or unreadable policies were not inspected; the identity may "
                          "have broader rights than listed")
    return out


def main(skill: str, argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(
        prog="cloud_read.py", allow_abbrev=False,
        description=f"Read-only AWS configuration for {skill}'s cloud mode. Only allowlisted "
                    f"calls run; answers are redacted and the account ID is masked.",
        epilog="commands: " + "; ".join(f"{k}: {v}" for k, v in COMMANDS.items()))
    ap.add_argument("command", choices=sorted(COMMANDS))
    ap.add_argument("--cli", help="path to the aws executable (default: aws on the PATH)")
    ap.add_argument("--profile", help="AWS CLI profile to use (the user signs in to it)")
    ap.add_argument("--region", help="region for call; default: the CLI's configured region")
    ap.add_argument("--all-regions", action="store_true",
                    help="call: run in every enabled region")
    ap.add_argument("--regions", help="sweep, firewalls, task-definitions: comma-separated "
                                      "regions instead of every enabled region")
    ap.add_argument("--limit", type=int, default=300,
                    help="task-definitions: most revisions to describe per region")
    ap.add_argument("--save", action="store_true",
                    help="call: write the answer to a file in the temp folder and print a "
                         "summary (sweep and the checks always save)")
    ap.add_argument("--out-dir", help="folder for saved answers (default: the system temp "
                                      "folder; never a reviewed repository)")
    # Options of the helper may come before or after the command.
    own, rest = [], []
    i = 0
    takes_value = {"--cli", "--profile", "--region", "--regions", "--limit", "--out-dir"}
    while i < len(argv):
        tok = argv[i]
        name = tok.split("=", 1)[0]
        if name in takes_value or name in {"--all-regions", "--save", "-h", "--help"}:
            own.append(tok)
            if name in takes_value and "=" not in tok and i + 1 < len(argv):
                own.append(argv[i + 1])
                i += 1
        else:
            rest.append(tok)
        i += 1
    if not rest and not any(t in {"-h", "--help"} for t in own):
        ap.print_help()
        return 2
    args = ap.parse_args(own + rest[:1])
    extra = rest[1:]  # for call: <service> <operation> [options of the call]
    if args.command != "call" and extra:
        sys.stderr.write(f"unrecognised arguments for {args.command}: {' '.join(extra)} "
                         f"(write options as --name value or --name=value)\n")
        return 2

    if args.command == "allowed":
        listing = {svc: sorted(ops) for svc, ops in sorted(ALLOWED.items())}
        listing["_returned_as_redacted_json"] = sorted(" ".join(p) for p in VALUE_BEARING)
        _print(listing)
        return 0

    runner = Runner(find_cli(args.cli), args.profile)
    ident = runner.identity()
    if not ident.ok:
        sys.stderr.write(f"could not confirm the identity: {ident.error}\n")
        return 1
    if args.command == "identity":
        _print(runner.clean_obj(_identity_summary(runner, ident)))
        return 0

    region = args.region or os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
    if args.command == "regions":
        names, err = runner.regions(region)
        _print({"regions": names} if names else {"error": err})
        return 0 if names else 1

    if args.command == "call":
        if len(extra) < 2:
            sys.stderr.write("call needs <service> <operation>\n")
            return 2
        service, operation, opts = extra[0], extra[1], extra[2:]
        if args.all_regions and not is_global(service, operation):
            names, err = runner.regions(region)
            if not names:
                sys.stderr.write(f"could not list regions: {err}\n")
                return 1
            out = {r: res.as_json() for r, res in runner.each_region(
                names, lambda r: runner.call(service, operation, opts, r)).items()}
            ok = True
        else:
            res = runner.call(service, operation, opts, region)
            if not res.ok and res.error.startswith("refused"):
                sys.stderr.write(res.error + "\n")
                return 2
            out, ok = res.as_json(), res.ok
        if args.save:
            path = _save(f"{service}-{operation}", out, args.out_dir)
            _print({"saved": path, "size_bytes": os.path.getsize(path)})
        else:
            _print(out)
        return 0 if ok else 1

    if args.regions:
        names = [r.strip() for r in args.regions.split(",") if r.strip()]
    else:
        names, err = runner.regions(region)
        if not names:
            sys.stderr.write(f"could not list regions: {err}\n")
            return 1
    if args.command == "sweep":
        result = runner.clean_obj(checks.sweep(runner, names))
        path = _save("sweep", result, args.out_dir)
        summary = {"saved": path, "regions_checked": len(names),
                   "regions_in_use": result["regions_in_use"],
                   "account": result["account"],
                   "s3_buckets_by_region": {k: len(v) if isinstance(v, list) else v
                                            for k, v in result["s3_buckets_by_region"].items()},
                   "in_use": {r: v["resources"] for r, v in result["regions"].items()
                              if v["in_use"]}}
        _print(summary)
        return 0
    if args.command == "firewalls":
        result = runner.clean_obj(checks.firewalls(runner, names))
        path = _save("firewalls", result, args.out_dir)
        _print({"saved": path, "open_groups": {r: v for r, v in result.items()
                                               if v.get("open_groups") or v.get("error")}})
        return 0
    if args.command == "task-definitions":
        result = runner.clean_obj(checks.task_definitions(runner, names, args.limit))
        path = _save("task-definitions", result, args.out_dir)
        _print({"saved": path, "by_region": {r: v for r, v in result.items()
                                             if v.get("revisions") or v.get("errors")}})
        return 0
    return 2

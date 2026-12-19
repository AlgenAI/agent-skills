#!/usr/bin/env python3
"""Read a deployed AWS account's configuration for the dpdp-review cloud mode, read-only.

    python3 cloud_read.py identity                 who is signed in (account masked)
    python3 cloud_read.py sweep                    every enabled region: what is deployed where
    python3 cloud_read.py firewalls                open security groups and what they protect
    python3 cloud_read.py task-definitions         every ECS revision: secret-named plain values
    python3 cloud_read.py call <service> <operation> [options] [--region R | --all-regions]
    python3 cloud_read.py allowed                  the allowlist

Common options: --cli <path to aws>, --profile <name>, --regions a,b, --out-dir <folder>.

Only calls on the allowlist run (configuration, never stored data or secret values, never a
change); environment and secret values are redacted and account IDs masked before anything is
printed. Larger answers are saved in the system temp folder. It starts only the AWS CLI, with
no shell. The user signs in to AWS themselves; this script reads no credentials. Standard
library only.

The code is the cloud_read package next to this file, shared with this repository's other
skills (edit the canonical copy in shared/cloud_read/, then run scripts/sync_shared.py).
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:  # also when run with python3 -I, which leaves the script dir out
    sys.path.insert(0, _HERE)

from cloud_read.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main("dpdp-review"))

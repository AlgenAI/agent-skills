"""Read-only access to a deployed AWS account for the review's optional cloud mode.

The skill's instructions say which calls a review may make; this package enforces it, so the
rules hold even when the signed-in identity could do more (an administrator, an IAM user with
broad rights). Every call goes through policy.check() and runner.Runner:

- Only operations on the allowlist in policy.py run. Each one returns configuration; none
  returns stored data (objects, log events, table items, users, secret values), changes the
  account or opens a session. Anything else is refused before a program is started.
- Options that would redirect the CLI or read local files (an endpoint URL, file:// or URL
  parameters, CLI input files, debug output) are refused.
- Answers that can carry environment values or secrets (Lambda, ECS task definitions,
  CloudFormation parameters, App Runner, Elastic Beanstalk, Firehose) are always fetched as
  JSON without --query, and their values are replaced with "<redacted>" before anything is
  printed or saved; names stay. Other fields named like passwords, tokens or secrets are
  redacted everywhere, and e-mail addresses are replaced with "<email>".
- The signed-in account ID, and every other 12-digit account ID in an ARN or an account field,
  is masked to its last four digits (****1234), also inside resource names.
- The AWS CLI is started directly (no shell), with its pager and auto-prompt off, and nothing
  else: no credentials are read, written or passed by this package.

Standard library only; works on Linux, macOS and Windows.
"""

from .policy import ALLOWED, check  # noqa: F401
from .runner import Runner, mask_text, redact  # noqa: F401

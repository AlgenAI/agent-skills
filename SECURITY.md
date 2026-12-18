# Security policy

## Reporting a vulnerability

Report security problems privately through GitHub: open the repository's **Security** tab and
choose **Report a vulnerability**. Please do not open a public issue for them.

Include what you found, how to reproduce it (a minimal repository or file is ideal), and the
version or commit. We aim to acknowledge reports within 5 working days and to agree a fix and
disclosure date with you.

## What is in scope

- **The scanner** (`skills/dpdp-review/scripts/scan.py`). It is meant to be safe to run on a
  repository you do not trust. In scope: anything in a scanned repository that makes the
  scanner run code or start a program, read outside the repository, write anywhere, hang,
  or print a secret or personal-data value; and anything that makes `--git-history` run a
  program the repository configures or reach the network.
- **The skill's instructions** (`SKILL.md`, `references/`, `assets/`), where content in a
  reviewed repository could make an agent following them leak data, change code without
  approval, or act on instructions hidden in that repository.
- **Packaging**: the release zip or plugin shipping files it should not.

## Out of scope

- Legal accuracy. Report a wrong or outdated provision as a normal issue with the Gazette
  reference (see CONTRIBUTING.md).
- Findings the skill misses or reports wrongly in a codebase (false negatives and positives):
  open a normal issue.
- Vulnerabilities in the coding agents that load the skill; report those to their vendors.

## Supported versions

The latest release. Fixes are released as a new version with a CHANGELOG entry.

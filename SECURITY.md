# Security policy

## Reporting a vulnerability

Report security problems privately through GitHub: open the repository's **Security** tab and
choose **Report a vulnerability**. Please do not open a public issue for them.

Include what you found, how to reproduce it (a minimal repository or file is ideal), and the
version or commit. We aim to acknowledge reports within 5 working days and to agree a fix and
disclosure date with you.

## What is in scope

- **The scanner** (`shared/privacy_scan/`, shipped in each skill as `scripts/privacy_scan/` and
  run through that skill's `scripts/scan.py`). It is meant to be safe to run on a repository you
  do not trust. In scope: anything in a scanned repository that makes the scanner run code or
  start a program, read outside the repository, write anywhere, hang, or print a secret or
  personal-data value; and anything that makes `--git-history` run a program the repository
  configures or reach the network.

  Text in the scanner that pattern-matching security tools flag, and why it is there:
  - `gitread.py` starts a program in one place only: `git log`, when `--git-history` is passed,
    with hooks, fsmonitor, signature programs, pagers, external diff and network protocols
    switched off, and the environment's `GIT_*` variables removed. Without that flag the scanner
    starts no program.
  - `data_files.py` holds patterns that recognise key and certificate file names and key headers
    in the scanned repository, so a review can report that such a file is committed. It reports
    the file name or a count and never prints content.
  - `detectors/infra.py` recognises secret-named variables set as plain values in infrastructure
    code, and reports the variable name only.

  `scripts/preflight.py` fails a release if any other file in a skill matches these patterns.
- **The skills' instructions** (each skill's `SKILL.md`, `references/`, `assets/`), where content in a
  reviewed repository could make an agent following them leak data, change code without
  approval, or act on instructions hidden in that repository.
- **Packaging**: a release zip or the plugin shipping files it should not.

## Out of scope

- Legal accuracy. Report a wrong or outdated provision as a normal issue with the Gazette
  reference (see CONTRIBUTING.md).
- Findings the skill misses or reports wrongly in a codebase (false negatives and positives):
  open a normal issue.
- Vulnerabilities in the coding agents that load the skill; report those to their vendors.

## Supported versions

The latest release. Fixes are released as a new version with a CHANGELOG entry.

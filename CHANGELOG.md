# Changelog

## 1.0.0, 2026-12-18

First public release.

### dpdp-review skill

- Reviews one repository or a system of several (backends, web frontends, AI agents, jobs,
  infrastructure code) against India's DPDP Act 2023 and DPDP Rules 2025 (G.S.R. 846(E), with
  corrigenda G.S.R. 892(E)), and writes a report with `path:line` evidence, the provision, the
  due date, what is already compliant, questions for a human and a fix plan. Implements only
  the work packages the user approves.
- Checklist A-N: inventory and roles, notice and consent, security, breach readiness,
  retention and erasure, rights, processors and transfers, automated decisions, children,
  tracking, employment, governance, AI agents and analytics, and Data Processor duties.
- Law reference: commencement dates; the IT Act s. 43A and SPDI Rules 2011 (in force until 13
  May 2027) and the CERT-In Directions 2022 (6-hour incident reports, 180-day logs in India),
  so reports separate "in force today" from "due by 13 May 2027"; which rights attach to which
  ground (access, correction and erasure for consent and s. 7(a) data; grievance and nomination
  for everyone); the 90-day response ceiling and MeitY's reading of it; the r. 7 breach notice
  contents and the six-item 72-hour report; Third Schedule thresholds and exceptions;
  verifiable parental consent under r. 10; Significant Data Fiduciary criteria and
  localisation; Government information calls and non-disclosure (s. 36, r. 23); Consent
  Manager conditions; common misreadings to avoid.
- Good-practice checks, labelled as such and never reported as breaches: dependency and code
  scanning, keys from a KMS with rotation, privileged and break-glass access, data-class tags,
  no production data in staging or CI, profiling as its own purpose, whole-tenant return at
  contract end.

### Scanner (`scripts/scan.py`)

- Read-only lead finder, Python 3.9+ standard library only, on Linux, macOS and Windows.
- Safe on untrusted repositories: opens regular files only (no symlinks or paths through them,
  no named pipes or devices), reads tracked files from `.git/index` in Python (index versions
  2-4, SHA-1 and SHA-256), and starts no process by default. `--git-history` opts in to a
  hardened `git log` sweep (absolute git path outside the repository, `GIT_*` variables removed,
  no lazy fetch or network protocols, repository hooks, fsmonitor, signature programs, pagers,
  external diff and text conversion overridden) and refuses partial clones.
- Prints counts, host names, file names and variable names, never values; withholds data file
  names that look like a person's name or a CV.
- `--jobs N` worker processes (default: CPU count, at most 8) with output identical to a
  single-process run.
- `--patterns` file for sector and product terms; `--format md|json`; `--max N`; `--no-git`.

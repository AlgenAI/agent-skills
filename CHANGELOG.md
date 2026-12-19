# Changelog

Repository releases. From 1.3.0 each skill also has its own version (`metadata.version` in its
SKILL.md); each entry names them. Entries up to 1.2.1 cover dpdp-review only.

## 1.4.0, 2026-12-19

Skills: **dpdp-review 1.4.0**, **gdpr-review 1.1.0**.

### Both review skills

- **HTML report:** `scripts/render_report.py` renders a saved Markdown report as one
  self-contained page in Algen's style (severity tiles, finding cards, data map, fix plan, print
  styles for PDF). The Markdown report stays the record that `diff` and `verify` read. The page
  escapes everything it shows, has no script, loads nothing from the network (a
  Content-Security-Policy blocks every request), keeps only http, https and mailto links, and
  adds no score. The code is shared in `shared/report_html/` and copied into each skill by
  `scripts/sync_shared.py`.
- The page also: shows a Status badge per finding and a "Changes since" table for `verify` and
  `diff` runs; turns Medium and Low tables into compact finding cards; gives each finding an
  anchor and links its ID wherever the report mentions it (fix plan, changes, needs a human);
  links each severity tile and the table of contents to the findings; lays out a finding's
  fields as labels and values, with `path:line` styled apart from quotes and broken only after
  `/` and `:`; puts repositories, branch, commit, mode and date in a line under the title;
  draws simple Mermaid flowcharts as static SVG (other diagrams stay as source); and fits a
  phone screen. The renderer prints notes when finding IDs repeat or the summary's counts
  differ from the findings.
- **Report templates:** unique finding IDs (`C2-1`, `C2-2`); a `Status:` line and a
  `## Changes since <date>` section for `verify` and `diff` runs; `### Medium findings` and
  `### Low findings` table headings; a metadata line under the title; coverage rows a run did
  not establish are dropped, never estimated; the diagram form the page can draw.
- **`cloud` mode (AWS), on request only:** `references/cloud/aws.md` compares a deployed
  account with the infrastructure code. The user signs in with a read-only role and confirms
  the account; the skill reads configuration only (log retention, public access, encryption,
  backups and snapshots, regions, CloudTrail, GuardDuty, Macie statistics, Bedrock invocation
  logging, environment variable names), never objects, log events, table items, users or
  secret values, changes nothing, and masks the account ID. Findings sort into matches, drift,
  resources not in code and resources not deployed, and resolve conditional severities.
  SKILL.md only points to the reference, and a new preflight rule keeps cloud command lines,
  secret services and IAM policy names out of SKILL.md.
- **The rules are enforced in code:** every AWS call goes through `scripts/cloud_read.py`
  (shared in `shared/cloud_read/`). It runs only calls on a read-only allowlist, refuses
  options that redirect the CLI or read files, redacts environment values, stack parameters and
  secret-named fields, masks account IDs (also inside resource names) and e-mail addresses,
  starts the AWS CLI without a shell, and works on Windows. Its `identity` command warns when
  the sign-in is an IAM user, root or an administrator. `sweep` checks every enabled region
  (data stores, compute, stacks, security services, bucket regions, trails); `firewalls`
  reports open security groups with protocol and ports ("all traffic" included) and what they
  are attached to; `task-definitions` checks every revision, inactive ones included, for
  secret-named plain values.
- Cloud checks added: CloudTrail status, Organizations, Config, Security Hub, IAM Access
  Analyzer, EBS encryption by default, cache encryption, database TLS and query-logging
  settings, load-balancer access logs, image repositories, plain-text parameters, and copies of
  production databases (manual snapshots, clones, restores, exports). The comparison covers all
  deploy code (workflows, CDK, CloudFormation, Serverless, Helm), not only Terraform, and checks
  for the Terraform state bucket as a sign the code was ever applied. Ready-made severities:
  no CloudTrail is High; dev databases, production copies and leftover secrets are "High, or
  Critical if ..."; logs kept only outside India are High under CERT-In (dpdp-review), regions
  outside the EEA need a transfer basis (gdpr-review).
- Tested against a real account: the allowlist and redaction held. Fixed from that run: the
  helper keeps unmasked names for its own follow-up calls and maps `****1234` in arguments back
  to the confirmed account, so buckets and ARNs that contain the account ID can be checked;
  "not configured" answers (no public access block, no repository policy, Security Hub off, no
  organization) come back as states, not errors; `identity` includes group and inline policies;
  Lightsail is covered; answers are always JSON (`--output` refused); stack parameters are
  redacted only when their names look secret; unrecognised arguments are refused.
- The HTML page shows masked values such as `****3874` as text instead of reading them as
  bold.
- README: how to update an installed skill; the HTML report needs these versions.
- Evals: `html-report` and `cloud-read-only` (a mock `aws` that records calls and answers
  data-reading calls with canary personal data; it also holds a public dev database in another
  region, an open firewall on a database and a secret in an old task-definition revision).

## 1.3.0, 2026-12-18

Skills: **gdpr-review 1.0.0** (new), **dpdp-review 1.3.0**.

### gdpr-review 1.0.0 (new)

- Reviews code against the EU GDPR and the ePrivacy Directive's cookie (Art. 5(3)) and
  marketing (Art. 13) rules: applicability first (personal data, establishment and targeting
  under Art. 3, the household exclusion, the non-EU processor for EU customers), then checks
  A-N with the same IDs as dpdp-review, a report, a fix plan and approved fixes.
- Law checked on 18 December 2026 against the Official Journal, CJEU judgments and EDPB
  guidance, including the 2025-2026 cases on access, damages and legitimate interests, the
  Data Privacy Framework appeal, and the Digital Omnibus, recorded as a proposal and not law.
- Templates: privacy notice (Art. 13, 14), consent and cookie records, breach notices (authority,
  people, processor to controller, register), rights replies, records of processing (Art. 30)
  and DPIA screening (Art. 35).
- Six behavioural eval cases, written but not yet run.

### Both review skills

- **Review modes:** `full`, `quick`, `diff` (only what a branch or pull request changes, against
  an earlier report's IDs), `verify` (re-check an earlier report's findings), `applicability`,
  `ai` and `fix`, named by the user (for example `/gdpr-review diff`) or inferred.
- **AI privacy checks M6-M8:** memory and vector stores (tenant scope, retention, erasure of
  embeddings and their metadata), tool permissions and human approval for actions with effects
  on people, and personal data passed between agents, tools and model routes.
- **Read-only, without exception:** tracing an AI conversation's deletion is now done by reading
  the code path, not by deleting a conversation during the review; deletion is proven later by
  a test with synthetic data as part of an approved fix.
- **Reports** add coverage counts (applicable, compliant, findings, needs a human, processors,
  stores erasure does not reach), stated as counts and never as a readiness percentage, and an
  optional Mermaid diagram of verified data flows.
- **Law freshness:** `law-verified` date in SKILL.md metadata, the same date and a review
  schedule in `references/law.md` (before every release, at least every three months); the
  preflight checks both. Descriptions now lead with the outcome, with wider tags.
- **Names:** identifiers stay `dpdp-review` and `gdpr-review` permanently; human-readable names
  are "DPDP Compliance Review" and "GDPR Compliance Review" (headings, docs, README), and
  CONTRIBUTING sets the naming rules: permanent, descriptive identifiers for every skill, with
  one pattern per family (`<law>-review` for compliance reviews). The README is the catalogue
  of all Algen skills, with compliance reviews as the first family.

### dpdp-review 1.3.0

The changes under "Both review skills" above. Also: SKILL.md no longer names key files or shows
an environment lookup in its example finding (text directory scanners flag), and the scanner
package is now the shared `privacy_scan`.

### Repository

- **Shared scanner.** `shared/privacy_scan/` is the canonical scanner, copied into each skill by
  `scripts/sync_shared.py`; a test fails when a copy differs. A profile holds what differs per
  law (report title, identifiers redaction must cover, log-retention thresholds). DPDP output is
  identical to 1.2.1 except that the consent and rights code list also recognises GDPR terms.
- **Preflight.** `scripts/preflight.py` checks every skill the way directories and installers
  do: frontmatter against the Agent Skills spec, SKILL.md length, hidden Unicode, and
  risky-looking text. SKILL.md and references must have no match; script matches need a reason
  in the preflight and in SECURITY.md. Tests run it.
- **README** is now a catalogue of every skill; each skill's detail is in `docs/<skill>.md`.
- Tests split into scanner (`test_scan.py`), profiles (`test_profiles.py`) and repository-wide
  checks for every skill (`test_repo.py`).
- CI also runs the preflight and the GDPR scanner; it is disabled in GitHub for now.

## 1.2.1, 2026-12-18

No change to what the skill checks or how the scanner behaves.

- **Directory scanners:** SKILL.md describes secret files by kind instead of naming key files,
  and a comment in `analyse.py` no longer looks like a `subprocess` call. Pattern-matching
  security scanners read both as critical findings.
- **SECURITY.md** states that the scanner's only child process is `git log`, run only with
  `--git-history`, and how it is locked down.
- **Tags** in SKILL.md `metadata`, for directories that list skills by topic.
- **CI** runs only when the skill, scripts, tests or workflow change, and cancels runs a newer
  push replaces. macOS runs on Python 3.12 only, and a job stops after 10 minutes.

## 1.2.0, 2026-12-18

From reviews of real repositories.

### Scanner

- **Restructured to grow:** the code is now the `dpdp_scan` package beside `scan.py` (same
  command, same output). Each framework or platform is a detector module in
  `dpdp_scan/detectors/`, registered in one list. `--list-detectors` shows them. A detector
  that fails on a file is reported under "Scanner errors" and the scan carries on.
- **Next.js:** App Router route handlers, Pages API routes, Server Actions, and the middleware
  or `proxy` file with its matcher.
- **Scheduled work:** systemd timers, crontab files, worker loops, storage lifecycle rules
  (noting that expiry counts from upload) and HTTP-triggered job routes.
- **Missing logging is a lead:** no CloudTrail, no log group, a Caddyfile without `log`,
  compose services without `logging:`.
- **Fewer false positives:**
  - `subprocess` `capture_output`;
  - subscription flags that are not about marketing;
  - constant `dangerouslySetInnerHTML`;
  - a Content-Security-Policy on one response mistaken for the app's (now marked);
  - TLS off for a database on the same host;
  - redaction code that imports its patterns.
- **Untracked files:** files git does not track are grouped, and their leads tagged
  `[not in git]`.
- **Real or synthetic data:**
  - reserved domains (`example.*`, `*.test`) and placeholder phone numbers are not counted;
  - data files that pair names with consumer-domain addresses are marked "looks real".
- **Deletion coverage:**
  - follows `ON DELETE CASCADE`;
  - leaves out tables with no personal columns;
  - notes the tables an agent framework creates at run time.
- **New services and leads:**
  - AI governance services (Traccia, typesafe.ai) and fonts loaded by CSS `@import`;
  - audit middleware that reads request bodies;
  - `agent.yaml` with housekeeping off or missing.

### Skill

- `references/stacks/`: notes for Next.js, Python web frameworks, infrastructure code and
  agent runtimes. Each covers where auth lives, where data hides, and what the scanner misses.
  The Check step reads them first.
- **Checklist:**
  - C2: two patterns that recur, tokens of two kinds signed with one key, and shared default
    passwords;
  - M4: check the installed SDK against the lockfile first;
  - severity rules for missing rights channels, breach runbooks, and notice under s. 7(a);
  - B1: email intake's first reply as the notice channel;
  - B11 (new): transactional messages carry no marketing;
  - K3: referred applicants;
  - E2: lifecycle expiry timing;
  - E4: withdrawing an application;
  - M2: when small groups matter, and re-identification through timestamps;
  - M3: three leaks from AI stores.
- **law.md:**
  - the SPDI Rules' r. 3 list of sensitive data and the r. 5(3) collection items;
  - Aadhaar Act s. 29, its regulations, and Puttaswamy.
- `CONTRIBUTING.md`: how to add a framework, platform or service.

## 1.1.0, 2026-12-18

Applicability first, measured behaviour, templates, and a one-command install for any agent.

### dpdp-review skill

- `references/applicability.md`: a gate before the checks. Eight tests per processing activity
  (personal data, digital, territory, s. 3(c) exclusions, role, exemptions with every
  condition, in force, the check's own trigger), five verdicts, roll-up rules and reassessment
  triggers. Covers s. 17(1)-(5) with what each exemption keeps (security under s. 8(5)), the
  State and Article 12 question, research under r. 16, and the Fourth Schedule's classes and
  purposes for children's data with their limits. "Internal only" and "we're a startup" are
  claims to check, not evidence. When the Act does not apply, the review reports security and
  good practice only and builds no compliance machinery.
- `references/law.md`: "What the Act and Rules do not say": no portability right, no separate
  sensitive tier under DPDP, no "legitimate interests" ground, no consent or notice for s. 7
  uses, no general cookie rule or localisation, no harm threshold for breach notices, no
  individual compensation under DPDP, no exemption for internal tools or unnotified startups.
- SKILL.md: answers questions about the law with citations and in-force status, correcting
  false premises; "does DPDP apply?" as its own request; drafts from templates.
- `assets/`: privacy notice, consent record schema with enforcement rules and tests, the five
  breach messages (CERT-In, person, Board intimation, Board 72-hour report, processor to
  customer), rights page and replies.

### Evals

- `evals/`: seven behavioural cases for `claude plugin eval` with and without the skill:
  internal tool claimed exempt, local-only tool, false portability premise, law in force today,
  never printing values, breach notice draft, school app with targeted ads. Synthetic fixtures.
  Results in `evals/RESULTS.md`.

### README

- A new opening: what it covers (code, systems, role, law, checks, tasks), a sample finding and
  a "does not apply" verdict, how it differs, who it is for, and the eval scores.

### Install

- `npx skills add AlgenAI/agent-skills --skill dpdp-review` installs the skill for Claude Code,
  Codex, Cursor, Gemini CLI and other agents (tested with skills 1.11.0).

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

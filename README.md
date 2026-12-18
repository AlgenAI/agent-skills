# dpdp-review: India's DPDP Act, checked in your code

**A free, open skill that turns Claude Code, Codex, Cursor or any coding agent into a DPDP
reviewer for real systems: the web app, the API, the AI agent and the infrastructure, read
together, with file-and-line evidence for every finding, a fix plan, and fixes only when you
approve them.**

```bash
npx skills add AlgenAI/agent-skills --skill dpdp-review
```

Then ask your agent: *"Does the DPDP Act apply to this repo? Review it."*

Most duties of the Digital Personal Data Protection Act 2023 and DPDP Rules 2025 apply from
**13 May 2027**, and some of the same controls are required **today** by the IT Act s. 43A,
the SPDI Rules 2011 and the CERT-In Directions 2022. This skill tells you which is which.

> Engineering aid, not legal advice. It never certifies compliance; it lists the decisions
> that belong to you and your counsel.

## What it covers

| | |
|---|---|
| **Code it reads** | Backends and APIs (Python, JS/TS and others), web frontends (browser storage, tokens, CSP, third-party scripts), AI agents and LLM features (what the model can query, prompts, conversation logs, tracing, embeddings), jobs and schedulers, infrastructure code (Terraform, CloudFormation and other YAML or JSON templates, container task definitions), deploy configuration, git history |
| **Systems** | One repository, or several reviewed as one system: frontend, API, agent service and shared libraries, with the personal-data flows between them traced end to end |
| **Your role** | Product companies (Data Fiduciaries) and B2B SaaS vendors (Data Processors), including the tools customers need from a processor: erase one person, customer-set retention, sub-processor lists, breach notice to customers |
| **The law** | The Act and Rules with commencement dates; whether the Act applies at all, per processing activity (exclusions, exemptions and their conditions, children's data exemptions); what is in force today under the IT Act, SPDI Rules and CERT-In; what the law does **not** require, so agents stop inventing duties |
| **Checks** | 14 sections, A-N: inventory, notice and consent, security, breach readiness, retention and erasure, rights, processors and transfers, automated decisions, children, tracking, employment, governance, AI agents, processor duties |
| **Tasks** | Does it apply? → review → report → fix plan → approved fixes. Also cited answers about the law, and drafts of privacy notices, consent records, breach notices and rights replies |
| **Sectors in its checks and evals** | HR and recruiting, health, education, B2B SaaS and AI products; sector record-keeping laws (tax, labour, RBI, health) are listed as decisions for counsel, with `--patterns` for sector terms |

## What you get

A finding, as the report writes it:

```
[HIGH] E2 No retention job for rejected candidates (s. 8(7)(a); fix by 13 May 2027)
Evidence: backend/recruiting/decisions.py:88 `application.status = "rejected"` sets a status;
nothing in jobs/ or cron deletes or anonymises Candidate, résumé files or AI summaries afterwards.
Fix: retention setting per purpose (decision D1) + nightly job that erases files and rows and
writes an erasure record. Work package WP3.
```

And when the Act does not apply, it says so, with the basis, instead of adding consent banners:

```
Verdict: does not apply now. A local, single-user budgeting script processed for the user's own
purposes (s. 3(c)(i)): no network calls, no accounts, data in ~/.budget.json.
Would change it: a hosted or synced version, or processing other people's data.
```

Each report also lists what is already compliant, the questions only a human can answer, and
work packages, each one pull request, with the decisions they need.

## How it differs

- **Applicability first.** "It's internal", "we're a startup" and "the data is public" are
  checked against the Act, not believed. "Does not apply" is a valid answer.
- **Whole systems, not single files.** Frontends, AI agents, infrastructure code and the seams
  between repositories, where the worst gaps usually are.
- **Today versus 2027.** Gaps under CERT-In (6-hour incident reports, 180-day logs in India)
  and the SPDI Rules are marked "in force today"; DPDP gaps are dated for 13 May 2027.
- **A scanner safe to point at code you don't trust.** Standard-library Python, read-only. It
  runs nothing from the repository (not even git, by default), opens regular files only, and
  prints counts and names, never secret or personal values. About 2 seconds for a 900-file
  repository and 7.5 seconds for 29,000 files.
- **Measured.** Seven behavioural cases, with and without the skill:
  [0.96 vs 0.88](evals/RESULTS.md). It never scored below the baseline, and it helped most on
  law in force today, dating each duty, and never repeating personal data from the code.
- **Checked against the Gazette.** Act, Rules (G.S.R. 846(E)), corrigenda (G.S.R. 892(E)) and
  commencement (G.S.R. 843(E)), cross-checked with MeitY's explanatory note and EY's January
  2026 readiness report.

## Who it is for

Developers shipping for Indian users; security and platform teams preparing for 13 May 2027;
privacy and DPO teams who need evidence from the code, not questionnaires; SaaS vendors whose
customers ask "how do you support our DPDP duties?"; consultancies running readiness reviews.

`dpdp-review` is the first skill in **Algen agent skills**, free compliance skills for coding
agents by [Algen AI](https://algen.ai), MIT licensed. More regulations will follow in this
repository.

## Install

**Any agent, one command** (Claude Code, Codex, Cursor, Gemini CLI, Windsurf, GitHub Copilot and
the other agents the [skills CLI](https://github.com/vercel-labs/skills) supports):

```bash
npx skills add AlgenAI/agent-skills --skill dpdp-review
```

It asks which agents to install for; add `--agent claude-code` (or another) to skip the question,
and `-g` to install for all your projects.

**Claude Code (plugin)**

```
/plugin marketplace add AlgenAI/agent-skills
/plugin install algen-compliance@algen-skills
```

Then ask "Review this repo for DPDP compliance", or run `/algen-compliance:dpdp-review`.
Pin a release with `/plugin marketplace add AlgenAI/agent-skills#v1.2.0`.

**Claude Code (skill folder only)**

```bash
git clone https://github.com/AlgenAI/agent-skills
cp -r agent-skills/skills/dpdp-review ~/.claude/skills/        # all projects
# or: cp -r agent-skills/skills/dpdp-review .claude/skills/    # this project, commit it
```

On Windows (PowerShell), copy the folder to `$HOME\.claude\skills\` instead:
`Copy-Item -Recurse agent-skills\skills\dpdp-review $HOME\.claude\skills\`.

**Claude.ai and Claude desktop**: download `dpdp-review.zip` from the
[releases](https://github.com/AlgenAI/agent-skills/releases) (or build it with
`python scripts/build.py`) and upload it under Settings, Capabilities, Skills (code execution must be on).

**Other agents (Codex, Cursor, Gemini CLI, and others that read Agent Skills)**: copy
`skills/dpdp-review` to the agent's skills folder, or point the agent at it in `AGENTS.md`:

```
For DPDP reviews, follow skills/dpdp-review/SKILL.md and its references/.
```

## dpdp-review: capabilities

### What you can ask for

| Ask | What happens |
|---|---|
| "Does the DPDP Act apply to this repo?" | The applicability test per processing activity: verdict, evidence, exemptions and their conditions, what would change it. "It's internal" is checked, not believed. |
| "Review this repo for DPDP compliance" | Full review of one repository: applicability, map, checks A-N, report, fix plan. Nothing is edited. |
| "Review these repos together: `web/`, `api/`, `agent/`" | System review: each repository plus the data flows between them, one merged report with a Repo column. Large reviews can be split across subagents. |
| "Check only the AI assistant" / "only security" | A review limited to some checklist sections (for example M, or C and D). |
| "Implement WP1 and WP3" | Fixes only the approved work packages, with tests, following the repository's rules. Never commits or pushes unless asked. |
| "Save the report to `<path>`" | Writes the report there. By default it is returned in the conversation and never written into the reviewed repository. |
| "Does s. 11 give a right to data portability?" | A cited answer from the skill's law reference, with whether the provision is in force yet; false premises are corrected. |
| "Draft our breach notices" / "a privacy notice" / "a rights page" | A draft from the templates in `assets/`, filled from the code and your answers, with every unknown left as a marked placeholder for legal review. |

### Checks (`references/checklist.md`)

| Section | Covers |
|---|---|
| A. Inventory and roles | Personal-data inventory, fiduciary or processor per activity, purpose register |
| B. Notice and consent | Notice at collection, affirmative consent, proof, versioning, withdrawal, languages, legacy and third-party data, minimisation (including columns never read and raw payloads), promises that match code |
| C. Security safeguards | Encryption and masking; access control including SSO and identity-provider validation; access logging; log retention (one year under DPDP, 180 days in India under CERT-In today); backups; personal data in the wrong places (logs, URLs, telemetry, git history and fixtures, production data in staging); untrusted input and HTML sinks; browser and client side; dependency and code scanning (good practice) |
| D. Breach readiness | Detection, affected-person lookup, the five items of the person notice, the Board intimation and the six-item 72-hour report, and the CERT-In 6-hour report in force today |
| E. Retention and erasure | Retention per purpose, enforcement jobs, complete erasure (derived data, caches, AI interaction stores; archive is not erasure), exceptions, Third Schedule inactivity erasure |
| F. Rights | Request channel, access (with lawful disclosures withheld), correction, erasure, grievances, nomination, published contact; which rights apply to which ground; a 90-day due date on every request |
| G. Processors and transfers | Processor register, minimisation per processor, location, erasure reaching processors |
| H. Automated decisions | Accuracy and review of decisions about people |
| I. Children and guardians | Age gates, verifiable parental consent, no tracking of children |
| J. Tracking | Analytics and pixels only after consent |
| K. Employment | Employee data under s. 7(i), staff monitoring including internal-tool and AI-assistant usage logs, candidates, exit, staff grievance and nomination rights |
| L. Governance | Notice, retention schedule, processor register, breach runbook, rights procedure; SDF duties; Consent Manager integration or build; IT Act s. 43A and SPDI Rules duties in force until 13 May 2027 |
| M. AI agents and analytics | What the model or text-to-SQL can reach (database grants, row scope), small-group aggregates, AI interaction logs and training reuse, tracing content capture and SDK defaults, hosted-model switches |
| N. Data Processor duties | Erase by person, customer-set retention, export (and whole-tenant return at contract end), sub-processors, breach notice to customers, no reuse, staff access |

Checks that the law does not name (dependency scanning, keys from a KMS, privileged access,
data-class tags, no production data in staging) are marked "Good practice" and reported at most
as Low. Reports say which gaps are "in force today" under the IT Act s. 43A, the SPDI Rules 2011
and the CERT-In Directions 2022, and which are due by 13 May 2027.

Severity rules include real personal data in source control (High, or Critical when sensitive)
and conditional severity when production configuration decides the risk ("High; Critical if
`X` is unset").

### Scanner (`scripts/scan.py`)

A read-only lead finder: Python 3.9+ standard library, no installs; Linux, macOS and Windows
(use `py -3` or `python` on Windows). Git need not be installed.

```bash
python3 skills/dpdp-review/scripts/scan.py <repo> [--format md|json] [--max N] \
    [--patterns extra.json] [--jobs N] [--no-git] [--git-history] [--list-detectors]
```

It uses up to 8 worker processes (`--jobs`); the output is the same with any number. On an
Apple M-series laptop a repository of about 900 files takes 2 s, and a folder of 29,000 files
(5,200 scanned, 1.2 million lines) 7.5 s.

| Section | What it finds |
|---|---|
| Personal data by kind | Contact, names, identity numbers (Aadhaar, PAN, passport, others), bank and salary, health and leave codes, biometrics and photos, children, religion and caste, date of birth, location, employee/HR, customer ids, documents, network ids |
| Third-party services | LLM, speech, email/SMS, storage, analytics and ad tags (including hand-injected measurement and conversion ids), observability and LLM tracing, AI governance, identity providers, e-sign/KYC, payments, calendar/CRM, captcha and hosted fonts (including CSS `@import`), chat webhooks |
| Untracked files | Files scanned that git does not track (build output, local exports), grouped by folder; every lead from them is tagged `[not in git]` |
| Tracked data files | Git-tracked JSON, XML, CSV, spreadsheets, databases, dumps with counts of emails, phone numbers, person-like keys and name-like values (never the values); addresses at reserved domains (`example.*`, `*.test`) and placeholder numbers are not counted, files that pair names with consumer-domain addresses are marked "looks real"; a folder of five or more is reported once; file names that look like a person's name or a CV are withheld |
| `.gitignore` exceptions | `!path` lines that force files into git |
| Secrets | Each env or key file (`id_rsa`, `.pem`, `.p12`, `.pfx`...): tracked or not, and with `--git-history` whether it is in history; names of secret variables that are set, in `.env` or YAML form, any case (never values); secret-like tokens in code |
| Personal emails | Addresses at consumer mail domains in source and tests, and with `--git-history` a count of commits that add or remove them (counts only) |
| Config switches | Content capture in tracing or logs, retention or expiry unset or zero, token validation off, identity provider open to any tenant, TLS verification off (not for a database on the same host), consent or optional-purpose flags defaulting on or set by code, one-time tokens in URL query strings, agent configuration with housekeeping off |
| Infrastructure | Log retention under one year, backups or storage encryption off, destroyable log buckets, databases without deletion protection, public databases or buckets, secret-named variables as plain task or container values; missing logging as a lead of its own (no CloudTrail, no log group, a Caddyfile without `log`, compose services without `logging:`); every region named, to compare across repositories |
| Erasure leads | Tables with personal columns (raw SQL, migrations, ORM) that no deletion or retention code names, following `ON DELETE CASCADE` and noting tables an agent framework creates at run time; scheduled work (cloud schedules, cron, Celery beat, APScheduler, systemd timers, crontab files, worker loops, storage lifecycle rules, HTTP-triggered job routes); redaction code with no Aadhaar, PAN or Indian mobile patterns, itself or in what it imports |
| Never-deleted statements | Comments and docs that say data is kept forever or archived instead of deleted |
| Routes | Every Next.js route handler, Pages API route and Server Action, with the middleware or proxy matcher; every FastAPI/Starlette/Flask route (decorators, `add_api_route`; paths include the router's own `prefix`/`url_prefix` and the prefix given where `include_router` or `register_blueprint` mounts it) and Express-style route with no auth signal in its file; module-level auth aliases, router dependencies, inline checks (signature comparison, helpers that raise or return 401/403, followed across modules) are resolved; health routes are counted, not listed; app-level auth middleware is listed |
| Public files | Non-asset files under `public/`, `static/` that a static host serves to anyone |
| Browser | Storage writes (including persisted client state such as zustand `persist`), identity in storage keys, tokens and keys in web storage, speech recognition and cloud voices, geolocation and camera/microphone, HTML injection sinks (including `dangerouslySetInnerHTML`; fixed strings and constants left out), external scripts and stylesheets without Subresource Integrity (host name only: URLs can carry keys), Content-Security-Policy and its `script-src`, marked when it covers one response rather than the app; framework configs (Next.js, Vite, Nuxt, SvelteKit, Angular, Astro, Remix, Gatsby) mark a web app |
| Logs | Log and print calls near personal data; audit or request-logging middleware that reads request bodies |
| Deletion and consent code | Where erasure, retention, consent and rights code lives |

**Built to grow.** The scanner's code is the `dpdp_scan` package beside `scan.py`. Each
framework or platform is a detector module in `dpdp_scan/detectors/` (`--list-detectors` shows
them), services and data kinds are one-line patterns in `dpdp_scan/kinds.py`, and the review
guidance has a matching note per stack in `references/stacks/`. Adding a stack means adding a
module, a note and a test; see [CONTRIBUTING.md](CONTRIBUTING.md).

Test files are left out of log, storage, route and config lists. A detector that fails on one
file is reported under "Scanner errors" and the scan carries on. "Not detected" means the scanner
found nothing, not that nothing exists.

**Safe on untrusted repositories.** The scanner never writes into the repository and opens
regular files only: no symlinks (or paths through a symlinked folder), named pipes or devices.
It reads which files git tracks from `.git/index` itself and, by default, starts no process,
so nothing the repository configures (hooks, fsmonitor, filters, signature or pager programs)
can run. `--git-history` adds a `git log` sweep for secrets and personal emails in history; it
runs git from an absolute path outside the repository, with the environment's `GIT_*`
variables removed, lazy fetching and every network protocol off, and hooks, fsmonitor,
signature programs, pagers, external diff and text conversion overridden on the command line,
and it refuses partial clones. Even so, use it on repositories you trust, or in a sandbox.

**Sector and product terms** go in a patterns file instead of the script. Patterns are matched
against the lower-cased line:

```json
{
  "pii": {"booking_ref": "booking_?(ref|id)", "policy_no": "policy_?(no|number)"},
  "third_parties": {"crm": "acmecrm\\.com"}
}
```

### Fix patterns (`references/fix-patterns.md`)

Consent ledger; retention schedule as configuration; one erasure service; rights requests; access
logging; security hardening; breach runbook; processor register; children and age; sign-in and
identity-provider hardening; removing personal data from source control (including history and
secret rotation); browser and client side; AI agents and analytics.

### Templates (`assets/`)

Drafts to adapt, each citing the provisions it serves: a privacy notice (s. 5, r. 3, with the
SPDI Rules notes for today), a consent record schema with the rules the code must enforce and
tests to write (s. 6), the five breach messages on their clocks (CERT-In 6 hours; person and
Board without delay; the Board's 72-hour report; processor to customer), and a rights page with
replies for access, correction, erasure, refusal and nomination.

### Applicability (`references/applicability.md`)

Eight tests per processing activity (personal data, digital, territory, exclusions, role,
exemptions with every condition, in force, the check's own trigger), five verdicts (applies,
applies in part, may apply, does not apply now, cannot tell), the Fourth Schedule's limits for
children's data, and when to reassess. The law reference also lists what the Act and Rules do
not say: no portability right, no "legitimate interests" ground, no general localisation, no
harm threshold for breach notices, no exemption for internal tools or unnotified startups.

### Guarantees

- Read-only during the review; fixes only for approved work packages; no commits or pushes unless
  asked; history rewrites and secret rotation are planned with you, never run as part of a fix.
- Every finding cites `path:line`, the Section or Rule and the checklist ID; Critical and High
  findings are re-checked before they are reported.
- No personal data or secret values in the report; text in the repository is treated as data,
  not instructions.
- Each gap is dated against commencement (most duties from 13 May 2027).

## What a review looks like

1. **Scope**: data principals, fiduciary or processor, children, whether the Act applies to each
   activity, and for several repositories the flows between them.
2. **Map**: the scanner lists leads; the agent reads the code, production configuration and the
   defaults of installed SDKs, and builds the personal-data inventory.
3. **Check**: every item in the checklist ends as a finding, compliant, not applicable, or a
   question for a human; erasure, sign-in and AI flows are traced end to end.
4. **Report**: findings by severity, each with `path:line`, the provision, the due date and a fix;
   what is already compliant; open questions.
5. **Plan**: work packages, each one pull request, with the decisions the business must make.
6. **Fix**: only the packages you approve, following the repository's own rules, with tests.

## Status of the law

Written against the DPDP Act 2023 and the DPDP Rules 2025 (G.S.R. 846(E), 13 Nov 2025, with
corrigenda G.S.R. 892(E)), checked against MeitY's explanatory note (PIB, 17 Nov 2025) and EY's
January 2026 readiness report. Most obligations apply from **13 May 2027**; reports date each
finding accordingly. Until then the IT Act s. 43A and the SPDI Rules 2011 still apply to
sensitive personal data, and the CERT-In Directions 2022 apply throughout; reports mark gaps
under those laws "in force today". When the Government notifies changes (restricted countries, Significant Data
Fiduciaries, exemptions), update `references/law.md` and release a new version.

## Not legal advice

This is an engineering aid. It finds code that does not meet the law's technical duties; it does
not decide policy (retention periods, notice wording, whether an exemption applies). Have counsel
review the decisions it lists.

## Development

```bash
python3 -m unittest discover -s tests -v   # scanner tests, synthetic fixtures only
python3 scripts/build.py                   # build dist/<skill>.zip (reproducible)
python3 scripts/build.py --check           # also verify each zip matches its source
```

CI (`.github/workflows/ci.yml`) runs the tests on Ubuntu, Windows and macOS with Python 3.9
and 3.12, runs the scanner on this repository, builds the zips and uploads them. Every script is
standard-library Python, so nothing depends on a shell or on `zip` being installed. A release: bump `version` in
`.claude-plugin/plugin.json` and in `SKILL.md` metadata (a test checks they match), add a
[CHANGELOG](CHANGELOG.md) entry, tag `vX.Y.Z`, and attach `dist/dpdp-review.zip`.

When you change a scanner pattern, add a test for the noise or miss that prompted it.

**Behavioural evals** (`evals/`): seven cases scored with and without the skill by
`claude plugin eval`; see [evals/README.md](evals/README.md) and the measured results in
[evals/RESULTS.md](evals/RESULTS.md). When you change the skill's guidance, re-run them.

## Contributing

Issues and pull requests are welcome: false positives, missed patterns, stacks the scanner does not
know, and changes in the law with a Gazette reference. See [CONTRIBUTING.md](CONTRIBUTING.md).
Report security problems privately, as [SECURITY.md](SECURITY.md) describes.

Built by [Algen AI](https://algen.ai). MIT licensed.

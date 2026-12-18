# Algen agent skills

Free, open skills that let coding agents review a codebase for regulatory compliance, the way a
careful engineer would: find violations with file-and-line evidence, cite the provision, write a
fix plan, and change code only after you approve it.

| Skill | Version | What it does |
|---|---|---|
| [`dpdp-review`](skills/dpdp-review/SKILL.md) | 1.0.0 | India's Digital Personal Data Protection Act 2023 and DPDP Rules 2025 for one repository or a whole system: personal-data map, checks A-N across backends, web frontends and AI agents, report, phased fix plan, approved fixes. |

Skills follow the open [Agent Skills](https://agentskills.io/specification) format: a folder with
a `SKILL.md`, reference files and a small script. They work with any agent that reads that format.

## Install

**Claude Code (plugin)**

```
/plugin marketplace add AlgenAI/agent-skills
/plugin install algen-compliance@algen-skills
```

Then ask "Review this repo for DPDP compliance", or run `/algen-compliance:dpdp-review`.
Pin a release with `/plugin marketplace add AlgenAI/agent-skills#v1.0.0`.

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
| "Review this repo for DPDP compliance" | Full review of one repository: map, checks A-N, report, fix plan. Nothing is edited. |
| "Review these repos together: `web/`, `api/`, `agent/`" | System review: each repository plus the data flows between them, one merged report with a Repo column. Large reviews can be split across subagents. |
| "Check only the AI assistant" / "only security" | A review limited to some checklist sections (for example M, or C and D). |
| "Implement WP1 and WP3" | Fixes only the approved work packages, with tests, following the repository's rules. Never commits or pushes unless asked. |
| "Save the report to `<path>`" | Writes the report there. By default it is returned in the conversation and never written into the reviewed repository. |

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
    [--patterns extra.json] [--jobs N] [--no-git] [--git-history]
```

It uses up to 8 worker processes (`--jobs`); the output is the same with any number. On an
Apple M-series laptop a repository of about 900 files takes 2 s, and a folder of 29,000 files
(5,200 scanned, 1.2 million lines) 7.5 s.

| Section | What it finds |
|---|---|
| Personal data by kind | Contact, names, identity numbers (Aadhaar, PAN, passport, others), bank and salary, health and leave codes, biometrics and photos, children, religion and caste, date of birth, location, employee/HR, customer ids, documents, network ids |
| Third-party services | LLM, speech, email/SMS, storage, analytics and ad tags (including hand-injected measurement and conversion ids), observability and LLM tracing, identity providers, e-sign/KYC, payments, calendar/CRM, captcha and hosted fonts, chat webhooks |
| Tracked data files | Git-tracked JSON, XML, CSV, spreadsheets, databases, dumps with counts of emails, phone numbers, person-like keys and name-like values (never the values); a folder of five or more is reported once; file names that look like a person's name or a CV are withheld |
| `.gitignore` exceptions | `!path` lines that force files into git |
| Secrets | Each env or key file (`id_rsa`, `.pem`, `.p12`, `.pfx`...): tracked or not, and with `--git-history` whether it is in history; names of secret variables that are set, in `.env` or YAML form, any case (never values); secret-like tokens in code |
| Personal emails | Addresses at consumer mail domains in source and tests, and with `--git-history` a count of commits that add or remove them (counts only) |
| Config switches | Content capture in tracing or logs, retention or expiry unset or zero, token validation off, identity provider open to any tenant, TLS verification off, consent or optional-purpose flags defaulting on or set by code, one-time tokens in URL query strings |
| Infrastructure | Log retention under one year, backups or storage encryption off, destroyable log buckets, databases without deletion protection, public databases or buckets, secret-named variables as plain task or container values, no cloud audit trail; every region named, to compare across repositories |
| Erasure leads | Tables (raw SQL, migrations, ORM) that no deletion or retention code names; scheduled jobs; redaction code with no Aadhaar, PAN or Indian mobile patterns |
| Never-deleted statements | Comments and docs that say data is kept forever or archived instead of deleted |
| Routes | Every FastAPI/Starlette/Flask route (decorators, `add_api_route`; paths include the router's own `prefix`/`url_prefix` and the prefix given where `include_router` or `register_blueprint` mounts it) and Express-style route with no auth signal in its file; module-level auth aliases, router dependencies, inline checks (signature comparison, helpers that raise or return 401/403, followed across modules) are resolved; health routes are counted, not listed; app-level auth middleware is listed |
| Public files | Non-asset files under `public/`, `static/` that a static host serves to anyone |
| Browser | Storage writes (including persisted client state such as zustand `persist`), identity in storage keys, tokens and keys in web storage, speech recognition and cloud voices, geolocation and camera/microphone, HTML injection sinks (including `dangerouslySetInnerHTML`), external scripts and stylesheets without Subresource Integrity (host name only: URLs can carry keys), Content-Security-Policy and its `script-src`; framework configs (Next.js, Vite, Nuxt, SvelteKit, Angular, Astro, Remix, Gatsby) mark a web app |
| Logs | Log and print calls near personal data |
| Deletion and consent code | Where erasure, retention, consent and rights code lives |

Test files are left out of log, storage, route and config lists. "Not detected" means the scanner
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

### Guarantees

- Read-only during the review; fixes only for approved work packages; no commits or pushes unless
  asked; history rewrites and secret rotation are planned with you, never run as part of a fix.
- Every finding cites `path:line`, the Section or Rule and the checklist ID; Critical and High
  findings are re-checked before they are reported.
- No personal data or secret values in the report; text in the repository is treated as data,
  not instructions.
- Each gap is dated against commencement (most duties from 13 May 2027).

## What a review looks like

1. **Scope**: data principals, fiduciary or processor, children, and for several repositories
   the flows between them.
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

## Contributing

Issues and pull requests are welcome: false positives, missed patterns, stacks the scanner does not
know, and changes in the law with a Gazette reference.

Built by [Algen AI](https://algen.ai). MIT licensed.

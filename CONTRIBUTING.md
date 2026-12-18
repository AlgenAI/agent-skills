# Contributing

Thank you for helping. Issues and pull requests are welcome, especially:

- **Changes in the law**, with the official source:
  - DPDP: a Gazette notification (Significant Data Fiduciary designation, restricted countries
    under s. 16, exemptions under s. 17, amended Rules, Board guidance): the G.S.R. number, date
    and link.
  - GDPR: an amendment or implementing act in the Official Journal (the Digital Omnibus if
    adopted, new standard contractual clauses, an adequacy decision or its annulment), a CJEU
    judgment, or final EDPB guidance: the OJ, case or document number, date and link.
- **False positives and misses** from the scanner or the review: the stack, a minimal
  synthetic example, what was reported and what should have been.
- **New stacks** the scanner does not understand (frameworks, ORMs, infrastructure tools).
- **Evals**: cases where the skill gives a wrong or weak answer.

## Ground rules

- **No real personal data or secrets**, anywhere: issues, fixtures, tests, examples. Make up
  names, emails, phone numbers and keys, and make fake keys look fake (GitHub blocks pushes
  that contain realistic provider keys).
- **No findings about other people's projects** in public issues. If the skill finds a
  problem in an open-source project, report it to that project privately.
- **Legal text is cited, not remembered.** Every statement about the law names the section or
  rule. Paraphrase; when wording matters, quote the official text. Do not import duties from one
  law into another skill (no GDPR rules in dpdp-review, no DPDP rules in gdpr-review). A proposal
  is not law: say so until it is adopted and in force.
- Keep it an engineering aid: the skill lists decisions for counsel; it never decides policy
  (retention periods, notice wording) or certifies compliance.

## Adding a framework, platform or service

The scanner is shared by every review skill. Edit only the canonical copy in
`shared/privacy_scan/`, then run `python3 scripts/sync_shared.py` to copy it into each skill (a
test fails when a copy differs). Paths below are inside `shared/`; guidance files are per skill.

| To support | Add | Where |
|---|---|---|
| A new service or kind of personal data | one pattern | `privacy_scan/kinds.py` |
| A framework's routes, a scheduler, an infrastructure tool, an agent runtime | a detector module | `privacy_scan/detectors/` (its `__init__.py` has the steps) |
| How to review that stack | a stack note in each skill | `skills/<skill>/references/stacks/` (its README has the shape) |
| A new duty or check | a checklist item with an ID | `skills/<skill>/references/checklist.md` |
| A new law | a profile, then a skill | `privacy_scan/profile.py`, then a skill folder whose checklist defines every ID the scanner cites |

Each addition comes with a test: a small synthetic fixture with one lead the scanner must find
and one look-alike it must not report. `python3 skills/gdpr-review/scripts/scan.py
--list-detectors` shows what is registered.

## Naming a skill

Identifiers are permanent: install commands, plugin commands, installed folders, released zips
and directory listings all use them, and the Agent Skills spec has no alias. So for every skill:
- lower-case words joined by hyphens, at most 64 characters (the preflight checks this);
- say what the skill does to what, so a reader can guess it from the name alone
  (`gdpr-review`, not `privacy-helper`); no "Algen" in the name, since the author field and
  the repository already say it;
- never rename it once released. Improve the description, tags, heading and docs instead.

The human-readable name goes in SKILL.md's heading, the skill's docs page and the README.

Each family of skills keeps one pattern. The first skill of a new family sets it here.

**Compliance reviews** check code against a law or standard: `<law-or-standard>-review`.

| Identifier | Human-readable name |
|---|---|
| `dpdp-review` | DPDP Compliance Review |
| `gdpr-review` | GDPR Compliance Review |
| `hipaa-review` | HIPAA Compliance Review (future) |
| `soc2-review` | SOC 2 Readiness Review (future) |
| `iso27001-review` | ISO 27001 Readiness Review (future) |
| `eu-ai-act-review` | EU AI Act Compliance Review (future) |

Use "Compliance Review" when the skill checks code against a law's duties, and "Readiness
Review" when the result is evidence toward a certification only an accredited auditor grants.
Never "audit" or "auditor": these skills do not certify anything.

**Other families** (for example evaluating models, building data pipelines, operating agents)
choose their pattern when their first skill is added, in the same form: the object, then the
action, such as `<subject>-eval` or `<system>-migrate`. Add a row here when they do.

The Claude Code plugin `algen-compliance` (`.claude-plugin/`) currently ships every folder in
`skills/`. Before the first skill of another family is merged, give that family its own plugin
in `.claude-plugin/marketplace.json` and limit `algen-compliance` to the compliance reviews, so
installing one does not bring in the other. Keep the `algen-compliance` name: users install it
by that name.

## Making a change

```bash
python3 -m unittest discover -s tests -v   # scanner, profile and repository tests
python3 scripts/preflight.py               # what skill directories flag; must pass
python3 scripts/sync_shared.py --check     # each skill's scanner copy matches shared/
python3 scripts/build.py --check           # each skill zip matches its source
claude plugin validate .                   # plugin and marketplace manifests
```

CI is disabled for now to save Actions minutes, so run these before you push.

- A scanner change comes with a test for the noise or miss that prompted it. The scanner stays
  standard-library Python 3.9+, read-only, and must not start a process unless `--git-history`
  is given.
- A change to the skill's guidance should be checked with the behavioural evals
  (`evals/README.md`); include the scores, or say you could not run them.
- Write SKILL.md and references so text-matching scanners have nothing to flag: no key file
  names, no commands that fetch or run things, nothing that reads like instructions to an agent.
  `scripts/preflight.py` enforces this; if a script truly needs such a pattern, add it to the
  preflight's ALLOW list and explain it in SECURITY.md.
- A release bumps the skill's `metadata.version` in its SKILL.md, the repository version in
  `.claude-plugin/plugin.json`, and adds a CHANGELOG entry naming every skill's version (a test
  checks this).

By contributing you agree that your contribution is licensed under the MIT License.

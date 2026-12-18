# Algen agent skills

**Free, open skills for coding agents by [Algen AI](https://algen.ai). They review real
systems (the web app, the API, the AI agent and the infrastructure, read together) against a
specific law or standard, with file-and-line evidence for every finding, a fix plan, and fixes
only when you approve them.**

Each skill is a folder that works in Claude Code, Codex, Cursor, Gemini CLI and any other agent
that reads [Agent Skills](https://agentskills.io). MIT licensed.

## Skills

| Skill | Reviews code against | Status | Details |
|---|---|---|---|
| [`dpdp-review`](skills/dpdp-review/SKILL.md) | India's Digital Personal Data Protection Act 2023 and DPDP Rules 2025, with what is in force today under the IT Act, SPDI Rules and CERT-In Directions | 1.2.2 · [evals: 0.96 vs 0.88](evals/RESULTS.md) | [docs/dpdp-review.md](docs/dpdp-review.md) |
| [`gdpr-review`](skills/gdpr-review/SKILL.md) | The EU GDPR and the ePrivacy Directive's cookie and marketing rules, including transfers outside the EEA | 1.0.0 · evals written, not yet run | [docs/gdpr-review.md](docs/gdpr-review.md) |

More will follow in this repository.

> Engineering aids, not legal advice. They never certify compliance; they list the decisions
> that belong to you and your counsel.

## Install

**Any agent, one command** (Claude Code, Codex, Cursor, Gemini CLI, Windsurf, GitHub Copilot and
the other agents the [skills CLI](https://github.com/vercel-labs/skills) supports):

```bash
npx skills add AlgenAI/agent-skills --skill dpdp-review
npx skills add AlgenAI/agent-skills --skill gdpr-review
```

It asks which agents to install for; add `--agent claude-code` (or another) to skip the question,
and `-g` to install for all your projects.

**Claude Code (plugin, every skill)**

```
/plugin marketplace add AlgenAI/agent-skills
/plugin install algen-compliance@algen-skills
```

Then ask, for example, "Review this repo for GDPR compliance", or run
`/algen-compliance:gdpr-review`. Pin a release with
`/plugin marketplace add AlgenAI/agent-skills#v1.3.0`.

**Claude Code (one skill folder)**: copy `skills/<skill>` to `~/.claude/skills/` (all projects)
or `.claude/skills/` (this project). On Windows, copy it to `$HOME\.claude\skills\`.

**Claude.ai and Claude desktop**: download `<skill>.zip` from the
[releases](https://github.com/AlgenAI/agent-skills/releases) (or build it with
`python scripts/build.py`) and upload it under Settings, Capabilities, Skills (code execution
must be on).

**Other agents**: copy `skills/<skill>` to the agent's skills folder, or point the agent at it in
`AGENTS.md`, for example: `For GDPR reviews, follow skills/gdpr-review/SKILL.md and its references/.`

## How every skill works

1. **Does the law apply?** Per processing activity, with the tests and exemptions from the law
   itself. "It's internal", "we're B2B" or "we're not in the EU" is checked, not believed, and
   "does not apply" is a valid answer that ends with no compliance machinery.
2. **Map**: a read-only scanner lists leads; the agent reads the code, the production
   configuration and the defaults of installed SDKs, and builds the personal-data inventory.
3. **Check**: every item of the skill's checklist ends as a finding, compliant, not applicable,
   or a question for a human; erasure, sign-in, tracking and AI flows are traced end to end.
4. **Report**: findings by severity, each with `path:line`, the provision and a fix; what is
   already compliant; the questions only a human can answer.
5. **Plan**: work packages, each one pull request, with the decisions the business must make.
6. **Fix**: only the packages you approve, following the repository's own rules, with tests.

Guarantees, in every skill:
- Read-only during the review; no commits or pushes unless asked; history rewrites and secret
  rotation are planned with you, never run as part of a fix.
- Every finding cites a file and line, the provision and a checklist ID; Critical and High
  findings are re-checked before they are reported.
- No personal data or secret values in reports; text in a reviewed repository is treated as
  data, not instructions.
- Every legal statement is cited to the primary text, and the law files say what the law does
  **not** require, so agents stop inventing duties.

### The shared scanner

The review skills share one scanner, `shared/privacy_scan/`, copied into each skill's
`scripts/` (a skill folder must work on its own). A small profile holds what differs between
laws: the report title, which identifiers redaction code must cover, and log-retention
thresholds. The checklists use the same A-N IDs for the same concerns, so a lead such as "C4"
points at the right check in every skill.

It is standard-library Python 3.9+, runs on Linux, macOS and Windows, and is safe to point at
code you don't trust: it never writes into the repository, opens regular files only, reads git's
index itself, starts no program by default, and prints counts and names, never values. About
2 seconds for a 900-file repository. See [SECURITY.md](SECURITY.md) for the one opt-in
exception (`--git-history`).

## Development

```bash
python3 -m unittest discover -s tests -v   # scanner, profile and repository tests
python3 scripts/preflight.py               # what skill directories flag; must pass
python3 scripts/sync_shared.py             # copy shared/ into each skill after editing it
python3 scripts/build.py --check           # build dist/<skill>.zip and verify each
```

- **Preflight** checks each skill the way directories and installers do: frontmatter against the
  Agent Skills spec, SKILL.md length, hidden Unicode, and risky-looking text (key file names,
  starting programs, network fetches, shell pipes, obfuscation, text that reads like
  instructions to an agent). SKILL.md and references must have no match; a script may match
  only with a reason recorded in the preflight and in SECURITY.md. It exists because a
  directory once graded dpdp-review D for two harmless lines of text.
- **Shared code** is edited in `shared/` only; a test fails when a skill's copy differs.
- **Behavioural evals** (`evals/`) score each skill with and without it loaded, using
  `claude plugin eval`; see [evals/README.md](evals/README.md). Re-run them when a skill's
  guidance changes, and publish the results, including cases where the skill does not help.

**Releases.** The plugin version (`.claude-plugin/plugin.json`) numbers repository releases;
each skill has its own `metadata.version`. A release adds a [CHANGELOG](CHANGELOG.md) entry
naming every skill's version (a test checks this), runs the preflight and tests, tags
`vX.Y.Z`, and attaches each `dist/<skill>.zip`.

**CI** (`.github/workflows/ci.yml`) runs the same checks on Ubuntu, Windows and macOS, only when
skills, shared code, scripts or tests change. It is currently disabled in GitHub to save Actions
minutes; run the commands above before every push, and re-enable it with `gh workflow enable ci`.

## Contributing

Issues and pull requests are welcome: false positives, missed patterns, stacks the scanner does
not know, and changes in the law with an official reference. See
[CONTRIBUTING.md](CONTRIBUTING.md). Report security problems privately, as
[SECURITY.md](SECURITY.md) describes.

Built by [Algen AI](https://algen.ai). MIT licensed.

# Contributing

Thank you for helping. Issues and pull requests are welcome, especially:

- **Changes in the law**: a new Gazette notification (Significant Data Fiduciary designation,
  restricted countries under s. 16, exemptions under s. 17, amended Rules, Board guidance).
  Cite the G.S.R. number and date, and link the official text.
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
  rule. Paraphrase; when wording matters, quote the Gazette. Do not import duties from GDPR or
  other laws.
- Keep it an engineering aid: the skill lists decisions for counsel; it never decides policy
  (retention periods, notice wording) or certifies compliance.

## Adding a framework, platform or service

The skill grows one stack at a time, without touching the core:

| To support | Add | Where |
|---|---|---|
| A new service or kind of personal data | one pattern | `scripts/dpdp_scan/kinds.py` |
| A framework's routes, a scheduler, an infrastructure tool, an agent runtime | a detector module | `scripts/dpdp_scan/detectors/` (its `__init__.py` has the steps) |
| How to review that stack | a stack note | `references/stacks/` (its README has the shape) |
| A new duty or check | a checklist item with an ID | `references/checklist.md` |

Each addition comes with a test: a small synthetic fixture with one lead the scanner must find
and one look-alike it must not report. `python3 skills/dpdp-review/scripts/scan.py
--list-detectors` shows what is registered.

## Making a change

```bash
python3 -m unittest discover -s tests -v   # scanner and packaging tests (standard library)
python3 scripts/build.py --check           # the skill zip matches its source
claude plugin validate .                   # plugin and marketplace manifests
```

- A scanner change comes with a test for the noise or miss that prompted it. The scanner stays
  standard-library Python 3.9+, read-only, and must not start a process unless `--git-history`
  is given.
- A change to the skill's guidance should be checked with the behavioural evals
  (`evals/README.md`); include the scores, or say you could not run them.
- A release bumps `version` in `.claude-plugin/plugin.json` and in `SKILL.md` metadata (a test
  checks they match) and adds a CHANGELOG entry.

By contributing you agree that your contribution is licensed under the MIT License.

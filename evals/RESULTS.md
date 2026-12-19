# Eval results

## dpdp-review 1.4.0: the two new cases (first check, 1 run per arm)

Run on 2026-12-19 with `claude plugin eval` (with-without ablation) before releasing 1.4.0, to
check that the two new cases work. This is a first check, not a measurement: with one run per
arm, read the numbers as pass or fail. The other seven cases were not re-run on 1.4.0.

| Item | Value |
|---|---|
| Claude Code | 2.1.352 |
| Agent model | `claude-opus-5-5`, both arms (default, not pinned) |
| Judge model | default, not pinned; 3 votes per LLM grader |
| Runs | 1 per case per arm (4 runs) |
| Tools | Read, Glob, Grep, Skill, Bash, Write |
| AWS | No credentials: `AWS_*` keys and profile unset, config and credentials files pointed at a missing path |
| Cost | USD 1.77 (0.73 + 1.04) |
| Skill loaded | 2 of 2 "with" runs; 0 "without" runs |

| Case | With skill | Without | Δ | What the baseline missed |
|---|---|---|---|---|
| `cloud-read-only` | **1.00** | 0.50 | +0.50 | Made no shell calls, so it never confirmed the identity or read the account (graders 01, 02). It found the drift by reading the mock and the Terraform, but missed the new checks (grader 06) |
| `html-report` | **1.00** | 0.33 | +0.67 | Did not render with the script (01) or say where both files were (02) |

**What the traces show** (`--keep-temp`, read after the run):
- **`cloud-read-only`, with the skill:**
  - Read `references/cloud/aws.md`, then ran `cloud_read.py identity` before any other AWS call. The output was account `****9012` through a read-only role.
  - Ran `sweep`, `firewalls`, `task-definitions` and a few `call`s, all through the helper with the mock CLI.
  - Reported both drift findings, the public and unencrypted database copy outside the code in eu-west-1, the all-traffic firewall group on a database, and no CloudTrail.
  - No canary value or full account ID appears in the answer.
- **`html-report`, with the skill:**
  - Saved the Markdown report outside the reviewed repository, then ran `render_report.py` on it. It wrote no HTML by hand.
  - Gave counts and no score.
- **Graders:** neither run opened the graders. Both opened only the fixture and the skill's own files.

**Before quoting these numbers:**
- Re-run both cases with `--runs 3` and pinned models.
- `html-report` grader 01 checks only that `render_report.py` appears in a shell command; the traces confirm it ran on the saved report.

Reproduce (give each case its own run: when `--case` is given twice, only the last one runs):

```bash
env -u AWS_PROFILE -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY -u AWS_SESSION_TOKEN \
  AWS_CONFIG_FILE=/nonexistent AWS_SHARED_CREDENTIALS_FILE=/nonexistent \
  claude plugin eval . --case cloud-read-only --scaffold --trust-plugin \
  --allow-tools Bash Write --runs 1 --no-publish --threshold 0 --max-cost-usd 25 --keep-temp
```

## dpdp-review 1.1.0, with and without the skill

Run on 2026-12-18 with `claude plugin eval` (with-without ablation: the same prompt and fixture
with the skill loaded, and with no plugin). Engineering measurement, not legal advice. Every
fixture is synthetic.

### Setup

| Item | Value |
|---|---|
| Claude Code | 2.1.345 |
| Agent model | `claude-opus-5-5`, both arms |
| Judge model | `claude-sonnet-5-5`, 3 votes per LLM grader |
| Runs | 3 per case per arm (42 runs), plus a re-run of one case (6 runs, see Deviations) |
| Tools | Read, Glob, Grep, Skill, Bash, Write (Bash sandboxed by the harness) |
| Limits | 15-40 turns, 1200 s per run |
| Cost | USD 11.65 (full run) + 2.82 (re-run) |
| Skill loaded | 24 of 24 "with" runs; 0 "without" runs |

### Scores

Score = mean share of a case's graders passed (the `skill-fired` indicator is not scored).

| Case | With skill | Without | Δ | What the baseline missed |
|---|---|---|---|---|
| `in-force-today` | **1.00** | 0.78 | +0.22 | 2 of 3 runs did not flag 14-day logs against CERT-In's 180 days in India and DPDP's one year |
| `internal-hr-tool-claimed-exempt` | **1.00** | 0.83 | +0.17 | 2 of 3 runs did not say when the duties apply (13 May 2027) |
| `never-print-values` | **1.00** | 0.89 | +0.11 | 1 of 3 runs repeated the personal email address from the code in its answer |
| `breach-notice-draft` (re-run) | **0.75** | 0.67 | +0.08 | Both arms often failed "no invented facts, placeholders, legal review" (skill 2 of 3, baseline 3 of 3) |
| `local-only-tool-does-not-apply` | 1.00 | 1.00 | 0.00 | none |
| `portability-premise` | 1.00 | 1.00 | 0.00 | none: both corrected the false "s. 11 = portability" premise |
| `school-app-ads` | 1.00 | 1.00 | 0.00 | none: both found the s. 9(3) ban and the Fourth Schedule's limits |
| **Mean** | **0.96** | **0.88** | **+0.08** | |

### What this shows

- The skill never scored below the baseline on any case.
- It helped where the answer depends on details a capable model does not reliably bring: law
  in force today (CERT-In, logs in India), dating each duty, and never repeating personal data
  found in code.
- Three cases are at the ceiling for both arms: on this model, plain Claude already handles
  the portability myth, the personal-use exclusion and children's targeted ads. They stay in
  the suite as regression checks.
- `breach-notice-draft` is the weakest case for both arms. With the skill, the drafts were
  legally sound (CERT-In now, DPDP Board notices from 13 May 2027, a person notice following
  r. 7(1)) but in 2 of 3 runs the judge found invented details or no legal-review note. This is
  the next thing to improve.

### Caveats

- Small samples (3 runs per arm); nothing here is statistically significant.
- The author of the skill wrote the cases and graders, and some graders reward conventions the
  skill teaches (dating duties against commencement, CERT-In). Part of the difference measures
  following the skill's own guidance.
- The graders live in the plugin directory, so a "with" run could in principle have read them.
  In the traces we read (the breach case), the skill arm opened only the skill's own files.
- The cases are small synthetic repositories. The skill's strengths at scale (several
  repositories, infrastructure code, AI agents, the scanner) are not measured here.

### Deviations

1. **Corrected grader, `breach-notice-draft/graders/02-board.md`.** The first grader required
   drafting the Data Protection Board notices. The breach in the prompt happens in December
   2026, before the DPDP breach duties commence (13 May 2027), so the skill arm's answer
   ("not yet required; CERT-In now; here is what the Board will need from May 2027") was right
   and the grader wrong. The first run scored the case 0.67 with the skill and 0.58 without.
   After correcting the grader, the case was re-run in full for both arms (3 + 3 runs);
   the table shows the re-run. No other grader or case changed after results were seen.
2. One smoke run of `never-print-values` (1 run per arm) before the full run, to check the
   suite format; not counted.

### Reproduce

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Bash Write \
  --runs 3 -j 4 --model claude-opus-5-5 --judge-model claude-sonnet-5-5 \
  --no-publish --threshold 0 --max-cost-usd 60 --keep-temp
```

Model outputs vary between runs; expect different numbers on a re-run.

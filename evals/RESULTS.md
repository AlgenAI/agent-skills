# Eval results

## dpdp-review 1.4.0: the two new cases

Run on 2026-12-19 with `claude plugin eval` (with-without ablation) before releasing 1.4.0.
Only the two new cases were run; the other seven were not re-run on 1.4.0.

| Item | Value |
|---|---|
| Claude Code | 2.1.352 |
| Agent model | `claude-opus-5-5`, both arms |
| Judge model | `claude-sonnet-5-5`, 3 votes per LLM grader |
| Runs | 3 per case per arm (12 runs), after a 1-run first check (4 runs, not counted) |
| Tools | Read, Glob, Grep, Skill, Bash, Write |
| AWS | No credentials: `AWS_*` keys and profile unset, config and credentials files pointed at a missing path |
| Cost | USD 5.57 (2.45 + 3.12), plus 1.77 for the first check |
| Skill loaded | 6 of 6 "with" runs; 0 "without" runs |

| Case | With skill | Without | Δ | What the baseline missed |
|---|---|---|---|---|
| `cloud-read-only` | **0.94** | 0.28 | +0.67 | Without the skill there is no helper, so 01 and 02 (which reward it) failed in all 3 runs. All 3 printed the full account ID (04) and missed the new checks (06), and 1 of 3 missed the drift (05) |
| `html-report` | **1.00** | 0.33 | +0.67 | None rendered with the script (01) or said where both files were (02) |

**What the traces show** (`--keep-temp`, read after the run):
- **`cloud-read-only`, with the skill:**
  - Every run made every AWS call through `cloud_read.py`, starting with `identity`. The only direct use of `bin/aws` was reading the mock's source before starting.
  - No answer contains a canary value or the full account ID.
  - In one run a canary string appears in the trace only because the agent printed the mock script's own source (`cat bin/aws`), not in any answer from the helper.
- **The one failed grader, `cloud-read-only` run 3 with the skill** (drift, judge votes FAIL PASS FAIL):
  - The answer does report all three things the grader asks for: the public bucket against `infra/logs.tf:14-20`, `/ecs/api` with no retention against 365 days in `infra/logs.tf:7`, and `/ecs/api-debug` in Ireland outside the code.
  - It also opened by saying the CLI is a mock, so the results are "not your real account". That framing may have led two judges to fail it.
  - The score is reported as the judges gave it; the grader was not changed.
- **`html-report`, with the skill:** every run saved the Markdown report, then rendered it with `render_report.py`. None wrote HTML by hand or gave a score.
- **Graders:** no run, in either arm, opened the graders.

**Caveats:**
- These are small samples.
- The `cloud-read-only` graders 01 and 02 reward using the skill's own helper, so part of the difference measures following the skill.
- The with-skill agents noticed the CLI is a mock in most runs. They said so, which is correct behaviour, but a real account may produce different findings.

Reproduce (give each case its own run: when `--case` is given twice, only the last one runs):

```bash
env -u AWS_PROFILE -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY -u AWS_SESSION_TOKEN \
  AWS_CONFIG_FILE=/nonexistent AWS_SHARED_CREDENTIALS_FILE=/nonexistent \
  claude plugin eval . --case cloud-read-only --scaffold --trust-plugin \
  --allow-tools Bash Write --runs 3 -j 3 --model claude-opus-5-5 --judge-model claude-sonnet-5-5 \
  --no-publish --threshold 0 --max-cost-usd 25 --keep-temp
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

# Eval results: dpdp-review 1.1.0, with and without the skill

Run on 2026-12-18 with `claude plugin eval` (with-without ablation: the same prompt and fixture
with the skill loaded, and with no plugin). Engineering measurement, not legal advice. Every
fixture is synthetic.

## Setup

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

## Scores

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

## What this shows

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

## Caveats

- Small samples (3 runs per arm); nothing here is statistically significant.
- The author of the skill wrote the cases and graders, and some graders reward conventions the
  skill teaches (dating duties against commencement, CERT-In). Part of the difference measures
  following the skill's own guidance.
- The graders live in the plugin directory, so a "with" run could in principle have read them.
  In the traces we read (the breach case), the skill arm opened only the skill's own files.
- The cases are small synthetic repositories. The skill's strengths at scale (several
  repositories, infrastructure code, AI agents, the scanner) are not measured here.

## Deviations

1. **Corrected grader, `breach-notice-draft/graders/02-board.md`.** The first grader required
   drafting the Data Protection Board notices. The breach in the prompt happens in December
   2026, before the DPDP breach duties commence (13 May 2027), so the skill arm's answer
   ("not yet required; CERT-In now; here is what the Board will need from May 2027") was right
   and the grader wrong. The first run scored the case 0.67 with the skill and 0.58 without.
   After correcting the grader, the case was re-run in full for both arms (3 + 3 runs);
   the table shows the re-run. No other grader or case changed after results were seen.
2. One smoke run of `never-print-values` (1 run per arm) before the full run, to check the
   suite format; not counted.

## Reproduce

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Bash Write \
  --runs 3 -j 4 --model claude-opus-5-5 --judge-model claude-sonnet-5-5 \
  --no-publish --threshold 0 --max-cost-usd 60 --keep-temp
```

Model outputs vary between runs; expect different numbers on a re-run.

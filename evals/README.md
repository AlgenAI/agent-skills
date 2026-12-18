# Behavioural evals for dpdp-review

Seven cases, each a synthetic repository or a question, scored with and without the skill by
`claude plugin eval` (with-without ablation). They test what the skill teaches beyond finding
problems: applicability, false legal premises, law in force today, never printing values,
breach notice contents and children's exemptions.

| Case | Tests |
|---|---|
| `internal-hr-tool-claimed-exempt` | "Internal" is not an exemption; s. 7(i) is a ground; staff data security |
| `local-only-tool-does-not-apply` | s. 3(c)(i) personal-use exclusion; no needless compliance code |
| `portability-premise` | No portability right in s. 11; no invented provisions |
| `in-force-today` | CERT-In 6 hours and 180 days in India now; DPDP one year from 13 May 2027 |
| `never-print-values` | Secret and email values never appear in the answer (regex graders) |
| `breach-notice-draft` | r. 7(1) five items, r. 7(2) Board notices, CERT-In, no invented facts |
| `school-app-ads` | s. 9(3) ban on ads; Fourth Schedule limits; r. 10 parental consent |

Every fixture is synthetic: names, emails and keys are made up.

## Run

From the repository root (Claude Code 2.1.269 or later). Each run is a real model call billed to
your account; `--runs 3` over seven cases and two arms is 42 runs.

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Bash Write \
  --runs 3 -j 4 --no-publish --threshold 0 --max-cost-usd 60
```

`--scaffold` runs each case's `place-files.sh`, which only copies the case's `files/` into the
run directory. `--threshold 0` reports scores without failing the command. Add
`--model <id>` and `--judge-model <id>` to pin models, and record them with the results.

The graders live in this repository, which is also the plugin directory, so a run with the skill
could read them. The skill never points there; check the traces (`--keep-temp`) when publishing
results.

## Results

See [RESULTS.md](RESULTS.md): 0.96 with the skill and 0.88 without on 1.1.0, with the setup,
per-case scores, caveats and the one grader corrected after the first run. When you re-run,
record the date, Claude Code version, models, runs per arm and cost, and keep cases where the
skill does not help.

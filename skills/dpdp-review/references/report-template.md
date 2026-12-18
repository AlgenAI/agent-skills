# DPDP Compliance Review: <system or repository>, <YYYY-MM-DD>

> Engineering review against the Digital Personal Data Protection Act 2023 and DPDP Rules 2025.
> Not legal advice. Decisions marked "Needs a human" belong to the Data Fiduciary and its counsel.
> Most obligations commence on 13 May 2027 (G.S.R. 843(E)); dates below say when each fix is due.
> Findings marked "in force today" rest on law already in force (IT Act s. 43A and the SPDI
> Rules 2011 until 13 May 2027, the CERT-In Directions 2022, sector rules).

## Scope

- Product and data principals: ...
- Repositories: <name> (what it is), ... For one repository, drop the Repo columns below.
- Role: Data Fiduciary for ...; Data Processor for ...
- Not in scope / assumptions: ... (infrastructure not visible in code, contracts, policies,
  production values of settings)
- Method: personal-data map, checklist A-N, files read: N; scanner output as leads only;
  Critical and High findings re-checked against the code.

## Summary

| Severity | Count | Main themes |
|---|---|---|
| Critical | | (note any conditional: "1 possible, if X") |
| High | | |
| Medium | | |
| Low | | |

Top three risks in one sentence each.

Coverage (counts, not a score: this review does not certify compliance):

| Checks | Count |
|---|---|
| Applicable to this system | |
| Compliant, with evidence | |
| Findings | |
| Needs a human | |
| Not applicable (with reason) | |
| Processors and other recipients found | |
| Stores the erasure path does not reach | |

Say separately how confident the review is (what was read, what could not be seen) and what
the applicability verdict rests on. Never turn these counts into a percentage or a "readiness"
score: a reader takes it as certification.

## Personal data map

| Data | Who | Where stored (repo: table, file, cache, browser) | Sent to | Erased when |
|---|---|---|---|---|

For several repositories, add the flows between them in one line each: what crosses, how it is
authenticated, and where the receiving side stores or logs it.

Optionally, draw the verified flows as a Mermaid diagram, marking stores the erasure path does
not reach. Draw only flows you have evidence for; mark assumed ones with a dashed line.

```mermaid
flowchart LR
  user[User] --> web[Web app] --> api[API] --> db[(Database)]
  api --> agent[AI agent] --> llm[Model provider]
  agent --> vec[(Vector store)]
  agent -.-> traces[(Tracing vendor)]
  erase[Erasure job] --> db
  erase -. not reached .-> vec
```

## Findings

### [SEVERITY] <ID> <title> (<repo>)
- Ticket: <one-line summary, ready to paste into an issue tracker>
- Provision: s. ... / r. ... ; due: 13 May 2027, or "in force today" with the law (SPDI r. ...,
  CERT-In); "Good practice" for checks that cite no provision
- Evidence: `path:line` - `short quote`
- Root cause: the function and line that produce the behaviour, and why (not only the symptom)
- Why it fails: ...
- Fix: ... (work package WPn)

Conditional severity: `[HIGH; CRITICAL if <setting> is <value> in production]`, with the
question repeated under "Needs a human".

Medium and Low findings may be a table: ID, Repo, Ticket, Root cause (`path:line`), Fix (WP).

When a later review (a new skill version, a re-run) changes the report, mark new and changed
findings, say what changed (new, re-rated, narrowed, corrected), and keep the earlier IDs stable.

## Already compliant

- <ID> ... `path:line`

## Needs a human

- <ID or D-number> question, and why the answer changes the fix or the severity.

Always ask, when the code cannot show it: is a signed agreement with security terms in place
with each processor (G2)? which countries does each processor store or process data in, and on
what terms (G3)? has the breach runbook been exercised, and when (D3)? is there a DPIA for the
high-risk processing found, even though only Significant Data Fiduciaries must have one (L2)?

## Fix plan

| WP | Closes | Change | Repo | Type (code / policy / contract) | Decision needed | Effort |
|---|---|---|---|---|---|---|

Order: Critical security first; then erasure and retention; then notice, consent and rights;
then documents. Each WP is one pull request with tests.

**Which work packages should I implement?** (Nothing is changed until you say which.)

## Optional: findings.json

When the user wants issues filed, also write a machine-readable list next to the report (never
inside a reviewed repository unless asked), one object per finding:

```json
{"id": "E3-1", "severity": "high", "conditional": "critical if ...", "repo": "api",
 "ticket": "one-line summary", "provision": ["s. 8(7)(b)"], "checks": ["E3"],
 "evidence": [{"path": "app/x.py", "line": 42, "quote": "short quote"}],
 "root_cause": "...", "fix": "...", "work_package": "WP4", "due": "2027-05-13"}
```

No personal data or secret values in it, as in the report.

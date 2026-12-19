# GDPR Compliance Review: <system or repository>, <YYYY-MM-DD>

Repositories: <names> · Branch: `<branch>` · Commit: `<short sha>` · Mode: <full, quick, diff, verify>

> Engineering review against the EU General Data Protection Regulation (Regulation (EU) 2016/679)
> and the ePrivacy Directive's cookie and marketing rules. Not legal advice. Decisions marked
> "Needs a human" belong to the controller and its counsel. The GDPR has applied since
> 25 May 2018: gaps below are current, not future, unless marked otherwise. Findings marked
> "depends on Member State law" need the national rule for the countries the product serves.

## Scope

- Product and data subjects: ...
- Repositories: <name> (what it is), ... For one repository, drop the Repo columns below.
- Territory: established in the EU (Art. 3(1)) / not established, but offers goods or services
  to, or monitors, people in the EU (Art. 3(2)(a)/(b)) / non-EU processor for EU customers
  (duties through the Art. 28 contract and Chapter V transfers). Evidence: ...
- Member States served (as far as known): ...
- Role: controller for ...; processor for ...; joint controller with ... for ...
- Applicability, per processing activity:

| Activity | Verdict | Basis (facts and provisions) | Confidence |
|---|---|---|---|
| <e.g. account management> | Applies / Applies in part / May apply / Does not apply / Cannot tell | ... | high / medium / low |

- Not in scope / assumptions: ... (infrastructure not visible in code, contracts, policies,
  production values of settings, national law)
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

In `verify` and `diff` runs, keep only the rows the run produced (findings, compliant, needs a
human) and drop the others; never estimate a count the run did not establish.

Say separately how confident the review is (what was read, what could not be seen) and what
the applicability verdict rests on. Never turn these counts into a percentage or a "readiness"
score: a reader takes it as certification.

## Personal data map

| Data | Whose | Where stored (repo: table, file, cache, browser, cookie) | Basis | Sent to (country) | Erased when |
|---|---|---|---|---|---|

For several repositories, add the flows between them in one line each: what crosses, how it is
authenticated, where the receiving side stores or logs it, and in which region.

Optionally, draw the verified flows as a Mermaid diagram, marking stores the erasure path does
not reach. Draw only flows you have evidence for; mark assumed ones with a dashed line. Keep to
the simple form below (`flowchart LR`, nodes, `-->`, `-.->`, `-->|label|`): the HTML page draws
that form as a static picture and shows anything else as source.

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
- Status: open (in `verify` and `diff` runs; see below)
- Ticket: <one-line summary, ready to paste into an issue tracker>
- Provision: Art. ... / ePD Art. ... ; "Good practice" for checks that cite no provision
- Depends on Member State law: no / yes (<which rule, which countries>)
- Evidence: `path:line` - `short quote`
- Root cause: the function and line that produce the behaviour, and why (not only the symptom)
- Why it fails: ...
- Fix: ... (work package WPn)

Conditional severity: `[HIGH; CRITICAL if <setting> is <value> in production]`, with the
question repeated under "Needs a human".

Keep this heading form (`### [SEVERITY] <ID> <title>`) and the section headings above:
`scripts/render_report.py` turns them into severity tiles and finding cards when the user asks
for an HTML page.

IDs are unique in a report: the check ID and a number, `C2-1`, `C2-2`, even when only one
finding uses that check. Other sections (fix plan, needs a human, changes) refer to findings by
these IDs, and the HTML page links them.

Medium and Low findings may be a table under their own heading, one row per finding:

### Medium findings

| ID | Status | Repo | Ticket | Root cause (`path:line`) | Fix (WP) |
|---|---|---|---|---|---|

(and `### Low findings` the same way; leave out the Status column in a first review.)

### Status of a finding (`verify` and `diff` runs)

A first review has no Status lines. When a later run (a re-check, a new skill version, a
change under review) compares with an earlier report, keep the earlier IDs, give each new
finding the next free number, and put a Status line first in every finding, with one of:
`open` (unchanged), `fixed` (with the evidence), `new`, `worsened`, `re-rated from <severity>`,
`narrowed`, `corrected`, `no longer applicable` (with the reason). Then add a section after the
Summary:

## Changes since <YYYY-MM-DD of the earlier report>

| ID | Status | Was | Now | Note |
|---|---|---|---|---|
| C6-1 | fixed | High | | what changed, with `path:line` |
| M3-1 | re-rated | Medium | High | why |
| C2-3 | new | | Medium | |

List every finding whose status is not `open`; say in one line how many stay open.

## Already compliant

- <ID> ... `path:line`

## Needs a human

- <ID or D-number> question, and why the answer changes the fix or the severity.

Always ask, when the code cannot show it:
- Is a data processing agreement with the Art. 28(3) terms signed with each processor (G2)?
- Which transfer tool covers each flow outside the EEA: adequacy (and, for US importers, Data
  Privacy Framework certification), standard contractual clauses with a transfer impact
  assessment, or a derogation (G3)?
- Which lawful basis applies to each purpose, and where legitimate interests are relied on, is
  the assessment documented (A3, B13)?
- Do records of processing exist and match what the code does (L1)?
- Is there a DPIA for the high-risk processing found (L2)?
- Has the breach runbook been exercised, and when (D3)?
- Which Member States does the product serve, for the age of digital consent, national cookie
  rules and employment law (I1, J1, K1)?

## Fix plan

| WP | Closes | Change | Repo | Type (code / policy / contract) | Decision needed | Effort |
|---|---|---|---|---|---|---|

Order: Critical security and unauthorised access first; then tracking before consent and
transfers without a tool; then erasure and retention; then rights; then notices and documents.
Each WP is one pull request with tests.

**Which work packages should I implement?** (Nothing is changed until you say which.)

## Optional: findings.json

When the user wants issues filed, also write a machine-readable list next to the report (never
inside a reviewed repository unless asked), one object per finding:

```json
{"id": "E3-1", "severity": "high", "conditional": "critical if ...", "repo": "api",
 "ticket": "one-line summary", "provision": ["Art. 17(1)", "Art. 5(1)(e)"], "checks": ["E3"],
 "member_state_law": false,
 "evidence": [{"path": "app/x.py", "line": 42, "quote": "short quote"}],
 "root_cause": "...", "fix": "...", "work_package": "WP4"}
```

In `verify` and `diff` runs, add `"status"` with the finding's Status. No personal data or secret
values in it, as in the report.

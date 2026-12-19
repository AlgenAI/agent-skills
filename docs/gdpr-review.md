# GDPR Compliance Review for Applications & AI Agents

Skill identifier: `gdpr-review`. The EU GDPR and ePrivacy cookie rules, checked in your code.

[← All Algen skills](../README.md) · [SKILL.md](../skills/gdpr-review/SKILL.md) · [Evals](../evals/README.md#gdpr-review-cases)

A skill that turns Claude Code, Codex, Cursor or any coding agent into a GDPR reviewer for real
systems: the web app and its cookie banner, the API, the AI agent and the infrastructure, read
together, with file-and-line evidence for every finding, a fix plan, and fixes only when you
approve them.

```bash
npx skills add AlgenAI/agent-skills --skill gdpr-review
```

Then ask your agent: *"Does the GDPR apply to this repo? Review it."* Other ways to install are
in the [main README](../README.md#install).

> Engineering aid, not legal advice. It never certifies compliance; it lists the decisions that
> belong to you and your counsel.

## Modes

`full` (default), `quick` (top risks, at most ten findings), `diff` (only what a branch or pull
request changes, against an earlier report's IDs), `verify` (re-check an earlier report's
findings), `applicability`, `ai` (AI features: checks M1-M8, including memory, vector stores,
tool permissions and data passed between agents), `fix` (approved work packages), `cloud`
(only on request: read a deployed AWS account's configuration, never its data, and compare it
with all the deploy code for drift, resources outside the code and every live region; every
call goes through `scripts/cloud_read.py`, which runs only read-only calls from its allowlist,
redacts secret values and masks the account ID; see `references/cloud/aws.md`). Name one, for
example `/gdpr-review diff`, or the skill infers it.

The law reference was last verified on **18 December 2026**; see `references/law.md` for the
sources and the review schedule.

## What it covers

| | |
|---|---|
| **Code it reads** | Backends and APIs, web frontends (cookies and tags before consent, browser storage, tokens, CSP, third-party scripts and fonts), AI agents and LLM features (what the model can query, prompts, conversation logs, tracing, model providers abroad), jobs and schedulers, infrastructure code, deploy configuration, git history |
| **Systems** | One repository, or several reviewed as one system, with personal-data flows traced across them and across countries |
| **Your role** | Controllers, processors and joint controllers, including what a B2B SaaS vendor owes its customers under Art. 28: erase one person, return data at contract end, sub-processor authorisation, breach notice to the controller |
| **The law** | GDPR, plus the ePrivacy Directive's cookie (Art. 5(3)) and marketing (Art. 13) rules. Whether the GDPR applies at all, per activity: personal data, establishment and targeting (Art. 3), the household exclusion, and the common case of a non-EU processor for EU customers. What depends on Member State law. What is proposed but not law (the Digital Omnibus). |
| **Checks** | 14 sections, A-N, with the same IDs as dpdp-review: inventory and lawful basis, transparency and consent, security, breaches (72 hours), retention and erasure, rights (one month), processors and transfers, automated decisions, children, cookies and tracking, employment, governance (records, DPIA, DPO, EU representative), AI agents, processor duties |
| **Tasks** | Does it apply? → review → report → fix plan → approved fixes. Also cited answers about the law, and drafts of privacy notices, consent and cookie records, records of processing (Art. 30), DPIA screenings, breach notices and data subject request replies |

## What you get

A finding, as the report writes it:

```
[HIGH] J1 Analytics and ad tags load before any consent choice (ePD Art. 5(3); Art. 4(11), 7)
Evidence: web/app/layout.tsx:23 renders the Google tag on every page; the cookie banner only
stores a choice and never gates it. A first visit sets analytics cookies before the user answers.
Fix: load tags only after an "analytics" or "ads" choice is stored; reject as prominent as
accept on the first layer. Work package WP2.
```

And when the GDPR does not apply, it says so, with the basis, instead of adding banners:

```
Verdict: does not apply. A local, single-user budgeting script used for the author's own
purposes (Art. 2(2)(c), household exclusion): no network calls, no accounts, data on one machine.
Would change it: a hosted or shared version, or processing other people's data.
```

Ask for the report as HTML (or a PDF) and the skill saves the Markdown report, then renders it
with `scripts/render_report.py` as one self-contained page in Algen's style, ready to print. The
page has no script, loads nothing from the network and adds no score.

## How it differs

- **Applicability first.** "We're not in the EU", "it's B2B", "it's anonymised" are checked
  against Art. 2-4, not believed. A non-EU vendor processing for EU customers is told what
  reaches it through its contracts and transfers, rather than being told it is "under the GDPR"
  or "out of scope".
- **The misreadings, written down.** People are told of a breach only when the risk is high;
  there is no general data-localisation rule; consent is one basis of six; hashed is not
  anonymous; the under-250 records exemption is narrow. The skill corrects these instead of
  building on them.
- **Cookies traced, not guessed.** One page load is followed before any consent choice: which
  cookies, storage writes and third-party requests happen before the user answers.
- **Pending law kept apart.** The Digital Omnibus is a proposal on 18 December 2026; the skill
  applies the current text and says what the proposal would change if asked.
- **Same scanner, same safety.** The read-only scanner shared with dpdp-review, with a GDPR
  profile (redaction coverage of email addresses, phone numbers, IBANs and national ids; every
  log retention listed against the retention schedule).

## The law it is written against

Regulation (EU) 2016/679 and Directive 2002/58/EC, checked on 18 December 2026 against the
Official Journal texts, CJEU judgments (Planet49, Fashion ID, Schrems II, Meta Platforms,
SCHUFA, Dun & Bradstreet Austria, EDPS v SRB and others) and EDPB guidance, with the status of
the EU-US Data Privacy Framework, the standard contractual clauses, the procedural regulation
(EU) 2025/2518 and the Digital Omnibus. See
[`references/law.md`](../skills/gdpr-review/references/law.md). UK, Swiss and other national
laws are out of scope; the skill says when a finding rests on EU text only.

## Evals

Six behavioural cases (targeting by a non-EU company, cookies before consent, never printing
values, a breach notice, false premises, a transfer to a US model provider) are in
[`evals/`](../evals/README.md#gdpr-review-cases). They have not been run yet for 1.0.0;
results will be published in `evals/RESULTS.md` as they were for dpdp-review.

## Not legal advice

This is an engineering aid. It finds code that does not meet the law's technical duties; it does
not decide policy (lawful basis, retention periods, notice wording, transfer tools). Have counsel
review the decisions it lists.

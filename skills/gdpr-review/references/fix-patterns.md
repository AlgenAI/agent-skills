# Fix patterns

Shapes that close the common findings. Adapt names, storage and frameworks to the repository;
these are not drop-in code. Each pattern says which checks it closes. Numbers (retention
periods, deadlines inside the legal limit, consent expiry) are the controller's decisions: the
code reads them from configuration.

## 1. Notice and consent ledger (B1-B5, B7, F8)

Tables (full shapes in `assets/consent-record.md`):

```
privacy_notices(id, audience, version, language, text, text_sha256, published_at, published_by)
consent_events(id, subject_id, purpose_code, action  -- 'granted'|'withdrawn'
               , notice_id, channel, actor, occurred_at)          -- append-only, never updated
```

- One notice per audience (customers, end users, candidates, employees) with versions; the form
  shows the current version and posts its id back. The server refuses a submission if the id is
  not current or a required box is false. Optional purposes are separate booleans, unticked by
  default (Art. 4(11), 7; Planet49 C-673/17).
- A purpose that rests on contract, legal obligation or legitimate interests gets a recorded
  basis in the purpose register (A3), not a consent row. Never ask for consent to something the
  service will do anyway.
- Withdrawal is a link in every email and a toggle in settings, as easy as the consent click
  (Art. 7(3)). It appends a `withdrawn` event, then runs the stop-processing hook: cancel queued
  jobs and emails, remove from audiences and syncs, tell processors (B5, G4).
- When a notice changes materially, tell people before the new processing and ask again where
  the new purpose rests on consent (B4).
- Optional-purpose columns default to false in the ORM and the migration. Every account path
  (sign-up, invitation, single sign-on, admin creation, import) either asks or leaves them false.
  For rows switched on by an earlier default or a backfill (B7), reset to false anyone without a
  `granted` event, or ask them once (a controller decision), before the next campaign.
- Breach and rights messages go through a "service" category that marketing preferences cannot
  switch off (D3).

## 2. Cookie and tag gating (J1, J2, G5)

- Categories: `necessary` (always on, documented), and opt-in categories such as `analytics`,
  `ads`, `personalisation`, `functional`. Nothing pre-selected.
- First layer: "Accept all", "Reject all" and "Settings", equally prominent (same size, colour
  weight and number of clicks). Closing the banner is not consent.
- Nothing that reads or writes the device for an opt-in category runs before the stored choice
  says yes: no tag script, no pixel, no SDK initialisation, no conversion event. In code:

```ts
// One gate, used by every tag loader and every client-side event.
export function allowed(category: "analytics" | "ads" | "personalisation"): boolean {
  const choice = readConsentCookie();          // first-party, set only by the banner
  return choice?.version === CONSENT_VERSION && choice.categories.includes(category);
}
// Next.js: render <Script> for a tag only inside a component that checks allowed(...)
// after hydration; never in app/layout.tsx unconditionally.
```

- With Google tags, set consent-mode defaults to "denied" for every storage type before any tag
  runs, and update them only from the banner's stored choice. "Denied" still sends pings: list
  that in the cookie notice and treat it as a recipient (G1); some authorities want no request
  at all before consent, so prefer not loading the tag (a "Needs a human" item).
- Store the choice as a consent event (pattern 1) with the banner text version and categories;
  re-ask when the version changes or after the expiry the controller sets.
- A persistent footer link reopens the settings. Withdrawing stops the tags on the next page load
  and deletes the cookies the category set where the browser allows.
- Server-side tagging forwards events only with the consent state attached, and drops events
  without it.
- Embedded third-party content (video players, maps, social plugins) loads behind a click-to-load
  placeholder until the user opts in (G5).

## 3. Retention schedule as configuration (E1, E2, E5, C4)

```yaml
retention:
  account_closed:          { keep_days: 30,  after: closed_at,          basis: "Art. 6(1)(b)" }
  candidate_not_hired:     { keep_days: 180, after: decision_at,        basis: "Art. 6(1)(f)" }
  marketing_consent:       { keep_until: withdrawn,                     basis: "Art. 6(1)(a)" }
  invoices:                { keep_years: 10, after: issued_at,          basis: "law: name it" }
  security_logs:           { keep_days: 365, after: created_at,         basis: "Art. 32" }
```

The numbers are examples; the controller decides them and the notice states them (Art. 13(2)(a)).
A nightly job selects expired subjects and calls the erasure service (pattern 4) in batches,
with a dry-run mode and a report. Before erasing, it checks legal holds and restriction flags
(pattern 6).

## 4. One erasure service (E3, E4, E6, F4, G4)

A single function `erase_subject(subject, reason, requested_by)` that every path uses: retention
job, withdrawal, erasure request, objection, admin delete. It:

1. Records an erasure request (who, why, when) in a table kept outside the erased data.
2. Deletes or anonymises rows in every table from the inventory (including audit, session,
   scope and activity rows tied to the account, so a re-created account inherits nothing), in
   one transaction where possible. Anonymise when aggregates must survive: replace identifiers
   and free text, keep non-identifying facts.
3. Deletes stored files (originals, conversions, thumbnails, OCR text) and derived data: AI
   summaries, scores, embeddings, cached model answers, search index entries, and AI interaction
   records (questions, answers, feedback, traces). Archiving or hiding is not erasure.
4. Cancels queued jobs and messages addressed to the subject.
5. Enqueues deletion at every recipient that holds a copy (processors, integrations, other
   controllers it was disclosed to) and records each confirmation (Art. 19, E6).
6. Keeps what a law requires (Art. 17(3)), moved to a restricted store with its own expiry.
7. Leaves backups to expire on their schedule; a restore runs the erasure log again before the
   restored data is used, so erased people do not come back.

Test it with a fixture that touches every table and asserts that nothing identifying remains
(search all text columns for the subject's email and name) while invoices remain. Make the test
compare the deletion code's table list with the live schema (`information_schema.tables`), not
only the ORM models, so a table created by raw SQL cannot be forgotten.

**Several services.** The erasure service writes an outbox row per service that keeps its own
store; a worker calls each service's internal erase endpoint with retry and records the
confirmation. An unconfirmed deletion after a set time raises an alert.

**Agent frameworks.** Chat delete calls the framework's erase for every store (conversations,
messages, runs, steps, events, tool calls, approvals, memory, checkpoints); switch on the
framework's housekeeping with the retention the controller chose; purge the orphans once.

## 5. Rights requests (F1-F8)

- A public page and an in-app entry point: what people can ask, how, the controller and DPO
  contacts, and the right to complain to a supervisory authority (`assets/rights-requests.md`).
- Requests are tracked records:

```
rights_requests(id, subject_id, type  -- access|rectification|erasure|restriction|portability|objection
                , received_at, due_at        -- received_at + 1 month
                , extended_to, extension_reason, extension_notified_at   -- at most +2 months
                , identity_checked_at, status, handler, reply_sent_at, refusal_reason)
```

  with an overdue view and an alert a week before `due_at`. An extension is valid only if the
  person is told within the first month, with reasons (Art. 12(3)); a refusal gives reasons and
  the right to complain (Art. 12(4)).
- Identity: a signed-in session, or a one-time link to the registered email; ask for more only
  with a reasonable doubt (Art. 12(6)). Never ask a signed-in user for an identity document.
- **Access and portability export** (F2, F6): generated from the inventory, per subject, as JSON
  (and CSV for tables), plus a readable summary:

```json
{"subject": {"id": "u_123"}, "generated_at": "2026-12-18T10:00:00Z",
 "data": {"account": {...}, "orders": [...], "support_tickets": [...], "ai_conversations": [...]},
 "purposes": [{"purpose": "account", "basis": "Art. 6(1)(b)"}],
 "recipients": [{"name": "Email delivery vendor", "country": "IE", "data": ["email"]}],
 "retention": [{"data": "orders", "period": "10 years after the order (tax law)"}],
 "source": "provided by you, or <source for data from others>",
 "automated_decisions": "none | <meaningful information about the logic>"}
```

  Portability covers data the person provided and observed activity on consent or contract,
  not inferences; mark which sections are portable. Recipients come from a disclosure log
  written whenever data leaves (pattern 9). Data about other people in the export (other
  participants' messages) is reviewed under Art. 15(4) before release.
- Rectification is self-service where possible, otherwise an audited support task, and is passed
  to recipients (E6).

## 6. Restriction and objection flags (F5, F7, B11)

```
processing_flags(subject_id, flag  -- 'restricted'|'objected:marketing'|'objected:profiling'|'objected:<purpose>'
                 , reason, set_at, set_by, lifted_at)
```

- Every job, email send, export, model pipeline and analytics sync filters on these flags through
  one helper (`may_process(subject, purpose)`), with a test that each job calls it.
- `restricted`: the data is kept but used for nothing except storage, legal claims or with the
  person's consent; the person is told before the restriction is lifted (Art. 18(3)).
- `objected:marketing` is absolute and permanent (Art. 21(3)); it also suppresses the person
  from ad audiences and lookalike uploads. Keep a minimal suppression record (a hashed email) so
  they are not re-added by a later import.
- Other objections stop the purpose unless the controller records compelling grounds, a decision
  for a human, logged with the reason.

## 7. Access logging and review (C3, C4, D2)

- Log reads of personal data, not only writes: record views, file downloads, exports, searches
  that return people, and integration API calls. Fields: actor, subject ids or query, purpose or
  screen, time, IP. Do not log the data itself.
- Write to an append-only store; restrict who can read it; give it a documented retention period
  (pattern 3), then delete. The GDPR names no period: choose one that fits the security purpose.
- Alerts: bulk export, one account reading many records, access at unusual times, failed token
  lookups (enumeration).
- Given a window and a system, a query returns the affected subjects and data categories (D2).

## 8. Security hardening (C1, C2, C6)

- Public links: 32 or more random bytes, stored as SHA-256, expiring, one subject and one
  purpose, revoked when the purpose ends; rate-limited lookups.
- Every staff endpoint goes through one authorisation dependency that checks the record's scope,
  with a test per router that another user's id returns 404.
- Encrypt special-category and financial fields at the application layer with key rotation; show
  masked values by default and log unmasking. Pseudonymise analytics identifiers with a keyed
  hash whose key lives in the secret store, apart from the data.
- Storage: encryption at rest, no public ACLs, short-lived signed URLs, separate prefixes per data
  class for lifecycle rules.
- Logging: a redaction filter for emails, phone numbers, identity numbers, IBANs and free text;
  never log bodies of forms that collect personal data; scrub error-tracker payloads.
- Secrets in infrastructure: reference the platform's secret store from the task or pod
  definition, never plain environment values; scope read access to the execution role; rotate
  anything that was ever in plain configuration or state.
- Least-privilege database roles; row-level security that fails closed when no tenant is set.
- Every route that accepts a key checks the key's scope; a write-only key gets 403 on reads.
- One-time links: the token in the URL fragment, sent with a POST, hashed at rest, single use.

**EU identifier patterns** for redaction and masking (C1, G2, N5). Ship them with test vectors
and use one shared set in every component that redacts:

| Identifier | Pattern (sketch) | Note |
|---|---|---|
| Email address | `\b[\w.+-]{1,64}@[\w-]{1,63}(\.[\w-]{1,63})+\b` | Business addresses are personal data too |
| Phone number | `\+[1-9]\d{6,14}\b` plus national formats with a leading 0 | E.164 has at most 15 digits; allow spaces, dots and hyphens between groups |
| IBAN | `\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b` | Confirm with the mod-97 check (move the first four characters to the end, letters to numbers, remainder 1) to cut false hits; allow groups of four separated by spaces |
| Payment card | 13-19 digits with the Luhn check | Mask all but the last four |
| National identity numbers | Per Member State, with context words ("national id", "tax id", "social security") | Formats differ by country and some carry check digits: ship one pattern per country the product serves, each with test vectors |
| IP address | IPv4 dotted quad, IPv6 groups | Truncate or hash in analytics; keep full only in security logs |

Names, addresses and free text cannot be caught by patterns: say so in the product's
documentation, and offer a way to leave free text out.

## 9. Recipient, processor and transfer register (G1-G5, N4)

A file (`docs/processors.yaml` or a table) per recipient:

```yaml
- service: Email delivery vendor
  role: processor                      # processor | joint controller | independent controller
  purpose: transactional email
  data: [email, first_name, message body]
  regions: [eu-west-1]                 # from deploy configuration, not the vendor's brochure
  transfer: none                       # or: adequacy | adequacy (DPF certified) | SCCs 2021/914 + TIA | Art. 49
  remote_access_from: [US]             # vendor support access counts as a transfer
  dpa: <contract reference>            # whether signed is a Needs-a-human question
  retention_at_vendor: 30 days
  erasure_path: API delete by recipient
  code: [app/mail/send.py]
```

Review it in each PR that adds an integration. Include the less obvious recipients: chat and
incident webhooks, captcha, hot-linked fonts and email images, the product's own telemetry,
support tools, model providers. Mark services called with the customer's own key as the
customer's processors. Publish the processor list where the notice says it is (N4).

## 10. Breach runbook and register (D1-D4)

A document in the repository (`docs/breach-runbook.md`) with:
- who decides that an incident is a personal data breach, and who notifies;
- the clocks: the lead supervisory authority without undue delay and within 72 hours of becoming
  aware, unless unlikely to result in a risk (Art. 33(1)); people affected without undue delay
  when the risk is high (Art. 34(1)); any sector regime (NIS2, DORA) on its own clock;
- the authority report with the Art. 33(3) items, sent in phases if facts are still coming, with
  the reasons for any delay (`assets/breach-notices.md`);
- the person notice in clear and plain language with the Art. 34(2) items;
- the queries that list affected people; a notification job that ignores marketing opt-outs;
- a post-incident review, and one tabletop exercise a year with the date recorded.

The breach register (Art. 33(5)) records every breach, including those not notified:

```
breaches(id, detected_at, aware_at, summary, data_categories, approx_subjects, approx_records,
         likely_consequences, measures, risk_assessment, authority_notified_at, authority_ref,
         delay_reason, people_notified_at, not_notified_reason, closed_at)
```

A processor's runbook adds the notice to each affected customer without undue delay (Art. 33(2),
N6), with what the customer needs for its own report.

## 11. Notices to people the data came from someone else (B9, K3)

- Invitations: the invitation email and the accept screen carry the notice link, who invited the
  person, and what data the inviter supplied.
- Imports, enrichment and sourced candidates: a job sends the Art. 14 notice (with the categories
  and the source) within the period the controller sets, at most one month (Art. 14(3)), and
  records the send. Processing beyond storage (AI reading, sharing) waits for it.
- Keep the record of the source per row (`source`, `source_ref`) so access replies can name it.

## 12. Children and age (I1, I2)

State the age of digital consent the product applies per Member State in the notice (16 unless
the country set it lower, never below 13). For adult-only products collect an age signal at
sign-up; if under age, stop before collecting more and explain, or route to a parental-consent
flow that makes reasonable efforts to verify the parent (Art. 8(2)). No analytics, ad tags or
profiling on such flows by default (I2).

## 13. Sign-in and identity provider hardening (C2)

- Validate issuer, audience and signature; one tenant and one application, never a multi-tenant
  default; fail closed at start-up when a required setting is missing.
- Accounts created on first sign-in get no data access until a person approves them.
- Joining by email domain defaults to "request approval"; administrators are told of every join.
- Linking a provider sign-in to an existing unverified account marks it verified, replaces the
  password hash with a random value and revokes outstanding reset tokens.
- Tests: a token from another tenant, audience or an expired one is refused; a new account cannot
  read any data route.

## 14. Personal data out of source control (C6)

1. Move the data where it belongs (a table loaded by an admin upload, access-controlled object
   storage, the secret store). Replace fixtures with synthetic records of the same shape.
2. Remove `.gitignore` exceptions that forced the files in, and add a CI check (the scanner's
   tracked-data section) so they do not come back.
3. Purge the files from history (`git filter-repo --path <file> --invert-paths`) with the team:
   everyone re-clones, branches are rebased, CI caches are cleared. Rotate any secret ever
   committed.
4. Record it: who had access while the data was there. Decide with the controller whether it is a
   personal data breach and record it in the breach register either way (D4).

## 15. Browser and client side (C8)

- Session in an httpOnly, Secure, SameSite cookie with CSRF protection; or an in-memory token with
  a short life and a strict CSP.
- Cached personal data has an expiry and is cleared at logout and before another user signs in;
  identifiers in storage keys are hashed.
- Opaque ids in URLs, never emails.
- Nothing internal in `public/`; self-host fonts and scripts or pin them with Subresource
  Integrity, so visitors' IP addresses do not reach third parties by default.
- Browser exports post an audit event to the server before the download.

## 16. AI agents and analytics over personal data (M1-M5, H1)

- **Reach:** a read-only role with column grants, or views without contact and identity columns.
  Row scope signed by the caller's service, bound to the user and expiring.
- **Small groups:** suppress aggregates below a minimum group size in the query layer.
- **Interaction logs:** a retention setting per store, enforced by a job; chat deletion and
  account erasure call the erasure service. Training or evaluation reuse reads a filtered copy
  with identifiers removed, with its own basis and a line in the notice.
- **Tracing:** content capture off in staging and production; user ids on spans hashed; the
  tracing vendor in the register with its region (pattern 9).
- **Providers:** an allow-list of providers and regions per environment, checked at start-up.
  Prefer EU-region endpoints where offered; otherwise record the transfer tool (G3).
- **Decisions about people:** an AI recommendation that affects someone significantly goes to a
  person who can change it, with the inputs and reasons kept and shown (H1).

## 17. Processor tools for customers (N1-N9)

- **Erase by person:** an asynchronous job taking a tenant and a selector (record ids, user id,
  email, attribute value), deleting every matching row and payload in every store (logs, derived
  rows, evaluation copies, support bundles), with a deletion certificate and a status endpoint.
- **Retention:** the customer's setting is a maximum the purge honours
  (`LEAST(plan_default, customer_setting)`); legal hold set by the customer, audited.
- **Export:** per person, same selector, JSON (Art. 15 and 20 through the customer).
- **Sub-processors:** a public list with advance notice of changes and an objection route
  (Art. 28(2), (4)); per-tenant switches for optional features that send data onwards, off by
  default for existing tenants.
- **Collection controls:** minimal-collection mode and redaction (pattern 8) in client libraries
  and integrations, documented exactly as they behave.
- **No reuse:** the product's own AI and support telemetry carries metadata, not customer
  content, unless the contract allows it; staff reads of customer data are logged.
- **Breach notice:** per-tenant impact query and a notice template (`assets/breach-notices.md`).
- **End of contract:** export, then deletion including backups on a stated schedule, confirmed
  in writing.

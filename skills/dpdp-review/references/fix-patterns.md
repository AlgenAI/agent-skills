# Fix patterns

Shapes that close the common findings. Adapt names, storage and frameworks to the repository;
these are not drop-in code. Each pattern says which checks it closes.

## 1. Notice and consent ledger (B1-B5, F7)

Tables:

```
privacy_notices(id, audience, version, language, text, text_sha256, published_at, published_by)
consent_records(id, subject_type, subject_id, notice_id, purposes[], action  -- 'given'|'withdrawn'
                , channel, ip, user_agent, created_at)            -- append-only, never updated
```

- One notice per audience (customers, candidates, employees) with versions; the form shows the
  current version and posts its id back. The server refuses the submission if the id is not the
  current version or the required purpose checkbox is false. Optional purposes are separate
  booleans, unticked by default.
- The notice text contains, per r. 3: an itemised list of data, each purpose and what it enables,
  the withdraw link, the rights link, how to complain to the Data Protection Board, and the
  contact person (s. 8(9), r. 9). Language selector (s. 5(3)).
- Withdrawal is a link in every email and the self-service page, as easy as the consent click
  (s. 6(4)). It appends a `withdrawn` record, then runs the same stop-processing hook as erasure:
  cancel queued jobs and emails, remove from pools and syncs, tell processors.
- When a notice changes materially, ask again at the next interaction before relying on the new
  purpose (B4).
- Optional-purpose columns (marketing, newsletters, product updates) default to false in the
  ORM and the migration. Every account path (sign-up, invitation, single sign-on, domain join,
  admin creation, import) either asks or leaves them false. For existing users switched on by an
  earlier default, reset to false anyone without an opt-in record, or ask them once (a decision
  for the fiduciary), before the next campaign.
- Breach and security notices go through a separate "service" message category that marketing
  preferences cannot switch off (D3).
- Website tags: a banner with accept, reject and settings (nothing pre-selected) that loads
  analytics and advertising tags only after "accept", or a consent mode with "denied" as default;
  a footer link that reopens it, so withdrawal is as easy as consent; the choice passed to the
  signed-in app through a first-party cookie so app-side conversion events honour it (J1).

## 2. Retention schedule as configuration (E1, E2, E5)

```yaml
retention:
  candidate_not_hired:   { keep_days: 180, after: application_closed_at, basis: "s. 7(a)" }
  talent_pool_consented: { keep_days: 365, after: last_consent_at,     basis: "consent" }
  employee_statutory:    { keep_years: 8,  after: exit_date,          basis: "law: name it" }
  security_logs:         { keep_days: 365, minimum: true,             basis: "r. 6(1)(e), r. 8(3)" }
```

The numbers are the fiduciary's decision; the code reads them. A nightly job selects expired
subjects and calls the erasure service (pattern 3) in batches, with a dry-run mode and a report.
Before erasing, check legal holds. For Third Schedule platforms add the 48-hour warning (r. 8(2)).

## 3. One erasure service (E3, E4, F4, G4)

A single function `erase_subject(subject, reason, requested_by)` that every path uses: retention
job, withdrawal, rights request, admin delete. It:

1. Records an erasure request (who, why, when) in a table kept outside the erased data.
2. Deletes or anonymises rows in every table from the inventory (including audit, session,
   scope and activity rows tied to an account, so a re-created account inherits nothing), in one transaction where
   possible. Anonymise when aggregates must survive (counts by stage): replace identifiers and
   free text, keep non-identifying facts.
3. Deletes stored files (originals, conversions, thumbnails, OCR text) and derived data: AI
   summaries, scores, embeddings, cached model answers keyed by content, search index entries,
   and AI interaction records (questions, answers, feedback, traces). Archiving or hiding a
   conversation is not erasure.
4. Cancels queued jobs and messages addressed to the subject.
5. Enqueues deletion at processors that hold a copy (storage, e-sign, mailbox, CRM) and records
   their confirmation.
6. Keeps what a law requires, moved to a restricted store with its own expiry, and the r. 8(3)
   processing logs for one year.

Test it with a fixture that touches every table and asserts that nothing identifying remains
(search all text columns for the subject's email and name) while statutory records remain.
Make the test compare the deletion code's table list with the live database schema
(`information_schema.tables`), not only with the ORM models, so a table created by raw SQL
cannot be forgotten.

**Several services.** When another service keeps its own store (an assistant, a search index,
an analytics database), the erasure service writes an outbox row per service; a worker calls
each service's internal erase endpoint (by person, by organisation) with retry, and records the
confirmation. A service that has not confirmed within a set time raises an alert.

**Agent frameworks.** Chat delete calls the framework's per-user or per-conversation erase for
every store (conversations, messages, runs, steps, events, tool executions, approvals, memory),
not only the conversation tables; switch on the framework's housekeeping with retention days
the fiduciary chose; purge once the orphans left by earlier deletes.

**Audit and processing logs (r. 8(3), r. 6(1)(e)).** In multi-tenant products a tenant's audit
log is two things: the customer's governance record, which the customer may delete, and the
vendor's own processing log, which must be kept for one year. On customer deletion, copy the
vendor-side fields (actor id, action, resource ids, time, IP; no content) to a restricted
archive with `erase_after = created_at + 1 year`, then delete the customer copy.

## 4. Data principal rights (F1-F6)

- A public page that says how to make a request, which identifier is needed (email, application
  number), the contact person, the grievance response period (at most 90 days, r. 14(3)) and how
  to complain to the Board.
- Requests are tracked records with a type (access, correction, erasure, grievance,
  nomination), a due date no later than 90 days from receipt, status, handler and reply, and an
  overdue view; verify identity by a one-time link to the registered email or phone, not by
  asking for more documents.
- Access export (s. 11): generated from the inventory, per subject: data held, purposes, and the
  processors and fiduciaries it was shared with (from a disclosure log written whenever data
  leaves: agency, verification vendor, e-sign, LLM). Give each disclosure-log entry a
  `withheld_from_subject` flag (with the legal basis) for lawful requests the person must not
  be told about (s. 11(2), r. 23(2)); the export skips those, and only a restricted role sees
  them.
- Correction (s. 12(2)): self-service where possible, otherwise an HR or support task, audited.
- Nomination (s. 14): any Data Principal can name one or more nominees (store their contact with
  the account), and a nominee can make requests after verifying the death or incapacity.
- Grievances and nomination are owed to everyone, including staff and others processed under a
  s. 7 legitimate use; access, correction and erasure are owed for consent and s. 7(a) data.

## 5. Access logging and review (C3, C4, D2)

- Log reads of personal data, not only writes: record views, file downloads, exports, searches
  that return people, and API calls by integrations. Fields: actor, subject ids or query, purpose
  or screen, time, IP. Do not log the data itself.
- Write to an append-only table or log sink; restrict who can read it; keep at least one year
  (r. 6(1)(e)), then delete. Keep the log store in an Indian region, or a copy there: the
  CERT-In Directions (in force now) want ICT logs for 180 days within Indian jurisdiction.
  Sync clocks to NIC or NPL time servers (or ones traceable to them).
- Alerts: bulk export, downloads outside working hours, one account reading many records, failed
  token lookups (enumeration).
- Given a window and a system, a query returns the affected subjects (breach scoping, D2).

## 6. Security hardening (C1, C2, C6)

- Public links: 32+ random bytes, stored as SHA-256, expiry, single subject and purpose, revoked
  when the purpose ends; rate-limit lookups.
- Every staff endpoint goes through one authorisation dependency that checks the record's scope,
  with a test per router that another user's id returns 404.
- Encrypt sensitive fields at the application layer (identity numbers, bank accounts) with key
  rotation; show masked values by default and log unmasking. Aadhaar: keep the last 4 digits or a
  UIDAI-compliant vault reference, not the full number, unless a law requires it.
- Storage: bucket encryption at rest, no public ACLs, short-lived signed URLs, separate prefixes
  per data class for lifecycle rules.
- Logging: a redaction filter for emails, phone numbers, identity numbers and free text; never log
  request bodies of forms that collect personal data; scrub error-tracker payloads.
- LLM calls: send only what the task needs; redact contact details and identity numbers before the
  prompt; prefer vendors with no-training and limited-retention terms; record the vendor in the
  processor register.
- Secrets in infrastructure: reference the secret store from the task or pod definition
  (`secrets`/`valueFrom`, secret volumes), never plain `environment` values; scope read access
  to the execution role; rotate anything that was ever in plain config or state.
- Least-privilege database roles: a migration role that owns the tables; an application role
  with data access but no DDL; a write-only role that can only insert; none bypass row-level
  security. Row-level security policies fail closed when no tenant is set, and the request's
  tenant is set on every session.
- Credential scope: every route that accepts a key checks the key's scope; a write-only key gets
  403 on every read. Test each route with each scope.
- One-time links: put the token in the URL fragment and send it with a POST, so it never reaches
  access logs; hash it at rest; expire it; use it once.

**Indian identifier patterns** for redaction and masking (C1, G2, N5). Ship them with test
vectors and use one shared set in every component that redacts:

| Identifier | Pattern (sketch) | Note |
|---|---|---|
| Aadhaar | `\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b` | Confirm with the Verhoeff checksum to cut false hits; also mask VIDs (16 digits) |
| PAN | `\b[A-Z]{5}[0-9]{4}[A-Z]\b` | Fourth letter gives the holder type |
| Indian mobile | `(\+91[\s-]?\|\b0)?[6-9]\d{4}[\s-]?\d{5}\b` | With and without +91, spaces or hyphens |
| IFSC | `\b[A-Z]{4}0[A-Z0-9]{6}\b` | Bank branch code; pairs with account numbers |
| Bank account | 9-18 digits next to "account", "a/c" | Context word needed; digits alone are too broad |
| UPI ID | `\b[\w.-]{2,256}@[a-z]{2,64}\b` (known handles) | Restrict to known UPI handles to avoid emails |
| Passport, voter ID, driving licence | `\b[A-Z][0-9]{7}\b`, `\b[A-Z]{3}[0-9]{7}\b`, state-code formats | Use with context words |

Names and addresses cannot be caught by patterns: say so in the product's documentation, and
offer a way to leave free text out.

## 7. Breach runbook (D1-D3)

A document in the repo (`docs/breach-runbook.md`) with:
- who decides that an incident is a personal data breach, and the named point of contact;
- the clocks: CERT-In report within 6 hours of noticing a reportable incident (in force now);
  Board intimation without delay; detailed Board report within 72 hours of becoming aware, or a
  written request to the Board for more time before the 72 hours run out (r. 7(2));
- the Board intimation template: nature, extent, timing, location, likely impact (r. 7(2)(a));
- the 72-hour report template: (i) updated detail, (ii) events, circumstances and reasons,
  (iii) mitigation done or proposed, (iv) findings about who caused it, (v) remedial measures
  against recurrence, (vi) a report on the notices sent to people (r. 7(2)(b));
- the person notice template, concise and plain: (a) nature, extent and timing, (b) likely
  consequences for them, (c) mitigation, (d) steps they can take, (e) a business contact
  (r. 7(1));
- the queries that list affected people; the notification job that sends through the user
  account or registered contact; and a post-incident review.
Exercise it once a year (a tabletop run is enough) and record the date.

The notification job sends through a service category that ignores marketing opt-outs. A Data
Processor's runbook adds the customer notice: which customers are affected, who tells them, and
the time the contracts promise, so that each customer can meet its own r. 7 duties.

Detection that feeds it: record failed and successful sign-ins (hashed identifier, IP, result) in
a security-events store kept one year; alert on bursts of failures, privileged sessions, reads
far above an account's or key's baseline, and changes to keys and roles; keep rate-limit counters
in a shared store, not per process.

## 8. Processor register (G1-G4)

A file (`docs/processors.md` or YAML) per processor: service, purpose, data fields sent, where it
processes and stores data, contract and DPA reference, retention at the vendor, how erasure and
withdrawal reach it, and the code that calls it. Review it in each PR that adds an integration.
Include the less obvious recipients: chat and incident webhooks, captcha, hot-linked fonts and
email images, the product's own telemetry destination, and support tools. Mark services called
with the customer's own key as the customer's processors. Record the region that actually runs
(from deploy configuration), and publish the list where the privacy notice says it is.

## 9. Children and age (I1-I3)

State 18 as the age in the privacy notice (not 13 or 16).
For adult-only products: collect date of birth or an over-18 declaration at the start; if under 18,
stop before collecting more and explain, or route to a verifiable parental-consent flow (r. 10):
check that the parent is an identifiable adult using identity and age details already held,
details the parent provides that you check and record, or a virtual token from an authorised
entity such as DigiLocker. A bare "I am the parent and over 18" checkbox identifies no one and
is not verification. No analytics or ad tags on such flows (s. 9(3)).

## 10. Sign-in and identity provider hardening (C2)

- Configure the identity provider for one tenant and one application: validate issuer, audience
  and signature; never default to a multi-tenant value ("common", "organizations").
- Fail closed at start-up when a required setting (tenant, client id, signing secret) is missing,
  rather than skipping the check.
- Accounts created on first sign-in get a role with no data access until a person approves
  them. Every data route checks a permission, not only "logged in".
- Test: a token from another tenant, for another audience, or expired is refused; a new
  account cannot read any data route.
- Joining by email domain: an organisation setting (off, request approval, automatic) that
  defaults to request approval. A joiner gets membership with no data access until an
  administrator approves; administrators are told of every join; the domain is verified by an
  administrator, not inferred from the creator's email.
- Linking an identity-provider sign-in to an existing account: if the account is unverified,
  mark it verified, replace the password hash with a random value, revoke outstanding
  verification and reset tokens, and record the provider id. Test: a password set before the
  owner's first provider sign-in no longer works.

## 11. Personal data out of source control (C6)

1. Move the data to where it belongs: a database table loaded by an admin upload, object storage
   with access control, or a secrets manager. Replace test fixtures with synthetic records that
   keep the shape (same fields, fake identifiers that match no real person).
2. Remove `.gitignore` exceptions that forced the files in, and add a check in CI (the scanner's
   tracked-data section, or a pre-commit hook) so they do not come back.
3. Purge the files from history (`git filter-repo --path <file> --invert-paths`), with the team:
   everyone re-clones, open branches are rebased, CI caches and build artefacts that hold copies
   are cleared. Rotate any secret that was ever committed; a purge does not un-leak it.
4. Record the incident: who had access to the repository while the data was in it. Decide with
   the fiduciary whether it is a personal data breach (s. 2(u), D3).

## 12. Browser and client side (C8)

- Session: an httpOnly, Secure, SameSite cookie with CSRF protection. If a token must live in
  JavaScript, keep it in memory, keep lifetimes short, and set a strict Content-Security-Policy
  and HSTS at the host.
- Cached personal data (chat history, AI answers, drafts): sessionStorage or memory, or an expiry
  and a size cap; never full result tables. Clear it at logout and before a different user
  signs in. Hash user identifiers used in storage keys.
- Address records by opaque ids in URLs, not emails or phone numbers.
- Do not ship internal documentation, API specs or data files in `public/`; serve them behind
  authentication if people need them.
- Self-host fonts and scripts, or pin them with Subresource Integrity.
- Browser features that call a vendor (speech recognition, cloud voices, geolocation): show a
  notice naming the vendor before first use; make cloud fallbacks opt-in; prefer on-device
  options (`voice.localService`).
- Exports built in the browser post an audit event to the server before the download.

## 13. AI agents and analytics over personal data (M1-M5)

- **Reach:** a read-only database role with column-level grants, or views without contact and
  identity columns, under the application's own guard. Row scope signed by the caller's
  service, bound to the user and expiring.
- **Small groups:** aggregates over people suppress groups below a minimum size (a fiduciary
  decision), in the query layer, not in the prompt.
- **Interaction logs:** a retention setting per store (conversations, runs, records, failure
  logs, exports), enforced by a job; chat deletion and account erasure call the erasure service
  (pattern 3). Training or evaluation reuse reads from a filtered copy with identifiers removed,
  and is listed as a purpose in the notice.
- **Tracing:** content capture off in staging and production, on only where data is synthetic;
  user ids on spans hashed; titles and other free text gated by the same switch. The vendor is
  in the processor register (pattern 8).
- **Providers:** an allow-list of model providers per environment, checked at start-up; a hosted
  provider in production needs an explicit flag and a register entry. Prompts carry only the
  fields the task needs.

## 14. Processor tools for customers (N1-N8)

- **Erase by person:** an asynchronous job taking a tenant and a selector (record ids, session
  id, user id, email, or an attribute key and value), deleting every matching row and payload in
  every store (including logs, derived rows, copies in evaluation sets and support bundles), and
  writing a deletion certificate the customer can download. A status endpoint for the job.
- **Retention:** the customer's setting is a maximum the purge honours
  (`LEAST(plan_default, customer_setting)`); legal hold set by the customer, audited.
- **Export:** per person, using the same selector, in a machine-readable format.
- **Sub-processors:** a public list with change notices; per-tenant switches for optional
  features that send data to a further processor, off by default for new ones.
- **Collection controls:** a minimal-collection mode and redaction (with Indian identifiers)
  in client libraries and integrations, documented exactly as they behave and applied on every
  path that sends data.
- **No reuse:** the product's own AI and support telemetry carries metadata, not customer
  content, unless the contract allows it; support bundles strip customer content or have short
  retention; staff reads of customer data are logged.
- **Drop unread copies:** stop storing raw upstream payloads that no code reads (B8), clear
  existing rows in batches, then drop the column.

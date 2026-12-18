# DPDP code review checklist

Each check has an ID (cite it in findings), the provision, what compliant code looks like and where
to look. "Evidence" means a file and line you have read, not a filename match. A check you could not
settle from code goes to "Needs a human" with the question to ask.

Severity guide (penalty exposure x likelihood x data sensitivity):
- Critical: security or breach-notification gap on sensitive data (identity numbers, bank, health,
  children, documents), or personal data reachable without authorisation.
- High: no ground or notice for a whole purpose; no erasure path at all; children's data with no
  gate; processor receiving data with no record of it.
- Medium: a right that works only by manual effort; retention defined but not enforced; logs
  without review; notice missing an element.
- Low: documentation, wording, and gaps already mitigated elsewhere.

Each check is either a legal duty (it cites a section or rule) or marked "Good practice": a
control the law does not name but that makes a duty easier to meet or prove (from industry
guidance such as EY's January 2026 DPDP readiness report). Report a missing good practice at
most as Low unless it causes a real gap in a legal duty; never cite it as a breach.

Before 13 May 2027, say which findings are "in breach today" under law already in force (IT
Act s. 43A and the SPDI Rules 2011 for sensitive data, the CERT-In Directions 2022 for incident
reporting and logs; see law.md) and which are "must be fixed by 13 May 2027".

Rules on top of the guide:
- Real personal data committed to source control (fixtures, exports, dumps, name maps) is High,
  and Critical when it is sensitive data. Every clone, CI runner and deploy bundle holds a copy,
  and git history cannot be erased per person. State how many people, whose data (customers,
  staff, one insider) and whether the repository is private. A single non-sensitive address of an
  insider in a private repository may be Medium; say why.
- When severity depends on configuration you cannot see (an environment variable, a host
  setting), rate the finding as the code stands and say what makes it worse: "High; Critical if
  `X` is unset in production". Put the configuration question under "Needs a human". The same
  form works when severity depends on how customers use the product: "High; Critical if
  customers store sensitive data in this field".
- A Data Processor often cannot know how sensitive its customers' data is (free-text payloads
  may hold health or identity data, or nothing personal). Grade on the code as High and say what
  would make it Critical; do not assume the data is harmless.
- For data a Data Processor holds for customers, "erasure only by deleting the whole account,
  workspace or tenant" counts as no erasure path for the people in that data (High), because
  the customer cannot act on one person's request.
- Rights: no channel at all (nowhere published to send a request, F1) is High, because no
  right can be exercised. A channel exists but a right is answered only by manual work (an
  engineer runs queries) is Medium. A right that cannot be met even manually (data that cannot
  be found by person, E3) takes the severity of that gap.
- Breach readiness: a missing runbook (D3, a document) is Medium when the system can already
  find who was affected (D2) and message them; it is High when it cannot, and Critical when it
  cannot and the data is sensitive. The CERT-In 6-hour report is in force today, so a team with
  no way to report within 6 hours is "in breach today" whatever the DPDP rating.
- Notice for s. 7(a) processing (data the person volunteered for a stated purpose, such as an
  application): s. 5 notice duties attach to consent, not to s. 7, so a missing notice is not
  itself a s. 5 breach. But s. 7(a) needs the purpose to be specified and clear to the person;
  if nothing tells them, rate it Medium as "purpose not specified (s. 7(a))", High when the data
  is used beyond what they would expect (other roles, a talent pool, AI profiling), and note the
  SPDI r. 5(3) duties that apply today to sensitive data (law.md).

## A. Inventory and roles (s. 2, 3, 8(1))

- A1 Personal data inventory. List every table, column, file store, queue payload, cache, log and
  third-party payload holding personal data. Look at ORM models, migrations, schema files, upload
  handlers, object-store keys, search indexes, analytics events, LLM prompts. Good practice:
  data-class tags in the schema (column comments, model metadata or a catalogue) marking
  identity, financial, health, children's and contact data, so masking, export and erasure code
  can find them.
- A2 Role per activity. Fiduciary or processor, per purpose. A B2B SaaS is often a processor for
  its customer's end users: then the customer owns notice and consent, and the product must give
  them the tools (export, erase, audit trail). When any activity is processor work, also go
  through section N.
- A3 Purpose register. Each purpose has a ground (consent, or which s. 7 use). Data used for a
  purpose beyond what it was collected for (talent pool, analytics, model training, marketing)
  is a finding unless a separate ground exists.

## B. Notice and consent (s. 5, 6, r. 3)

- B1 Notice at collection. Every form, upload, import or API that collects personal data shows,
  before or with the request, an itemised list of data, purposes, how to withdraw, how to exercise
  rights, how to complain to the Board, and a contact (r. 3, s. 6(3)). Look at public pages, sign
  up, apply, onboarding, mobile screens, email intake. Where people send data by email first
  (applying to a careers address), nothing can precede the data, so the first automatic reply
  is the notice channel: it should carry the purpose, the notice link and the rights contact,
  and processing beyond acknowledging receipt (AI reading, sharing) should follow it.
- B2 Affirmative, specific consent. Profiling, personalisation and recommendations built from a
  person's behaviour are a purpose of their own: they need their own ground and notice line,
  not the one for the core service. Unticked checkbox or explicit action per purpose; optional
  purposes separable from the core service (s. 6(1)). Flag pre-ticked defaults, "by continuing you
  agree", consent bundled into terms, and server code that does not check the consent flag.
  The pre-ticked box often hides in the data layer, not the form: a consent, opt-in, marketing
  or `*_emails_enabled` column whose ORM or migration default is true; a migration that sets it
  true for every existing row (B7); account paths that never ask (invitations, single sign-on,
  domain join, admin-created and bulk-imported accounts) and so keep the default; and server code
  that sets a consent flag to true itself. A flag nobody chose is not consent.
- B3 Proof of consent (s. 6(10)). A stored record: subject, notice version (text or hash),
  purposes, timestamp, channel, IP or device where relevant; immutable or append-only; also
  for withdrawals.
- B4 Notice versioning. A changed notice gets a new version, and people who accepted an older one
  are asked again before further processing that depends on the change.
- B5 Withdrawal as easy as consent (s. 6(4), r. 3(c)(i)). If consent was one click on a web page,
  withdrawal is a self-service link or button, not an email to HR. Withdrawal stops processing in
  the app and at processors (s. 6(6)): jobs, scheduled emails, syncs, model pipelines.
- B6 Languages (s. 5(3), 6(3)). The notice can be shown in English or an Eighth Schedule language.
  Usually a "needs a human" item: which languages the audience needs.
- B7 Legacy data (s. 5(2)). Data collected before commencement, imports from old systems or
  mailboxes: a plan to send a notice "as soon as reasonably practicable".
- B8 Data minimisation (s. 6(1)). Required fields only what the purpose needs. Flag mandatory
  fields like religion, caste, marital status, photograph, family details, full Aadhaar number,
  unless a law or the purpose needs them at that stage. Also flag columns that are collected and
  stored but never read by any code path, and raw upstream payloads (`raw`, `raw_payload` JSON
  blobs) kept whole when only a few fields are used.
- B9 Data from someone else. Records created by agencies, referrers, HR bulk uploads, scraped or
  bought lists and old-system imports: the person never saw a notice. Look for a notice sent to
  them and whether processing (including AI reading) waits for it. Invitations are the common
  case in business software: a colleague supplies the email, so the invitation message and the
  accept screen are the first chance to give the notice.
- B10 Promises match code. Every promise in a notice, consent text or UI ("deleted within 180
  days", "stored securely", "shown masked", "we never share") is checked against the code that
  should keep it. A promise the code does not keep is a finding of its own. Include the
  product's own public documentation, security and trust pages, and developer guides: when they
  say "personal data is redacted by default", "encrypted end to end", "we keep only what we
  need" or "data stays in India", compare each with the product's actual defaults and with the
  deployed configuration. Customers choose their own safeguards on the strength of these claims.
- B11 Transactional messages stay transactional. A promotional line added to an interview
  invitation, receipt or account email turns that part into marketing, which needs the
  person's marketing consent and an opt-out. Keep transactional templates free of promotion, or
  add it only for people whose marketing consent is recorded (B3). Breach and rights messages
  never carry promotion.

## C. Security safeguards (s. 8(5), r. 6), highest penalty

- C1 Encryption and masking (r. 6(1)(a)). TLS everywhere; database and object storage encrypted
  at rest; field-level encryption or masking for identity numbers, bank accounts, health data;
  secrets not in code or plain config. Aadhaar: store masked or tokenised (the Aadhaar Act and
  UIDAI rules apply on top of DPDP). Infrastructure code counts: database passwords and
  encryption keys passed as plain container environment values (readable by anyone who can
  describe the task, and kept in every revision and in infrastructure state) are not a reasonable
  safeguard; use the platform's secret store. Where the product offers masking or redaction of
  free text (prompts, notes, messages, logs), check that it recognises Indian identifiers
  (Aadhaar, PAN, Indian mobile numbers, IFSC, UPI IDs), not only US-style patterns, and whether it
  is on by default. Good practice: encryption keys and secrets come from a KMS or secrets
  manager, not from environment files on the host, and have a rotation procedure (a key that
  can never change cannot be retired after a leak). Today: passwords and financial, health and
  biometric data are "sensitive personal data" under the SPDI Rules 2011, whose r. 8 requires
  reasonable security practices (IS/ISO/IEC 27001 or an approved code) until 13 May 2027.
- C2 Access control (r. 6(1)(b)). Every endpoint that returns personal data checks authentication
  and authorisation scoped to the record (no IDOR: reading another person's record by changing an
  ID). Public token links: random, hashed at rest, expiring, scoped to one record and one purpose.
  Watch for scope helpers whose default is "no narrowing" for roles nobody thought about, and
  for unauthenticated forms that update an existing record found by email or phone (anyone can
  overwrite someone else's data, and the reply reveals that the person exists).
  Role-based access in admin screens; least privilege for service accounts and DB users.
  Two patterns that recur: two kinds of session or token (staff and candidate, admin and user,
  a magic link and a login) signed with the same key, where a handler checks the signature but
  not the token's type or role, so one kind opens the other's endpoints (check every verifier
  checks the type claim, or use separate keys); and a shared default password, seeded or
  documented, with guessable usernames (email, employee code), which is unauthorised access
  waiting to happen (force a change at first sign-in, or use one-time invitation links).
  Single sign-on and external identity providers: the token's issuer, audience and tenant are
  validated (no "common" or multi-tenant default, no `verify_iss`/`verify_aud` turned off),
  required settings fail closed at start-up, and accounts created on first sign-in get no data
  access until a person grants it. Routes that only check "logged in" give that access to
  anyone the identity provider admits. (A public self-sign-up product may accept any tenant for
  sign-in, as long as no tenant is trusted for authorisation.)
  Three common forms of the first-sign-in gap:
  - Join by email domain: anyone with a verified mailbox at a customer's domain is added to that
    customer's organisation with data access, without an administrator approving it. Contractors,
    shared mailboxes and leavers whose mailbox is still live all qualify.
  - Pre-account takeover: someone registers another person's email with a password; when the real
    owner later signs in through an identity provider, the existing account is reused without
    marking it verified or replacing the password, so the first person's password still works.
  - Credentials with a narrow purpose that read more: a write-only, upload or webhook key
    that can also read personal data back. Check the key's scope on every route that accepts it.
  Database isolation: row-level security whose policy passes every row when no tenant is set, or
  application roles that own the tables (and so bypass it), is not a control. Tenant isolation
  then rests on application filters alone, and the internet-facing service usually holds the
  most privileged database user. Good practice: privileged access (production database shells,
  admin consoles, support impersonation, cloud root) is granted per person, time-limited and
  logged, and break-glass accounts alert when used.
- C3 Access logging (r. 6(1)(c)). Reads of personal data, not only writes, are logged with who,
  what, when, from where; exports and bulk downloads especially. Someone reviews them, or alerts
  exist.
- C4 Log retention (r. 6(1)(e), r. 8(3)). Security and processing logs kept at least one year,
  protected from tampering, access-restricted, then erased. Read the retention in infrastructure
  code (log groups, log buckets, flow logs, audit trails such as a cloud API trail), not only in
  the application: a log group kept for days or weeks fails this. A log bucket that can be destroyed with
  the stack, or has no lifecycle, fails "then erased" or "protected". In multi-tenant products,
  check whether a customer can delete the audit trail through product features (bulk data
  deletion, deleting a project, workspace or account): the vendor's own processing log must
  survive for a year even when the customer's copy is deleted. In force today: the CERT-In
  Directions of April 2022 require ICT system logs (application, access, network, cloud) kept
  for a rolling 180 days within Indian jurisdiction, and clocks synced to NIC or NPL time
  servers or ones traceable to them. A log region outside India, or retention under 180 days,
  is a finding now; under one year is a DPDP finding from 13 May 2027.
- C5 Backups and continuity (r. 6(1)(d)). Backups exist, are encrypted, tested, and follow erasure
  (documented expiry). Production databases have deletion protection.
- C6 No personal data in the wrong places. Application logs, error trackers, analytics events,
  URLs and query strings (bearer tokens in URL paths end up in web-server access logs and
  error logs), agent telemetry that exports prompt content, browser localStorage, client
  bundles, LLM prompts to vendors without a contract, public buckets.
  Source control: test fixtures, seed data, exports, dumps and lookup files (for example an
  ID-to-name map) with real people's data, and `.gitignore` exceptions (`!path`) that force such
  files in. Check git history too, not only the working tree. Real addresses at consumer mail
  domains in seed code, allow-lists and test samples are the most common case.
  One-time tokens (verification, password reset, magic links) in URL query strings reach
  web-server and load-balancer access logs; prefer the URL fragment and a POST. Development
  email transports that log the whole message (links, temporary passwords) when the mail
  provider is not configured must not be the default outside local development. Production
  data in staging, development or CI: database copies, restored backups or seed scripts built
  from production records in non-production environments, where access and logging are weaker,
  need masking or synthetic data instead.
- C7 Untrusted input. Uploads scanned and type-checked; SSRF-safe fetching; injection-safe
  queries; no unsanitised HTML sinks (`dangerouslySetInnerHTML`, `innerHTML`, `v-html`). A
  breach through these is a s. 8(5) failure.
- C8 Browser and client side. Session tokens in httpOnly, Secure, SameSite cookies rather than
  localStorage, or a strict Content-Security-Policy and short-lived tokens. Personal data and
  AI answers cached in localStorage or IndexedDB have an expiry and are cleared at logout and
  before a different user signs in (shared devices). Storage keys and URL paths do not carry
  emails or phone numbers. Permission checks are enforced on the server, not only by hiding
  routes or menus; files under `public/` or `static/` are served to anyone, whatever the app
  hides. Client-built exports (Excel, PDF, CSV made in the browser) still write a server-side
  access record (C3). Browser features that send data to a vendor (speech recognition and
  cloud voices, which reach the browser maker's servers; geolocation; camera and microphone)
  are named in the notice and the processor register (G1). External scripts and fonts load
  from your own origin or with Subresource Integrity; a hot-linked font or script sends every
  visitor's IP address to its host, which makes that host a recipient to disclose. Read the
  Content-Security-Policy's `script-src` and `connect-src`: a tag the policy blocks is dead in
  production (lower severity), but becomes live when someone widens the policy. API keys and
  provider keys kept by client state libraries that persist to localStorage count as tokens in
  web storage.
- C9 Good practice: dependencies and code are checked. A lockfile pins dependency versions;
  dependency vulnerability scanning (Dependabot, `pip-audit`, `npm audit`, OSV) and static
  analysis (SAST) run in CI; container images are scanned. A known-vulnerable library on a
  path that handles personal data turns into a s. 8(5) failure when it is exploited.

## D. Breach readiness (s. 8(6), r. 7)

- D1 Detection. Alerts on unusual access, failed logins, mass export, key misuse.
- D2 Affected-person lookup. Given a time window and a system, can the team list who was
  affected? Needs C3 logs.
- D3 Notification path. A way to message each affected person through their user account or
  registered contact with the five r. 7(1) items (what happened with nature, extent and timing;
  likely consequences; mitigation; what they can do; a contact), and a runbook for the Board:
  the "without delay" intimation with nature, extent, timing, location and likely impact
  (r. 7(2)(a)), and the 72-hour report with its six items (r. 7(2)(b)(i)-(vi): updated detail,
  facts and reasons, mitigation, findings on who caused it, remedial measures, the notices sent),
  including how to ask the Board in writing for more time. In force today and separate: the
  CERT-In report within 6 hours of noticing a reportable incident; the runbook needs both
  clocks, the CERT-In contact and the named point of contact. Usually a document, not code:
  check docs/ and ops runbooks; whether the runbook has been exercised goes under "Needs a
  human". Check
  that the message path does not honour marketing opt-outs: a breach notice sent through the
  bulk-email tool, which skips everyone who unsubscribed from marketing, misses people the law
  requires you to tell. A Data Processor needs the same path to its customers (the fiduciaries),
  with the notice time its contracts promise (see N6).

## E. Retention and erasure (s. 8(7)-(8), 12(3), r. 8)

- E1 Retention period per purpose, documented, with the law that requires any longer retention.
- E2 Enforcement. A scheduled job, TTL or lifecycle rule that erases or anonymises data once the
  purpose ends (application closed and not hired, offer declined, employee exit plus statutory
  period). Data that never gets deleted is the most common finding. List the scheduled jobs
  (cron, task schedulers, cloud schedules) and check which of them erase anything; check that a
  customer-facing retention setting can make retention shorter, not only that a plan or default
  can make it longer. A storage lifecycle rule (S3 expiration and similar) counts from upload or
  last change, not from the decision that ends the purpose: a 90-day rule deletes an active
  case's file on day 90 and keeps a closed one only by chance. Tag objects when the decision is
  made and expire on the tag, or erase from the job that handles the decision.
- E3 Erasure is complete. Deleting a person removes or anonymises rows in every table, files in
  object storage, search indexes, caches, derived data (embeddings, scores, AI summaries), queued
  emails, and data at processors (s. 8(7)(b)). Soft-delete flags alone are not erasure. Caches
  keyed by a content hash (reused model answers, deduplication tables) cannot be found by subject
  and so cannot be erased: flag them. Bucket versioning and backups bring deleted data back unless
  they expire. "Archive" or "hide" in chat, conversation and AI interaction stores (questions,
  answers, feedback, traces) is not erasure; neither is deleting a user row while their audit,
  scope, session and activity rows remain (and are inherited by a re-created account with the
  same email).
  How to check E3 thoroughly:
  - Every table, not only ORM models: tables created by raw SQL in migrations (logs, events,
    rollups, partitions) are the ones deletion code forgets. Compare the schema with the
    deletion code, and make the deletion test compare against the live schema.
  - Data identified by values inside payloads: where the person appears as a user id, session
    id, email or free text inside JSON (events, traces, messages, logs) rather than through a
    foreign key, erasure needs a selector over those values, not only "delete by record id".
  - Other services: when a service keeps its own database (an assistant, a search index, an
    analytics store), account and organisation deletion must reach it, with retry and a
    confirmation record.
  - Agent and chat frameworks: list every store the framework writes (conversations, messages,
    runs, steps, events, tool calls and their results, approvals, memory, checkpoints). Deleting
    a conversation often removes only the conversation tables. Check that delete and retention
    reach every store, and read the framework's housekeeping defaults (retention jobs are often
    off unless configured).
  - Email-keyed leftovers: when a member leaves an organisation that continues, their email can
    remain in invitations, alert recipient lists, send logs and deletion logs.
  - Re-created accounts: check whether the identity key is a random id or the email; list every
    table with an email column; search sign-up, invitation and single-sign-on code for lookups by
    email. Anything found by email is inherited by a new account with the same address.
- E4 Erasure on withdrawal or request triggers the same path. Withdrawing an application (or
  cancelling an order, closing an account) ends that purpose: with consent as the ground it is a
  withdrawal of consent (s. 6(4)); with s. 7(a) the purpose has ended. Either way the E2 clock
  starts, and processing for that purpose stops (s. 6(6)). An explicit "delete my data" is an
  erasure request under s. 12(3) and is handled as one, with its own reply, even when the
  application stays open.
- E5 Exceptions resolved in code. Legal holds, statutory records (tax, PF, labour), and the r. 8(3)
  one-year log store are kept, separated and access-restricted, then erased. Deleting an account
  or organisation that deletes invoices, tax and payment records at once fails this as surely as
  keeping everything forever: move them to a restricted store with their own expiry.
- E6 Third Schedule platforms only (e-commerce or social media with at least 2 crore registered
  users in India, online gaming with at least 50 lakh): erasure three years after the person
  last approached the platform or exercised a right, or after the Rules commenced, whichever is
  latest, with a warning at least 48 hours before (r. 8(1)-(2)). The inactivity clock must
  count both kinds of contact, and data needed only for the person to reach their user account
  or a virtual token (stored value) is excepted.

## F. Data Principal rights (s. 11-14, r. 9, r. 14)

Scope: F2-F4 (access, correction, erasure) are owed for data processed on consent or s. 7(a);
F5 (grievances) and F6 (nomination) are owed to every Data Principal, whatever the ground.
Response time: track every request with a due date no later than 90 days from receipt (r. 14(3)
sets this for grievances; MeitY's PIB note of 17 Nov 2025 reads it as covering access,
correction, updating and erasure too). A request queue with no due date or overdue view is a
Medium finding.

- F1 Request channel published (r. 14(1)): how to make a request, and which identifier
  (username, account number, registered email or phone) is needed to identify the person.
- F2 Access (s. 11): can the system produce, for one person, a summary of their data and
  processing, and the list of processors and fiduciaries it was shared with? The disclosure log
  behind it must be able to hold lawful disclosures that are withheld from the person: sharing
  with an authorised fiduciary at its written request for offences or cyber incidents
  (s. 11(2)), and Government information calls with a non-disclosure direction (s. 36, r. 23(2)).
- F3 Correction and updating (s. 12(2)) by the person or on request, with audit.
- F4 Erasure on request (s. 12(3)) wired to E3.
- F5 Grievances (s. 8(10), s. 13, r. 14(3)): a channel, a tracked queue, a published response
  period of at most 90 days, and a statement that the person may complain to the Data Protection
  Board. Each of these is a separate element: a support email address alone meets none of them.
- F6 Nomination (s. 14, r. 14(4)): a way for any Data Principal to name one or more people who
  can act for them on death or incapacity, and for the nominee to act. Most relevant where the
  product holds long-lived accounts.
- F7 Contact published (s. 8(9), r. 9): DPO or a responsible person on the site or app, and in
  every rights response. "Prominently" includes the signed-in app, not only the marketing site:
  check that the app's privacy link works.

## G. Processors and transfers (s. 8(2), 16, r. 6(1)(f), r. 15)

- G1 Processor register. Every external service that receives personal data: email and SMS,
  WhatsApp, cloud storage, OCR, e-signature, calendar, LLM APIs, observability, analytics,
  background verification. Find them in dependencies, environment variables, HTTP clients, SDK
  imports, chat and incident webhooks, captcha, fonts and email images. A service called with the
  customer's own key (bring-your-own-key model calls, the customer's own storage) is the
  customer's processor, not yours: record it, but do not report it as an undisclosed processor.
- G2 Contract and minimisation per processor. A signed agreement with security terms exists for
  each processor (r. 6(1)(f)); whether it is signed is a "Needs a human" question, never assumed
  from a vendor's public terms. Only the fields needed are sent; LLM prompts redact
  what the model does not need; zero-retention or no-training terms where offered. Check that
  redaction runs on every path that sends content out, and that a tool or prompt description
  claiming "redacted content" matches the code.
- G3 Location. Where each processor stores data; any sectoral localisation rule (s. 16(2)), and
  for a Significant Data Fiduciary any data the Government specifies, with its traffic data
  (r. 13(4)). There is no approved-country list: check no transfer goes to a country the
  Government restricts (none notified yet). The transfer terms for each country are a "Needs a
  human" question.
  Compare the region in infrastructure code with the region in deploy workflows and task
  definitions; they often differ, and the published residency statement must match what runs.
- G4 Erasure and withdrawal reach processors (s. 6(6), 8(7)(b)).

## H. Accuracy and automated decisions (s. 8(3))

- H1 Decisions about people (screening, scoring, rejection, credit, fraud) use complete and
  accurate data, keep the inputs and reasons, and let a person review or correct. AI output that
  decides is checked by code or a human.
- H2 Data disclosed to another fiduciary (references, background checks, government portals) is
  checked for accuracy first.

## I. Children and guardians (s. 9, r. 10-12)

- I1 Does the product collect date of birth, school, or serve under-18s? If adult-only, is there
  an age check at collection and handling of under-18 entries? Check the age the privacy notice
  states: 13 or 16 (carried over from other laws) is wrong under DPDP, where a child is anyone
  under 18 (s. 2(f)). Events, contests and student programmes bring minors to adult products.
- I2 If children are users: verifiable parental consent (r. 10), with the parent checked as an
  identifiable adult against identity and age details already held, details the parent
  provides and the fiduciary checks and records, or a virtual token from an authorised entity
  (DigiLocker); a bare self-declaration checkbox is not verification. No tracking, behavioural
  monitoring or targeted ads (s. 9(3)); Fourth Schedule exemptions documented.
- I3 Guardian flows for persons with disability verify the appointment (r. 11).

## J. Tracking, cookies and SDKs (s. 6, 9(3))

- J1 Analytics, ads, session replay and marketing pixels load only after consent; essential
  cookies are documented. Advertising and conversion tags are a separate purpose from analytics:
  a notice that mentions only "aggregate analytics" does not cover them. Look for tags injected
  by hand (a script element added in code, `gtag`, `dataLayer`, measurement or conversion ids),
  not only for analytics packages, and for conversion events fired at sign-up.
- J2 No tracking on pages children use.

## K. Employment-specific (s. 7(i))

- K1 Employee data processed under s. 7(i) is limited to employment and protecting the employer;
  reuse for marketing or unrelated analytics needs another ground.
- K2 Monitoring of staff (email, location, screens) is proportionate and disclosed. This
  includes usage telemetry of internal tools: per-user page views, click events, and the
  questions staff type into AI assistants, kept with their identity. Disclose it, limit who can
  read it, and set a retention period.
- K3 Candidates are not yet employees: their data rests on consent or s. 7(a) for the role they
  applied to. Keeping them in a talent pool, matching them to other roles, sharing with agencies,
  or importing old CVs needs a notice and a ground. Referred applicants (an employee, agency or
  campus partner submits the résumé) never gave their data themselves, so s. 7(a) does not
  cover them: send a notice and ask for consent at first contact, hold AI reading and sharing
  until they respond, and erase after a set period if they do not (B9).
- K4 Exit: employee records kept for statutory periods are separated from data that should be
  erased at exit (photos, emergency contacts, family details after benefits end).
- K5 Rights scope for staff: access, correction and erasure (s. 11-12) do not attach to pure
  s. 7(i) processing, but grievance redressal (s. 13) and nomination (s. 14) do. An employee
  portal still needs a grievance channel.

## L. Governance artifacts (s. 8(4), 10, r. 13)

- L1 A privacy notice, retention schedule, processor register, breach runbook and rights-request
  procedure exist in the repo or are referenced from it.
- L2 If the fiduciary is, or may be notified as, a Significant Data Fiduciary (factors in
  s. 10(1): volume and sensitivity of data, risk to rights, sovereignty, elections, State
  security, public order): annual DPIA and audit with a report to the Board, a DPO in India,
  algorithmic due diligence, data localisation if specified (r. 13). For everyone else a DPIA is
  good practice, not a duty: ask under "Needs a human" whether one exists for high-risk
  processing (children, identity documents, automated decisions), and do not cite it as a breach.
- L3 Consent Manager integration or build (s. 6(7)-(9), r. 4, First Schedule; from 13 Nov 2026).
  A fiduciary that accepts consent through a registered Consent Manager records the Consent
  Manager's consent artefact and honours withdrawals it relays. A product that is a Consent
  Manager: data passes through it unreadable to it (end-to-end encryption or pass-through); a
  record of consents given, denied and withdrawn, of notices and of sharing, viewable by the
  person and exportable machine-readable, kept at least seven years; no sub-contracting of its
  obligations; and the company conditions (incorporated in India, net worth of at least INR 2
  crore, independent certification) go under "Needs a human".
- L4 Today, until 13 May 2027 (IT Act s. 43A, SPDI Rules 2011): for sensitive personal data, a
  published privacy policy (r. 4), written consent at collection (r. 5(1)), a named grievance
  officer who resolves grievances within one month (r. 5(9)), and consent before disclosure
  (r. 6). Report gaps as "in breach today".

## M. AI agents, LLM features and analytics over personal data (s. 4, 6, 8(2), 8(5), 8(7))

Applies when a model, agent or natural-language query feature reads, writes or logs personal
data, whether the model is hosted or runs locally.

- M1 What the AI can reach. The data an agent or text-to-SQL feature can query is limited by the
  database (column-level grants or views without contact and identity columns, read-only role),
  not only by an application guard or prompt. Row scope is enforced per user. Answers that name
  people are filtered by the asker's permissions.
- M2 Aggregates that identify. Counts, sums and averages over small groups (one person in a
  team, a site or a grade) reveal individual data such as sick leave or pay: suppress groups
  below a minimum size the fiduciary decides. This matters only for readers who cannot already
  open the rows: an HR administrator who can read every record learns nothing new from a
  count, while a manager's dashboard or an AI answer to someone with narrower row access does.
  "Anonymous" answers (surveys, exit interviews, feedback) can be re-linked to people through
  shared exact timestamps, sequence numbers or a small group: store them without exact times or
  user-linked identifiers, or treat them as personal data.
- M3 AI interaction logs. Questions, answers, feedback, failure logs and conversation history
  are personal data of the asker and of anyone named in them. They have a stated purpose, a
  retention period, and an erasure path (E3). Reusing them to train or evaluate models is a new
  purpose (A3) and needs its own ground and notice; filter people's identifiers out first.
  The stores below the conversation (runs, steps, tool executions and their results, approvals,
  memory) hold the same content: delete and retention must reach them (E3), and the agent
  framework's housekeeping must be switched on. Problem reports or support bundles copied out "so
  they survive deletion" need their own retention and erasure. Three leaks recur: redaction that
  keeps the raw text or a reversible map so masked values can be restored (the map is personal
  data with the same retention and erasure); conversation titles made from the first line of
  the first question (personal data copied into lists, logs and traces); and deleting a
  conversation without deleting its runs, steps and tool results in the framework's own tables.
- M4 Tracing and observability. Agent and LLM tracing (spans, prompt and completion capture,
  user ids on spans, conversation titles) sends content to a processor. Check the setting in
  production configuration and deploy templates, not only in examples, and check the defaults
  of the installed SDK, which may export identifiers even when "content" is off. First check
  that the installed SDK is the version the lockfile pins: a stale local virtual environment can
  hold an older major version with different defaults. Read the defaults of the pinned version
  (its package source or changelog), not of whatever happens to be installed. When the product
  itself is a processor, its own AI feature's telemetry can copy customer data into the vendor's
  own account: that copy escapes the customer's deletion and is a purpose of the vendor's (N7).
- M5 Model providers. If configuration can switch a feature to a hosted model, production
  refuses providers that are not in the processor register, or the switch is documented as a
  processing change. Prompts carry only what the task needs (G2); earlier answers in a
  conversation can carry other people's data into the prompt.
- M6 Memory and vector stores (s. 8(5), 8(7), 12(3)). Agent memory, long-term user profiles,
  embeddings and the metadata stored beside them (source text, user ids, document titles) are
  personal data. Each store is scoped per user and per tenant at query time (a retrieval filter
  that defaults to "all tenants" or trusts a client-supplied tenant id is a C2 finding), has a
  retention period, and is reached by erasure: deleting a document or a person removes its
  vectors and metadata, not only the source row (E3). Re-embedding jobs and caches of retrieved
  chunks count as copies.
- M7 Tool permissions and human approval (s. 8(5)). Each tool an agent can call reaches only the
  data its task needs, with the asking user's permissions, not a service account's (M1 for
  queries; the same for file, email, CRM and HTTP tools). Actions with effects on people
  (sending messages, changing or deleting records, exporting data, making decisions about
  someone) need a human approval step that cannot be skipped by the model's own output, and are
  logged with who approved them (C3, H1).
- M8 Data passed between agents and services. Sub-agents, tool calls and agent-to-agent messages
  carry only what the next step needs: a full conversation or user profile forwarded to every
  sub-agent or external tool spreads personal data to stores and processors the inventory does
  not list (A1, G1). Check what each hand-off sends, where the receiver logs or keeps it, and
  that erasure reaches it (E3). Routing between models or providers by cost or load is a change
  of processor and often of country (M5, G3).

## N. When you are a Data Processor (s. 8(1), 8(2), 8(5)-(8), r. 6(1)(f))

Applies to any activity where the product processes personal data on a customer's behalf (A2):
B2B software holding its customers' end users' data, hosted platforms and APIs, outsourced
operations. The customer is the Data Fiduciary and answers to the Board
and to its data principals, and is responsible for what its processor does (s. 8(1)). It can
meet its own duties only with the tools and contract terms the processor gives it, so missing
tools are findings against the product even though the statutory duty is the customer's.

- N1 Erase on instruction, by person. The customer can erase one data principal's data across
  every store (records, payload JSON, logs, derived data, copies made for evaluation or
  debugging), selected by the identifiers it holds (user id, session id, email, attribute
  value), with a deletion record. Whole-tenant deletion or waiting for retention is not enough
  (s. 8(7)(b), s. 12(3) through the customer).
- N2 Customer-set retention. The customer can set a retention period shorter than the product's
  plan or default, and the purge job honours it; legal hold can be set by the customer, not only
  by the vendor's staff.
- N3 Export. The customer can export one person's data (or bulk data with a filter) to answer
  that person's access request (s. 11). Good practice: at contract end the customer can export
  all of its data in a usable format, and the vendor erases it, backups included, on a stated
  date, and confirms in writing.
- N4 Sub-processors. A published list of every sub-processor that receives customer data
  (including the product's own AI features, chat or incident webhooks, support tools), with
  purpose, data and region. Customers can switch off optional features that send their data to
  a further processor (for example an AI assistant reading their records), and the default for a
  new optional sub-processor is off.
- N5 Minimisation tools. Where the product collects free text from customer systems (client
  libraries, integrations, uploads, connectors), it offers a way to collect only what is needed
  and to redact personal data before it leaves the customer's system, documented accurately (B10). Redaction
  covers Indian identifiers (C1).
- N6 Breach notice to customers. The product can tell which customers were affected by an
  incident (C3, D2) and notify them within the time the contract sets, so they can meet r. 7.
- N7 No reuse for the processor's own purposes. Customer data is not used for the vendor's own
  product improvement, model training or evaluation, debugging of its own features, marketing,
  demos or cross-customer analytics unless the contract allows it; terms that let the vendor use
  customer content "to improve the service" make the vendor a fiduciary for that purpose, with
  no ground of its own (s. 4, 7). Look for telemetry of the product's own AI features that
  includes customer content, support bundles, and internal reports built from
  customer data.
- N8 Staff access. Reads of customer data by the vendor's own staff (support consoles,
  super-admin views, debug-pack viewers) are logged (C3) and disclosed in the contract.

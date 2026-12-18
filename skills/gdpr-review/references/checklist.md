# GDPR code review checklist

Each check has an ID (cite it in findings), the provision, what compliant code looks like and where
to look. "Evidence" means a file and line you have read, not a filename match. A check you could not
settle from code goes to "Needs a human" with the question to ask.

Citations: "Art." is the GDPR (Regulation (EU) 2016/679); "ePD" is the ePrivacy Directive
2002/58/EC as amended, applied through each Member State's law; case numbers are CJEU judgments.
The IDs follow the same A-N scheme as this repository's other review skills, so the scanner's
leads point at the right check.

Severity guide (risk to people x likelihood x data sensitivity; the fine tier is context, not
the scale):
- Critical: personal data reachable without authorisation; a security or breach-notification
  gap on special-category data (Art. 9), criminal-offence data (Art. 10), financial or
  identity-document data, or children's data.
- High: no lawful basis or no notice for a whole purpose; no erasure path at all; tracking that
  runs before consent; transfers outside the EEA with no transfer tool; solely automated
  decisions with significant effects and no human review; a processor receiving data with no
  record of it.
- Medium: a right that works only by manual effort; retention defined but not enforced; logs
  without review; a notice missing an Art. 13 element.
- Low: documentation, wording, and gaps already mitigated elsewhere.

The fine tiers differ from the risk order: Art. 83(5) (up to EUR 20 million or 4% of worldwide
annual turnover) covers the principles, lawful basis, consent, special categories, rights and
transfers; Art. 83(4) (EUR 10 million or 2%) covers children's consent, privacy by design,
processors, records, security, breach notification, DPIAs and DPOs. Say which tier a finding
sits in only when the reader asks about exposure.

Each check is either a legal duty (it cites an article) or marked "Good practice": a control the
law does not name but that makes a duty easier to meet or prove. Report a missing good practice
at most as Low unless it causes a real gap in a legal duty; never cite it as an infringement.

Where a duty depends on Member State law (the age in Art. 8, employment rules under Art. 88,
national conditions for health, genetic and biometric data under Art. 9(4), cookie rules under
the ePD as each country enacted it), say "depends on Member State law", name the Member States
the product serves if known, and put the question under "Needs a human".

Rules on top of the guide:
- Real personal data committed to source control (fixtures, exports, dumps, name maps) is High,
  and Critical when it is special-category data. Every clone, CI runner and deploy bundle holds a
  copy, and git history cannot be erased per person. State how many people, whose data
  (customers, staff, one insider) and whether the repository is private. A single non-sensitive
  address of an insider in a private repository may be Medium; say why.
- When severity depends on configuration you cannot see (an environment variable, a host
  setting), rate the finding as the code stands and say what makes it worse: "High; Critical if
  `X` is unset in production". Put the configuration question under "Needs a human". The same
  form works when severity depends on how customers use the product: "High; Critical if
  customers store health data in this field".
- A processor often cannot know how sensitive its customers' data is. Grade on the code as High
  and say what would make it Critical; do not assume the data is harmless.
- For data a processor holds for customers, "erasure only by deleting the whole account,
  workspace or tenant" counts as no erasure path for the people in that data (High), because
  the controller cannot act on one person's request.
- Rights: no channel at all (F1) is High, because no right can be exercised. A channel exists
  but a right is answered only by manual work (an engineer runs queries) is Medium, provided the
  one-month deadline can still be met. A right that cannot be met even manually (data that
  cannot be found by person, E3) takes the severity of that gap.
- Breach readiness: a missing runbook (D3) is Medium when the system can already find who was
  affected (D2) and message them; High when it cannot; Critical when it cannot and the data is
  special-category or financial.

## A. Inventory, roles and purposes (Art. 4, 5(1)(b), 6, 24, 26, 28)

- A1 Personal data inventory. List every table, column, file store, queue payload, cache, log and
  third-party payload holding personal data, including online identifiers (IP addresses, device
  and advertising ids, cookie ids: Art. 4(1), recital 30; Breyer C-582/14). Look at ORM models,
  migrations, schema files, upload handlers, object-store keys, search indexes, analytics events,
  LLM prompts. Mark special-category data (Art. 9(1): health, biometric data used to identify,
  genetic, racial or ethnic origin, political opinions, religious or philosophical beliefs,
  trade-union membership, sex life or sexual orientation) and criminal-offence data (Art. 10).
  Good practice: data-class tags in the schema so masking, export and erasure code can find
  them.
- A2 Role per activity. Controller (decides purposes and means, Art. 4(7)), processor (acts on a
  controller's documented instructions, Art. 4(8), 28), or joint controller (decides purposes and
  means together with another, Art. 26). A B2B SaaS is usually its customer's processor for the
  customer's data and a controller for its own account, billing, security and product-analytics
  data. A processor that uses customer data for its own purposes becomes a controller for that
  use (Art. 28(10)). When any activity is processor work, also go through section N.
- A3 Purpose and lawful basis register. Each purpose has one Art. 6(1) basis chosen before
  processing starts: consent, contract, legal obligation, vital interests, public task or
  legitimate interests. Further use for a new purpose (model training, analytics, marketing,
  a talent pool) needs a compatibility assessment (Art. 6(4)) or its own basis. Swapping basis
  after the fact (relying on legitimate interests when consent is withdrawn) is a finding.

## B. Transparency, lawful basis and consent (Art. 5(1)(a), 6, 7, 9, 12-14; ePD Art. 13)

- B1 Notice at collection (Art. 13). Every form, upload, import, sign-up and API that collects
  personal data from the person gives, at the time of collection: controller identity and
  contact; DPO contact if any; purposes and lawful basis per purpose; the legitimate interests
  relied on; recipients; transfers outside the EEA and the safeguard; retention period or its
  criteria; the rights (access, rectification, erasure, restriction, objection, portability);
  the right to withdraw consent; the right to complain to a supervisory authority; whether
  providing the data is required and what happens if not; automated decisions with meaningful
  information about the logic (Art. 13(2)(f)). Layered notices are fine: a short notice at the
  form that links to the full one. Check the signed-in app, not only the marketing site.
- B2 Valid consent where consent is the basis (Art. 4(11), 7). Freely given, specific, informed,
  unambiguous, by a clear affirmative act: an unticked box or explicit action per purpose.
  Pre-ticked boxes, silence and "by continuing you agree" are not consent (Planet49 C-673/17).
  Consent to a purpose the service does not need cannot be made a condition of the service
  (Art. 7(4)). Profiling, personalisation and recommendations built from behaviour are a purpose
  of their own. The pre-ticked box often hides in the data layer: a consent, opt-in, marketing or
  `*_emails_enabled` column whose ORM or migration default is true; account paths that never ask
  (invitations, single sign-on, admin-created and bulk-imported accounts) and so keep the
  default; server code that sets a consent flag itself. A flag nobody chose is not consent.
- B3 Proof of consent (Art. 7(1)). A stored record: subject, notice or consent text version
  (text or hash), purposes, timestamp, channel, and how consent was given; append-only, and
  withdrawals recorded the same way.
- B4 Notice and consent versioning. A changed notice gets a new version; material changes to
  purposes are told to people before the new processing; consent obtained under an old text
  does not cover a new purpose.
- B5 Withdrawal as easy as giving (Art. 7(3)). If consent was one click, withdrawal is a
  self-service link or toggle, not an email to support. Withdrawal stops processing in the app
  and at processors: jobs, scheduled emails, syncs, model pipelines, ad audiences.
- B6 Clear and plain language (Art. 12(1)). Notices and consent requests are concise,
  intelligible and in the language of the audience; a consent request is clearly
  distinguishable from other matters (Art. 7(2)). Usually a "Needs a human" item: which
  languages the users need.
- B7 Existing data and consent backfills. A migration, import or script that sets consent or
  opt-in to true for existing rows creates no consent (B2, B3). Data imported from old systems,
  mailing lists or acquisitions needs its own basis and, where collected from others, an
  Art. 14 notice (B9).
- B8 Data minimisation and defaults (Art. 5(1)(c), 25(2)). Required fields only what the purpose
  needs; flag mandatory fields such as date of birth, gender, photo, nationality or national id
  where the purpose does not need them. Flag columns collected and stored but never read, and raw
  upstream payloads (`raw`, `raw_payload` JSON blobs) kept whole when a few fields are used. By
  default, profiles and content are not public (Art. 25(2)).
- B9 Data not collected from the person (Art. 14). Records created by colleagues, agencies,
  referrers, imports, enrichment services, scraping or bought lists: the person gets a notice
  (with the categories and the source) within a reasonable period and at the latest within one
  month, or at first contact, or before disclosure to another recipient (Art. 14(3)). Invitations
  are the common case in business software: the invitation email and the accept screen are the
  first chance. The Art. 14(5)(b) disproportionate-effort exception is narrow: a "Needs a human"
  question, never assumed.
- B10 Promises match code (Art. 5(1)(a), 5(2)). Every promise in a notice, consent text, UI,
  trust page or developer documentation ("deleted within 30 days", "anonymised", "EU hosting
  only", "never used for training", "redacted by default") is checked against the code and the
  deployed configuration. A promise the code does not keep is a finding of its own.
- B11 Transactional messages stay transactional. Marketing by email or SMS needs prior consent
  (ePD Art. 13(1)), except the soft opt-in for a controller's existing customers about its own
  similar products, with an opt-out offered at collection and in every message (ePD Art. 13(2));
  rules for business addresses vary by Member State. A promotional line added to a receipt or
  account email turns it into marketing. Objection to direct marketing is absolute (Art. 21(2),
  (3)). Breach and rights messages never carry promotion and never honour marketing opt-outs.
- B12 Special-category and criminal data (Art. 9, 10). Processing of Art. 9(1) data needs an
  Art. 6 basis and an Art. 9(2) condition (explicit consent, employment and social-security law,
  health or social care, and the others listed). Inferring a special category (health from
  purchases, orientation from behaviour, ethnicity from photos) is processing that category.
  Criminal-offence data needs official authority or Member State law (Art. 10): background
  checks are a "Needs a human" item.
- B13 Contract and legitimate interests are tested, not assumed. Contract (Art. 6(1)(b)) covers
  only what is objectively necessary to perform the contract with that person: personalised
  advertising and product analytics usually are not (Meta Platforms C-252/21). Legitimate
  interests (Art. 6(1)(f)) need a documented three-part test: a legitimate interest, necessity,
  and a balancing against the person's interests and reasonable expectations; and an objection
  route (Art. 21(1)). Ask under "Needs a human" for the assessment when the code relies on it.

## C. Security of processing (Art. 5(1)(f), 25, 32)

- C1 Encryption, pseudonymisation and masking (Art. 32(1)(a)). TLS everywhere; database and
  object storage encrypted at rest; field-level encryption or tokenisation for identity numbers,
  bank details and special-category data; secrets not in code or plain configuration. Database
  passwords and encryption keys passed as plain container environment values are readable by
  anyone who can describe the task, and kept in every revision and in infrastructure state; use
  the platform's secret store. Where the product redacts or masks free text (prompts, notes,
  logs), check it recognises the identifiers its users have: email addresses, international phone
  numbers, IBANs and national identity numbers of the Member States served, not only US formats;
  and whether it is on by default. Pseudonymised data is still personal data for whoever can
  re-link it (Art. 4(5), recital 26). Good practice: keys from a KMS or secrets manager, with
  rotation.
- C2 Access control (Art. 32(1)(b), 25(2)). Every endpoint that returns personal data checks
  authentication and authorisation scoped to the record (no IDOR: reading another person's
  record by changing an id). Public token links: random, hashed at rest, expiring, scoped to one
  record and one purpose. Watch for scope helpers whose default is "no narrowing" for roles
  nobody thought about, and unauthenticated forms that update a record found by email. Two
  recurring patterns: two kinds of session or token signed with the same key where a handler
  checks the signature but not the token's type; and a shared default password with guessable
  usernames. Single sign-on: issuer, audience and tenant validated (no multi-tenant default, no
  `verify_iss` or `verify_aud` turned off), required settings fail closed at start-up, accounts
  created at first sign-in get no data access until a person grants it. Three common forms of
  the first-sign-in gap: join by email domain without admin approval; pre-account takeover (an
  existing password account reused at first identity-provider sign-in); write-only or webhook
  keys that can read data back. Database isolation: row-level security that passes every row
  when no tenant is set, or application roles that own the tables, is not a control. Good
  practice: privileged access (production shells, admin consoles, support impersonation) granted
  per person, time-limited and logged.
- C3 Access logging (Art. 32(1)(b), 5(2)). Reads of personal data, not only writes, are logged
  with who, what, when and from where, especially exports and bulk downloads; someone reviews
  them or alerts exist. Logs are how a controller shows who saw what after a breach (Art. 33(3),
  33(5)).
- C4 Log retention and protection (Art. 5(1)(e), 32). Logs hold personal data (IP addresses,
  user ids, request content), so they need a documented retention period, protection from
  tampering and restricted access, then erasure. Read the retention in infrastructure code (log
  groups, log buckets, audit trails), not only in the application. No retention set means kept
  forever, which fails storage limitation. A set period with no documented reason (no retention
  schedule entry, no legal requirement) is a Medium finding: ask what the logs are kept for and
  for how long that purpose needs them. The GDPR names no period: the French authority's 2021 recommendation on
  logging suggests 6 to 12 months for security logs, as an example of good practice. Sector or
  national law may require longer (financial services, telecoms): a "Needs a human" item. In
  multi-tenant products, check whether a customer can delete the vendor's own security log
  through product features.
- C5 Backups and resilience (Art. 32(1)(b), (c)). Backups exist, are encrypted and tested, and
  can restore availability in a timely manner; they expire on a documented schedule so erased
  data does not live on indefinitely (E3). Production databases have deletion protection.
- C6 No personal data in the wrong places. Application logs, error trackers, analytics events,
  URLs and query strings (tokens in URLs reach web-server and load-balancer logs), agent
  telemetry exporting prompt content, browser storage, client bundles, LLM prompts to vendors
  without a contract, public buckets. Source control: fixtures, seed data, exports, dumps and
  lookup files with real people's data, and `.gitignore` exceptions (`!path`) that force them in;
  check git history too. Real addresses at consumer mail domains in seed code and tests are the
  most common case. One-time tokens (verification, reset, magic links) belong in the URL
  fragment or a POST. Production data copied into staging, development or CI needs masking or
  synthetic data.
- C7 Untrusted input. Uploads scanned and type-checked; SSRF-safe fetching; injection-safe
  queries; no unsanitised HTML sinks (`dangerouslySetInnerHTML`, `innerHTML`, `v-html`).
- C8 Browser and client side. Session tokens in httpOnly, Secure, SameSite cookies rather than
  localStorage, or a strict Content-Security-Policy and short-lived tokens. Personal data and AI
  answers cached in browser storage expire and are cleared at logout. Storage keys and URL paths
  do not carry emails. Permission checks run on the server; files under `public/` or `static/`
  are served to anyone. External scripts and fonts load from your own origin or with Subresource
  Integrity: a hot-linked font or script sends every visitor's IP address to its host, which
  makes that host a recipient (a German regional court awarded a visitor damages for hot-linked
  Google Fonts: LG München I, 3 O 17493/20, 20 January 2022; treat the host as a G1 recipient to
  disclose and minimise). Read the CSP's `script-src` and `connect-src`.
- C9 Testing and dependencies (Art. 32(1)(d)). A process for regularly testing and evaluating
  the security measures exists: a lockfile pins versions; dependency scanning and static analysis
  run in CI; images are scanned; penetration tests or reviews are scheduled. Which of these
  exist is code; whether they run and are acted on is a "Needs a human" item.

## D. Breach readiness (Art. 33, 34)

- D1 Detection. Alerts on unusual access, failed logins, mass export, key misuse. The 72-hour
  clock runs from when the controller becomes aware, so detection speed matters.
- D2 Affected-person lookup. Given a time window and a system, can the team list who was
  affected and which data categories? Needs C3 logs. Art. 33(3)(a) asks for the approximate
  number of people and records.
- D3 Notification path and runbook. To the lead supervisory authority without undue delay and,
  where feasible, within 72 hours of becoming aware, unless the breach is unlikely to result in a
  risk (Art. 33(1)), with the Art. 33(3) content: nature, categories and approximate numbers of
  people and records; the DPO or contact; likely consequences; measures taken or proposed; in
  phases if not all is known (Art. 33(4)), with reasons for any delay. To the people affected
  without undue delay when the risk is high (Art. 34(1)), in clear and plain language with at
  least the Art. 33(3)(b)-(d) items; not needed if the data was unintelligible (encrypted with an
  uncompromised key), later measures removed the high risk, or individual messages would need
  disproportionate effort, in which case a public communication (Art. 34(3)). The message path
  must not honour marketing opt-outs. Usually a document: check docs/ and runbooks; whether it
  was exercised goes under "Needs a human". Sector regimes (NIS2 for essential and important
  entities, DORA for financial entities) add shorter, separate reports: ask whether they apply.
- D4 Breach register (Art. 33(5)). Every personal data breach is documented, including the ones
  not notified: facts, effects, remedial action, and the reasoning for not notifying. A ticket
  type or template counts.

## E. Retention and erasure (Art. 5(1)(e), 17, 19)

- E1 Retention period per purpose, documented (also required in the notice, Art. 13(2)(a), and
  the records, Art. 30(1)(f)), with the law that requires any longer retention (tax, accounting,
  employment, anti-money-laundering: Member State law, a "Needs a human" item).
- E2 Enforcement. A scheduled job, TTL or lifecycle rule that erases or anonymises data once the
  purpose ends (account closed, application rejected, trial expired, contract ended plus
  statutory period). Data that never gets deleted is the most common finding. List the scheduled
  jobs and check which erase anything; check that a customer-facing retention setting can make
  retention shorter. A storage lifecycle rule counts from upload, not from the decision that ends
  the purpose: tag objects at the decision and expire on the tag, or erase from the job that
  handles the decision.
- E3 Erasure is complete. Deleting a person removes or anonymises rows in every table, files in
  object storage, search indexes, caches, derived data (embeddings, scores, AI summaries), queued
  emails, and data at processors. Soft-delete flags alone are not erasure. Caches keyed by a
  content hash cannot be found by person: flag them. Backups and bucket versioning bring data
  back unless they expire; where immediate deletion from backups is impractical, keep data
  beyond use and let the backup expire on schedule, and say so in the notice. "Archive" or
  "hide" in chat and AI stores is not erasure; neither is deleting a user row while audit,
  session and activity rows remain (and are inherited by a re-created account with the same
  email). How to check thoroughly:
  - Every table, not only ORM models: tables created by raw SQL in migrations are the ones
    deletion code forgets. Make the deletion test compare against the live schema.
  - Data identified by values inside payloads (user id, email or free text inside JSON events,
    traces, messages) needs a selector over those values, not only "delete by record id".
  - Other services with their own databases (assistant, search, analytics) must receive the
    deletion, with retry and a confirmation record.
  - Agent and chat frameworks: every store the framework writes (runs, steps, tool calls and
    results, memory, checkpoints), and its housekeeping defaults.
  - Email-keyed leftovers (invitations, alert recipients, send logs) and re-created accounts that
    inherit rows found by email.
- E4 Erasure requests and withdrawal use the same path. An erasure request (Art. 17(1)): data no
  longer needed, consent withdrawn with no other basis, a successful objection, unlawful
  processing, a legal obligation, or data collected from a child for an online service. Each
  triggers E3 and an answer within the Art. 12(3) deadline.
- E5 Exceptions resolved in code (Art. 17(3)). Legal obligations (invoices, tax records), legal
  claims and legal holds are kept, separated and access-restricted, then erased when their own
  period ends. Deleting an account that deletes invoices fails this as surely as keeping
  everything forever.
- E6 Recipients told (Art. 19, 17(2)). Rectification, erasure and restriction are passed on to
  every recipient the data was disclosed to (processors, integrations, other controllers)
  unless impossible or disproportionate, and the person can learn who they were. Where the
  controller made the data public, it takes reasonable steps to inform others processing it
  (Art. 17(2)).

## F. Data subject rights (Art. 12, 15-22)

Deadline: without undue delay and within one month of receipt, extendable by two further months
for complex or numerous requests if the person is told within the first month with reasons
(Art. 12(3)); free of charge unless manifestly unfounded or excessive (Art. 12(5)). A request
queue with no due date or overdue view is a Medium finding.

- F1 Request channel and identity (Art. 12(2), 12(6)). A published way to make requests, in the
  channels the service uses (a signed-in user should not need to post a letter). Identity checks
  proportionate: a signed-in session is usually enough; demanding a passport copy from a
  signed-in user is excessive. Refusals and extensions give reasons and the right to complain
  (Art. 12(4)).
- F2 Access (Art. 15). For one person: confirmation, a copy of the data (a faithful and
  intelligible reproduction, C-487/21), purposes, categories, recipients, retention, source, the
  existence of automated decisions with meaningful information about the logic (Dun & Bradstreet
  Austria C-203/22), and transfer safeguards. Data about other people in the copy (messages,
  notes) is handled under Art. 15(4).
- F3 Rectification (Art. 16) by the person or on request, with audit, passed on to recipients
  (E6).
- F4 Erasure on request (Art. 17) wired to E3, with the E5 exceptions explained in the reply.
- F5 Restriction (Art. 18). A way to mark a person's data as restricted (accuracy contested,
  objection pending, kept only for legal claims) so it is stored but not otherwise used: jobs,
  emails, models and exports skip it.
- F6 Portability (Art. 20). For data the person provided (including observed activity data) and
  processed on consent or contract by automated means: an export in a structured, commonly used,
  machine-readable format (JSON or CSV, not a PDF), and direct transmission to another controller
  where technically feasible. Inferred data is not covered.
- F7 Objection (Art. 21). Processing on legitimate interests or public task stops on objection
  unless compelling grounds are shown; direct marketing and profiling for it stop always. The
  right is presented clearly and separately at the latest at first communication (Art. 21(4)).
  Code: an objection flag that marketing, profiling and analytics jobs honour.
- F8 Contacts published (Art. 13(1)(a)-(b), 37(7), 77). Controller contact, the DPO's contact
  where there is one (L3), the EU representative where required (L4), and the right to complain
  to a supervisory authority, in the notice and in every rights response. Check the signed-in
  app's privacy link works.

## G. Processors, recipients and transfers (Art. 26, 28, 44-49)

- G1 Recipient and processor register. Every external service that receives personal data:
  email and SMS, storage, OCR, e-signature, calendars, LLM APIs, speech, observability,
  analytics, payments, identity providers, captcha, fonts, chat and incident webhooks,
  background checks. Find them in dependencies, environment variables, HTTP clients, SDK imports
  and front-end tags. A service called with the customer's own key (bring-your-own-key model
  calls) is the customer's processor: record it, do not report it as undisclosed.
- G2 Processor contract and minimisation per processor (Art. 28(3)). A data processing agreement
  with the Art. 28(3) terms exists for each processor; whether it is signed is a "Needs a human"
  question, never assumed from a vendor's public terms. Only the fields needed are sent; LLM
  prompts redact what the model does not need; no-training and zero-retention options where
  offered. Check redaction runs on every path that sends content out, and that a tool or prompt
  description claiming "redacted content" matches the code.
- G3 Transfers outside the EEA (Chapter V). A transfer is any disclosure or making available to
  an importer in a third country, including remote access by support staff or a vendor abroad.
  Each needs a tool: an adequacy decision (Art. 45; check the Commission's current list, and for
  the United States whether the importer is certified under the EU-US Data Privacy Framework);
  or appropriate safeguards (Art. 46: the 2021 standard contractual clauses, Decision (EU)
  2021/914, or binding corporate rules) with a transfer impact assessment and supplementary
  measures where the destination's law requires them (Schrems II, C-311/18); or a narrow
  Art. 49 derogation for occasional transfers. India, for example, has no adequacy decision.
  There is no general GDPR rule that data must stay in the EU: do not report foreign hosting
  as an infringement by itself. Compare regions in infrastructure code, deploy workflows and
  vendor settings with the residency statement (B10); log, backup and model-provider regions
  count. Which tool covers each flow is a "Needs a human" item.
- G4 Erasure, rectification, restriction and withdrawal reach processors and recipients (E6,
  Art. 28(3)(g)).
- G5 Joint controllers (Art. 26). Embedded third-party features that collect visitors' data for
  the third party's own purposes (social plugins, some ad and analytics tags) can make the site
  a joint controller for the collection and transmission (Fashion ID C-40/17): the site needs a
  basis, consent where the ePD requires it, and an arrangement with the third party.

## H. Accuracy and automated decisions (Art. 5(1)(d), 13(2)(f), 22)

- H1 Solely automated decisions with legal or similarly significant effects (Art. 22): hiring
  rejections, credit, insurance pricing, account bans, fraud blocks. Allowed only when necessary
  for a contract, authorised by law, or with explicit consent, and then with safeguards: a human
  who can review and change the outcome, a way to express a view and contest (Art. 22(3)). A
  score that a third party relies on decisively is itself a decision (SCHUFA C-634/21). A human
  who rubber-stamps every AI output does not make it "not solely automated". Not on
  special-category data unless explicit consent or substantial public interest (Art. 22(4)).
  The notice and access replies explain the logic involved (Art. 13(2)(f), 15(1)(h)).
- H2 Accuracy (Art. 5(1)(d)). Data used for decisions is kept accurate and up to date, inputs
  and reasons are kept, and people can correct them (F3). AI output that decides is checked by
  code or a human.

## I. Children (Art. 8, 12(1), recitals 38, 58, 71)

- I1 Age and parental consent. Where an online service is offered directly to children and
  consent is the basis, consent below the age of digital consent (16 by default; each Member
  State may set it between 13 and 16) is given or authorised by the holder of parental
  responsibility, with reasonable efforts to verify that, using available technology (Art. 8).
  Check the age the notice states against the Member States served (13 is a US figure and wrong
  for most of the EU). If the service is adult-only, check there is an age signal at sign-up and
  a path for an under-age entry. Contests, events and education products bring minors to adult
  products.
- I2 Child-appropriate design. Notices a child can understand (Art. 12(1)); no profiling or
  marketing aimed at children by default (recitals 38, 71); high-privacy defaults (Art. 25).
  Online platforms also face the Digital Services Act's ban on profiling-based ads to minors:
  a "Needs a human" item, outside this skill's citations.

## J. Tracking, cookies and SDKs (ePD Art. 5(3); Art. 4(11), 7)

- J1 Consent before access to the device. Storing or reading information on a user's device
  (cookies, localStorage, pixels, SDK identifiers, fingerprinting) needs prior consent, except
  what is strictly necessary for a service the user asked for or for carrying out a transmission
  (ePD Art. 5(3)). This applies whether or not the information is personal data (Planet49).
  Analytics, ads, session replay, A/B testing and marketing pixels load only after consent; the
  consent meets the GDPR standard (B2): reject as easy as accept on the first layer, no
  pre-ticked categories, no "legitimate interest" toggles for these. Look for tags injected by
  hand (`gtag`, `dataLayer`, `fbq`, measurement or conversion ids), not only for packages, and
  for conversion events fired at sign-up. Server-side tagging still needs consent for whatever
  the browser reads or sends. Member State laws implement the ePD and differ in detail
  (for example audience-measurement exemptions): name the countries served.
- J2 Consent lifecycle. The choice is stored (B3), honoured on every page and subdomain, can be
  changed or withdrawn at any time from a persistent link (B5); tags stop when consent is
  withdrawn. Good practice: the choice expires and is asked again on a documented schedule, as
  several national authorities recommend.

## K. Employment (Art. 6, 9(2)(b), 88)

- K1 Basis for staff data. Consent is rarely valid between employer and employee because of the
  imbalance of power; use contract, legal obligation or legitimate interests, and keep consent
  for genuinely optional things. Member State employment and works-council law applies under
  Art. 88: a "Needs a human" item.
- K2 Monitoring of staff (email, location, screens, keystrokes, productivity scores, AI-assistant
  usage logs kept with identity) is necessary, proportionate and disclosed, usually needs a DPIA
  (L2), and may need works-council involvement under national law. Limit who can read it and set
  a retention period.
- K3 Candidates. Their data rests on steps before a contract or legitimate interests for the role
  they applied to. Keeping them in a talent pool, matching to other roles or sharing with agencies
  needs a notice and usually consent; referred or sourced candidates get an Art. 14 notice (B9).
  Rejected candidates' data has a short documented retention (E1, E2).
- K4 Exit. Records kept for statutory periods are separated from data to erase at exit.
- K5 Employees have all the Art. 15-22 rights; an internal portal still needs the F checks.

## L. Governance and accountability (Art. 5(2), 24, 25, 27, 30, 35-39)

- L1 Records and documents. Records of processing activities (Art. 30(1) for controllers,
  30(2) for processors), a privacy notice, a retention schedule, a processor register, a breach
  register (D4) and a rights procedure exist in the repository or are referenced from it. The
  under-250-employees exemption from Art. 30 (Art. 30(5)) does not apply when processing is not
  occasional, is likely to result in a risk, or includes special-category or criminal data, so
  almost every product needs records.
- L2 Data protection impact assessment (Art. 35). Required before processing likely to result
  in a high risk: large-scale special-category data, systematic monitoring, profiling with
  significant effects, innovative technology such as AI on personal data, children, employee
  monitoring, matching or combining datasets (the Article 29 Working Party's nine criteria,
  WP248 rev.01: two or more usually mean a DPIA; national authorities publish lists under
  Art. 35(4)). Whether one exists is a "Needs a human" question; a missing one for clearly
  high-risk processing is a finding.
- L3 Data protection officer (Art. 37). Required for public authorities, and where core
  activities involve regular and systematic monitoring on a large scale, or large-scale
  special-category or criminal data. When appointed, contact details are published and
  communicated to the supervisory authority (Art. 37(7)).
- L4 EU representative (Art. 27). A controller or processor not established in the EU but
  caught by Art. 3(2) designates in writing a representative in a Member State where its users
  are, unless processing is occasional, excludes large-scale special-category data and is
  unlikely to result in a risk. The notice names it (Art. 13(1)(a)).
- L5 Privacy by design and by default (Art. 25). New features default to the most protective
  setting (sharing off, visibility private, optional processing off); protective measures are
  built into the design, not added after.

## M. AI agents, LLM features and analytics over personal data (Art. 5, 6, 22, 25, 28, 32, 35)

Applies when a model, agent or natural-language query feature reads, writes or logs personal
data, whether the model is hosted or local. Model training on personal data needs its own
lawful basis and assessment (EDPB Opinion 28/2024 on AI models); whether a trained model is
itself anonymous is decided case by case, never assumed.

- M1 What the AI can reach. The data an agent or text-to-SQL feature can query is limited by
  the database (column grants or views without contact and identity columns, a read-only role),
  not only by an application guard or a prompt. Row scope is enforced per user. Answers that
  name people are filtered by the asker's permissions.
- M2 Aggregates that identify. Counts and averages over small groups reveal individual data
  (sick leave, pay): suppress groups below a minimum size the controller decides, for readers
  who cannot already see the rows. "Anonymous" survey answers re-linkable through exact
  timestamps or small groups are personal data.
- M3 AI interaction logs. Questions, answers, feedback, failure logs and conversation history
  are personal data of the asker and of anyone named in them. They have a stated purpose, a
  retention period and an erasure path (E3). Reusing them to train or evaluate models is a new
  purpose (A3) needing its own basis and notice. The stores below the conversation (runs, steps,
  tool calls and results, memory) hold the same content: delete and retention must reach them,
  and the framework's housekeeping must be on. Three leaks recur: redaction that keeps a
  reversible map (the map is personal data); conversation titles made from the first question;
  deleting a conversation but not its runs and tool results.
- M4 Tracing and observability. Agent and LLM tracing sends content to a processor, often outside
  the EEA (G3). Check the setting in production configuration and deploy templates, and the
  defaults of the SDK version the lockfile pins: some export user ids or titles even with
  "content" off. A processor's own AI telemetry that copies customer content into the vendor's
  account escapes the customer's deletion and is a purpose of the vendor's (N7).
- M5 Model providers. Each provider is a processor (G1, G2) and usually a transfer (G3).
  Configuration that can switch a feature to another hosted model refuses providers not in the
  register. Prompts carry only what the task needs; earlier answers in a conversation can carry
  other people's data into the prompt. If the AI decides about people, H1 applies.
- M6 Memory and vector stores (Art. 5(1)(e), 17, 25, 32). Agent memory, long-term user
  profiles, embeddings and the metadata stored beside them (source text, user ids, document
  titles) are personal data. Each store is scoped per user and per tenant at query time (a
  retrieval filter that defaults to "all tenants" or trusts a client-supplied tenant id is a C2
  finding), has a retention period, and is reached by erasure: deleting a document or a person
  removes its vectors and metadata, not only the source row (E3). Re-embedding jobs and caches of
  retrieved chunks count as copies.
- M7 Tool permissions and human approval (Art. 5(1)(c), 22, 25, 32). Each tool an agent can call
  reaches only the data its task needs, with the asking user's permissions, not a service
  account's (M1 for queries; the same for file, email, CRM and HTTP tools). Actions with effects
  on people (sending messages, changing or deleting records, exporting data, decisions about
  someone) need a human approval step that the model's own output cannot skip, logged with who
  approved (C3); a decision with significant effects is H1.
- M8 Data passed between agents and services (Art. 5(1)(b)-(c), 28, 44). Sub-agents, tool calls
  and agent-to-agent messages carry only what the next step needs: a full conversation or user
  profile forwarded to every sub-agent or external tool spreads personal data to stores and
  processors the inventory does not list (A1, G1). Check what each hand-off sends, where the
  receiver logs or keeps it, and that erasure reaches it (E3). Routing between models or
  providers by cost or load is a change of processor and often of country (M5, G3).

## N. When you are a processor (Art. 28, 29, 32, 33(2))

Applies to any activity where the product processes personal data on a customer's behalf (A2).
The customer is the controller and can meet its own duties only with the tools and terms the
processor gives it, so missing tools are findings against the product.

- N1 Erase and return on instruction, by person (Art. 28(3)(e), (g)). The customer can erase one
  person's data across every store (records, payload JSON, logs, derived data, debug and
  evaluation copies), selected by the identifiers it holds, with a deletion record. At the end of
  the contract, all data is deleted or returned at the customer's choice, backups included on a
  stated schedule. Whole-tenant deletion alone is not enough for one person's request.
- N2 Customer-set retention. The customer can set a retention period shorter than the plan's
  default, and the purge job honours it.
- N3 Assistance with access and portability (Art. 28(3)(e)). The customer can export one
  person's data (or bulk data with a filter) in a structured, machine-readable format to answer
  Art. 15 and Art. 20 requests.
- N4 Sub-processors (Art. 28(2), (4)). No sub-processor without the customer's prior written
  authorisation, specific or general; under a general authorisation the customer is told of
  changes in advance and can object. A published list of every sub-processor that receives
  customer data (including the product's own AI features, webhooks and support tools) with
  purpose, data and region. Optional features that send customer data to a further processor are
  off by default for existing customers.
- N5 Minimisation tools. Where the product collects free text from customer systems (client
  libraries, integrations, uploads), it offers a way to collect only what is needed and to redact
  before data leaves the customer's system, documented accurately (B10). Redaction covers the
  identifiers in C1.
- N6 Breach notice to customers (Art. 33(2)). The processor tells the controller without undue
  delay after becoming aware, with what the controller needs for its own Art. 33(3) report; it
  can tell which customers were affected (C3, D2). Contracts often set a fixed number of hours.
- N7 Instructions only (Art. 28(3)(a), 28(10), 29). Customer data is not used for the vendor's
  own product improvement, model training, marketing, demos or cross-customer analytics unless
  the contract allows it; a vendor that decides its own purposes for the data becomes a
  controller for that use with no basis of its own. Look at telemetry of the product's own AI
  features, support bundles and internal reports built from customer data.
- N8 Staff access and confidentiality (Art. 28(3)(b), 32(4)). Vendor staff who can read customer
  data are bound to confidentiality, their reads are logged (C3), and the access is disclosed in
  the contract.
- N9 Audits and DPIA help (Art. 28(3)(f), (h)). The processor can give the information a
  controller needs for its DPIA and security review (data flows, sub-processors, regions,
  security measures) and allows audits. Usually documentation: check docs/ and the trust page.

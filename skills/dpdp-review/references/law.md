# DPDP Act 2023 and DPDP Rules 2025: what software must do

Sources (read the primary text when a finding depends on exact wording):
- Digital Personal Data Protection Act, 2023 (No. 22 of 2023), Gazette of India, 11 Aug 2023.
  MeitY copy: https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf
- Digital Personal Data Protection Rules, 2025, G.S.R. 846(E), 13 Nov 2025, with corrigenda
  G.S.R. 892(E), 10 Dec 2025. Commencement: G.S.R. 843(E), 13 Nov 2025.

Section numbers below are the Act's ("s."); rule numbers are the Rules' ("r."). Rule text here is
a paraphrase: quote the Gazette, not this file, in anything a lawyer will read.

## Keeping this file current

Last verified: **18 December 2026** (also `law-verified` in SKILL.md metadata). Re-verify
against the primary sources listed above (the Gazette texts and MeitY's copies) before every
release, at least every three months, and whenever a trigger in `applicability.md` ("Reassess when") happens. Record the new date in both
places and a CHANGELOG line saying what changed. If a review runs more than three months after
that date, say in the report that the law reference may be out of date.

## When each obligation applies (r. 1, G.S.R. 843(E))

| From | What is in force |
|---|---|
| 13 Nov 2025 | Definitions (s. 2), the Board (s. 18-26), r. 1, 2, 17-21 |
| 13 Nov 2026 | Consent Manager registration (s. 6(9), r. 4, First Schedule) |
| 13 May 2027 | Everything a product team builds for: s. 3-17 (notice, consent, legitimate uses, fiduciary duties, children, SDF, rights, cross-border, exemptions), penalties (s. 33), r. 3, 5-16, 22, 23 |

State the date in every report. Before 13 May 2027 a DPDP gap is "must be fixed by 13 May
2027", not "in breach today". But some of the same controls are required today by other law:

## Law in force until then, and alongside (cite as "in force today")

- **IT Act 2000 s. 43A and the SPDI Rules 2011** (IT (Reasonable Security Practices and
  Procedures and Sensitive Personal Data or Information) Rules, 2011). DPDP s. 44(2) omits s. 43A
  only from 13 May 2027, so until then a body corporate handling "sensitive personal data or
  information" must: publish a privacy policy (r. 4), take written consent before collecting it
  (r. 5(1)), collect only what the purpose needs and keep it no longer (r. 5(2), 5(4)), tell the
  person at collection the r. 5(3) items, let people review and correct it (r. 5(6)), name a
  grievance officer and resolve grievances within one month (r. 5(9)), get consent before
  disclosing it (r. 6), and keep "reasonable security practices", such as IS/ISO/IEC 27001 or
  an approved code (r. 8). Negligence causing wrongful loss means compensation (s. 43A).
  - What triggers them (r. 3): passwords; financial information such as bank account, credit
    or debit card or other payment instrument details; physical, physiological and mental
    health; sexual orientation; medical records and history; biometric information; and any
    detail relating to these given to the body corporate for a service, or received by it under
    a lawful contract. Information freely available in the public domain or under the RTI Act
    is not sensitive. Names, emails, phone numbers, addresses, PAN and Aadhaar numbers alone are
    not on the list. In code, the trigger is usually a password column or hash, bank or salary
    account details, card or UPI data, health or medical fields, and fingerprint or face data.
  - r. 5(3), at direct collection: reasonable steps so the person knows that the information
    is being collected, the purpose, the intended recipients, and the name and address of the
    agency collecting it and of the agency that will keep it.
- **Aadhaar** numbers fall under the Aadhaar (Targeted Delivery of Financial and Other
  Subsidies, Benefits and Services) Act 2016, today and after 13 May 2027. Section 29 bars
  sharing core biometric information and limits sharing and publishing other identity
  information; the Aadhaar (Sharing of Information) Regulations 2016 require records holding
  Aadhaar numbers not to be made public unless the numbers are redacted or blacked out; entities
  that authenticate with UIDAI keep numbers in an Aadhaar Data Vault (UIDAI circular, 2017) under
  the Aadhaar (Data Security) Regulations 2016. Since Puttaswamy (2018) a private employer or
  service cannot make Aadhaar mandatory unless a law allows it; offer other documents or
  offline verification, and keep a masked copy (last four digits) where a copy is needed. Check
  the current text of the regulation and circular at uidai.gov.in before quoting it to a
  client.
- **CERT-In Directions of 28 Apr 2022** (IT Act s. 70B(6)), in force now and not replaced by
  DPDP: report listed cyber incidents (including data breaches and unauthorised access) to
  CERT-In within 6 hours of noticing them; keep ICT system logs for a rolling 180 days within
  Indian jurisdiction; sync clocks to NTP servers of NIC or NPL (or ones traceable to them);
  name a point of contact. DPDP r. 7 breach notices come on top, not instead.
- Sector rules (RBI, SEBI, IRDAI, health, telecom) and contracts may already require more.

A finding backed by one of these is "in breach today", citing that law, with the DPDP provision
alongside for 13 May 2027.

## Common misreadings to avoid

- "The Act is fully in force": no. Board provisions run from 13 Nov 2025, Consent Managers from
  13 Nov 2026, and the duties software is built for from 13 May 2027. (PIB's 17 Nov 2025 note
  says the Rules were notified on "14 November"; the Gazette is dated 13 Nov 2025: cite the
  Gazette.)
- "Existing data needs fresh consent": no. For data processed on consent before commencement,
  s. 5(2) asks for a notice as soon as reasonably practicable; processing may continue until the
  person withdraws.
- "Transfers need an approved country": no. s. 16 is a negative list (countries the Government
  restricts); none is notified yet. Sector rules may still localise data.
- "Everyone needs a DPO and an annual DPIA": no. Those are Significant Data Fiduciary duties
  (s. 10, r. 13). Everyone needs a published contact (s. 8(9), r. 9). A DPIA is good practice
  for others; say so, do not cite it as a duty.
- "r. 6 requires VA/PT or ISO 27001": r. 6 lists outcomes (encryption or masking, access
  control, logs, backups, contracts, measures), not named tests. ISO 27001 is named in the SPDI
  Rules (above), not the DPDP Rules.

## What the Act and Rules do not say (do not invent these duties)

- **No right to data portability.** s. 11 gives a summary of data and processing and the list of
  recipients, not a machine-readable export. An export can be good practice; never cite it as
  a duty. (Consent Managers must give their own records machine-readable: First Schedule.)
- **No separate "sensitive" tier under DPDP.** All personal data is one category; sensitivity
  raises severity and the safeguards that are reasonable. (The SPDI Rules do have a sensitive
  tier until 13 May 2027.)
- **No "legitimate interests" or "contract necessity" ground.** The grounds are consent (s. 6)
  and the s. 7 list only.
- **No consent for every processing.** A s. 7 legitimate use needs no consent, and the s. 5
  notice is tied to a consent request. Do not add consent prompts, or a cookie banner, for
  processing that rests on s. 7; do record which clause of s. 7 and why.
- **No general cookie or tracking rule.** Analytics and ad tags need consent where consent is
  their ground, which it usually is (J1), and are banned for children (s. 9(3)).
- **No general localisation.** Only data the Government specifies for a Significant Data
  Fiduciary (r. 13(4)) and sector rules (s. 16(2)) restrict location.
- **No inactivity deletion for everyone.** The three-year rule covers only the Third Schedule
  classes; everyone else erases when the purpose is served.
- **No harm threshold for breach notice.** Every personal data breach is notified (s. 8(6),
  r. 7). The person is told "without delay"; the 72-hour clock is for the Board's report.
- **No individual compensation under DPDP.** Penalties go to the Consolidated Fund (s. 34).
  Until 13 May 2027, IT Act s. 43A compensation is still available.
- **No exemption for internal or employee-only systems.** s. 7(i) is a ground, not an
  exemption (applicability.md).
- **No exemption for startups or small companies** unless a s. 17(3) notification covers them.

## Definitions that decide scope (s. 2, s. 3)

- Personal data: "any data about an individual who is identifiable by or in relation to such
  data" (s. 2(t)). No special categories: health, biometrics, Aadhaar and salary are personal data
  like any other, but they raise the harm of a breach and so the safeguards that are "reasonable".
- Processing: any wholly or partly automated operation, from collection to erasure (s. 2(x)).
- Data Fiduciary decides purpose and means (s. 2(i)); Data Processor processes on its behalf
  (s. 2(k)). A SaaS vendor is usually a processor for its customers' data and a fiduciary for its
  own users' account data. Write the role down per processing activity.
- Child: under 18 (s. 2(f)). Data Principal includes the parent or lawful guardian (s. 2(j)).
- Personal data breach: any unauthorised processing, accidental disclosure, acquisition, sharing,
  use, alteration, destruction or loss of access that compromises confidentiality, integrity or
  availability (s. 2(u)). No size threshold for the duty to notify.
- Applies to digital personal data processed in India, and outside India when offering goods or
  services to people in India (s. 3(a)-(b)). Not to purely personal use, nor to data the person
  made public themselves (s. 3(c)).

## Grounds (s. 4, 6, 7)

Every processing purpose needs one ground: consent (s. 6) or a "certain legitimate use" (s. 7).
The legitimate uses that matter to most products:
- s. 7(a): the person voluntarily gave the data for a specified purpose and has not objected,
  e.g. a job application processed for that application. It stops when they say they no longer
  want it. It does not cover new purposes (marketing, a talent pool, model training).
- s. 7(i): "for the purposes of employment or those related to safeguarding the employer from
  loss or liability". Covers employees; whether it covers applicants is not settled, so treat
  recruitment beyond the applied-for role as needing consent or 7(a) with a clear notice.
- s. 7(d)-(e): legal obligations to disclose to the State, court orders.

## Notice (s. 5, r. 3)

Each consent request is accompanied or preceded by a notice (s. 5(1)) that:
- stands on its own, in clear and plain language (r. 3(a)-(b));
- itemises the personal data and the specified purpose(s) and what they enable (r. 3(b));
- gives a link and other means to withdraw consent as easily as it was given, to exercise rights,
  and to complain to the Board (r. 3(c), s. 5(1)(ii)-(iii));
- is available in English or any Eighth Schedule language (s. 5(3), s. 6(3));
- names the DPO or a contact person (s. 6(3)).
Data collected on consent before 13 May 2027 needs a notice "as soon as reasonably practicable"
(s. 5(2)). Exemption possible for notified startups (s. 17(3)); do not assume it.

## Consent (s. 6)

- Free, specific, informed, unconditional, unambiguous, by a clear affirmative action; limited to
  data necessary for the specified purpose (s. 6(1)). Pre-ticked boxes, bundled purposes and
  "by using this site you agree" fail this.
- Any part of a consent that waives a right or breaks a law is invalid (s. 6(2)).
- Withdrawal at any time, "with the ease of doing so being comparable to the ease with which such
  consent was given" (s. 6(4)); the fiduciary and its processors stop processing within a
  reasonable time (s. 6(6)).
- The fiduciary must be able to prove notice and consent (s. 6(10)): keep a record of who, what
  notice version, which purposes, when, how, and each withdrawal.
- Consent Managers (s. 6(7)-(9), r. 4, First Schedule), registrable from 13 Nov 2026: only a
  fiduciary that integrates with one, or a company building one, needs to act. A Consent
  Manager must be a company incorporated in India with net worth of at least INR 2 crore
  (Part A items 1, 4), independently certified against the Board's standards (item 9); it must
  share data so that it cannot read the contents (Part B item 2), keep a record of consents
  given, denied or withdrawn, of notices and of sharing (item 3), give the person that record,
  machine-readable on request, and keep it at least seven years (item 4), must not sub-contract
  or assign its obligations (item 6), must keep reasonable security safeguards (item 7), act in
  a fiduciary capacity (item 8) and avoid conflicts of interest with fiduciaries (items 9-10).

## General duties of a Data Fiduciary (s. 8)

- s. 8(1): responsible for its processors' processing, whatever the contract says.
- s. 8(2): a processor only under a valid contract. r. 6(1)(f): the contract carries security
  safeguards. Every SaaS, LLM API, email, storage, analytics, OCR or e-sign vendor that receives
  personal data is a processor.
- s. 8(3): completeness, accuracy and consistency where data is used to make a decision about the
  person (screening, scoring, automated rejection) or disclosed to another fiduciary.
- s. 8(4): technical and organisational measures for the Act as a whole.
- s. 8(5), r. 6: reasonable security safeguards, at minimum:
  - r. 6(1)(a) encryption, obfuscation, masking or virtual tokens;
  - r. 6(1)(b) access control to computer resources;
  - r. 6(1)(c) logs, monitoring and review of access to personal data, enough to detect,
    investigate and remediate unauthorised access;
  - r. 6(1)(d) continuity, e.g. backups;
  - r. 6(1)(e) keep those logs and personal data one year for detection and remediation, unless
    another law says otherwise;
  - r. 6(1)(f) processor contracts; r. 6(1)(g) organisational measures.
- s. 8(6), r. 7: on any personal data breach:
  - tell each affected person "without delay", concisely and plainly, through their user
    account (r. 2(1)(c): the online account they registered) or a registered contact: (a) what
    happened, its nature, extent and timing; (b) likely consequences for them; (c) mitigation
    done or under way; (d) what they can do to protect themselves; (e) a business contact for
    questions (r. 7(1));
  - tell the Board "without delay": a description including nature, extent, timing, location
    and likely impact (r. 7(2)(a));
  - within 72 hours of becoming aware, or longer if the Board allows on a written request, send
    the Board: (i) updated detail; (ii) the facts, circumstances and reasons that led to it;
    (iii) mitigation done or proposed; (iv) findings about who caused it; (v) remedial measures
    against recurrence; (vi) a report on the notices given to people (r. 7(2)(b)).
  - CERT-In's 6-hour report (above) is separate and in force now.
- s. 8(7)-(8), r. 8: erase personal data, and make processors erase it, when consent is withdrawn
  or "as soon as it is reasonable to assume that the specified purpose is no longer being served",
  unless a law requires retention. Fixed inactivity periods exist only for the Third Schedule
  classes (r. 8(1)-(2)): e-commerce entities with at least 2 crore registered users in India,
  online gaming intermediaries with at least 50 lakh, and social media intermediaries with at
  least 2 crore. For them, data is erased three years after the person last approached them for
  the purpose or exercised a right, or after the Rules' commencement, whichever is latest, with
  a warning at least 48 hours before. Data needed for the person to reach their user account,
  or a virtual token (stored value usable for money, goods or services), is excepted.
  Everyone else decides and documents a period per purpose.
- r. 8(3): keep personal data, traffic data and processing logs for at least one year from the
  processing for the Seventh Schedule purposes (State requests), then erase. Design deletion so
  the one-year log store survives account erasure but is access-restricted.
- Sector laws often require keeping some records longer (tax and accounts, labour and payroll,
  financial and payment regulators, industry safety or licensing regulators, health records).
  The DPDP Act yields to them (s. 8(7): "unless retention is necessary for compliance with any
  law"). Do not guess these periods: list each as a decision, naming the record and the law the
  fiduciary must confirm. Laws commonly named for counsel to confirm (no periods given here, on
  purpose): GST (CGST Act 2017 ss. 35-36 and the CGST Rules on accounts and records), Companies
  Act 2013 s. 128 (books of account), Income-tax Act (books and documents), the Prevention of
  Money-laundering Act for reporting entities, RBI directions for payment and banking data, the
  labour codes for wage, attendance and employment registers, and health-record rules for
  clinical data.
- s. 8(9), r. 9: publish, prominently on the website or app, the business contact of the DPO or a
  person who answers questions about processing, and repeat it in every rights response.
- s. 8(10): an effective grievance mechanism.

## When the product is a Data Processor (s. 2(k), 8(1), 8(2), r. 6(1)(f))

The Act places its duties on the Data Fiduciary, not on processors. A processor's obligations
come through its contract with the fiduciary (s. 8(2)), which must carry security safeguards
(r. 6(1)(f)), and through the fiduciary's own duties, which it can meet only if the processor:
- erases on instruction and when the purpose ends, including at its own sub-processors
  (s. 8(7)(b));
- stops processing within a reasonable time after consent is withdrawn (s. 6(6));
- keeps reasonable security safeguards and tells the fiduciary of a breach quickly enough for
  the fiduciary's r. 7 notices;
- helps the fiduciary answer access, correction and erasure requests (s. 11-12);
- discloses its sub-processors, so the fiduciary can name them (s. 11(1)(b)).

A processor that uses the fiduciary's data for its own purposes (its own product improvement,
model training, marketing, cross-customer analytics) decides purpose and means for that use and
is a Data Fiduciary for it (s. 2(i)), needing its own ground (s. 4, 7) and notice. In a code
review, report missing processor tools as findings (checklist N) with the provision they serve,
and say that the statutory duty sits with the customer.

## Children and guardians (s. 9, r. 10-12)

- Verifiable parental consent before processing a child's data (s. 9(1), r. 10): with due
  diligence that the person claiming to be the parent is an identifiable adult, checked against
  (a) reliable identity and age details the fiduciary already holds, or (b) identity and age
  details voluntarily provided by that person, or through a virtual token from an authorised
  entity such as DigiLocker (r. 10(1)). A bare "I am over 18" checkbox does not identify anyone
  and is not verification; recorded details the fiduciary checks, or a token, are.
- No processing likely to harm a child's well-being (s. 9(2)); no tracking, behavioural
  monitoring or targeted advertising directed at children (s. 9(3)).
- Lawful guardians of persons with disability: verify the appointment (r. 11).
- Exemptions by class and purpose in the Fourth Schedule (r. 12), including confirming that a
  person is not a child.
- For adult-only products (jobs, credit): an age gate on date of birth, and refusing under-18
  applicants or routing them to a parental-consent path, is the usual control.

## Significant Data Fiduciaries (s. 10, r. 13)

Only once notified by the Central Government, which weighs the volume and sensitivity of the
data, risk to people's rights, and impact on sovereignty, electoral democracy, State security
and public order (s. 10(1)). Then: a DPO based in India, answerable to the board (s. 10(2)(a));
an independent data auditor; a DPIA and audit every 12 months with a report of significant
observations to the Board (r. 13(1)-(2)); due diligence that algorithmic software does not risk
people's rights (r. 13(3)); and keeping any personal data the Government specifies, with the
traffic data of its flow, inside India (r. 13(4)). A product likely to be notified (large
volumes of children's, health, financial or biometric data) should design for these early.

## Rights of the Data Principal (s. 11-14, r. 14)

- Access (s. 11): a summary of the personal data and processing; the identities of every
  fiduciary and processor it was shared with and what was shared. Not required for sharing with
  a fiduciary authorised by law, at its written request, to prevent, detect or investigate
  offences or cyber incidents (s. 11(2)); and r. 23(2) lets the Government forbid telling the
  person about information it called for. So an access summary or disclosure log must be able
  to leave such entries out.
- Correction, completion, updating, erasure (s. 12); erasure unless needed for the specified
  purpose or a law.
- Scope: access (s. 11) and correction and erasure (s. 12) cover data given on consent,
  including s. 7(a) voluntary provision; they do not attach to pure s. 7(i) employment or other
  legitimate-use processing, though offering them is good practice. Grievance redressal (s. 13)
  and nomination (s. 14) are not limited that way: they apply to every Data Principal.
- Grievance redressal (s. 13) for any act or omission of the fiduciary, with a published
  response period of at most 90 days (r. 14(3)); the person must use it before going to the
  Board (s. 13(3)).
- Nomination of one or more people to act on death or incapacity (s. 14, r. 14(4)).
- Publish how to make a request and what identifier (username or other) is needed to identify
  the person (r. 14(1)(a)-(b)).
- Response time: r. 14(3) sets the 90-day ceiling for grievances. MeitY's PIB note of 17 Nov
  2025 reads it as covering access, correction, updating and erasure requests too. Design for
  that: track every rights request with a due date no later than 90 days from receipt.
- Internal staff tools (dashboards, admin consoles, AI assistants for employees) usually rest on
  s. 7(i) for staff data. The fiduciary still owes security (s. 8(5)), breach notice (s. 8(6))
  and erasure when the purpose ends (s. 8(7)); proportionate monitoring is expected, and telling
  staff what is logged (questions typed into assistants, page views) is the practical way to
  show it. Customer or third-party data shown inside such tools keeps its own ground and duties.

## Cross-border transfer (s. 16, r. 15)

Transfer abroad is allowed except to countries the Government notifies (none as of this file),
subject to requirements it may set for making data available to foreign States (r. 15), and to
stricter sectoral laws (s. 16(2): e.g. RBI payment data). A Significant Data Fiduciary may also
have to keep specified data and its traffic data in India (r. 13(4)). Record where each
processor stores and processes data.

## Information calls from the Government (s. 36, r. 23, Seventh Schedule)

The Government may require a fiduciary or intermediary to furnish information for the purposes
in the Seventh Schedule (State security, sovereignty, performance of functions under law,
assessing SDF notification), through the authorised person named there (s. 36, r. 23(1)). It
may also require that the request not be disclosed to the person or anyone else (r. 23(2)).
Systems that log disclosures need a way to record a lawful request without exposing it in the
access summary or notices. The one-year retention of logs (r. 8(3)) exists for these calls.

## Exemptions (s. 17)

Legal claims, courts, crime prevention, foreign data under contract, mergers, loan defaults
(s. 17(1)) keep s. 8(1) and 8(5) (security) in force. Research and statistics (s. 17(2)(b), r. 16)
only under Second Schedule standards and without decisions about individuals. Startups only if
notified (s. 17(3)).

## Penalties (s. 33, Schedule)

| Breach | Up to (INR) |
|---|---|
| Reasonable security safeguards, s. 8(5) | 250 crore |
| Breach notification, s. 8(6) | 200 crore |
| Children, s. 9 | 200 crore |
| Significant Data Fiduciary duties, s. 10 | 150 crore |
| Data Principal duties, s. 15 | 10,000 |
| Voluntary undertaking, s. 32 | as for the underlying breach |
| Anything else in the Act or Rules | 50 crore |

The Board penalises a breach it finds "significant" (s. 33(1)), weighing gravity, data type,
repetition, gain, and mitigation and its timeliness (s. 33(2)). Repeated penalties can lead to
blocking (s. 37).

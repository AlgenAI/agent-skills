# Records of processing activities template (GDPR Art. 30)

Almost every product needs these: the exemption for organisations under 250 employees
(Art. 30(5)) does not apply when processing is not occasional, is likely to result in a risk, or
includes special-category or criminal-offence data. Keep the records in writing (electronic is
fine) and make them available to the supervisory authority on request. Fill one row per
processing activity from the inventory (checklist A1) and the purpose register (A3); mark
anything you could not confirm from the code as `[TO CONFIRM]`. Draft for legal review.

## Controller records (Art. 30(1))

Header:

| Field | Entry |
|---|---|
| Controller | [LEGAL ENTITY, ADDRESS, CONTACT] |
| Joint controller(s), if any | [NAME, CONTACT, ARRANGEMENT REFERENCE] |
| EU representative (Art. 27), if any | [NAME, CONTACT] |
| Data Protection Officer, if any | [NAME, CONTACT] |

One row per processing activity:

| Activity | Purposes | Categories of data subjects | Categories of personal data | Categories of recipients | Transfers outside the EEA (country; safeguard documentation) | Erasure time limits | Security measures (general description) |
|---|---|---|---|---|---|---|---|
| [Account management] | [Provide the account] | [Customers' end users] | [Name, email, password hash] | [Hosting provider, email vendor] | [None / COUNTRY; adequacy / SCCs 2021/914, reference] | [Account closure + N days] | [Encryption at rest, access control, access logs] |

Useful extra columns (not required by Art. 30, but they make the record usable): legal basis
(Art. 6, and Art. 9 condition), source of the data, systems and code paths, DPIA reference,
owner.

## Processor records (Art. 30(2))

For every activity carried out on behalf of a customer:

| Field | Entry |
|---|---|
| Processor | [LEGAL ENTITY, ADDRESS, CONTACT]; representative and DPO if any |
| Controller(s) on whose behalf | [CUSTOMER, or the category "each customer under the DPA", with the list kept apart] |
| Categories of processing | [Hosting, support access, AI features, backups, ...] |
| Transfers outside the EEA | [COUNTRY; safeguard documentation] |
| Security measures | [General description] |

## Keeping it current

- Update the record in the same pull request that adds a purpose, data category, recipient or
  region (link it from the processor register, fix-patterns.md, pattern 9).
- Review it with each DPIA and at least once a year; record the review date.

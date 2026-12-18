# Does the GDPR apply? The gate before the checks

Run this before checklist A-N, once per processing activity (a purpose with its data, for
example "account management", "product analytics", "screening applicants"), then roll the
answers up to the system. Write the result in the report's Scope section. "Art." is the GDPR;
recitals explain it but do not bind on their own. Primary text wins over this file.

## Verdicts

Give each activity one verdict, with the facts, the provisions and your confidence:

| Verdict | Meaning | What the review does next |
|---|---|---|
| Applies | Every test below points to the GDPR | Run every relevant check |
| Applies in part | A Member State restriction or derogation (Art. 23, 85, 89) removes some duties and keeps others | Run the checks that survive; name the duties removed and the law that removes them |
| May apply | A fact that decides it is unknown (EU users? does the product target the EU? children?) | Run the checks; mark the dependent findings conditional and ask under "Needs a human" |
| Does not apply | A test below takes the activity out, on evidence you have read | Report security weaknesses and good practice only (at most Low, never "infringement"); build no compliance machinery; list what would change the verdict |
| Cannot tell | Too little evidence | Say what evidence is missing; do not guess |

A statement from the team ("it's B2B", "it's internal", "we're not in the EU", "the data is
public", "it's anonymised", "we only store hashes") is a claim to check, not evidence. On its
own it never supports "Does not apply".

## The tests, in order

1. **Personal data?** Any information relating to an identified or identifiable natural person
   (Art. 4(1)): names, emails, phone numbers, ids, location data, online identifiers such as IP
   addresses, cookie and device ids, and anything that singles a person out. Identifiability
   counts the means reasonably likely to be used, by the controller or another person (recital
   26); a dynamic IP address is personal data for a site operator with legal means to identify
   the subscriber (Breyer C-582/14).
   - Business contact data of individuals (`firstname.lastname@customer.com`) is personal data.
     Data about companies themselves is not (recital 14).
   - Pseudonymised data (hashed emails, tokenised ids) is personal data for anyone who holds or
     can obtain the key or re-link it (Art. 4(5), recital 26). Whether a recipient that cannot
     re-identify holds personal data is assessed from that recipient's position; the original
     controller's duties, including transparency, still apply (EDPS v SRB, C-413/23 P). Say so,
     and ask under "Needs a human" when the answer matters.
   - Anonymous data, truly not re-identifiable by any reasonably likely means, is out (recital
     26). Aggregates over small groups often are not anonymous (checklist M2). "Anonymised" in a
     README is a claim to check.
   - Data of deceased persons is outside the GDPR (recital 27); Member States may cover it.
2. **Material scope (Art. 2(1))?** Processing wholly or partly by automated means, or manual
   records in a filing system. Software is automated.
3. **Excluded (Art. 2(2))?** Only:
   - purely personal or household activity by an individual (Art. 2(2)(c)): a personal address
     book, a local-only hobby tool. Narrow: a product offered to others, or a camera covering a
     public street, is not household (Ryneš C-212/13);
   - competent authorities for criminal law enforcement (covered by Directive (EU) 2016/680
     instead), activities outside Union law, and the common foreign and security policy.
   EU institutions are under Regulation (EU) 2018/1725 instead.
4. **Territory (Art. 3)?**
   - **Establishment (Art. 3(1)).** Processing in the context of the activities of an
     establishment of the controller or processor in the Union applies the GDPR, wherever the
     processing happens and whoever the people are. A subsidiary, branch or office counts
     (Google Spain C-131/12).
   - **Targeting (Art. 3(2)).** A controller or processor not established in the Union is
     covered when its processing relates to (a) offering goods or services to people in the
     Union, paid or free, or (b) monitoring their behaviour in the Union (tracking, profiling,
     behavioural ads). "Offering" needs signs of intent to serve EU users (recital 23): EU
     languages or currencies, EU delivery, EU country domains, marketing to EU audiences, prices
     in euro. A site merely reachable from the EU is not enough. Nationality and residence do not
     matter; being in the Union does.
   - **A non-EU processor for an EU controller** is not caught by Art. 3(2) only because its
     customer is (EDPB Guidelines 3/2018). Its duties reach it through the Art. 28 contract, and
     the customer's sending data to it is a transfer that needs a Chapter V tool (checklist G3).
     Review it under section N as the contract will require, and say this in the Scope section:
     it is the common case for Indian and other non-EU SaaS vendors.
   - A non-EU controller or processor under Art. 3(2) usually needs an EU representative
     (checklist L4).
5. **Role?** Controller, processor or joint controller, per activity (checklist A2). A processor
   is still reviewed: checklist N.
6. **Restrictions and derogations?** The GDPR has few exemptions of its own; most come from
   Member State law and each has conditions:
   - Art. 23: national laws restricting rights and some duties for listed public interests
     (security, crime, important economic interests, protection of others). Needs the specific
     national law.
   - Art. 85: journalism, academic, artistic and literary expression, under national law.
   - Art. 89: archiving in the public interest, scientific or historical research and
     statistics: safeguards (minimisation, pseudonymisation) and national derogations from some
     rights. Check both the safeguards and the national law.
   - Art. 8 children's age and Art. 88 employment rules vary by Member State.
   None removes security (Art. 32) or the principles (Art. 5).
7. **Other EU law on the same activity?** Name it, do not apply it: the ePrivacy Directive
   (Art. 5(3) cookies and device access, Art. 13 electronic marketing) is applied in this skill
   (checklist J and B11). The Digital Services Act, the Data Act, NIS2, DORA and the AI Act may
   add duties: list them under "Needs a human" when the product looks in their scope, without
   citing them as GDPR findings.
8. **The check's own trigger met?** Many checks have their own condition: Art. 8 needs consent
   as the basis and an online service offered to children; Art. 20 needs consent or contract and
   automated means; Art. 22 needs a solely automated decision with significant effects; Art. 27
   needs Art. 3(2); Art. 37 needs a DPO trigger; Art. 35 needs likely high risk.

## Rolling up

- The system takes the widest verdict of its activities: one activity that applies means the
  GDPR applies to the system.
- Internal tools, admin consoles and HR systems process staff data: employees are data subjects
  with all their rights.
- "Does not apply" for the whole system ends the legal review. Still report security weaknesses
  on any personal data found, and list what would change the verdict: EU users or marketing to
  them, an EU office, tracking EU visitors, a hosted version of a local tool, processing for an
  EU customer (then section N and transfers apply through the contract).

## The UK and others

The UK applies the UK GDPR and the Data Protection Act 2018, amended by the Data (Use and
Access) Act 2025. They are close to the EU text but differ (for example on legitimate
interests, cookies and automated decisions). This skill cites the EU GDPR only: for UK users,
say which findings rest on EU text and ask under "Needs a human" whether a UK review is needed.
Switzerland (revised FADP), and countries with their own laws, are out of scope in the same way.

## Reassess when

A new purpose or data category (especially Art. 9 data); a new user group (children, EU
residents, a new Member State with different national rules); a new processor, region or
transfer; a hosted or multi-user version of a local tool; an EU office or representative; a
change to an adequacy decision or the standard contractual clauses; and an amendment to the
GDPR itself (see law.md, "Pending changes").

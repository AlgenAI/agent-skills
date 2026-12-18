# The GDPR for software reviewers

Checked against primary sources on 18 December 2026: the Official Journal texts (through the
Publications Office), CJEU judgments, EDPB documents and the Commission's pages. Primary text
wins over this file. When something here may have changed (an adequacy decision, the Digital
Omnibus, the DPF appeal), say so in the report and name the source to re-check.

"Art." is Regulation (EU) 2016/679, the General Data Protection Regulation. "ePD" is Directive
2002/58/EC (ePrivacy), as amended by Directive 2009/136/EC, which applies through each Member
State's national law.

## Keeping this file current

Last verified: **18 December 2026** (also `law-verified` in SKILL.md metadata). Re-verify
against the primary sources listed below before every release, at least every three months, and
whenever a trigger in `applicability.md` ("Reassess when") happens. Record the new date in both
places and a CHANGELOG line saying what changed. If a review runs more than three months after
that date, say in the report that the law reference may be out of date.

## Primary sources

- GDPR, Regulation (EU) 2016/679: https://eur-lex.europa.eu/eli/reg/2016/679/oj
- ePrivacy Directive 2002/58/EC: https://eur-lex.europa.eu/eli/dir/2002/58/oj
- Procedural regulation (EU) 2025/2518: https://eur-lex.europa.eu/eli/reg/2025/2518/oj
- Standard contractual clauses and the Commission's transfer pages:
  https://commission.europa.eu/law/law-topic/data-protection/international-dimension-data-protection_en
- Digital Omnibus procedure file:
  https://oeil.secure.europarl.europa.eu/oeil/en/procedure-file?reference=2025/0360(COD)
- EDPB guidelines, opinions and statements: https://www.edpb.europa.eu/documents_en
- CJEU case law (search by case number): https://curia.europa.eu

## Status on 18 December 2026

| Text | Status |
|---|---|
| GDPR, Regulation (EU) 2016/679 | Applies since 25 May 2018 (Art. 99(2)). Unamended in substance. |
| ePrivacy Directive 2002/58/EC, Art. 5(3) (device access) and Art. 13 (electronic marketing) | In force through national laws. The proposed ePrivacy Regulation (COM(2017) 10) was withdrawn; withdrawal published OJ C/2025/5423, 6 October 2025. |
| GDPR procedural regulation, Regulation (EU) 2025/2518 | Cross-border enforcement procedure between supervisory authorities. In force 1 January 2026; applies from 2 April 2027. Changes how authorities cooperate, not what code must do. |
| Digital Omnibus, COM(2025) 837 (procedure 2025/0360(COD)) | **A proposal, not law.** See "Pending changes". |
| Standard contractual clauses, Decision (EU) 2021/914 | In force; the only set. Clauses for importers already subject to the GDPR under Art. 3(2) are being prepared, not adopted. |
| EU-US Data Privacy Framework, Decision (EU) 2023/1795 of 10 July 2023 | In force. Upheld by the General Court (Latombe, T-553/23, 3 September 2025); appeal C-703/25 P pending at the Court of Justice. First review: COM(2024) 451, 9 October 2024; next around 2027. |
| UK adequacy | Renewed by the Commission on 19 December 2025, to 27 December 2031. |
| AI Act, Regulation (EU) 2024/1689, as amended by Regulation (EU) 2026/1744 | Prohibitions since 2 February 2025; general-purpose AI since 2 August 2025; high-risk duties from 2 December 2027 (Annex III) and 2 August 2028 (Annex I). Outside this skill's citations. |

## Definitions that decide scope (Art. 4)

- Personal data (Art. 4(1)): any information relating to an identified or identifiable natural
  person, directly or indirectly, including by an identifier such as a name, an identification
  number, location data or an online identifier. Recital 26: account for all means reasonably
  likely to be used. Breyer C-582/14 (19 October 2016): a dynamic IP address is personal data for
  a site operator with legal means to identify the subscriber.
- Pseudonymisation (Art. 4(5)): data that cannot be attributed to a person without additional
  information kept separately. Pseudonymised data is personal data for whoever can re-link it.
  EDPS v SRB, C-413/23 P (4 September 2025): pseudonymised data is not personal data "in all
  cases and for every person"; for the controller's duty to inform, identifiability is assessed
  at collection, from the controller's point of view. EDPB Guidelines 01/2025 on pseudonymisation
  are still a consultation version.
- Controller (Art. 4(7)), processor (Art. 4(8)), recipient (Art. 4(9)), consent (Art. 4(11)),
  personal data breach (Art. 4(12): a breach of security leading to accidental or unlawful
  destruction, loss, alteration, unauthorised disclosure of, or access to, personal data:
  availability incidents count), main establishment (Art. 4(16)), enterprise (Art. 4(18)).

## Principles (Art. 5)

Lawfulness, fairness and transparency; purpose limitation; data minimisation; accuracy; storage
limitation; integrity and confidentiality (security); and accountability: the controller is
responsible for, and must be able to demonstrate, compliance (Art. 5(2)). Most code findings are
a principle made concrete: data kept forever (storage limitation), fields never read
(minimisation), a promise the code does not keep (transparency, B10).

## Lawful basis (Art. 6) and special categories (Art. 9, 10)

- Six bases (Art. 6(1)): (a) consent; (b) contract with the person or steps before it; (c) legal
  obligation; (d) vital interests; (e) public task; (f) legitimate interests, not for public
  authorities performing their tasks. One basis per purpose, chosen up front.
- Contract is narrow: what is objectively indispensable to perform the contract (EDPB
  Guidelines 2/2019; Meta Platforms v Bundeskartellamt, C-252/21, 4 July 2023, which also held
  that tracking across sites can reveal special-category data, and that visiting sites does not
  make that data "manifestly public").
- Legitimate interests need three steps: a legitimate interest, necessity, and a balancing test
  (EDPB Guidelines 1/2024, final version 2.0 adopted 10 November 2026). A purely commercial
  interest can be legitimate, subject to strict necessity and balancing (KNLTB, C-621/22,
  4 October 2024). An interest not disclosed to the person when the data was collected cannot be
  relied on, and collecting a customer's title or gender is not necessary to sell them a ticket
  (Mousse, C-394/23, 9 January 2025).
- Further processing for a new purpose: compatibility test (Art. 6(4)) or a new basis.
- Special categories (Art. 9(1)): racial or ethnic origin, political opinions, religious or
  philosophical beliefs, trade-union membership, genetic data, biometric data for unique
  identification, health, sex life or sexual orientation. Prohibited unless an Art. 9(2)
  condition applies (explicit consent, employment and social-security law, vital interests,
  health and social care, and others), with any national conditions (Art. 9(4)).
- Criminal convictions and offences (Art. 10): only under official authority or where Union or
  Member State law authorises it.

## Consent (Art. 4(11), 7, 8)

Freely given, specific, informed, unambiguous, by a statement or clear affirmative action.
- The controller must be able to show it (Art. 7(1)); a request is clearly distinguishable and
  in plain language (Art. 7(2)); withdrawal at any time, as easy as giving it, and the person is
  told so beforehand (Art. 7(3)); not a condition of a service that does not need it (Art. 7(4)).
- Pre-ticked boxes are not consent (Planet49, C-673/17, 1 October 2019).
- Guidance: EDPB Guidelines 05/2020 on consent.
- Children (Art. 8): for information society services offered directly to a child on the basis
  of consent, consent below 16 needs the holder of parental responsibility; Member States may
  set the age between 13 and 16; reasonable efforts to verify, considering available
  technology. EDPB Statement 1/2025 on age assurance (February 2025).

## Transparency (Art. 12-14)

- Concise, transparent, intelligible, easily accessible, clear and plain language (Art. 12(1)).
- Art. 13 (data from the person), at the time of collection: identity and contact of the
  controller and any representative; DPO contact; purposes and legal basis; legitimate
  interests relied on; recipients; transfers and safeguards; retention period or criteria;
  the rights; withdrawal of consent; complaint to a supervisory authority; whether the data is
  a statutory or contractual requirement and the consequences of not giving it; automated
  decisions, the logic involved and their significance.
- Art. 14 (data from elsewhere): the same plus the categories of data and the source, within a
  reasonable period and at most one month, at first communication, or before disclosure to
  another recipient (Art. 14(3)); exceptions in Art. 14(5), including disproportionate effort.
- Guidance: Article 29 Working Party Guidelines on transparency (WP260 rev.01), endorsed by the
  EDPB.

## Rights (Art. 12, 15-22)

| Right | Article | Key points for code |
|---|---|---|
| Modalities | 12 | One month, extendable by two further months with reasons given within the first month (12(3)); free (12(5)); reasonable identity checks (12(6)); refusals give reasons and the right to complain (12(4)) |
| Access | 15 | Confirmation, copy, purposes, categories, recipients, retention, source, automated decisions and their logic, transfer safeguards. The copy is a faithful and intelligible reproduction (F.F., C-487/21, 4 May 2023). Explain "the procedure and principles actually applied" in automated decisions; trade secrets are balanced by the authority or court (Dun & Bradstreet Austria, C-203/22, 27 February 2025). Even a first request can be refused as excessive where abusive intent is shown (Brillen Rottler, C-526/24, 19 March 2026). EDPB Guidelines 01/2022 |
| Rectification | 16 | Without undue delay |
| Erasure | 17 | Grounds in 17(1); exceptions in 17(3) (expression, legal obligation, public health, research, legal claims); inform others where made public (17(2)) |
| Restriction | 18 | Contested accuracy, unlawful processing the person wants kept, legal claims, pending objection: store only |
| Notify recipients | 19 | Of rectification, erasure and restriction, unless impossible or disproportionate |
| Portability | 20 | Data the person provided, on consent or contract, by automated means; structured, commonly used, machine-readable; direct transmission where technically feasible |
| Objection | 21 | To 6(1)(e) or (f) processing unless compelling grounds; absolute for direct marketing (21(2)-(3)); stated clearly and separately at first communication (21(4)) |
| Automated decisions | 22 | Solely automated decisions with legal or similarly significant effects only on contract, law or explicit consent, with human intervention, a chance to give a view and to contest (22(3)). A score a third party relies on strongly is such a decision (SCHUFA, C-634/21, 7 December 2023) |

## Controllers, processors and records (Art. 24-31)

- Responsibility and privacy by design and by default (Art. 24, 25).
- Joint controllers (Art. 26) need an arrangement; embedding a social plugin can make a site a
  joint controller for the collection and transmission (Fashion ID, C-40/17, 29 July 2019).
- EU representative (Art. 27) for controllers and processors caught only by Art. 3(2), unless
  processing is occasional, excludes large-scale Art. 9 or 10 data and is unlikely to result in
  a risk, or the body is a public authority.
- Processors (Art. 28): only processors with sufficient guarantees; a contract with the
  Art. 28(3) terms: (a) documented instructions, including on transfers; (b) confidentiality;
  (c) Art. 32 security; (d) sub-processor conditions (prior authorisation, Art. 28(2) and (4));
  (e) help with data subject rights; (f) help with Art. 32-36; (g) delete or return at the end;
  (h) information and audits. A processor that decides purposes and means becomes a controller
  for that processing (Art. 28(10)). Guidance: EDPB Guidelines 07/2020.
- Records of processing (Art. 30(1) controller contents: controller and DPO, purposes,
  categories of people and data, recipients, transfers and safeguards, erasure time limits,
  security description; 30(2) for processors). The under-250-employees exemption (30(5)) does not
  apply when processing is likely to result in a risk, is not occasional, or includes Art. 9 or
  10 data.

## Security and breaches (Art. 32-34)

- Art. 32(1): appropriate measures, including (a) pseudonymisation and encryption; (b) ongoing
  confidentiality, integrity, availability and resilience; (c) timely restoration after an
  incident; (d) regular testing and evaluation. Art. 32(4): people with access act only on
  instructions.
- Art. 33: notify the competent supervisory authority without undue delay and, where feasible,
  within 72 hours of becoming aware, unless the breach is unlikely to result in a risk; give
  reasons for any delay; content in 33(3); phased reporting allowed (33(4)); processors tell
  the controller without undue delay (33(2)); document every breach (33(5)).
- Art. 34: tell the people affected without undue delay when the breach is likely to result in
  a high risk; clear and plain language; exceptions in 34(3) (unintelligible data, later
  measures, disproportionate effort with a public communication instead).
- Guidance: EDPB Guidelines 9/2022 on breach notification; Guidelines 01/2021 with examples.
- Other regimes add their own reports for some organisations (NIS2, DORA): name them, do not
  merge their deadlines into GDPR findings.

## DPIA, prior consultation and DPO (Art. 35-39)

- DPIA before processing likely to result in a high risk (Art. 35(1)); always for the three
  cases in 35(3) (systematic and extensive evaluation with significant effects, large-scale
  special-category data, large-scale monitoring of public areas); national lists under 35(4).
  The Working Party's nine criteria (WP248 rev.01): evaluation or scoring; automated decisions
  with significant effect; systematic monitoring; sensitive data; large scale; matching or
  combining datasets; vulnerable people (employees, children); innovative technology; processing
  that prevents people exercising a right or using a service. Two or more usually mean a DPIA.
  Contents in Art. 35(7). Prior consultation with the authority when residual risk stays high
  (Art. 36).
- DPO (Art. 37(1)): public authorities; core activities of regular and systematic monitoring on
  a large scale; core activities of large-scale Art. 9 or 10 data. Contact published and given
  to the authority (Art. 37(7)).

## Transfers outside the EEA (Chapter V, Art. 44-49)

- A transfer needs: an adequacy decision (Art. 45; the Commission keeps the current list on its
  site; check it, do not recite it from memory); or appropriate safeguards (Art. 46): standard
  contractual clauses (Decision (EU) 2021/914), binding corporate rules (Art. 47), and others;
  or a derogation for specific situations (Art. 49), which is narrow and for occasional
  transfers.
- With safeguards, assess the destination's law and add supplementary measures where needed
  (Schrems II, C-311/18, 16 July 2020, which invalidated the Privacy Shield and upheld SCCs with
  case-by-case checks; EDPB Recommendations 01/2020).
- United States: an adequacy decision covers only organisations certified under the Data
  Privacy Framework (Decision (EU) 2023/1795). Check the importer's certification and that it
  covers the data type (HR data is certified separately). The framework was upheld by the General
  Court in September 2025; an appeal (C-703/25 P) is pending, so keep a fallback (SCCs) in mind
  for critical flows.
- India has no adequacy decision: transfers from the EU to an Indian vendor need SCCs or another
  Art. 46 tool.
- The 2021 SCCs are drafted for importers not subject to the GDPR; for importers caught by
  Art. 3(2), new clauses are being prepared. Until then, ask counsel which tool covers such flows.
- Remote access from a third country is a transfer. There is no general rule that data must stay
  in the EU.

## Cookies, device access and electronic marketing (ePD)

- ePD Art. 5(3): storing information, or gaining access to information already stored, in a
  user's terminal equipment requires consent (to the GDPR standard), except for technical storage
  or access solely to carry out a transmission, or strictly necessary to provide a service the
  user explicitly requested. It applies whether or not the information is personal data
  (Planet49). EDPB Guidelines 2/2023 (final, 7 October 2024) read it to cover pixels, tracking
  links, local processing of device information and similar techniques.
- ePD Art. 13: electronic marketing (email, SMS) needs prior consent, except the soft opt-in for
  existing customers and similar products with an opt-out each time (13(2)). National rules
  differ, especially for business addresses.

## Remedies and fines (Art. 77-84)

- Complaint to a supervisory authority (Art. 77); judicial remedies (Art. 78, 79).
- Compensation (Art. 82) for material or non-material damage: a mere infringement is not enough,
  but there is no seriousness threshold (Österreichische Post, C-300/21, 4 May 2023); fear or
  loss of control can be damage if proven (Quirin Privatbank, C-655/23, 4 September 2025, which
  also held the GDPR itself gives no preventive injunction).
- Fines (Art. 83): up to EUR 10 million or 2% of worldwide annual turnover for the Art. 83(4)
  duties (children's consent, design and default, processors, records, security, breaches,
  DPIA, DPO); up to EUR 20 million or 4% for the Art. 83(5) ones (principles, lawful basis,
  consent, special categories, rights, transfers); the higher of the two. Fines need intent or
  negligence, and a company can be fined without identifying which employee acted (Deutsche
  Wohnen, C-807/21, 5 December 2023).

## Member State variation

Name the Member States served and mark these as "depends on Member State law": the Art. 8 age
(13 to 16); employment (Art. 88) and works councils; health, genetic and biometric conditions
(Art. 9(4)); restrictions (Art. 23); expression and journalism (Art. 85); research derogations
(Art. 89); data of deceased persons (recital 27); national implementation of the ePD (cookie
exemptions such as audience measurement, marketing to business addresses); retention periods in
tax, accounting and employment law.

## Pending changes (not law on 18 December 2026)

The Digital Omnibus (COM(2025) 837, 19 November 2025) would amend the GDPR and the ePD.
Parliament has not adopted a position; the Council agreed its mandate on 21 October 2026 (Council
document ST 14756/26). The Council's text differs from the Commission's. Points a reviewer may be
asked about, with the Council's position:
- Breach notification only for breaches likely to result in a high risk, within 96 hours where
  feasible (today: any breach unless unlikely to result in a risk, 72 hours).
- No change to the definition of personal data in Art. 4(1); instead a new Art. 25a: pseudonymised
  data would not be personal data for a recipient that cannot identify the person, but would
  remain so for the processor and for a recipient that can.
- Cookies stay in ePD Art. 5(3), with new consent exemptions (including first-party anonymous
  audience measurement and security), one-click refusal, and no re-asking for four months after a
  refusal; Member States would have 24 months to transpose.
- AI development and operation may rely on legitimate interests, with safeguards and the right to
  object; new Art. 9 conditions for residual special-category data in AI and for one-to-one
  biometric verification under the person's control.
- Access requests refusable or chargeable where abusive intent is demonstrated; a narrow Art. 13
  exemption where the person already has the information; EDPB-wide DPIA lists.

Until adopted and in force, apply the current text and, if asked, say what the proposal would
change and that its final text may differ. Re-check the procedure file before each release.

## Guidance status (EDPB, as of 18 December 2026)

Final: 05/2020 consent; 2/2019 contract basis; 07/2020 controller and processor; 3/2018
territorial scope; 01/2022 right of access; 9/2022 and 01/2021 breaches; 2/2023 ePD Art. 5(3)
technical scope (7 October 2024); 1/2024 legitimate interests (version 2.0, 10 November 2026);
02/2025 blockchain (version 2.0, 7 July 2026); 3/2025 DSA and GDPR interplay (version 2.0,
17 September 2026); Recommendations 01/2020 on supplementary measures; Opinion 28/2024 on AI
models (December 2024).
Consultation versions, not final: 01/2025 pseudonymisation; 1/2026 scientific research;
02/2026 anonymisation; 03/2026 web scraping for generative AI; joint DMA and GDPR guidelines.
Cite a consultation version only as "draft guidance".

## Common misreadings

- "Everything needs consent." No: consent is one of six bases, and often the wrong one
  (employment, contracts, security).
- "B2B data isn't personal data." Business emails and names of individuals are personal data;
  only data about the company itself is not (recital 14).
- "Hashed or pseudonymised means anonymous." Not for whoever can re-link it (Art. 4(5), recital
  26).
- "We must notify users within 72 hours." The 72 hours are for the supervisory authority; people
  are told without undue delay and only when the risk is high (Art. 34).
- "Every breach goes to the authority." Not when unlikely to result in a risk; but every breach
  is documented (Art. 33(5)).
- "Data must stay in the EU." There is no general localisation rule; transfers need a Chapter V
  tool.
- "Under 250 employees, no records needed." The Art. 30(5) exemption is lost by any regular
  processing, risk, or Art. 9 or 10 data.
- "Portability covers all our data about the person." Only data they provided (including
  observed activity), on consent or contract, by automated means; not inferences (Art. 20).
- "Legitimate interest covers our marketing cookies." Device access needs ePD consent; Art. 6
  legitimate interests do not replace it.
- "Accepting the privacy policy is consent." No: a notice informs; consent is a separate,
  specific act.
- "Strictly necessary cookies need consent too." No: ePD Art. 5(3) exempts them; document them.
- "The Omnibus raised the deadline to 96 hours." Not law: a proposal (see above).
- "13 is the age of consent in the EU." It varies from 13 to 16 by Member State; 16 is the
  default.
- "Everyone needs a DPO." Only the Art. 37(1) cases (and national additions).

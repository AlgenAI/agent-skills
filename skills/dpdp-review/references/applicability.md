# Does the DPDP Act apply? The gate before the checks

Run this before checklist A-N, once per processing activity (a purpose with its data, for
example "screening job applications" or "product analytics"), then roll the answers up to the
system. Write the result in the report's Scope section. A section number here is the Act's
("s."); a rule number is the Rules' ("r."). Primary text wins over this file.

## Verdicts

Give each activity one verdict, with the facts, the provisions and your confidence:

| Verdict | Meaning | What the review does next |
|---|---|---|
| Applies | Every test below points to the Act | Run every relevant check |
| Applies in part | An exemption removes some duties (s. 17(1), 17(3), 17(4), Fourth Schedule) and keeps others | Run the checks that survive; name the duties removed and the condition that removes them |
| May apply | A fact that decides it is unknown (users under 18? data from Indian users? is the client "the State"?) | Run the checks; mark the dependent findings conditional and ask under "Needs a human" |
| Does not apply now | A test below takes the activity out, on evidence you have read | Report security weaknesses and good practice only (at most Low, never "breach"); build no compliance machinery; list what would change the verdict |
| Cannot tell | Too little evidence | Say what evidence is missing; do not guess |

Keep "applies" apart from "in force": most duties apply from 13 May 2027 (law.md). An activity
can be "Applies" today with its findings "due by 13 May 2027".

A statement from the team ("it's internal", "only employees use it", "we're a startup", "the
data is public", "it's anonymised") is a claim to check, not evidence. On its own it never
supports "Does not apply now".

## The tests, in order

1. **Personal data?** Data about an individual who is identifiable by or in relation to it
   (s. 2(t)). Includes indirect identifiers: user ids, emails, phone numbers, device ids, IP
   addresses, free text that names people, photos, voice. Aggregates that cannot identify
   anyone are not personal data; small-group aggregates can be (checklist M2). Hashed or
   pseudonymised identifiers are still personal data to anyone who holds the key or can
   re-link them: say so, and ask under "Needs a human" if the answer matters.
2. **Digital?** Collected in digital form, or collected on paper and digitised later
   (s. 3(a)). Paper never digitised is out.
3. **Territory?** Processed in India (s. 3(a)), or processed outside India in connection with
   offering goods or services to people in India (s. 3(b)). A foreign SaaS with Indian users is
   in. Data of people outside India processed in India under a contract with a foreign person
   is partly exempt (s. 17(1)(d), below), not out.
4. **Excluded?** (s. 3(c)) Only:
   - processing by an individual for a personal or domestic purpose (s. 3(c)(i)): a personal
     address book or a local-only hobby tool, not a product offered to others;
   - data made publicly available by the person it is about, or by someone legally obliged to
     publish it (s. 3(c)(ii)). Scraped profiles, résumés found online or data published by a
     third party with no legal duty to publish are not excluded.
5. **Role?** Data Fiduciary (decides purpose and means, s. 2(i)) or Data Processor (processes
   on a fiduciary's behalf, s. 2(k)), per activity. A processor is still reviewed: checklist N.
   A vendor that reuses customer data for its own purposes is a fiduciary for that use.
6. **Exempt, with every condition met?** Each exemption has conditions; check them all.
   - s. 17(1): enforcing a legal right or claim; courts, tribunals and regulators performing
     their functions; preventing, detecting, investigating or prosecuting offences; data of
     people outside India processed under a contract with a person outside India; court-
     approved mergers and similar schemes; ascertaining assets of a loan defaulter. Effect:
     Chapter II (except s. 8(1) and 8(5)), Chapter III and s. 16 do not apply. **Security
     (s. 8(5)) and responsibility for processors (s. 8(1)) still apply**: "Applies in part".
   - s. 17(2)(a): State instrumentalities the Government notifies for security purposes. Needs
     the notification.
   - s. 17(2)(b): research, archiving or statistics, only if no decision specific to a person is
     taken **and** the Second Schedule standards are followed (r. 16). Check both.
   - s. 17(3): fiduciaries or classes the Government notifies (startups included) are exempt
     from s. 5, s. 8(3), s. 8(7), s. 10 and s. 11. Needs a notification that covers this
     fiduciary; none may be assumed.
   - s. 17(4): processing by the State or its instrumentalities is exempt from s. 8(7) and
     s. 12(3), and from s. 12(2) where no decision affects the person. Whether a client is "the
     State" (Article 12 of the Constitution: government bodies, many public universities,
     public-sector undertakings) is a legal question: ask it.
   - s. 17(5): any notified exemption within five years of commencement. Needs the notification.
   - Children (s. 9(4), r. 12, Fourth Schedule): verifiable parental consent (s. 9(1)) and the
     ban on tracking and targeted ads (s. 9(3)) do not apply to:
     - Part A classes, each limited to its condition: clinical and mental health
       establishments and healthcare professionals (health services to the child, as needed);
       allied healthcare professionals (supporting a treatment or referral plan); educational
       institutions (tracking and behavioural monitoring for educational activities or the
       safety of enrolled children); crèches and day-care centres (tracking for safety); their
       transport providers (location tracking during travel, for safety);
     - Part B purposes, each limited to what it needs: duties in a child's interest under law;
       subsidies, benefits, services, certificates, licences or permits under s. 7(b); creating
       an email-only user account; real-time location for the child's safety; keeping harmful
       information, services or advertisements away from the child; confirming that a person
       is not a child and doing the r. 10 due diligence.
     s. 9(2) (no processing likely to harm a child's well-being) is never exempted. A school
     app's analytics or ads are outside the educational-institution condition.
7. **In force on the review date?** Commencement table in law.md. Note what is in force today
   under other law (IT Act s. 43A and the SPDI Rules until 13 May 2027; CERT-In Directions).
8. **The check's own trigger met?** Many checks have their own condition: children's checks
   need under-18 users; Third Schedule erasure needs the user thresholds; SDF duties need a
   notification; rights under s. 11-12 need consent or s. 7(a) data; Consent Manager checks
   need integration or a build.

## Rolling up

- The system takes the widest verdict of its activities: one activity that applies means the
  Act applies to the system, even if the rest do not.
- Internal tools, admin consoles and HR systems process staff data: employees are Data
  Principals, and s. 7(i) is a ground for processing, not an exemption. The security, breach,
  erasure, grievance and nomination duties remain.
- "Does not apply now" for the whole system ends the legal review. Still report security
  weaknesses on any personal data found, and list what would change the verdict: a new
  purpose, data from other people, a hosted version, Indian users, users under 18, a new
  vendor or region, a notification.

## Reassess when

A new purpose or data category; a new user group (especially under-18s); a new processor,
region or cross-border flow; a hosted or multi-user version of a local tool; a Government
notification (SDF designation, restricted countries under s. 16, exemptions under s. 17(3) or
17(5), amended Rules); and each commencement date (13 Nov 2026, 13 May 2027).

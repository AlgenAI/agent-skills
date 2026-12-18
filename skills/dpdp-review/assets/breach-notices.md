# Breach notice templates (DPDP Act s. 8(6); Rules r. 7; CERT-In Directions 2022)

Five messages, on different clocks. Keep them in the breach runbook (fix-patterns.md section 7)
with named owners. Fill `[BRACKETS]` from the incident record; never send a template with an
unfilled bracket. Every personal data breach is notified: there is no harm threshold (s. 2(u),
s. 8(6)).

| # | To | When | Law |
|---|---|---|---|
| 1 | CERT-In | Within 6 hours of noticing a reportable cyber incident | CERT-In Directions, 28 Apr 2022 (in force now) |
| 2 | Each affected person | Without delay | r. 7(1) |
| 3 | Data Protection Board | Without delay | r. 7(2)(a) |
| 4 | Data Protection Board | Within 72 hours of becoming aware, or longer if the Board allows on a written request | r. 7(2)(b) |
| 5 | Each affected customer (when you are a Data Processor) | The time your contracts promise; fast enough for their own r. 7 notices | s. 8(2), r. 6(1)(f), contract |

Record `aware_at` (when the organisation became aware) on the incident: clocks 3 and 4 run from
it. Track a request to the Board for more time as its own dated record.

---

## 1. CERT-In incident report

Use CERT-In's current incident reporting form and channel ([CERT-IN REPORTING ADDRESS AND FORM,
check before use]). Keep ready: organisation and point of contact; time noticed; type of
incident (data breach, data leak, unauthorised access, ...); systems and their locations;
indicators observed; actions taken. Logs needed to investigate must exist: 180 days, within
Indian jurisdiction.

## 2. To each affected person (r. 7(1))

Send through their user account and their registered email or phone. Plain, concise, no
marketing opt-out filter (a breach notice is not marketing).

> **Subject: Important: a security incident affected your [PRODUCT] data**
>
> **What happened.** On [DATE/TIME OR PERIOD], [PLAIN DESCRIPTION: e.g. "an unauthorised person
> accessed a file of job applications"]. It affected [WHAT DATA ABOUT YOU: itemise]. We found
> out on [DATE]. *(r. 7(1)(a): nature, extent, timing)*
>
> **What this could mean for you.** [LIKELY CONSEQUENCES: e.g. "phishing emails that use your
> name", "someone trying to use your PAN"]. *(r. 7(1)(b))*
>
> **What we have done.** [MITIGATION DONE AND UNDER WAY: e.g. "closed the access", "reset
> sessions", "informed the authorities"]. *(r. 7(1)(c))*
>
> **What you can do.** [SAFETY STEPS: e.g. "change your password", "watch for messages asking
> for OTPs", "freeze your credit report"]. *(r. 7(1)(d))*
>
> **Questions.** [NAME OR ROLE], [EMAIL], [PHONE], who can answer for us. *(r. 7(1)(e))*

## 3. To the Board, without delay (r. 7(2)(a))

> **Intimation of personal data breach: [ORGANISATION]**
>
> - Nature: [type of breach]
> - Extent: [systems; categories of data; approximate number of people]
> - Timing: [when it happened, as known; when we became aware]
> - Location: [where it occurred: systems, sites, regions, vendors]
> - Likely impact: [on the people affected]
> - Contact: [NAME, ROLE, EMAIL, PHONE]

Use the Board's prescribed channel ([BOARD DIGITAL OFFICE LINK, check before use]).

## 4. To the Board, within 72 hours (r. 7(2)(b))

> **Detailed report: personal data breach [INCIDENT ID]**
>
> 1. Updated and detailed information on the intimation of [DATE]. *(i)*
> 2. The broad facts: events, circumstances and reasons that led to the breach. *(ii)*
> 3. Measures implemented or proposed to mitigate risk. *(iii)*
> 4. Findings regarding the person who caused the breach. *(iv)*
> 5. Remedial measures taken to prevent it happening again. *(v)*
> 6. Report on the intimations given to affected people: how many, when, through which
>    channels, failures and retries. *(vi)*

If you cannot complete it in 72 hours, send a written request for more time before the 72 hours
end, with the reason and the date you will send it.

## 5. From a Data Processor to each affected customer

> **Security incident affecting your data in [PRODUCT]: [INCIDENT ID]**
>
> We became aware on [DATE/TIME] of [DESCRIPTION]. It affected [YOUR TENANT / WORKSPACE] and
> these records: [CATEGORIES; NUMBER OF PEOPLE; IDS OR AN EXPORT LINK]. Timing: [PERIOD].
> Location: [SYSTEMS, REGIONS, SUB-PROCESSORS]. Likely impact: [ASSESSMENT]. Done so far:
> [MITIGATION]. Next update: [TIME]. Contact: [NAME, EMAIL, PHONE].
>
> You are the Data Fiduciary for these people: this gives you what r. 7 asks you to tell them and
> the Board. We will support your notices with [WHAT YOU OFFER].

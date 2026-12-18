# Breach notice templates (GDPR Art. 33, 34)

Four messages and one record. Keep them in the breach runbook (fix-patterns.md, pattern 10) with
named owners. Fill `[BRACKETS]` from the incident record; never send a template with an unfilled
bracket or an invented fact: write "not yet known, we will update by [DATE]". Drafts for legal
review; the authority's own form and portal come first where it has one.

| # | To | When | Law |
|---|---|---|---|
| 1 | Lead supervisory authority | Without undue delay and, where feasible, within 72 hours of becoming aware, unless the breach is unlikely to result in a risk to people | Art. 33(1) |
| 2 | Each affected person | Without undue delay, when the breach is likely to result in a high risk to them | Art. 34(1) |
| 3 | From a processor to the controller | Without undue delay after becoming aware | Art. 33(2) |
| 4 | Breach register entry | For every breach, notified or not | Art. 33(5) |

Record `aware_at` (when the organisation had reasonable certainty that a breach happened): the
72-hour clock runs from it. Sector regimes (NIS2, DORA) have their own, shorter clocks and
forms: check whether they apply.

---

## 1. To the supervisory authority (Art. 33(3), 33(4))

> **Personal data breach notification: [ORGANISATION], [INCIDENT ID]**
>
> Initial / follow-up report no. [N]. [If later than 72 hours: reasons for the delay: ...]
>
> 1. **Nature of the breach.** [Confidentiality / integrity / availability; what happened, when,
>    how it was discovered.] Categories of people: [customers, employees, ...], approximately
>    [N]. Categories of records: [account data, payment data, ...], approximately [N].
>    *(Art. 33(3)(a))*
> 2. **Contact.** [DPO or other contact point: NAME, EMAIL, PHONE]. *(Art. 33(3)(b))*
> 3. **Likely consequences** for the people affected: [e.g. phishing using their names, fraud,
>    loss of control over their data]. *(Art. 33(3)(c))*
> 4. **Measures taken or proposed** to address the breach and to mitigate its possible adverse
>    effects: [contained by, sessions reset, keys rotated, people told on DATE, ...].
>    *(Art. 33(3)(d))*
>
> Information not yet available: [LIST], expected by [DATE]. *(Art. 33(4))*

## 2. To each affected person (Art. 34)

Send when the risk to them is high, through their account and registered contact, in clear and
plain language. Not needed when the data was unintelligible to anyone not authorised (for example
encrypted with a key that was not compromised), when later measures mean the high risk is no
longer likely, or when individual messages would need disproportionate effort, in which case
make an equally effective public communication (Art. 34(3)). Never filter by marketing opt-outs.

> **Subject: Important: a security incident affected your [PRODUCT] data**
>
> **What happened.** On [DATE OR PERIOD], [PLAIN DESCRIPTION]. It affected [WHAT DATA ABOUT
> YOU: itemise]. We found out on [DATE].
>
> **What this could mean for you.** [LIKELY CONSEQUENCES]. *(Art. 34(2), 33(3)(c))*
>
> **What we have done.** [MEASURES TAKEN AND UNDER WAY]. *(Art. 34(2), 33(3)(d))*
>
> **What you can do.** [STEPS: change your password, watch for messages asking for codes or
> payment, ...].
>
> **Questions.** [NAME OR ROLE], [EMAIL], [PHONE]. *(Art. 34(2), 33(3)(b))*

## 3. From a processor to the controller (Art. 33(2))

> **Security incident affecting your data in [PRODUCT]: [INCIDENT ID]**
>
> We became aware on [DATE/TIME] of [DESCRIPTION]. It affected [YOUR TENANT / WORKSPACE] and
> these records: [CATEGORIES; APPROXIMATE NUMBER OF PEOPLE AND RECORDS; IDS OR AN EXPORT LINK].
> Period: [PERIOD]. Systems, regions and sub-processors involved: [...]. Likely consequences:
> [ASSESSMENT]. Measures so far: [...]. Not yet known: [...]; next update by [TIME]. Contact:
> [NAME, EMAIL, PHONE].
>
> You are the controller for these people: this gives you what Art. 33(3) asks you to tell your
> supervisory authority. We will support your notices with [WHAT YOU OFFER].

## 4. Breach register entry (Art. 33(5))

One entry for every personal data breach, including those not notified:

| Field | Entry |
|---|---|
| Incident id | [ID] |
| Detected / aware at | [DATE/TIME] / [DATE/TIME] |
| What happened | [FACTS] |
| Data and people affected | [CATEGORIES; APPROXIMATE NUMBERS] |
| Effects and likely consequences | [...] |
| Remedial action | [...] |
| Risk assessment | [no risk / risk / high risk, and why] |
| Authority notified | [DATE, REFERENCE] or "not notified because [REASON]" |
| People notified | [DATE, HOW, HOW MANY] or "not notified because [REASON, Art. 34(3) ground]" |
| Delay reasons, if any | [...] |
| Closed | [DATE], lessons and follow-up tickets [IDS] |

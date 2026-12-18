# Check a provider before you depend on it

What to confirm before recommending or adopting an outside provider: a host,
a payment company, a messaging service, an AI model, a data source, a local
agency or reseller. Each rule carries the ID of its source; the sources are
in `sources.md`. Every fact you record follows `grounding.md`. [mechanics]

## Contents

1. How much checking
2. Is the provider real?
3. Warning signs of a scam
4. Is it safe enough?
5. What happens at your size?
6. What an agent may and may not do
7. What to write down

## 1. How much checking

Start with what you would be trusting the provider with: customer data,
money, or whether your product stays up. How much that matters sets how much
checking is worth doing. [V1]

Keep a list of the providers the product depends on and what each one holds.
You cannot manage a dependency you have not written down. [V1]

Check again when the contract renews, and when the provider changes its
terms. [V2]

## 2. Is the provider real?

Do these for any provider that is small, local, new to you, or asking for
money up front. A well-known provider still gets the checks in sections 4
and 5. [V1, V3]

1. Find the legal name of the company behind the product, and the country
   it is registered in. [V6]
2. Look the company up in that country's official company register. Confirm
   that it exists, when it was registered and who signs for it. In India the
   Ministry of Corporate Affairs lets anyone view this by company name or
   number. [V6]
3. Look up its tax registration. Confirm that the legal name matches, that
   the registration has not been cancelled, and that returns are being
   filed. In India the GST portal shows this for any GSTIN without signing
   in. [V7]
4. If the service is regulated, such as handling payments, find the
   regulator's own register and confirm that the company is on it and
   allowed to operate today. In India the Reserve Bank publishes the status
   of every payment aggregator and updates it fortnightly. [V5]
5. Read the status carefully. An approval "in principle" or an application
   "under process" is not an authorisation. [V5]
6. Reach each register yourself, from the regulator's own site. Do not
   rely on a link, a certificate or a screenshot supplied by the provider.
   [V3]
7. Search the company's name together with the words "scam" and
   "complaint", and read what comes back. [V3]

These registers are Indian because those are the ones read for this guide.
In another country, use the equivalent official register and record its
address. [mechanics]

Many registers ask a person to type a code shown in a picture. When a lookup
needs that, the person runs it and reports the result, which is then
recorded with the basis Said. [V7, mechanics]

## 3. Warning signs of a scam

| Sign | Source |
|---|---|
| Someone claims to act for a company or an authority you already trust, and you cannot reach them through a contact you already had | [V3] |
| You are pressed to decide or pay quickly | [V3] |
| You are threatened with a penalty or a loss if you do not act | [V3] |
| Payment is asked for in a way that is hard to trace or reverse | [V3] |
| Bank details change by message or email | [V3] |

When one of these appears, stop and verify through a contact you had before
the conversation started. [V3]

## 4. Is it safe enough?

You remain responsible for your customers' data when a provider holds it.
Choosing the provider is part of that responsibility. [V8]

Ask how sign-in to the service is protected, how security flaws are reported
and fixed, what security logs you will be able to see, and what the product
is built from. Ask before buying. [V2]

Ask for the independent report itself, where one exists. A SOC 2 type 2
report says whether the controls worked over a period and describes the
tests. A type 1 report covers only their design on one date. [V8]

A statement of certification on a web page is a claim. Record it as a claim
until you have seen the report or the certifier's own listing. [V8, G7]

Put your security needs in the contract, give the provider only the access
it needs, and agree how you will be told about an incident. [V1, V4]

When the customer is an Indian government body, check whether the cloud
service must be one the ministry has audited and listed. [V9]

## 5. What happens at your size?

Show the risks that matter at the size this project is and the next size
up. A risk that only appears far beyond that gets one line and no design
work. [V1, D6]

| Question | What to find | Source |
|---|---|---|
| Limits | The plan's limits on storage, requests, rate and seats, against what the project uses now and at the next size | [T4] |
| Fixed or movable | Which of those limits can be raised on request and which must be designed around | [T4] |
| Cost at the next size | The price of the plan above the current one, worked out after any opening discount ends | [V10] |
| Leaving | Whether your data can be exported in an open format, and what a move would cost in time and money | [V10] |
| Dependence | Whether an equivalent service exists elsewhere, and whether relying on this one is a decision you have made on purpose | [V10] |
| Drift | Whether the cost of leaving is growing as you build | [V10] |

Dependence is not a fault in itself. A managed service can speed delivery
and remove work, and guarding against lock-in has a cost of its own. Accept
it where the value is high and write down when and why you would leave.
[V10]

Take every figure from the provider's own page on the day, with the address
and the date. A limit or a price recalled from memory is not a finding.
[G7, setting]

## 6. What an agent may and may not do

An agent does not name a provider as trustworthy from memory. It confirms
that the provider exists and what it offers today, or says that it could not.
[G3, setting]

An agent suggesting a small or local provider says which checks in section
2 it has done, which it could not do, and which the person must do. [V3, G1]

An agent does not sign up, pay, enter credentials or accept terms on the
person's behalf. Those are high-impact actions for a person to approve.
[C4]

An agent does not treat the provider's own statements about itself as
confirmation of anything but the fact that the provider says so. [G7]

## 7. What to write down

Record the checks beside the decision they belong to, as rows in the evidence
table from `grounding.md`: what was checked, the basis, the address and the
date. [mechanics]

If a check could not be done, say so in the recommendation and make the
recommendation depend on it. Do not present a provider as vetted when part
of the vetting is missing. [G1, setting]

```markdown
| # | Fact | Basis | Where | Checked |
|---|---|---|---|---|
| E7 | The company is registered and active | Said | "MCA shows Active, registered 2019" (the founder ran the lookup) | 2026-12-18 |
| E8 | The payment licence status | Checked | https://rbi.org.in/Scripts/bs_viewcontent.aspx?Id=4236 | 2026-12-18 |
```

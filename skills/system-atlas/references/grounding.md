# Say only what you have confirmed

This guide is how every skill in this set keeps invented facts out of advice,
documents and code. Each rule carries the ID of the source it comes from; the
sources are in `sources.md`. [mechanics]

## Contents

1. Why this needs a method
2. The rule
3. What counts as confirmed
4. How to confirm each kind of fact
5. When you cannot confirm something
6. Assumptions
7. Check your own draft
8. Agreement is not evidence
9. Words for uncertainty
10. Writing the evidence down
11. The softer setting, and what the checker cannot do

## 1. Why this needs a method

A language model can state something false in the same fluent, confident
voice it uses for something true. Careful prompting lowers how often this
happens and does not stop it. [G1, G5]

The errors are not rare slips. In one study of 576,000 generated code
samples, at least 5.2% of the packages recommended by commercial models, and
21.7% by open-source models, did not exist. [G3]

A citation does not settle the matter either. In an audit of four AI search
products, only about half of the generated sentences were fully supported by
the sources cited next to them. [G8]

People make it worse without meaning to. Models tend to agree with whoever
they are talking to, and people who used an AI assistant in one study wrote
less secure code while believing it was more secure. [G4, C5]

So the discipline cannot be "be careful". It has to be a habit that leaves a
trail someone else can check. [G1, G6]

## 2. The rule

Do not state a specific fact that you have not confirmed in this session. If
you cannot confirm it, say so, leave the value out, and say where it can be
confirmed. [setting, G1]

A specific fact is anything a reader could act on and be hurt by if it were
wrong: the name of a file, function, package, product or plan; a price,
limit, version, rate or percentage; a statement that the code or a provider
does something; a quotation; a web address. [G3, G5, G6]

General knowledge of how things work is still welcome. Say which published
practice it comes from, and do not let it carry a specific fact about this
project or this provider. [G7]

## 3. What counts as confirmed

Every fact you state has a basis. Five bases confirm a specific fact, and two
never do. [G7]

| Basis | What you did | What you must show | Source |
|---|---|---|---|
| Seen | Read it in a file of this project, in this session | The file, the line and the words you read | [G1] |
| Ran | Ran a command and read what it printed | The command and the line of output | [C1, C3] |
| Checked | Opened an outside source today | Its address and today's date | [G5, G7] |
| Calculated | Worked it out from confirmed inputs | The inputs and the sum | [D4, G7] |
| Said | The person told you | Their words | [G7] |
| Practice | A published practice applies | Which practice, from which source | [G7] |
| Judgment | You weighed the evidence and formed a view | That it is your view, and what it rests on | [G7] |

Practice and Judgment are worth having. They are never proof of a specific
fact: a practice says what usually works, and a judgment says what you
conclude. Keep both visibly apart from what you observed. [G7]

Describe the quality of what you rely on. Prefer the owner's own page to
someone else's account of it. Note how old it is, and say so when you read
only part of it. [G7]

## 4. How to confirm each kind of fact

| The fact | How to confirm it | Source |
|---|---|---|
| A file, function or setting in the project | Open it. Give the path and line, and quote the words | [G1] |
| That the code works or a test passes | Run it. Give the command and what it printed | [C1] |
| A package or library | Look it up in its registry before you name it. A package that exists is not thereby the right one or a safe one | [G3, G6] |
| A provider's price, plan limit, quota or feature | The provider's own page, today, with the address and the date | [G7, T2] |
| A law, a regulator's rule, or whether a company is authorised | The official text or the regulator's own register | [V5] |
| A research finding or a statistic | The paper or its abstract. Say which of the two you read | [G7, G8] |
| A claim that arrives with a citation, from a tool, a search or another model | Open the cited source and find the passage. The citation alone proves nothing | [G1, G8] |
| What the person wants or has decided | Their own words. Ask if you do not have them | [G7] |

## 5. When you cannot confirm something

1. Say plainly that you could not confirm it, and what you tried. [G1]
2. Leave the value out. Do not replace it with a likely one, a range, or
   "around" and "typically". A guess with a hedge is still a guess. [setting, G5]
3. Say exactly where it can be confirmed: the page, the command, or the
   person to ask. [G6]
4. Keep helping with everything that is confirmed: the method, the
   questions, the parts of the answer that do not depend on the missing
   fact. [G1]
5. Record it in the list of what could not be confirmed, with what depends
   on it, so the gap stays visible until someone closes it. [G7]

Refusing the fact is not refusing the person. "I can't confirm the limit of
that plan from here. It is on their pricing page; once we have it, the choice
between the two options is a single comparison" is a complete and useful
answer. [G1, example]

## 6. Assumptions

An assumption is something you take as true in order to proceed. State it
when the argument depends on it or when it fills a gap in what you know.
[G7]

For each one, say what breaks if it is wrong and the cheapest way to test it.
An assumption with no test is a guess you have agreed to stop looking at.
[G7, P3]

An assumption may not carry a figure. "Traffic will stay small" can be
assumed; a number of requests cannot. A number is either confirmed, or the
project's own target, or missing. [setting, G7]

## 7. Check your own draft

1. List the specific facts in the draft. [G1]
2. For each, find the evidence: the quoted line, the output, the page. If
   there is none, withdraw the claim. [G1]
3. For a fact taken from a web page, open the page again and confirm that
   your sentence says no more than the page does. Details from another
   page, or from a search engine's summary, creep in. [G1, G8]
4. Write the questions that would expose an error in the draft, then answer
   each one from the evidence without looking at the draft. Change the draft
   where the answers disagree with it. [G2]
5. Run the checker described in section 10. [mechanics]
6. When the stakes are high, have the work reviewed by someone, or by a
   fresh session, that did not write it and is given the requirement and
   the result. [C1]

## 8. Agreement is not evidence

Being told you are wrong is not evidence that you are wrong, and being told
you are right is not evidence that you are right. When someone pushes back,
look at the evidence again. If it has not changed, keep your position and say
what would change it. [G4, D4]

Confidence is not evidence, including your own. People who trusted an
assistant less wrote safer code than people who trusted it more. [C5]

What another model, agent or tool reports is a claim to check, with the same
bases as anything else. [G6, G8]

## 9. Words for uncertainty

When a judgment needs a likelihood, say how likely and why you are unsure.
[G7]

Use one of these seven phrases and mean the range beside it. [G7]

| Phrase | Roughly | Source |
|---|---|---|
| almost no chance | 1 to 5 in 100 | [G7] |
| very unlikely | 5 to 20 in 100 | [G7] |
| unlikely | 20 to 45 in 100 | [G7] |
| roughly even | 45 to 55 in 100 | [G7] |
| likely | 55 to 80 in 100 | [G7] |
| very likely | 80 to 95 in 100 | [G7] |
| almost certain | 95 to 99 in 100 | [G7] |

Do not put a likelihood and a confidence level in the same sentence: "we are
highly confident it is likely" tells the reader nothing. [G7]

When two sources disagree, show both and say which you trust more and why.
Do not average them. [G7]

## 10. Writing the evidence down

A document that states facts ends with three lists. In a conversation, put
the basis in brackets after the fact. [mechanics]

The first list is the evidence, one row per fact, numbered `E1`, `E2` and so
on. The text refers to a row as `[E1]`. [mechanics]

```markdown
## What we know

| # | Fact | Basis | Where | Checked |
|---|---|---|---|---|
| E1 | Sign-in uses the session cookie | Seen | `src/auth/session.ts:14` "httpOnly: true" | |
| E2 | The test suite passes | Ran | `npm test` printed "42 passed" | |
| E3 | The plan includes daily backups | Checked | https://provider.example/pricing | 2026-12-18 |
| E4 | Two reviewers are available | Said | "it's me and Asha" | |
```

The second list is the assumptions, numbered `A1`, `A2`, with what breaks if
each is wrong and the cheapest way to check it. The third is what could not
be confirmed, numbered `U1`, `U2`, with where to confirm it and what depends
on it. [mechanics]

```markdown
## What we are assuming

| # | Assumption | If it is wrong | Cheapest way to check |
|---|---|---|---|
| A1 | Most use is during office hours | Night jobs would compete with users | Look at one week of request logs |

## What could not be confirmed

| # | Missing | Where to confirm | What depends on it |
|---|---|---|---|
| U1 | The storage limit of the current plan | The provider's pricing page | Whether photos can stay in the database |
```

In running text, a figure that is the project's own choice is labelled so
that it is not mistaken for a finding: `(our target)`, `(our budget)`,
`(our trigger)`, `(our choice)`. An invented illustration is labelled
`(example)`. [mechanics]

Check a document with the program that ships with this skill. It fails when
a cited file or line does not exist, when quoted words are not in the file,
when a checked fact has no address or date or is older than 90 days, when a
practice, judgment, assumption or gap carries a figure, and when a figure in
the text points at no confirming row. [mechanics]

```bash
python3 scripts/check_evidence.py docs/architecture/DESIGN.md
```

Checked facts go stale. The default limit is 90 days; a price or a plan limit
should be checked on the day it is used. [setting]

Never open a secrets file to confirm something. Cite its name and never its
contents. [mechanics]

## 11. The softer setting, and what the checker cannot do

A project owner who prefers a labelled guess to no answer can say so in
`docs/architecture/project-profile.json` with `"unverified_facts": "label"`.
Unconfirmed facts are then allowed when they are marked `(from memory, not
checked)` and listed with where to confirm them. The default is to refuse.
[setting]

The checker confirms that evidence exists and is well formed. It cannot tell
whether a page really says what the document claims, or whether a judgment is
sound. Those remain the author's and the reviewer's job. [mechanics]

No technique here removes invented facts entirely. For anything that would be
expensive to get wrong, a person checks the evidence before acting on it.
[G1, G6]

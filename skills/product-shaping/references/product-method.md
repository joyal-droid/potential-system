# Decide what to build first

How to turn a product idea into the smallest first version worth building,
and a list of what to leave for later. Each rule carries the ID of its
source; the sources are in `sources.md`. Facts follow `grounding.md`.
[mechanics]

## Contents

1. What a first version is for
2. Start narrow
3. What counts as evidence about customers
4. Find the risky assumptions and test them cheaply
5. The first version
6. The "not now" list
7. Time before scope
8. Pilots and early customers
9. When the product leans on a language model
10. What to watch after launch
11. The decisions this forces

## 1. What a first version is for

A first version exists to learn whether people want the product, for the
least effort. It is not a small copy of the final product. [P9]

Put it in front of users early. A handful of customers who love it are worth
more than many who merely like it. [P1]

## 2. Start narrow

Pick a deliberately narrow first market. For a product sold to businesses,
pick a single user, work as if you were their consultant, and build what
they need. [P2]

Do by hand what you plan to automate later. It is the fastest way to learn
what the automation must do. [P2]

Guard against building for one customer only. Compare each request with
what other customers and the wider market say, and decline requests that
serve only the one. [P10]

Be wary of long, negotiated deals with large customers at this stage. [P1]

## 3. What counts as evidence about customers

What a customer has done is evidence. What they say they would do is not,
and neither is a compliment. [P6]

Ask about their work and about specific past events: the last time the
problem happened, what they did, what it cost. Do not ask whether they like
your idea. [P6]

A commitment is the strongest signal: time given, their reputation put
behind you, or money paid. [P6, P11]

Record a customer fact with the basis Said, who said it, and whether it
describes something that happened or something predicted. Keep the two
apart. [G7, P6]

## 4. Find the risky assumptions and test them cheaply

Four risks are settled before building: whether customers will choose it,
whether they can use it, whether you can build it, and whether it works for
the business. [P5]

Write down the assumptions the idea rests on. They fall into five kinds:
desirability, viability, feasibility, usability and ethical. [P3]

Test first the assumptions that matter most and have the least evidence
behind them. [P3]

Test one assumption, not the whole idea. Decide the pass mark before you
run the test, so the result cannot be argued into a success afterwards.
[P3]

A mock-up, or a service run by hand behind a simple screen, is a legitimate
test. [P10, P2]

## 5. The first version

Write the one journey the first customer must be able to complete from
start to finish. The first version is that journey and nothing else. [P4, P2]

Sort every other item into must-have or nice-to-have by asking whether the
journey works without it. Cut the nice-to-haves. [P4]

Judge the result against what the customer has today, not against the ideal
product. If it beats today's way of working, it can ship. [P4]

A quick solution that covers most of the need now is usually better than a
complete one later. [P1]

## 6. The "not now" list

Everything cut goes on a written list with the reason and the event that
would bring it back. [D6, G7]

Building a capability before it is needed costs four ways: the work, the
other work it delays, the weight of carrying it, and the repair when the
guess was wrong. [D6]

The exception is work that keeps the product easy to change, such as tests.
That is not on the list. [D6]

## 7. Time before scope

Decide how much time this version is worth, and let the scope shrink to fit
it. Do not start from a feature list and ask how long it takes. [P4]

When the time runs out and the work is not done, the default is to stop and
reconsider, not to extend. [P4]

## 8. Pilots and early customers

Judge an early customer on three things: whether they represent the wider
market, whether they need this urgently, and whether they have the capacity
to work with you. [P10]

| Warning sign | Source |
|---|---|
| Their needs are too particular to them | [P10] |
| They do not use the product the way it is meant to be used | [P10] |
| The people who would use it are not involved, only an enthusiastic executive | [P10] |
| They have no time or no authority | [P10] |
| They value your team's skills more than the product | [P10] |

Agree in writing how long the trial runs and how often you will meet. [P10]

Share one measurable goal with each early customer. Accept requests that
serve it and decline the rest. Requests that keep missing the goal mean the
customer was a poor choice. [P11]

Define success as real use by a set date, not a demonstration. [P11]

One company's account: it asked early customers to pay up front, commit
time and name the people responsible, for a fixed period, and all of them
became paying customers. Treat this as a case, not a law. [P11]

Start with a small number of early customers. One guide suggests five to
ten and warns that more than twenty is too many conversations to manage.
[P10]

## 9. When the product leans on a language model

Use the simplest design that does the job. A fixed sequence of steps suits
a well-defined task. Give the model more freedom only when the task needs
it. [C3]

Treat what the model produces as a draft for a person or a check to
confirm, and say plainly in the product what it cannot be trusted for. [G6]

For matching and joining data from different sources, research reports
that models give a useful first draft and save much of the manual effort,
and that their output still needs verifying. [T2, T3]

The errors reported in one study are the ones to test for: values passed
through unmapped, a unit misread, and a current fact used where the data
described an earlier date. [T3]

## 10. What to watch after launch

Choose one or two measures and watch those. [P1]

One survey question helps judge whether the product has taken hold: how
would you feel if you could no longer use it? Its author's benchmark is 40
in 100 answering "very disappointed". With few answers, read it as a
direction and not a result. [P8]

When ordering a list of work, a score built from reach, impact, confidence
and effort can inform the order. Its author says it does not make the
choice. [P7]

## 11. The decisions this forces

List the decisions the first version will force that are hard or costly to
undo, using the test in `major-decisions.md`. [D1, D7]

For each, say by when it must be made: the point after which not deciding
removes an option. Decide the others as quick calls while building. [D3, D1]

The product brief is `docs/product/PRODUCT.md`. The program
`scripts/product.py` creates it from the template and checks it. [mechanics]

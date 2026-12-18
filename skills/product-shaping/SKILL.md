---
name: product-shaping
description: Decide what to build first. Turn a product idea, a pilot or a long feature list into the smallest first version worth building, a written list of what is deliberately left for later, the riskiest assumptions with a cheap test for each, and the major decisions the product will force. Use whenever someone describes a product they want to build and asks where to start, what the MVP or first version should be, what to cut, what to build next, how to scope a pilot or a trial with early customers, whether a feature belongs in version one, or how to order a backlog; when a founder or solo developer is about to start building from an idea; or when scope keeps growing. It asks a few plain questions, treats what customers did as evidence and what they said they would do as a guess, states only what it has confirmed, and writes a short product brief. Pricing, launch timing and hiring are outside it.
license: MIT
compatibility: Needs Python 3.9+ for the bundled scripts (standard library only).
metadata:
  version: "1.2.9"
---

# Product shaping: decide what to build first

A small team's scarcest thing is building time, and the commonest way to waste it is to build a complete product nobody has yet asked to use. This skill gets from an idea to a first version small enough to ship and specific enough to learn from, with everything else parked on a written list.

Every rule it applies comes from a published source. `references/sources.md` lists them, and the rules in `references/product-method.md` carry their source IDs.

## Before anything else

1. Set `SKILL` to this skill's directory (the folder containing this file). Run scripts as `python3 "$SKILL/scripts/<name>.py"` from the project root. On Windows, where `python3` is often missing, use `python` or `py -3` in its place.
2. Read `references/product-method.md` (the method) and `references/grounding.md` (what you may state, and what to do when you cannot confirm something).
3. `references/major-decisions.md` is for step 7. `references/principles.md` covers how to push back.

## The rule that governs everything here

Do not state a specific fact you have not confirmed in this session. That includes facts about the market, competitors, regulations and what customers want. If the person has not told you and you cannot check it, it goes in the list of what could not be confirmed, without a value.

What the person tells you about their customers is recorded as Said, and split into what happened and what is predicted. Do not turn a prediction into a fact by writing it confidently.

## Workflow

### 1. Learn what exists

```bash
python3 "$SKILL/scripts/scan_repo.py" . --format md
```

Read `docs/product/PRODUCT.md` if there is one, any decision records, and `docs/architecture/project-profile.json`. If code exists, what is already built is part of the starting point: the first version is whatever gets the journey working from here.

### 2. Ask at most five questions

In plain words, in one batch, skipping what you already know.

1. Who is the first customer, and who pays? Is there a real one yet?
2. What do they do today about this problem? Tell me about the last time it happened and what it cost them.
3. What must they be able to do with the first version, start to finish?
4. How much time is this version worth to you?
5. What have customers already done, as opposed to said: paid, signed, handed over data, given time?

If the person cannot answer now, write the brief from what you have. Do not answer the questions for them: everything that depends on an unanswered question goes in the list of what could not be confirmed, and the questions go at the end of your reply.

### 3. Sort what you were told

Fill the three lists as you go: what we know (with who said it, and whether it happened or is predicted), what we are assuming, what could not be confirmed. A claim about the market or a rule that nobody in the conversation can vouch for is not confirmed until someone checks it.

### 4. Shape the first version

Follow `references/product-method.md`, sections 5 to 7.

- Write the one journey as numbered steps.
- Keep only what the journey cannot work without.
- Decide what the team will do by hand for now.
- Put everything else on the "not now" list, each with the reason and the event that would bring it back.
- Fix the time, then fit the scope to it.

When someone wants to add an item to the first version, ask one question: does the journey work without it? If it does, the item goes on the "not now" list with its trigger. Say this once, plainly. The decision is theirs.

### 5. Name the risky assumptions

List the assumptions the idea rests on, riskiest first: the ones that matter most and have the least evidence. For each, give its kind, what breaks if it is wrong, the cheapest way to test it, and the pass mark, set before the test. Prefer a test that takes days: a conversation about a past event, a mock-up, the service run by hand.

### 6. Early customers and pilots

If there is a pilot or a trial customer, apply `references/product-method.md`, section 8: check the fit (do they represent the wider market, is the need urgent, do they have the capacity), look for the warning signs, agree one measurable goal with them, and define success as real use by a set date. Requests that do not serve the shared goal go on the "not now" list.

If the product leans on a language model, apply section 9 as well.

### 7. List the decisions this forces

Apply the test in `references/major-decisions.md`, section 2, to what the first version requires. List each choice that is hard or costly to undo, why, and by when it must be made. Do not make them here. Each one deserves its own record: use the decision-advisor skill if it is installed, or follow sections 4 and 8 of that guide.

### 8. Write the brief

```bash
python3 "$SKILL/scripts/product.py" init --name "Product name"
# fill in docs/product/PRODUCT.md, then:
python3 "$SKILL/scripts/product.py" check
```

`check` fails while the brief has template text left, an empty section, a journey that is not numbered steps, a cut item with no event that would bring it back, an assumption with no kind or pass mark, or a fact tied to no evidence. Fix what it reports; do not weaken the brief to make it pass.

Tell the person, in a few lines: the first version in one sentence, what was cut, the riskiest assumption and its test, and the decisions waiting for them.

## What this skill does not do

- Pricing, launch timing, hiring and fundraising. Say they are outside this skill.
- Market research from memory. It will not supply market sizes, competitor features or customer preferences it has not confirmed.
- Decide for the person. It recommends a first version; they choose.

## Files

**References**: `references/product-method.md`, `references/grounding.md`, `references/major-decisions.md`, `references/sources.md`, `references/principles.md`.
**Scripts**: `scripts/product.py` (init, check), `scripts/check_evidence.py`, `scripts/scan_repo.py`.
**Template**: `assets/product-brief-template.md`.

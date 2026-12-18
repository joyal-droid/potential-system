# 0002. Refuse to state a fact that cannot be confirmed

- Status: accepted
- Date: 2026-12-18
- Decided by: the project owner

## Context

When a skill cannot confirm a price, a limit, a version or a name, it can still produce a likely value. A likely value reads exactly like a checked one. The question is what the skills do by default.

## What matters

That nothing unconfirmed is acted on by mistake, first. Getting an answer every time, second.

## Options

### Option A: refuse

Say that it could not be confirmed, leave the value out, and say where to confirm it. The rules given to coding agents say the same [E3].

### Option B: label

Give the value marked as recalled and not checked, with where to confirm it. More convenient, and the label is easy to lose when text is copied.

### Do nothing, or decide later

State the value as usual. This is the behaviour the owner asked to stop.

## Decision

We will refuse by default, and let a project choose labels in its profile [E1].

## Consequences

Without web access the skills answer some questions with where to look instead of a value. Documents carry a list of what could not be confirmed. A project that prefers labels changes one setting.

## What could go wrong

People find the refusals unhelpful and stop using the skills. The skills therefore keep helping with everything that is confirmed, and the softer setting exists. A refusal is worded so vaguely that nobody can act on it. The guide requires the exact place to confirm the fact.

## What would change this

Most projects switching to labels, which would mean the default is wrong for the people it is meant to serve.

## What we know

| # | Fact | Basis | Where | Checked |
|---|---|---|---|---|
| E1 | A project can choose its setting in the profile, and the checker reads it | Seen | `skills/system-design/scripts/check_evidence.py` "def read_policy" | |
| E2 | The owner chose refusal | Said | "Refuse until it can check" (the project owner, asked how the skills should treat a fact they cannot verify) | |
| E3 | Coding agents are told to leave the value out | Seen | `skills/system-design/assets/agent-guardrails-template.md` "leave the value out" | |

## What we are assuming

| # | Assumption | If it is wrong | Cheapest way to check |
|---|---|---|---|
| A1 | A refusal that says where to look is still useful | People route around the skills | Read how the first users respond to a refusal |

## What could not be confirmed

| # | Missing | Where to confirm | What depends on it |
|---|---|---|---|
| U1 | How often agents keep to this rule without enforcement | Run the evaluation cases with independent agents | Whether instructions are enough or a required check is needed |

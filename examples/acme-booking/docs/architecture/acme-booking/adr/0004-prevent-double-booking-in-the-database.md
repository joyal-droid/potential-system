# ADR-0004: Prevent double booking in the database

- Status: Accepted
- Date: 2026-12-17

## Context

Two patients can try to take the same time within milliseconds of each other, and the application runs as many short-lived instances at once. A check in application code ("is it free? then insert") has a gap between the question and the write, and any future code path that forgets the check would create a double booking. Selling one slot twice is the failure that would cost a clinic's trust fastest.

## Decision

We will enforce the rule in PostgreSQL with an exclusion constraint on the booking table: for one practitioner, the time ranges of rows whose status is held or confirmed may not overlap. Choosing a time inserts a held row with an expiry; a job expires unpaid holds.

## Options considered

| Option | For | Against |
|---|---|---|
| Exclusion constraint in the database | Holds for every code path and every instance; handles appointments of different lengths; no extra system | Needs a PostgreSQL extension and a range column; errors must be translated into a friendly message |
| Pre-generated slot rows with a unique key | Simple to understand | Breaks down when services have different durations or opening hours change |
| A lock in a cache server | Familiar pattern | Adds a system the design otherwise does not need; a lock that expires early still allows a double booking |
| Check in application code inside a transaction | No schema feature needed | Depends on isolation level and on every code path remembering it |

## Consequences

- An automated test races 50 simultaneous bookings for one slot on every change and expects exactly one to succeed.
- The late-payment path can safely try to re-confirm an expired booking: the constraint decides whether the time is still free.
- Changing a practitioner's schedule never has to rewrite slot rows.

## Revisit when

Booking rules appear that a range overlap cannot express (for example shared rooms or equipment needed by several practitioners at once); then model the shared resource explicitly with the same technique.

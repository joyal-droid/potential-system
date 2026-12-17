# ADR-0001: Use a modular monolith

- Status: Accepted
- Date: 2026-12-17

## Context

One developer will build and run the product, with a pilot in eight weeks. The capacity estimate gives about 4 requests a second at the busiest moment of the 12-month plan, which a single small application serves many times over. The sizing profile is Load S, Team T0. Splitting the system into several services would add deployments, network calls between parts, more secrets and more monitoring, with no load or team reason for any of it.

## Decision

We will build one application, deployed as a unit, divided into modules (clinics, booking, payments, notifications, identity, audit) that call each other only through a small set of exported functions. A lint rule fails the build when code imports across a module boundary.

## Options considered

| Option | For | Against |
|---|---|---|
| Modular monolith | One thing to deploy, test and monitor; transactions across booking and payment are simple; fits one developer | Needs discipline to keep modules apart; the whole application is released together |
| Separate services for booking, payments and notifications | Independent deploys and scaling | No second team to deploy independently; adds network failure between parts and distributed transactions for the booking and payment step |
| A hosted backend with logic in the browser and database policies | Least server code | Booking and payment rules would live partly in the client and partly in policies, which is hard to test and review for a product at this criticality |

## Consequences

- Booking and payment changes happen in one database transaction, which removes a whole class of consistency bugs.
- Background work runs in the same codebase through the jobs table, so there is no second system to learn.
- A long-running or memory-heavy feature would affect the whole application; none is planned.
- The module boundaries are the seams for a later split, so that option stays open cheaply.

## Revisit when

A second team needs to release independently, or one module needs scaling or availability that differs sharply from the rest (for example, jobs waiting more than 5 minutes at peak).

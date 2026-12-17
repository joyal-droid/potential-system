# ADR-0002: Use managed serverless PostgreSQL with point-in-time restore

- Status: Accepted
- Date: 2026-12-17

## Context

Bookings and deposits need transactions and a rule that two appointments for one practitioner cannot overlap. The data is health-related personal data, so the system is criticality C2: at most 5 minutes of data may be lost (RPO) and service must return within an hour (RTO). The running budget is about 50 a month and nobody will operate a database server. Stored data is under 5 GB in year one.

## Decision

We will use PostgreSQL as the only data store, on a managed serverless provider in an EU region (Neon, pay-per-use plan), connecting through the provider's connection pooler, with point-in-time restore turned on and a weekly encrypted logical export kept with a different provider.

## Options considered

| Option | For | Against |
|---|---|---|
| Serverless PostgreSQL, pay per use | Point-in-time restore with 7 days of history is part of the plan and billed per GB; storage is kept across availability zones; scales down when idle; branches give each preview its own copy | Cold start after idle; usage-based bill needs an alert |
| Bundled backend platform with PostgreSQL | Login, storage and database in one place; fixed entry price of about 25 a month | Point-in-time recovery is a separate add-on at about 100 a month, twice the whole budget; daily backups alone do not meet a 5-minute RPO |
| PostgreSQL or SQLite on one rented server | Lowest fixed cost | Backups, patching and failover become one person's job; a single machine is a single point of failure, the wrong trade at C2 |
| A document database | Flexible records | No transactional no-overlap guarantee without extra machinery; harder to leave |

Prices were read from the providers' pricing pages on 2026-12-17.

## Consequences

- The no-overlap rule, tenant isolation and the jobs table all live in one database, so one backup covers everything.
- Application code must use pooled connections and keep transactions short.
- Cost follows usage; a spending alert and the scale-to-zero setting are the levers.
- Standard PostgreSQL keeps the exit open: a dump and restore moves the data to any provider.

## Revisit when

Stored data passes 50 GB, database compute cost passes about 60 a month, or a compliance requirement (for example a clinic bound by US health-privacy law) needs a plan with different agreements.

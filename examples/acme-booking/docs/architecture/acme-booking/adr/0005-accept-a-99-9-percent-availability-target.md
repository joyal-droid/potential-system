# ADR-0005: Accept a 99.9 percent availability target

- Status: Accepted by the owner against the default
- Date: 2026-12-17

## Context

The system is criticality C2 because it stores health-related personal data. The usual availability target at that level is 99.95% or better, with an on-call rota. The founder is the only engineer and there is no revenue yet. During intake the founder said that when the site is down, clinics go back to taking bookings by phone: costly and annoying, but nobody is harmed and no data is at risk.

The recommendation was to state the higher target only if it could be staffed honestly, and otherwise to record the lower one openly rather than promise what one person cannot deliver.

## Decision

We will target 99.9% monthly availability for the booking page (about 43 minutes of downtime allowed), with one person on call on a best-effort basis outside 08:00 to 20:00. Data protection and recovery keep their C2 targets: at most 5 minutes of data lost and service restored within an hour.

## Options considered

| Option | For | Against |
|---|---|---|
| 99.9% with one person on call | Honest for the team that exists; managed services recover from most failures unattended | A night-time incident may last hours |
| 99.95% with a paid on-call backup | Matches the usual C2 target | No budget for a second responder; a promise without the people behind it |
| 99.95% by adding a second region | Survives a regional outage | Doubles hosting and adds data replication and failover that one person must test and maintain |

## Consequences

- Clinics are told the target, the support hours and the phone fallback in the service terms.
- The public booking page is statically generated and shows the clinic's phone number even when the application or database is down.
- A trusted contact holds break-glass instructions for the provider accounts.
- This is recorded under accepted deviations in the design, and in the project profile.

## Revisit when

A clinic asks for an uptime commitment in its contract, 20 clinics are live, or a second engineer joins.

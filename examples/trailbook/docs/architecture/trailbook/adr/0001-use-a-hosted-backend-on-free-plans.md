# ADR-0001: Use a hosted backend on free plans

- Status: Accepted
- Date: 2026-12-18

## Context

About 80 club members, 30 on a busy day, and no money. The capacity estimate gives 0.06 requests a second at peak. One volunteer developer knows React and has never run a server. The sizing profile is Load S, Criticality C0, Team T0, Budget B0.

## Decision

We will build static pages that talk directly to a hosted PostgreSQL backend with built-in sign-in and row-level access rules, all on free plans, and add a weekly backup because the free database plan has none.

## Options considered

| Option | For | Against |
|---|---|---|
| Hosted backend on a free plan, static pages | Nothing to operate; safe sign-in included; ordinary PostgreSQL that can be exported and moved | Sleeps after a week idle; no backups of its own; access rules are the whole security boundary and must be tested |
| One small rented server | Never sleeps; full control | Costs a few a month; patching, backups and outages become a volunteer's job |
| A full-stack framework on a free app host | Conventional server code | Free app hosts also sleep; adds server code this product does not need |
| A shared spreadsheet and a photo album | Free and already familiar | No per-member ownership, awkward on phones, and the reason the club asked for something better |

## Consequences

- The first visit after a quiet week is slow or fails once; the page says so.
- Access rules need tests, and those tests run on every change.
- A weekly backup job and one tested restore are part of the build, not an extra.
- Moving to the paid plan later is a setting, not a rebuild.

## Revisit when

The site is found asleep twice in a season, members ask for it to be reliable, or logic appears that rules and small functions cannot express.

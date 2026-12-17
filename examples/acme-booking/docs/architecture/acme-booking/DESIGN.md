# Acme Booking: System Design

| | |
|---|---|
| Status | Draft v0.1 |
| Date | 2026-12-17 |
| Authors | Requested by the founder (solo developer). Drafted with the system-design skill; not yet reviewed by a second person |
| Sizing profile | Load S · Criticality C2 · Team T0 |
| Doc depth | standard |

**How to read this.** New to system design? Read section 1, the complexity budget in section 4.3 and the next steps in the last section; the glossary at the end explains every technical term used here. The other sections are reference material for when you build and run the system. Day-to-day operating instructions are in [RUNBOOK.md](RUNBOOK.md).

## 1. Summary

> **In plain words:** Acme Booking lets a clinic put its free appointment times online, and lets a patient pick one and pay a deposit without creating an account. It is one web application and one database, both rented from companies that keep them running, so there are no servers to look after. Card payments happen on the payment company's own page and the deposit goes straight to the clinic, so Acme never sees a card number and never holds anyone's money. There is deliberately no mobile app, no text-message reminders, no separate search or caching system and no second copy of the application in another country; section 4.3 says what would make each one worth adding. Running it should cost about 55 a month during the pilot, most of it email and hosting.

For a technical reader: a modular monolith (one Next.js application) on a managed application platform, a managed serverless PostgreSQL database in an EU region with point-in-time restore, background work driven by a jobs table in the same database, a hosted checkout for deposits, and a transactional email service. The database enforces the two rules that must never break: a time slot cannot be taken twice, and a clinic sees only its own data.

| Key decision | Choice | Main reason |
|---|---|---|
| Architecture style | One deployable application with internal modules | One developer; about 4 requests a second at peak. See [ADR-0001](adr/0001-use-a-modular-monolith.md) |
| System of record | PostgreSQL, managed and serverless, EU region | Bookings need transactions and a no-overlap rule; point-in-time restore fits the budget. See [ADR-0002](adr/0002-use-managed-serverless-postgresql-with-point-in-time-restore.md) |
| Payments | Hosted checkout; the clinic is the merchant | Card data and money stay with the payment provider. See [ADR-0003](adr/0003-take-deposits-through-hosted-checkout-paid-to-the-clinic.md) |
| Double-booking protection | A database exclusion constraint on a held or confirmed slot | The guarantee holds even if application code has a bug. See [ADR-0004](adr/0004-prevent-double-booking-in-the-database.md) |
| Availability target | 99.9%, lower than usual for this criticality | The sensitivity is in the data, not in uptime; recorded as an accepted deviation in section 16 |

## 2. Context and goals

_Why this matters: a design is only "good" relative to what it is for. Non-goals are what keep the system small._

Small physiotherapy and dental clinics in the EU take bookings by phone and lose income to no-shows. Acme Booking gives each clinic a public booking page. Patients choose a time and pay a deposit; staff see the day's schedule and handle cancellations and refunds. One developer builds and runs it, with a pilot of five clinics planned eight weeks from now.

**Goals**

- A patient can book and pay a deposit in under two minutes on a phone, without an account.
- A slot can never be sold twice, and a deposit can never be taken without a confirmed booking or an automatic refund.
- A clinic can only ever see its own patients and bookings.
- One person can run it in a few hours a week for about 50 a month.

**Non-goals**

- No clinical records, treatment notes or reason for visit. The system stores the minimum needed to keep an appointment.
- No native mobile apps and no text-message reminders in the first year.
- No holding of funds, payouts or invoicing: the payment provider does those for the clinic.
- No support for clinics outside the EU until the open question on US health-privacy rules is settled.

**Success measures**

- Five pilot clinics live by week 8; 40 clinics by month 12.
- Fewer than 1 in 10,000 bookings need manual correction.
- No-show rate at pilot clinics falls by a third within three months.

## 3. Requirements

_Why this matters: every later choice traces back to a line in this section. If a requirement is wrong, the design is wrong in the same place._

### 3.1 Functional

| # | Capability | Priority |
|---|---|---|
| F1 | Clinic staff define practitioners, services (duration, deposit amount) and weekly opening hours | Must |
| F2 | A public page per clinic shows free times for the next 30 days | Must |
| F3 | A patient holds a time, pays the deposit on the provider's checkout page and receives a confirmation email | Must |
| F4 | Staff see today's and upcoming bookings, cancel, mark attended or no-show, and refund a deposit | Must |
| F5 | Reminder email 24 hours before the appointment, with a cancel link | Must |
| F6 | The patient can cancel through a signed link up to the clinic's cut-off | Should |
| F7 | Clinic owner invites staff and sets roles (owner, receptionist) | Should |
| F8 | Export of bookings for the clinic's accounts | Later |
| F9 | Calendar sync with the practitioner's own calendar | Later |

### 3.2 Quality attributes

| Attribute | Target | In plain words | How it is measured |
|---|---|---|---|
| Availability | 99.9% a month for the booking page (down at most about 43 minutes) | If it is down, clinics fall back to the phone. Annoying and costly, not dangerous | External uptime check every minute |
| Latency | 95% of page requests under 500 ms at the server; booking page usable within 2.5 s on a mid-range phone | Patients book on phones, often on mobile data | Platform request metrics; a monthly test on a throttled connection |
| Data loss tolerated (RPO) | 5 minutes | Losing a morning of bookings would mean patients turning up to find no record | Point-in-time restore window; quarterly restore drill |
| Time to recover (RTO) | 1 hour | A clinic can run on the phone for an hour, not for a day | Timed restore drill |
| Consistency | Strong for bookings and payments; a few seconds of delay is fine for everything else | Two people must never get the same slot | Automated test that races 50 simultaneous bookings for one slot |
| Security / compliance | GDPR, treating appointment data as health-related personal data; no card data handled | The fact that a named person has an appointment at a clinic is sensitive | Checklist in section 12; yearly review |

### 3.3 Constraints

- One developer, strong in TypeScript and React, comfortable with SQL. No operations experience.
- Running budget: about 50 a month until there is revenue (budget band B1).
- Pilot in eight weeks.
- EU clinics only at launch: data stays in an EU region.
- PostgreSQL preferred by the developer; nothing else is fixed.

### 3.4 Assumptions

| ID | Assumption | Basis | If wrong | How to validate |
|---|---|---|---|---|
| A1 | 40 clinics by month 12 with about 60 bookings a day each; about 3,000 people use the system on a busy day | Developer's plan | Ten times more is still load tier S or low M; nothing structural changes | Count bookings per clinic during the pilot |
| A2 | Each person makes about 20 page or data requests and 3 changes a day | Default for a booking product | Costs scale with requests; the design does not | Platform request metrics |
| A3 | The busiest five minutes are five times the average, when clinics release the week's slots | Estimate | A sharper spike is absorbed by the platform; the database has more than 100 times headroom | Watch peak requests a second in the first month |
| A4 | Pilot clinics are in the EU and none is bound by US health-privacy law (HIPAA) | Developer's statement | Provider plans and cost change substantially; see section 16 | Ask each clinic before signing |
| A5 | The hosted checkout can be set to expire when the hold expires, or a hold of 30 minutes is acceptable | Not verified | Hold length changes; no structural change | Read the provider's documentation in phase 1 |
| A6 | The hosting plan allows a scheduled trigger every minute | Not verified | Use a database scheduler or an external scheduler instead | Check the plan in phase 1 |
| A7 | The hosting platform restarts the application in another availability zone if one fails, without action from us | Provider's documented behaviour, not verified in this review | Add a second region or accept longer outages | Confirm in the provider's documentation before launch |

## 4. Sizing

_Why this matters: the size of the system decides how much machinery it deserves. Too much machinery costs months and money; too little breaks when users arrive or when something fails._

### 4.1 Capacity estimate

From `scripts/estimate.py` on 2026-12-17; inputs are in [design-inputs.json](design-inputs.json).

| Input | Value | Source |
|---|---|---|
| Daily active users | 3,000 | Developer's 12-month plan (A1) |
| Requests per user per day | 20 reads, 3 writes | Assumption A2 |
| Peak factor | 5 | Assumption A3 |
| Record size | 1 KB | Default |
| Growth | 3 times a year for 3 years | Developer's ambition, treated as an upper bound |

| Metric | Per day | Average | Peak |
|---|---|---|---|
| Reads | 60,000 | 0.69/s | 3.47/s |
| Writes | 9,000 | 0.1/s | 0.52/s |
| Total | 69,000 | 0.8/s | 3.99/s |

| Year | Daily users | Peak requests/s | Peak writes/s | Stored data | Load tier |
|---|---|---|---|---|---|
| 1 | 3,000 | 3.99 | 0.52 | 4.93 GB | S |
| 2 | 9,000 | 12 | 1.56 | 19.7 GB | S |
| 3 | 27,000 | 35.9 | 4.69 | 64.1 GB | M |

What this means: at its 12-month target the whole product produces about four requests a second at its busiest. A single small database handles thousands. Capacity is not the problem to solve here; correctness, privacy and recovery are. The move to tier M in year 3 comes from stored data passing 50 GB and from user count, both of which a larger database plan absorbs without a change of architecture.

### 4.2 Sizing profile

| Axis | Value | What it drives in this design |
|---|---|---|
| Load | S | One application and one database. No cache server, no read replicas, no message broker |
| Criticality | C2 | Set by health-related personal data, not by traffic. Drives tenant isolation enforced in the database, point-in-time restore with a rehearsed recovery, an audit trail, a written threat model and payment-integrity checks |
| Team | T0 | One deployable, managed services for everything, nothing that needs a person to keep it alive |
| Budget | B1 | Rent pay-per-use services; the first money goes to the database and to email |

Criticality is applied where the harm is. Confidentiality and integrity of patient data get the full C2 treatment. Availability is set at 99.9% rather than the 99.95% usual at C2, because an outage sends clinics back to the phone; that choice is recorded as an accepted deviation in section 16.

### 4.3 Complexity budget

**Built now**

| Component | What earns it at this size |
|---|---|
| One web application (modular monolith) | One developer and four requests a second: a single deployable is the least to build, test and run |
| Managed PostgreSQL with point-in-time restore | Bookings and payments need transactions and a no-overlap rule; the 5-minute data-loss target needs continuous backup, which this plan includes |
| Jobs table and a scheduled trigger | Emails, hold expiry, reminders and reconciliation must not run inside a patient's request and must survive a failed attempt |
| Hosted checkout with verified notifications | Keeps card data and money out of the system entirely; the only safe way to take payments at this team size |
| Row-level security in the database | A bug in one query must not show one clinic another clinic's patients; at C2 this cannot rest on application code alone |
| Audit log table | Sensitive personal data: who viewed, exported, refunded or changed what must be answerable |
| CDN and TLS from the hosting platform | Comes with the platform at no extra cost or work |
| Preview environment with a database branch | Every change, especially a migration, is tried against a copy before production |

**Deliberately not built**

| Not building | Cheaper option used instead | Add it when (trigger) |
|---|---|---|
| Shared cache server | Static generation for the clinic's public page; indexed queries for free times | 95th-percentile response for the free-times query stays above 300 ms for a week, or database CPU averages above 60% in clinic hours |
| Message broker or event stream | Jobs table in PostgreSQL, claimed with row locks | More than about 50 jobs a second sustained, or a second service needs the same events |
| Read replicas | The primary database | Reporting queries slow down bookings, or database CPU stays above 60% after query tuning |
| Separate services (microservices) | Modules inside one application with enforced import rules | A second team needs to deploy independently, or one part needs very different scaling |
| Second region | One EU region across availability zones, plus point-in-time restore | A clinic contract requires surviving the loss of a region, or clinics outside Europe join |
| Text-message reminders | Email reminders | Pilot data shows email reminders do not reduce no-shows; then price per message is added to the clinic's plan |
| Native mobile apps | A responsive website | Clinics ask for staff notifications that a website cannot deliver |
| Hosted login service | An open-source authentication library storing sessions in our database | Clinics require single sign-on, or account security work exceeds a day a month |
| Search engine | SQL queries by name, date and phone | A clinic has more than about 100,000 patients, or staff need fuzzy matching SQL cannot give |
| Data warehouse | SQL on the main database, off-peak | Reporting needs across all clinics become a product feature |
| Double-entry ledger | One payment record per deposit, reconciled daily against the provider | The system starts to hold balances, split payments or pay out to clinics itself |

**Floor for this criticality (not skipped)**

- [x] Automated backups with a tested restore: continuous backup with 7 days of history; a restore drill before launch and every quarter (RUNBOOK section 5).
- [x] Encrypted transport: TLS everywhere, enforced by the platform and required on the database connection.
- [x] Proven authentication: a maintained library; staff use passkeys or a password plus a one-time code. No home-made password handling.
- [x] Secrets outside the repository, in the platform's encrypted environment settings; a secret scan runs on every change.
- [x] Least-privilege database access: the application role cannot bypass row-level security or change the schema; migrations use a separate role.
- [x] Error reporting and an uptime check that alert the developer's phone.
- [x] Rollback: every deploy is immutable; the previous one can be promoted in one click. Migrations are backward compatible.
- [x] Input validation at every boundary with a schema library; weekly dependency updates.
- [x] Pre-production environment: preview deployments with a database branch.
- [x] Reviewed, versioned migrations, checked in a preview before production.
- [x] Rate limiting and abuse protection on the public booking endpoints (section 8).
- [x] Timeouts, retries with backoff and idempotent handling for the payment and email providers (section 9).
- [x] Availability target with an alert on it (99.9%; see the accepted deviation).
- [x] Audit trail for staff and administrative actions.
- [x] Retention and deletion path: personal details erased 24 months after the appointment unless the clinic sets a shorter period; export and erase on request.
- [x] Operating guide: [RUNBOOK.md](RUNBOOK.md).
- [x] Availability zones: the database provider stores data across zones; the application runs on the platform's managed compute (assumption A7 to confirm).
- [x] Recovery objectives (RPO 5 minutes, RTO 1 hour) with a rehearsed recovery.
- [x] Payment integrity: idempotency keys on every provider call, signature-verified notifications stored and de-duplicated, daily reconciliation.
- [x] Encryption at rest with provider-managed keys for the database and backups; reads and exports of patient data are written to the audit log.
- [x] Threat model and GDPR mapping (section 12).
- [x] Load and failure testing before launch (section 15, phase 3).
- [ ] On-call ownership and an incident process: one person, best effort outside 08:00 to 20:00. Partly covered; see the accepted deviation.

## 5. Architecture overview

_Why this matters: this is the map. Everyone who works on the system should be able to redraw it from memory._

The style is a **modular monolith**: one application, deployed as a unit, whose code is divided into modules with clear boundaries. It fits because there is one developer and very little load; every extra deployable would be something more to secure, monitor and pay for, with no benefit at this size. The modules are the seams along which the system could later be split if a second team ever needs it.

![System map](atlas/system-map-light.svg)

Interactive version, with every part explained and the journeys playable: [atlas/index.html](atlas/index.html)

| Component | Responsibility | Owns | Depends on |
|---|---|---|---|
| Booking site | Public pages where a patient picks a time and starts payment | Nothing durable | Application |
| Staff console | Signed-in pages where clinic staff manage schedules and bookings | Nothing durable | Application |
| Application (Next.js) | All business rules, in modules: clinics, booking, payments, notifications, identity, audit | No state of its own; any copy can serve any request | Database, payment provider, email service |
| Job runner | Runs due jobs once a minute: expire holds, send emails, reminders, reconciliation, retention | Nothing; reads the jobs table | Database, payment provider, email service |
| PostgreSQL database | The only place data lives. Enforces no-overlap and clinic isolation | All tables in section 7 | Nothing |
| Payment provider | Hosted checkout, refunds, payment to the clinic's account | Card data and money | Notifies the application |
| Email service | Sends confirmations, reminders and sign-in messages | Delivery status | Nothing |
| Error tracker and uptime monitor | Tell the developer when something is wrong | Error and uptime history | Nothing |

In plain words: the job runner is the same application code started by a timer instead of by a visitor. It is listed separately because it is where everything that is slow or might fail is done.

Module rules inside the application: a module exposes a small set of functions; other modules call those and never read its tables directly; `payments` and `booking` communicate through explicit functions and through the jobs table. A lint rule fails the build when an import crosses a boundary.

## 6. Technology stack

_Why this matters: each choice here is something the team has to learn, pay for and keep running. Fewer, well-understood pieces beat many fashionable ones._

The starting point is the "framework on a platform" kit from the lean-stack guide: a full-stack framework the developer already knows, on a platform that builds from Git, with serverless PostgreSQL.

| Layer | Choice | Why | Alternatives considered | Revisit when |
|---|---|---|---|---|
| Language and framework | TypeScript with Next.js 16 (current stable line), server-rendered pages and server routes | The developer knows it well; one codebase for pages and server logic; nothing new to learn in an eight-week build | A separate API and single-page app (two things to deploy for no gain); a different framework the developer does not know | The front end and the back end need to be released by different people |
| Hosting | Managed application platform, EU region, paid plan (Vercel Pro: 20 a month per developer including usage credit) | Builds and previews from Git, TLS, CDN and rollback with no servers to care for; a paid plan avoids the usage caps of a free plan for a product that takes payments | One small server (cheapest, but patching, backups and failover become one person's job, the wrong trade at this criticality); an edge-only platform (runtime limits for database-heavy code) | Monthly usage charges pass about 100, or a clinic contract requires a region or agreement the plan cannot give |
| Database | Managed serverless PostgreSQL in an EU region (Neon, pay-per-use plan), pooled connections | Transactions and exclusion constraints for bookings; point-in-time restore with 7 days of history is part of the plan and billed per GB, so the 5-minute target fits the budget; scales down when idle | A bundled backend platform (its point-in-time recovery is a separate add-on at about 100 a month, twice the whole budget); SQLite on a server (no managed recovery); a document database (no transactional no-overlap rule) | Stored data passes 50 GB, compute cost passes about 60 a month, or a compliance requirement needs a higher plan |
| Data access and migrations | A typed SQL toolkit with versioned SQL migration files (Drizzle) | Migrations are plain SQL that can be reviewed; types catch mistakes at build time | A heavier ORM (hides the SQL that matters here); hand-written SQL only (no type safety) | The toolkit blocks a needed PostgreSQL feature |
| Sign-in | Better Auth library, sessions stored in PostgreSQL; passkeys, or password plus one-time code, for staff. Patients have no accounts and act through signed links | A maintained library avoids writing security code, costs nothing and keeps user data in our database; staff accounts need a strong second factor | A hosted login service (multi-factor sits on a paid plan from about 20 a month, a large share of the budget); writing our own (never) | Clinics ask for single sign-on, or auth upkeep exceeds a day a month |
| Payments | Hosted checkout with connected accounts, charged directly to the clinic (Stripe Connect) | No card data touches the system; the clinic is paid by the provider; refunds and disputes are handled in the provider's tools | Collecting deposits ourselves and paying out (would make us hold money and need a ledger); bank transfers (no automation) | A clinic needs a payment method the provider lacks |
| Email | Transactional email API (Resend, 20 a month for 50,000 messages) | About 18,000 messages a month in the pilot exceeds any free allowance; delivery and bounce reporting are needed for reminders to work | Sending from our own mail server (deliverability is a full-time problem) | Volume passes 50,000 a month; compare usage-priced providers then |
| Background work | Jobs table in PostgreSQL, run by the platform's scheduled trigger every minute | A few thousand jobs a day; a job is written in the same transaction as the change that causes it, so none is lost | A hosted queue (one more service for a load a table handles); doing the work inside the request (slow and fragile) | Sustained 50 jobs a second, or jobs need to start within seconds rather than within a minute |
| Validation and testing | Schema validation at every input (Zod); unit and database tests (Vitest); a browser test of the booking flow (Playwright) | The no-overlap and isolation rules are tested against a real database on every change | Manual testing only (does not catch the race conditions that matter) | Not applicable |
| Delivery pipeline | GitHub Actions: format, lint, types, tests, secret scan, dependency audit; deploy on merge | Free allowance covers a private repository of this size; a red check blocks the merge | The platform's own checks only (no database tests) | Build minutes exceed the free allowance |
| Monitoring | Hosted error tracker (free plan to start), external uptime check, the platform's logs and metrics | Enough to know within a minute that booking is broken, with nothing to run | A full observability stack (more to operate than the product itself) | A problem takes more than an hour to diagnose with what exists |

Versions, pricing and licences checked on: 2026-12-17, from the providers' own pricing pages (hosting, database, email, bundled-backend comparison) and release notes (Next.js 16.5 was the newest stable release found; the Auth.js project is now maintained by the Better Auth team). Not verified: the payment provider's fees and checkout-expiry limits, the error tracker's free-plan limits, the scheduled-trigger frequency on the hosting plan, and zone failover behaviour on the hosting platform. These are listed as open questions. Pin exact versions in the lockfile when the project is created.

## 7. Data design

_Why this matters: code is easy to change, data is not. Mistakes in how data is stored are the most expensive ones to fix later._

```mermaid
erDiagram
  clinic ||--o{ practitioner : "works at"
  clinic ||--o{ service : "offered by"
  clinic ||--o{ patient : "known to"
  practitioner ||--o{ booking : "with"
  service ||--o{ booking : "for"
  patient ||--o{ booking : "made by"
  booking ||--o{ payment : "deposit for"
  clinic ||--o{ staff_user : "works at"
  staff_user ||--o{ audit_log : "done by"
  clinic {
    uuid id PK
    text name
    text slug UK
    text time_zone
    text payment_account
    int retention_months
  }
  practitioner {
    uuid id PK
    uuid clinic_id FK
    text name
    jsonb weekly_hours
    boolean active
  }
  service {
    uuid id PK
    uuid clinic_id FK
    text name
    int duration_min
    int deposit_cents
  }
  patient {
    uuid id PK
    uuid clinic_id FK
    text name
    citext email
    text phone
  }
  booking {
    uuid id PK
    uuid practitioner_id FK
    uuid service_id FK
    uuid patient_id FK
    tstzrange during
    text status
    timestamptz hold_expires_at
  }
  payment {
    uuid id PK
    uuid booking_id FK
    text provider_ref UK
    int amount_cents
    text status
    timestamptz paid_at
  }
  staff_user {
    uuid id PK
    uuid clinic_id FK
    text email UK
    text role
  }
  audit_log {
    uuid id PK
    uuid staff_user_id FK
    text action
    text subject
    timestamptz at
  }
```

The interactive page shows the same records as cards, with a plain-language note on each (Data tab).

Everything lives in one PostgreSQL database. Every table that holds clinic data carries a `clinic_id`, and row-level security policies compare it with a setting the application fixes at the start of each transaction from the signed-in session. A query that forgets its filter returns nothing instead of another clinic's rows.

| Data domain | Store | Access pattern | Consistency | Retention |
|---|---|---|---|---|
| Clinics, practitioners, services, opening hours | PostgreSQL | Read on every booking page; changed rarely | Strong | Life of the clinic's account plus 90 days |
| Bookings | PostgreSQL | Read by time range per practitioner; written a few times each | Strong, with an exclusion constraint | Personal fields erased after 24 months; anonymous row kept for statistics |
| Patients (name, email, phone, per clinic) | PostgreSQL | Looked up by email within a clinic | Strong | Erased with the last booking, or on request |
| Payments (provider references, amount, status) | PostgreSQL | Written by provider notifications; read by staff | Strong; the provider is the source of truth for money | 7 years of financial fields, without patient contact details |
| Provider notifications received | PostgreSQL | Insert once, de-duplicated on the provider's event ID | Strong | 90 days |
| Jobs and outgoing email | PostgreSQL | Claimed by the job runner with row locks | Strong; each job runs at least once and is safe to repeat | 30 days after completion |
| Audit log | PostgreSQL, append-only for the application role | Written on every staff action and every read or export of patient lists | Strong | 24 months |
| Staff users and sessions | PostgreSQL | Read on every signed-in request | Strong | Until the account is removed |

Key design points:

- **No double booking.** `booking` has an exclusion constraint: for one practitioner, the time ranges of rows whose status is `held` or `confirmed` may not overlap. The database rejects the second of two simultaneous attempts whatever the application does.
- **Holds.** Choosing a time creates a `held` booking with an expiry. The job runner expires unpaid holds, which frees the time.
- **Times** are stored in UTC with the clinic's time zone name on the clinic, so daylight-saving changes cannot shift an appointment.
- **Identifiers** are random UUIDs, so one clinic's links reveal nothing about another's volume.
- **Indexes** that the hot queries need: bookings by practitioner and start time; bookings by clinic and day; patients by clinic and lower-cased email; jobs by due time where not done.
- **Minimisation.** No reason for visit, no notes, no date of birth. The service name ("Initial assessment, 45 min") is the most clinical thing stored.
- **Schema changes** are versioned SQL migrations, written so the previous version of the application keeps working (add first, switch, remove later), and tried on a database branch in a preview before production.
- **Deletion.** A nightly job erases personal fields past retention. An erase request from a clinic removes the patient row and blanks personal fields on their bookings, and is recorded in the audit log.

## 8. Interfaces

_Why this matters: interfaces are promises to other people and programs. They are hard to change once someone depends on them._

There is no public API for third parties. The browser talks to the application through server-rendered pages and a small set of JSON routes under `/api`, all on the same origin. Staff routes need a session; patient routes need either nothing (browsing) or a signed, expiring link token (managing one booking). Errors use one JSON shape with a stable code. Lists are paginated by cursor.

| Interface | Purpose | Notes |
|---|---|---|
| `GET /c/{clinic}` | Public booking page | Statically generated, refreshed when the clinic changes its details |
| `GET /api/clinics/{id}/free-times?service=&from=&to=` | Free times for a service | Not cached for longer than 10 seconds; limited to 60 requests a minute per address |
| `POST /api/bookings/holds` | Hold a time and get a checkout link | Requires an `Idempotency-Key`; at most 2 active holds per email and 5 per address; bot check on the form |
| `POST /api/webhooks/payments` | Notifications from the payment provider | Signature verified; stored and de-duplicated before any processing; answers quickly and processes in a job |
| `GET /b/{token}` and `POST /api/bookings/{token}/cancel` | A patient views or cancels a booking | Token is signed, single-purpose and expires after the appointment |
| `GET /api/staff/bookings?day=` | The day's schedule | Session required; row-level security limits it to the clinic |
| `POST /api/staff/bookings/{id}/cancel`, `/attended`, `/no-show`, `/refund` | Staff actions | Each writes an audit entry; refund calls the provider with an idempotency key |
| `PUT /api/staff/availability` | Opening hours and time off | Owner or receptionist role |
| `POST /api/internal/jobs/run` | Scheduled trigger for the job runner | Accepts only the platform's signed scheduler request |

## 9. Key flows

_Why this matters: following one request from start to finish is the fastest way to understand a system, and the best way to find where it can fail._

### 9.1 Booking with a deposit

![Booking with a deposit](atlas/flow-booking-light.svg)

The numbers on the picture match the steps below. The interactive page plays the journey step by step.

1. The patient picks a free time on the clinic's page.
2. The site asks the application to hold that time.
3. The application inserts a `held` booking that expires in 30 minutes. If someone else got there first, the database refuses the insert and the patient is shown the next free times.
4. The application asks the payment provider for a checkout session for the deposit, charged to the clinic's account, using the booking ID as the idempotency key.
5. The patient pays on the provider's page.
6. The provider notifies the application. The notification's signature is checked, it is stored, and a job is queued. The provider gets its answer immediately.
7. The job runner, in one transaction, records the payment and marks the booking `confirmed`.
8. The job runner sends the confirmation email. The patient's confirmation page reads the booking status.

When something fails:

- **Provider unreachable at step 4:** the call times out after 10 seconds and is retried twice with backoff. If it still fails the hold is released and the patient is asked to try again. No money has moved.
- **Notification delayed or lost at step 6:** the confirmation page asks the provider for the session status directly, and a reconciliation job every 15 minutes checks unpaid holds against the provider. The provider also retries notifications for days.
- **Notification delivered twice:** the stored event ID is unique, so the second copy is ignored.
- **Email service down at step 8:** the email stays queued and is retried with backoff for 24 hours. The booking is confirmed regardless.

### 9.2 Payment arrives after the hold has expired

![Payment arrives after the hold expired](atlas/flow-late-payment-light.svg)

This is the path where money and a booking can disagree, so it is designed and tested on purpose.

1. The hold expires; the job runner marks the booking `expired` and the time becomes free.
2. A payment notification for that booking arrives late.
3. The job tries to confirm the booking again inside a transaction. If the time is still free, the exclusion constraint allows it and the booking becomes `confirmed`.
4. If someone else now holds the time, the job refunds the deposit through the provider (idempotency key: booking ID plus "refund"), marks the payment `refunded` and emails the patient an apology with a link to rebook.
5. Every such case is written to the audit log and counted. More than one a week means the hold is too short.

### 9.3 Booking lifecycle

```mermaid
stateDiagram-v2
  [*] --> held
  held --> confirmed: deposit paid
  confirmed --> attended: staff marks attended
  held --> expired: 30 minutes without payment
  expired --> confirmed: late payment and the time is still free
  confirmed --> cancelled: cancelled
  confirmed --> no_show: staff marks no-show
  attended --> [*]
  cancelled --> [*]
  no_show --> [*]
```

A booking is `held`, then `confirmed`, and ends as `attended`, `no_show` or `cancelled`. An unpaid hold ends as `expired`. Only the transitions drawn are allowed; the application checks the current status in the same statement that changes it, so two staff members clicking at once cannot both succeed.

## 10. Scalability and performance

_Why this matters: growth should be a series of planned, cheap steps, each taken when a measurement says so, not a rewrite._

The first limit this system will meet is not traffic. It is database connections from many short-lived application instances, which is why connections go through the provider's pooler from day one. After that, the free-times query is the hottest path.

Latency budget for the free-times request (target 500 ms at the 95th percentile): network and platform 100 ms, application 50 ms, database query 50 ms, leaving more than half as margin for a cold start.

| Step | Trigger (measured) | Change |
|---|---|---|
| 0. Launch | None | One application on the platform, smallest database size that never drops a connection in a load test at 40 requests a second (10 times the estimated peak) |
| 1. Tune | Free-times query above 300 ms at the 95th percentile | Check the query plan and indexes; precompute free times per practitioner per day in a table refreshed on change |
| 2. Bigger database | Database CPU above 60% in clinic hours for a week, or stored data above 50 GB | Raise the compute size; partition bookings by year |
| 3. Cache | Step 1 and 2 done and reads still dominate | Add a shared cache for free times with a 10-second lifetime and delete-on-change |
| 4. Read replica | Reporting disturbs bookings | Move reports to a replica |
| 5. Split the job runner | Jobs wait more than 5 minutes at peak | A separate worker process with a queue |

Caching today: the clinic's public page is generated ahead of time and served from the CDN; free times are always read fresh, because showing a time that is gone is worse than a slightly slower page.

## 11. Reliability

_Why this matters: everything fails eventually. What matters is how quickly it is noticed, how much is lost and how fast service returns._

Service level objective: 99.9% of booking-page checks succeed each month, which allows about 43 minutes of failure. If more than half of that error budget is used in a month, feature work stops until the cause is fixed.

| Failure | How we notice | Impact | What happens next |
|---|---|---|---|
| A bad release | Error tracker alert; uptime check | Booking broken for some or all | Promote the previous deployment (one click, under 2 minutes); fix forward later |
| A bad migration | Preview check before release; errors after | Could corrupt or block bookings | Migrations are backward compatible, so roll the application back first; restore to a point in time only if data was damaged |
| Database unavailable | Uptime check fails; database errors | No bookings; staff cannot see schedules | The provider restarts compute, usually within seconds to minutes. Pages show "call the clinic" with the phone number, which is on the statically generated page and still loads |
| Data deleted or corrupted by a bug or a person | Reconciliation mismatch; a clinic reports it | Wrong or missing bookings | Restore a copy to the minute before, compare, and repair the affected rows (RUNBOOK section 5) |
| Payment provider down | Timeouts on checkout creation | New deposits fail | Holds are released, patients are told to retry; existing bookings unaffected |
| Email service down | Send failures in the jobs table | Confirmations and reminders late | Automatic retries for 24 hours; the confirmation page still shows the booking |
| Notification from the provider missed | Reconciliation job finds a paid session with an unconfirmed booking | A patient paid but has no confirmation | Reconciliation confirms or refunds within 15 minutes |
| Hosting region outage | Uptime check | Full outage | Accepted at this size: status message to clinics, wait for the provider. Data is safe in the database provider's zones |
| The developer is unreachable | Not applicable | Slower response | Clinics have a status page and the phone fallback; a trusted contact holds break-glass instructions (RUNBOOK section 4) |

Backups: the database keeps a continuous history for 7 days, which covers the 5-minute RPO. A weekly logical export is also written, encrypted, to object storage with a different provider, so that a mistake or account problem with the database provider is not fatal. The RTO of 1 hour is met by restoring to a new branch and switching the connection string; the drill is timed each quarter.

## 12. Security and privacy

_Why this matters: a breach or a data-protection failure can end a product faster than any outage._

**Who can do what.** Staff sign in with a passkey, or with a password and a one-time code from an authenticator app. Sessions are server-side, stored in the database, in secure same-site cookies, and expire after 12 hours of inactivity. Roles are owner and receptionist; the role and the clinic come from the session, never from the request. Patients have no accounts: they act through signed, expiring links sent to their email. The founder's own access to production data goes through a separate admin role with a second factor, and every use is audited.

**Tenant isolation.** Row-level security on every clinic table, with a test suite that signs in as clinic A and tries to read and change clinic B's rows through every route.

**Data classes.**

| Class | Examples | Protection |
|---|---|---|
| Health-related personal data | Patient name, contact details, the fact and time of an appointment | Encrypted in transit and at rest; isolated per clinic; minimised; access audited; erased on schedule; never in logs or error reports |
| Payment data | Provider references, amounts | No card numbers ever reach the system; references are not secret but are clinic-scoped |
| Credentials and secrets | Session tokens, provider keys, signing keys | Platform's encrypted settings; rotated yearly and whenever someone with access leaves; a secret scan on every change |

**Threat model (short).**

| Threat | Mitigation |
|---|---|
| One clinic reads another's patients through a flawed query or a guessed ID | Row-level security; random IDs; isolation tests in the pipeline |
| A staff account is taken over | Passkeys or a second factor; sign-in rate limits; alert email on a new device; audit log |
| Fake payment notifications confirm unpaid bookings | Signature verification; the amount and booking are checked against the provider before confirming |
| Slots blocked by automated fake holds | Limits per email and address; bot check; 30-minute holds; alert on an unusual hold-to-payment ratio |
| A patient's booking link is forwarded or leaked | Links are single-purpose, expire, and show the minimum (time and clinic, no contact details) |
| Injection or malicious input | Parameterised queries only; schema validation; output escaping from the framework; a content security policy |
| A vulnerable dependency | Lockfile, weekly automated update requests, audit in the pipeline, few dependencies |
| Personal data leaks through logs or error reports | Structured logging with an allow-list of fields; scrubbing rules in the error tracker |

**What GDPR changes in the design.** Clinics are the controllers and Acme is their processor: a data processing agreement with each clinic and with each provider that stores personal data (hosting, database, email, error tracking). Data stays in EU regions. Appointment data is treated as health-related and so as special-category data, which is why minimisation, isolation in the database and audit are built in from the start. Clinics can export and erase a patient's data from the staff console. A breach process is written down: clinics are told without undue delay so they can meet their 72-hour duty to the regulator. This section is a design mapping and not legal advice; a privacy professional should review it before launch.

## 13. Operations

_Why this matters: this is how changes reach users safely and how the team finds out something is wrong before users do. Step-by-step instructions are in [RUNBOOK.md](RUNBOOK.md)._

- **Environments.** Local (a database in a container), preview (one per pull request, with its own database branch and the payment provider's test mode) and production. Previews are the pre-production environment.
- **Pipeline.** Every pull request runs formatting, lint, type checks, unit and database tests, the isolation tests, a secret scan and a dependency audit. Merging to the main branch deploys to production. Migrations run as a separate, logged step before the new version takes traffic.
- **Releases and rollback.** Small changes, several a week. Rollback is promoting the previous deployment. Risky features sit behind a per-clinic setting so they can be turned on for one pilot clinic first.
- **Monitoring.** An uptime check on the booking page and on a health route that touches the database; error tracking with alerts to the developer's phone; platform metrics for request rate, errors and duration; a daily summary job that posts yesterday's bookings, failed jobs, refunds and late payments.
- **Alerts that reach a person:** booking page down for 2 minutes; error rate above 2% for 5 minutes; any job failed 5 times; reconciliation mismatch; database storage above 80% of plan.
- **Infrastructure as code** is limited to what exists: the application configuration and migrations are in the repository; the handful of provider settings are written down in the runbook rather than automated, because there are too few to justify the tooling yet.

## 14. Cost

_Why this matters: architecture is also a monthly bill. Knowing the main cost drivers early prevents unpleasant surprises._

Prices checked on 2026-12-17; currency as listed by the providers (US dollars). These are planning figures, not quotes.

| Item | Launch | Horizon | Driver |
|---|---|---|---|
| Hosting platform | 20 | 20 to 40 | One developer seat; usage beyond the included credit |
| Database | 10 to 20 | 30 to 60 | Compute hours (it can sleep outside clinic hours), stored GB, restore history |
| Email | 20 | 40 to 90 (estimate, next plan up not verified) | Two messages per booking |
| Domain, object storage for the weekly export | 2 | 3 | Fixed |
| Error tracking and uptime check | 0 | 0 to 30 | Free plans until limits are reached |
| **Total** | **about 50 to 60** | **about 100 to 220 at 40 clinics** | |

Payment processing fees are charged by the provider on each deposit and come out of the clinic's money, not this bill.

The launch figure sits at or slightly above the stated budget of about 50. Levers, in order: let the database scale to zero outside clinic hours (saves up to about 8, at the price of a slow first request in the morning); send the reminder only for bookings made more than 48 hours ahead; move email to a usage-priced provider once volume is predictable. A spending alert is set at 80 on every provider.

## 15. Delivery plan

_Why this matters: build the thinnest end-to-end version first, then widen it. The order of work matters as much as the design._

| Phase | Scope | Exit criteria |
|---|---|---|
| 1. Walking skeleton (weeks 1 and 2) | Accounts with providers; repository, pipeline, preview and production environments; one hard-coded clinic; hold, pay in test mode, confirm; backups on | A test booking with a test payment works in production; a restore to a point in time has been done once; the pipeline blocks a failing change |
| 2. The real product (weeks 3 to 5) | Clinic setup, staff sign-in and roles, schedule view, cancel and refund, reminders, row-level security with isolation tests, audit log | All "Must" capabilities work for two test clinics; isolation tests pass; late-payment path tested |
| 3. Hardening (weeks 6 and 7) | Rate limits, bot check, load test at 40 requests a second, failure tests (provider down, duplicate and late notifications, 50 simultaneous bookings of one slot), privacy review, runbook rehearsal | No double booking and no unmatched payment in any test; restore drill under 1 hour; agreements signed with providers |
| 4. Pilot (week 8 onward) | Five clinics, one at a time, live payments | Two weeks with no manual data correction; first checkup done |

Test strategy: many fast tests of the booking and payment rules against a real PostgreSQL, a handful of browser tests of the main journey, and the failure tests above run before each release that touches booking or payments.

## 16. Risks and open questions

| Risk | Likelihood | Impact | Mitigation or next step |
|---|---|---|---|
| A clinic turns out to be bound by rules the chosen plans do not meet (for example US health-privacy law, which needs signed agreements that sit on higher plans, with the hosting add-on alone listed at 350 a month) | Medium | High: cost and provider plans change | Ask every clinic before signing (A4); EU only at launch; the stack is standard PostgreSQL and a standard web app, so moving plans or providers is a migration |
| One person runs everything | Certain | Medium: slow response to incidents at night or on holiday | Managed services; automatic recovery paths; status page; break-glass instructions with a trusted contact; see accepted deviations |
| A row-level security mistake exposes one clinic's data to another | Low | Very high | Policies on every table by default; isolation tests in the pipeline; a table without a policy fails the build |
| Payment and booking disagree | Low | High: lost trust | Idempotency, de-duplicated notifications, reconciliation every 15 minutes, automatic refund path, daily summary |
| The budget is exceeded as email volume grows | High | Low | Cost alerts; email levers in section 14; price the product per booking so revenue rises with the same driver |
| An unverified assumption about a provider limit is wrong (A5, A6, A7) | Medium | Low to medium | Each has a fallback in the assumptions table; verify all three in phase 1 |

**Accepted deviations from standard practice**

| Deviation | Standard practice | Why accepted | Risk | Revisit when |
|---|---|---|---|---|
| Availability target of 99.9% instead of 99.95% | 99.95% or better for a system at criticality C2 | The owner's decision: the high criticality comes from the sensitivity of the data; when the site is down clinics take bookings by phone, and one developer cannot staff a higher target honestly | An outage of up to about 43 minutes a month is within target; a night-time outage may last longer | A clinic asks for an uptime commitment in its contract, or 20 clinics are live |
| One person on call, best effort outside 08:00 to 20:00 | An on-call rota with a backup and an incident process | The owner's decision: there is one developer and no revenue yet | An incident at night waits until morning; clinics are told this in the service terms | A second engineer joins, or the first uptime commitment is signed |

**Open questions**

- Are any pilot clinics subject to health-privacy rules beyond GDPR, and do they need specific agreements from providers? Owner: founder, with each clinic. It would change provider plans and cost.
- Can the checkout session expire with the hold, and what is the shortest allowed expiry (A5)? Owner: founder, from the provider's documentation. It sets the hold length.
- Does the hosting plan allow a scheduled trigger every minute (A6), and does it fail over between zones without action (A7)? Owner: founder. Fallbacks are in the assumptions table.
- What cancellation cut-off and refund rule does each clinic want? Owner: clinics. It is a per-clinic setting, so it does not block the build.
- Who reviews the privacy mapping in section 12 before launch? Owner: founder.

## 17. Decision log

_Why this matters: in six months someone will ask "why did we do it this way?". These records are the answer._

| ADR | Decision | Status |
|---|---|---|
| [0001](adr/0001-use-a-modular-monolith.md) | Use a modular monolith | Accepted |
| [0002](adr/0002-use-managed-serverless-postgresql-with-point-in-time-restore.md) | Use managed serverless PostgreSQL with point-in-time restore | Accepted |
| [0003](adr/0003-take-deposits-through-hosted-checkout-paid-to-the-clinic.md) | Take deposits through hosted checkout, paid to the clinic | Accepted |
| [0004](adr/0004-prevent-double-booking-in-the-database.md) | Prevent double booking in the database | Accepted |
| [0005](adr/0005-accept-a-99-9-percent-availability-target.md) | Accept a 99.9% availability target | Accepted by the owner against the default |

## 18. Next steps

- [ ] Ask the five pilot clinics the compliance question (A4) before writing any code that depends on the provider plans.
- [ ] Create the provider accounts in an EU region, turn on two-factor sign-in on each, and set a spending alert at 80.
- [ ] Verify assumptions A5, A6 and A7 in the providers' documentation and update this document.
- [ ] Create the repository with the pipeline (format, lint, types, tests, secret scan) and a protected main branch.
- [ ] Build the walking skeleton: one clinic, hold, test payment, confirmation.
- [ ] Turn on point-in-time restore and the weekly export, then restore once and time it.
- [ ] Write the first row-level security policies and the isolation test before adding a second clinic.
- [ ] Book the first checkup for two weeks after the pilot starts (the `system-checkup` skill).

## Appendix A: Glossary

<!-- glossary:start -->
_Plain-language meanings of the technical terms used in this document and in the operating guide._

| Term | In plain words |
|---|---|
| **ADR (architecture decision record)** | A short note that records one important technical decision, why it was made and what was considered instead, so the reasoning is not lost. |
| **API** | The set of requests one program can make to another. It is the system's front door for other software. |
| **Audit trail** (here: "audit log") | A tamper-resistant record of who did what and when, kept so sensitive actions can be reviewed later. |
| **Authentication** | Proving who someone is, for example by signing in. |
| **Availability** | The share of time the system is up and answering correctly. 99.9% means about 43 minutes of downtime a month. |
| **Availability zone** | A separate data centre within one cloud region. Running in two zones means one building can fail without taking the system down. |
| **Backoff** | Waiting longer between each retry of a failed request, so a struggling service is not hammered. |
| **Backup** | A stored copy of the data that can be used to rebuild the system after loss or corruption. It only counts once a restore has been tried. |
| **Cache** | A fast, temporary copy of data that is slow or expensive to fetch. It speeds things up but can be out of date. |
| **CDN (content delivery network)** | A worldwide network of servers that keeps copies of files close to users so pages and media load quickly. |
| **CI/CD** (here: "delivery pipeline") | Automation that tests every code change and ships it to users in a repeatable way. |
| **Cold start** | The delay when a service that was switched off to save money has to start up for the first request. |
| **Connection pool** (here: "pooler") | A small set of open database connections that requests share, instead of opening a new one each time. |
| **Consistency** | Whether everyone sees the same, latest data at the same moment. Strong consistency means always; eventual means after a short delay. |
| **Container** | A package holding an application and everything it needs to run, so it behaves the same everywhere. |
| **Criticality** | How bad it is when the system fails or loses data. It decides how much care goes into redundancy, recovery and security. |
| **Cursor pagination** | Returning a long list one page at a time, with a marker that says where the next page starts. |
| **DAU and MAU** (here: "daily active users") | The number of different people who use the product in a day or in a month. |
| **Deployment** | Putting a new version of the software where users can reach it. |
| **Double-entry ledger** | A record of money movements where every entry takes from one account and gives to another, so totals always balance and every cent can be traced. |
| **Encryption at rest** | Scrambling stored data so that someone who copies the disk or a backup cannot read it. |
| **Encryption in transit** (here: "TLS") | Scrambling data while it travels over the network so nobody in between can read or change it. |
| **Environment** (here: "production") | A separate running copy of the system. Production is the real one; staging is a rehearsal copy for testing changes safely. |
| **Error budget** | The small amount of failure the reliability target allows. While some remains you can take risks; when it is used up, you slow down and fix things. |
| **Event** | A recorded fact that something happened, such as an order being placed, which other parts of the system can react to. |
| **Failover** | Automatically switching to a spare when the main one stops working. |
| **Health check** (here: "uptime check") | An automatic, regular test that a part of the system is alive and answering. |
| **Idempotency** | Making an action safe to repeat, so that a retry after a network glitch does not charge a card or create an order twice. |
| **Index** (here: "indexes") | A lookup structure in the database, like the index of a book, that makes finding rows fast. |
| **Infrastructure as code** | Describing servers, databases and settings in files kept with the code, so the setup can be recreated exactly. |
| **Jitter** | A little randomness added to retry delays so that many clients do not all retry at the same instant. |
| **Latency** | How long a request takes from asking to answering. |
| **Least privilege** (here: "least-privilege") | Giving each person and program only the access it needs, so a mistake or a break-in can do limited harm. |
| **Load tier** | This design's size class for traffic and data (S, M, L or XL), worked out from the capacity estimate. |
| **Managed service** | Software run for you by a provider, who handles updates, backups and failures in exchange for a fee. |
| **Microservices** | Splitting a system into many small, separately deployed programs. It helps large organisations and adds a lot of overhead for small ones. |
| **Migration** | A scripted, versioned change to the structure of the database. |
| **Modular monolith** | One application, deployed as a unit, whose code is divided into clearly separated areas. Simple to run and still tidy inside. |
| **Multi-tenancy** (here: "tenant") | One system serving many customer organisations, each of which must see only its own data. |
| **Object storage** | A service for storing files of any size cheaply and durably, addressed by name rather than kept in a database. |
| **Observability** | Being able to tell what the system is doing from the outside, through logs, measurements and request traces. |
| **On-call** | Being the person who gets alerted, and is expected to respond, when something breaks. |
| **p95 and p99** (here: "percentile") | The response time that 95% (or 99%) of requests beat. It shows how slow the slowest ordinary requests are, which an average hides. |
| **Partitioning** | Splitting one very large table into smaller pieces, for example by month, so each piece stays fast and old ones can be archived. |
| **Passkey** | A way to sign in with the device's fingerprint, face or PIN instead of a password, which cannot be phished or reused. |
| **Peak factor** | How much busier the busiest moment is than the average. A factor of 3 means three times the average rate. |
| **Personal data** | Information that identifies or relates to a person. Privacy laws set rules for collecting, protecting and deleting it. |
| **Point-in-time recovery** | The ability to rewind a database to any moment in the recent past, for example to just before a mistake. |
| **Queue** | A waiting line for tasks. The application adds work to it and answers the user straight away; a worker does the work shortly after. |
| **Rate limiting** | Capping how many requests one user or program may make in a period, to stop abuse and protect the system. |
| **Read replica** | A continuously updated copy of the database used to share the work of answering read requests. |
| **Reconciliation** | Regularly comparing your own records of money with the payment provider's, and investigating any difference. |
| **Region** | A geographic area where a cloud provider has data centres. Where the system runs affects speed for users and which laws apply. |
| **Retry** (here: "retries") | Trying a failed request again. Useful for brief glitches and harmful if done without limits. |
| **Role-based access control** | Granting permissions to named roles such as admin or viewer, and assigning people to roles. |
| **Rollback** | Returning to the previous version of the software when a new release misbehaves. |
| **Row-level security** | Rules inside the database that decide, row by row, which user may see or change it. |
| **RPO (recovery point objective)** | The most data, measured in time, that you are prepared to lose in a disaster. An RPO of one hour means backups must be no more than an hour old. |
| **RTO (recovery time objective)** | The longest you are prepared to be out of service after a disaster. |
| **Runbook** | Written instructions for running the system day to day and for handling problems. |
| **Scale to zero** | A service that switches itself off when nobody is using it, so idle time costs nothing. |
| **Schema** | The defined structure of the data: which tables exist, their columns and the rules between them. |
| **Secrets** | Passwords, keys and tokens that programs use. They belong in a dedicated secure store, never in the code. |
| **Serverless** | Running code without managing servers: the provider starts it on demand and bills per use. |
| **Session** | The system's memory that a particular visitor has signed in, usually kept with the help of a browser cookie. |
| **Single sign-on** | Signing in once with a company account and getting access to many applications. |
| **SLO (service level objective)** | The team's own reliability target, such as 99.9% of requests succeeding each month. |
| **SQL and relational database** (here: "PostgreSQL") | A database that keeps data in tables with strict rules and lets you ask flexible questions of it. The safe default for most products. |
| **Standby** | A spare copy kept ready to take over if the main one fails. |
| **Streaming log** (here: "event stream") | A durable, ordered record of events that many programs can read at their own pace and replay. Built for very high volumes. |
| **Threat model** | A structured look at what could be attacked, by whom and how, and what will be done about the likeliest cases. |
| **Throughput** (here: "requests a second") | How much work the system handles in a given time, for example requests per second. |
| **Timeout** | A limit on how long to wait for an answer before giving up, so one slow part cannot freeze everything. |
| **Token** | A temporary digital pass that proves a user or program has been granted access. |
| **Transaction** | A group of database changes that either all happen or none do, so the data is never left half-updated. |
| **Walking skeleton** | The thinnest possible version of the product that works end to end in production, built first so every later step adds to something real. |
| **Webhook** | A message one system sends to another's web address to say that something happened. |
| **Worker** | A program that does slow or scheduled work behind the scenes, taking tasks from a queue. |
<!-- glossary:end -->

## Appendix B: Further reading

- [Top 6 Cases to Apply Idempotency](https://bytebytego.com/guides/top-6-cases-to-apply-idempotency): why retried payments and messages must be safe to repeat.
- [Reconciliation in Payment](https://bytebytego.com/guides/reconciliation-in-payment): how comparing your records with the provider's catches silent errors.
- [Monolith First](https://martinfowler.com/bliki/MonolithFirst.html): why starting with one application is the safer path.
- [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/): the rules behind section 9's failure handling.
- [OWASP Top 10](https://owasp.org/Top10/): the most common web application security risks.

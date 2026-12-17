# Low-cost and zero-budget startup stacks

For a solo developer or a small team with little or no money, the right stack is rarely a set of servers. It is a few managed services that cost nothing or almost nothing while the product is small, need no operations work, and can be left behind without a rewrite if the product succeeds. This file says which combination to recommend, what it costs, what breaks first and how to grow out of it.

Prices and limits below were checked on **2026-12-18**. They change often. Before a recommendation depends on a number, open the provider's pricing page and confirm it; write the check date in the design.

## Contents

1. What makes a stack lean
2. Choosing a kit
3. The kits
4. Supporting services
5. What to pay for first
6. False economies
7. Growing out of a kit
8. Allowance snapshot

## 1. What makes a stack lean

- **Rent everything that is not the product.** Login, payments, email, file storage, hosting and the database are commodities. Building them costs weeks and adds risk.
- **Pay for use, not for idle.** Prefer services that scale to zero or have a real free allowance, so the bill follows the users.
- **One of each.** One host, one database, one login provider. Five clever free services stitched together cost more in confusion than one paid plan.
- **Standard interfaces keep the exit open.** Plain PostgreSQL, the S3 storage API, OpenID Connect login, standard web handlers or containers. With those, moving later is a migration, not a rewrite.
- **Spend the first money on the data.** A database that never pauses or expires and is backed up comes before anything else.
- **Free plans have catches.** Know them before relying on one: pausing when idle, expiry, no backups, hard stops at the limit, restrictions on commercial use.

## 2. Choosing a kit

| Situation | Recommend |
|---|---|
| A web product with accounts and ordinary data (most products) | **A. Postgres backend kit** |
| Mostly content or an API that should be fast everywhere, light data needs | **B. Edge kit** |
| The developer is fluent in a full-stack framework (Rails, Django, Laravel, Next.js and similar) and wants conventional server code | **C. Framework on a platform** |
| A mobile app first, with offline use or push notifications | **D. Mobile-first kit** |
| Steady load, a wish for full control and a fixed small bill, willing to do a little server care | **E. One small server** |
| Cloud credits, an existing cloud account, or compliance that names a cloud | **F. Cloud account kit** |

Bias toward what the developer already knows. A familiar kit beats a slightly cheaper unfamiliar one.

## 3. The kits

### A. Postgres backend kit

A front end on a static or edge host, and a hosted backend that bundles PostgreSQL, login, file storage, realtime updates and small server functions (Supabase is the usual choice; the pattern is the same elsewhere).

| | |
|---|---|
| Parts | Front end (any framework) on a static host; backend platform providing Postgres, auth, storage, realtime, functions; a payment provider; transactional email |
| Fits | Load S to M, team T0, most product shapes. Row-level security lets the front end talk to the database safely when policies are written carefully |
| Cost | Zero to start. The first paid step is the backend's entry plan (about 25 a month at the time of checking) |
| Pay when | Before the first real customer: the free plan pauses idle projects and has no automatic backups |
| Breaks first | Database size and connection count; heavy logic squeezed into small functions |
| Watch out | Access policies are your security boundary, so test them; use the connection pooler from serverless code; keep business logic out of the client |
| Exit | It is ordinary Postgres: dump and restore to any provider. Storage follows the S3 API. Auth users can be exported |

### B. Edge kit

Code runs in a global edge runtime close to users, with the platform's own storage services (Cloudflare Workers and Pages with D1, KV, R2 and Queues is the usual choice).

| | |
|---|---|
| Parts | Static assets and server functions on the edge platform; a SQLite-style edge database or a pooled connection to Postgres elsewhere; object storage with free egress; key-value store; queues |
| Fits | Content sites, APIs, read-heavy products, global audiences. Load S to L for stateless work |
| Cost | Zero to start with a daily request allowance; the paid plan has a small monthly minimum (about 5 at the time of checking) |
| Pay when | Daily requests approach the free allowance, or per-request CPU limits bite |
| Breaks first | CPU time per request, daily write limits on the edge database, anything that needs a long-running process |
| Watch out | The runtime is not full Node.js, so some libraries do not run; relational data with heavy joins or large transactions belongs in Postgres |
| Exit | Write handlers against web-standard request and response objects (a small framework helps) so they run elsewhere; object storage speaks the S3 API |

### C. Framework on a platform

A conventional server-side framework deployed to an application platform, with a managed Postgres.

| | |
|---|---|
| Parts | Rails, Django, Laravel, Phoenix, or a JavaScript full-stack framework; a platform that builds from Git and runs the app; managed Postgres (serverless Postgres with scale-to-zero keeps idle cost near nothing); a job queue in the database |
| Fits | Developers who know the framework; products with real business logic, admin screens, background jobs. Load S to M comfortably |
| Cost | Zero to low. Free app instances sleep when idle and wake slowly; an always-on instance and a small database are each a few to about ten a month |
| Pay when | The cold start annoys users, or the free database has an expiry or no backups (several do) |
| Breaks first | Memory on the smallest instance; database connections |
| Watch out | Some free hobby plans are for personal, non-commercial projects only, and pause the whole account at the limit: read the plan terms before putting a business on one |
| Exit | A container or a standard build plus Postgres runs on any platform or server |

### D. Mobile-first kit

A cross-platform app with a backend service that provides login, a synchronised database, push notifications and file storage.

| | |
|---|---|
| Parts | Cross-platform app framework; backend service (Firebase or the Postgres backend from kit A); push notification service; app-store build pipeline |
| Fits | Apps that must work offline or sync live; small teams without backend specialists |
| Cost | Zero to start; document databases bill per read and write, so chatty screens cost money later |
| Pay when | File storage or server functions are needed (on some platforms these require the pay-as-you-go plan from day one), or daily read limits are reached |
| Breaks first | Read counts from list screens; data modelling that fought the document model |
| Watch out | A document database is harder to leave than Postgres; choose it for offline sync, not by default |
| Exit | Export users and data; keep domain logic in your own code, not in database rules |

### E. One small server

One rented virtual server running the app and its database in containers, behind a free CDN and DNS proxy.

| | |
|---|---|
| Parts | A small virtual server; containers started by a simple deploy tool; Postgres (or SQLite with streaming backup) on the same machine; object storage and off-site backups elsewhere; CDN and TLS in front |
| Fits | Steady, predictable load; developers comfortable with Linux; cost certainty. One modest server handles far more than most new products ever see |
| Cost | A fixed few to low tens a month, independent of traffic |
| Pay when | From day one, a little. Add a second server or a managed database when downtime during maintenance becomes unacceptable |
| Breaks first | You: patching, disk filling up, and backups are now your job. A single machine is a single point of failure |
| Watch out | Never skip off-site backups and a restore test on this kit; automate security updates |
| Exit | It is containers and Postgres; move to any platform |

### F. Cloud account kit

Serverless containers or functions and a managed database inside one of the large clouds.

| | |
|---|---|
| Parts | A container service that scales to zero or functions; managed Postgres or the cloud's serverless database; object storage; the cloud's queue |
| Fits | Teams with credits or an existing account, compliance requirements that name a cloud, or a clear path to tier L |
| Cost | Low when idle if scale-to-zero is used; the managed database is usually the floor of the bill |
| Pay when | Immediately once credits end: new-account free offers are now mostly time-limited credits |
| Breaks first | Complexity. There are a hundred ways to do each thing; pick the simplest and write it down |
| Watch out | Set a budget alert on day one; data transfer and idle load balancers are the classic surprise charges |
| Exit | Containers, Postgres and S3-style storage are portable; cloud-specific databases and queues are the lock-in |

## 4. Supporting services

Pick one per need. All have a free or near-free starting point; confirm current terms.

| Need | Lean default | Note |
|---|---|---|
| Login | The backend platform's own auth, or a hosted auth service | Do not build password handling. Check which features (multi-factor, single sign-on) sit behind the paid plan |
| Payments | A hosted checkout from a payment provider | Keeps card data off your systems. A merchant-of-record service also handles sales tax and VAT for a solo founder selling worldwide, for a higher fee |
| Email | A transactional email API | Set up the domain's sender records on day one; free plans have daily caps |
| Files | Object storage with free or cheap egress | Upload directly from the client with a signed URL |
| Errors | A hosted error tracker | The first monitoring to add |
| Usage analytics | A product analytics service or the host's built-in analytics | Respect consent rules |
| Uptime check | A free external monitor that emails or messages you | Counts as the minimum alerting |
| CI | The code host's built-in pipeline | Free for public repositories and a monthly allowance for private ones |
| DNS, CDN, TLS | A free CDN and DNS proxy | Also gives basic attack protection |
| Background jobs | A jobs table in Postgres, or the platform's queue and scheduled triggers | No broker needed at tier S |
| Search | Postgres full-text search | A hosted search service only when relevance demands it |
| AI features | A hosted model API with a spending cap | See `ai-systems.md` |

## 5. What to pay for first

In order, as money becomes available:

1. A database plan that does not pause or expire and has automatic backups.
2. A domain, and email sending from it.
3. Error monitoring beyond the free quota, once real users depend on the product.
4. An always-on app instance, when cold starts hurt.
5. A separate staging project, when a bad deploy would cost more than the plan.

Check two things on the pricing page before choosing a database plan for a real product: whether point-in-time recovery is included or a separate add-on (the difference can be larger than the plan itself), and which plan carries the compliance paperwork the product needs (a data processing agreement, or a business associate agreement for US health data, which is often a paid add-on on the host as well as the database).

## 6. False economies

Push back on these (see `principles.md`); each saves a little now and costs a lot later.

- A paying customer's data on a database plan that pauses, expires or has no backups.
- A business on a plan whose terms allow only personal or non-commercial use.
- Building login, payments or email delivery yourself to avoid a fee.
- Self-hosting everything on one machine to save a small monthly sum, with no backups and no time to patch it.
- Splitting one product across many free accounts to dodge limits: fragile, and often against the terms.
- Choosing an unfamiliar stack because its free plan is larger.

## 7. Growing out of a kit

| From | When | To |
|---|---|---|
| Free plans (B0) | First real customer, or the first limit that pauses the product | The same services' entry paid plans (B1): no architecture change |
| Entry plans | Load tier M: sustained traffic, database in the tens of gigabytes, a second developer | Larger database plan with a standby, a cache, separate worker process, staging |
| A bundled backend or edge platform | The platform's limits or pricing no longer fit (often tier L), or compliance demands it | Managed Postgres plus containers on a platform or cloud. The standard interfaces in section 1 make this a migration |
| One small server | Downtime during maintenance is no longer acceptable | Two servers and a managed database, or a platform |

Record each of these as a row in the design's "Deliberately not built" table with its trigger, and in the operating guide's growth watchlist.

## 8. Allowance snapshot

Checked 2026-12-18 from each provider's own pricing page. Use for orientation only; verify before relying on any figure.

| Service | Free allowance (headline) | Catch | Entry paid |
|---|---|---|---|
| Cloudflare Workers | 100,000 requests a day, 10 ms CPU per request | Hard daily limit | About 5 a month including 10 million requests |
| Cloudflare D1 | 5 GB, 5 million rows read and 100,000 written a day | Daily write cap | Included in the Workers paid plan, then usage |
| Cloudflare R2 | 10 GB stored, free egress | Operation counts are metered | About 0.02 per GB a month |
| Cloudflare Pages | 500 builds a month, 20,000 files per site | Functions count against the Workers allowance | Workers paid plan |
| Supabase | 2 projects, 500 MB database, 1 GB files, 50,000 monthly users, 5 GB egress | Pauses after a week idle; no automatic backups | From 25 a month: 8 GB disk, daily backups kept 7 days. Point-in-time recovery is an add-on at about 100 a month per 7 days of history |
| Neon | 1 GB per project, 100 compute-hours a month, scales to zero | Suspended when the monthly quota is used | Pay per use, no minimum; point-in-time restore with up to 7 days of history on the entry paid plan, billed per GB of history |
| Firebase (no-cost plan) | Firestore 1 GiB, 50,000 reads and 20,000 writes a day; 50,000 monthly users | File storage and functions need the pay-as-you-go plan | Pay per use |
| Vercel (Hobby) | 1 million requests, 100 GB transfer, 4 CPU-hours a month | Paused for up to 30 days at the limit; check terms on commercial use | 20 per developer a month |
| Netlify | 300 usage credits a month | All projects pause at the limit | 9 a month |
| Render | Free web service, 512 MB | Sleeps after 15 minutes idle; free Postgres expires after 30 days | Web from 7, Postgres from 6 a month |
| Railway | A small monthly usage credit | Services sleep | 5 a month minimum |
| Fly.io | A small monthly usage allowance | Card required for it | Smallest machine about 2 a month |
| Upstash Redis | 500,000 commands a month, 250 MB | One database | 0.20 per 100,000 commands |
| Turso | 5 GB, 500 million rows read a month | | About 5 a month |
| Clerk | 50,000 monthly retained users | Multi-factor, passkeys and single sign-on are paid | From 20 a month |
| Resend | 3,000 emails a month, 100 a day | | 20 a month for 50,000 |
| GitHub Actions | Public repositories free; about 2,000 Linux minutes a month for private ones | | Per minute |

Pricing pages are listed in `further-reading.md`.

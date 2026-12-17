# Right-sizing: how much system this project deserves

The most common design mistakes are not wrong technologies. They are the right technologies at the wrong size: a hobby app with Kubernetes and Kafka, or a product that takes payments with no backups and no idempotency. This file is the guard against both.

## Contents

1. The sizing profile
2. Load tier
3. Criticality
4. Team shape
5. Budget band
6. Rules of proportion
7. Earn-it table: when each component is justified
8. The floor: what is never skipped
9. Doc depth
10. Smells in both directions

## 1. The sizing profile

Settle four things before choosing any architecture. They are independent; do not let one stand in for another.

| Axis | Values | Decided by | Drives |
|---|---|---|---|
| **Load** | S, M, L, XL | Numbers, via `scripts/estimate.py` | Infrastructure: instances, replicas, caches, partitioning |
| **Criticality** | C0, C1, C2 | What a failure or data loss costs | Rigor: redundancy, recovery, audit, security controls, testing |
| **Team** | T0, T1, T2 | Who builds and runs it | Number of deployables, how much platform to operate |
| **Budget** | B0, B1, B2, B3 | Monthly money available to run it | Rent versus run, which platforms (`startup-stacks.md`) |

Write the profile as `Load M · Criticality C1 · Team T0` in the design header; record the budget band in the constraints.

## 2. Load tier

The load tier is the highest tier any single metric reaches. These limits are conservative planning heuristics for typical web and API workloads; a load test beats any table.

<!-- tier-thresholds:start -->
| Tier | Peak requests/s | Peak writes/s | Stored data | Realtime connections | Daily active users |
|---|---|---|---|---|---|
| S | under 50 | under 10 | under 50 GB | under 5,000 | under 20,000 |
| M | under 1,000 | under 200 | under 1,000 GB | under 100,000 | under 1,000,000 |
| L | under 20,000 | under 5,000 | under 50,000 GB | under 2,000,000 | under 20,000,000 |
| XL | beyond L on any metric | | | | |
<!-- tier-thresholds:end -->

| Tier | What it usually looks like |
|---|---|
| **S** | One application (or a managed platform) and one managed database. Background work in the same app or a database-backed queue. No cache server, no replicas for capacity |
| **M** | A few stateless app instances behind a load balancer, one primary database with a standby, a shared cache, a queue with workers, object storage and a CDN |
| **L** | Autoscaled app tier, read replicas, partitioned large tables, a dedicated cache cluster, possibly a streaming log, specialised stores where a measurement demands them, serious observability |
| **XL** | Sharded or distributed data stores, multiple regions, dedicated platform and reliability teams. Use this skill for the shape and the questions; involve specialists and load tests for the details |

Design for the tier the numbers say **now**, and plan the path to the tier the projection reaches. Do not build the horizon tier on day one: most projections are wrong, and the path is cheaper than the destination.

## 3. Criticality

Ask in plain words (see `intake.md`): "If this went down for an hour at a busy time, what happens?" and "If the last hour of data vanished, how bad is that?"

| Level | Meaning | Typical targets |
|---|---|---|
| **C0 low** | Prototype, internal tool, hobby. Failure is an annoyance | 99% to 99.5% available; daily backups (lose up to a day); back within a day |
| **C1 normal** | A real product. Downtime loses sales or blocks customers | 99.9% available; lose at most an hour (point-in-time recovery); back within one to four hours |
| **C2 high** | Money, health or regulated data, safety, or a contractual uptime promise | 99.95% or better; lose minutes at most; back within the hour; audited |

Any of these makes a system C2 regardless of its size: it holds balances or moves money between parties itself, it stores health records or other specially regulated data, people could be harmed by a wrong or missing answer, or a contract promises uptime with penalties.

Apply the rigor where the harm is. A system that is C2 because its data is sensitive needs C2 protection, isolation and recovery for that data; it does not automatically need C2 uptime if an outage is merely inconvenient. A system that is C2 because people depend on it every minute needs the uptime. Say in the design which it is, set each target accordingly, and record any target that is lower than usual as an accepted deviation with its reason.

Charging customers through a payment provider's hosted checkout (a subscription, a one-off purchase, a deposit paid straight to the seller) does not make a system C2 on its own: the card data and the money stay with the provider. It does bring the payment-integrity items in the floor below at any criticality. Inflating criticality is a form of overbuilding; a to-do app with a paid plan is not a bank.

## 4. Team shape

| Level | Who | Guidance |
|---|---|---|
| **T0** | One to five people, one team | One deployable (plus workers). Managed everything. No platform to operate |
| **T1** | Six to twenty people, two or three teams | A modular monolith, or a few services along team lines. One shared pipeline and platform |
| **T2** | More than twenty, many teams | Services owned by teams, a platform team, explicit contracts between services |

## 5. Budget band

| Band | Monthly running budget | What it means |
|---|---|---|
| **B0 zero** | Nothing yet | Free plans and scale-to-zero services. Accept their catches knowingly (`startup-stacks.md`) |
| **B1 lean** | Up to about 50 | Pay to remove the catches that matter: a database that does not pause and has backups |
| **B2 funded** | Hundreds | Headroom, a staging environment, proper monitoring, redundancy |
| **B3 scale** | Thousands or more | Dedicated capacity, multiple zones or regions, paid support |

Budget is a constraint, not a level of rigor. If the criticality's floor cannot be met inside the budget (a C2 system on B0), say so plainly: either the budget rises, the scope shrinks, or the risk is recorded as accepted against advice.

## 6. Rules of proportion

1. **Load drives infrastructure.** Add capacity mechanisms when a measurement or a credible estimate requires them.
2. **Team drives decomposition.** Split into services when teams need independent deploys or a part has a clearly different scaling or availability profile. Request volume alone is not a reason.
3. **Criticality drives rigor.** A small system that moves money needs the ledger, idempotency, audit and recovery discipline of a large one. A large system that only shows cat pictures does not.
4. **Budget drives rent-versus-run.** The less money and time there is, the more should be rented as a managed service.
5. **Every heavyweight component is either earned or deferred.** In the design's complexity budget it appears under "Built now" with what earns it, or under "Deliberately not built" with the cheaper option used instead and a measurable trigger.
6. **Leave doors open cheaply.** Stateless app processes, a clean module boundary, standard SQL, IDs that will survive a later split. These cost almost nothing now and make the next tier a step instead of a rewrite.

## 7. Earn-it table: when each component is justified

| Component | Until then, use | Add it when |
|---|---|---|
| CDN for static assets | Nothing to wait for | Any public web front end (near-zero cost and effort) |
| Object storage for files | Nothing to wait for | Users upload files at all. Never store files in the database or on app-server disks |
| Queue and workers | A database-backed job table in the same database | Any work slower than about a second, any third-party call that can fail, fan-out, scheduled jobs. Move to a dedicated broker when job volume or isolation demands it |
| Shared cache (Redis or Valkey class) | HTTP caching, in-process caching, good indexes | A measured read bottleneck: p95 latency misses its target, or the database is the hot spot on reads (often around a few hundred reads a second) |
| Standby database | Automated backups | The availability target is 99.9% or higher (C1 and up): a managed standby in another zone |
| Read replicas | The primary | Read load saturates the primary after caching, or analytics queries disturb production |
| Full-text search engine | The database's own full-text and trigram search | Relevance tuning, faceting or typo tolerance the database cannot give, or millions of documents with latency targets |
| Table partitioning and archival | One table with good indexes | Tables in the hundreds of gigabytes, or time-ordered data where old rows are rarely read |
| Event-streaming log (Kafka class) | A queue | Several independent consumers of the same events, replay needs, or sustained high event volume (tier L, or event-heavy domains) |
| Microservices | A modular monolith | Roughly three or more teams contending in one codebase, or a component with a very different scaling, availability or technology need |
| Kubernetes | A managed container service or platform | Many services plus someone whose job is the platform (about ten services, or a dedicated platform owner) |
| API gateway product | The load balancer plus middleware in the app | Several backends behind one public API, a partner API programme, per-client quotas |
| GraphQL | REST or RPC | Several clients with divergent data needs, or a federated graph across teams |
| Multi-zone deployment | A single zone with backups | C1 and up in production (cheap with managed services) |
| Second region, standby | One region, several zones | A regional outage must be survived within the recovery target, or data residency requires it |
| Second region, active | A standby region | Global users need low latency everywhere and the team can handle conflict resolution |
| Sharding or a distributed database | Bigger instance, replicas, partitioning, archival, caching | A single primary cannot take the writes or the data even after all of those |
| CQRS, event sourcing | Plain tables plus an audit table | History and replay are the product (ledgers, collaboration), or read and write shapes differ radically |
| Service mesh | Library-level timeouts and TLS | Dozens of services needing uniform encryption and traffic policy, with a platform team |
| Data warehouse | A read replica and SQL | Analytical queries hurt the primary or outgrow a replica |
| Dedicated vector database | A vector extension in the main database | Millions of vectors with tight latency and filtering needs |
| Feature-flag service | A config table and an if statement | Gradual rollouts and experiments are routine |

## 8. The floor: what is never skipped

These are cumulative. Copy the list for the project's criticality into the design's complexity budget and say how each item is covered.

**Every system that holds real users' data (C0 and up)**

- Automated backups, and one restore actually tried
- Encrypted transport (TLS) everywhere
- Authentication from a proven provider or library; passwords, if any, hashed with a slow password-hashing scheme
- Secrets outside the repository, in the platform's secret store
- Least-privilege database credentials; no shared admin logins
- Error reporting and an uptime check that alerts a human
- A deploy that can be rolled back
- Input validation at the boundary; dependencies kept patched

**Real products (C1) add**

- A pre-production environment
- Schema changes through reviewed, versioned migrations
- Rate limiting and abuse protection on public endpoints
- Timeouts, retries with backoff and idempotent handling for every external call
- A stated availability target with an alert on it
- An audit trail for administrative actions
- A data retention and deletion path that satisfies privacy law
- A short operating guide someone else could follow

**High criticality (C2) adds**

- Deployment across availability zones with tested failover
- Explicit recovery objectives (how much data can be lost, how fast service returns) and a rehearsed recovery
- For money: idempotency keys end to end, verified provider notifications and a regular reconciliation against the payment provider. When the system itself holds balances or moves money between parties, add a double-entry ledger; when it only charges through a provider's checkout, a payment record per charge is enough
- Encryption at rest with managed keys; access to sensitive data logged
- A threat model and the applicable compliance requirements mapped to design decisions
- Load and failure testing before launch
- On-call ownership and an incident process

## 9. Doc depth

| Depth | When | Shape |
|---|---|---|
| **lean** | Load S with criticality C0 or C1 | A short document: one architecture diagram, one flow, the data model, a "Running it" section |
| **standard** | Load M with C0 or C1, or load S with C2 | The full template |
| **deep** | Load L or XL, or C2 at load M and above | The full template with failure modes, recovery, capacity and threat model worked through |

`scripts/scaffold.py` derives the depth from the profile.

## 10. Smells in both directions

**Overbuilding**

- More deployables than developers
- A component whose only justification is "we might need it" or "it is what big companies use"
- Infrastructure chosen before the capacity estimate was done
- A cache, queue or replica with no measurement behind it
- Technology nobody on the team has run in production, chosen for a commodity need
- A design that needs a platform team the project does not have

**Underbuilding**

- No answer to "what happens when this call fails?"
- Backups that have never been restored
- Money moving without idempotency keys or a ledger
- One database server, no standby, and a 99.9% promise
- Files stored in the database or on a single server's disk
- Slow or third-party work done inside the request
- A free plan that pauses or expires carrying a paying customer's data
- Secrets in the repository, or one shared admin account

Real systems make the case for restraint: one of the busiest developer Q&A sites has long run as a monolith on a handful of servers, a major video service cut a monitoring pipeline's cost by about 90% by folding distributed components back into one process, and a well-known salary site ran on spreadsheets until it had millions of users. Links are in `further-reading.md`.

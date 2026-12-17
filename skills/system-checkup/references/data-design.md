# Data design

Code is easy to change; data is not. This file covers which store to use, how to model and protect the data, and the order in which to scale a database.

## Contents

1. Choosing the store
2. Modelling
3. Indexes and queries
4. Transactions and concurrency
5. The database scaling ladder
6. Multi-tenancy
7. Changing the schema safely
8. Derived data
9. Analytics
10. Files
11. Retention, privacy and deletion
12. Consistency per kind of data

## 1. Choosing the store

Start with one managed PostgreSQL database. It handles transactional data, JSON documents, full-text search, geospatial queries, time-ordered data, queues and vector search well enough for most products through load tier M, and one database means one thing to back up, secure and understand. Add another store only when a named requirement cannot be met.

| Need | Store | Justified when |
|---|---|---|
| Transactions, relations, ad hoc queries | Relational (PostgreSQL; MySQL where the team knows it) | The default |
| Tiny or single-node apps, edge deployments | SQLite-class embedded database | One writer is enough; backups are streamed off the machine |
| Sub-millisecond lookups, counters, sessions, rate limits | In-memory key-value store (Redis-compatible) | A measured need; treat as a cache unless persistence is configured and understood |
| Flexible documents with offline sync to devices | Document database | Mobile-first sync is the feature; not merely "schema flexibility" |
| Very high write volume with simple key-based access | Wide-column or key-value at scale | Sustained writes beyond what a partitioned relational primary can take (tier L and XL) |
| Relevance-ranked text search, facets, typo tolerance | Search engine | The database's own text search no longer meets relevance or latency needs |
| Aggregations over very large history | Columnar analytics database or warehouse | Analytical queries hurt the primary or outgrow a replica |
| Metrics and sensor readings | Time-series extension or database | High ingest of timestamped points with downsampling and retention |
| Deeply connected data, multi-hop traversals | Graph database | Recursive queries in SQL have become the bottleneck |
| Similarity search over embeddings | Vector extension in the main database, later a vector database | Millions of vectors with tight latency |
| Files, images, video, backups | Object storage | Always, for anything that is a file |

Every extra store is a second source of truth to keep in step, back up and secure. Name the requirement that pays for it.

## 2. Modelling

- **Model the business nouns first**: the entities, their relationships, and the rules that must always hold.
- **Normalise by default.** Each fact lives in one place. Denormalise later, deliberately, where a measurement shows a read path needs it.
- **Let the database enforce the rules it can**: primary and foreign keys, uniqueness, not-null, check constraints. Application code is never the only guard.
- **Keys.** Use a time-ordered unique identifier (UUID version 7, ULID or similar) or a database sequence as the primary key. Do not expose guessable sequential IDs publicly: they leak volume and invite scraping.
- **Money** is an integer count of the smallest currency unit plus a currency code, never a floating-point number.
- **Time** is stored in UTC; convert for display at the edge.
- **Status fields** that drive a workflow deserve an explicit set of states and allowed transitions (draw the lifecycle diagram).
- **Audit columns** (`created_at`, `updated_at`, who) on everything; an append-only history table for records whose changes matter.
- **Soft delete with care**: it complicates every query and uniqueness rule. Prefer real deletion plus an audit trail unless undelete is a feature.

## 3. Indexes and queries

- Write down the handful of queries the hot paths run, then index for exactly those. Every index speeds reads and slows writes.
- In a multi-column index, put equality columns first, then the range or sort column.
- Check the query plan for the hot queries before launch and after data grows.
- Fetch what the screen shows: select the needed columns, paginate, and avoid the N+1 pattern (one query per row of a list).
- Paginate by key ("rows after this ID or timestamp") rather than by offset once tables are large.
- Use a connection pool from the first day; serverless code needs an external pooler.

**Search indexes.** Full-text search uses an *inverted index*: for each word, the list of rows that contain it, like the index at the back of a book. The database's built-in text search builds one for you and is enough until relevance tuning, typo tolerance or very large catalogues call for a dedicated search engine.

## 4. Transactions and concurrency

- Keep transactions short and inside one database. Never hold one open across a network call to another service.
- The default isolation level is fine for most work. Where an invariant spans several rows (a balance never below zero, a slot never double-booked), protect it explicitly.

| Technique | Use when |
|---|---|
| Unique constraint | The simplest lock there is: one booking per slot, one payment per idempotency key |
| Optimistic check (a version column; update only if unchanged, else retry) | Conflicts are rare; no lock held while the user thinks |
| Row lock (`SELECT ... FOR UPDATE`) | Conflicts are likely and the critical section is short: decrementing stock, debiting a balance |
| Serializable isolation with retry | Complex invariants that are hard to lock by hand, at modest throughput |
| Atomic single statement (`UPDATE ... SET n = n - 1 WHERE n > 0`) | Counters and stock where one statement can both check and change |

A distributed lock in a cache is a last resort and never the only protection for money or inventory.

**Two terms worth knowing.** Most relational databases let readers and writers work at once by keeping several versions of a row for a short time (multi-version concurrency control, MVCC): a long-running transaction can therefore hold old versions alive and bloat the table, which is one more reason to keep transactions short. A *deadlock* happens when two transactions each wait for a row the other has locked; the database ends one of them with an error. Prevent it by always touching rows in the same order, and treat the error as retryable.

## 5. The database scaling ladder

Take the steps in order, each when its trigger is measured. Most products never pass step 5.

| Step | Do | Trigger |
|---|---|---|
| 1 | Fix the query and add the missing index | A slow query in the logs |
| 2 | Pool connections | Connection errors or many short-lived clients |
| 3 | Use a larger instance | CPU, memory or disk I/O sustained above about 60 to 70% |
| 4 | Cache hot reads | Read latency misses its target with queries already tuned |
| 5 | Add a standby, then read replicas | An availability target of 99.9% or more; or reads saturating the primary. Replicas lag: send a user's reads to the primary right after their own write |
| 6 | Partition large tables by time or tenant; archive cold rows | Tables in the hundreds of gigabytes; maintenance operations taking too long |
| 7 | Move a whole business area to its own database | One area dominates load and has a clean boundary |
| 8 | Shard, or adopt a distributed SQL database | A single primary cannot take the writes or the data after all of the above |

Sharding makes cross-shard queries, transactions and schema changes hard, and re-sharding harder. Choose the shard key (usually tenant or user) so that almost every query touches one shard, and plan for hot keys.

## 6. Multi-tenancy

| Model | Isolation | Operations | Choose when |
|---|---|---|---|
| Shared tables with a tenant column (optionally enforced by row-level security) | Logical | Simplest; one schema to migrate | The default for business software |
| A schema per tenant | Stronger | Migrations multiply with tenants | Tens to low hundreds of tenants needing separation or custom fields |
| A database per tenant | Strongest | Heaviest; needs automation | Large or regulated customers who demand it, often as a paid tier |

Whatever the model: put the tenant ID in every key and index, make cross-tenant access impossible by construction rather than by remembering a filter, plan for one tenant being far larger than the rest, and be able to export or delete one tenant's data.

## 7. Changing the schema safely

- Every change is a versioned migration file, reviewed like code, applied the same way in every environment. Never edit a migration that has run.
- Make changes in steps so old and new code both work: **expand** (add the new column or table), **migrate** (backfill in batches, write to both), **contract** (remove the old one in a later release).
- Avoid operations that lock a large table for long; add indexes without blocking writes; backfill in small batches.
- Take a backup, or confirm point-in-time recovery, before a destructive migration, and rehearse it on a copy of production data.

## 8. Derived data

Search indexes, caches, read models and analytics copies are derived from the source of truth. Keep them rebuildable.

- One store is the source of truth for each fact. Everything else can be dropped and rebuilt from it.
- Do not write to two stores from application code and hope both succeed. Write to the source, record an event in an outbox table in the same transaction, and let a worker update the derived store; or stream changes from the database log (change data capture).
- Accept and state the lag: "search results reflect changes within a few seconds".

## 9. Analytics

| Stage | Approach |
|---|---|
| Early | SQL against a read replica; a product analytics tool for behaviour |
| Queries slow the replica or need history across systems | Load into a columnar warehouse on a schedule; transform there |
| Fresh numbers needed within seconds | Stream events through a log into a real-time analytics store |

Keep analytical queries off the production primary from the start.

**Moving data for analysis.** Copying data from the product database into a reporting store is called ETL (extract, transform, load) when the reshaping happens before loading, and ELT when raw data is loaded first and reshaped inside the warehouse with SQL. ELT is the usual choice today because the raw copy stays available. A small product needs neither: a nightly SQL job or a read replica is the first step.

## 10. Files

- Files go to object storage. The database holds the metadata: owner, key, size, type, checksum, status.
- Upload directly from the client to storage with a short-lived signed URL; use multipart or resumable upload for large files.
- Process after upload (scan, resize, transcode) asynchronously, and serve through a CDN.
- Set lifecycle rules: move old objects to cheaper storage, delete incomplete uploads.

Object storage stays durable by keeping redundancy across machines and buildings, usually by splitting each file into fragments with extra parity pieces so that any few can be lost (*erasure coding*) rather than storing whole copies. That is the provider's job. Yours is to turn on versioning for buckets that hold anything important, so that an overwrite or delete can be undone.

## 11. Retention, privacy and deletion

- Classify data: public, internal, personal, sensitive (financial, health, credentials). The class decides encryption, access and logging (`security-and-compliance.md`).
- Decide how long each kind of data is kept, and delete or anonymise it when the time is up. Collect only what the product needs.
- Build the path to export and to delete one person's data before the first request arrives.
- Backups: automated, stored apart from the primary, with point-in-time recovery where the recovery target is under a day. Test a restore; an untested backup is a hope.

## 12. Consistency per kind of data

Do not label the whole system. Decide for each kind of data what a stale or conflicting read would cost.

| Needs to be strongly consistent | Can be eventually consistent |
|---|---|
| Balances, payments, ledger entries | Feeds, timelines, recommendations |
| Stock counts, seat and slot reservations | Like and view counters |
| Permissions and access rules | Search indexes, analytics |
| Uniqueness (usernames, order numbers) | Notifications, emails |

Strong consistency lives most cheaply inside one relational database. The trade is usually latency and availability against freshness, so say which the product prefers for each case.

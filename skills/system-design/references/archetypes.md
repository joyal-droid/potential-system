# Archetypes: starting shapes for common kinds of system

Most products are a combination of a few well-understood kinds of system. Find the one or two that match, start from the small shape, and add the larger pieces only when their trigger is met. Each entry gives the core problem, what to ask, the shape when small and when large, and the classic mistakes.

## Contents

1. Business app or internal tool
2. Multi-tenant business software (SaaS)
3. Content site
4. Online store
5. Marketplace
6. Bookings, reservations and tickets
7. Payments, wallets and ledgers
8. Social feed
9. Chat and messaging
10. Notifications
11. Real-time collaboration
12. Media upload, processing and streaming
13. File storage and sync
14. Search and autocomplete
15. Location and proximity
16. Devices, telemetry and metrics
17. Analytics and event pipelines
18. Job scheduling and workflow automation
19. Developer platform with a public API
20. AI assistant or agent product
21. Short links and other high-read lookups
22. Counters, leaderboards and rate limiters
23. Mobile app backend
24. Trading engines and real-time games
25. Crawlers and data ingestion

## 1. Business app or internal tool

- **Core problem**: forms, lists, rules and reports over relational data. Correctness and speed of change matter more than scale.
- **Ask**: who uses it and with what permissions; what must be audited; what it integrates with.
- **Small**: one full-stack app with server-rendered pages, one PostgreSQL database, the framework's own jobs and mail. Single sign-on if the company has it.
- **Large**: the same, with a read replica for reports and background jobs for imports and exports.
- **Mistakes**: a single-page app plus separate API for what is a set of forms; microservices; building an admin framework instead of using one.

## 2. Multi-tenant business software (SaaS)

- **Core problem**: many customer companies in one system, each seeing only its own data, with roles, billing and often single sign-on.
- **Ask**: how strict isolation must be; the largest customer's size relative to the rest; whether enterprise customers need single sign-on, audit logs, data residency.
- **Small**: modular monolith; shared tables with a tenant column on every row and in every index; tenant scoping enforced in one place plus row-level security; a subscription billing provider; roles per workspace.
- **Large**: per-tenant rate limits and quotas; a separate database or region for the biggest or regulated tenants; background work isolated per tenant so one cannot starve others.
- **Mistakes**: tenant filtering left to each query; no plan for one huge tenant; building billing in-house; per-tenant databases from day one without automation.

## 3. Content site

- **Core problem**: many reads of pages that change rarely. Speed, search-engine visibility and editing workflow.
- **Ask**: who edits and how often; how much is personalised; expected traffic spikes.
- **Small**: a static or server-rendered site on an edge host with a CDN; content in files or a hosted content system; images through an optimising CDN.
- **Large**: the same. Add incremental regeneration, search, and edge logic for personalisation. Scale comes from the CDN, not from servers.
- **Mistakes**: a database-backed app rendering every request for content that changes weekly; no cache headers; large unoptimised images.

## 4. Online store

- **Core problem**: a browsable catalogue (read-heavy, cacheable) plus cart, checkout, orders and stock (transactional, must be right).
- **Ask**: catalogue size; whether stock is limited; payment methods and countries; sale-day spikes; whether a hosted commerce platform would do.
- **Small**: use a commerce platform unless the product is the store software itself. If building: monolith, PostgreSQL, hosted checkout, stock decremented atomically in the order transaction, emails from jobs.
- **Large**: catalogue pages cached at the edge; a search engine for the catalogue; queue-based order processing; stock reservations with expiry; a waiting room or queue for flash sales.
- **Mistakes**: touching card numbers; overselling through read-then-write stock checks; treating the catalogue and the checkout with the same caching rules.

## 5. Marketplace

- **Core problem**: two kinds of user (buyers and sellers), listings and search, and money flowing between parties through the platform.
- **Ask**: do you hold funds or pay sellers out; who handles disputes and refunds; how trust is built (reviews, verification); the legal and tax position.
- **Small**: monolith; a payment provider's marketplace product for onboarding sellers, splitting payments and payouts (it carries identity checks and most regulatory weight); database full-text search; messaging between parties as plain rows.
- **Large**: a search engine with ranking; your own ledger reconciled against the provider; fraud signals; separate scaling for search and for transactions.
- **Mistakes**: moving money between your own bank accounts by hand; no ledger; ignoring payout failures and chargebacks.

## 6. Bookings, reservations and tickets

- **Core problem**: many people competing for limited inventory at the same moment. Never sell the same slot twice.
- **Ask**: can two people pick the same item at once; is a hold needed while paying; are there on-sale spikes; is overbooking ever acceptable.
- **Small**: one database. A unique constraint on (resource, time slot) or an atomic conditional update is the lock. A reservation row with an expiry holds the slot during payment; a job releases expired holds. An idempotency key on the booking request.
- **Large**: availability reads from a cache or replica with the write path still checked in the primary; a virtual queue in front of on-sales; partition by venue or date.
- **Mistakes**: checking availability then inserting without a constraint; locks held while the user types card details; a cache treated as the source of truth for stock.

## 7. Payments, wallets and ledgers

- **Core problem**: money must never be created, lost or moved twice, and every movement must be explainable later. Always criticality C2.
- **Ask**: do you only charge through a provider, or hold balances and pay out; which currencies and countries; refund and dispute handling.
- **Small**: a hosted checkout from a provider; record each payment intent and its state transitions; verify and deduplicate provider webhooks; idempotency keys on every money-changing call.
- **If you hold balances**: an append-only double-entry ledger (every movement debits one account and credits another, sums to zero); balances derived from or checked against entries; amounts as integer minor units; daily reconciliation against the provider's reports with a queue for mismatches; an audit trail.
- **Large**: the ledger as its own service; a hot account split into sub-accounts or batched postings; a workflow engine for multi-step transfers with compensation; separate reporting store.
- **Mistakes**: floating-point money; updating a balance without a ledger entry; trusting a client-side success page instead of the provider's webhook; no reconciliation; retries without idempotency.

## 8. Social feed

- **Core problem**: each user sees a personalised, ordered list built from many sources. Reads dominate.
- **Ask**: follower distribution (does anyone have millions); chronological or ranked; how fresh.
- **Small**: build the feed at read time with a query over followed accounts, an index and pagination by key. This goes further than expected.
- **Large**: precompute each user's feed into a cache when someone posts (fan-out on write) for ordinary accounts, and merge posts from very widely followed accounts at read time; ranking as candidates, filter, score, mix; media through a CDN; counters updated asynchronously.
- **Mistakes**: fan-out infrastructure before the simple query is slow; exact counters on the hot path; unbounded lists.

## 9. Chat and messaging

- **Core problem**: deliver messages quickly to whoever is online, store them durably, show history and presence.
- **Ask**: one-to-one or large groups; must every message arrive in order; history length; end-to-end encryption.
- **Small**: messages as rows keyed by conversation and a sortable ID; a managed real-time service or the app's own WebSocket handling; on reconnect the client fetches everything after its last seen ID. Push notifications for offline users.
- **Large**: a gateway tier holding connections; a publish-subscribe backplane or channel servers assigned by consistent hashing; a store built for append-heavy, time-ordered data; presence in an in-memory store with expiry; fan-out limits for large groups.
- **Mistakes**: treating the socket as the delivery guarantee; a sequence per whole system instead of per conversation; presence written to the main database on every heartbeat.

## 10. Notifications

- **Core problem**: tell users things across email, push, SMS and in-app, reliably, without duplicates or spam.
- **Ask**: which channels; user preferences and quiet hours; volume and bursts; legal rules for marketing messages.
- **Small**: one `notify` function that writes a row and enqueues a job; workers call a provider per channel; templates in code; a preferences table; an idempotency key per notification.
- **Large**: a notification service with a queue per channel and priority, rate limits per provider and per user, batching and digests, delivery tracking and provider failover.
- **Mistakes**: sending inside the request; no deduplication on retry; no unsubscribe or preference handling; one queue where a bulk send delays password resets.

## 11. Real-time collaboration

- **Core problem**: several people edit the same thing at once and all converge on the same result.
- **Ask**: how many simultaneous editors; is offline editing needed; structured data or free text.
- **Small**: field-level last-write-wins with presence indicators is enough for many products. For true co-editing use an existing library for conflict-free data types or operational transformation and its sync server; store periodic snapshots plus recent operations.
- **Large**: a session server per document chosen by consistent hashing; operations through a log; snapshot compaction.
- **Mistakes**: inventing a merge algorithm; sending whole documents on every keystroke; no snapshotting.

## 12. Media upload, processing and streaming

- **Core problem**: large files in, heavy processing, lots of bytes out.
- **Ask**: file sizes and volume; formats and devices; live or on demand; who pays for delivery.
- **Small**: direct upload to object storage with signed URLs; a job triggers processing; use a managed media service for video transcoding and adaptive streaming rather than building it; deliver through a CDN.
- **Large**: a processing pipeline of independent stages on a queue; multiple renditions for adaptive bitrate; storage tiering; CDN cost management becomes a design topic of its own.
- **Mistakes**: uploads through the application server; processing in the request; serving media from the origin; storing files in the database.

## 13. File storage and sync

- **Core problem**: store users' files, keep devices in step, share with permissions.
- **Ask**: file sizes; versioning; sharing model; offline behaviour.
- **Small**: metadata (tree, owner, version, checksum) in PostgreSQL, bytes in object storage, signed URLs, a change feed per user that clients poll or subscribe to.
- **Large**: chunked, resumable, deduplicated uploads; delta sync; a notification channel; cold-storage tiers.
- **Mistakes**: metadata and bytes updated without a recoverable order; no checksums; permissions checked only in the client.

## 14. Search and autocomplete

- **Core problem**: find relevant items fast, tolerant of typos, with filters.
- **Ask**: corpus size; what "relevant" means; how fresh; filters and facets.
- **Small**: the database's full-text and trigram indexes; prefix queries for autocomplete; debounce in the client.
- **Large**: a search engine fed from the database through an outbox or change capture; a ranking pipeline; precomputed popular completions; the index treated as rebuildable.
- **Mistakes**: writing to the database and the search index separately from application code; using the search engine as the source of truth; a search engine for ten thousand rows.

## 15. Location and proximity

- **Core problem**: "what is near me?" and "where is it now?" over moving or static points.
- **Ask**: static places or moving objects; how many updates per second; how precise and how fresh.
- **Small**: a geospatial extension in PostgreSQL with a spatial index; clients send location every few seconds only while it matters.
- **Large**: a grid or geohash index in an in-memory store for moving objects; location updates through a stream; matching and dispatch as a separate component; map tiles and routing from a provider.
- **Mistakes**: computing distance against every row; writing every location ping to the primary database; building maps and routing yourself.

## 16. Devices, telemetry and metrics

- **Core problem**: very many small timestamped writes, queried by time range and aggregated.
- **Ask**: number of devices and reporting interval; retention; query patterns; delivery guarantees and offline buffering.
- **Small**: an ingest endpoint that batches inserts into a time-partitioned table (a time-series extension helps); rollups by scheduled job; drop or archive old partitions.
- **Large**: a managed device or streaming gateway, a stream into a time-series or columnar store, downsampling tiers, a separate alerting evaluator.
- **Mistakes**: one row per reading in an unpartitioned table forever; synchronous processing at ingest; no backpressure when devices reconnect all at once.

## 17. Analytics and event pipelines

- **Core problem**: collect events, transform them and answer questions without hurting production.
- **Ask**: how fresh the numbers must be; who asks the questions; volume; privacy constraints.
- **Small**: a product analytics tool plus SQL on a read replica.
- **Large**: events to a queue or log, landed in a warehouse or lake, transformed in scheduled jobs; a real-time store only for the few metrics that need seconds-level freshness; exactly-once effects via idempotent, replayable jobs.
- **Mistakes**: analytical queries on the primary; a streaming platform for daily reports; no schema or ownership for events.

## 18. Job scheduling and workflow automation

- **Core problem**: run tasks at times or in response to events, reliably, with retries and visibility.
- **Ask**: how many jobs; how long they run; what happens on failure halfway; whether humans approve steps.
- **Small**: the framework's job library on a database table plus a cron trigger; idempotent jobs; a page listing failures.
- **Large**: a durable workflow engine for multi-step processes; separate worker pools by priority and tenant; leases and heartbeats for long jobs.
- **Mistakes**: cron on one server with no record of runs; jobs that cannot be safely retried; a workflow engine for three scheduled tasks.

## 19. Developer platform with a public API

- **Core problem**: other people build on you, so the interface is the product and breaking it breaks them.
- **Ask**: who the developers are; authentication model; quotas and pricing; how events are delivered.
- **Small**: a versioned REST API with an OpenAPI description; scoped API keys stored hashed; per-key rate limits; signed webhooks delivered from a queue with retries; good error messages and docs.
- **Large**: a gateway for quotas and analytics; usage metering feeding billing; a developer dashboard with logs and webhook replays; client libraries generated from the contract.
- **Mistakes**: breaking changes without versions; keys stored in plain text; webhooks sent inline with no retries or signatures; no idempotency keys.

## 20. AI assistant or agent product

- **Core problem**: useful, grounded answers or actions from a model, at a bearable cost, safely. See `ai-systems.md`.
- **Ask**: may data go to an outside provider; what a wrong answer costs; which data it must draw on; which actions it may take.
- **Small**: the app calls a hosted model API through one internal interface, streams the reply, stores conversations in PostgreSQL, retrieves from a vector extension, caps spend per user, and has a small evaluation set.
- **Large**: model routing, background ingestion pipelines, a dedicated vector store, tool servers, an evaluation pipeline in CI, human review queues.
- **Mistakes**: agents where a single call would do; no evaluation set; no spending cap; retrieval that ignores document permissions; acting on model output without validation.

## 21. Short links and other high-read lookups

- **Core problem**: a tiny write path and an enormous, latency-sensitive read path by key.
- **Ask**: read volume; custom keys; expiry; analytics on reads.
- **Small**: one table keyed by a short random or encoded ID; an edge or CDN cache in front; redirects served from the edge.
- **Large**: a key-value store replicated across regions; a cache with negative entries; click analytics through an asynchronous stream.
- **Mistakes**: sequential guessable IDs; counting clicks synchronously on the redirect path.

## 22. Counters, leaderboards and rate limiters

- **Core problem**: very frequent small updates and fast ordered reads.
- **Ask**: how exact and how fresh; how many entities; windowing (per minute, per day).
- **Small**: atomic increments in PostgreSQL for modest rates; an in-memory store's counters and sorted sets when updates are many per second.
- **Large**: partition by key range; periodic persistence to the database; approximate structures where exactness is not needed.
- **Mistakes**: read-modify-write without atomicity; treating an unpersisted in-memory store as the only copy of data that matters.

## 23. Mobile app backend

- **Core problem**: unreliable networks, old app versions in the wild for years, and push notifications.
- **Ask**: must it work offline; which platforms; release cadence; data sensitivity on the device.
- **Small**: a backend platform or a monolith API; token-based auth with refresh; versioned endpoints kept backward compatible; push through the platform services; local storage with a sync queue if offline matters.
- **Large**: a backend-for-frontend for mobile; conflict resolution rules for sync; feature flags and remote configuration; staged rollouts.
- **Mistakes**: breaking API changes without supporting old clients; secrets embedded in the app; assuming the request succeeded or failed when the network dropped (idempotency keys again).

## 24. Trading engines and real-time games

- **Core problem**: decisions in microseconds or a consistent simulation at a fixed tick rate. The usual web patterns do not apply.
- **Shape**: a single process holding state in memory, processing a sequenced stream of inputs on one thread per shard so no locks are needed; every input logged in order so state can be rebuilt by replay; a standby replaying the same log; everything not on the critical path (reporting, analytics, storage) fed asynchronously.
- **Mistakes**: service calls or database writes on the critical path; unordered concurrent updates to shared state; treating this like a web application.
- **Note**: the surrounding product (accounts, lobby, shop, history) is an ordinary web system; design it as one.

## 25. Crawlers and data ingestion

- **Core problem**: fetch from many sources politely and repeatedly, without duplicates, surviving failures.
- **Ask**: how many sources and pages; how fresh; legal and robots constraints; what happens with the data.
- **Small**: a queue of URLs or source jobs in the database, workers with per-host rate limits and retries, raw results in object storage, parsed results in tables, a seen-set by content hash.
- **Large**: a prioritised frontier partitioned by host; a probabilistic set for deduplication; separate fetch, parse and store stages; a scheduler for recrawls.
- **Mistakes**: ignoring robots rules and rate limits; no deduplication; parsing in the fetcher so one bad page stalls the rest.

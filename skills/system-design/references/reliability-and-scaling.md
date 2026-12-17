# Reliability and scaling

Everything fails eventually, and most things never need to scale as far as feared. This file covers how to set reliability targets, design for failure, recover from disaster, and grow in measured steps.

## Contents

1. Targets: service levels and error budgets
2. The scaling ladder
3. Redundancy
4. Designing each call for failure
5. The failure-mode table
6. Backups and disaster recovery
7. More than one region
8. Releasing safely
9. Capacity and load testing

## 1. Targets: service levels and error budgets

- A **service level indicator** is a measurement users care about: the share of requests that succeed, the share faster than a threshold.
- A **service level objective** is the target for it over a period: "99.9% of checkout requests succeed over 30 days".
- A **service level agreement** is a promise to customers with consequences. Set internal objectives stricter than anything promised externally.

Guidance:

- Choose a few indicators for the flows that matter; do not track everything.
- Use percentiles, not averages.
- Set targets from what users need, not from what the system happens to do today, and never at 100%.
- Start modest and tighten with evidence. Delivering far above the target teaches users to depend on a level you did not promise.
- The gap between the target and 100% is the **error budget**. While budget remains, ship features; when it is spent, spend the time on reliability instead.

At criticality C0 a single uptime check is enough. At C1 define one or two objectives and alert on them. At C2 define them per critical flow and review them on a schedule.

## 2. The scaling ladder

Take one step when its trigger is measured. Write the ladder into the design with the triggers filled in; it becomes the operating guide's growth watchlist.

| Step | Change | Typical trigger |
|---|---|---|
| 1 | One app instance, one managed database | The starting point for load S |
| 2 | Put static files on a CDN, files in object storage | Any public site; any uploads |
| 3 | Move slow work to background jobs | Requests slower than about a second because of non-essential work |
| 4 | Two or more stateless app instances behind a load balancer | Availability target of 99.9%, or CPU sustained above about 60% |
| 5 | Database standby in a second zone | Availability target of 99.9% |
| 6 | Shared cache for hot reads | Read latency misses its target with tuned queries |
| 7 | Autoscale the app tier | Daily or weekly swings of more than about three times |
| 8 | Read replicas | Reads saturate the primary after caching |
| 9 | Partition big tables, archive cold data | Tables in the hundreds of gigabytes |
| 10 | Split out a component with a different profile | A measured hot spot with a clean boundary (`architecture-styles.md`) |
| 11 | Shard or adopt a distributed store; add regions | A single primary or a single region cannot meet the numbers |

Preconditions that make every step cheap: the application keeps no state in its own memory or disk (sessions, files and caches live elsewhere), configuration comes from the environment, and any instance can be killed and replaced at any time.

## 3. Redundancy

Anything whose failure takes the system down is a single point of failure. List them, then decide for each whether to remove it or accept it at this criticality.

| Component | Redundancy | Notes |
|---|---|---|
| Application | Two or more instances across zones behind a load balancer with health checks | Requires stateless instances |
| Database | A synchronous or near-synchronous standby in another zone with automatic failover | A managed service does this with a setting. Test the failover |
| Cache | Replica with failover, or the ability to run without it | The system must survive a cold cache |
| Queue | A managed, replicated service | Do not run a single self-managed broker for work that matters |
| Zone | Deploy across at least two | Standard at C1 and above |
| Region | A second region, standby or active | Section 7 |
| Third parties | A fallback, a queue-and-retry path, or a graceful failure | Their availability multiplies into yours |
| People | A second person who can deploy and restore; the operating guide | Often the real single point of failure for a small team |

**How traffic is spread.** A load balancer hands each request to one healthy copy. *Round robin* takes turns, *least connections* picks the copy with the fewest requests in flight (better when requests vary in length), and *hashing* on a user or session sends the same caller to the same copy (needed only when copies hold state, which they should not). A balancer working at the transport level (layer 4 of the OSI network model) forwards connections without looking inside; one at the application level (layer 7) reads the HTTP request and can route by path or host. Managed platforms give you the second, with health checks, without configuration.

**Words from distributed databases.** A *quorum* is the majority of copies that must agree before a write counts or a leader is chosen, which is why such systems run three or five copies and survive losing one or two. *Gossip* is how members of a cluster learn about each other, by passing news to a few random peers. You will see both in the documentation of managed distributed databases. You should never need to build either.

## 4. Designing each call for failure

For every call that leaves the process (database, cache, another service, a third party):

- **Timeout.** Always set one, derived from the latency budget. The default of "wait forever" is how one slow dependency takes down everything.
- **Retry** only failures that might succeed next time, only when the operation is idempotent, with exponential backoff, a cap and jitter, and a small maximum. Retry in one layer of the stack only; cap total retries so they cannot multiply an outage.
- **Circuit breaker.** After repeated failures stop calling for a while and fail fast, then probe.
- **Bulkhead.** Separate pools of connections or workers per dependency so one cannot exhaust everything.
- **Fallback.** Decide what the user gets when the dependency is down: cached data, a reduced page, a queued action with "we will email you", or an honest error.
- **Load shedding.** When overloaded, reject the least important work early instead of slowing everything.
- **Idempotency.** Any write that may be retried carries a key so it takes effect once.

Prefer designs that keep working in their normal mode when a dependency fails over designs that switch into a rarely exercised fallback path.

## 5. The failure-mode table

For each component and each external dependency in the key flows, fill one row. This is the most useful reliability exercise for a small team and takes under an hour.

| Failure | How we notice | Impact | What happens next |
|---|---|---|---|
| Database primary fails | Health check, error-rate alert | Writes fail for up to a minute or two | Managed failover to the standby; app reconnects |
| Payment provider is down | Their status page, our error rate on checkout | Customers cannot pay | Show a clear message, keep the cart, retry later; no double charges because of idempotency keys |
| A bad deploy | Error-rate alert within minutes | Some requests fail | Roll back to the previous release |
| Disk or quota full | Usage alert at 80% | Writes fail | Free space or raise the limit; fix the growth |

Include the unglamorous ones: an expired certificate or domain, an expired card on the hosting account, a deleted project, a leaked key, the only developer being unreachable.

## 6. Backups and disaster recovery

Two numbers define recovery, taken from the requirements: how much recent data may be lost (the recovery point objective) and how long service may be down (the recovery time objective).

| Strategy | Data lost | Time to recover | Cost | Fits |
|---|---|---|---|---|
| Backup and restore | Since the last backup (hours to a day), or minutes with point-in-time recovery | Hours | Low | C0, C1 |
| Pilot light (data replicated elsewhere, compute off) | Minutes | Tens of minutes to hours | Low to medium | C1, C2 |
| Warm standby (a small running copy) | Seconds to minutes | Minutes | Medium | C2 |
| Active in several sites | Near zero | Near zero | High | C2 at large scale |

Rules:

- Automate backups; store them apart from the primary, in another account or provider for the data you could not survive losing.
- Turn on point-in-time recovery when the acceptable loss is under a day.
- **Restore on a schedule.** A backup is proven only by a successful restore into a scratch environment.
- Protect backups from deletion and from the same credentials that can delete the primary.
- Back up configuration and infrastructure definitions too, by keeping them in the repository.
- Write the recovery steps in the operating guide and time a rehearsal against the objective.

## 7. More than one region

One region with several zones meets most targets. Add a region when a regional outage must be survived within the recovery objective, when law requires data to stay in a place, or when users far away need lower latency than a CDN can give.

| Pattern | How | Hard part |
|---|---|---|
| Static and cached content at the edge | CDN in front of one region | None; do this first |
| Standby region | Replicate data continuously; start compute on failover | Rehearsing the failover; data written just before the outage |
| Read-local, write-central | Replicas near users, writes go to one region | Read-after-write consistency |
| Active in several regions | Writes anywhere | Conflict resolution, or partitioning users by home region so conflicts cannot happen |

Partitioning users by home region is far simpler than resolving conflicting writes. Choose it whenever the product allows.

## 8. Releasing safely

| Strategy | What | Use |
|---|---|---|
| Rolling | Replace instances a few at a time | The default |
| Blue-green | Stand up the new version beside the old, switch traffic, keep the old for rollback | Risky releases; needs double capacity briefly |
| Canary | Send a small share of traffic to the new version and watch | Load M and above with good metrics |
| Feature flags | Ship the code dark, turn it on for a few, then all | Separating deploy from release; quick off-switch |

Database changes must work with both the old and the new code (expand, migrate, contract), because during any rollout both run at once. Practise the rollback once before it is needed.

## 9. Capacity and load testing

- Keep headroom: plan for peak, not average, and stay under about 60 to 70% of capacity at peak.
- Know the ceiling of each tier and which metric will show it approaching.
- Set quota and budget alerts on every managed service; hitting a plan limit is an outage too.
- At load M and above, load-test before launch at the estimated peak and at double. At C2, also test failures: kill an instance, fail over the database, cut off a dependency, and check the system does what the failure table says.

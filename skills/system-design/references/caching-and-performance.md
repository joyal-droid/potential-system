# Caching and performance

A cache is a second copy of data that can be wrong. Add one when a measurement calls for it, after the cheaper fixes, and know how it will be kept correct.

## Contents

1. Before adding a cache
2. Where caching can happen
3. Patterns
4. Invalidation
5. How caches fail
6. What to cache
7. CDN
8. Latency budgets
9. Front-end performance
10. Testing performance

## 1. Before adding a cache

Work through these first; they fix the cause rather than hide it.

1. Find the slow part with data: request traces, the slow-query log, a profiler.
2. Fix the query: add the index, remove the N+1, select fewer columns, paginate.
3. Pool database connections.
4. Shrink and compress responses; send less.
5. Set HTTP caching headers so browsers and the CDN can reuse responses.
6. Move slow work out of the request (`messaging-and-async.md`).

If the target is still missed, cache.

## 2. Where caching can happen

| Layer | Holds | Cost to add |
|---|---|---|
| Browser | Static assets, cacheable API responses | Headers only |
| CDN and edge | Static assets, public pages, media | Configuration |
| In-process (application memory) | Small, hot, slow-changing data: configuration, lookup tables | A few lines; per-instance, lost on restart |
| Shared cache (Redis-compatible) | Sessions, computed results, counters, rate limits | A service to run or rent, plus invalidation logic |
| Database | Materialised views, precomputed summary tables | A refresh job |

Use the outermost layer that can serve the request: a response served by the CDN never reaches the application.

## 3. Patterns

| Pattern | How | Use |
|---|---|---|
| Cache-aside | Read the cache; on a miss read the database and fill the cache; on a write update the database and delete the key | The default |
| Read-through | The cache library loads on a miss | Same effect with less code |
| Write-through | Write the cache and the database together | Read-after-write freshness for hot keys |
| Write-behind | Write the cache, flush to the database later | Rarely: fast, but loses data if the cache fails. Never for money |
| Refresh-ahead | Reload popular entries before they expire | Hot keys with expensive loads |

## 4. Invalidation

- Every entry gets a time-to-live, even when you also delete on write. The TTL is the safety net for the invalidation you forgot.
- On a write, delete the key rather than update it; the next read reloads the truth.
- Put a version or the tenant in the key so a format change or a tenant cannot read someone else's entry.
- Where correctness matters (balances, permissions, stock), cache for seconds or not at all, and say so.
- Decide how stale each cached thing may be, and write it down: "product pages may be up to five minutes old".

## 5. How caches fail

| Problem | What happens | Prevention |
|---|---|---|
| Stampede | A hot entry expires and every request recomputes it at once | Let one request rebuild while others wait or get the stale value; add jitter to TTLs |
| Mass expiry | Many keys set together expire together | Random spread on TTLs |
| Penetration | Requests for keys that do not exist always hit the database | Cache the "not found" briefly; validate IDs early |
| Hot key | One key takes a disproportionate share of traffic | Local in-process copy in front; replicate the key |
| Cache outage | All traffic lands on the database | Short timeouts on cache calls; the database sized to survive a cold cache at reduced speed; warm critical keys |
| Stale data shown as fresh | A wrong price or permission | Short TTLs on sensitive data; delete on write; never cache authorisation decisions for long |

A design must still work, slowly, with the cache empty.

**Requests for things that do not exist** bypass the cache and hit the database every time (cache penetration). Cache the "not found" answer briefly. At large scale a *Bloom filter* helps: a compact structure that answers "definitely not present" or "possibly present" without storing the keys, so most pointless lookups are rejected in memory. It is a tier L tool; a short negative cache is enough below that.

## 6. What to cache

| Good candidates | Poor candidates |
|---|---|
| Rendered pages or fragments for anonymous users | Data that changes on every read |
| Expensive aggregates and reports | Data unique to one request |
| Reference data, configuration, feature flags | Anything where a stale answer costs money or safety |
| Sessions and tokens | Large objects that belong in object storage |
| Rate-limit counters | |

Size the cache for the hot set (often a small fraction of all data), leave memory headroom, and use least-recently-used eviction unless there is a reason not to. Watch the hit ratio: a low one means the cache is not earning its keep.

## 7. CDN

- Give static assets content-hashed file names and a long cache lifetime; they never need purging.
- Cache public HTML briefly and serve stale while revalidating, where the framework supports it.
- Serve user uploads and media from object storage through the CDN, with signed URLs for private files.
- Resize and convert images at the edge or at upload time, not in the application on each request.
- A CDN also absorbs traffic spikes and basic attacks; it is worth having for any public site.

## 8. Latency budgets

For the hottest operation, write the target (say 300 ms at p95) and split it across the hops: network to the user, application code, each database query, each service call. Then:

- Set each timeout from its share of the budget, not from a library default.
- Run independent calls in parallel.
- Replace chatty sequences of small calls with one larger one.
- Put the user and the data in the same region when the audience is concentrated.
- Remove work from the critical path: logging, analytics and notifications happen after the response.

## 9. Front-end performance

Much of what users feel is in the browser: ship less JavaScript, load code for the current page only, size and lazy-load images, avoid layout shifts, and render the first view on the server or at build time for public pages. Measure with the browser's own user-experience metrics on real devices.

## 10. Testing performance

- Measure a baseline before optimising; change one thing; measure again.
- At load tier M and above, run a load test before launch that reproduces the estimated peak with realistic data volume, and one at twice that to see what breaks first.
- Test with a cold cache.
- Keep the test script; rerun it before large releases.

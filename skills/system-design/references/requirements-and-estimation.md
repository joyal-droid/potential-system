# Requirements and estimation

Turn a product description into requirements with numbers, and the numbers into a load tier. Vague requirements are where overbuilding and underbuilding both start.

## Contents

1. Functional requirements
2. Quality attributes
3. Constraints and assumptions
4. Estimation method
5. Reference numbers
6. Reading the estimator's output
7. Finding the first bottleneck

## 1. Functional requirements

- Write capabilities as things a user or another system can do: "A patient can book a free slot and pay a deposit."
- Mark each **Must** (the product is pointless without it), **Should** (wanted for launch, can slip) or **Later** (known, not now).
- Write **non-goals** explicitly. "No native mobile app in year one" removes a whole branch of design.
- Identify the two to four flows that carry the risk: the one that moves money, the one most users hit most often, the one with the trickiest timing. These become the journeys on the system map.

"Later" items influence the design only where leaving room is nearly free (an ID format, a module boundary). Do not build for them.

## 2. Quality attributes

Every attribute gets a number, the plain-language answer it came from, and a way to measure it.

| Attribute | Ask in plain words | Express as | Typical by criticality (C0 / C1 / C2) |
|---|---|---|---|
| Availability | "If it is down for an hour at a busy time, what happens?" | Percent of successful requests over a month | 99 to 99.5% / 99.9% / 99.95% or better |
| Latency | "What should feel instant? What can take a moment?" | p95 and p99 in milliseconds for named operations | Pages under 1 s, interactions under 200 to 300 ms p95 for most products |
| Data loss tolerated (RPO) | "If the last hour of data vanished, how bad is that?" | Maximum minutes of data lost | A day / an hour / minutes |
| Time to recover (RTO) | "How long can it stay down while we fix it?" | Maximum time to restore service | A day / one to four hours / under an hour |
| Consistency | "Where must two people never see different answers?" | Strong or eventual, per kind of data | Money, stock and bookings strong; feeds, counts and search eventual |
| Throughput | From the estimate | Peak requests and writes per second | |
| Security and compliance | "Whose data is this, and which rules apply?" | Named regulations and controls | See `security-and-compliance.md` |
| Cost | "What can you spend a month?" | A monthly cap | The budget band |

**Availability in time**

| Target | Downtime a month | Downtime a year |
|---|---|---|
| 99% | about 7.3 hours | about 3.7 days |
| 99.5% | about 3.7 hours | about 1.8 days |
| 99.9% | about 44 minutes | about 8.8 hours |
| 99.95% | about 22 minutes | about 4.4 hours |
| 99.99% | about 4.4 minutes | about 53 minutes |

Each extra nine costs roughly an order of magnitude more effort: redundancy, automation, on-call. A system cannot be more available than the services it depends on in the request path, so count them. Choose the lowest target the business can live with, and do not promise absolutes.

Use percentiles for latency. An average hides the slow requests that users remember; p95 and p99 show them.

## 3. Constraints and assumptions

**Constraints** are facts the design must obey: team size and skills, the existing stack, a mandated cloud, a deadline, a budget, a regulation.

**Assumptions** are everything inferred. Keep them in the design's table:

| ID | Assumption | Basis | If wrong | How to validate |
|---|---|---|---|---|
| A1 | About 3,000 daily users in year one | Developer said "thousands" | Above 20,000 the load tier becomes M: add a cache and a standby | Analytics after launch |

An assumption that would change a key decision when wrong deserves a sentence in the summary and a row in the risks table.

## 4. Estimation method

Estimates are for choosing a tier, not for ordering hardware. Round freely; state every input.

1. **Users.** Daily active users, from the developer or from the intake defaults.
2. **Actions.** Reads and writes per user per day (`intake.md` has starting points by kind of system).
3. **Rates.** Requests per day divided by 86,400 gives the average per second. Multiply by a peak factor (3 is a normal day; 5 to 10 for launches and sales events).
4. **Data.** Writes per day times the size of a record, times 365, plus about half again for indexes, times the years retained.
5. **Files.** Uploads per day times average size, kept separately because they live in object storage.
6. **Bandwidth.** Requests times response size; file views times file size, most of which a CDN should carry.
7. **Connections.** For live features, the share of daily users connected at the same moment.

Run it rather than doing arithmetic by hand:

```bash
python3 scripts/estimate.py --input docs/architecture/<slug>/design-inputs.json \
  --out-md docs/architecture/<slug>/capacity.md --out-json docs/architecture/<slug>/estimate.json
```

Paste the tables into the design's capacity section and keep `estimate.json` beside the document; the checker compares the two. If Python is unavailable, do the same steps by hand and show the working.

When an input is unknown, bracket it: run a low, a likely and a high case. If all three land in the same tier, the uncertainty does not matter. If they do not, that input is the thing to find out, and belongs in the open questions.

## 5. Reference numbers

Orders of magnitude, for sanity checks.

| Quantity | Rough value |
|---|---|
| Seconds in a day | 86,400 (about 100,000) |
| One million requests a day | about 12 a second on average |
| Reading from memory | about 100 nanoseconds |
| Reading from a solid-state disk | about 100 microseconds |
| Round trip inside one data centre | about half a millisecond |
| A simple indexed database query | about a millisecond, plus the network |
| A committed database write | one to a few milliseconds |
| Round trip across a continent or ocean | 50 to 150 milliseconds |
| A call to a third-party API | 100 milliseconds to seconds, and sometimes never |

What one ordinary managed node can do, conservatively, for planning only: an application instance of two virtual CPUs serves a few hundred simple requests a second; a mid-sized PostgreSQL primary handles a few thousand simple transactions a second and stores hundreds of gigabytes comfortably; a cache node serves tens of thousands of operations a second. Real numbers depend on the queries. Measure before relying on any of these.

## 6. Reading the estimator's output

- **Load tier now** is what to build. **Tier at the horizon** is what to leave a path to.
- **Drivers** name the metric that set the tier. A tier driven only by stored data means storage planning, not more servers.
- **"What the numbers do and do not justify"** lists components as earned, not yet, or a judgment call. Carry these into the design's complexity budget.
- **Inputs marked `default`** are assumptions. List them in the assumptions table.

## 7. Finding the first bottleneck

For the hottest flow, walk the path and ask at each hop what runs out first: CPU, memory, connections, disk, a rate limit at a third party, or a lock. Usual order for a typical web product:

1. Database connections (fix: pooling).
2. A missing index or a query fetching far more than it shows (fix: the query).
3. The database on reads (fix: caching, then a replica).
4. The application tier (fix: more stateless instances).
5. The database on writes or size (fix: partitioning and archival, then bigger changes).

Name the first bottleneck in the design and the measurement that will reveal it. That becomes the first row of the scaling ladder.

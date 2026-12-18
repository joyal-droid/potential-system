# Stack selection

How to choose each layer of the stack so that the result is something this team can build, afford and run. For solo developers and small budgets, start from the ready-made kits in `startup-stacks.md` and use this file to adjust individual layers.

## Contents

1. Method
2. Selection criteria
3. Defaults by layer
4. Languages and frameworks
5. The hosting ladder
6. Currency check
7. Anti-patterns

## 1. Method

1. **Start from the constraints**, not from the technology: what the team knows, what already exists in the repository, the budget band, any compliance rule, the deadline.
2. **Pick the overall shape** from the sizing profile: a kit from `startup-stacks.md` for T0 at load S or M, otherwise the style from `architecture-styles.md`.
3. **Fill each layer with the default** from section 3 unless a requirement gives a reason to deviate.
4. **Count the unfamiliar pieces.** Each technology the team has not run in production is a cost in learning, debugging and surprises. A solo developer can afford one, occasionally two. If the design needs more, simplify it.
5. **Check currency** (section 6): version, support status, price and licence, on the day.
6. **Record each choice** in the design's stack table with the reason in plain words, the alternatives weighed, and a measurable trigger to revisit.

The best stack is usually the one the team already knows, applied with discipline. Recommend a change of technology only when you can name what the current one cannot do.

## 2. Selection criteria

Score candidates against these, in roughly this order of weight.

| Criterion | Question to ask |
|---|---|
| Team fluency | Has someone here shipped and debugged this in production? |
| Fit to the workload | Does it suit the data shape, the read/write mix, the latency target? |
| Operational burden | Who patches, scales, backs up and gets paged for it? Managed beats self-run for small teams |
| Maturity and ecosystem | Stable releases, good documentation, libraries for what the product needs, answers when things break |
| Cost now and at the horizon | Price at launch and at the projected scale; what the pricing model punishes (requests, seats, egress, reads) |
| Exit | Standard interface or proprietary? How long would leaving take? |
| Security and compliance | Does it meet the regulatory needs out of the box (regions, audit logs, certifications)? |
| Support for AI-assisted work | Mainstream, well-documented tools get far better help from coding agents than niche ones, which matters for a small team |
| Licence | Permissive, copyleft or source-available? Any restriction on hosting or embedding it? |

## 3. Defaults by layer

| Layer | Default for most projects | Choose differently when |
|---|---|---|
| Web front end | A mainstream component framework with its standard meta-framework, server-rendering the pages that need SEO or fast first paint | Mostly content: a static site generator. Mostly forms and tables: server-rendered templates with light interactivity |
| Mobile | One cross-platform codebase | Heavy device integration or top-tier polish needs native apps |
| Backend | The team's strongest language with its most conventional web framework | A measured performance need points elsewhere (section 4) |
| API style | REST with JSON and an OpenAPI description | Internal service-to-service at scale: gRPC. Many clients with divergent needs: GraphQL. See `api-and-realtime.md` |
| Primary database | PostgreSQL, managed | See `data-design.md` for the cases that justify something else |
| Cache | None at first; then a managed Redis-compatible store | See `caching-and-performance.md` |
| Background work | A jobs table in the primary database with a worker process | Volume, isolation or many consumers: a managed queue, then a streaming log. See `messaging-and-async.md` |
| Search | The database's full-text search | Relevance tuning, facets, typo tolerance, large corpora: a search engine |
| Files | Object storage with direct signed uploads, served through a CDN | Never the database or local disk |
| Login | A hosted identity service or the platform's built-in auth, using standard protocols | Enterprise customers: add single sign-on. Strict data residency: a self-hosted identity server |
| Payments | A payment provider's hosted checkout | Holding or moving money between parties: a ledger of your own on top. See `archetypes.md` |
| Hosting | The lowest rung of the ladder in section 5 that meets the needs | |
| Infrastructure as code | Start with the platform's own configuration file in the repository; add a general tool when there is more than one environment of real infrastructure | |
| CI/CD | The code host's built-in pipeline: checks on every change, deploy on merge | |
| Observability | Error tracker, structured logs, the platform's metrics, an uptime check; OpenTelemetry-compatible instrumentation when there is more than one service | See `operations.md` |
| Product analytics | One hosted tool | A warehouse only when questions outgrow it |
| AI features | A hosted model API behind one small internal interface | See `ai-systems.md` |

Leave out layers the design does not need. A stack table with empty reasons is a sign the layer should not be there.

## 4. Languages and frameworks

Use what the team knows. When the choice is genuinely open:

| Family | Strong at | Think twice when |
|---|---|---|
| TypeScript (Node-class runtimes) | One language across web, server and edge; huge ecosystem; strong agent support | CPU-heavy work in the request path |
| Python | Data, machine learning and AI work, scripting, fast product iteration | High-concurrency, low-latency services without care |
| Go | Network services, small fast binaries, simple concurrency, cheap to run | Rich domain modelling or rapid UI-heavy iteration |
| Java or Kotlin | Large long-lived backends, mature tooling, deep library support | Tiny teams wanting minimal ceremony |
| C# | The same space as Java, especially in Microsoft-centred organisations | |
| Ruby, PHP, Elixir with their flagship frameworks | Getting a conventional product to market quickly with few people; Elixir also for many live connections | Teams without experience in them |
| Rust, C++ | Performance-critical components, low-level control | As the default for an ordinary web product |

A full-stack framework with strong conventions (routing, data access, migrations, jobs, mail in one box) is worth more to a small team than a hand-assembled set of libraries.

## 5. The hosting ladder

Climb only when the current rung fails a stated requirement. Each step up buys control and costs operational work.

| Rung | What you manage | Good for |
|---|---|---|
| 1. Static or edge platform | Code only | Sites, front ends, light APIs |
| 2. Application platform or backend platform | Code and configuration | Most products at load S and M |
| 3. Managed containers (scale-to-zero or always-on) | Container image, scaling settings | Custom runtimes, steady services, load M and L |
| 4. Functions | Code and triggers | Spiky or event-driven work; glue |
| 5. Kubernetes (managed) | The platform itself | Many services with a platform owner |
| 6. Virtual machines or own servers | Everything | Special hardware, strict control, steady load with the skills to run it |

The questions that decide the rung: how much control is really needed, whether the workload is stateless, whether it is event-driven or steady, what the team can operate, and what the cost looks like at the projected load.

## 6. Currency check

Technology facts go stale quickly. Before finalising the stack:

1. For each chosen technology, confirm the current stable or long-term-support version and that it is not near end of life (the project's own release page; `endoflife.date` is a convenient index).
2. Confirm the price and the limits of the plan the design assumes, on the provider's pricing page.
3. Confirm the licence, especially for anything self-hosted or embedded. Several widely used infrastructure projects have changed licence or split into forks in recent years; do not assume.
4. Check for a deprecation or shutdown notice on any managed service the design depends on.
5. Write the date and method in the design under the stack table. If you could not check (no web access), leave the figure out and write "could not be confirmed: check the provider's page before committing" in its place (`grounding.md`, section 5).

Do not put exact version numbers in a design from memory.

## 7. Anti-patterns

- Choosing technology to learn it or to list it on a profile, on a project that needs to ship.
- One of everything: two databases, a cache, a queue, a search engine and a streaming log for a product with a hundred users.
- Picking a database from a benchmark instead of from the queries the product will run.
- Two frameworks, two data-access layers or two languages doing the same job.
- A framework or service so new that its documentation and community answers do not exist yet.
- Assuming a large company's stack fits because the company is successful. Their constraints are not this project's.

# Architecture styles

Which overall shape to give the system, and how to keep the option of changing it later. The default for almost every new product is one deployable with clean internal modules.

## Contents

1. The default: modular monolith with workers
2. Choosing a style
3. Keeping a monolith modular
4. When to split out a service
5. How parts talk to each other
6. Front-end architecture
7. Changing an existing architecture
8. Anti-patterns

## 1. The default: modular monolith with workers

One codebase and one deployable application, organised into modules by business area (orders, billing, accounts), one relational database, a worker process for background jobs built from the same code, object storage for files, and a CDN in front.

Why this is the default:

- One thing to build, test, deploy, monitor and debug.
- Transactions across business areas are just database transactions.
- Boundaries can be drawn and redrawn cheaply while the product is still being discovered.
- It scales further than expected: stateless instances behind a load balancer, plus a well-indexed database, carry most products through load tier M and many through L.

## 2. Choosing a style

| Style | Choose when | What it costs |
|---|---|---|
| **App on a bundled platform** (backend-as-a-service or edge platform) | T0, load S, ordinary product; speed and near-zero cost matter most | Platform limits and conventions; move off later (`startup-stacks.md`) |
| **Modular monolith with workers** | The default for T0 and T1 at load S to L | Discipline to keep modules separate |
| **Monolith plus a few satellites** | One part has clearly different needs: heavy media processing, a model-serving component, a public API with its own scaling | A second deployable to operate, a network boundary to handle |
| **Services along team lines** | T1 and T2: several teams that block each other in one codebase | Contracts between services, distributed debugging, a shared platform |
| **Microservices** | T2 with a platform team, mature delivery pipeline and monitoring | A large fixed cost in infrastructure and coordination |
| **Event-driven** (as the main integration style) | Many independent reactions to the same business events; workflows that span systems; audit and replay needs | Eventual consistency everywhere; harder testing and tracing |
| **Functions** (serverless) | Spiky, event-triggered or glue workloads; scheduled jobs | Cold starts, limits on duration and connections; costly at steady high load |

Inside any of these, hexagonal structure (business logic in the middle, adapters for the database and external services at the edge) keeps the core testable and makes it possible to swap a provider.

Some workloads should stay in one process regardless of size: anything where microseconds matter or where state must live in memory and be updated in strict order, such as trading engines and real-time game simulation. Network hops between services are too slow and too unpredictable for them.

## 3. Keeping a monolith modular

A monolith fails when everything can call everything. Prevent that from the first week:

- **Organise by business area**, not by technical layer. `billing/` contains its own handlers, logic and data access.
- **Each module has a public interface.** Other modules call that, never its internals.
- **Each table has one owning module.** Other modules ask the owner; they do not query its tables or join across ownership lines in application code.
- **Enforce the rules mechanically**: a dependency check in CI that fails when a module reaches into another's internals.
- **Communicate across modules with explicit calls or in-process events**, not shared mutable state.
- **Keep the application stateless**: sessions, files and caches live outside the process so instances can be added and replaced freely.

A monolith built this way can have a module extracted into a service in weeks if that day comes, because the boundary already exists.

## 4. When to split out a service

Split when at least one of these is true and measured, not anticipated:

- Several teams are slowed by sharing one deployable (merge queues, coordinated releases).
- A component needs to scale very differently from the rest (a hundred times the traffic, or bursty batch work).
- A component needs a different availability level or a different security boundary (payments, personal data).
- A component needs a different technology (GPU inference, a specialised runtime).
- A component must be released on its own cadence or by a different organisation.

Before splitting, have in place: automated build and deploy for each service, centralised logs and request tracing, a defined contract with tests on both sides, timeouts and retries on every call, and an owner on call. Without these the result is a distributed monolith: all the cost of services and none of the independence.

Split one service at a time, starting with the part that has the clearest boundary and the least shared data.

## 5. How parts talk to each other

| Pattern | Use for | Mind |
|---|---|---|
| Synchronous call (HTTP, gRPC) | The caller needs the answer now | Timeouts, retries at one layer only, the callee's outage becomes the caller's |
| Queue with workers | Work that can happen a little later; smoothing bursts | Idempotent handlers; a dead-letter path |
| Publish and subscribe | Several independent reactions to one fact | Consumers must tolerate duplicates and delay |
| Orchestration (a coordinator drives each step) | Business processes with compensation and visibility needs | The coordinator must be reliable; one place to look when it fails |
| Choreography (each part reacts to events) | Simple, loosely coupled reactions | Hard to see the whole process; avoid for money flows |

Avoid transactions that span services. Use a local transaction plus an outbox table to publish the event reliably, and a saga (a sequence of steps with compensating actions) when several services must all eventually agree. Details in `messaging-and-async.md`.

**Words you will meet around service communication.** A *sidecar* is a helper process deployed beside each service to handle networking chores (encryption between services, retries, metrics) so the service code does not have to; a *service mesh* is a fleet of sidecars with central control. Both solve problems of many services owned by many teams. With one or a few deployables, a library and the platform's own TLS do the same job with nothing extra to run.

## 6. Front-end architecture

| Shape | Choose when |
|---|---|
| Server-rendered pages with light interactivity | Forms, tables, content; small teams; best time-to-first-version |
| Meta-framework with server rendering and client components | Product apps that need both SEO and rich interaction |
| Single-page app against an API | Highly interactive tools behind a login where SEO does not matter |
| Static site | Content, documentation, marketing |

Add a backend-for-frontend (one API layer per kind of client) only when web and mobile clients genuinely need different shapes of data. One team, one client: the app's own API is enough.

**Patterns inside the front end.** MVC, MVP and MVVM are ways of separating what is shown, the data behind it and the logic between them. The framework you choose already embodies one; follow its conventions rather than layering another on top. *Micro-frontends* split one web app into separately deployed pieces owned by different teams. Like microservices they solve a team-coordination problem (several teams releasing parts of one page independently) and cost consistency, bundle size and tooling. One team should build one front end.

## 7. Changing an existing architecture

- **Do not rewrite.** Put the new part beside the old, route a slice of traffic or one feature to it, and grow it while the old part shrinks (the strangler pattern).
- **Move data last and carefully**: dual-write or change capture, verify, switch reads, then retire the old store.
- **Keep the old path working until the new one has run in production** through at least one busy period.
- **Record the reason and the plan** in a decision record, including how to turn back.

## 8. Anti-patterns

- **Distributed monolith**: services that must be deployed together or share a database.
- **A shared database between services**: any schema change breaks someone else.
- **Services smaller than a team's attention**: dozens of tiny services for a handful of developers.
- **Event sourcing by default**: adopted for elegance where a table with an audit log would do.
- **Splitting for scale that a second instance would have given.**
- **Layers without purpose**: a gateway, a backend-for-frontend and a service, each passing the same request along unchanged.

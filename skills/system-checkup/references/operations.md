# Operations: shipping, watching and paying for the system

Most of a system's life is spent running. This file covers the delivery pipeline, observability, the operating guide, cost control, and how much of each a project needs.

## Contents

1. How much operations a project needs
2. Environments
3. The delivery pipeline
4. Infrastructure as code
5. Observability
6. Alerts and on-call
7. The operating guide
8. Cost
9. Measuring delivery

## 1. How much operations a project needs

| | Load S, C0 | Load S or M, C1 | Load L or C2 |
|---|---|---|---|
| Environments | Local and production | Local, staging, production | Plus ephemeral preview environments |
| Pipeline | Checks on every change; deploy on merge | The same, with migrations and a smoke test in the pipeline | Staged rollout with automatic rollback |
| Observability | Error tracker, uptime check, platform logs | Plus structured logs, key metrics, a dashboard | Plus distributed tracing, objectives and error budgets |
| Alerting | Email or chat message | Paging for user-facing failures | A rota, escalation, incident process |
| Infrastructure | Platform settings and a config file in the repository | Everything reproducible from the repository | Fully declarative, reviewed changes |
| Operating guide | One page | The standard template | Plus rehearsed recovery and incident drills |

The size of a team changes the tooling it needs: a company of a handful ships with free and built-in tools, while one of hundreds invests in standardised pipelines and automation. Recommend the tooling that fits the size, not the one a large company uses.

## 2. Environments

- **Production** is the only one users touch. **Staging** mirrors it at small scale and uses separate data and credentials. **Local** runs with one command.
- Keep them alike in the ways that cause surprises: same database engine and version, same build artefact, configuration through environment variables.
- No real personal data outside production unless masked.
- Preview environments per change are valuable and nearly free on modern platforms; use them when available.

## 3. The delivery pipeline

A change travels the same automated road every time.

1. **On every change**: format, lint, type-check, unit and integration tests, a secret scan and a dependency scan. A failure blocks the merge.
2. **On merge to main**: build one artefact, run migrations, deploy to staging, run a smoke test.
3. **Promote the same artefact** to production, automatically or with one click.
4. **Verify**: watch the error rate and the key metrics for some minutes; roll back on a regression.

Practices that keep this fast and safe:

- Work in small changes on short-lived branches merged at least daily; hide unfinished work behind a flag rather than on a long branch.
- Keep the main branch always deployable.
- Keep the pipeline under about ten minutes; a slow pipeline is one people route around.
- Deploy and release are different acts: deploy the code dark, release with a flag.
- Rollback is one action and has been tried.

## 4. Infrastructure as code

- Anything created by hand in a console will be forgotten, and cannot be rebuilt in an emergency. Describe infrastructure in files in the repository.
- At small scale the platform's own configuration file is enough. Adopt a general infrastructure tool when there is real cloud infrastructure in more than one environment.
- Changes to infrastructure go through the same review and pipeline as code.
- Keep state files and their locks in managed remote storage; never in the repository.

*GitOps* takes infrastructure as code one step further: the repository is the only way to change what runs, and an automated agent keeps the running system matching what the repository says. It suits teams running many services on an orchestrator. For a product on a managed platform, "deploy on merge" already gives the same benefit: every change is reviewed, recorded and reversible.

## 5. Observability

Three kinds of signal, added in this order:

| Signal | What it is | First steps |
|---|---|---|
| Errors and logs | Discrete events | An error tracker with releases and user context. Logs as structured JSON to standard output with a request ID, never containing secrets or sensitive personal data |
| Metrics | Numbers over time | The four golden signals for each user-facing service: traffic, error rate, latency percentiles, saturation (how full CPU, memory, connections, disk, queues are) |
| Traces | One request's path across components | Worth it as soon as there is more than one service or a slow request nobody can explain |

- Instrument with an open standard (OpenTelemetry) so the backend can change later.
- Put a correlation ID on every request and pass it through every call and job.
- Add a few business metrics (signups, orders, payments succeeded): they catch failures that technical metrics miss.
- Build one dashboard per service that answers "is it healthy?" at a glance.
- Decide retention and cost up front; logs are a classic runaway bill.

## 6. Alerts and on-call

- Alert on symptoms users feel (error rate, latency, a failed critical flow), not on every cause. A full disk matters because writes will fail, so alert before it is full.
- Every alert must be actionable and link to the step in the operating guide. Delete alerts nobody acts on.
- Two severities are enough to start: page now, or look tomorrow.
- Alert on absence too: a scheduled job that did not run, a queue that stopped draining, a heartbeat that stopped.
- A solo developer is on call by default. Make that bearable: managed services, automatic restarts, a status page, and designs that degrade instead of failing.
- After each incident write a short blameless review and make one or two concrete changes.

## 7. The operating guide

Every design ships with `RUNBOOK.md` from `assets/runbook-template.md`: what runs where, how to ship and roll back, what healthy looks like, what to do when something breaks, backups and the restore drill, the growth watchlist, and the routine-care calendar. It is written for someone who did not build the system. Keep secrets out of it.

The growth watchlist is the operational half of right-sizing: every item the design deliberately left out appears there with the measurement that says it is time to add it.

## 8. Cost

Cost is a design input. Estimate it, cap it, and watch it.

**Estimating.** Give a monthly range at launch and at the horizon, built from the handful of items that dominate: database, compute, data transfer, file storage, third-party services billed per use (email, SMS, AI calls, auth). Say when prices were checked. Present a range, never a quote.

**Common surprises**

- Data leaving the cloud (egress), and traffic between zones or regions
- Idle resources billed by the hour: load balancers, gateways, unattached disks, old snapshots
- Per-request pricing that is cheap at low volume and expensive at high volume
- Logs and metrics kept forever at full detail
- Per-seat tooling as the team grows
- AI model calls without a cap

**Levers, in order of ease**

1. Set a budget and alerts on day one; cap spending where the provider allows.
2. Delete what is unused; shut down non-production out of hours.
3. Right-size instances to measured use.
4. Cache and use the CDN to cut compute and transfer.
5. Move cold data to cheaper storage tiers.
6. Commit to steady usage for a discount once the baseline is stable.
7. Change architecture only when one item dominates the bill.

## 9. Measuring delivery

Five measures show whether the delivery process is healthy: how long a change takes to reach production, how often you deploy, how long recovery takes after a failed deployment, what share of deployments fail, and how much deployment work is unplanned rework. Use them to improve your own trend, not as targets and not to compare unlike projects; a measure that becomes a goal gets gamed.

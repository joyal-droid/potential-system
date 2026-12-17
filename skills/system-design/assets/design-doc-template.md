# {{NAME}}: System Design

| | |
|---|---|
| Status | Draft v0.1 |
| Date | {{DATE}} |
| Authors | <!-- GUIDE: who asked for this and who reviewed it; say that the draft was generated with the system-design skill -->|
| Sizing profile | Load {{LOAD}} · Criticality {{CRITICALITY}} · Team {{TEAM}} |
| Doc depth | {{DEPTH}} |

**How to read this.** New to system design? Read section 1, the complexity budget in section 4.3 and the next steps in the last section; the glossary at the end explains every technical term used here. The other sections are reference material for when you build and run the system. Day-to-day operating instructions are in [RUNBOOK.md](RUNBOOK.md).

## 1. Summary

> **In plain words:** <!-- GUIDE: 3-5 sentences a non-engineer could follow. What the system does, the handful of moving parts it has (use everyday comparisons), what it deliberately does not have yet, and roughly what it costs to run. No acronyms here. -->

<!-- GUIDE: then 4-6 lines for a technical reader: the shape of the solution in one sentence and the table below. No history, no restating the request. -->

| Key decision | Choice | Main reason |
|---|---|---|
<!-- GUIDE: the 4-6 decisions that define this design (architecture style, primary data store, hosting, the hardest domain-specific call). Each has an ADR listed in the decision log. -->

## 2. Context and goals

_Why this matters: a design is only "good" relative to what it is for. Non-goals are what keep the system small._

<!-- GUIDE: the problem and the users in a short paragraph, then three lists. -->

**Goals**

**Non-goals**

**Success measures**

## 3. Requirements

_Why this matters: every later choice traces back to a line in this section. If a requirement is wrong, the design is wrong in the same place._

### 3.1 Functional

<!-- GUIDE: table of capabilities with priority Must / Should / Later. "Later" items shape the design only where leaving room is free. -->

| # | Capability | Priority |
|---|---|---|

### 3.2 Quality attributes

<!-- GUIDE: every row needs a number, the plain-language answer it came from, and a way to measure it. Match the sizing profile: do not promise 99.99% for an internal tool, and do not leave durability vague when money is involved. Translation tables are in references/intake.md. -->

| Attribute | Target | In plain words | How it is measured |
|---|---|---|---|
| Availability | | | |
| Latency | | | |
| Data loss tolerated (RPO) | | | |
| Time to recover (RTO) | | | |
| Consistency | | | |
| Security / compliance | | | |

### 3.3 Constraints

<!-- GUIDE: team size and skills, existing stack or cloud commitments, budget, deadline, regulation. Things the design must obey rather than choose. -->

### 3.4 Assumptions

<!-- GUIDE: everything inferred rather than stated by the user. One row each. If an assumption would change a key decision when wrong, say so in "If wrong". -->

| ID | Assumption | Basis | If wrong | How to validate |
|---|---|---|---|---|
| A1 | | | | |

## 4. Sizing

_Why this matters: the size of the system decides how much machinery it deserves. Too much machinery costs months and money; too little breaks when users arrive or when something fails._

### 4.1 Capacity estimate

<!-- GUIDE: paste the tables from scripts/estimate.py (keep the inputs table so readers can re-run it). Then two or three sentences on what the numbers mean for this design. -->

### 4.2 Sizing profile

<!-- GUIDE: state the four axes and what each one drives here. Load tier (from the estimate) drives infrastructure. Criticality drives rigor, applied where the harm is. Team shape drives how many deployables. Budget drives what is rented and on which plans. See references/right-sizing.md. -->

| Axis | Value | What it drives in this design |
|---|---|---|
| Load | {{LOAD}} | |
| Criticality | {{CRITICALITY}} | |
| Team | {{TEAM}} | |
| Budget | {{BUDGET}} | |

### 4.3 Complexity budget

<!-- GUIDE: this section is the guard against over- and under-building. Every heavyweight component must appear in exactly one of the first two tables. -->

**Built now**

| Component | What earns it at this size |
|---|---|

**Deliberately not built**

| Not building | Cheaper option used instead | Add it when (trigger) |
|---|---|---|

**Floor for this criticality (not skipped)**

<!-- GUIDE: the checklist from references/right-sizing.md for this criticality level, each with one line on how the design covers it. -->

- [x] 

## 5. Architecture overview

_Why this matters: this is the map. Everyone who works on the system should be able to redraw it from memory._

<!-- GUIDE: name the style (for example "modular monolith with background workers") and why it fits the team and load. The map below is built by scripts/atlas.py from atlas/system.atlas.json; keep the names in the component table identical to the names on the map. Then the component table. Each component: one responsibility, what it owns, what it depends on. Add a sentence per component in plain words if the name is not self-explanatory. -->

![System map](atlas/system-map-light.svg)

Interactive version, with every part explained and the journeys playable: [atlas/index.html](atlas/index.html)

| Component | Responsibility | Owns | Depends on |
|---|---|---|---|

## 6. Technology stack

_Why this matters: each choice here is something the team has to learn, pay for and keep running. Fewer, well-understood pieces beat many fashionable ones._

<!-- GUIDE: one row per layer actually used. "Why" must tie to a requirement, constraint or the team, in plain language, not to popularity. "Revisit when" is a measurable trigger. Leave out layers this design does not need. -->

| Layer | Choice | Why | Alternatives considered | Revisit when |
|---|---|---|---|---|

Versions, pricing and licences checked on: <!-- GUIDE: the date and how you checked (official docs or web search), or "not verified: confirm before committing" -->

## 7. Data design

_Why this matters: code is easy to change, data is not. Mistakes in how data is stored are the most expensive ones to fix later._

<!-- GUIDE: main entities and relationships (embed the ERD), which store holds what and why, primary keys and the indexes the hot queries need, consistency requirements per data domain, retention and deletion, schema migration approach. -->

<!-- GUIDE: paste the erDiagram block that `atlas.py build` writes to atlas/embed.md. Code hosts draw it; the interactive page shows the same records as cards. -->

| Data domain | Store | Access pattern | Consistency | Retention |
|---|---|---|---|---|

<!-- BEGIN:standard+ -->
## 8. Interfaces

_Why this matters: interfaces are promises to other people and programs. They are hard to change once someone depends on them._

<!-- GUIDE: API style and why, authentication, versioning, pagination, idempotency, rate limits, error model. Then the 6-12 endpoints or events that matter, not a full spec. -->

| Interface | Purpose | Notes |
|---|---|---|

<!-- END -->
## 9. Key flows

_Why this matters: following one request from start to finish is the fastest way to understand a system, and the best way to find where it can fail._

<!-- GUIDE: the 2-4 flows that carry the risk (the money path, the hot read path, the trickiest async path). For each: its numbered picture from the system map, the same numbered steps in plain language, and what happens on failure at each external call. -->

### 9.1 

<!-- GUIDE: one picture per journey from atlas/embed.md, for example ![Checkout](atlas/flow-checkout-light.svg), followed by its numbered steps. -->

<!-- BEGIN:lean -->
## 10. Running it

_Why this matters: most of a system's life is spent running, not being built. The detail is in [RUNBOOK.md](RUNBOOK.md); this is the summary._

<!-- GUIDE: one short section for a small system. How it is deployed and rolled back, backups and how a restore is tested, what is monitored and who is alerted, the first two things that will run out as usage grows and what to do then. -->

<!-- END -->
<!-- BEGIN:standard+ -->
## 10. Scalability and performance

_Why this matters: growth should be a series of planned, cheap steps, each taken when a measurement says so, not a rewrite._

<!-- GUIDE: where the first bottleneck is and how you know; the scaling ladder with a trigger for each step; caching strategy and invalidation; the latency budget for the hottest path. -->

| Step | Trigger (measured) | Change |
|---|---|---|

## 11. Reliability

_Why this matters: everything fails eventually. What matters is how quickly it is noticed, how much is lost and how fast service returns._

<!-- GUIDE: service level objectives, the failure-mode table, backup and restore, degradation behaviour, and disaster recovery sized to the RTO and RPO in section 3.2. -->

| Failure | How we notice | Impact | What happens next |
|---|---|---|---|

<!-- END -->
## 12. Security and privacy

_Why this matters: a breach or a data-protection failure can end a product faster than any outage._

<!-- GUIDE: authentication and authorization model, tenant isolation if any, data classification and what is encrypted where, secrets handling, the top threats and their mitigations, and what each applicable regulation changes in the architecture. -->

<!-- BEGIN:standard+ -->
## 13. Operations

_Why this matters: this is how changes reach users safely and how the team finds out something is wrong before users do. Step-by-step instructions are in [RUNBOOK.md](RUNBOOK.md)._

<!-- GUIDE: environments, CI/CD and rollout strategy, infrastructure as code, observability (logs, metrics, traces, the alerts that page someone), on-call and runbooks. -->

<!-- END -->
## 14. Cost

_Why this matters: architecture is also a monthly bill. Knowing the main cost drivers early prevents unpleasant surprises._

<!-- GUIDE: a monthly order-of-magnitude range for launch and for the horizon, the three biggest cost drivers, and the levers to pull. State the pricing date; never present guessed prices as quotes. -->

| Item | Launch | Horizon | Driver |
|---|---|---|---|

## 15. Delivery plan

_Why this matters: build the thinnest end-to-end version first, then widen it. The order of work matters as much as the design._

<!-- GUIDE: phases with what ships in each and what is deliberately deferred; the test strategy; the migration or rollout plan if something existing is being replaced. Phase 1 should be a walking skeleton: one flow working end to end in production. -->

| Phase | Scope | Exit criteria |
|---|---|---|

## 16. Risks and open questions

| Risk | Likelihood | Impact | Mitigation or next step |
|---|---|---|---|

**Accepted deviations from standard practice**

<!-- GUIDE: one row for every recommendation the owner overruled (see references/principles.md), in their words. Write "None" under the table if there are none. Mark a floor item accepted against advice as such. -->

| Deviation | Standard practice | Why accepted | Risk | Revisit when |
|---|---|---|---|---|

**Open questions**

<!-- GUIDE: questions only the user or a measurement can answer, each with who can answer and what it would change. -->

## 17. Decision log

_Why this matters: in six months someone will ask "why did we do it this way?". These records are the answer._

| ADR | Decision | Status |
|---|---|---|

## 18. Next steps

<!-- GUIDE: 5-8 concrete actions for the first one to two weeks, in order, each small enough to finish in a day or two. Start with accounts and the walking skeleton; include "set up backups and try one restore" and "book the first checkup". -->

- [ ] 

## Appendix A: Glossary

<!-- glossary:start -->
<!-- glossary:end -->

## Appendix B: Further reading

<!-- GUIDE: 3-6 links from references/further-reading.md that match the hard parts of this design. -->

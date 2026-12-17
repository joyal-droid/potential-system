# Intake: a few plain-language questions, then design

The developer may have no system design background. Ask about their product and situation in everyday words, and do the translation into technical targets yourself. Never ask "what is your RTO?"; ask what happens if the system is down for an hour.

## Contents

1. Rules for asking
2. Learn first: codebase and profile
3. The six questions
4. Follow-up probes by kind of system
5. Translating answers into numbers
6. The project profile file
7. Existing systems

## 1. Rules for asking

- **At most six questions, in one batch.** Skip any the request, the repository or the saved profile already answers. Three good questions beat six thorough ones.
- **Offer choices with a default**, and always allow "not sure, you decide". A choice the developer can click or answer with a letter is faster than an essay.
- **If your environment has a question tool** that limits how many questions fit in one call, ask the highest-impact ones there and state the rest as assumptions.
- **One follow-up round at most**, two questions, only when an answer would flip a major decision (for example, "it handles payments" changes the criticality).
- **If the developer says "just decide", or nobody is there to answer**, use the defaults in section 5 and record every one in the assumptions table.
- **Never ask what you can look up**: the stack is in the repository, the scale is in the analytics if they have any.

After the answers, restate the sizing profile in one sentence and what it implies ("small load, real product, solo developer, zero budget: one app on a managed platform, managed Postgres, no servers to run") before writing anything long. That is the moment for the developer to correct a wrong reading cheaply.

## 2. Learn first: codebase and profile

1. `python3 scripts/scan_repo.py . --format md` to see what exists: languages, frameworks, data stores, infrastructure, CI, existing architecture docs.
2. Read `docs/architecture/project-profile.json` if present; it holds earlier answers.
3. Read the request again for facts already given (users, deadline, stack wishes).

Only then decide which questions are still open.

## 3. The six questions

| # | Ask (plain words) | Choices | What it sets |
|---|---|---|---|
| 1 | "What are you building, and what are the three things a user must be able to do on day one?" | Free text | Functional scope, the kind of system, the flows to design |
| 2 | "How many people will use it in the first year?" then "Anything unusual: big files or video, live updates or chat, sudden spikes?" | a) Just us or a few hundred · b) Thousands · c) Hundreds of thousands · d) Millions | The load prior (confirm with the estimate), special workloads |
| 3 | "If it went down for an hour at a busy time, what would happen?" and "Does it handle payments, health records, children's data or anything else regulated?" | a) Annoying, nothing lost · b) We lose sales or customers get stuck · c) Serious harm, money missing or legal trouble | Criticality, availability and recovery targets, compliance |
| 4 | "Who will build and run it, and what do they already know well?" | a) Just me · b) A small team (2 to 5) · c) Several teams · d) 20+ engineers | Team shape, language and framework bias |
| 5 | "How much can you spend each month on running it, and is there a deadline?" | a) Nothing yet · b) Up to about 50 · c) A few hundred · d) Whatever it takes | Budget band, rent-versus-run, launch scope |
| 6 | "What is already decided or already exists?" (code, cloud account, database, tools you must use) | Free text; "nothing" is fine | Constraints. Skip when the repository scan answers it |

### Translating questions 2 to 5

| Answer | Translation |
|---|---|
| 2a | Daily users around 50 to 500. Load tier S almost certainly |
| 2b | Daily users around 500 to 10,000. Tier S, check the estimate |
| 2c | Daily users around 50,000 to 500,000. Tier M, sometimes L |
| 2d | Daily users over a million. Tier L or XL; the estimate decides |
| 3a | Criticality C0: about 99 to 99.5% availability, daily backups, back within a day |
| 3b | Criticality C1: 99.9%, lose at most an hour of data, back within one to four hours |
| 3c, or health, children's or other specially regulated data, or the system itself holds or moves money | Criticality C2: 99.95% or better, lose minutes at most, back within the hour |
| Payments only through a provider's hosted checkout | Does not raise criticality by itself; adds idempotency, verified notifications and reconciliation |
| 4a, 4b | Team T0: one deployable, managed services, the stack the developer knows |
| 4c | Team T1: modular monolith or a few services along team lines |
| 4d | Team T2: services per team, a platform team |
| 5a | Budget B0: zero-cost lane in `startup-stacks.md`; state the catches |
| 5b | Budget B1: pay first for the database (no pausing, backups) |
| 5c | Budget B2: add staging, monitoring, a standby |
| 5d | Budget B3: size to the requirements |

Plain-language targets go in the design's quality table next to the numbers, for example: "Availability 99.9% (down at most about 43 minutes a month); in plain words, an outage loses sales, so we keep a standby".

## 4. Follow-up probes by kind of system

Pick at most two, only for the kind of system identified from question 1.

| Kind of system | Ask | What the answer changes |
|---|---|---|
| Anything with payments | "Do you hold customers' money or pay out to others, or do you only charge cards through a provider?" | Holding or moving money needs a ledger and reconciliation; charging through a hosted checkout keeps card data out of scope |
| Marketplace, bookings, tickets | "Can two people ever try to take the same item or slot at the same moment?" | Reservation and locking design; whether overselling is tolerable |
| Chat, collaboration, live dashboards | "Must updates arrive instantly, or is a few seconds fine? Must every message arrive, in order?" | Polling versus push; delivery guarantees |
| Business software for companies | "Does each customer company need its data strictly separated from the others? Do they need single sign-on?" | Tenant isolation model, identity provider |
| Content or social feed | "Do people mostly read, or do many people post? Is one person ever followed by very many?" | Read path caching, fan-out strategy |
| Files, images, video | "How big are the files and how many a day? Do they need processing after upload?" | Direct-to-storage upload, processing pipeline, CDN cost |
| AI features | "Can your data be sent to an outside AI service, or must it stay in your own environment? Is a wrong answer merely annoying or actually harmful?" | Hosted model versus self-hosted; guardrails and human review |
| Mobile app | "Must it work offline? Do you need push notifications?" | Local storage and sync, push provider |
| Devices, sensors, tracking | "How many devices, how often does each report, and how long do you keep the readings?" | Ingest path, time-series storage, retention |
| Analytics or reporting | "How fresh must the numbers be: live, within minutes, or next day?" | Streaming versus batch |

## 5. Translating answers into numbers

`scripts/estimate.py` needs a few numbers. Use the developer's own figures when they have them. Otherwise start from these, say so, and record them as assumptions.

| Kind of system | Reads per user per day | Writes per user per day | Notes |
|---|---|---|---|
| Internal tool, back office | 20 to 50 | 5 to 20 | Daily users are close to total users |
| Business SaaS | 30 to 100 | 5 to 20 | Peaks in office hours; peak factor 3 |
| Marketplace, e-commerce | 20 to 60 | 1 to 3 | Peak factor 5 or more around sales events |
| Content or social feed | 50 to 200 | 2 to 10 | Reads dominate; cache-friendly |
| Chat | 20 to 50 messages read | 10 to 40 sent | Count concurrent connections, not only requests |
| Devices and telemetry | Low | Devices x reports per day | Write-heavy; retention drives storage |

Other defaults: daily users are about a fifth to a third of monthly users for consumer products and nearer two thirds for work tools; peak factor 3; record size 1 KB; growth doubling yearly for a new product; retention three years. The estimator marks which inputs were given and which were defaults.

## 6. The project profile file

Save what was learned so the next run of any skill starts from it. Path: `docs/architecture/project-profile.json`. Create or update it at the end of intake; never store secrets in it.

```json
{
  "name": "Acme Booking",
  "summary": "Clinics publish appointment slots; patients book and pay a deposit.",
  "updated": "2026-12-18",
  "profile": {"load": "S", "criticality": "C2", "team": "T0", "budget": "B1"},
  "answers": {
    "users_first_year": "thousands",
    "downtime_impact": "customers get stuck; deposits involved",
    "regulated_data": ["payments via provider", "health-adjacent appointment data"],
    "team": "solo developer, strong in TypeScript",
    "monthly_budget": "up to about 50",
    "deadline": "pilot in 8 weeks",
    "already_decided": ["PostgreSQL", "hosted checkout for payments"]
  },
  "stack_detected": ["TypeScript", "Next.js", "PostgreSQL"],
  "designs": [{"path": "docs/architecture/acme-booking/DESIGN.md", "load": "S", "criticality": "C2", "team": "T0", "depth": "standard"}],
  "accepted_deviations": []
}
```

## 7. Existing systems

When the repository already contains a system, the scan answers most of questions 4 and 6. Replace them with:

- "What hurts today?" (slow pages, outages, costs, fear of deploying, a feature that does not fit)
- "What is changing?" (more users, a new product line, a compliance demand, a team that is growing)
- "What must not change?" (public interfaces, data that cannot be migrated easily, contracts)

Design the change, not a rewrite. The existing stack is the default choice for every layer unless the evidence shows it is the cause of the pain.

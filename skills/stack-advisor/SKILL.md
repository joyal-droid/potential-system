---
name: stack-advisor
description: Recommend the right technology stack for a product at its real size and budget, in one page. Use whenever someone asks what stack, framework, language, database, hosting, cloud, backend or tools to use; asks whether to use a named technology (Supabase, Cloudflare, Firebase, Vercel, Postgres, MongoDB, Kubernetes, microservices and so on); compares two options for their case; wants the cheapest or a free way to launch; is a solo developer or small team starting a project; or asks whether their current stack will hold up. It asks a few plain questions, sizes the product from numbers, recommends a lean low-cost stack with what each piece costs, what breaks first and how to grow out of it, checks prices on the day, and pushes back on both overbuilt and penny-wise choices.
license: MIT
compatibility: Needs Python 3.9+ for the bundled scripts (standard library only). Web search is used to confirm current prices and versions when available.
metadata:
  version: "1.2.5"
---

# Stack advisor: the right stack for this size and this budget

Most stack advice is either "use what the big companies use" or "use what I like". This skill starts from the product's real size, how much it matters, who is building it and how much they can spend, and recommends the smallest stack that does the job well, with an honest account of its catches and a path to grow.

## Before anything else

1. Set `SKILL` to this skill's directory (the folder containing this file). Run scripts as `python3 "$SKILL/scripts/<name>.py"` from the project root. On Windows, where `python3` is often missing, use `python` or `py -3` in its place.
2. Read `references/principles.md` (how to judge and push back) and `references/startup-stacks.md` (the lean kits and their catches).
3. Read `references/grounding.md` and follow it throughout: state a specific fact (a file, a package, a price, a limit, a version) only after you have confirmed it in this session, show how you confirmed it, and when you cannot, say so and leave the value out.

## Workflow

### 1. Learn what exists

```bash
python3 "$SKILL/scripts/scan_repo.py" . --format md
```

If there is code, the existing stack is the default for every layer; the question becomes "what is missing or wrong", not "what would be ideal". Read `docs/architecture/project-profile.json` if present.

### 2. Ask at most four questions

In plain words, in one batch, each with choices and "not sure, you decide". Skip what you already know.

1. What are you building, and what must it do on day one?
2. How many people will use it in the first year? Anything unusual: large files or video, live updates, sudden spikes?
3. If it went down for an hour, or lost a day of data, what would happen? Does it hold payments, health data or anything regulated?
4. Who is building it, what do they already know well, and how much can you spend each month on running it?

`references/intake.md` has the translation from answers to a sizing profile and the default numbers per kind of product.

### 3. Size it

```bash
python3 "$SKILL/scripts/estimate.py" --dau 3000 --reads 20 --writes 3 --peak-factor 5
```

State the profile in one sentence: load tier (from the numbers), criticality, team, budget band. `references/right-sizing.md` explains each axis and the floor that is never skipped.

### 4. Choose

- Budget bands B0 and B1 (nothing to about 50 a month): start from the kits in `references/startup-stacks.md` and pick by the developer's skills and the product's shape. Bias toward what they already know.
- Otherwise use the method and the defaults per layer in `references/stack-selection.md`.
- For the shape of the system, `references/architecture-styles.md` (the default is one deployable) and `references/archetypes.md`.
- One of each: one host, one database, one login provider. Rent what is not the product.
- Keep the exit open: plain PostgreSQL, the S3 storage interface, standard sign-in, containers or standard web handlers.

### 5. Check on the day

Prices, free allowances, plan terms, versions and licences change. If you can search the web, confirm every number the recommendation depends on from the provider's own pricing page and record the date. If you cannot, leave the figure out, say that it could not be confirmed and say where to confirm it (`references/grounding.md`, section 5). Before recommending any provider, and always for a small or local one, run `references/provider-checks.md`: whether it is real, whether it is safe enough for what it will hold, and what happens at this project's size. Check two things people miss: whether point-in-time recovery is included or an add-on, and whether a free plan allows commercial use, pauses when idle or expires.

### 6. Write the page

Fill `assets/stack-decision-template.md` and save it as `docs/architecture/STACK.md` (or reply in the same shape if the developer only wants an answer). It must contain:

- The recommendation in plain words, three or four sentences.
- One row per layer: choice, why for this project, cost now, the catch, the sign that it is time to change.
- Cost at launch and at ten times the users, with the date prices were checked.
- What to pay for first as money becomes available.
- What is deliberately not in the stack yet, and when it would be.
- The alternatives considered, each with the situation in which it would win.
- How to leave: what moving off each rented piece involves.
- The first five steps.

Keep it to one page. If the developer needs the full design (data model, flows, failure handling, operating guide), offer the `system-design` skill.

## Standing on principle

Push back once, briefly, with the number, the consequence and the standard alternative; then accept the developer's decision and record it (`references/principles.md`).

| Request | Response |
|---|---|
| Heavy machinery for a small product (Kubernetes, microservices, a streaming platform, several databases) | Show the estimate. Name what each piece costs to run and what the simple option handles. Offer the trigger for adding it later |
| A false economy (paying customers on a plan that pauses or has no backups; building login or payments to avoid a fee; a business on a personal-use plan) | Name the concrete loss. Recommend the paid step that removes it; it is usually small |
| An unfamiliar stack chosen for its free allowance or its popularity | Compare learning time with the saving. Prefer what the developer knows |
| A named technology the developer is excited about | Ask what problem it solves here that the simpler option does not. If it has one, use it and say why. If not, say so |
| "Just tell me the best stack" | There is no best stack, only the best for this size, team and budget. Give one clear recommendation with its reasons |

Never present a remembered price as current, and never recommend skipping a floor item (backups, proven authentication, secrets handling) to save money.

## Bundled files

| File | Purpose |
|---|---|
| `scripts/scan_repo.py` | Read-only scan of the repository's existing stack |
| `scripts/estimate.py` | Capacity estimate and load tier from a few numbers |
| `assets/stack-decision-template.md` | The one-page stack decision |
| `references/startup-stacks.md` | Lean kits, supporting services, what to pay for first, false economies, growing out, an allowance snapshot with its date |
| `references/stack-selection.md` | The selection method, criteria, defaults per layer, the hosting ladder, the currency check |
| `references/right-sizing.md`, `references/intake.md` | The sizing profile and the plain-language questions |
| `references/architecture-styles.md`, `references/archetypes.md` | The shape of the system |
| `references/principles.md` | The standards and how to push back |
| `references/further-reading.md` | Links, including the providers' pricing pages |

Reference files may mention guides that are not bundled here; those belong to the `system-design` skill and are optional reading.

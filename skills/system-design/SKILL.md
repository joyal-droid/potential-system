---
name: system-design
description: Design a software system or architecture at the right size. Asks a few plain-language questions, learns the existing codebase, then writes a detailed design document with an interactive isometric system map, data model, key flows, a justified technology stack (including low-cost and zero-budget startup stacks), decision records and an operating guide. Use whenever someone wants to design, architect, plan or scale a system, app, backend, API, SaaS, platform or feature; asks what architecture, database, hosting or tech stack to use; wants a system design doc, architecture diagram or technical plan; or is starting a project and needs to know how to build it, even if they never say "system design". Built for solo developers and small teams with no architecture background. It prevents both overbuilding and underbuilding, pushes back on choices that break standard practice, and explains every decision in plain words.
license: MIT
compatibility: Needs Python 3.9+ for the bundled scripts (standard library only). The system map's browser check and screenshot use Chrome, Chromium or Edge when one is installed.
metadata:
  version: "1.2.7"
---

# System design at the right size

Turn a short conversation into a design a developer can build, run and explain: a design document, an interactive system map, decision records and an operating guide, sized to the project instead of to the largest system anyone has read about.

The people using this are often one developer or a small team with no system design training. Three things follow from that, and they shape every step below:

- **Ask little, in plain words.** They cannot answer "what is your RPO?". They can answer "what happens if you lose the last hour of data?". Translate; do not interrogate.
- **Right-size.** The usual failure is not a wrong technology. It is the right technology at the wrong size: Kubernetes and Kafka for 500 users, or payments with no backups. Guard against both.
- **Leave them in control.** Explain each choice so they could defend it, say what was deliberately left out and when to add it, and hold to standard practice when a request breaks it.

## Before anything else

1. Set `SKILL` to this skill's directory (the folder containing this file). Run scripts as `python3 "$SKILL/scripts/<name>.py"` from the **project root**. On Windows, where `python3` is often missing, use `python` or `py -3` in its place. Script paths written as `scripts/...` inside the reference files mean the same scripts.
2. Read `references/principles.md`. It is short, and it governs the rest: evidence before advice, independent judgment, how to push back, and how to keep the developer in control.
3. Read `references/grounding.md` and follow it throughout: state a specific fact (a file, a package, a price, a limit, a version) only after you have confirmed it in this session, show how you confirmed it, and when you cannot, say so and leave the value out.

## Which job is this?

| The developer wants | Do |
|---|---|
| A new system or product designed | The full workflow below |
| A feature or change to an existing system designed | The full workflow, in change mode: the existing stack is the default, design the change and not a rewrite (`references/intake.md` section 7) |
| An existing design or system reviewed, or "are we overbuilt / ready to scale?" | Use the `system-checkup` skill if installed; otherwise review with `references/review-rubric.md` and `references/right-sizing.md` |
| Only a stack recommendation | Use `stack-advisor` if installed; otherwise steps 1 to 5, and answer in a page |
| An existing system explained, or only a map of it | Use `system-explain` or `system-atlas` if installed; otherwise steps 1, 7 and the operating guide |
| Code reviewed or quality guardrails set up | Use `code-quality` if installed |
| An existing design updated | Read the design, change what is now untrue, add a decision record for any changed decision, re-run steps 8 and 9 |

## The workflow

Work through the steps in order. Tell the developer where you are in one line per step; they do not need a running commentary.

### 1. Learn what exists (evidence before advice)

```bash
python3 "$SKILL/scripts/scan_repo.py" . --format md
```

Then read what it points at: manifests, the database schema or migrations, infrastructure and CI config, any existing architecture docs and decision records. Read `docs/architecture/project-profile.json` if present; it holds earlier answers and accepted deviations. Re-read the request for facts already given.

What already exists is a constraint, not a suggestion. The scanner never opens `.env` files, and neither should you: read key names from `.env.example` only.

### 2. Ask a few questions

Follow `references/intake.md`. In short:

- At most **six questions in one batch**, in everyday language, each with choices and a default, always allowing "not sure, you decide". Skip whatever step 1 already answered. Use a question tool if your environment has one.
- The six cover: what it does and the day-one must-haves; how many users and anything unusual about the workload; what an hour of downtime or lost data would mean, and any regulated data; who builds and runs it and what they know; the monthly budget and deadline; what is already decided.
- One follow-up round of at most two questions, only if an answer would flip a major decision.
- If they say "just decide", or nobody is there to answer, use the defaults in `intake.md` and record each as an assumption.

Then **restate the sizing profile in one or two sentences** with what it implies, and let them correct it before you write anything long. Example: "Small load, a real product that takes payments, one developer, about 50 a month to spend. That points to one application on a managed platform with a managed Postgres database, a hosted checkout so card data never touches you, and no servers to look after."

### 3. Scaffold and estimate

```bash
python3 "$SKILL/scripts/scaffold.py" init --name "<Project name>" \
  --load S --criticality C1 --team T0 --budget B1        # provisional values from step 2
# fill docs/architecture/<slug>/design-inputs.json with the numbers from intake, then:
python3 "$SKILL/scripts/estimate.py" --input docs/architecture/<slug>/design-inputs.json \
  --out-json docs/architecture/<slug>/estimate.json --format md
```

The scaffold creates `docs/architecture/<slug>/` with `DESIGN.md` and `RUNBOOK.md` (already trimmed to the right depth), `design-inputs.json` and `adr/`, and it creates or updates `docs/architecture/project-profile.json`. Save the developer's answers into the profile's `answers` now, so every later run starts from them.

The estimator computes request rates, storage, bandwidth, a growth projection and the **load tier** from numbers instead of adjectives. If the tier it reports differs from the provisional one, the numbers win: re-run `scaffold.py init` with the corrected values and `--force` before writing content. Read `references/requirements-and-estimation.md` for default inputs per kind of system and for finding the first bottleneck.

### 4. Right-size

Read `references/right-sizing.md`. For a desktop program or a game, read `references/desktop-and-games.md` first: there is no load tier. Fix the four axes (Load, Criticality, Team, Budget), then draw up the **complexity budget**, which becomes section 4.3 of the document and is the heart of the design:

- **Built now**: each non-trivial component and what earns it at this size.
- **Deliberately not built**: each tempting component left out, the cheaper thing used instead, and a measurable trigger for adding it. This is what stops overbuilding without leaving the developer stranded later.
- **The floor**: the essentials for this criticality that are never skipped (backups with a tested restore, proven authentication, secrets handling, and more as criticality rises), each with how it is covered. This is what stops underbuilding.

Design for the tier the numbers show today, and plan the path to the tier the projection reaches. Do not build the horizon on day one.

### 5. Choose the shape and the stack

- **Shape**: `references/architecture-styles.md` (the default is one deployable with clean internal modules and background workers) and `references/archetypes.md` (starting shapes for 25 common kinds of system).
- **Stack**: `references/stack-selection.md` for the method and the defaults per layer. For budget bands B0 and B1, start from the kits in `references/startup-stacks.md`: lean, low-cost and zero-cost combinations (a Postgres backend platform, an edge platform, a framework on a hosting platform, one small server and others) with the catches of each and what to pay for first.
- Prefer what the developer already knows and what the repository already uses. Spend novelty only where the product is different.
- **Check currency on the day.** Versions, prices, free allowances and licences change. If you can search the web, verify the ones the design depends on and record the date in the stack section. If you cannot, leave the figure out and list it under what could not be confirmed, with where to confirm it (`references/grounding.md`, section 5). Never present remembered prices as current. Run `references/provider-checks.md` for any provider the design depends on.

Every stack row needs a reason tied to this project, the alternatives considered (including the simpler one), and a trigger to revisit.

### 6. Design the parts that matter

Load only the references this system needs:

| Topic | Reference |
|---|---|
| Stores, schema, indexes, transactions, tenancy, migrations, retention | `references/data-design.md` |
| API style and conventions, API security, rate limits, live updates, webhooks, uploads | `references/api-and-realtime.md` |
| Background jobs, queues, events, idempotency, outbox, multi-step processes | `references/messaging-and-async.md` |
| Caching, CDN, latency budgets | `references/caching-and-performance.md` |
| Availability targets, scaling ladder, failure handling, backups, recovery | `references/reliability-and-scaling.md` |
| Threats, sign-in, permissions, data protection, regulations | `references/security-and-compliance.md` |
| Environments, delivery pipeline, monitoring, alerts, cost | `references/operations.md` |
| AI features: models, retrieval, agents, evaluation, guardrails | `references/ai-systems.md` |

### 7. Build the system map

Read `references/diagrams.md`. Every design gets an interactive map: one offline page where the developer can select any part and read what it does in plain words, play each key journey step by step, drag a slider to see what growth changes, and read the full documents with hover explanations of the terms.

```bash
python3 "$SKILL/scripts/atlas.py" init --design-dir docs/architecture/<slug>     # after the component table and complexity budget are written
# finish docs/architecture/<slug>/atlas/system.atlas.json: kinds, zones, connection labels, journeys, data, plain words
python3 "$SKILL/scripts/atlas.py" build docs/architecture/<slug>/atlas/system.atlas.json
```

- The model's names come from the design: the same components, the same journeys, the same tables. The build compares them and warns on a mismatch.
- Give every part a `plain` sentence and a `why`. Give the one or two journeys that matter, with what happens when a step fails. Give each deferred item its trigger.
- Fix every error, then **look at `atlas/preview.png`**. If roads tangle, reorder parts or pin them as the reference describes, and build again.
- Paste the pictures and Mermaid blocks from `atlas/embed.md` into the design document.
- Offer the live preview (`atlas.py serve`) when the developer wants to watch the map change as you work, and `--live` only for health addresses they give you.

No other diagram tool is required.

### 8. Write it down

Read `references/doc-writing.md`, then fill the scaffolded files. Replace every `<!-- GUIDE: ... -->` comment with content and delete the comment.

1. **`DESIGN.md`**: every section specific to this system. Lead with the "In plain words" paragraph a non-engineer can follow. After the documents are final, build the map once more so its Documents view shows them.
2. **Decision records** for choices that are expensive to reverse (style, primary data store, hosting, authentication, tenancy, any accepted deviation):
   `python3 "$SKILL/scripts/scaffold.py" adr --dir docs/architecture/<slug> --title "Use a modular monolith"`
3. **`RUNBOOK.md`**: the operating guide for someone who did not build the system: how to ship, how to tell it is healthy, what to do when it breaks, how to restore, and the **growth watchlist** with one row per deferred item saying where to see its trigger.
4. **Glossary**, built from the terms the documents actually use:
   `python3 "$SKILL/scripts/glossary.py" docs/architecture/<slug>/DESIGN.md --write`
5. **Working agreement for coding agents.** Offer to add a short block to the repository's `AGENTS.md` so any coding agent follows this design, its decision records and a definition of done instead of its own defaults. On a yes:
   `python3 "$SKILL/scripts/agent_guardrails.py" --design-dir docs/architecture/<slug>`
   It touches only its own marked block. With nobody to ask, list it under next steps instead.

### 9. Check it

```bash
python3 "$SKILL/scripts/check_design_doc.py" docs/architecture/<slug>/DESIGN.md
```

The checker looks for unfilled sections, missing numbers, stack rows without reasons, broken links, figures that contradict the estimate, heavy components the profile does not justify (overbuilding), essentials the criticality requires that the document never mentions (underbuilding), an incomplete operating guide, and a system map that is missing, failed its checks or disagrees with the document. Fix every error. For each warning, fix it or record it under risks or accepted deviations. Then read the summary and the complexity budget once as someone who knows nothing about the project.

A passing check means the document is complete and consistent. It does not mean the design is right; that still rests on your judgment and the developer's.

### 10. Hand it over

Keep the closing message short and useful:

- What was created, with paths.
- The sizing profile in one line and the shape of the system in two.
- **Decisions the developer made** and **defaults you chose for them**, kept apart, the defaults marked as easy or hard to change.
- What is deliberately not built and the first trigger likely to fire.
- The top two or three risks and any accepted deviations.
- Expected monthly cost and the date prices were checked.
- What was verified and what is assumed, including whether the map passed its automated checks or was also looked at.
- Where the interactive map is (`atlas/index.html`) and that it opens offline; offer to send it.
- The first three next steps.

## Standing on principle

Agreement is not the service; a sound design is. Evaluate every proposal, from the developer or from any AI agent including yourself, against the requirements, the evidence and the standards in `references/principles.md`.

When a request conflicts with them, push back once, briefly:

1. Name the conflict in a sentence.
2. Give the concrete consequence, with a number if you have one (cost a month, weeks of work, what is lost when it fails).
3. Offer the standard alternative that still gets them what they want.
4. Ask for the decision and accept it. No nagging, no silent compliance, no quietly doing something else.
5. Record it: a decision record, or a row in "Accepted deviations".

How hard to push depends on the class of issue:

| Class | Example | Response |
|---|---|---|
| Preference | Framework among sound options | Their call. Mention a tradeoff once, then follow |
| Proportionality | Microservices for one developer; no cache at very high load | Push back with the estimate's numbers. If overruled, comply and record the deviation |
| Floor | No backups, secrets in the repository, home-made password hashing, money moved without idempotency | Push back firmly with the concrete harm. Never present it as the recommendation. If they insist, record it as accepted against advice |
| Refuse | Plain-text passwords or card numbers, evading a legal duty | Decline that part and offer the safe route to the same goal |

Change your position for new information, not for pressure, and say what evidence would change it.

## When nobody is there to answer

If the run is unattended or questions go unanswered: use the defaults in `references/intake.md`, state at the top of the summary which reading of the request you took, record every default in the assumptions table, follow the standard on any point where the stated preference conflicts with a floor item, and leave those as open questions. Do not install anything.

## Things to avoid

- Starting from a favourite architecture instead of from the profile.
- Asking for technical numbers the developer cannot know.
- Adding a component because large companies use it. Each one must be earned by a number or a requirement of this project.
- Skipping a floor item because the project is small.
- Generic text. A sentence that could sit unchanged in any design document should be cut.
- Stating versions, prices or limits from memory as if current.
- Rewriting an existing system when the request was a change.
- Copying text or images from the further-reading sources. Link to them; write your own explanation.

## Bundled files

**Scripts** (Python standard library only; each has `--help`)

| Script | Purpose |
|---|---|
| `scripts/scan_repo.py` | Read-only scan of a repository: languages, frameworks, data stores, infrastructure, CI, existing docs |
| `scripts/scaffold.py` | Create the design folder, design doc, operating guide, inputs file, project profile; create decision records |
| `scripts/estimate.py` | Capacity estimate, growth projection and load tier from a few numbers |
| `scripts/atlas.py` | Build the interactive system map: draft a model from the design, validate it, write the page, pictures and Mermaid text, run the browser check, serve a live preview |
| `scripts/glossary.py` | Build the plain-language glossary from the terms the documents use |
| `scripts/agent_guardrails.py` | Insert or refresh the working agreement for coding agents in `AGENTS.md` |
| `scripts/check_design_doc.py` | Check the design and operating guide for completeness, consistency, overbuilding and underbuilding |
| `scripts/check_evidence.py` | Check that the facts a document states are tied to evidence that exists: cited files and lines, quoted words, addresses and dates |
| `scripts/decisions.py` | Create, list and check project-wide decision records in `docs/decisions/` (also reads the records in a design's `adr/` folder) |

**Templates and assets**: `assets/design-doc-template.md`, `assets/runbook-template.md`, `assets/adr-template.md`, `assets/decision-record-template.md`, `assets/agent-guardrails-template.md`, `assets/glossary.json`, `assets/atlas/` (the page's stylesheet and script).

**References** (read when the step calls for them)

| File | Read it when |
|---|---|
| `references/principles.md` | Always, first |
| `references/grounding.md` | Always: what may be stated as fact, how to show it, and what to do when it cannot be confirmed |
| `references/major-decisions.md` | A choice is hard or costly to undo, or a decision needs recording |
| `references/provider-checks.md` | The design depends on an outside provider, above all a small or local one |
| `references/sources.md` | Someone asks where a rule in the three guides above comes from |
| `references/intake.md` | Before asking anything |
| `references/right-sizing.md` | Setting the profile and the complexity budget |
| `references/desktop-and-games.md` | The system is a desktop program or a game: what replaces the load tier, signing, updates, frame budget |
| `references/requirements-and-estimation.md` | Turning answers into targets and numbers |
| `references/architecture-styles.md`, `references/archetypes.md` | Choosing the shape |
| `references/stack-selection.md`, `references/startup-stacks.md` | Choosing the stack; the second for small budgets |
| `references/data-design.md`, `references/api-and-realtime.md`, `references/messaging-and-async.md`, `references/caching-and-performance.md`, `references/reliability-and-scaling.md`, `references/security-and-compliance.md`, `references/operations.md`, `references/ai-systems.md` | Designing that part of the system |
| `references/diagrams.md` | Before building the system map: the model format, kinds, layout, journeys, growth triggers |
| `references/doc-writing.md` | Before writing |
| `references/review-rubric.md` | Reviewing a design, your own included |
| `references/further-reading.md` | Pointing the developer to deeper explanations of a topic |

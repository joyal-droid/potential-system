# System Design Skills

Skills for coding agents that design, map, explain and check software systems **at the right size**. Built for solo developers and small teams who are not system design experts: you answer a few plain questions, and you get a design you can build, run and explain, with an interactive map of the system and the documents to operate it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="examples/acme-booking/docs/architecture/acme-booking/atlas/system-map-dark.svg">
  <img alt="An isometric system map: people, a hosting platform, a database and rented services on floating platforms, connected by labelled roads" src="examples/acme-booking/docs/architecture/acme-booking/atlas/system-map-light.svg">
</picture>

The picture is a still of the interactive map from the worked example. Download [`examples/acme-booking/docs/architecture/acme-booking/atlas/index.html`](examples/acme-booking/docs/architecture/acme-booking/atlas/index.html) and open it: select any part, play a journey, drag the growth slider, read the full documents.

## What you get

| Skill | Ask it | It produces |
|---|---|---|
| **system-design** | "Design a booking app for small clinics. I'm one developer with 50 a month." | A design document, an interactive system map, decision records, an operating guide, rules for coding agents |
| **system-atlas** | "Draw my system so my co-founder understands it." | The interactive map on its own, from a description, a design or a codebase |
| **system-explain** | "I inherited this project. How does it work?" | A plain-language guide and map of an existing system, honest about what is inferred |
| **system-checkup** | "Is this overkill for where we are? What breaks first?" | A short, ordered list of what to remove, what is missing and which growth triggers have fired |
| **stack-advisor** | "What stack should I use? I have no budget." | One page: a lean stack, what each piece costs, its catches, and when to change it |
| **code-quality** | "Review what my agent just wrote." | A review with severity labels and what was actually verified; quality checks sized to the project |
| **decision-advisor** | "Should every customer share one database, or get their own?" | The evidence, real options with what each costs and how hard it is to undo, a recommendation and what would change it, and a short decision record. Also checks a provider before you depend on it |
| **project-memory** | "Remember this from now on." / "Where did we stop?" | A memory in the project's own repository that every agent loads at the start of every session: standing instructions, where the work stands, lessons, and pointers to the decisions and documents |
| **product-shaping** | "Here is my idea. What do I build first?" | A product brief: the first version as one journey, what is left for later and why, and the riskiest assumptions with a cheap test for each |

Each skill works on its own. Together they cover a system's life: decide what to build first, choose, design, map, build with guardrails, decide the things that are hard to undo, remember between sessions, understand, check, grow.

## The idea: right-sizing

The usual design mistake is not a wrong technology. It is the right technology at the wrong size: Kubernetes and a streaming platform for 500 users, or payments with no backups. These skills size every system on four independent axes before choosing anything.

| Axis | Decided by | Drives |
|---|---|---|
| Load: S, M, L, XL | Numbers, from a bundled capacity estimator | Infrastructure |
| Criticality: C0, C1, C2 | What a failure or lost data would cost | Rigor |
| Team: T0, T1, T2 | Who builds and runs it | How many deployable parts |
| Budget: B0 to B3 | Monthly money to run it | What is rented, on which plans |

Every design then carries a **complexity budget**:

- **Built now**: each part, and what earns it at this size.
- **Deliberately not built**: each tempting part left out, what is used instead, and the measurable sign that it is time to add it.
- **Never skipped**: the essentials for this criticality, such as backups with a tested restore, proven sign-in and secrets kept out of the code.

A bundled checker reads the finished design for heavy parts the size does not justify and for essentials that are missing.

## They stand on principle

- **Evidence before advice.** The skills scan your repository and read your earlier answers before recommending anything. What exists is a constraint.
- **They do not simply agree.** A proposal from you or from any AI agent is checked against the requirements and standard practice.
- **They push back once, then respect your call.** They name the conflict, give the concrete cost, offer the standard alternative, ask for your decision and record it. Preferences are yours. "No backups" gets a firm push.
- **You stay in control.** Every design separates the decisions you made from the defaults chosen for you, and writes a short working agreement into `AGENTS.md` so other coding agents follow the design and a definition of done.

## Low-cost and zero-budget stacks

For small budgets the skills start from lean kits: a hosted Postgres backend, an edge platform, a framework on a hosting platform, a mobile-first kit, one small server, or a cloud account with credits. For each they give what it costs, what breaks first, what to pay for first, the false economies to refuse, and how to leave. Prices carry the date they were checked, and the skills tell the agent to check again on the day.

## The interactive map

One self-contained HTML file per system, drawn by an engine written for these skills.

- **Map**: floating platforms for each area, an object for each part, labelled roads between them. A cloud means another company runs it.
- **Select a part**: what it does in plain words, why it is there, what it costs, how to tell it is healthy.
- **Play a journey**: step through a request with a moving marker and a note on what happens if a step fails.
- **Grow it**: drag the number of daily users and see which left-out parts become due, and where.
- **Data, States, Decisions, Operate**: the records, their lifecycles, what was built and left out, and how to run it.
- **Documents and Glossary**: the full design, operating guide and decision records, with technical terms explained on hover.
- **Live**: a preview server redraws the page as files change, and can show green or red health dots from addresses you give it.

It opens offline, works in light and dark, and also writes small pictures and Mermaid text for your Markdown. Every build is checked, including a run through every view in a real headless browser when one is installed.

## They say only what they have confirmed

An assistant can state something false in the same confident voice as something true. The skills are built to make that visible and checkable.

- **A fact comes with how it was confirmed.** A file, a package, a price, a limit or a version is stated only after it was confirmed in the session: the file and line, the command and what it printed, or the page and the date.
- **What cannot be confirmed is refused, not guessed.** The skill says so, leaves the value out and says where to confirm it. It keeps helping with everything that is confirmed. A project that prefers a labelled guess can choose that in one setting.
- **A program checks the evidence.** `check_evidence.py` fails a document when a cited file or line does not exist, when quoted words are not in the file, when a checked fact has no address and date, or when a figure points at no evidence.
- **Agents stop only where it matters.** A choice that is easy to undo is made and listed afterwards. A choice that is hard or costly to undo stops the agent, which sets out the options and asks you.
- **Providers are checked before they are recommended.** Is the company real (official registers, not its own claims), is it safe enough for what it will hold, and what happens at your size: limits, cost at the next size, how hard it is to leave.
- **The newer guides name a source for every rule.** [`sources.md`](skills/system-design/references/sources.md) lists 59 sources with how much of each was read, and `tools/check_sources.py` fails when a rule has none.

## A memory that every session starts with

A coding agent begins each session knowing nothing about the last one. Connect the skills to a project and that changes.

```bash
python3 install.py --project ~/code/my-app --connect --name "My app"
```

- **One file every agent loads.** A short, generated summary of the project's memory is written into `AGENTS.md`, which Codex and Cursor load by themselves. Claude Code reads a project's `CLAUDE.md` in place of it, so the command adds the one-line import that brings `AGENTS.md` in.
- **What it holds.** The owner's standing instructions, where the work stands (done, next, open), lessons, and where the product brief, decisions, design and skills are. The agent records an instruction when it is given and a note when the work stops.
- **It stays current.** In Claude Code a session-start command prints a fresh summary only when the stored one is out of date. `memory.py check` fails when the summary is stale, over its line budget, or holds something that looks like a secret.
- **It stays in your repository.** The memory is plain files under `docs/memory/` in the project's own repository. Nothing is stored anywhere else, and nothing about your project goes into this skills repository.
- **Advice, not enforcement.** An instruction file is context an agent usually follows. For a rule that must hold every time, add a check outside the conversation.

This repository uses it on itself: see [`AGENTS.md`](AGENTS.md), [`docs/memory/`](docs/memory/), [`docs/decisions/`](docs/decisions/) and [`docs/product/PRODUCT.md`](docs/product/PRODUCT.md).

## Install

Python 3.9 or later is the only requirement, on Linux, macOS or Windows. On Windows, type `python` or `py` wherever a command below says `python3`.

**Any agent that supports Agent Skills** (Claude Code, Cursor, Codex and others):

```bash
npx skills add joyal-droid/potential-system          # or a local path to this folder
```

**Claude Code plugin:**

```
/plugin marketplace add joyal-droid/potential-system
/plugin install sysdesign@system-design-skills
```

**Copy or link the folders yourself:**

```bash
python3 install.py --project ~/code/my-app          # into .claude/skills
python3 install.py --project ~/code/my-app --target agents   # into .agents/skills
python3 install.py --global --link                  # for every project, following this checkout
                                                    # (Windows links only in Developer Mode; otherwise it copies and says so)
```

**Claude apps:** package the skills with `python3 tools/package_skills.py` and upload the `.skill` files from `dist/` where you manage skills.

Then ask your agent in plain words. For example:

> Design a system for a marketplace where local bakeries sell pre-orders. It's me and one friend, about 100 a month to spend.

## What a run leaves in your repository

```
docs/architecture/
  project-profile.json          your answers and the sizing profile, reused by every skill
  <system>/
    DESIGN.md                   the design, with a plain-language summary and glossary
    RUNBOOK.md                  ship, check health, recover, and the growth watchlist
    adr/0001-....md             one short record per hard-to-reverse decision
    atlas/index.html            the interactive map (offline, self-contained)
    atlas/system-map-light.svg  pictures for the documents
    atlas/system.atlas.json     the model the map is drawn from
    estimate.json               the capacity estimate
docs/decisions/
  README.md                     the index of decisions, and one line for each quick call
  0001-....md                   one short record per decision that is hard to undo, with its evidence
docs/product/PRODUCT.md         the first version, what is left for later, the assumptions to test
docs/memory/MEMORY.md           standing instructions, lessons, where things are (with --connect)
docs/memory/LOG.md              what was done, what comes next, what is open, newest first
CLAUDE.md                       one line that imports AGENTS.md, so Claude Code loads it
.claude/settings.json           a session-start command that reports an out-of-date memory summary
AGENTS.md                       a working agreement and the memory summary (only their own marked blocks)
```

## Examples

| Example | Profile | Shows |
|---|---|---|
| [`examples/acme-booking/`](examples/acme-booking/docs/architecture/acme-booking/DESIGN.md) | Small load, sensitive data, one developer, about 50 a month | A standard-depth design: budget against essentials, a recorded deviation, payment integrity without a ledger |
| [`examples/trailbook/`](examples/trailbook/docs/architecture/trailbook/DESIGN.md) | Tiny, low stakes, zero budget | A lean design on free plans with their catches named and backups still covered |
| [`docs/how-it-works/`](docs/how-it-works/HOW-IT-WORKS.md) | This repository | The skills documenting themselves with their own map |

## Repository layout

```
skills/<name>/SKILL.md      instructions the agent follows
skills/<name>/references/   guides read when a step needs them
skills/<name>/scripts/      Python programs, standard library only
skills/<name>/assets/       templates, the glossary, the map's stylesheet and script
skills/<name>/evals/        evaluation cases
examples/                   complete worked examples
docs/                       how it works, sources and method, the test report
tests/                      the test suite
tools/                      validate, sync shared files, check that rules name their sources, rebuild or check the examples, package, coverage audit
```

Companion skills carry copies of the shared files they need so each installs alone; `tools/sync_shared.py` keeps the copies identical.

## How it was built and tested

The guides were written after reading all 400 guides of ByteByteGo's System Design 101 and a wide set of other engineering sources, then audited against those topics. The skills were run end to end on contrasting scenarios and the failures fed back into the instructions and programs. [`docs/training-report.md`](docs/training-report.md) records what was tested, what broke and what was not tested. [`docs/sources-and-method.md`](docs/sources-and-method.md) lists the sources.

```bash
make check          # 139 tests, skill validation, shared-file sync, a source on every rule, examples match a fresh build
```

Without `make` (for example on Windows): `python -m unittest discover -s tests`, `python tools/validate_skills.py`, `python tools/check_sources.py` and `python tools/build_examples.py --check`.

[![checks](https://github.com/joyal-droid/potential-system/actions/workflows/ci.yml/badge.svg)](https://github.com/joyal-droid/potential-system/actions/workflows/ci.yml)
The same checks run on GitHub for every push, on Linux and Windows, with the oldest supported Python (3.9) and the newest stable one (3.15). Each run also opens the three example maps in a headless browser. macOS has the same checks as a separate workflow that you start yourself (the Actions tab, "checks on macOS", "Run workflow"): GitHub is often short of Mac machines, and a job left waiting for one is cancelled and would mark a good push as failed.

### Field-tested on public code

Before each release from 1.2.2 on, the programs were run on real, public open-source projects, about 720 of them in 12 rounds: small libraries and command-line tools, web products, mobile and desktop apps, games, infrastructure code, notebooks, and some of the largest codebases there are. For more than 300 of them the right answer was written down before the run, so the result is a count and not an opinion. They were also run on projects built to break tools (files that are not text, link loops, folders where files belong), on hundreds of damaged map models, and on true evidence tables with one false detail planted at a time.

What that found and changed:

- More than 50 faults were found and fixed, each with a test. The suite grew from 95 tests to 139.
- No program now answers any of those inputs with a crash.
- The evidence checker caught every one of 1,008 planted false details.
- No program opens a file that looks like it holds secrets, or a file git ignores; a test records every file each program opens. Nothing shaped like a key or token appeared in the scans' output for any of the projects searched.
- Where the scan cannot be sure what a project is, it breaks the answer into parts, checks it against the project's own description and package manifest, and says how sure it is. On the projects with written expectations, 283 of 320 kinds were right, and most of the wrong ones were reported as uncertain rather than stated with confidence.

## Honest limits

- Size limits and triggers are planning heuristics. A load test beats any table.
- Only six guides carry a source on every rule: confirmed facts, decisions, provider checks, the product method, project memory, and desktop programs and games. The older guides (sizing, stacks, architecture and the topic guides) were written from the sources in `docs/sources-and-method.md` and contain the author's planning heuristics.
- The evidence check confirms that evidence exists and is well formed. It cannot tell whether a page really says what a document claims. No technique here removes invented facts entirely; for anything expensive to get wrong, a person checks the evidence.
- Thirteen of the 59 sources were read only as extracts, such as a paper's abstract. The ledger marks them, and the source check reports how many rules rest on those alone.
- The provider checks name Indian registers because those were the ones read. Elsewhere, use the equivalent official register.
- Prices and free allowances were checked on 17 and 18 December 2026. They change; the skills say so and ask the agent to re-check.
- The security and compliance guidance maps requirements to design decisions. It is not legal advice.
- The stack scan reads files, not intentions. A library or framework that ships sample apps can still be labelled by its samples; the report then says it is uncertain, and the agent should ask.
- The map engine lays parts out on a grid with simple routing. Busy systems (more than about 18 parts) read better as two maps.
- A passing check means a design is complete and consistent. Whether it is right still depends on judgment, yours included.

## Licence and credits

MIT for everything in this repository. See [`NOTICE.md`](NOTICE.md) for what was studied and how: ByteByteGo's guides are linked, not copied; the map engine was written from scratch after studying Archify's approach and includes none of its code.

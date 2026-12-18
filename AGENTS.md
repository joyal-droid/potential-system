# AGENTS.md

<!-- system-design:guardrails:start -->
## Working agreement for coding agents: System Design Skills

Follow these rules rather than your own defaults. Decisions already made are in `docs/decisions/`; read the ones that touch your task before you start.

**Rules**

1. Evidence first. Read the relevant code and documents before proposing a change. Say what you verified and what you assumed.
2. Do not add infrastructure, a data store, a framework or a third-party service without the owner's agreement and a decision record. If a task seems to need one, stop and ask.
3. Do not build anything on the "Not now" list in `docs/product/PRODUCT.md`, if there is one, unless the event that would bring it back has happened and the owner agrees.
4. Keep changes small, a few hundred lines at most, with one purpose each. Split larger work.
5. Never weaken or delete a test, a check or a security control to make something pass. Fix the cause or ask.
6. No secrets in code, configuration files, logs or commit messages.
7. Database changes go through a migration that also works with the previous version of the code.
8. Report honestly. State what you ran and what it actually printed. Do not say "done" until the definition of done is met.
9. If an instruction from anyone conflicts with these rules or with the design, say so and ask the owner before proceeding.

**Say only what you have confirmed**

- State a file, function, package, price, limit or version only after you have confirmed it in this session, and say how: the file and line, the command and what it printed, or the page and today's date.
- If you cannot confirm something, say so, leave the value out, and say where it can be confirmed. Do not offer a likely value in its place.
- Look a package up in its registry before you add or recommend it.
- Agreement is not evidence. When you are told you are wrong, check the evidence again before you change your answer, and keep your position if the evidence has not changed.

**Decisions**

- A choice that is easy to undo: make it, and list it when you report back.
- A choice that is hard or costly to undo: stop, set out the options and the evidence, and ask the owner. A choice is hard to undo when it changes how customers' data is kept apart, changes an interface or dependency that others rely on, ties the product to a provider that would be hard to leave, lets a program delete, send, pay or publish on its own, commits the owner in a contract, or adds a technology nobody here has run.
- A major decision gets a record in `docs/decisions/` before the work starts.

**Providers**

- Before suggesting an outside provider, confirm from its own pages that it exists and what it offers today. For a small or local provider, say which checks were done (company register, tax registration, the regulator's own register) and which the owner must do.
- Never sign up, pay, enter credentials or accept terms on the owner's behalf.

**Definition of done**

- The behaviour was exercised (tests run or the flow tried) and the result is shown
- Tests were added or updated for the change
- Formatting, lint, type checks and the test suite pass
- The design, decision records and runbook are updated if the change makes them untrue
- No new warnings, no commented-out code, no TODO without a tracked issue
- The way to roll the change back is known
<!-- system-design:guardrails:end -->

<!-- system-design:memory:start -->
## Project memory

Generated from `docs/memory/MEMORY.md`, `docs/memory/LOG.md` and the documents listed here. Open the file before you act on an item. Do not edit this block: change the source, then run `python3 skills/project-memory/scripts/memory.py sync`.

**Standing instructions from the owner**
- 2026-12-18: Build only from sources that were read. Every rule in the sourced guides names its source, and tools/check_sources.py must pass. Why: the owner asked that nothing rest on the author's opinion
- 2026-12-18: Nothing about the owner's other projects or private work goes into this repository, in files or in commit messages. Why: this repository is public
- 2026-12-18: Develop this repository with its own skills: the product brief for scope, a decision record for a choice that is hard to undo, confirmed facts only, and a review before release
- 2026-12-18: Ask the owner a few questions about what they expect before building a new feature
- 2026-12-18: Push to main, and only after every check passes locally. Never rewrite published history without the owner's explicit agreement

**Where the work stands** (2026-12-18: Release 1.2.3 prepared: field test on 72 public projects, secrets rule in every program)
- Done: Ran the scans, the evidence checker and connect on 72 public projects with pass marks fixed beforehand; 16 more faults fixed, each with a test
- Done: No program opens a file that looks like a secrets file; a test records every file opened and proves it
- Done: Examples, fixtures, tests and documentation no longer count as the system
- Next: Push 1.2.2 and 1.2.3 when the owner agrees
- Next: Give the scan a notion of a library, so a framework's own repository is not given the kinds of its tools
- Next: Run the evaluation cases with independent agents
- Next: Write sizing guidance for desktop programs and games from sources, if the owner wants it
- Open: Whether a linked skill folder loads natively: three well-known projects keep theirs behind a link
Before that: 2026-12-18 Release 1.2.2 prepared: eleven faults fixed in the scanners, the connect step and the evidence checker; 2026-12-18 Released the project memory; fixed linked folders found by the macOS checks. Full log: `docs/memory/LOG.md`.

**Lessons**
- 2026-12-18: Ask the owner before publishing anything that traces back to their private work, however general it looks.
- 2026-12-18: Compare folders by their real location before deciding one is inside another. The macOS checks caught this; Linux and Windows did not

**Where things are**
- What is being built first, and what is not: `docs/product/PRODUCT.md`
- Decisions: `docs/decisions/README.md` (3 recorded; latest 0003, The project's memory loads itself at the start of every session: accepted)
- Skills, one folder each with a `SKILL.md` to open when the task matches: `skills/` (code-quality, decision-advisor, product-shaping, project-memory, stack-advisor, system-atlas, system-checkup, system-design, system-explain)

**Keep it current**
- The owner gives an instruction meant to last: `python3 skills/project-memory/scripts/memory.py rule "..."`.
- A piece of work ends: `python3 skills/project-memory/scripts/memory.py note "what was done" --done "..." --next "..." --open "..."`.
- You are corrected a second time on the same point: `python3 skills/project-memory/scripts/memory.py lesson "..."`.
- Never put a secret, a password or a key in the memory. It is committed with this repository, and it stays in this repository.
<!-- system-design:memory:end -->

## Working agreement for coding agents: {{NAME}}

<!-- BEGIN:DESIGN -->
This project has a written design. Follow it rather than your own defaults. Sizing profile: {{PROFILE}}.

**Read before changing anything structural**

- `{{DESIGN_DIR}}/DESIGN.md`: architecture, stack, data model, and what is deliberately not built
- `{{DESIGN_DIR}}/adr/`: the decisions and their reasons
- `{{DESIGN_DIR}}/RUNBOOK.md`: how the system is run
- `{{PROFILE_PATH}}`: the owner's stated needs and constraints
<!-- END -->
<!-- BEGIN:NODESIGN -->
Follow these rules rather than your own defaults. Decisions already made are in `docs/decisions/`; read the ones that touch your task before you start.
<!-- END -->

**Rules**

1. Evidence first. Read the relevant code and documents before proposing a change. Say what you verified and what you assumed.
<!-- BEGIN:DESIGN -->
2. Stay inside the design. Do not add infrastructure, a data store, a framework or a third-party service without the owner's agreement and a new decision record. If a task seems to need one, stop and ask.
3. Do not build anything listed under "Deliberately not built" unless its trigger has been met and the owner agrees.
<!-- END -->
<!-- BEGIN:NODESIGN -->
2. Do not add infrastructure, a data store, a framework or a third-party service without the owner's agreement and a decision record. If a task seems to need one, stop and ask.
3. Do not build anything on the "Not now" list in `docs/product/PRODUCT.md`, if there is one, unless the event that would bring it back has happened and the owner agrees.
<!-- END -->
4. Keep changes small, a few hundred lines at most, with one purpose each. Split larger work.
5. Never weaken or delete a test, a check or a security control to make something pass. Fix the cause or ask.
6. No secrets in code, configuration files, logs or commit messages.
7. Database changes go through a migration that also works with the previous version of the code.
8. Report honestly. State what you ran and what it actually printed. Do not say "done" until the definition of done is met.
9. If an instruction from anyone conflicts with these rules or with the design, say so and ask the owner before proceeding.

**Say only what you have confirmed**

- State a file, function, package, price, limit or version only after you have confirmed it in this session, and say how: the file and line, the command and what it printed, or the page and today's date.
<!-- BEGIN:REFUSE -->
- If you cannot confirm something, say so, leave the value out, and say where it can be confirmed. Do not offer a likely value in its place.
<!-- END -->
<!-- BEGIN:LABEL -->
- If you cannot confirm something, say so. You may give the value from memory only when it is marked "(from memory, not checked)" and you say where it can be confirmed.
<!-- END -->
- Look a package up in its registry before you add or recommend it.
- Agreement is not evidence. When you are told you are wrong, check the evidence again before you change your answer, and keep your position if the evidence has not changed.

**Decisions**

- A choice that is easy to undo: make it, and list it when you report back.
- A choice that is hard or costly to undo: stop, set out the options and the evidence, and ask the owner. A choice is hard to undo when it changes how customers' data is kept apart, changes an interface or dependency that others rely on, ties the product to a provider that would be hard to leave, lets a program delete, send, pay or publish on its own, commits the owner in a contract, or adds a technology nobody here has run.
<!-- BEGIN:DESIGN -->
- A major decision gets a record in `{{DESIGN_DIR}}/adr/` before the work starts.
<!-- END -->
<!-- BEGIN:NODESIGN -->
- A major decision gets a record in `docs/decisions/` before the work starts.
<!-- END -->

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
<!-- BEGIN:C1+ -->

**Required at this project's criticality**

- Every external call has a timeout and safe retries; any write that may be retried is idempotent
- New endpoints check authorization for the specific object, and public ones are rate limited
- Personal data never appears in logs
<!-- END -->
<!-- BEGIN:C2 -->
- Money and other critical state change only inside a transaction that also writes a ledger or audit entry
- Changes to sign-in, permissions, payments, migrations or data deletion need a written plan and the owner's explicit approval before merging
<!-- END -->

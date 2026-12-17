# How the skills work

This page was made by the skills themselves: the map is drawn by the same engine they use for your systems. Open the interactive version at [atlas/index.html](atlas/index.html).

![System map](atlas/system-map-light.svg)

## In plain words

A skill is a folder of instructions that a coding agent loads when your request matches it. These six cover designing a system, drawing it, explaining it, checking its size, choosing its stack and reviewing its code. Each one combines three things:

- **Instructions** that tell the agent what to do in which order, including to learn your codebase before advising and to push back when a request breaks standard practice.
- **Small programs** that do the mechanical parts the same way every time: scanning the repository, estimating capacity, drawing the map, checking the result.
- **Reference guides** that hold the judgment: how much system a given size deserves, which low-cost stacks fit, how to design data, failure handling and security.

Nothing is installed besides Python, nothing runs in the background, and nothing leaves your machine. Everything produced is a plain file in your repository.

## Designing a new system

![Designing a new system](atlas/flow-new-design-light.svg)

1. You describe what you want to build, in your own words.
2. The agent recognises a design request and loads the main skill.
3. The skill first learns what already exists in the project.
4. The agent asks at most six everyday questions.
5. Your answers become numbers, and the numbers give a size class.
6. The skill reads the guides for this size: what to build now, what to leave out with a trigger, and which low-cost stack fits.
7. It writes the design, the decision records, the operating guide and the rules for coding agents.
8. It describes the system to the map engine.
9. The engine draws the map and proves the page works in a real browser.
10. The checker reads the result for gaps, overbuilding and underbuilding.

## The idea behind it: right-sizing

Every design is sized on four independent axes before any technology is chosen.

| Axis | Decided by | Drives |
|---|---|---|
| Load (S, M, L, XL) | Numbers from the capacity estimator | Infrastructure: copies, replicas, caches, partitioning |
| Criticality (C0, C1, C2) | What a failure or lost data would cost | Rigor: recovery, audit, security controls, testing |
| Team (T0, T1, T2) | Who builds and runs it | How many separately deployed parts |
| Budget (B0 to B3) | Monthly money to run it | What is rented, on which plans |

From the profile comes the **complexity budget**, the centre of every design:

- **Built now**: each part and what earns it at this size.
- **Deliberately not built**: each tempting part that was left out, what is used instead and the measurable sign that it is time to add it.
- **Never skipped**: the essentials for this criticality, such as backups with a tested restore and proven sign-in.

The first list prevents underbuilding, the second prevents overbuilding, and the third is not negotiable.

## Standing on principle

The skills do not simply agree. When a request conflicts with standard practice they name the conflict, give the concrete consequence, offer the standard alternative, ask for your decision and then follow it, recording it as an accepted deviation. Preferences are yours. Proportionality gets a push with numbers. Floor items such as "no backups" get a firm push. A few things are refused.

## The map engine

The engine takes one model file and writes one offline page plus small pictures for your documents.

| Stage | What happens |
|---|---|
| Validate | Every reference must resolve and every journey step must follow a real connection |
| Lay out | Parts are placed on a grid inside floating platforms; connections are routed along the streets between them |
| Draw | Each kind of part has its own isometric object; a cloud means another company runs it |
| Build | The page embeds the map, the model, your documents and a glossary of the terms they use |
| Check | The page must be self-contained and its names must agree with the design |
| Browser test | A real headless browser opens the page and exercises every view, part and journey |

It was written from scratch for these skills. Its approach of a typed model, quality gates and one self-contained page was informed by studying the open-source Archify project; no code from it is included.

## Where things are

| You want | Look in |
|---|---|
| The instructions for a skill | `skills/<name>/SKILL.md` |
| The guides | `skills/system-design/references/` |
| The programs | `skills/system-design/scripts/` |
| A complete worked example | `examples/acme-booking/` |
| How the skills were tested | `docs/training-report.md` |

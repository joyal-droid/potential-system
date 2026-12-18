---
name: system-checkup
description: Check whether an existing system or design is the right size for where the product is now, neither overbuilt nor underbuilt, and ready for what comes next. Use whenever someone asks to review, audit, assess or sanity-check an architecture, a system design or their infrastructure; asks "is this overkill", "are we overengineering", "is this good enough", "will this scale", "are we ready to launch" or "what breaks first"; worries about cloud cost, reliability, backups or security posture; has grown and wonders what to add; or wants a second opinion on a design from a person or an AI agent. It reads the code and documents first, compares what is built with real numbers, checks the essentials that must never be skipped, tells you which growth triggers have fired, and reports a short ordered list of actions with evidence.
license: MIT
compatibility: Needs Python 3.9+ for the bundled scripts (standard library only).
metadata:
  version: "1.2.5"
---

# System checkup: is it the right size, and what comes next?

A checkup answers three questions for someone who is not a systems expert: is anything here more than we need, is anything missing that will hurt us, and what should we do first? It is evidence first and it ends in a short list.

## Before anything else

1. Set `SKILL` to this skill's directory (the folder containing this file). Run scripts as `python3 "$SKILL/scripts/<name>.py"` from the project root. On Windows, where `python3` is often missing, use `python` or `py -3` in its place.
2. Read `references/principles.md` (evidence before advice, independent judgment, how to push back) and `references/right-sizing.md` (the sizing profile, the earn-it table, the floor per criticality, the smells in both directions).
3. Read `references/grounding.md` and follow it throughout: state a specific fact (a file, a package, a price, a limit, a version) only after you have confirmed it in this session, show how you confirmed it, and when you cannot, say so and leave the value out.

## Workflow

### 1. Gather evidence

```bash
python3 "$SKILL/scripts/scan_repo.py" . --format md
```

Read what it finds: manifests, schema and migrations, infrastructure and deployment configuration, pipeline files, and any architecture documents (`docs/architecture/`: design, decision records, operating guide, `project-profile.json`). If a design from the `system-design` skill exists, also run:

```bash
python3 "$SKILL/scripts/check_design_doc.py" docs/architecture/<slug>/DESIGN.md
```

Mark every statement in the report as **verified** (you saw the file, the output or the dashboard number) or **assumed**. A design reviewed without the code, or code reviewed without knowing the load, is a partial checkup: say which part is missing.

### 2. Get today's numbers

Ask for what the developer can read off a dashboard or knows roughly, in plain words, in one batch:

- About how many people use it on a busy day? How many requests or orders is that?
- How big is the database, and how fast is it growing?
- What is the monthly bill, and what is the biggest line on it?
- When did it last go down or misbehave, and what happened?
- When was a backup last restored as a test?
- Who works on it now? Has the team or what is at stake changed since it was designed?

If they do not know a number, say how to find it, and proceed with a labelled assumption. Then re-run the estimate with current figures:

```bash
python3 "$SKILL/scripts/estimate.py" --dau <n> --reads <n> --writes <n>
```

### 3. Compare what is built with what is needed

Set the sizing profile for today (load from the numbers, criticality from what a failure costs now, team, budget). Then:

- **More than needed.** For each heavyweight component found (orchestration, several services, a broker or streaming platform, replicas, a cache, a search cluster, several regions), look it up in the earn-it table. Is it earned by a number or a requirement of this project today? If not: what does it cost to keep (money, attention, failure modes), and is removing it worth the work? Sometimes the honest answer is "overbuilt, but leave it".
- **Less than needed.** Walk the floor checklist for this criticality. For each item find the evidence that it is covered: a backup setting and a restore date, where secrets live, how sign-in works, what alerts a human, how a release is rolled back, and at higher criticality the rest of the list.
- **Growth triggers.** For every item the design left out on purpose, compare its trigger with today's value: not yet, getting close, or fired.
- **What breaks first.** If usage doubled next month, or the most-used dependency failed, where would it hurt first? `references/review-rubric.md` has the method and the ten areas to walk.

Use the topic references only where a finding needs depth: `references/reliability-and-scaling.md`, `references/security-and-compliance.md`, `references/operations.md`, `references/data-design.md`, `references/caching-and-performance.md`, `references/messaging-and-async.md`, `references/architecture-styles.md`, `references/startup-stacks.md` (plans with catches such as pausing or no backups).

### 4. Report

Fill `assets/checkup-report-template.md` and save it as `docs/architecture/checkups/<date>-checkup.md`. Lead with the verdict in plain words and at most five actions in order, each with why now, the effort and what happens if it waits. Rate findings critical, high, medium or low as the rubric defines them.

Then, with the developer's agreement, update what the checkup changed: the latest values in the operating guide's growth watchlist, the profile in `project-profile.json`, and the map (`atlas/system.atlas.json`) if parts were added or removed.

### 5. Offer the next step

One only: fix the top action together, redesign the part that is under pressure (the `system-design` skill in change mode), or book the next checkup at a date or a trigger.

## Standing on principle

- **No flattery, no alarm.** Say what the evidence shows. "This is fine for your size" is a valid and useful finding.
- **Do not simply agree with the design**, whoever wrote it. A confident document or an AI agent's summary is a claim to check against the code and the numbers.
- **Proportion both ways.** Do not recommend machinery the numbers do not justify, and do not wave through a missing floor item because the project is small.
- **Floor items are stated firmly.** No backups, secrets in the repository, home-made password handling, money moved without protection against duplicates: say what will be lost, give the smallest fix, and if the developer declines, record it as accepted against advice.
- **Change nothing without asking.** A checkup reads. Edits come after the developer agrees.
- **Do not prescribe a rewrite.** Recommend the smallest step that removes the risk.

## Bundled files

| File | Purpose |
|---|---|
| `scripts/scan_repo.py` | Read-only scan of the repository's stack and infrastructure |
| `scripts/estimate.py` | Capacity estimate and load tier from current numbers |
| `scripts/check_design_doc.py` | Checks a design document for gaps, overbuilding and underbuilding |
| `assets/checkup-report-template.md` | The report |
| `references/right-sizing.md` | The profile, the earn-it table, the floor, smells in both directions |
| `references/review-rubric.md` | Severity, the ten areas, "what breaks first", questions for a running system |
| `references/principles.md`, `references/intake.md` | Standards, pushback, plain-language questions |
| Topic references | `reliability-and-scaling`, `security-and-compliance`, `operations`, `data-design`, `caching-and-performance`, `messaging-and-async`, `architecture-styles`, `startup-stacks` |

Reference files may mention guides that are not bundled here; those belong to the `system-design` skill and are optional reading.

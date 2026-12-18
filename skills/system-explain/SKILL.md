---
name: system-explain
description: Explain an existing system in plain language so its owner can understand, run and change it with confidence. Use whenever someone asks how their system, codebase, architecture or infrastructure works; inherited a project or had one built by a contractor or an AI agent and does not fully understand it; wants onboarding documentation, an architecture overview, a system guide or a walkthrough of what happens when a user does something; asks what a part of their stack is for, or what a technical term in their project means; or wants to know where their data lives, what they depend on and what could go wrong. It reads the code first, builds an interactive map where every part is explained, writes a short guide with the journeys, data, dependencies and risks, and marks clearly what was seen and what is inferred.
license: MIT
compatibility: Needs Python 3.9+ for the bundled scripts (standard library only). The map's browser check and screenshot use Chrome, Chromium or Edge when one is installed.
metadata:
  version: "1.2.9"
---

# System explain: understand the system you own

Many developers run systems they did not design: inherited, built in a hurry, or assembled by an AI agent faster than anyone could follow. This skill turns such a system into something its owner can picture, explain and safely change. The reader is intelligent and not a systems expert.

## Before anything else

1. Set `SKILL` to this skill's directory (the folder containing this file). Run scripts as `python3 "$SKILL/scripts/<name>.py"` from the project root. On Windows, where `python3` is often missing, use `python` or `py -3` in its place.
2. Read `references/principles.md`. The rule that matters most here: say what you saw and what you are inferring.
3. Read `references/grounding.md` and follow it throughout: state a specific fact (a file, a package, a price, a limit, a version) only after you have confirmed it in this session, show how you confirmed it, and when you cannot, say so and leave the value out.

## Which job is this?

| The developer wants | Do |
|---|---|
| The whole system explained | The full workflow below |
| One part, one journey or one decision explained | Steps 1 and 2 for that area, then answer in conversation with file references; offer the full guide |
| A technical term explained | Explain it in two sentences with an example from their own project; `assets/glossary.json` has plain definitions |
| A design document explained | Read it, restate it in plain words, and build the map from it |

## Workflow

### 1. Scan

```bash
python3 "$SKILL/scripts/scan_repo.py" . --format md
```

This lists languages, frameworks, data stores, infrastructure, pipeline files and existing documents, with the file that proves each.

### 2. Read what the scan points at

Enough to answer, with file references:

- **Entry points.** Where does a request, a job or a message come in? Routes, handlers, scheduled tasks, queue consumers.
- **Parts.** What runs as its own process or service? What is a library inside one?
- **Data.** The schema or migrations: what is stored, and which tables matter most.
- **Outside services.** What the configuration names (key names from `.env.example` only; never open `.env`): payments, email, storage, sign-in, monitoring.
- **Deployment.** Where it runs and how a change gets there.
- **One journey.** Trace the most important user action from the first handler to the data store and back.

Read existing documents too, and note where they disagree with the code. The code wins; the disagreement is a finding.

Keep a list of what you could not determine. Do not fill gaps with what such systems usually do.

### 3. Build the map

Read `references/diagrams.md`, write `docs/architecture/<slug>/atlas/system.atlas.json` from what the code shows, and build:

```bash
python3 "$SKILL/scripts/atlas.py" build docs/architecture/<slug>/atlas/system.atlas.json
```

- Every part gets a `plain` sentence (what it does for the product) and, where the code or the developer explains it, a `why`.
- Put the folder or service name in `tech` so the reader can find the part.
- Add the journey you traced, with what happens when a step fails if the code shows it. If the code shows no handling, say so in `fails`: that is useful to know.
- Mark inferred parts in their `plain` text ("appears to", "not confirmed").
- Look at `atlas/preview.png` and fix the layout until the picture reads clearly.

### 4. Write the guide

Fill `assets/system-guide-template.md` and save it as `docs/architecture/<slug>/SYSTEM-GUIDE.md`. Follow `references/doc-writing.md` for the prose: plain words first, the same name for the same thing everywhere, specifics over generalities. Then:

```bash
python3 "$SKILL/scripts/glossary.py" docs/architecture/<slug>/SYSTEM-GUIDE.md --write
```

Add the guide to the model's `docs` list and build the map once more so the page contains it.

If the project has no operating guide, offer to draft one from `assets/runbook-template.md`; fill only what the code and the developer can support and leave the rest as questions.

### 5. Confirm and hand over

- Walk the developer through the "how sure" line and the questions you could not answer. Update the guide with their answers.
- Give them three things to try on the map: select the part they understand least, play the journey, and open the Documents view.
- Tell them plainly about surprises and risks you found (a missing backup, secrets in the repository, an unused service still being paid for), each with its evidence. Do not bury these.
- Offer one next step: a checkup of whether the system is the right size (`system-checkup`), or a review of the code's health (`code-quality`).

## How to explain

- **Start from the product, not the technology.** "When a customer places an order…" before "the API".
- **Say what a thing does before naming it.** "A waiting line for slow work (a queue)".
- **Use their names.** The folder, the service, the table as they appear in the project.
- **One level at a time.** The whole, then a part, then a detail, and stop when the question is answered.
- **Be honest about quality without judgment.** Describe what is there and what it implies. The owner needs facts, not a verdict on whoever built it.
- **Never bluff.** "I could not tell from the code whether backups are configured; here is how to check" is a good sentence.

## Things to avoid

- Describing the architecture this kind of product usually has instead of the one in the repository.
- Explaining every file. The guide covers what an owner needs to run and change the system.
- Jargon in the plain-words sections.
- Changing code or configuration. This skill reads and documents.

## Bundled files

| File | Purpose |
|---|---|
| `scripts/scan_repo.py` | Read-only scan of the repository |
| `scripts/atlas.py`, `scripts/atlaslib/` | Build the interactive map |
| `scripts/glossary.py` | Build the plain-language glossary from the terms a document uses |
| `assets/system-guide-template.md` | The guide |
| `assets/runbook-template.md` | An operating guide to draft when none exists |
| `assets/atlas/`, `assets/glossary.json` | The page's stylesheet and script; plain definitions of technical terms |
| `references/diagrams.md` | The map's model format and authoring rules |
| `references/doc-writing.md`, `references/principles.md` | How to write for this reader; how to judge and stay honest |

Reference files may mention guides that are not bundled here; those belong to the `system-design` skill and are optional reading.

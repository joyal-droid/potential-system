---
name: system-atlas
description: Build an interactive, isometric map of a software system with its documentation in one offline page. Use whenever someone asks to draw, diagram, visualise, map or illustrate an architecture, a system, a codebase, an infrastructure, a data flow, a request path or how services connect; wants an architecture diagram, system diagram, infrastructure picture or flow illustration; wants documentation that is interactive or easy for newcomers to understand; or wants to see what happens to their system as usage grows. Works from a description, a design document or an existing repository. The page lets a reader select any part to read what it does in plain words, play each key journey step by step with what happens on failure, drag a slider to see growth pressure, and read the full documents with hover explanations of technical terms. Needs no other diagram tool.
license: MIT
compatibility: Needs Python 3.9+ (standard library only). The browser check and screenshot use Chrome, Chromium or Edge when one is installed.
metadata:
  version: "1.2.5"
---

# System atlas: a map people can read

Turn a description, a design document or a codebase into one offline page: an isometric map of the system that a newcomer can explore, with the documentation inside it. The reader is often someone who did not design the system and has no architecture background. Every choice below serves that reader.

## Before anything else

1. Set `SKILL` to this skill's directory (the folder containing this file) and run scripts as `python3 "$SKILL/scripts/<name>.py"` from the project root. On Windows, where `python3` is often missing, use `python` or `py -3` in its place.
2. Read `references/diagrams.md`. It holds the model format, the kinds of object, and the rules for layout, journeys and growth triggers.
3. Read `references/principles.md` when the request involves judging the system, not only drawing it.
4. Read `references/grounding.md` and follow it throughout: state a specific fact (a file, a package, a price, a limit, a version) only after you have confirmed it in this session, show how you confirmed it, and when you cannot, say so and leave the value out.

## What the map is made from

| Starting point | Do |
|---|---|
| A design document made by the `system-design` skill | `atlas.py init --design-dir <folder>` drafts the model from it. Finish the model, then build |
| An existing repository | Learn it first (below), write the model from what the code shows, then build |
| A description in conversation | Ask at most three questions (who uses it, what the main parts are, what the one journey that matters is), write the model, then build |

## Workflow

### 1. Learn what is real

For a repository:

```bash
python3 "$SKILL/scripts/scan_repo.py" . --format md
```

Then read what the scan points at: entry points and routes, the schema or migrations, infrastructure and deployment files, queue and job definitions, the third-party services named in configuration (key names from `.env.example` only; never open `.env`). Draw what the code shows, not what a typical system of this kind would have. Mark anything you inferred rather than saw, and ask the developer to confirm it.

### 2. Write the model

Create `docs/architecture/<slug>/atlas/system.atlas.json` (or the folder the developer names). `references/diagrams.md` has the format and a full example. The essentials:

- **Zones**: three to five platforms named in everyday words, ordered in the direction requests travel.
- **Components**: 8 to 14, each with a `kind` (run `atlas.py kinds`), a short `label`, a `plain` sentence saying what it does for the product, and a `why` saying what earns it a place.
- **Connections**: only those a reader learns from, each labelled with what flows. Mark send-and-carry-on work as `"kind": "async"`.
- **Journeys** (`flows`): the main path and the path that is expensive when it fails, six to ten steps each, with `fails` notes.
- **Data and states**: the records that matter and any record with four or more states.
- **Left out on purpose** (`deferred`): what is not built yet and the measurable sign that it is time, with a `when` where that sign is a size.
- **Facts**: three or four numbers a newcomer should know.

### 3. Build, look, fix

```bash
python3 "$SKILL/scripts/atlas.py" build docs/architecture/<slug>/atlas/system.atlas.json
```

Fix every error. Then open `atlas/preview.png` and look at it as a newcomer would: can you tell who uses the system, what the main parts are and which way things flow? If roads tangle, swap rows or pin positions with `at` and build again. Two or three rounds are normal.

### 4. Hand it over

- Say where the page is (`atlas/index.html`), that it opens offline, and offer to send it.
- Say what is verified (seen in code or stated by the developer) and what is inferred.
- Say whether the map passed its automated checks, and whether you also looked at it.
- Offer the live preview (`atlas.py serve`) if they want to watch it change, and `--live` health dots only for addresses they give you.
- If there is no design document, offer one (the `system-design` skill) or a plain-language guide (the `system-explain` skill).

## What makes a map readable

- One idea per part. If a label needs "and", it may be two parts or one part named too technically.
- Name parts as the team says them out loud. Product names go in `tech`.
- A cloud means someone else runs it. Use that honestly; it tells the reader what they depend on.
- Plain words first. The glossary explains terms on hover, so the text can stay simple.
- Show what is missing on purpose. A reader who sees no cache will otherwise assume it was forgotten.
- Do not draw what does not exist. A planned part is marked `"status": "planned"` and drawn faint.

## Things to avoid

- Drawing a generic architecture for the kind of product instead of this system.
- More than about 14 parts on one map.
- Unlabelled connections, or labels such as "uses" and "calls".
- Jargon in `plain` sentences.
- Reporting success when the build exited with an error, or claiming to have looked at a map you did not open.
- Putting credentials or private addresses into the model. It is a document people will share.

## Bundled files

| File | Purpose |
|---|---|
| `scripts/atlas.py` | `init`, `validate`, `build`, `serve`, `kinds` |
| `scripts/atlaslib/` | The engine: model checks, isometric drawing, routing, the page, the preview server |
| `scripts/scan_repo.py` | Read-only scan of a repository's stack |
| `assets/atlas/` | The page's stylesheet and script |
| `assets/glossary.json` | Plain-language definitions used for hover explanations |
| `references/diagrams.md` | The model format and every authoring rule |
| `references/principles.md` | Evidence before advice, independent judgment, how to push back |

Reference files may mention guides that are not bundled here; those belong to the `system-design` skill and are optional reading.

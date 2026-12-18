---
name: project-memory
description: Give a project a permanent memory that every coding agent loads at the start of every session, so nothing has to be explained twice. Use whenever someone wants the agent to remember across conversations, asks for a project brain, persistent context or long-term memory, says the agent keeps forgetting or keeps asking the same things, wants to continue where they left off, gives an instruction that should hold from now on (always, never, from now on, remember that), finishes a piece of work the next session should know about, connects these skills to a project, or sets up AGENTS.md or CLAUDE.md. It keeps standing instructions, lessons and a dated log in the project's own repository, writes a short generated summary of them into AGENTS.md where Claude Code, Cursor, Codex and other agents load it, makes Claude Code import that file, and sets a session-start command that speaks only when the summary is out of date. It never stores secrets, and the memory never leaves the project's repository.
license: MIT
compatibility: Needs Python 3.9+ for the bundled scripts (standard library only). The session-start command is set up for Claude Code; other agents receive the memory through AGENTS.md.
metadata:
  version: "1.2.5"
---

# Project memory: what every session starts with

A coding agent begins each session knowing nothing about the last one. What the owner asked for, what was decided and where the work stopped has to be told again, unless it is written where the agent is certain to load it. This skill writes it there, keeps it short, and keeps it current.

Every rule it applies comes from a published source. `references/sources.md` lists them, and the rules in `references/project-memory.md` carry their source IDs.

## Before anything else

1. Set `SKILL` to this skill's directory (the folder containing this file). Run scripts as `python3 "$SKILL/scripts/<name>.py"` from the project root. On Windows, where `python3` is often missing, use `python` or `py -3` in its place.
2. Read `references/project-memory.md` (where memory must live to be loaded, what belongs in it, how to keep it small) and `references/grounding.md` (an entry in the memory is a claim like any other).

## Three rules for the memory

- **No secrets.** The memory is committed with the repository. A password, a key or a token never goes in it.
- **It stays in the project.** The memory belongs to the project's own repository. Do not copy it into another repository, a public place or an outside service. If the project is confidential, confirm with the owner that its repository is private before you write anything sensitive.
- **Only what is true.** Record what the owner said, what was decided and what was done. Do not record a guess as a fact.

## Workflow

### 1. Connect a project (once)

```bash
python3 "$SKILL/scripts/memory.py" init --name "Project name"
```

This creates `docs/memory/MEMORY.md` and `docs/memory/LOG.md`, writes the working agreement and a memory summary into `AGENTS.md` (changing only its own marked blocks), makes `CLAUDE.md` import `AGENTS.md` so Claude Code loads it, and sets a session-start command in `.claude/settings.json`. Tell the owner which files were touched, and that they should be committed so every agent and every machine gets them.

The session-start command needs this skill inside the project, for example in `.claude/skills/`. If the skill is installed elsewhere, `init` says so and skips that step; the summary in `AGENTS.md` still loads everywhere.

### 2. At the start of a session

The summary is already in front of you, inside `AGENTS.md`. Read it before anything else: the standing instructions apply to this session, and "where the work stands" is where to pick up. Open the file behind an item before you act on it. If a message says the summary was out of date and shows a newer one, use the newer one.

### 3. During the work, write it down when it happens

| What happened | What to run |
|---|---|
| The owner gave an instruction meant to last ("always", "never", "from now on") | `memory.py rule "the instruction, in their terms" --why "the reason, if they gave one"` |
| You were corrected a second time on the same point | `memory.py lesson "what to do instead"` |
| A choice that is hard or costly to undo was made | A decision record: the decision-advisor skill, or `references/major-decisions.md` |
| Something useful lives outside the repository | Add a line under "Where things are" in `docs/memory/MEMORY.md`, then `memory.py sync` |

Record an instruction about confidentiality or safety first, before continuing the work it concerns.

### 4. When the work stops

```bash
python3 "$SKILL/scripts/memory.py" note "What was done, in a few words" --done "..." --next "..." --open "..."
python3 "$SKILL/scripts/memory.py" check
```

`note` logs the entry and refreshes the summary, so the next session starts from here. `check` fails when the summary is out of date or over its line budget, when a `CLAUDE.md` does not import the shared file, or when an entry looks like a secret.

### 5. Keep it small

When `check` reports that the summary is over its budget, or that `AGENTS.md` has passed 200 lines, curate `docs/memory/MEMORY.md`: merge entries that say the same thing, drop what is no longer true, and move anything that has become a procedure into a skill. Ask the owner before removing one of their standing instructions.

Do not put into the memory what an agent can read from the code, such as the folder layout or the list of dependencies.

## What this skill does not do

- Enforce. An instruction file is advice that agents usually follow. For a rule that must hold every time, add a check outside the conversation, and look up how the owner's tool does that before describing it.
- Capture the conversation automatically. The agent writes the note; nothing is recorded behind its back.
- Search old sessions. The log is a plain file to read.

## Files

**References**: `references/project-memory.md`, `references/grounding.md`, `references/major-decisions.md`, `references/sources.md`, `references/principles.md`.
**Scripts**: `scripts/memory.py` (init, rule, lesson, note, sync, status, hook, check), `scripts/agent_guardrails.py`.
**Templates**: `assets/memory-template.md`, `assets/agent-guardrails-template.md`.

# Project memory: what we are building first

- Status: draft
- Date: 2026-12-18

## The customer

A solo developer or a small team that builds with coding agents and has connected these skills to a project [E1]. The first real customer is this repository's owner, who works with Claude Code, Claude cloud sessions, Cursor and Codex-style agents [E2].

## The problem

Every session of a coding agent starts with an empty context [E3]. What was decided, what the owner asked for and where the work stopped must be explained again, or is lost. The owner asked that the skills, once connected, act as a permanent memory for the agent in every conversation and in all development [E1].

## What they do today

The skills already write decisions, a design and a product brief into the repository, and a block of rules into `AGENTS.md`. That block points at the documents and carries no summary of what they currently say [E4]. An instruction given in conversation is written down nowhere, so it does not survive the session [E3].

## The first version

### The one journey

1. The developer connects the skills to a project with one command.
2. The command writes the project's memory files, and a short summary of them into the file every agent loads.
3. A new session of any agent starts and already has the summary: the standing instructions, where the work stands, the latest decisions.
4. During the work, the agent records a standing instruction, a decision or a note at the moment it arises.
5. At the end of the work the agent refreshes the summary, so the next session starts from there.

### Must have

- One command to connect.
- A generated summary inside `AGENTS.md`, held to a line budget [E5].
- Memory files in the project's own repository: standing instructions, the current state, lessons, and a dated log.
- An import line in an existing `CLAUDE.md`, because Claude Code otherwise reads only that file [E6].
- A session-start command for Claude Code that prints a fresh summary only when the stored one is out of date [E7].
- A check that fails when the summary is out of date or over its budget.

### By hand for now

- The agent decides what is worth noting. Nothing is captured from the conversation automatically.
- The owner prunes old entries when the check says the memory is over its budget.
- Cursor and Codex receive the summary through `AGENTS.md` only [E9]. No session-start command is set up for them.

## Not now

| Item | Why not now | What would bring it back |
|---|---|---|
| The skills installing themselves from a marketplace named in project settings | The settings format was not confirmed from the documentation [U1] | The format confirmed, and a project that wants updates without running the connect command again |
| Search across old sessions, or a database of memories | Files read on demand are the simplest thing that works [E8] | A log too long for an agent to scan usefully |
| A check that blocks finishing when the memory was not updated | The owner chose loading without enforcement [E2] | Sessions repeatedly starting from an out-of-date summary |
| Session-start commands for Cursor and Codex | Their formats were not read [U2] | A request from someone who uses those tools daily |
| Capturing memory from the conversation automatically | It would put unreviewed text into a file that is always loaded | Evidence that agents skip the note-taking step |

## Time we are willing to spend

One working session (our budget). If it runs out, ship the summary in `AGENTS.md` and the memory files, and leave the session-start command for later.

## What success looks like

A new session in a connected project can state the standing instructions and where the work stopped without being told (our target). The memory check passes in this repository on every push (our target).

## Decisions this forces

| Decision | Why it is hard to undo | Decide by | Record |
|---|---|---|---|
| Whether the memory loads itself or is left to instructions | It sets what runs on a developer's machine at the start of every session | Before the connect command is written | 0003 |
| The names and layout of the memory files | Easy to change today, and costly once other projects rely on them | Before another project connects | A quick call in the index |

## What we know

| # | Fact | Basis | Where | Checked |
|---|---|---|---|---|
| E1 | The owner asked that the connected skills act as a permanent memory for every conversation and all development | Said | the owner's instruction on 18 December 2026 | |
| E2 | The owner works with Claude Code, Claude cloud sessions, Cursor and Codex-style agents, and chose loading without enforcement | Said | the owner's answers to three questions on 18 December 2026 | |
| E3 | Each Claude Code session begins with a fresh context window; instruction files carry knowledge across sessions, and an instruction given only in conversation is lost when the conversation is compacted | Checked | https://code.claude.com/docs/en/memory.md | 2026-12-18 |
| E4 | The rules block points at documents and holds no summary of them | Seen | `skills/system-design/assets/agent-guardrails-template.md` "Read before changing anything structural" | |
| E5 | The documentation advises keeping an instruction file under 200 lines, because a longer file is followed less reliably | Checked | https://code.claude.com/docs/en/memory.md | 2026-12-18 |
| E6 | When a project has a CLAUDE.md, Claude Code reads that file and not AGENTS.md, unless the first imports the second | Checked | https://code.claude.com/docs/en/memory.md | 2026-12-18 |
| E7 | What a session-start command prints is added to the agent's context | Checked | https://code.claude.com/docs/en/hooks.md | 2026-12-18 |
| E8 | Guidance on agent memory: keep references and fetch detail when it is needed, have the agent write notes to files and read them back, and do the simplest thing that works | Checked | https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents | 2026-12-18 |
| E9 | Cursor and Codex load an AGENTS.md file from the project root | Checked | https://cursor.com/help/customization/rules and https://developers.openai.com/codex/guides/agents-md | 2026-12-18 |

## What we are assuming

| # | Assumption | Kind | If it is wrong | Cheapest way to check | Pass mark |
|---|---|---|---|---|---|
| A1 | An agent acts on a summary placed in the file it always loads | feasibility | The memory is loaded and ignored | Start a fresh session in this repository and ask what the standing instructions are | It lists them without opening a file |
| A2 | Agents write notes when the rules ask them to | usability | The memory goes out of date | Read the log after three working sessions | An entry for each session |
| A3 | A summary within the line budget carries enough to resume work | desirability | The owner still has to explain again | The owner starts a session with a one-line request and no background | Work resumes with no question about past decisions |
| A4 | Memory committed to a repository is acceptable for a project with confidential work | viability | Owners will not connect such projects | Ask the owner before connecting a confidential project | The owner agrees, or names what must stay out |

## What could not be confirmed

| # | Missing | Where to confirm | What depends on it |
|---|---|---|---|
| U1 | The settings that make Claude Code install a plugin for everyone who opens a project | The plugin marketplace pages of the Claude Code documentation | Whether the skills can update themselves |
| U2 | How Cursor and Codex run a command at the start of a session | Each tool's own documentation on hooks | A fresh summary in those tools when the stored one is out of date |
| U3 | Whether a skill folder that is a link to another folder is loaded | The skills page of the Claude Code documentation, or a test | Loading this repository's own skills natively when it is the connected repository |

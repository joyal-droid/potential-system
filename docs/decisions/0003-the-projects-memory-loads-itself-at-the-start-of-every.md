# 0003. The project's memory loads itself at the start of every session

- Status: accepted
- Date: 2026-12-18
- Decided by: the project owner

## Context

A coding agent starts every session with an empty context [E1]. The owner asked that the skills, once connected to a project, act as a permanent memory in every conversation and in all development. The question is how that memory reaches the agent: by an instruction to go and read it, by being loaded without anyone asking, or by being enforced. The owner works with four kinds of agent [E6], and one arrangement has to serve them all.

This record does not decide the names of the memory files. That is a quick call in the index, because it is cheap to change until other projects rely on it.

## What matters

That a new session knows the standing instructions and where the work stopped without being told, first. That nothing surprising runs on a developer's machine, second. That the file every agent loads stays short, third.

## Options

### Option A: instructions only

The always-loaded file tells the agent which documents to read. Nothing runs. The documentation warns that an instruction file is advice, and that a file mentioned only in words is seen only if the agent decides to open it [E2].

### Option B: the memory loads itself

A short, generated summary of the memory sits inside the file every agent loads, so it arrives without a decision by the agent [E3] [E5]. Claude Code also runs a command at the start of a session, which speaks only when the stored summary is out of date [E4].

### Option C: load and enforce

As Option B, with a check that stops work from finishing while the memory is out of date. Stronger, and it runs more on the developer's machine and can block legitimate work.

### Do nothing, or decide later

The skills keep writing documents that a new session does not know about, which is the problem the owner raised.

## Recommendation

Option B. It reaches all four kinds of agent through one file, it keeps working where start-of-session commands do not run, and the only thing it runs is a command that reads files and prints text. This is a judgment [E7].

## Decision

We will put a generated summary of the project's memory inside `AGENTS.md`, import that file from `CLAUDE.md` where one exists, and set a session-start command for Claude Code that prints a fresh summary only when the stored one is out of date. We will not block work when the memory is out of date.

## Consequences

Every agent that loads `AGENTS.md` starts with the standing instructions and the current state. The summary has to be kept within a line budget, so the memory has to be curated. The summary can go out of date between refreshes; in Claude Code the session-start command covers that, and in other tools only the check does. Connecting a project now writes to three files the project may already have: `AGENTS.md`, `CLAUDE.md` and the Claude Code settings file.

## What could go wrong

The summary grows until agents follow it less reliably. Prevention: a line budget enforced by the check. The session-start command fails or is slow and spoils the start of a session. Prevention: it only reads files, prints nothing when the summary is current, and always reports success. Something confidential or secret is written into a memory that is committed. Prevention: the rules forbid secrets in memory, the check looks for them, and the memory lives in the project's own repository and nowhere else. The connect command damages a file the project already had. Prevention: it changes only its own marked block, adds one import line, and merges into the settings file without removing anything.

## What would change this

Sessions that repeatedly start from an out-of-date summary would argue for Option C. Evidence that agents ignore the summary would argue for a different way of delivering it.

## What we know

| # | Fact | Basis | Where | Checked |
|---|---|---|---|---|
| E1 | Each Claude Code session begins with a fresh context window | Checked | https://code.claude.com/docs/en/memory.md | 2026-12-18 |
| E2 | Claude Code treats instruction files as context and not as enforced configuration, and a file mentioned only in words is seen only if the agent decides to open it | Checked | https://code.claude.com/docs/en/memory.md | 2026-12-18 |
| E3 | Claude Code reads AGENTS.md when a project has no CLAUDE.md, and otherwise through an import; the root instruction file is read again after a conversation is compacted | Checked | https://code.claude.com/docs/en/memory.md | 2026-12-18 |
| E4 | What a session-start command prints is added to the agent's context, and such a command can be set in a project settings file that is committed | Checked | https://code.claude.com/docs/en/hooks.md | 2026-12-18 |
| E5 | Cursor and Codex load an AGENTS.md file from the project root | Checked | https://cursor.com/help/customization/rules and https://developers.openai.com/codex/guides/agents-md | 2026-12-18 |
| E6 | The owner works with Claude Code, Claude cloud sessions, Cursor and Codex-style agents, and chose the memory loading itself, without enforcement | Said | the owner's answers to three questions on 18 December 2026 | |
| E7 | One summary in the shared file is the simplest arrangement that reaches every agent the owner uses | Judgment | Weighing E2 to E6; not a finding | |

## What we are assuming

| # | Assumption | If it is wrong | Cheapest way to check |
|---|---|---|---|
| A1 | An agent acts on a summary placed in the file it always loads | The memory is loaded and ignored | Start a fresh session in this repository and ask what the standing instructions are |

## What could not be confirmed

| # | Missing | Where to confirm | What depends on it |
|---|---|---|---|
| U1 | How Cursor and Codex run a command at the start of a session | Each tool's own documentation on hooks | A fresh summary in those tools when the stored one is out of date |
| U2 | Whether start-of-session commands run in every kind of Claude session | The Claude Code documentation for each surface | Where the stored summary is the only delivery |

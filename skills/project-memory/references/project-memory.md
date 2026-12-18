# A memory that every session starts with

Why a project needs a written memory for its coding agents, where it has to
live to be loaded, what belongs in it and how to keep it small. Each rule
carries the ID of its source; the sources are in `sources.md`. Facts follow
`grounding.md`. [mechanics]

## Contents

1. Why an agent forgets
2. Where memory has to live to be loaded
3. One file every agent loads
4. What goes in, and what stays out
5. Keep it short
6. Notes that outlive the conversation
7. Loading itself, and its limits
8. Keep it honest and private
9. What the program does

## 1. Why an agent forgets

Every session of a coding agent starts with an empty context. Nothing from
the last conversation is there unless a file puts it there. [M1]

Within one long session, the conversation is summarised to make room. An
instruction that was given only in conversation can be lost at that point,
while the project's instruction file is read again from disk. [M1]

So anything that should hold tomorrow has to be written into the project
today, in a place the agent is certain to load. [M1, M3]

## 2. Where memory has to live to be loaded

A memory kept on one person's machine does not travel. A session that runs
from a fresh copy of the repository has what is committed there and nothing
else. [M5]

Keep the project's memory in the project's own repository, so that every
agent, every machine and every teammate starts from the same place. [M5]

A tool's private notes are useful to that tool on that machine. They are not
a substitute for memory in the repository, because other tools and other
machines never see them. [M1, M5]

## 3. One file every agent loads

`AGENTS.md` in the project root is the shared instruction file. Codex reads
it before doing any work, and Cursor picks it up automatically. [M7, M6, C2]

Claude Code reads `AGENTS.md` when the project has no `CLAUDE.md`. When a
`CLAUDE.md` exists, Claude Code reads that file only, so it must contain the
line `@AGENTS.md` to bring the shared file in. [M1]

A sentence that tells the agent to go and read another file is weak: the
agent sees that file only if it decides to open it. Put what must be known in
the loaded file itself, and use references for the rest. [M1, M3]

## 4. What goes in, and what stays out

| Put in the memory | Why | Source |
|---|---|---|
| A standing instruction from the owner | It was given in conversation and would otherwise be lost | [M1] |
| A correction given a second time | Repeating a mistake is the signal that something belongs in the file | [M1] |
| Decisions, deadlines and work in progress that the code does not show | An agent cannot derive them from the repository | [M1] |
| Where to find things outside the repository | The agent has no other way to know | [M1] |
| What a new teammate would need to be told | The same context makes an agent productive | [M1] |

| Leave out | Why | Source |
|---|---|---|
| What an agent can read from the code: folder layouts, dependency lists, an outline of the architecture | It costs attention and adds nothing | [M1] |
| A procedure with several steps | It belongs in a skill, which is loaded only when it is used | [M1, M4] |
| Anything that applies to one part of the code only | It belongs in an instruction file inside that folder | [M1] |
| Two instructions that contradict each other | The agent may follow either | [M1] |

Write each entry so that it can be checked. "Run the tests before
committing" can be verified; "be careful with tests" cannot. [M1]

## 5. Keep it short

What a model can attend to is limited, and it recalls less as its context
grows. The aim is the smallest set of information that makes the right
behaviour likely. [M3]

Keep the instruction file under 200 lines. A longer file takes more of the
context and is followed less reliably. [M1]

Splitting a long file into imported files tidies it and saves nothing: the
imported files are loaded with the file that imports them. [M1]

Codex stops reading instruction files once their combined size passes a
limit, 32 KiB unless it is changed, so a bloated file can push later
instructions out. [M7]

The way to stay small is an index. Load a short summary, one line for each
item, and keep the detail in files that are opened when needed. [M1, M3]

Review the memory regularly. Merge entries that say the same thing and drop
the ones that are no longer true. [M1]

## 6. Notes that outlive the conversation

Have the agent write notes to a file outside its context and read them back
later. A running list of what was done, what comes next and what is still
open is enough to resume long work. [M3]

Date every entry. The date tells the next reader, human or agent, how
current the entry is. [M1]

Write the note at the moment the thing happens: the instruction when the
owner gives it, the decision when it is made, the state of the work when the
work stops. A note left for later is usually not written. [M3, mechanics]

Decisions that are hard to undo get a record of their own, as
`major-decisions.md` describes. The memory points at the records and does
not repeat them. [D8, M3]

## 7. Loading itself, and its limits

The summary sits inside the file that agents load, so it arrives in every
session without anyone asking for it. [M1, M6, M7]

Where a tool can run a command at the start of a session, that command can
add text to the agent's context. Use it to supply a fresh summary when the
stored one is out of date, and to stay silent otherwise, because printing
what is already loaded puts it in the context twice. [M2, M1]

Text added this way is limited in length, 10,000 characters in Claude Code,
which is one more reason to keep the summary short. [M2]

An instruction file is context that the agent usually follows. It does not
enforce anything. A rule that must hold every time needs a check outside the
conversation, such as a command that can block an action. [M1, M2, C1]

Loading at the start of a session is the default here. Blocking work when
the memory is out of date is left out unless the owner asks for it.
[setting]

## 8. Keep it honest and private

The memory is committed with the repository. Never write a secret, a
password or a key into it. [mechanics]

The memory belongs to the project. It stays in the project's own
repository and is not copied into another repository or an outside
service. [setting]

An entry in the memory is a claim like any other. Say where it came from
when that is not obvious, and do not record as fact what was only guessed.
[G7]

A person can read, edit and delete every entry, because the memory is plain
text in the repository. Nothing is stored where the owner cannot see it.
[M1, mechanics]

## 9. What the program does

`scripts/memory.py` keeps two files, `docs/memory/MEMORY.md` for standing
instructions, lessons and where things are, and `docs/memory/LOG.md` for a
dated log with the newest entry first. [mechanics]

It writes a summary of them into a marked block in `AGENTS.md`, together
with pointers to the product brief, the decisions, the design and the skills
when the project has them. Nothing outside the marked block is changed.
[mechanics]

`init` creates the files, adds the import line to `CLAUDE.md`, and sets a
session-start command for Claude Code in the project's settings file.
`rule`, `lesson` and `note` add an entry and refresh the summary. `check`
fails when the summary is out of date, when it is over its line budget,
when a `CLAUDE.md` does not import the shared file, or when an entry looks
like a secret. [mechanics]

The session-start command calls `python3`. On a machine where that name is
missing, change the command in the settings file to the name that works
there. [mechanics]

The summary may be 60 lines by default. Standing instructions are never cut
from it; when they do not fit, the check fails and the memory has to be
curated. [setting]

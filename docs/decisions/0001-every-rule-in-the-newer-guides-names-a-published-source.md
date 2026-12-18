# 0001. Every rule in the newer guides names a published source

- Status: accepted
- Date: 2026-12-18
- Decided by: the project owner

## Context

The guides on confirmed facts, decisions, provider checks and what to build first give advice that people will act on. The owner asked that nothing in them rest on the author's own opinion. The older guides list their sources once, at the end, so a reader cannot tell which rule rests on what.

## What matters

That a reader can check any rule, first. Ease of writing, second.

## Options

### Option A: a source on every rule, enforced by a check

Each paragraph, list item and table row carries the ID of a source in the ledger, and the build fails when one has none [E1]. The ledger records how much of each source was read [E2].

### Option B: a list of sources at the end of each guide

Quicker to write. It is how the older guides work, and it leaves each rule untraceable.

### Do nothing, or decide later

The new guides would ship with rules nobody can trace, which is what the owner asked to avoid [E3].

## Decision

We will give every paragraph, list item and table row in the four newer guides a source ID, or one of three declared tags for things that are not claims (mechanics, setting, example), and fail the checks when one is missing.

## Consequences

Writing a guide is slower. A rule that nobody can source is left out and listed as left out. The older guides are not yet held to this, and say so.

## What could go wrong

Tags are added without reading the source. The ledger therefore records how much of each source was read, and a reviewer opens the source. A page changes after it was read. The ledger gives the reading dates, and tells readers to re-open a page before leaning on it.

## What would change this

The tags making the guides hard to read for the people who use them, or the older guides being brought to the same standard.

## What we know

| # | Fact | Basis | Where | Checked |
|---|---|---|---|---|
| E1 | The check reports a rule that has no tag | Seen | `tools/check_sources.py` "names no source" | |
| E2 | The ledger records how much of each source was read | Seen | `skills/system-design/references/sources.md` "Read: Full" | |
| E3 | The owner asked that rules come only from sources | Said | the project owner's instruction when this work began | |

## What we are assuming

| # | Assumption | If it is wrong | Cheapest way to check |
|---|---|---|---|
| A1 | People using the skills prefer a traceable rule to a smoother read | The tags are noise | Ask the first users after a month of use |

## What could not be confirmed

| # | Missing | Where to confirm | What depends on it |
|---|---|---|---|
| U1 | Whether every source page still says what was recorded | Open each address in the ledger | How far the rules can be trusted as time passes |

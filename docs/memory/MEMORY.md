# Project memory

What every session of every coding agent should know about this project. A short summary of this file is kept inside `AGENTS.md`, where agents load it at the start of each session. Edit this file, then run the memory sync; do not edit the summary.

Never write a secret, a password or a key here. This file is committed with the repository.

## Standing instructions

<!-- GUIDE: what the owner has asked for that should hold in every session. One line each, starting with the date. Add with: memory.py rule "..." -->

- 2026-12-18: Build only from sources that were read. Every rule in the sourced guides names its source, and tools/check_sources.py must pass. Why: the owner asked that nothing rest on the author's opinion
- 2026-12-18: Nothing about the owner's other projects or private work goes into this repository, in files or in commit messages. Why: this repository is public
- 2026-12-18: Develop this repository with its own skills: the product brief for scope, a decision record for a choice that is hard to undo, confirmed facts only, and a review before release
- 2026-12-18: Ask the owner a few questions about what they expect before building a new feature
- 2026-12-18: Push to main, and only after every check passes locally. Never rewrite published history without the owner's explicit agreement

## Lessons

<!-- GUIDE: mistakes not to repeat, and corrections the owner has given more than once. One line each. Add with: memory.py lesson "..." -->

- 2026-12-18: Ask the owner before publishing anything that traces back to their private work, however general it looks.
- 2026-12-18: Compare folders by their real location before deciding one is inside another. The macOS checks caught this; Linux and Windows did not

## Where things are

<!-- GUIDE: places an agent would not find by itself: a dashboard, an issue tracker, a document outside the repository. One line each. The summary already lists the product brief, the decisions and the design when they exist. -->

# Changelog

## 1.2.9 (2026-12-19)

Found by the Windows checks on GitHub.

- **A skills folder that is a link to a shared folder not made yet** is now followed on Windows too. The link is resolved by hand, because on Windows `realpath` of a link to a missing folder can return the link itself.
- A link that Windows made as a file link, and so does not open as a folder, gets a plain message instead of an error.

## 1.2.8 (2026-12-19)

- **Program code that handles secrets is code.** The name rule for secret files no longer catches source files such as `secret.go` or `credential.rs`; a settings script named `secrets.py` stays closed. Two reads that had gone around the secrets rule (looking for a Go web server, reading an Xcode project) now go through it.
- **The README says how the skills were field-tested** on about 720 public projects, and what that found.
- 139 tests.

## 1.2.7 (2026-12-19)

- **A third signal for what a project is.** The scan checks whether the top of the project declares a package that others install: a gemspec, a composer.json of type library with no entry page, a package.json that is not private and exports something, or a library crate. Beside an application kind it makes the report say "uncertain"; with no kind it names the project a building block. On 320 public projects with expectations written beforehand, 283 kinds are right, and 24 of the 37 wrong ones carry a warning.
- **A hyphenated adjective is not the project's noun:** "a database-based queue" does not make it a database.
- **iOS apps whose Xcode project is generated from `project.yml`** (XcodeGen) are recognised, as are **Haskell web servers** on Warp, Servant, Scotty, Yesod or Snap.
- **A WordPress theme is noted** as something that runs inside a WordPress site.
- 138 tests.

## 1.2.6 (2026-12-19)

Confidential data is read less, and the scan's "how sure" line is more honest.

- **Files git ignores are never read** by any program. They are local to one machine, are not part of the shared project, and often hold keys. The evidence checker refuses to quote one.
- **More secret-looking names are never opened:** `wp-config.php`, `local_settings.py`, `database.yml`, `master.key`, `keystore.properties`, any file whose name says secret or credential, and settings files for production, staging or a live environment.
- **An older Godot project's export settings are not opened.** In Godot 3.x and 4.0 that file may hold passwords; it is read only when the project says Godot 4.1 or later.
- **"How sure" is more honest.** The files and the project's own description count as agreeing only when the project calls itself a product (an app, a website, a store); a word that fits a tool as well, such as engine or tool, gives "uncertain". The description is read from the noun of the sentence that says what the project is. On 325 public projects with expectations written beforehand, 281 kinds are right and 2 of the 44 wrong ones are stated with confidence.
- **Dart packages with no app of their own** are not mobile apps. **libGDX games** are recognised.
- **Connect follows a skills link to a shared folder the project has not made yet**, inside the project only.
- The desktop and game guide gains a rule from the full Godot documentation; three of its sources are now read in full.
- 136 tests; 59 sources, 6 sourced guides, 292 rules.

## 1.2.5 (2026-12-19)

What the stack scan cannot know for certain, it now breaks into parts and checks against a second signal, and it says how sure it is.

- **Kinds by part.** Each kind is reported with the folder it lives in and its share of the code. A small side part, such as a sample app inside a library, is listed as "also contains".
- **A second opinion.** The scan reads the sentence where the project says what it is, in its README or its manifest. When that and the files disagree, the report says so and tells the agent to ask the owner. A project that calls itself a library or a tool and has no application in it is reported as a building block.
- **How sure.** Every report carries a line saying whether the kind rests on the files and the description together, on one signal only, on a thin part, or on nothing. On 285 public projects with expectations written beforehand, 256 kinds were right; of the 29 wrong, 16 carried a warning on that line.
- **Network services.** A project that names no web framework and exposes a port at its top level is reported as a network service, with the line shown.
- **Data stores by part.** Each store is shown with the part that uses it.
- **Languages are counted over every file,** also past the limit on files opened.
- **Desktop programs and games.** A new sourced guide, `references/desktop-and-games.md`, says what replaces the load tier and covers signing, updates, the frame budget and exporting. Seven sources, a source on every rule.
- **More kinds read correctly:** .NET programs with a window, Dropwizard servers, Qt programs that declare Qt in CMake, Pyramid and Tornado.
- **Connect:** one importing Claude file is enough when a project has two. Godot's export-credentials file is never opened.
- 132 tests; 59 sources, 6 sourced guides, 291 rules.

## 1.2.4 (2026-12-19)

A second day of field testing: 449 public projects in all, hostile projects built to break tools, damaged map models, and false details planted in true evidence.

- **The evidence checker could be blinded.** A comment mark inside a quoted citation hid that row and every row after it. Closed, with a test. Of 1,008 false details planted in 126 real evidence tables, all are now caught.
- **More unconfirmed figures are noticed in prose:** time limits, count limits, short rates such as 60/min, and product versions without dots.
- **No program answers with a traceback.** A file that is not text, a folder where a file belongs, a link loop, a package.json that holds a list, or a map model with values of the wrong type all get a plain message. The map program names wrong types before anything relies on them.
- **Two installed copies of the memory skill agree on the summary,** so installing for several agents no longer makes one call the other's summary out of date.
- **Instruction files that are links.** Links to one shared instructions file are written through. A link to a missing file gets a plain message.
- **More projects are read correctly:** Unity projects, apps built by an Xcode project (a Swift package alone is not a mobile app), Qt programs that declare Qt in CMake, servers written with Go's own library, plain PHP applications, Pyramid and Tornado, requirement files kept in a `requirements` folder, and two dozen more languages. Page libraries inside a desktop or mobile app do not add a second kind.
- 124 tests in total.

## 1.2.3 (2026-12-18)

Faults found by running the programs on 72 public projects, from small libraries to the largest codebases, with pass marks fixed beforehand.

- **Secrets.** One rule for files that by name or place are likely to hold keys or passwords now guards every read in the stack scan, the quality scan and the evidence checker. Before, the stack scan could open a file such as `config/secrets.yml` (it printed nothing from it). A new test plants secrets in a project, records every file each program opens, and fails if one is opened or a secret is printed.
- **Examples, fixtures, tests and documentation are not the system.** What is found only in such folders is listed apart and no longer decides the kind, the data stores or whether a lockfile is expected. A project that is nothing but examples is still reported.
- **A package is not its own dependency**, so a framework's own repository is not reported as an application built with it.
- **More projects are read correctly:** Android apps (by their launcher entry, whatever the build files look like), Rust desktop programs on `winit`, GPUI, Iced or GTK 4, Elixir projects' databases (`postgrex`, `ecto_ch`), a specific .NET database package behind a broader pattern, Rails applications that list the parts of Rails one by one, and Clojure as a language.
- **Code in a folder named `decisions` is not a decision record.**
- **The quality scan says when it stopped at the file limit.**
- **Connecting a project.** A second instruction file that is a link to the first is left alone, and the shared file no longer imports itself. Instruction files that are links to one shared instructions file are written through; a link to a general document such as a README is refused in plain words. A skills folder that is a link to a missing folder gets a plain message. The programs no longer leave `__pycache__` folders in the project.
- 114 tests in total.

## 1.2.2 (2026-12-18)

Faults found by running the programs on projects of kinds the examples did not cover.

- **The stack scan reads more kinds of project.** A Rust project is understood: a Cargo workspace, its library crates, a desktop window built with `tao` and `wry` or with Tauri, SQLite through `rusqlite`, the Cedar policy engine. A Godot project is recognised as a game, with its engine version and export targets, and GDScript is counted. A Supabase project with migrations is reported as having a Postgres database. Rules files for coding agents are listed.
- **It says what it could not see before.** Whether the project is under version control, in this folder or above it. Which other repositories are kept inside the folder: they are named, not read and not counted as part of the system. When the sizing tiers do not fit the kind of system (a desktop program, a game), it says so.
- **A deep tree no longer hides the top.** Folders are read level by level, so the project at the top is seen before a tree of assets uses up the file limit.
- **Example settings files.** Names such as `.env.local.example` are read for key names. A real settings file is still never opened, and a test now holds that.
- **The quality scan** counts GDScript and sees Rust tests written beside the code.
- **Connecting a project whose instruction file is read-only** is refused first, in plain words, and nothing is changed. Before, it stopped with a program error and left the project half set up.
- **The evidence checker** accepts a real file that has no extension or has a space in its name.
- Eleven new tests (106 in total). The first four scan tests fail on 1.2.1.

## 1.2.1 (2026-12-18)

Found by the macOS checks on GitHub.

- **Projects reached through a linked folder.** `memory.py` compared two spellings of the same folder and concluded that the skill was not inside the project. It then set no session-start command, and reported the summary as out of date. macOS temporary folders are links, so the checks there failed. Paths are now compared by their real location.
- One new test (95 in total), which fails on 1.2.0.

## 1.2.0 (2026-12-18)

A memory that every session starts with. Built from seven more sources, read first: how Claude Code, Cursor and Codex load a project's instructions, and guidance on memory for agents.

- **`project-memory`** (new skill). Keeps standing instructions, lessons and a dated log in the project's own repository, and writes a short generated summary of them into `AGENTS.md`, the file coding agents load at the start of a session. `memory.py` has `init`, `rule`, `lesson`, `note`, `sync`, `status`, `hook` and `check`.
- **Connecting a project in one command.** `install.py --connect` copies the skills in and sets up the memory: the summary and the working agreement in `AGENTS.md`, a one-line import in `CLAUDE.md` so that Claude Code loads the shared file, and a session-start command in `.claude/settings.json` that prints a fresh summary only when the stored one is out of date. Only marked blocks are changed, an existing settings file is merged into, and connecting twice changes nothing.
- **Budgets.** The summary may be 60 lines. Standing instructions are never cut; when they do not fit, the check fails and the memory has to be curated. The check warns when `AGENTS.md` passes 200 lines.
- **Safety.** The check fails on an entry that looks like a secret. The session-start command only reads files, is silent when the summary is current, and never stops a session from starting.
- **This repository uses it.** `AGENTS.md`, `CLAUDE.md`, `docs/memory/`, a product brief for this feature in `docs/product/` and decision record 0003 were all made with the skills.
- The source check now covers five guides. Long decision titles are cut at a word when they become a file name.
- 11 new tests (94 in total), three new evaluation cases.

Not yet done: the skills installing themselves from a marketplace named in project settings, and session-start commands for Cursor and Codex. Both are in the product brief with what would bring them back.

## 1.1.1 (2026-12-18)

- The product guide and the source list were trimmed. The list now has 45 sources and the four sourced guides hold 222 rules.
- Plainer wording in the settings table of the source list and in the test report.

## 1.1.0 (2026-12-18)

Decisions, what to build first, and no invented facts. Built from 47 sources that were read first; the list is in `skills/system-design/references/sources.md`.

- **`decision-advisor`** (new skill). Sorts a choice into a quick call or a major decision by one test: how hard would it be to undo. For a major one it gathers evidence, lays out at least two options plus doing nothing, recommends one, says what would change that, and writes a record in `docs/decisions/`. `decisions.py` creates, lists and checks the records.
- **`product-shaping`** (new skill). Turns an idea into the smallest first version worth building: one journey, a "not now" list with what would bring each item back, and the riskiest assumptions with a cheap test and a pass mark. `product.py` creates and checks the brief.
- **Say only what is confirmed.** Every skill now reads `grounding.md`. A specific fact is stated only with how it was confirmed; one that cannot be confirmed is refused, with where to confirm it. A project can choose labelled guesses instead with `"unverified_facts": "label"` in its profile.
- **`check_evidence.py`.** Fails a document when a cited file or line does not exist, quoted words are not in the file, a checked fact has no address or date, a practice, judgment, assumption or gap carries a figure, or a figure in the text points at no confirming row.
- **Provider checks.** Before a provider is recommended: is it real (official registers), is it safe enough, and what happens at this project's size (limits, cost at the next size, how hard it is to leave).
- **Rules for coding agents.** The block in `AGENTS.md` gains the confirmed-facts rule, the decision rule (stop and ask only when a choice is hard or costly to undo) and the provider rule. `agent_guardrails.py` now also works before there is a written design.
- **A source on every rule.** In the four new guides each paragraph, list item and table row names its source. `tools/check_sources.py` fails when one does not, and runs with the other checks on every push.
- **This repository's own decisions** are recorded in `docs/decisions/` with the new tools.
- The older skills no longer tell the agent to write "unverified" beside a figure it could not check. They leave the figure out and say where to confirm it.
- Fixed while testing: with the softer setting, an unlabelled figure was reported at a level the summary did not count.
- 29 new tests (83 in total).

Not yet done: design documents made by `system-design` are not held to `check_evidence.py`, and the older guides do not carry a source on each rule.

## 1.0.1 (2026-12-18)

Found by running the checks on GitHub for the first time, on Linux, Windows and macOS.

- **Checks.** The Python 3.9 job could not start, because GitHub's newest Ubuntu image no longer offers 3.9. The checks now run the oldest supported Python (3.9) and the newest stable one (3.15) on Linux and Windows for every push. macOS runs the same steps on request, because GitHub is often short of Mac machines and a job left waiting for one fails the whole run.
- **Windows consoles.** Every program prints UTF-8 whatever the console encoding. Before, output piped on Windows could stop with an encoding error.
- **The browser check.** It now builds a correct file address for Windows drives and for folder names with spaces or `#`, starts the browser with an empty profile of its own so a browser you have open is left alone, turns off the browser's background network calls, finds Chrome and Edge where Windows and macOS install them, accepts `ATLAS_BROWSER` to name another, and reports a browser that returns nothing as skipped instead of blaming the page.
- **Line endings.** Generated files use the same line endings on every system. A document edited in place (the glossary in `DESIGN.md`, the block in `AGENTS.md`) keeps the ones it had.
- **Nothing about your machine is saved.** `atlas-report.json` no longer records absolute paths, and the page no longer embeds a build date it never showed. The same model and documents now give the same files every time.
- **`tools/build_examples.py`.** Rebuilds the three example maps, or with `--check` confirms that the committed ones match a fresh build.
- **`install.py`.** Copies when the system refuses to create a link (Windows without Developer Mode), never removes a link or folder that is not one of these skills, and exits with 1 when a skill could not be installed.
- **Instructions.** Each skill tells the agent what to type on Windows when `python3` is missing. The README's install commands name this repository.
- 15 new tests (54 in total). Eleven of them fail on 1.0.0.

## 1.0.0 (2026-12-18)

First release.

- `system-design`: a few plain-language questions, a capacity estimate, a sizing profile on four axes, a complexity budget (built now, deliberately not built with triggers, never skipped), a justified stack including low-cost and zero-budget kits, decision records, an operating guide with a growth watchlist, a glossary built from the terms in use, a working agreement for coding agents, and a checker for gaps, overbuilding and underbuilding.
- The map engine (Atlas): an isometric, interactive system map with a journey player, a growth slider, data, states, decisions, operations, embedded documents and hover explanations, in one offline page; standalone pictures and Mermaid text for documents; a live preview server with optional health checks; validation, self-containment and real-browser gates.
- `system-atlas`, `system-explain`, `system-checkup`, `stack-advisor`, `code-quality`: companion skills that each work on their own.
- A worked example (`examples/acme-booking/`) and the repository's own documentation (`docs/how-it-works/`), both produced with the skills.
- Tests, a skill validator, a shared-file sync check and packaging tools.

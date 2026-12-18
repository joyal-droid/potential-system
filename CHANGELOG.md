# Changelog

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

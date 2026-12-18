# Contributing

Thank you for improving these skills. A few rules keep them trustworthy.

## Before you change anything

- **Shared files have one home.** The companion skills carry copies of some references, scripts and assets from `skills/system-design/`, listed in `tools/shared-manifest.json`. Edit the original, then run `python3 tools/sync_shared.py`. The tests fail if copies drift.
- **Original writing only.** Do not paste text or images from the sources listed in `NOTICE.md`. Explain in your own words and add a link to `tools/build_further_reading.py`.
- **Plain words.** The readers are developers without a system design background. If a sentence needs a term, make sure `assets/glossary.json` defines it.
- **Numbers need a date.** Prices, limits and versions go in `references/startup-stacks.md` with the day they were checked, and the skills must keep telling the agent to re-check.
- **Standard library only** for the programs. A skill that needs `pip install` will not run in many environments.

## Checks

```bash
make check        # tests, skill validation, shared-file sync, examples match a fresh build
make examples     # rebuild the example maps
make package      # dist/<skill>.skill
```

Or without make (on Windows, `python` or `py` in place of `python3`): `python3 -m unittest discover -s tests`, `python3 tools/validate_skills.py`, `python3 tools/check_sources.py`, `python3 tools/build_examples.py --check`, and `python3 tools/build_examples.py` to rebuild.

The same checks run on GitHub for every push and pull request, on Linux and Windows, with Python 3.9 and the newest stable Python. The macOS run is a separate workflow started by hand from the Actions tab (`.github/workflows/macos.yml`). Start it before a release, and after any change that touches files, paths, line endings or the browser check. It runs both Python versions on one machine, and a test keeps its commands the same as the main checks.

## Working on every operating system

The programs run wherever Python does, and five habits keep it that way. The tests in `tests/test_portability.py` and `tests/test_memory.py` hold each one.

- **Say the encoding.** Open text files with `encoding="utf-8"`, and decode another program's output the same way. The default differs between systems.
- **Write the same bytes everywhere.** New files are written with `newline="\n"`. A file that is edited in place keeps the line endings it had.
- **Build paths, do not type them.** Use `os.path.join`, and turn a path into forward slashes before it is compared, printed in a document or saved.
- **Compare folders by where they really are.** Resolve both sides with `os.path.realpath` before asking whether one path is inside another. macOS reaches its temporary folders through a link, so two spellings of the same folder are common there.
- **Save nothing about the machine.** No absolute paths, user names or dates in generated files. The same inputs must give the same output, which is what lets `build_examples.py --check` work.

## Changing behaviour

- A change to how a skill behaves needs a test or an evaluation case under `skills/<name>/evals/` that would have failed before.
- A change to the tier limits must be made in `scripts/estimate.py`, `scripts/atlaslib/model.py` and the table in `references/right-sizing.md` together; the validator compares them.
- Keep each `SKILL.md` under 500 lines and move detail into `references/`.
- A rule added to `grounding.md`, `major-decisions.md`, `provider-checks.md`, `product-method.md` or `project-memory.md` names its source: an ID from `skills/system-design/references/sources.md` in square brackets, or one of the tags `[mechanics]`, `[setting]`, `[example]` for something that is not a claim. Add the source to the ledger first, with its address, how much of it you read and what it gives. `python3 tools/check_sources.py` fails otherwise. If you cannot find a source for a rule, leave the rule out.
- A new kind of object for the map goes in `atlaslib/iso.py` (`KINDS`, and a drawing branch if it needs a new shape). Add it to the table in `references/diagrams.md`.

## Reporting a bad design

The most useful issue is a real request, the design the skill produced and what was wrong with it: too heavy, too light, unclear, or out of date. Include the sizing profile.

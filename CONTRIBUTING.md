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
make check        # tests, skill validation, shared-file sync
make examples     # rebuild the example maps
make package      # dist/<skill>.skill
```

Or without make: `python3 -m unittest discover -s tests`, `python3 tools/validate_skills.py`.

## Changing behaviour

- A change to how a skill behaves needs a test or an evaluation case under `skills/<name>/evals/` that would have failed before.
- A change to the tier limits must be made in `scripts/estimate.py`, `scripts/atlaslib/model.py` and the table in `references/right-sizing.md` together; the validator compares them.
- Keep each `SKILL.md` under 500 lines and move detail into `references/`.
- A new kind of object for the map goes in `atlaslib/iso.py` (`KINDS`, and a drawing branch if it needs a new shape). Add it to the table in `references/diagrams.md`.

## Reporting a bad design

The most useful issue is a real request, the design the skill produced and what was wrong with it: too heavy, too light, unclear, or out of date. Include the sizing profile.

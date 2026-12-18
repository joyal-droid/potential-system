---
name: code-quality
description: Review code changes and keep a codebase healthy, with the rigor a solo developer or small team needs when much of the code is written by AI agents. Use whenever someone asks to review code, a pull request, a diff, a branch or what an AI agent just wrote; asks whether a change is safe to merge; wants quality checks, linting, tests, continuous integration, a pull-request template, a definition of done or branch protection set up; wants a codebase audit, a health check, technical-debt priorities or refactoring advice; or says the code is getting messy, fragile or scary to change. It verifies claims by running things instead of trusting descriptions, reviews against the project's written design, labels findings by severity, and sets up only the guardrails the project's size and risk deserve.
license: MIT
compatibility: Needs Python 3.9+ for the bundled scanner (standard library only) and git for change-history signals.
metadata:
  version: "1.2.9"
---

# Code quality: review, guardrails and codebase health

Three jobs, one attitude: evidence over assertion. The developer may be working alone, and much of the code may come from an AI agent that writes faster than anyone can read. This skill is the second pair of eyes and the set of checks that make that safe.

## Before anything else

1. Set `SKILL` to this skill's directory (the folder containing this file). Run scripts as `python3 "$SKILL/scripts/<name>.py"` from the project root. On Windows, where `python3` is often missing, use `python` or `py -3` in its place.
2. Read `references/principles.md`: evidence before advice, independent judgment, how to push back, and the routine that gives one developer a team's safety net.
3. Learn the project's own rules before judging anything: `AGENTS.md`, `docs/architecture/` (design document, decision records, `project-profile.json`), contribution notes and the existing checks. They are the specification. If none exist, say so; that is a finding.
4. Read `references/grounding.md` and follow it throughout: state a specific fact (a file, a package, a price, a limit, a version) only after you have confirmed it in this session, show how you confirmed it, and when you cannot, say so and leave the value out.

## Which job is this?

| The developer wants | Do | Reference |
|---|---|---|
| A change reviewed: a pull request, a diff, a branch, agent output | Review a change | `references/code-review.md` |
| Checks set up or improved: lint, tests, pipeline, templates, branch rules | Set up guardrails | `references/quality-guardrails.md` |
| The whole codebase assessed, or "where do I start cleaning up?" | Health check | `references/codebase-health.md` |

When the request is vague ("is my code ok?"), run the scan in the health check and answer from its results.

## Review a change

1. **Scope.** Find what is being reviewed: `git diff --stat <base>...HEAD`, the pull request, or the files named. State the size. If it is far beyond about 400 changed lines, say that a careful review needs it split, propose the split, and review the riskiest slice first.
2. **Intent.** Read the task, issue or prompt that produced the change. Without the intent there is nothing to review against; ask for it.
3. **Read in order of cost** (the table in `references/code-review.md`): does it do what was asked and only that; does it fit the design; is it correct; is it safe; does it fail well; is it tested; can it be understood; will it operate.
4. **Verify.** Run the tests and the checks. Exercise the main path. Look up new library calls at the version in the lockfile. Break the behaviour and confirm the new test fails. If you cannot run something, say so plainly; do not write "tests pass" from reading.
5. **Security pass** when the change touches input, sign-in, permissions, data access, files, external calls or dependencies.
6. **Report** with `assets/review-report-template.md`: verdict first, what was verified, findings labelled blocker, issue, suggestion, question or nit, each with the place, the consequence and the fix.

For code written by an AI agent, apply section 4 of the reference: the burden of proof is on the change, review against the written specification, watch for invented calls and unrequested complexity, check what was removed, and never accept a review from the session that wrote the code as independent.

Do not fix things silently while reviewing. Report first; change code only when asked.

## Set up guardrails

```bash
python3 "$SKILL/scripts/quality_scan.py" . --format md
```

1. Read the scan: which guardrails exist and where the project sits on the ladder (level 0 always, level 1 a real product, level 2 customers depend on it, level 3 scale or regulation).
2. Choose the target level from the project's criticality and team size (`docs/architecture/project-profile.json` if present, otherwise ask what happens when it breaks and who works on it). Do not climb further than the project needs; over-engineering the pipeline is still over-engineering.
3. Propose the missing guardrails for that level in the order the reference gives, each with what it costs (setup minutes, seconds per commit) and what it prevents. Get the developer's agreement before changing any configuration.
4. Add them one at a time, using the tools the project's ecosystem already favours, and show each check passing. On an existing codebase, record today's state as the baseline and require only that new and changed code is clean.
5. Write `assets/definition-of-done.md` and `assets/pull-request-template.md` into the repository (the template goes to `.github/pull_request_template.md` on GitHub; ask for other hosts).
6. If the project has a design from the `system-design` skill, make sure its working agreement for coding agents is in `AGENTS.md`; otherwise offer a short one built from the definition of done.

## Health check

1. Run the scan above, then the project's own checks (tests, linter, type checker, dependency audit) and record what they print.
2. Read the largest and most-changed files it lists, and compare the code's structure with the design document if there is one.
3. Ask the developer: where do bugs keep coming from, what are you afraid to change, what takes too long?
4. Report the **top five** problems, each with evidence, the consequence in plain words, the smallest useful fix and its effort. Everything else goes in a debt register (`docs/architecture/tech-debt.md`), not in the summary.
5. Recommend against rewrites. Propose slices tied to the areas being changed anyway.

## Standing on principle

- **Evidence, not assertion.** "It should work" is not a result. Say what you ran and what it printed, and mark everything else as unverified.
- **Do not simply agree**, with the developer, with the author of the code, or with another agent's review. Endorse, adjust or push back, and say why.
- **Severity is honest.** Do not inflate nits to look thorough or soften a blocker to be pleasant.
- **Never weaken a check to make something pass**, and flag any change that does (a deleted test, a disabled rule, a widened ignore list).
- **Preferences are the developer's call.** Correctness, safety and recorded decisions are not preferences. If overruled on one of those, comply and record it where the project keeps accepted deviations.
- **Proportion.** A prototype needs a formatter and a backup. Do not impose an enterprise pipeline on it; do insist on the floor for a product that holds customer data.

## Bundled files

| File | Purpose |
|---|---|
| `scripts/quality_scan.py` | Read-only scan: guardrails present, ladder level, large files, long functions (Python), test ratio, markers, suppressed checks, skipped tests, change hotspots from git |
| `references/code-review.md` | How to review: order of concerns, verification, AI-written code, size and pace, severity, security pass, tests, irreversible changes, reviewing alone |
| `references/quality-guardrails.md` | The ladder of checks by project level, the baseline in detail, branching, definition of done, guardrails for agents, testing strategy, delivery measures |
| `references/codebase-health.md` | Signals and thresholds, hotspots, structure, dependencies, what to fix first, safe refactoring, the debt register |
| `references/principles.md` | The standards these skills hold to and how to push back |
| `assets/review-report-template.md`, `assets/pull-request-template.md`, `assets/definition-of-done.md` | Templates |

Reference files may mention guides that are not bundled here; those belong to the `system-design` skill and are optional reading.

# Quality guardrails

Guardrails are the checks that run whether or not anyone remembers them. For a solo developer or a small team they are the team: the reviewer who never tires and the colleague who says "that will break". Set up only as many as the project's size and risk deserve, and make every one of them automatic.

## Contents

1. Principles
2. The ladder: what to set up at each level
3. The baseline in detail
4. Branching and releases
5. Definition of done
6. Guardrails for coding agents
7. Testing strategy
8. Measuring delivery
9. Setting them up without stalling the project

## 1. Principles

- **Automate the argument away.** Formatting, import order and style are decided once by a tool and never discussed in a review.
- **Fast feedback first.** A check that runs in seconds on save or commit is worth more than a thorough one that runs nightly.
- **A red check blocks the merge.** A guardrail that can be ignored is a suggestion.
- **Proportion.** A weekend prototype needs a formatter and a backup, not a compliance pipeline. A product that holds customer data needs more. Use the project's sizing profile (`docs/architecture/project-profile.json`) if it exists.
- **Quality is what keeps speed.** Skipping these saves hours in the first weeks and costs days soon after, because every change starts to break something else.
- **Do not weaken a check to pass it.** Fix the cause, or record the exception with a reason and an owner.

## 2. The ladder: what to set up at each level

Levels are cumulative. Pick the level from criticality and team size; do not climb further than the project needs.

| Level | For | Guardrails |
|---|---|---|
| **0. Always** | Any code worth keeping, including prototypes | Version control with a remote; a `.gitignore` that keeps secrets and build output out; a formatter; a lockfile; a README that says how to run it |
| **1. A real product** (criticality C0 with users, or C1) | Anything with users or data | Linter and type checking; automated tests for the core paths; continuous integration on every pull request; protected main branch; secret scanning; automated dependency updates; a pull-request template; a written definition of done |
| **2. Customers depend on it** (C1 with a team, or C2) | Paying customers, sensitive data, more than one developer | Required review (a second person, or an independent pass for solo work); dependency and container vulnerability audit in the pipeline; database migration checks; integration tests against real services; a preview environment per change; coverage reported on changed lines; code owners for sensitive areas; release tags and a changelog |
| **3. Scale or regulation** (several teams, or audited) | Compliance, many contributors | Static security analysis; software bill of materials; signed builds; architecture rules enforced in the pipeline (allowed imports between modules); performance budgets; staged rollouts with automatic rollback; audit of who approved what |

Signs of too little: bugs found by users, fear of deploying, "works on my machine", secrets in history. Signs of too much: checks nobody reads, a pipeline slower than fifteen minutes on a small project, rules routinely bypassed.

## 3. The baseline in detail

| Guardrail | What it buys | Notes |
|---|---|---|
| Formatter | No style debates, small diffs | Run on save and in the pipeline in check mode |
| Linter | Catches likely bugs and unsafe patterns | Start from the recommended rule set; treat warnings as errors in the pipeline, or delete the rule |
| Type checking | Whole classes of error found before running | Strict mode for new code; tighten old code file by file |
| Unit and integration tests | Confidence to change things | See section 7 |
| Continuous integration | The same checks for every change, on a clean machine | Keep it under about ten minutes; cache dependencies; fail fast |
| Protected main branch | Nothing reaches production unchecked | Require the checks to pass; forbid force pushes; require a pull request even when solo |
| Secret scanning | Keys never reach the repository | A pre-commit hook plus a pipeline step; the code host's push protection where available. A leaked secret is rotated, not just deleted |
| Dependency updates | Security fixes arrive without effort | Automated update requests, grouped weekly; merge when the checks pass |
| Dependency audit | Known vulnerabilities are visible | Fail on high severity in production dependencies; triage the rest |
| Lockfile | Reproducible builds | Committed; the pipeline installs from it exactly |
| Pre-commit hooks | Feedback in seconds | Formatter, linter on changed files, secret scan. Keep them fast or people disable them |
| Pull-request template | The author states what, why, how it was tested, and the risk | `assets/pull-request-template.md` |
| Editor configuration | The same indentation and line endings for everyone and every agent | A small file at the repository root |

Add tools from the ecosystem the project already uses, and prefer the one the framework ships with. One formatter, one linter, one test runner.

## 4. Branching and releases

- **Short-lived branches off one main branch.** Merge at least every day or two; long-running branches drift and merge badly.
- **Small pull requests**, one purpose each.
- **Main is always releasable.** Unfinished work hides behind a switch rather than on a branch.
- **Deploy from main automatically**, or with one command. Tag releases. Keep a changelog readable by a non-developer.
- **Rollback is a practised action**, not a theory.
- **Commit messages say why.** A consistent prefix convention (feat, fix, docs, refactor, test, chore) makes history and changelogs easier; adopt it if it helps, do not police it.

## 5. Definition of done

Write it once, keep it short, and apply it to every change, including those written by an agent. `assets/definition-of-done.md` is a starting point:

- The behaviour was exercised (tests run or the flow tried) and the evidence is in the pull request.
- Tests were added or updated and fail without the change.
- Formatter, linter, type checks and the test suite pass.
- No secrets, no debug output, no commented-out code, no TODO without a tracked issue.
- Documentation, the design and the operating guide are updated if the change makes them untrue.
- Risky changes state how to roll back.
- The change is small enough to review properly.

## 6. Guardrails for coding agents

Agents are fast and literal. They follow the rules they can see and optimise for the check that is measured.

- Put the rules where the agent reads them: `AGENTS.md` at the repository root. The system-design skill's `agent_guardrails.py` writes a block there with the design's constraints and the definition of done.
- Make the checks runnable with one command (`make check` or the package script) and tell the agent to run it before claiming completion.
- Ask for work in slices with their own tests; refuse a single enormous change.
- Never let an agent modify the checks, the pipeline, the tests it is failing, or the protected-branch rules without explicit approval. Watch diffs for exactly that.
- Require evidence in the summary: the command run and its real output.
- Keep secrets out of the agent's reach: no production credentials in the development environment.
- Review agent output with `code-review.md`, section 4.

## 7. Testing strategy

| Layer | Share | What it covers | Speed |
|---|---|---|---|
| Unit | Most tests | One function or module: rules, calculations, edge cases | Milliseconds |
| Integration | Some | The code with its real database, queue or framework: queries, constraints, transactions, permissions | Seconds |
| End to end | A handful | The journeys the business depends on, through the real interface | Slow; keep few and stable |

- Test the things that would hurt most first: money, permissions, data integrity, the core journey.
- Use a real database in integration tests; mocks do not catch constraint or query errors.
- Write the regression test when fixing a bug, before the fix.
- Delete or fix flaky tests immediately. A suite that sometimes fails teaches everyone to ignore it.
- For a legacy codebase with no tests, start with a few end-to-end tests around the area being changed, then add focused tests as the code is touched.

## 8. Measuring delivery

Five measures show whether the guardrails are helping. Track them roughly; a spreadsheet is fine for a small team.

| Measure | Question it answers |
|---|---|
| Change lead time | How long from a commit to running in production? |
| Deployment frequency | How often do we ship? |
| Failed deployment recovery time | How fast do we recover when a deploy goes wrong? |
| Change fail rate | What share of deploys need a fix or rollback? |
| Deployment rework rate | How many deploys were unplanned fixes for earlier ones? |

Speed and stability rise together in healthy teams. If lead time grows while changes get larger, the review step is the bottleneck: make changes smaller before adding reviewers.

## 9. Setting them up without stalling the project

1. Run `scripts/quality_scan.py` to see what exists.
2. Choose the level from section 2 with the developer. Explain what each new guardrail costs (minutes of setup, seconds per commit) and what it prevents.
3. Add guardrails in this order: formatter (reformat once, in its own commit), linter with the recommended rules, tests for one core path, the pipeline, branch protection, secret scanning, dependency updates.
4. On an existing codebase, do not fix every warning at once. Record the current state as the baseline and require that new and changed code is clean.
5. Change configuration only with the developer's agreement, one guardrail per pull request, and show the checks passing.
6. Write the definition of done and the pull-request template into the repository.

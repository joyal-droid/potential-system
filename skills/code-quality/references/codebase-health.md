# Codebase health

A health check answers: where will this codebase hurt us next, and what is the cheapest thing to do about it? It is evidence first, opinions second, and it ends in a short, ordered list instead of a catalogue of everything imperfect.

## Contents

1. Method
2. Signals and what they mean
3. Finding the hotspots
4. Reading the structure
5. Dependencies
6. Deciding what to fix
7. Refactoring safely
8. The technical-debt register
9. What a healthy small codebase looks like

## 1. Method

1. **Gather facts.** Run `scripts/quality_scan.py` for guardrails, sizes, test ratio, markers and change hotspots. Run the project's own checks (tests, linter, type checker, dependency audit) and record what they print.
2. **Read the map.** Design document, decision records, module layout, the largest and most-changed files.
3. **Ask the developer three things**: where do bugs keep coming from, what are you afraid to change, and what takes far longer than it should?
4. **Combine.** A problem matters when the evidence and the developer's pain point at the same place.
5. **Report the top five**, each with evidence, consequence, the smallest useful fix and its effort. Everything else goes in the debt register.

Never report a number without saying how it was measured, and never call code "bad" without the consequence it causes.

## 2. Signals and what they mean

| Signal | Rough threshold to look closer | Why it matters | Cheap first step |
|---|---|---|---|
| Very large files | Over about 500 lines of code | Several responsibilities hiding together; merge conflicts | Split along the seams the names already suggest |
| Very long functions | Over about 60 lines, or deeply nested | Hard to test and to reason about | Extract the steps into named functions; add tests first |
| High change frequency in a complex file | In the top few by commits and by size | Where bugs and effort concentrate (section 3) | Tests around it, then simplify |
| Duplicated logic | The same rule in three or more places | A fix lands in one copy only | One implementation, called from all |
| Low or no tests around money, permissions or data integrity | Any | The riskiest code is the least protected | Characterisation tests before any change |
| Failing, skipped or flaky tests | Any | The suite is no longer believed | Fix or delete; never leave skipped |
| TODO, FIXME and HACK markers | Many, or old | Known problems nobody owns | Turn each into a tracked issue or delete it |
| Suppressed checks | Many ignore comments or disabled rules | Warnings were silenced rather than fixed | Review each; keep only those with a reason |
| Outdated dependencies | Major versions behind; known vulnerabilities | Security exposure; upgrades get harder with time | Automated updates; one upgrade per change |
| Unused code and dependencies | Any sizeable amount | Reading and build cost; false leads | Delete; version control remembers |
| Circular or tangled imports | Modules that import each other | Nothing can be changed or tested alone | Introduce a direction: lower layers never import upper ones |
| Secrets or configuration in code | Any | Security incident waiting; cannot deploy elsewhere | Move to environment configuration; rotate |
| No single command to run the checks | N/A | Checks are skipped | Add one script or make target |
| Slow feedback | Local tests over a few minutes; pipeline over fifteen | People stop running them | Split fast and slow tests; cache |

Thresholds are prompts to look, not rules. A 700-line file of plain data definitions is fine; a 150-line function that prices orders is not.

## 3. Finding the hotspots

Effort and defects cluster. The files that are both **changed often** and **large or complex** are where improvement pays back; a messy file nobody touches can wait.

- Change frequency comes from version control: commits per file over the last year. `quality_scan.py` computes it when the project is a git repository.
- Size stands in for complexity when no better measure is available.
- Also look at **files that change together** across module boundaries: they reveal a hidden coupling the module layout does not show.
- A file with many different authors and many bug-fix commits is a stronger signal than either alone.

Rank by (changes times size), read the top five, and ask what makes each hard to change.

## 4. Reading the structure

- **Does the code match the design?** Compare the modules and data stores in the repository with the design document. Undocumented services, a second database or a queue nobody mentioned are findings in themselves.
- **Are boundaries real?** A module boundary exists only if something enforces it: an import rule, a package boundary, a review habit. Check for reach-through: one module reading another's tables or internals.
- **Where does business logic live?** Scattered across handlers, components and queries means every rule change is a search. It should have a home.
- **How does data flow in and out?** Validation at the edges, one place that talks to each external service, errors handled deliberately.
- **Is anything built that the size does not justify?** Layers of abstraction with one implementation, a plugin system with one plugin, a microservice for a function. Removing unearned complexity is a health improvement.

## 5. Dependencies

- Fewer is healthier. Each dependency is code the project trusts and must update.
- Check for known vulnerabilities with the ecosystem's audit tool; fix high severity in production dependencies first.
- Check how far behind the framework and the runtime are, and whether either is near the end of its support.
- Look for two libraries doing the same job, and for heavy libraries used for one small function.
- Lockfile committed, versions pinned, updates automated.
- Check the licences of anything unusual before shipping a commercial product.

## 6. Deciding what to fix

Score each candidate on two questions:

- **How much does it cost us while it stays?** Bugs, slow changes, risk of an incident. Weight by how often the code is touched.
- **How much does it cost to fix?** Hours or days, and how risky the change is.

Fix first what is costly to leave and cheap to fix. Schedule what is costly to leave and costly to fix, in slices, tied to feature work in the same area. Leave what is cheap to leave. Refuse rewrites: a rewrite discards the knowledge encoded in the old code and stops delivery for months. Replace piece by piece behind a stable interface instead.

A useful rule for a small team: spend a steady fraction of each week on health work in the area being changed anyway, rather than a "cleanup month" that never comes.

## 7. Refactoring safely

1. **Tests first.** If the code has none, write characterisation tests that pin down what it does today, including behaviour that looks wrong.
2. **Small steps**, each leaving the tests green, each its own commit.
3. **Never mix** refactoring with behaviour changes in one change. Reviewers cannot tell which lines matter.
4. **Use the tools**: automated rename and extract are safer than editing by hand.
5. **Keep it shippable** at every step; long-lived refactoring branches rot.
6. **For large moves**, put the new implementation beside the old, switch callers gradually, then delete the old one.
7. When an agent does the refactoring, give it the tests as the contract and review the diff for behaviour changes it was not asked for.

## 8. The technical-debt register

Debt that is written down can be managed; debt that lives in someone's head becomes an outage. Keep one file (`docs/architecture/tech-debt.md`) or a label in the issue tracker.

| Item | Where | Cost of leaving it | Fix | Effort | Trigger to do it |
|---|---|---|---|---|---|
| Pricing rules duplicated in the checkout and the invoice job | `checkout/`, `jobs/invoice` | Two bugs last quarter from the copies drifting | One pricing module used by both | 2 days | Next change to pricing |

Deliberate shortcuts taken to ship (and accepted deviations from the design) belong here with their trigger, so they are a decision and not an accident. Review the register each quarter; delete items that no longer matter.

## 9. What a healthy small codebase looks like

- One command installs it, one runs it, one runs every check.
- A newcomer or a fresh agent session can find where a feature lives from the folder names.
- The main branch is always releasable, and releasing is boring.
- Tests cover the paths that carry money, permissions and data integrity, and they run in a couple of minutes.
- No file makes the developer nervous to open.
- Dependencies are few and current.
- The design document and the code agree.
- Known shortcuts are written down with the condition for fixing them.

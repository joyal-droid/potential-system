# Reviewing code

A review answers one question: does this change leave the codebase better, and is it safe to ship? It is not a hunt for perfection, and it is not a formality. This file is the method, whether the author is a person or an AI agent and whether the reviewer is a teammate or the developer reviewing their own agent's work.

## Contents

1. Before reading a line
2. What to look for, in order
3. Verify, do not trust
4. Reviewing AI-written code
5. Size and pace
6. Severity and how to write a finding
7. Security pass
8. Tests
9. Database and other irreversible changes
10. Reviewing alone
11. The report

## 1. Before reading a line

1. **Know the intent.** Read the task, issue or prompt that produced the change. A change cannot be judged without knowing what it was meant to do.
2. **Know the rules of this project.** Read the design document, the decision records and `AGENTS.md` if they exist (`docs/architecture/`). They are the specification the change is reviewed against. A change that works but breaks a recorded decision is not ready.
3. **See the whole change.** List the changed files and the size (`git diff --stat`). Notice what is touched that the task did not need.
4. **Check that the automated checks ran** and what they printed. Formatting and lint arguments belong to tools, not to the review.

## 2. What to look for, in order

Work from the expensive mistakes to the cheap ones. Stop and report early if the first items fail; polishing names on a change with the wrong design wastes everyone's time.

| # | Question | Typical findings |
|---|---|---|
| 1 | **Does it do what was asked, and only that?** | Missing cases, misread requirement, unrelated edits, features nobody requested |
| 2 | **Does it fit the design?** | A new service, store, dependency or pattern the design does not have; a module boundary crossed; something from "Deliberately not built" appearing |
| 3 | **Is it correct?** | Wrong logic on edge cases (empty, zero, null, very large, duplicate, concurrent), off-by-one, wrong units or time zones, unhandled errors |
| 4 | **Is it safe?** | Missing permission check on the object, unvalidated input, secrets or personal data in code or logs, unsafe query building (section 7) |
| 5 | **Does it fail well?** | Remote calls without timeouts, retries that can duplicate a write, swallowed exceptions, partial updates with no transaction |
| 6 | **Is it tested?** | No test for the new behaviour, tests that cannot fail, tests changed to pass, mocks that assert nothing (section 8) |
| 7 | **Can the next person understand and change it?** | Needless complexity, duplicated logic, misleading names, a function doing several jobs, dead code |
| 8 | **Will it operate well?** | No logging where a failure would be invisible, an unindexed query on a growing table, work in the request that belongs in a job, a migration that locks a big table |
| 9 | **Is it consistent with the surrounding code?** | A second way of doing something the codebase already does one way |

The standard for approval is that the change improves the health of the codebase overall, even if it is not how the reviewer would have written it. Preferences are suggestions; principles and correctness are not.

## 3. Verify, do not trust

A review based on reading alone catches less than people think. Prove the important claims.

- **Run it.** Check out the change, run the tests and exercise the main path. "The tests pass" means test output you saw in this session.
- **Check that what it calls exists.** Look up each new library function, option and API field at the version in the lockfile. Invented or outdated calls are a common fault in generated code.
- **Make the test fail.** Break the behaviour on purpose (or revert the fix) and confirm the new test goes red. A test that cannot fail is decoration.
- **Follow one input through.** Pick a realistic and an awkward input and trace both from the entry point to the data store.
- **Read the diff of generated or lock files** for surprises: a new dependency tree, a changed major version.

State in the report what was verified and what was only read.

## 4. Reviewing AI-written code

Generated code shifts the work from writing to checking. It is produced faster than it can be reviewed, tends to arrive in larger changes, and usually looks right. Treat it as a draft from a fast, confident contributor who has not run anything.

- **The burden of proof is on the change.** Ask for evidence that it works: test output, a run of the flow, a screenshot. Do not accept a description of what the code does as evidence that it does it.
- **Review against the written specification**, not against how plausible the code looks.
- **Watch for the typical faults**: calls to functions that do not exist at this version; extra abstraction, configuration and "future-proofing" nobody asked for; error handling that hides failures; duplicated helpers instead of the existing one; tests that mirror the implementation; weakened or deleted tests; silently widened scope.
- **Refuse large changes.** Ask the agent to split work into slices of a few hundred lines, each with one purpose and its own tests.
- **Do not let the author grade itself.** A review by the same agent, in the same session that wrote the code, shares its blind spots. Use a fresh session with only the diff and the specification, or review it yourself.
- **Check what was removed.** Deleted validation, tests or security checks deserve as much attention as added lines.
- **Never accept "it should work".** Either it was run or it was not.

## 5. Size and pace

Review quality falls sharply as changes grow. Published guidance converges on a few numbers:

| Guide | Value |
|---|---|
| Good size for one change | About 100 to 200 changed lines; treat 400 as a ceiling for a careful review |
| Too large | Around 1,000 lines: split it |
| Reading pace | No faster than roughly 500 lines an hour |
| One sitting | Under an hour; take a break and return for more |

One purpose per change: a refactoring and a behaviour change travel separately. When a large change is unavoidable (a rename, generated code, a vendored library), say so and review the hand-written part separately.

## 6. Severity and how to write a finding

Label every finding so the author knows what must change.

| Label | Meaning | Blocks merge |
|---|---|---|
| **blocker** | Incorrect, unsafe, breaks a recorded decision or loses data | Yes |
| **issue** | A real problem that should be fixed in this change | Yes, unless agreed otherwise |
| **suggestion** | A better way, worth considering | No |
| **question** | Something the reviewer does not understand; may become an issue | No |
| **nit** | Trivial polish | No |
| **praise** | Something done well; say it when it is true | No |

A finding has four parts: the label, the place (file and line), what is wrong with its consequence, and what to do instead.

> **issue** `api/bookings.ts:88`: the refund call has no idempotency key, so a retry after a timeout can refund twice. Pass the booking ID plus "refund" as the key, as the payments module does for charges.

Comment on the code, never on the person. Explain why. If something is a preference, say so. Do not pad a review with nits to look thorough, and do not approve with "looks good" when nothing was verified.

## 7. Security pass

Do this on any change that touches input handling, authentication, permissions, data access, files, external calls or dependencies. The categories follow the OWASP Top 10 (2025 edition).

| Check | Look for |
|---|---|
| Access control | Every route and query checks that this user may act on this object, on the server. IDs from the client are never trusted on their own |
| Configuration | No debug modes, default credentials, open storage or permissive cross-origin settings |
| Supply chain | New dependencies are needed, maintained, pinned in the lockfile and from the expected source; no install scripts fetching code |
| Cryptography | No home-made crypto or password handling; no secrets, keys or tokens in code, tests, fixtures or logs |
| Injection | Queries are parameterised; shell commands, file paths, HTML and templates never receive raw user input |
| Design | Limits exist where abuse is possible: rate, size, quantity, cost |
| Authentication | Session and token handling comes from the framework or library; sign-in and reset flows do not reveal whether an account exists |
| Integrity | Webhooks and uploaded data are verified (signature, type, size) before use; deserialisation of untrusted data is avoided |
| Logging and alerting | Security-relevant actions are logged without personal data or secrets |
| Error handling | Failures close safely: an error never grants access, skips a check or leaks internals to the client |

For code that calls a language model: untrusted text (user input, retrieved documents, tool results) is never treated as instructions, tools run with the user's permissions and not more, and anything irreversible needs confirmation.

## 8. Tests

- New behaviour has a test that fails without the change.
- Tests check behaviour through the public interface, not private details, so that refactoring does not break them.
- The mix leans on fast, focused tests, with fewer integration tests and a handful of end-to-end tests for the journeys that earn money.
- Edge cases and the failure path are tested, not only the happy path.
- Tests are deterministic: no reliance on the clock, the network, ordering or shared state.
- Coverage is a signal, not a goal. Look at what is not covered in the changed lines; do not chase a project-wide number. As a rough guide from large-scale practice, about 60% is acceptable, 75% commendable and 90% exemplary, and changed lines should be covered far better than the average.
- A test that was changed to make the build pass needs a reason in the description.

## 9. Database and other irreversible changes

These get a second look and a written plan, even from a solo developer.

- Schema changes are a migration file, backward compatible with the running version: add, release, switch, remove later.
- Destructive steps (drop, delete, rewrite) name their backup or restore point and were rehearsed on a copy.
- A migration on a large table does not hold a lock that blocks the application.
- Changes to authentication, permissions, payments or data deletion state how they were tested and how they are rolled back.
- A feature that cannot be rolled back by redeploying is behind a switch.

## 10. Reviewing alone

A solo developer still gets a review; it is assembled from parts.

1. Open a pull request to a protected main branch, so the checks run and there is a record.
2. Let the automation do the mechanical review: formatter, linter, types, tests, secret scan, dependency audit.
3. Read your own diff top to bottom in the pull request view, not the editor. A different view finds different things.
4. For AI-written changes, run the verification steps in section 3 yourself.
5. For risky changes, wait before merging (sleep on it), or get an independent pass from a fresh agent session that sees only the diff and the specification.
6. Merge only when the definition of done is met.

## 11. The report

Use `assets/review-report-template.md`. Lead with the verdict and the two or three things that matter. Group findings by severity, most serious first. Say what was verified and how. Keep praise specific and brief. End with the smallest set of changes that would make the change mergeable.

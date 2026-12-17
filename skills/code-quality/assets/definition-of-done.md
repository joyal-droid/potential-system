# Definition of done

A change is done when all of these are true. It applies to every change, whoever or whatever wrote it.

1. **It was exercised.** The tests were run, or the flow was tried, and the evidence is in the pull request.
2. **It is tested.** New behaviour has a test that fails without the change. A bug fix has a regression test.
3. **The checks pass.** Formatter, linter, type checker and the full test suite, on a clean machine.
4. **It is clean.** No secrets, no debug output, no commented-out code, no TODO without a tracked issue.
5. **It fits the design.** No new service, data store, framework or third-party service without a decision record. Nothing from "Deliberately not built" without its trigger.
6. **The documents are still true.** Design, decision records and operating guide are updated in the same change if needed.
7. **It can be undone.** The way to roll back is known. Database changes work with the previous version of the code.
8. **It is small.** One purpose, reviewable in one sitting.

Add for this project:

- <!-- for example: every new endpoint checks permission for the specific object -->
- <!-- for example: any write that can be retried is idempotent -->

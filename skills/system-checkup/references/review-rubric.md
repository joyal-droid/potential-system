# Review rubric

Use this to check a design before delivering it, to review someone's design or plan, and to give a running system a checkup. It is built to catch both overbuilding and underbuilding.

## Contents

1. How to review
2. Severity
3. The ten dimensions
4. What breaks first
5. Checkup questions for a running system
6. Report format

## 1. How to review

1. **Establish the profile first.** Load, criticality, team and budget (`right-sizing.md`). Every judgment below is relative to it. If the profile is unknown, find it out before judging anything.
2. **Gather evidence.** Read the document, scan the repository, look at the configuration. Cite a file, a line or a number for each finding. A finding without evidence is a question, and should be asked as one.
3. **Judge independently.** Do not accept a claim because the document or another agent states it confidently (`principles.md`).
4. **Look for what is missing** as hard as for what is wrong.
5. **Be proportionate.** Review a prototype lightly and a payments system thoroughly.
6. **Say what is good.** Decisions worth keeping should be named so they survive the next change.

## 2. Severity

| Level | Meaning | Examples |
|---|---|---|
| **Blocker** | Likely to lose data, money or user trust, or to make the system impossible to operate. Fix before launch | No backups; money moved without idempotency; another tenant's data reachable |
| **Major** | Will cause real cost or pain within months | Kubernetes for a solo developer; no rollback; no index plan for the hot query |
| **Minor** | Worth fixing when convenient | Inconsistent naming; a missing alert on a secondary job |
| **Note** | An observation or option, no action required | A cheaper alternative to consider later |

Overbuilding findings are real findings, usually Major: they cost time and money now.

## 3. The ten dimensions

Score each from 1 (absent or wrong for this profile) to 4 (right for this profile, with evidence). A 4 for a prototype looks very different from a 4 for a regulated product.

| # | Dimension | Good looks like | Red flags |
|---|---|---|---|
| 1 | **Requirements** | Capabilities prioritised, non-goals stated, quality targets as numbers, assumptions listed | "Fast", "scalable", "secure" with no numbers; no non-goals |
| 2 | **Proportion** | Every heavyweight part is earned by a number or deferred with a trigger; the floor for the criticality is covered | Parts justified by "might need"; more deployables than developers; a paid product with no backups or staging |
| 3 | **Simplicity** | Few moving parts, one of each, mainstream choices the team knows | Two tools for one job; novel technology for a commodity need; layers that only pass requests along |
| 4 | **Data** | One source of truth per fact; constraints in the database; indexes match the hot queries; migrations planned; retention decided | Files in the database; dual writes; floating-point money; no plan for growth of the largest table |
| 5 | **Failure handling** | Timeouts, bounded retries and idempotency on external calls; a failure table; degraded modes | "What if this call fails?" has no answer; retries at every layer; work done inside the request that should be queued |
| 6 | **Recovery** | Backups automated and restored at least once; recovery targets stated and met by the design | Untested backups; a single machine with no standby and a 99.9% promise |
| 7 | **Security and privacy** | Proven authentication; per-object authorization; secrets managed; data classified; deletion path; regulations named | Home-made auth; tenant filter left to each query; secrets in the repository; personal data in logs |
| 8 | **Operability** | One-step deploy and rollback; errors and key metrics visible; alerts actionable; an operating guide | Manual deploys; no way to see errors; nobody would know it is down |
| 9 | **Cost** | A monthly range with drivers and a cap; pricing checked on a date | No estimate; per-request pricing at a scale where it explodes; free plans with catches carrying real data |
| 10 | **Delivery and quality** | A walking skeleton first; phases with exit criteria; tests and checks in the pipeline; decisions recorded | A big-bang plan; no tests on the money path; no record of why choices were made |

## 4. What breaks first

Run these five thought experiments against the design. Each should have an answer in the document.

1. **Ten times the users next month.** Which limit is hit first, how would we see it coming, and what is the next step on the ladder?
2. **The database server disappears right now.** How much data is lost, how long until service returns, who does what?
3. **The last deploy was bad.** How is it noticed and how long does rolling back take?
4. **The only developer is unreachable for two weeks.** Can someone else deploy, restore and pay the bills?
5. **The bill is ten times last month's.** What would cause that, and what would have warned us?

## 5. Checkup questions for a running system

Ask in plain words; skip what the repository, dashboards or the saved profile already answer.

- "About how many people use it each day now, and how has that changed in three months?"
- "What is the slowest or most fragile thing, in your experience?"
- "What went wrong since the last checkup, and how did you find out?"
- "What did hosting and services cost last month?"
- "How often do you deploy, and does deploying worry you?"
- "When did you last restore a backup?"
- "What is about to change: a launch, a big customer, a new feature, another developer?"

Then, for each row of the growth watchlist in the operating guide, compare the latest value with its threshold and give one of three verdicts: **act now**, **watch** (above about 60% of the threshold or rising fast), or **not yet**. Re-run the estimator with the current numbers; if the load tier changed, revisit the complexity budget.

## 6. Report format

Write `REVIEW.md` (or `CHECKUP-<date>.md`) with:

1. **Verdict in plain words**: one paragraph. Is this the right size of system for this project, and what are the one or two things that matter most?
2. **Profile used**: load, criticality, team, budget, and where each came from.
3. **Scorecard**: the ten dimensions with a score and one line of evidence each.
4. **Findings**, most severe first:

| # | Severity | Finding | Evidence | Why it matters | Recommendation | Effort |
|---|---|---|---|---|---|---|

5. **What to keep**: decisions that are right and should not be undone.
6. **Do now, do next, not yet**: a short ordered plan. "Not yet" is as important as the other two; it is where overbuilding is prevented.
7. **Questions** only the developer can answer.

Give effort as small (hours), medium (days) or large (weeks). Recommend the smallest change that removes the risk.

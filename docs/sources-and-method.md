# Sources and method

## Method

1. **Study.** Read the primary sources in full before writing anything (list below).
2. **Write independently.** Every reference guide is original text aimed at one reader: a developer with no system design background who has to make and live with the decisions. Sources are paraphrased and linked, never reproduced.
3. **Decide what the skills stand for.** Right-size on four axes; learn the codebase before advising; push back when a request breaks standard practice and then respect the owner's decision; leave a written record.
4. **Put the mechanical parts in programs.** Scanning, estimating, scaffolding, drawing, glossary building and checking are done the same way every time by code, not by the agent's judgment.
5. **Run it, look at the result, fix what is wrong.** See `training-report.md`.

## What each source contributed

| Source | Contribution |
|---|---|
| [ByteByteGo: System Design 101](https://github.com/ByteByteGoHq/system-design-101) and [bytebytego.com](https://bytebytego.com) | The breadth of topics a design must be able to draw on, and the checklist used for the coverage audit. Linked by title in `further-reading.md` |
| AWS and Azure Well-Architected frameworks | The pillars used for the review rubric: reliability, security, cost, operations, performance |
| Google SRE books | Service level objectives, error budgets, alerting on symptoms |
| Amazon Builders' Library | Timeouts, retries with backoff and jitter, idempotent APIs |
| Martin Fowler's site | Monolith first, the test pyramid, why internal quality is speed |
| "Choose Boring Technology" | Spending novelty only where the product is different |
| Shopify engineering | The modular monolith as a destination, not only a starting point |
| Stripe engineering | Idempotency keys |
| OWASP Top 10 (2025), NIST SP 800-63B | The security pass and the authentication guidance |
| DORA | The five delivery measures |
| The Twelve-Factor App, C4 model, architecture decision records | Configuration discipline, levels of diagrams, how decisions are recorded |
| Team Topologies | Team shape as the driver of decomposition |
| Google engineering practices, "Software Engineering at Google", SmartBear's study, Conventional Comments, trunk-based development | Code review method, size and pace limits, comment labels, branching |
| Writing on AI-generated code in 2026 | The burden of proof for agent-written changes |
| Provider pricing pages | The dated allowance snapshot |
| [Archify](https://github.com/tt-a1i/archify) | The approach of a typed model, quality gates and one self-contained page. The engine here is a separate implementation |

Full links are in `skills/system-design/references/further-reading.md`.

## Design of the map engine

| Question | Answer |
|---|---|
| Why our own engine? | So the skills need nothing but Python, and so the picture can be designed for newcomers: an isometric scene where each kind of part looks like what it is |
| What is the input? | One JSON model: areas, parts with plain-language text, connections, journeys, data, lifecycles, what was left out and when to add it |
| What keeps it honest? | A journey step must follow a connection that exists on the map. Part names are compared with the design document. The page must pass a self-test in a real browser |
| How is it laid out? | Each part gets a block of ground. Areas are slabs under their blocks. Connections leave and enter parts on one axis and travel along the streets between blocks, with parallel lanes; arrows are kept on the visible side of tall objects |
| Why is "live" optional? | The page is a static file so that it can be committed, attached and opened offline. The preview server adds reloading and health dots for people who want them |
| What it does not do | Free-form drawing, automatic layout tuning for very busy systems, or real traffic data |

## The newer guides: a source on every rule

Releases 1.1 and 1.2 added five guides: confirmed facts (`grounding.md`), decisions (`major-decisions.md`), provider checks (`provider-checks.md`), what to build first (`product-method.md`) and project memory (`project-memory.md`). They were written to a stricter standard than the guides above.

1. **Read first.** Fifty-two sources were read before any rule was written: official documentation, standards bodies and regulators, peer-reviewed research, and the original essays the usual advice traces back to.
2. **Record how much was read.** The ledger, [`sources.md`](../skills/system-design/references/sources.md), says for each source whether it was read in full, in part, or only as extracts such as an abstract.
3. **A source on every rule.** Each paragraph, list item and table row carries the ID of the source it comes from. Three other tags mark what is not a claim: how the skill works, a default the owner can change, and an invented example.
4. **Enforced.** `tools/check_sources.py` fails when a rule has no tag or names a source the ledger does not define. It runs with the other checks on every push.
5. **Leave out what has no source.** The ledger ends with what was left out for that reason.

The guides in the sections above are not held to this. They contain planning heuristics, such as the size limits of each tier, that came from the author's reading and judgment.

## What is deliberately not here

- No text or images from the studied sources.
- No scraped paid content.
- No dependency on any outside diagram tool.
- No telemetry, network calls or installs at run time, apart from the optional health checks you configure yourself.

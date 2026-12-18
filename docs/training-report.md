# How the skills were built, tested and corrected

"Training" here does not mean changing a model. A skill is instructions, reference guides and programs. This report records how those were studied for, built, run against test scenarios and corrected, and it says plainly what was not tested.

Dates: 17 and 18 December 2026. Built and first tested on Linux with Python 3.13 and headless Chrome, then run on GitHub's machines on Linux, Windows and macOS with Python 3.9 and 3.15 (section 6).

## 1. Study

| Source | How much | How it is used |
|---|---|---|
| ByteByteGo, System Design 101 | All 400 guides, read in full | Study only. Nothing copied or adapted (the licence forbids sharing adaptations). 104 guides are linked by title in `references/further-reading.md` |
| bytebytego.com public pages | The guides index, course catalogue and public sample chapters | Study only. Paid material was not used |
| Other engineering sources | More than 40: cloud well-architected frameworks, Google SRE and engineering practices, the Amazon Builders' Library, Fowler, OWASP Top 10 (2025), NIST 800-63B, DORA, Twelve-Factor, C4, Team Topologies, code-review research, writing on reviewing AI-generated code | Paraphrased into the reference guides, with 41 links |
| Provider pricing pages | 16 providers, read on 17 and 18 December 2026 | The dated allowance snapshot in `references/startup-stacks.md` |
| Archify | Its documentation, examples and command-line behaviour | Its approach informed the map engine, which was then written from scratch. No code is shared |

## 2. Coverage audit against the 400 guides

`tools/coverage_audit.py` maps each guide's title and tags to the reference that teaches the topic.

| Result | Guides |
|---|---|
| Mapped to a reference | 392 |
| Outside scope by category (tool and command cheat sheets) | 2 |
| Not mapped | 6 |

The six unmapped guides are career advice, a list of famous algorithms, language trivia, a list of standards, Web 3.0, and one on data serialisation formats (schema evolution is covered; that format is not named). They were left out on purpose.

A topic match is not proof of depth, so a second check looked for 130 specific concepts (consistent hashing, idempotency, outbox, isolation levels, circuit breakers, passkeys, row-level security and so on) in the reference text.

| Round | Concepts found | Missing |
|---|---|---|
| First run | 106 of 130 | 24 |
| After additions | 130 of 130 | 0 |

The 24 gaps were real: cross-site scripting and request forgery, denial-of-service protection and web application firewalls, role-based and attribute-based access, zero trust, envelope encryption, rate-limiting methods, load-balancing methods, two-phase commit, quorum and gossip, deadlocks and multi-version concurrency, inverted indexes, Bloom filters, erasure coding, ETL, GitOps, sidecars, front-end patterns, micro-frontends and the Model Context Protocol. Each now has a short plain-language passage that says when it matters at small scale, and 18 terms were added to the glossary.

Three errors noticed in the source material were deliberately not carried over (a mislabelled sign-in flow, password advice that stops at salting, and an unrealistic availability figure).

## 3. Automated tests

`python3 -m unittest discover -s tests` runs 83 tests in about twelve seconds.

| Area | What is checked |
|---|---|
| Capacity estimator | Hand-calculated figures; nine sizing scenarios including boundaries and cases set by live connections or by writes instead of users; small systems are told not to add capacity parts, large ones earn them; bad input is rejected |
| Scaffold | Document depth follows the profile for six profile combinations; decision records are numbered |
| Design checker | The untouched template fails; both worked examples pass; Kubernetes and a streaming platform at small size are flagged as overbuilding, and accepted when the owner recorded the choice; removed backup coverage is flagged as underbuilding; payments without reconciliation are flagged; a missing operating guide is an error; a large system is asked about autoscaling; a size that contradicts the estimate is flagged |
| Map engine | Both examples and the dense self-documentation map validate; a journey step between unconnected parts is refused; unknown references are errors; **no road crosses another part** in any of the three maps (geometric check of every segment); all 41 kinds draw; standalone pictures contain literal colours; generated Mermaid is well formed; a model is drafted correctly from a design document |
| Page | The page is self-contained; an invalid model stops the build; the real-browser self-test passes; embedded Markdown escapes HTML and drops unsafe link schemes |
| Portability | Output survives a console that is not UTF-8 (the Windows case, simulated everywhere); saved reports hold no paths of the build machine; generated files use the same line endings on every system and a document edited in place keeps its own; a folder name with spaces, `#` and `%` still opens in the browser; browsers are found where Windows and macOS install them; a browser that returns nothing is reported as skipped and not as a broken page; the committed examples match a fresh build byte for byte; the installer copies, replaces only its own folders, refuses anything else and falls back to copying when it cannot link |
| Repository | All nine skills validate; shared copies are identical; tier limits agree between the estimator, the map engine and the written table; no program opens secret files; scanners find the stack of a fixture repository without printing a planted secret |

## 4. End-to-end runs

The main skill was followed step by step, as written, on contrasting requests. These were run by the author of the skills in the same session, not by independent agents (see section 7).

| Run | Profile | Result |
|---|---|---|
| Acme Booking: clinic appointments with deposits | Small load, high stakes (health-related data), one developer, about 50 a month | Standard-depth design, five decision records, operating guide, map. Checker: 0 errors, 0 warnings, 1 accepted deviation |
| Trailbook: a hiking club's private site | Tiny, low stakes, one volunteer, zero budget | Lean design on free plans, two decision records, operating guide, map. Checker: 0 errors, 0 warnings |
| The skills themselves | 17 parts, 22 connections | The densest map; all gates pass |

Both designs and all three maps were opened and looked at. On the first, the journey player, the growth slider, a part panel, the data, states and document views were inspected, and the map was viewed in light and dark.

## 5. What broke, and what changed

| Found during | Problem | Change |
|---|---|---|
| Run 1 | Any card payment made a system "high stakes", inflating rigor for products that only use a hosted checkout | The rule now separates holding or moving money from charging through a provider; the latter adds payment-integrity items without raising criticality |
| Run 1 | High stakes implied high uptime even when only the data is sensitive | New rule: apply rigor where the harm is, and record a lower target as an accepted deviation |
| Run 1 | The essentials for high stakes did not fit the stated budget | The skill now says so plainly and names the options; pricing guidance now warns that point-in-time recovery is often a separate, larger charge |
| Run 1 | The checker warned about a gap the owner had already accepted | Recorded deviations are now acknowledged instead of repeated |
| Run 1 | Glossary rows did not match the words used in the document | Rows now show the word as it appears |
| Engine | Opening the document view from a link caused endless recursion. The first browser check did not catch it because it only loaded the default view | The browser gate now runs a self-test through every view, part, journey and the slider |
| Engine | Journey pictures were cluttered with overlapping labels | Journey pictures carry numbers only, and unrelated roads fade |
| Engine | Busy maps were a mesh of thick roads | Roads are drawn thinner above 16 connections |
| Run 2 | The model drafter did not recognise storage or helper functions | Hints added |
| Run 2 | The length rule counted the generated glossary | It no longer does |
| Run 2 | The checker flagged that the author's own draft never said how anyone is alerted | The draft was fixed; the check worked as intended |
| Outside validators | One skill's description contained a colon that broke YAML, so the standard installer silently listed five skills instead of six | Reworded; the repository validator now parses frontmatter properly and rejects this |
| Fixture scans | Compose-only projects were reported as having no containers; sign-in and email libraries were not detected | Fixed |
| Coverage audit | 24 concepts missing | Added (section 2) |
| First run on GitHub | The Python 3.9 job could not start: GitHub's newest Ubuntu image no longer offers 3.9. Python 3.11 and 3.13 passed | The checks name an image that still has 3.9, and now cover the oldest and the newest Python on three operating systems |
| Review before running on Windows | Output piped on Windows would stop on characters outside its legacy code page. The browser check built a wrong file address for Windows drives and for folder names containing `#`, used the profile of a browser the person might have open, and knew one Windows location for browsers. Documents edited in place lost Windows line endings. The build report stored absolute paths of the machine, and the page carried a build date it never showed, so two builds of the same input differed | All fixed, each with a test. Eleven of the 14 new tests fail on 1.0.0 |
| First run on Windows | 52 of 53 tests passed. The one failure was a test comparing two spellings of the same path | Paths are normalised |
| Review before running on macOS | A new test would have found the Mac's real browser instead of the stand-in it was looking for | The search locations are a named constant that the test replaces |
| The run on `main` | Five jobs passed. GitHub cancelled the sixth, macOS with Python 3.9, after 15 minutes without assigning it a machine, and that marked the run as failed. Its notice: capacity constraints for macOS arm64 machines | macOS moved to its own workflow, started on request. Its first use met the same shortage: the Python 3.9 job passed and the 3.15 job was cancelled after waiting 15 minutes. It now runs both Python versions in one job on one machine. A test keeps its commands the same as the main checks |

## 6. Outside validation

| Tool | Result |
|---|---|
| Claude Code `plugin validate` | Passed (one advisory: no listing icon) |
| The skill-creator's validator | All six skills valid |
| `npx skills add` (the Agent Skills installer) | Found and installed all six into a fresh project; installed programs ran from there |
| `install.py` | Installed into a temporary project; refused to overwrite a folder that was not one of these skills |
| Mermaid command-line renderer | The generated data-model and lifecycle diagrams in the example rendered without error |
| GitHub Actions, 18 December 2026 | One run on six machines: Ubuntu 24.04 with Python 3.9.25, Ubuntu 26.04 with 3.15.3, Windows Server 2025 with 3.9.13 and 3.15.3, macOS 26 on Apple silicon with 3.9.13 and 3.15.3. On each, all 53 tests then in the suite passed with none skipped, the six skills validated, the committed examples matched a fresh build byte for byte, and the three example maps passed their self-test in the machine's headless browser. The next run repeated this on Linux, Windows and macOS with 3.15; its macOS job with 3.9 never received a machine (section 5) |

## 7. What was not tested

- **Independent runs.** Fifteen evaluation cases are written under `skills/*/evals/` (pushing back on a heavy stack, holding the line on backups, zero budget, designing from an existing codebase, "just decide", reviewing a risky change and others). They have not been run by fresh agents without knowledge of how the skills were written. Until they are, treat the behaviour claims as the author's own testing. They can be run with `claude plugin eval` from a skill's folder; those are billed model runs.
- **Triggering.** Whether agents choose the right skill for varied phrasings was not measured.
- **Other agents.** The skills follow the Agent Skills format and were installed with its standard tool, but were only exercised in one agent.
- **Python versions.** Run on 3.9, 3.11, 3.12, 3.13 and 3.15. The checks on GitHub cover the two ends, 3.9 and 3.15; the versions between were run here on Linux only, and 3.10 and 3.14 not at all.
- **Browsers.** The page was exercised in the headless Chrome-family browser of each test machine. Which of Chrome or Edge a Windows machine used was not recorded. Firefox and Safari were not tried, and nobody has yet clicked through the page by hand on Windows or macOS.
- **Windows and macOS.** The programs and their tests ran on GitHub's Windows and macOS machines (section 6). macOS is now checked on request, not on every push. A hosted machine is also not the same as a person's computer: an agent driving the programs through PowerShell, a Windows set to a non-Western language, and paths longer than Windows' usual 260 characters are untried.
- **The size limits.** The tier limits and triggers are conservative heuristics drawn from the study, not measurements.
- **Real users.** Nobody outside this session has used the skills yet.

## 8. Re-running

```bash
make check                                              # tests, skill validation, shared-file sync, examples match a fresh build
make examples                                           # rebuild the three maps through all gates
python3 tools/build_examples.py --check                 # the same comparison without make (Windows: python or py)
python3 tools/coverage_audit.py /path/to/system-design-101 --list-unmapped
```

## Release 1.1: the decision and product skills

**Research before writing.** Forty-five sources were read before any rule was written. Twenty-eight were read in full, seven in part and ten only as extracts; the ledger in `skills/system-design/references/sources.md` says which.

**Checks.** `python3 tools/check_sources.py` reports 45 sources, 4 guides and 222 rules, with none unsourced. The test suite grew from 54 to 83 tests and passes on Python 3.9, 3.11, 3.12 and 3.13. The new tests include the failing cases: a cited line that does not exist, quoted words that are not in the file, a figure with no evidence, a record with one option, a brief that cuts nothing, a rule with no source.

**A trial run.** The two new skills were run end to end once before release. The run changed them in four ways:

- The rules written for coding agents assumed a written design existed. They now have a form for a project that has none.
- A decision record had nowhere to put the adviser's recommendation apart from the owner's decision. It now has a section for each.
- Neither skill said what to do when the person cannot answer its questions. Both now say: write from what you have, answer nothing on the person's behalf, and list what depends on each open question.
- Three facts taken from web pages said slightly more than the pages did, and the evidence checker could not see it. Re-opening each page found them. The guide now makes that re-reading a step.

**A defect found by the new tests.** With the softer setting, a figure with no label was reported at a level the summary did not count. Fixed.

**Not done.** The 21 evaluation cases have not been run by independent agents. Design documents from `system-design` are not yet held to the evidence checker. The older guides do not carry a source on each rule.

## Release 1.2: project memory

**Research before writing.** Seven more sources were read: the Claude Code documentation on instruction files, hooks, skills and cloud sessions, the Cursor and Codex documentation on `AGENTS.md`, and Anthropic's guidance on memory for agents. The list now has 52 sources.

**Made with the skills.** The feature was scoped with the product-shaping skill (`docs/product/PRODUCT.md`), its one hard-to-undo choice was recorded with the decision-advisor skill (`docs/decisions/`, record 0003), and both documents pass their checks, including the check that every fact points at evidence.

**Checks.** `python3 tools/check_sources.py` reports 52 sources, 5 guides and 266 rules, with none unsourced. The suite has 95 tests. The new ones connect a scratch project that already has an `AGENTS.md`, a `CLAUDE.md` and a settings file and confirm that nothing in them is lost, that connecting twice changes nothing, that the session-start command is silent when the summary is current and speaks when it is not, that standing instructions are never cut, and that a secret in the memory fails the check.

**This repository is connected.** Its own `AGENTS.md` carries the working agreement and the memory summary, and a test fails if that summary goes out of date.

**A defect found on macOS.** The first run of the checks on macOS failed three tests: a project in a temporary folder, which macOS reaches through a link, was not recognised as containing the skill. Linux and Windows passed. Fixed in 1.2.1, with a test that reproduces it on any system that allows links.

**Not done.** No agent has yet been observed starting a fresh session from this memory; the product brief lists that as its first assumption, with the test. The 24 evaluation cases have not been run by independent agents.

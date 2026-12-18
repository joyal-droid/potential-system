# Sources

Every rule in the guides listed below comes from a source on this page, and
carries that source's ID in square brackets, for example `[G1]` or `[D1, D6]`.
A check (`tools/check_sources.py` in the repository) fails when a paragraph,
list item or table row in those guides has no tag.

Guides held to this standard: `grounding.md`, `major-decisions.md`,
`provider-checks.md`, in the product-shaping skill `product-method.md`, and in
the project-memory skill `project-memory.md`.

## How to read this page

Three tags are not sources:

- `[mechanics]` marks how the skill works (a file name, a command, a table
  layout). It claims nothing about the world.
- `[setting]` marks a default the project owner can change. The settings are
  listed at the end of this page with the reason for each default.
- `[example]` marks an invented illustration.

Each source says how much of it was read:

- **Full**: the whole page or document was read.
- **Part**: part was read; the entry says which part.
- **Extracts**: only passages quoted by a search engine or by other
  publications were read. For a paper this usually means its abstract.

All sources were read on 17 and 18 December 2026. Pages change: before you
lean on one for something that matters, open it and check that it still says
what is recorded here.

## Contents

- [G: saying only what is confirmed](#g-saying-only-what-is-confirmed)
- [D: making decisions](#d-making-decisions)
- [P: deciding what to build first](#p-deciding-what-to-build-first)
- [C: working with coding agents](#c-working-with-coding-agents)
- [V: checking a provider](#v-checking-a-provider)
- [T: technical choices](#t-technical-choices)
- [M: memory that lasts between sessions](#m-memory-that-lasts-between-sessions)
- [Left out for want of a source](#left-out-for-want-of-a-source)
- [Settings](#settings)

## G: saying only what is confirmed

### G1 Reduce hallucinations
- By: Anthropic, official documentation
- Address: https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations
- Read: Full
- Gives: let the model say it does not know; ground answers in word-for-word quotes; cite a quote for each claim and withdraw a claim that has none; restrict answers to the material provided; the techniques reduce invented answers and do not remove them.

### G2 Chain-of-Verification Reduces Hallucination in Large Language Models
- By: Dhuliawala and others (Meta AI), Findings of ACL 2024
- Address: https://arxiv.org/abs/2309.11495
- Read: Extracts (abstract)
- Gives: draft an answer, plan questions that would check it, answer those questions independently of the draft, then write the final answer.

### G3 We Have a Package for You! A Comprehensive Analysis of Package Hallucinations by Code Generating LLMs
- By: Spracklen and others, USENIX Security 2025
- Address: https://arxiv.org/abs/2406.10279
- Read: Extracts (abstract and passages)
- Gives: across 16 models and 576,000 code samples, at least 5.2% of the packages recommended by commercial models and 21.7% by open-source models did not exist; 205,474 distinct invented names.

### G4 Towards Understanding Sycophancy in Language Models
- By: Sharma and others (Anthropic), 2023
- Address: https://arxiv.org/abs/2310.13548
- Read: Extracts (abstract)
- Gives: assistants tend to agree with the person they are talking to, including when the person is wrong.

### G5 Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile (NIST AI 600-1)
- By: US National Institute of Standards and Technology, July 2024
- Address: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf
- Read: Part (section 2.2 on confabulation and part of the action tables)
- Gives: confabulation is the confident presentation of wrong or invented content; review and verify sources and citations in generated output; record where content came from.

### G6 LLM09:2025 Misinformation
- By: OWASP Gen AI Security Project, Top 10 for LLM Applications 2025
- Address: https://genai.owasp.org/llmrisk/llm09/
- Read: Full
- Gives: over-reliance on unchecked output is a risk in itself; generated code can name libraries that do not exist; cross-check output against trusted sources and keep a person overseeing it; tell users what the system cannot be trusted for.

### G7 Intelligence Community Directive 203, Analytic Standards
- By: US Office of the Director of National Intelligence, 2 January 2015
- Address: https://www.dni.gov/files/documents/ICD/ICD-203.pdf
- Read: Full
- Gives: describe the quality of each source (accuracy, completeness, age, access, bias); keep information separate from assumptions and from judgments; state an assumption when it is central or fills a gap, and say what would change if it were wrong; express uncertainty and its cause; weigh alternatives.

### G8 Evaluating Verifiability in Generative Search Engines
- By: Liu, Zhang and Liang (Stanford), Findings of EMNLP 2023
- Address: https://arxiv.org/abs/2304.09848
- Read: Extracts (abstract and passages)
- Gives: in an audit of four AI search products, 51.5% of generated sentences were fully supported by their citations and 74.5% of citations supported their sentence.

## D: making decisions

### D1 Letters to shareholders for 2015 and 2016
- By: Jeff Bezos, Amazon
- Address: https://www.aboutamazon.com/md/news/company-news/2016-letter-to-shareholders
- Read: Full (the 2016 letter on Amazon's site; the 2015 letter through a copy of the original)
- Gives: decisions that are consequential and nearly impossible to reverse deserve a slow, careful process; reversible ones should be made quickly by a person or a small group; using the heavy process for everything makes an organisation slow; decide with most of the information rather than all of it; disagree and commit; raise real misalignment early.

### D2 Performing a Project Premortem
- By: Gary Klein, Harvard Business Review, September 2007
- Address: https://hbr.org/2007/09/performing-a-project-premortem
- Read: Part (the opening; the rest is behind a paywall)
- Gives: before starting, imagine the plan has already failed and list plausible reasons; this makes it safe to voice doubts while the plan can still change.

### D3 Lean Software Development: An Agile Toolkit, chapter 3
- By: Mary and Tom Poppendieck, 2003; with a caution by Rebecca Wirfs-Brock, 2011
- Address: https://wirfs-brock.com/rebecca/blog/2011/01/18/agile-architecture-myths-2-architecture-decisions-should-be-made-at-the-last-responsible-moment/
- Read: Extracts
- Gives: the last responsible moment is the point after which not deciding removes an important option; deciding too late is a danger as well.

### D4 Before You Make That Big Decision
- By: Kahneman, Lovallo and Sibony, Harvard Business Review, June 2011
- Address: https://pubmed.ncbi.nlm.nih.gov/21714386/
- Read: Part (abstract and an academic summary of the twelve questions)
- Gives: questions for checking a recommendation before accepting it, among them: could the people recommending it be motivated to err; were dissenting views heard; were credible alternatives considered; where did the numbers come from; is the base case too optimistic; is the worst case bad enough.

### D5 Decision Quality
- By: Spetzler, Winter and Meyer, Wiley 2016, chapter 2
- Address: https://www.oreilly.com/library/view/decision-quality/9781119144670/c02.xhtml
- Read: Extracts (publisher's preview)
- Gives: six requirements of a good decision (a useful frame, real alternatives, relevant and reliable information, clear values and trade-offs, sound reasoning, commitment to act); a decision is as good as its weakest requirement; a good decision and a good outcome are different things.

### D6 Yagni
- By: Martin Fowler, 26 May 2015
- Address: https://www.martinfowler.com/bliki/Yagni.html
- Read: Full
- Gives: building a capability before it is needed costs four ways (building it, delaying other work, carrying it, repairing it when the guess was wrong); the rule does not apply to work that keeps the code easy to change.

### D7 Who Needs an Architect?
- By: Martin Fowler, IEEE Software, July 2003
- Address: https://martinfowler.com/ieeeSoftware/whoNeedsArchitect.pdf
- Read: Full
- Gives: architecture is the set of decisions that are hard to change; a good way to handle one is to find a way to make it easy to change.

### D8 Documenting Architecture Decisions
- By: Michael Nygard, 15 November 2011
- Address: https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions
- Read: Full
- Gives: record decisions that affect structure, dependencies, interfaces or qualities such as speed and safety; a short numbered record with context, decision, status and consequences; a replaced record is kept and marked superseded; without the reasoning, a newcomer can only accept or reverse a decision blindly.

### D9 Choose Boring Technology
- By: Dan McKinley
- Address: https://mcfunley.com/choose-boring-technology
- Read: Part (read in an earlier pass, from which one point was recorded)
- Gives: a team can afford only a few unfamiliar technologies at once.

## P: deciding what to build first

### P1 YC's Essential Startup Advice
- By: Y Combinator (Geoff Ralston and Michael Seibel), 2017
- Address: https://www.ycombinator.com/blog/ycs-essential-startup-advice/
- Read: Full
- Gives: launch early; a small number of customers who love the product beats many who merely like it; do things that do not scale; a quick solution that covers most of the need is usually better than a complete one later; watch one or two measures; be wary of long negotiated deals with large customers.

### P2 Do Things that Don't Scale
- By: Paul Graham, July 2013
- Address: https://paulgraham.com/ds.html
- Read: Full
- Gives: recruit first users by hand; start with a deliberately narrow market; for a business product, pick a single user, act as their consultant and build what they need; do by hand what you will automate later.

### P3 Assumption Testing
- By: Teresa Torres, Product Talk, 2023
- Address: https://www.producttalk.org/assumption-testing/
- Read: Full
- Gives: an idea rests on assumptions of five kinds (desirability, viability, feasibility, usability, ethical); test the ones that are most important and have the least evidence; test an assumption, not the whole idea; set the pass mark before running the test.

### P4 Shape Up
- By: Ryan Singer, Basecamp, 2019
- Address: https://basecamp.com/shapeup/3.5-chapter-14
- Read: Part (chapter 14 in full; other chapters as extracts)
- Gives: fix the time you are willing to spend and let the scope vary; compare with what users have now, not with an ideal; separate must-haves from nice-to-haves and cut the second kind; stop a project that overruns its time rather than extending it by default.

### P5 Product Risk Taxonomies
- By: Marty Cagan, Silicon Valley Product Group, 10 July 2023
- Address: https://svpg.com/product-risk-taxonomies
- Read: Full
- Gives: four risks to settle before building (will they choose it, can they use it, can we build it, does it work for the business).

### P6 The Mom Test
- By: Rob Fitzpatrick, 2013
- Address: none (a book; not read)
- Read: Extracts (its three rules as quoted by many summaries)
- Gives: ask customers about their life and about specific past events, not about your idea or what they would do; compliments and promises are not evidence; a commitment of time, reputation or money is.

### P7 RICE: Simple prioritization for product managers
- By: Sean McBride, Intercom, 5 January 2018
- Address: https://www.intercom.com/blog/rice-simple-prioritization-for-product-managers/
- Read: Full
- Gives: score an item by reach, impact and confidence divided by effort; the author says the score informs a choice and does not make it.

### P8 How to Measure Product-Market Fit
- By: First Round Review (Rahul Vohra on Sean Ellis's survey), 2024
- Address: https://review.firstround.com/how-to-measure-product-market-fit/
- Read: Full
- Gives: ask users how they would feel if they could no longer use the product; Ellis's benchmark is 40% answering "very disappointed".

### P9 The Minimum Viable Product: a primer
- By: Eric Ries, 2015
- Address: https://medium.com/galleys/the-minimum-viable-product-a-primer-3d9a76dd5213
- Read: Full
- Gives: a minimum viable product is the version that yields the most learning about customers for the least effort.

### P10 A Framework for Finding a Design Partner
- By: Seema Amble and Jennifer Li, Andreessen Horowitz, 14 September 2022
- Address: https://a16z.com/a-framework-for-finding-a-design-partner/
- Read: Full
- Gives: judge an early customer by whether they represent the wider market, need the product urgently and have the capacity to work with you; warning signs of a poor fit; compare each request with what other customers say; a written agreement on the feedback period; five to ten partners as a starting point.

### P11 Inside Sierra's Design Partner Strategy
- By: First Round Review, interview with Logan Randolph, 23 September 2025
- Address: https://review.firstround.com/sierra-design-partnership/
- Read: Full (one company's account, used as a case and not as a general rule)
- Gives: ask early customers to pay, commit time and name the people responsible; a fixed period; one measurable goal shared with each customer, used to accept or decline requests; success defined as live use by a set date.

## C: working with coding agents

### C1 Best practices for Claude Code
- By: Anthropic, official documentation
- Address: https://code.claude.com/docs/en/best-practices
- Read: Full
- Gives: give the agent a way to check its own work (a test or command that passes or fails); ask for evidence, the command and its output; an instruction file is advice the agent usually follows, and a rule that must hold every time needs enforcement (permission rules, hooks, required checks); keep instruction files short and plainly worded; have a fresh reviewer check work against the specification.

### C2 AGENTS.md
- By: the AGENTS.md project (Agentic AI Foundation)
- Address: https://agents.md/
- Read: Full
- Gives: a plain file of instructions for coding agents, read by many tools; the closest file to the code being edited applies; what the person asks in the conversation takes precedence.

### C3 Building effective agents
- By: Anthropic (Erik S. and Barry Zhang), 19 December 2024
- Address: https://www.anthropic.com/engineering/building-effective-agents
- Read: Full
- Gives: use the simplest design that works and add complexity only when it measurably helps, which may mean no agent at all; fixed workflows suit well-defined tasks; agents trade cost and speed for flexibility and can compound errors; check progress against real results at each step; pause for a person at checkpoints; set stopping conditions.

### C4 LLM06:2025 Excessive Agency
- By: OWASP Gen AI Security Project, Top 10 for LLM Applications 2025
- Address: https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
- Read: Full
- Gives: damage follows when a model that can act is given more tools, permissions or autonomy than the task needs; a person should approve high-impact actions before they happen; enforce permissions in the systems themselves, not through the model's judgment.

### C5 Do Users Write More Insecure Code with AI Assistants?
- By: Perry, Srivastava, Kumar and Boneh (Stanford), ACM CCS 2023
- Address: https://arxiv.org/abs/2211.03622
- Read: Extracts (abstract and passages)
- Gives: in a study of 47 people, those with an AI assistant wrote less secure code and were more likely to believe their code was secure; those who trusted the assistant less did better.

## V: checking a provider

### V1 Supply chain security guidance: the 12 principles
- By: UK National Cyber Security Centre
- Address: https://www.ncsc.gov.uk/collection/supply-chain-security
- Read: Part (principles 1 to 9)
- Gives: know what you are trusting a supplier with and how much it matters; know who your suppliers are; make the checks proportionate to the risk; state your security needs and put them in the contract; plan for incidents with the supplier.

### V2 Secure by Demand Guide
- By: US Cybersecurity and Infrastructure Security Agency with the FBI, August 2024
- Address: https://www.ic3.gov/CSA/2024/240806.pdf
- Read: Full
- Gives: questions a buyer should put to a software supplier (how sign-in is protected, how vulnerabilities are reported and fixed, what security logs the customer gets, what the product is built from), asked before buying and again at renewal.

### V3 Scams and Your Small Business
- By: US Federal Trade Commission, 2023
- Address: https://www.ftc.gov/business-guidance/resources/scams-your-small-business-guide-business
- Read: Full
- Gives: scammers pretend to be someone you trust, create urgency, use intimidation and ask for payment that is hard to trace or reverse; check a company before paying by searching its name with the words "scam" and "complaint"; verify invoices and payment changes through a contact you already had.

### V4 Cybersecurity for Small Business: Vendor Security
- By: US Federal Trade Commission
- Address: https://www.ftc.gov/business-guidance/small-businesses/cybersecurity/vendor-security
- Read: Extracts
- Gives: put security terms in the contract, verify that the vendor follows them, and give a vendor only the access it needs.

### V5 Status of applications of payment aggregators under the Payment and Settlement Systems Act, 2007
- By: Reserve Bank of India; list updated fortnightly, with a press release of 15 February 2023
- Address: https://rbi.org.in/Scripts/bs_viewcontent.aspx?Id=4236
- Read: Full
- Gives: an example of a regulator's public register: tables of payment companies that may operate and of those that may not; an authorisation granted in principle is not a full one; the regulator advises dealing only with authorised companies.

### V6 Company and LLP master data
- By: Ministry of Corporate Affairs, India
- Address: https://www.mca.gov.in/MinistryV2/aboutmasterdata.html
- Read: Full
- Gives: anyone can look up a registered company or partnership by name or number and see its registration details, charges and signatories.

### V7 Search Taxpayer by GSTIN
- By: GST Portal, India
- Address: https://tutorial.gst.gov.in/userguide/taxpayersdashboard/Search_Taxpayer_manual.htm
- Read: Full
- Gives: anyone can look up a tax registration number without signing in and see the legal name, trade name, registration date, place of business, cancellation date if any, and whether returns are being filed.

### V8 Explaining the 3 faces of SOC
- By: James Bourke, Journal of Accountancy (AICPA), 13 June 2016
- Address: https://www.journalofaccountancy.com/newsletters/2016/jun/3-face-of-soc/
- Read: Full
- Gives: a SOC 2 report is an independent accountant's examination of a service company's controls; type 1 covers their design on one date; type 2 covers whether they worked over a period and describes the tests; the customer remains responsible for its own data.

### V9 Empanelment of cloud service offerings
- By: Ministry of Electronics and Information Technology, India, as described on providers' compliance pages
- Address: https://aws.amazon.com/compliance/MeitY/
- Read: Extracts
- Gives: cloud services offered to Indian government bodies are audited and listed by the ministry.

### V10 Managing technical lock-in in the cloud
- By: UK Government Digital Service and Central Digital and Data Office, 2019, updated 3 September 2026
- Address: https://www.gov.uk/guidance/managing-technical-lock-in-in-the-cloud
- Read: Full
- Gives: lock-in means switching is slow, hard and disproportionately expensive; it can be worth accepting when the service gives a lot of value; when leaving would be very hard, think through when and why you would leave and what it would cost; prefer open formats so data can be exported; watch for leaving-costs growing; guarding against lock-in has a cost too.

## T: technical choices

### T1 SaaS Lens, AWS Well-Architected Framework
- By: Amazon Web Services
- Address: https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/tenant-isolation.html
- Read: Part (the tenant isolation page in full; the page on the three models as extracts)
- Gives: every product serving several customers must keep each customer's data out of reach of the others whatever design it uses; separate resources for each customer isolate best and cost most; shared tables separated by row-level rules cost least; mixtures are common.

### T2 Manage service quotas and constraints, AWS Well-Architected Framework
- By: Amazon Web Services
- Address: https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/manage-service-quotas-and-constraints.html
- Read: Full
- Gives: every service limits how much you can use and how fast you can call it; know those limits for each service you depend on, including third-party and software-as-a-service products; some limits can be raised on request and some are fixed and must be designed around.

## M: memory that lasts between sessions

### W1 Code Signing
- By: Electron project (OpenJS Foundation), documentation, read 19 December 2026
- Address: https://www.electronjs.org/docs/latest/tutorial/code-signing
- Read: Part
- Gives: an app that is packaged and distributed should be code signed; on macOS a missing or inconsistent signature can make the keychain ask again after every update

### W2 Distribution Overview
- By: Electron project (OpenJS Foundation), documentation, read 19 December 2026
- Address: https://electronjs.org/docs/latest/tutorial/distribution-overview
- Read: Part
- Gives: code signing certifies that an app was created by its publisher and avoids the operating system's security checks; an auto-updater delivers updates without a manual download

### W3 Notarizing macOS software before distribution
- By: Apple, developer documentation, read 19 December 2026
- Address: https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution
- Read: Full
- Gives: software distributed with Developer ID must be notarized to run from macOS 10.15; notarization is an automated check for malicious components and is not App Review

### W4 SmartScreen reputation for Windows app developers
- By: Microsoft, Microsoft Learn, read 18 December 2026
- Address: https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation
- Read: Full
- Gives: an unsigned app gets a warning the user must click past and policy can block it; a signed app is flagged until reputation accumulates; extended-validation certificates no longer bypass this

### W5 Exporting projects
- By: Godot Engine contributors, documentation, read 19 December 2026 from its source file tutorials/export/exporting_projects.rst in github.com/godotengine/godot-docs
- Address: https://docs.godotengine.org/en/stable/tutorials/export/exporting_projects.html
- Read: Full
- Gives: export templates must be installed to export; export can be run from the command line; confidential export options such as passwords and encryption keys are kept in their own file, which should generally not be committed or shared

### W6 Version control systems
- By: Godot Engine contributors, documentation, read 19 December 2026 from its source file tutorials/best_practices/version_control_systems.rst in github.com/godotengine/godot-docs
- Address: https://docs.godotengine.org/en/stable/tutorials/best_practices/version_control_systems.html
- Read: Full
- Gives: the engine's cache folder is generated data to leave out of version control; a large-file store should be set up before files are committed; in versions 3.x and 4.0 the export presets file may hold credentials

### W7 Best practices for profiling game performance
- By: Unity Technologies, 2026
- Address: https://unity.com/how-to/best-practices-for-profiling-game-performance
- Read: Part
- Gives: use frame time in milliseconds, not frames per second; 30 fps leaves 33.33 ms and 60 fps leaves 16.66 ms per frame; a single frame over budget causes a hitch during gameplay; menus and loading may exceed it

### M1 How Claude remembers your project
- By: Anthropic, Claude Code documentation
- Address: https://code.claude.com/docs/en/memory.md
- Read: Full
- Gives: every session starts with an empty context; a project instruction file is read at the start of each session and is advice, not enforcement; keep it to what must hold in every session, concrete, and under 200 lines; the root file is read again after a long conversation is compacted, and an instruction given only in conversation is lost; AGENTS.md is read when there is no CLAUDE.md, and otherwise through an import; the tool's own notes use a short index loaded every session, with detail in topic files read on demand, each dated, and stale entries merged or dropped.

### M2 Hooks reference
- By: Anthropic, Claude Code documentation
- Address: https://code.claude.com/docs/en/hooks.md
- Read: Part (about the first third)
- Gives: a command can be set to run at fixed points such as the start of a session; what a session-start command prints is added to the agent's context, up to 10,000 characters; such commands are set in a project settings file that can be committed; a command can also block a tool call.

### M3 Effective context engineering for AI agents
- By: Anthropic Applied AI team, 29 September 2025
- Address: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Read: Full
- Gives: what a model can attend to is limited and its recall falls as the context grows; load the smallest set of high-value information; keep light references such as file paths and fetch the detail when it is needed; for long work, have the agent write notes to files outside its context and read them back later.

### M4 Extend Claude with skills
- By: Anthropic, Claude Code documentation
- Address: https://code.claude.com/docs/en/skills.md
- Read: Part (most of the page)
- Gives: skills in a project's `.claude/skills` folder load for that project; only each skill's name and description are always in context, and its body loads when it is used; always-on facts belong in the instruction file and procedures in skills.

### M5 Claude Code on the web
- By: Anthropic, Claude Code documentation
- Address: https://code.claude.com/docs/en/claude-code-on-the-web.md
- Read: Extracts
- Gives: a cloud session starts from a fresh copy of the repository; what is committed there (the instruction file, project settings with their hooks, project skills) is available, and what exists only on a person's own machine is not.

### M6 Rules
- By: Cursor documentation
- Address: https://cursor.com/help/customization/rules
- Read: Extracts
- Gives: Cursor picks up an AGENTS.md file in the project root automatically, and reads a CLAUDE.md file the same way.

### M7 Custom instructions with AGENTS.md
- By: OpenAI, Codex documentation
- Address: https://developers.openai.com/codex/guides/agents-md
- Read: Extracts
- Gives: Codex reads AGENTS.md files before doing any work, from the project root down to the working folder, and stops adding files once their combined size reaches a limit, 32 KiB by default.

## Left out for want of a source

- A figure for how much a premortem improves foresight. It is widely quoted, and could not be confirmed in the article itself.
- Any money or time threshold that makes a decision "major". No source gives one that fits every project, so the threshold is a project setting.
- A formula that turns options into a single score and picks the winner. The decision sources describe questions and requirements, and none supplies such a formula. [P7] is offered for ordering a list of work, with its author's warning.
- A list of providers that can be trusted. Trust is checked on the day against official registers, and never recalled.
- Pricing, launch timing and hiring. These were outside what was asked for.

## Settings

| Setting | Default | Why this default |
|---|---|---|
| What to do with a fact that cannot be confirmed | Refuse to state it | The cautious choice: a value that is left out cannot be acted on by mistake, and [G1] advises letting a model say that it does not know. The softer choice, stating it with a label, is one line in the project profile. |
| When an agent must stop and ask | Only when the choice is hard or costly to undo | In line with [D1] and [C4]: slow down for what is hard to reverse, and have a person approve a high-impact action. |
| How long the generated memory summary may be | 60 lines | Leaves room for the working agreement inside the 200-line target of [M1]. |
| How old a checked fact may be | 90 days | A round figure, not a finding. Prices and plan limits can change sooner: check them on the day. |

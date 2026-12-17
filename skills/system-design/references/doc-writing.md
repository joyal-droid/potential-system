# Writing the design document

The document has three readers: a developer who may be new to system design, the person who maintains the system a year from now, and the coding agents that will implement it. Write for the first; the other two are then served as well.

## Contents

1. Rules for the prose
2. Depth
3. Section by section
4. Decision records
5. Accepted deviations
6. The operating guide
7. Keeping it alive
8. Before delivering

## 1. Rules for the prose

- **Plain words first.** Say what a thing does before naming it: "a second copy of the database that takes over if the first fails (a standby)". The glossary script adds definitions for the terms used, so do not interrupt every sentence, but never let a decision depend on an unexplained term.
- **Every number has a unit and a source**: from the estimate, from the developer, or an assumption with its ID.
- **Every decision has a reason tied to this project**: a requirement, a constraint, the team, the sizing profile. "Industry standard" and "scalable" are not reasons.
- **Name alternatives honestly**, including the simpler one. If the simpler option would also work, that is usually the decision.
- **Be specific to this system.** A sentence that could appear unchanged in any design document should be cut.
- **State what is not being built**, and when it would be.
- **Use the same name for the same thing** everywhere: text, tables and the system map.
- **Short sentences, active voice, no filler.** Tables for comparisons, numbered lists for sequences, paragraphs for reasoning.
- **Say what you do not know.** An open question with an owner is better than a confident guess.

## 2. Depth

Depth follows the sizing profile (`right-sizing.md`): lean, standard or deep. `scripts/scaffold.py` removes the sections a lean document does not need. Resist padding: a lean document that is complete beats a deep one that is generic. If a section has nothing specific to say at this size, say so in one line.

## 3. Section by section

**Summary.** The "in plain words" paragraph is for someone with no engineering background: what the system does, its few moving parts in everyday terms, what it deliberately lacks so far, and roughly what it costs. Then the key-decisions table.

> In plain words: Acme Booking is one web application and one database, both rented from providers who keep them running. Clinics list their free appointments; patients pick one and pay a deposit through a payment company, so we never see card numbers. There is no separate search system, cache or mobile app yet; the document says what would make each one worth adding. It should cost about 30 a month until there are several thousand bookings a day.

**Requirements.** Capabilities with priorities, quality targets with numbers and the plain-language answer behind each, constraints, and the assumptions table. An assumption that could flip a key decision is repeated in the risks.

**Sizing.** The estimator's tables, the three-axis profile with what each axis drives here, and the complexity budget: built now, deliberately not built (with the cheaper option and a measurable trigger), and the floor checklist for this criticality with how each item is covered.

**Architecture overview.** Name the style and why it fits. The system map, then one row per component: its single responsibility, what data it owns, what it depends on.

**Technology stack.** One row per layer actually used.

| | Example |
|---|---|
| Weak row | Database: PostgreSQL. Why: popular and scalable. Alternatives: MongoDB. Revisit: later |
| Strong row | Database: PostgreSQL on the platform's managed service. Why: bookings need transactions and a uniqueness rule per slot; the developer knows SQL; backups and failover are a setting. Alternatives: a document database (no transactional slot guarantee without extra work), SQLite on one server (no standby, which the 99.9% target needs). Revisit when: the bookings table passes about 200 GB or writes exceed about 200 a second at peak |

**Data design.** Entities and relationships, where each kind of data lives and why, the keys and the indexes the hot queries need, which data must be strictly consistent, retention and deletion, and how the schema will change safely.

**Interfaces.** The style, authentication, versioning, pagination, idempotency, limits, and the dozen endpoints or events that matter. Not a full specification.

**Key flows.** Two to four flows, each with its numbered picture from the system map, the same numbered steps in plain language, and what happens when each external call fails.

**Scalability, reliability, security, operations.** Each sized to the profile: the scaling ladder with triggers, objectives and the failure table, the authentication and authorization model with data classes and top threats, the pipeline and what is monitored.

**Cost.** A monthly range at launch and at the horizon, the three main drivers, the levers, and the date prices were checked.

**Delivery plan.** Phases, starting with a walking skeleton: the thinnest version of one flow working end to end in production. Each phase has exit criteria.

**Risks and open questions.** The top risks with a mitigation or next step, then questions only the developer or a measurement can answer.

**Next steps.** Five to eight concrete actions for the first week or two, in order.

## 4. Decision records

Write a record for each decision that would be expensive to reverse or that someone will later question: the architecture style, the primary data store, the hosting platform, the authentication approach, the tenancy model, any deviation from the defaults in these references.

- Create them with `scripts/scaffold.py adr --dir <design-dir> --title "..."`.
- Title as a decision: "Use a modular monolith", "Charge through hosted checkout".
- Context, the decision in one or two active sentences, the options weighed, the consequences good and bad, and the trigger to revisit.
- One or two pages at most. Numbered, never renumbered.
- A reversed decision is not edited away: mark the old record superseded and link the new one.

## 5. Accepted deviations

When the developer overrules a recommendation (`principles.md`), record it in the design's risks section:

| Deviation | Standard practice | Why accepted | Risk | Revisit when |
|---|---|---|---|---|
| No staging environment | A pre-production environment for a real product | Solo developer, zero budget, preview deployments cover most of the need | A migration error reaches production | First paying customer |

Use the developer's own reason. Mark a floor item accepted against advice as such. The checker treats a recorded deviation as acknowledged rather than as a silent gap.

## 6. The operating guide

Fill `RUNBOOK.md` from the template alongside the design, for a reader who did not build the system. The table of parts comes from the component table, the common problems from the failure table, the growth watchlist from "Deliberately not built" (every deferred item appears there with where to see the measurement), and the recovery steps from the reliability section. Name real commands and dashboards once they exist; until then say what will be there.

## 7. Keeping it alive

- Update the design in the same change that makes it untrue. A wrong document is worse than none.
- Change the status line and date; record what changed in a decision record when a decision changed.
- After each checkup, update the watchlist values and the profile.
- When the load tier, criticality or team shape changes, revisit the complexity budget first.

## 8. Before delivering

1. `python3 scripts/glossary.py <design-dir>/DESIGN.md --write` to build the glossary from the terms actually used, then `python3 scripts/atlas.py build <design-dir>/atlas/system.atlas.json` so the map's Documents view shows the final text.
2. `python3 scripts/check_design_doc.py <design-dir>/DESIGN.md` and fix every error. For each warning, either fix it or record it as an accepted deviation or risk. Do not argue with the checker in prose.
3. Read the summary and the complexity budget once more as someone who knows nothing about the project. If a sentence would make them stop, rewrite it.

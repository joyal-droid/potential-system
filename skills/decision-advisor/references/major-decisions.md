# Decide well, and know which decisions deserve it

How to tell a major decision from a minor one, how to make each kind, and how
to record it. Each rule carries the ID of its source; the sources are in
`sources.md`. Facts used in a decision follow `grounding.md`. [mechanics]

## Contents

1. Two kinds of decision
2. The test: is it hard or costly to undo?
3. When to decide
4. Making a major decision
5. Questions that catch a bad recommendation
6. What to put off
7. Choosing technology
8. The record
9. Quick calls
10. Rules for coding agents
11. When you and the person disagree

## 1. Two kinds of decision

Some decisions are consequential and close to impossible to reverse. Make
those slowly, with care and with other people's views. Most decisions can be
changed later. Make those quickly, by one person or a small group. [D1]

Both mistakes are real. Giving every decision the slow treatment makes a team
slow and timid. Giving a one-way decision the quick treatment tends to end
companies before they grow. [D1]

In software, the decisions that are hard to change are what "architecture"
means. Everything else is detail that can move. [D7]

## 2. The test: is it hard or costly to undo?

Ask one question first: if this turns out to be wrong in a few months, what
would it take to change it? [D1, D7]

Treat the decision as major when any sign in this table is present. [setting]

| Sign | Why it is hard to undo | Source |
|---|---|---|
| It decides how one customer's data is kept apart from another's | A breach of that boundary may not be recoverable for the business | [T1] |
| It makes the product depend on a provider that would be slow, hard or disproportionately expensive to leave | That is what lock-in means | [V10] |
| It changes something other people or systems rely on, such as an interface or a dependency | Decisions about structure, dependencies and interfaces outlive the people who made them | [D8] |
| It lets a program or an agent act on its own with real effects, such as deleting, sending, paying or publishing | Harm follows when a model can act with more power than the task needs | [C4] |
| It commits you in a contract, or to building around one large customer's wishes | Long, inflexible agreements stop you changing course | [V10, P1] |
| It adds a technology nobody on the team has run before | A team can afford only a few of those at a time | [D9] |
| It affects a quality of the whole system, such as its speed, safety or privacy | These are the decisions worth recording | [D8] |

When none is true, it is a quick call. Make it, write one line, move on.
[D1, setting]

Before you accept that a decision is one-way, look for a way to make it
two-way. Keeping data in an open format that can be exported is one. This has
a cost of its own, so do it where leaving would otherwise be very hard, and
not everywhere. [D7, V10]

## 3. When to decide

Decide a major question at the point after which not deciding would remove an
option you care about. Earlier than that, you are deciding with less
information than you could have had. [D3]

Waiting too long is as dangerous as deciding too early. If you cannot tell
when that point is, decide at the moment you have a responsible basis and
say what would make you revisit it. [D3]

Do not wait for certainty. Most decisions should be made with most of the
information you wish you had. Being able to notice and correct a wrong call
costs less than being slow. [D1]

## 4. Making a major decision

A decision is only as good as the weakest of these six requirements, so check
all six before you recommend anything. [D5]

1. Frame. Say exactly what is being decided, who decides, by when, and what
   is deliberately not being decided now. [D5]
2. What matters. List what the person wants from the outcome and which of
   those wins when two conflict. [D5]
3. Options. Give at least two real alternatives. "Do nothing" and "decide
   later" are options and belong on the list. [D5, D4, G7]
4. Information. For each option say what is confirmed, what is assumed and
   what is not known, with where each fact comes from. [D5, G7, D4]
5. Reasoning. Recommend one option, give the reasons, and say what evidence
   would change the recommendation. [D5, G7]
6. Commitment. Say who does what next. A decision nobody acts on has not been
   made. [D5]

Then imagine the decision has been carried out and has failed. Write down the
most plausible reasons. Change the plan for the ones you can prevent, and add
the rest to what you will watch. [D2]

A good decision can have a bad outcome, and a poor one can get lucky. Judge
the decision by what was known and how it was reasoned, and record that, so
the outcome can be learned from later. [D5]

## 5. Questions that catch a bad recommendation

Put these to any recommendation before accepting it, including your own and
one made by an AI agent. [D4]

- Could whoever recommends this be motivated, even unknowingly, to prefer it? [D4]
- Was a different view heard, or did everyone agree too easily? [D4]
- Were real alternatives considered, or only this one? [D4]
- Where did the numbers come from, and has anyone checked them? [D4]
- Is the expected case too rosy? [D4]
- Is the worst case bad enough, and could the project survive it? [D4]

An assistant's agreement answers none of these. Models tend to side with the
person they are talking to. [G4]

## 6. What to put off

Building something before it is needed costs four ways: the work of building
it, the other work it delays, the weight of carrying it, and the repair when
the guess about the future was wrong. [D6]

So the default for a capability you might need is to wait, and to write down
what would make you build it. [D6, G7]

The exception is work that keeps the code easy to change, such as tests and
tidy structure. That is what makes waiting safe. [D6]

Fix the time you are willing to spend on a piece of work and let its scope
shrink to fit. When it overruns, the default is to stop and reconsider, not
to extend. [P4]

## 7. Choosing technology

Prefer what the team already knows how to run. Spend unfamiliarity only where
the product cannot work without it. [D9]

Start with the simplest design that does the job. Add a moving part when a
measurement shows the simpler design falling short. [C3]

For a feature built on a language model, a fixed sequence of steps suits a
well-defined task. Let the model choose its own steps only when the task
needs that freedom, because it costs more, runs slower and compounds its own
mistakes. [C3]

When several customers share one product, decide deliberately how their data
is kept apart. Separate resources for each customer isolate best and cost
most. Shared tables separated by row-level rules cost least and isolate
least. Many products mix the two. [T1]

Every service you depend on limits how much you can use and how fast you can
call it. Find those limits before you depend on it. Some can be raised on
request and some must be designed around. [T4]

Dependence on one provider is acceptable when the provider gives a lot of
value. When leaving would be very hard, write down when and why you would
leave and what it would cost. [V10]

The other guides in this skill set (`right-sizing.md`, `stack-selection.md`,
`architecture-styles.md`) go further into technical choices. They were written
before this page and do not yet carry a source on every rule. [mechanics]

## 8. The record

Write a major decision down, because someone who does not know the reasoning
can only accept it blindly or overturn it blindly. [D8]

Keep it short, one or two pages, in the repository beside the code. Number
the records in order and never reuse a number. [D8]

| Section | What goes in it | Source |
|---|---|---|
| Title | A short phrase naming the decision | [D8] |
| Status | Proposed, accepted, or superseded by a later record | [D8] |
| Context | The forces at play, stated neutrally, including where they pull against each other | [D8] |
| Options | The alternatives considered, including doing nothing | [D5] |
| Recommendation | The option advised and why, kept apart from the decision because the adviser and the decider are different people | [D5, D1] |
| Decision | What we will do, in a full sentence starting "We will" | [D8] |
| Consequences | Everything that follows, good, bad and neutral | [D8] |
| What would change this | The evidence or event that should reopen it | [G7] |
| What we know, assume and could not confirm | The three lists from `grounding.md` | [G7] |

When a decision is reversed, keep the old record and mark it superseded with
a pointer to the new one. It still matters that it was the decision. [D8]

The records live in `docs/decisions/`, named `NNNN-short-title.md`, with an
index in `docs/decisions/README.md`. The program `scripts/decisions.py`
creates, lists and checks them. [mechanics]

## 9. Quick calls

A reversible choice gets one line in the index: what was chosen, why, and how
to undo it. Nothing more. [D1, mechanics]

If writing that line reveals that undoing it would be hard, it was not a
quick call. Go back to section 4. [D1]

## 10. Rules for coding agents

Before making a change, apply the test in section 2. If the change is hard
or costly to undo, stop. Lay out the options and the evidence and ask the
person. If it is not, decide, make the change, and list what you decided when
you report back. [setting, D1, C4]

A person approves a high-impact action before it happens. This holds however
confident the agent is. [C4]

Give an agent only the tools and permissions the task needs. Where a system
can enforce a permission itself, rely on that and not on the agent's
judgment. [C4]

Put the rules for agents in a plain instruction file that the tools read,
such as `AGENTS.md`. The file closest to the code being edited applies, and
what the person asks in the conversation takes precedence over it. [C2]

An instruction file is advice that an agent usually follows. A rule that must
hold every time also needs enforcement outside the conversation: a permission
rule, a hook, or a required check. [C1]

Give the agent a way to prove its work, such as a test that passes or fails,
and ask for the command and its output as evidence. [C1]

Check progress against real results at each step, and stop at agreed
checkpoints. Autonomy raises cost and lets errors compound. [C3]

## 11. When you and the person disagree

Say what you would do, why, and what evidence would change your mind. Do not
soften the advice because they pushed back, and do not repeat it once they
have heard it. [D1, G4]

The decision is theirs. When they choose against your advice, record both the
advice and the decision, and then help carry it out fully. [D1]

If the disagreement is about something that cannot be undone and they have
not understood the risk, say so plainly before anything is done, and raise it
early instead of arguing it out step by step. [D1, C4]

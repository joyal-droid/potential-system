![System map](atlas/system-map-light.svg)

Interactive version: [atlas/index.html](atlas/index.html)

![Designing a new system](atlas/flow-new-design-light.svg)

1. You describe what you want to build, in your own words.
2. The agent recognises a design request and loads the main skill.
3. The skill first learns what already exists in the project.
4. The agent asks at most six everyday questions, such as how many people will use it and what happens if it is down for an hour.
5. Your answers become numbers, and the numbers give a size class.
6. The skill reads the guides for this size: what to build now, what to leave out with a trigger, and which low-cost stack fits.
7. It writes the design, the decision records, the operating guide and the rules for coding agents.
8. It describes the system to the map engine.
9. The engine draws the map and proves the page works in a real browser.
10. The checker reads the result for gaps, overbuilding and underbuilding, and the agent fixes what it finds.

![Checking a running system](atlas/flow-checkup-light.svg)

1. You ask whether your system is overbuilt, or ready for more users.
2. The agent loads the checkup skill.
3. It reads the code and documents, then asks for a few numbers you can read off a dashboard.
4. Today's numbers give today's size class.
5. What is built is compared with what that size needs.

![Making a decision that is hard to undo](atlas/flow-decision-light.svg)

1. You ask which way to go, or the agent reaches a choice while building.
2. The agent loads the decision skill and asks: if this is wrong in a few months, what would it take to change it?
3. It follows a method in which every rule names its published source.
4. It reads the code, runs the commands and opens the provider's own page, and lays out at least two options plus doing nothing.
5. Every fact in the record must point at evidence that exists.
6. You decide. The record keeps the options, the choice and what would change it.

![Starting a session with the project's memory](atlas/flow-memory-light.svg)

1. The agent starts. The file it always loads holds the working agreement and a summary of the project's memory.
2. You say what you want, without repeating what was decided before.
3. You give an instruction meant to last, or the work reaches a stopping point.
4. The instruction or the note is written to the memory files in your repository.
5. The summary is refreshed, so the next session starts from here.

```mermaid
erDiagram
  project_profile ||--o{ design_folder : "sized by"
  design_folder ||--o{ atlas_model : "lives in"
  project_profile {
    load_criticality_team_budget profile
    what_you_said answers
    choices_made_against_advice accepted_deviations
  }
  design_folder {
    the_design DESIGN_md
    the_operating_guide RUNBOOK_md
    decision_records adr
    the_map_and_its_model atlas
    the_capacity_estimate estimate_json
  }
  atlas_model {
    areas_of_the_map zones
    parts_in_plain_words components
    journeys flows
    left_out_on_purpose deferred
  }
```

```mermaid
stateDiagram-v2
  [*] --> asked
  asked --> sized: questions answered and numbers estimated
  sized --> drafted: shape and stack chosen
  drafted --> checked: every error fixed
  checked --> in_use: you accept it
  in_use --> under_review: a growth trigger fires, or a quarter passes
  under_review --> drafted: something changed, so the design is updated
  under_review --> in_use: still the right size
```

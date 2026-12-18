# The system map and other diagrams

A design someone cannot picture is a design they cannot build or run. Every design ships with an interactive **system map**: one offline page where a newcomer can select any part and read what it does in plain words, step through the journeys that matter, see what changes as the product grows, and read the full documents. It is built by `scripts/atlas.py` from one model file. No other tool is needed.

## Contents

1. What gets built
2. The workflow
3. The model file
4. Choosing kinds and zones
5. Writing for people who are new to this
6. Layout: getting a clean picture
7. Journeys
8. Growth triggers
9. Putting pictures in the documents
10. Live preview and live health
11. Checks, and what "passed" means
12. Mermaid rules

## 1. What gets built

`atlas.py build` writes these next to the model, in `<design-dir>/atlas/`:

| File | What it is |
|---|---|
| `index.html` | The interactive page. Self-contained: opens from disk, can be attached to a message or hosted anywhere |
| `system-map-light.svg`, `system-map-dark.svg` | The map as a picture, for the design document |
| `flow-<id>-light.svg` | One picture per journey, with numbered steps on the map |
| `data-model.mmd`, `lifecycle-<id>.mmd` | Mermaid text for the data model and each lifecycle, generated from the same model |
| `embed.md` | Ready-to-paste Markdown for the design document |
| `preview.png` | A screenshot of the page, for you to look at |
| `atlas-report.json` | The result of each check |

The page has seven views: **Map** (with the journey player and the growth slider), **Data**, **States**, **Decisions** (built now, deliberately not built, never skipped, decision records), **Operate**, **Documents** (the design, the operating guide and every decision record, rendered) and **Glossary**. Technical terms carry a hover explanation wherever they appear.

## 2. The workflow

```bash
python3 scripts/atlas.py init --design-dir <design-dir>        # drafts atlas/system.atlas.json from DESIGN.md
# edit the model: kinds, zones, connection labels, journeys, data, plain words
python3 scripts/atlas.py build <design-dir>/atlas/system.atlas.json
# look at atlas/preview.png, fix what reads badly, build again
```

1. Write the design's component table and complexity budget first. `init` reads them: components, what each is responsible for, what is deliberately not built, the floor checklist and the decision log.
2. Finish the model by hand (sections 3 to 8). `init` leaves a `_todo` list in the file saying what is missing; delete it when done.
3. Build. Fix every error. Read the warnings: they are about clarity.
4. **Look at `preview.png`.** A map that passed its checks can still be hard to read. Fix tangles (section 6) and build again.
5. Paste from `embed.md` into the design document (section 9), then rebuild once so the page's Documents view shows the finished document.

Rebuild whenever the design changes. The names on the map must match the names in the document; the build compares them and warns.

## 3. The model file

One JSON file. Paths in it are relative to the file itself.

```json
{
  "atlas_version": 1,
  "name": "Acme Booking",
  "tagline": "Clinics put their free appointment times online. Patients pick one and pay a deposit.",
  "summary": "One web application and one database, both rented from companies that keep them running.",
  "profile": {"load": "S", "criticality": "C2", "team": "T0", "budget": "B1"},
  "facts": [{"label": "Running cost at launch", "value": "about 55 a month"}],
  "zones": [
    {"id": "people", "label": "People", "lane": 0, "accent": "magenta", "note": "Everyone who uses the product."},
    {"id": "platform", "label": "Hosting platform", "lane": 1, "accent": "teal", "cols": 2}
  ],
  "components": [
    {"id": "app", "zone": "platform", "kind": "service", "label": "Application", "sub": "one deployable",
     "plain": "The program that applies every booking rule.",
     "why": "One developer and four requests a second: a single application is the least to build and run.",
     "tech": "TypeScript, Next.js", "owns": "Nothing durable", "cost": "about 20 a month",
     "watch": "Errors under 0.5% of requests", "check": "Open /api/health",
     "adr": "../adr/0001-use-a-modular-monolith.md", "health_url": "https://example.com/api/health"}
  ],
  "connections": [
    {"from": "site", "to": "app", "label": "hold + checkout"},
    {"from": "pay", "to": "app", "label": "signed notification", "kind": "async"}
  ],
  "flows": [
    {"id": "booking", "title": "Booking with a deposit", "summary": "A patient takes a time and pays for it.",
     "steps": [
       {"from": "site", "to": "app", "text": "The site asks the application to hold that time."},
       {"from": "app", "to": "db", "text": "The application saves a held booking.", "fails": "If someone else got there first, the database refuses."}
     ]}
  ],
  "entities": [
    {"id": "booking", "group": "Booking", "plain": "One appointment.",
     "fields": [["id", "uuid", "pk"], ["patient_id", "uuid", "fk"], ["status", "text"]],
     "links": [["patient", "made by"]]}
  ],
  "lifecycles": [
    {"id": "booking", "title": "Booking",
     "states": [{"id": "held", "kind": "start", "plain": "Reserved and unpaid."}, {"id": "confirmed", "kind": "active"}],
     "transitions": [{"from": "held", "to": "confirmed", "text": "deposit paid"}]}
  ],
  "deferred": [
    {"label": "Shared cache server", "instead": "Indexed queries", "trigger": "Responses above 300 ms for a week",
     "when": {"metric": "peak_rps", "gte": 300}, "attach_to": "db"}
  ],
  "floor": [{"label": "Automated backups with a tested restore", "how": "Continuous backup; quarterly drill", "done": true}],
  "decisions": [{"id": "0001", "title": "Use a modular monolith", "file": "../adr/0001-use-a-modular-monolith.md", "why": "One developer."}],
  "docs": [{"title": "Design", "file": "../DESIGN.md"}, {"title": "Operating guide", "file": "../RUNBOOK.md"}],
  "estimate": "../estimate.json"
}
```

| Block | Required | Notes |
|---|---|---|
| `name`, `zones`, `components` | Yes | Everything else is optional but a map without journeys and plain words is only a picture |
| `tagline`, `summary` | Strongly advised | One sentence and two or three sentences, for someone with no engineering background |
| `profile` | Advised | Shown as plain-word chips ("Small load", "High stakes") |
| `facts` | Advised | Three or four numbers a newcomer should know: cost, recovery time, number of moving parts |
| `connections` | Advised | `kind: "async"` for work that is sent without waiting; the default is ask-and-wait |
| `flows` | Advised | Section 7 |
| `entities`, `lifecycles` | When there is stored data, or a record with four or more states | Also produce the Mermaid text |
| `deferred` | Advised | From "Deliberately not built". Section 8 |
| `floor`, `decisions`, `docs` | Advised | Filled by `init` |
| `estimate` or `sizing` | For the growth slider | A path to `estimate.json`, or the numbers inline |

Component fields: `id`, `zone`, `kind`, `label` (short), `sub` (a few words under the label), `plain` (what it does, everyday words), `why` (what earns it a place at this size), `tech`, `owns`, `cost`, `watch` (healthy when), `check` (how to see it is alive), `adr`, `health_url`, `count` (draws up to three copies), `external` (true draws a cloud), `status: "planned"` (drawn faint and dashed), `at: [column, row]` (section 6).

## 4. Choosing kinds and zones

`python3 scripts/atlas.py kinds` lists every object. The common ones:

| Kind | Drawn as | Use for |
|---|---|---|
| `user`, `people` | A figure, or a small group | Anyone who uses the system |
| `browser`, `mobile` | A screen, a phone | What people open |
| `service` | A tower | A program you run that answers requests |
| `worker`, `scheduler`, `function` | A block with a gear, a clock, code brackets | Background and on-demand work |
| `database`, `cache`, `queue`, `storage` | Stacked drums, a drum with a bolt, a belt with parcels, a crate | Where data rests or waits |
| `gateway`, `loadbalancer` | A wall, a low slab with a fork | Front doors and traffic directors |
| `auth`, `search`, `ai`, `analytics` | A block with a key, a lens, a spark, a chart | Named capabilities you run |
| `payment`, `email`, `sms`, `monitoring`, `cdn`, `external` | A cloud with a symbol | Services another company runs |

A cloud means "run by someone else". Set `"external": true` on any kind to draw it that way (a hosted login service is `auth` with `external: true`), or `false` to draw a rented-sounding kind as your own block.

**Zones** are the floating platforms. Use three to five, named for what a newcomer would call them: "People", the place your code runs, where the data lives, "Services we rent". `lane` orders zones from left to right in the direction requests travel; zones with the same lane stack. Give each a `note` of one sentence.

Aim for 8 to 14 components. If there are more, group them (one "Workers" part with `count: 3`) or draw a second map for the busy area.

## 5. Writing for people who are new to this

The map is read by someone who did not design the system, often with no architecture background.

- `plain` says what the part does for the product, not what technology it is. "Keeps every booking, clinic and payment record", not "Relational persistence layer".
- `why` gives the reason it exists at this size, with the number or the constraint behind it. This is where right-sizing becomes visible.
- Labels are what the team will say out loud. Put the product name in `tech`, not in the label, unless the team really calls it that.
- A journey step is one sentence with an actor and an action: "The patient pays on the provider's page."
- `fails` answers "and if that goes wrong?" in a sentence. A journey without any `fails` notes is hiding the interesting part.
- Do not explain terms inline; the glossary does it on hover. Do avoid a term when an everyday word works.

## 6. Layout: getting a clean picture

The engine places parts on a grid inside each zone, routes connections along the streets between them and keeps arrows visible. It usually needs one or two nudges.

- List components within a zone in the order a request meets them.
- Parts that talk to each other most should sit in the same row of neighbouring zones; a connection between them is then a straight line.
- `cols` on a zone sets how many columns it has. In a two-column zone, the engine puts parts that talk to earlier lanes in the first column.
- `at: [column, row]` pins a part inside its zone. If you pin one part in a zone, pin all of them.
- Tangles usually mean two parts are in the wrong rows. Swap them and rebuild rather than adding connections.
- Leave out connections that say nothing ("uses", "calls"). Every road should carry a label a reader learns from.
- Long labels are shortened; keep them under about 30 characters.

Look at `preview.png` after every change to the layout.

## 7. Journeys

A journey (`flows`) is the reader's guided tour. Give one or two: the main path, and the path where things can go wrong in an expensive way.

- Each step names `from` and `to`, and the two must be connected on the map (in either direction; a reply travels back along the same road). The build refuses a step between unconnected parts, which keeps the map and the story honest.
- For work inside one part, use `{"at": "app", "text": "..."}`.
- Six to ten steps. Longer journeys lose the reader; split them.
- The numbered picture for each journey lists the same steps in the document.

## 8. Growth triggers

Each `deferred` item is something from "Deliberately not built". Give it:

- `trigger`: the measurable sign, in words, exactly as in the design.
- `when`: only if the sign is a size. `{"metric": "peak_rps", "gte": 300}`. Metrics: `dau`, `peak_rps`, `peak_write_tps`, `data_gb` (new data in a year), `realtime_conns`.
- `attach_to`: the part where it would be added.

On the page, the reader drags the number of daily users and sees each item turn from "not needed yet" to "getting close" to "time to add it", with a ring on the map where it belongs. Items without `when` are shown as "depends on a decision, not on size". The numbers come from the capacity estimate; the page says clearly that this is arithmetic and not a load test.

## 9. Putting pictures in the documents

Paste from `atlas/embed.md`:

```markdown
![System map](atlas/system-map-light.svg)

Interactive version, with every part explained and the journeys playable: [atlas/index.html](atlas/index.html)
```

Journey pictures go in the key-flows section above their numbered steps. The Mermaid blocks for the data model and lifecycles go in the data and flow sections; code hosts draw them, and the page shows the same content as cards.

To follow the reader's light or dark theme on hosts that support it:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="atlas/system-map-dark.svg">
  <img alt="System map" src="atlas/system-map-light.svg">
</picture>
```

Commit the whole `atlas/` folder. The pictures are small (tens of kilobytes) and the page is a few hundred.

## 10. Live preview and live health

```bash
python3 scripts/atlas.py serve <design-dir>/atlas/system.atlas.json            # http://127.0.0.1:4173/
python3 scripts/atlas.py serve <design-dir>/atlas/system.atlas.json --live     # also checks health addresses
```

`serve` rebuilds when the model or any embedded document changes and the open page reloads itself. Offer it when the developer wants to watch the map change while you edit, and tell them the address.

With `--live`, the server requests each component's `health_url` every 15 seconds (from the developer's machine, so no browser restrictions apply) and the map shows a green or red dot beside the part, with the response time in its panel and in the Operate view. Only plain GET requests to the addresses in the model are made. Use it only for addresses the developer gives you, and never put credentials in a `health_url`.

The server is a development aid bound to the local machine. For sharing, send or host `index.html`.

## 11. Checks, and what "passed" means

| Gate | What it proves |
|---|---|
| validate | The model is consistent: every reference resolves, every journey step follows a real connection |
| build | The page, pictures and Mermaid text were written |
| check | The page is self-contained, and part names agree with the design's component table (differences are warnings) |
| browser | The page was opened in a real headless browser and ran a self-test through every view, part, journey and the growth slider without a script error. Skipped, with the reason, when no Chrome, Chromium or Edge is found or the browser returns nothing |

The browser check starts the browser with an empty profile of its own, so a browser the developer has open is left alone, and with background network calls turned off. It looks in the usual places on Linux, macOS and Windows; set the `ATLAS_BROWSER` environment variable to a browser's path when it is installed somewhere else. A skipped check is not a pass: say that the page was not opened in a browser.

`atlas-report.json` is meant to be committed with the rest of the folder. It holds results only, never the paths of the machine it was built on. The same model and documents always produce the same page, pictures and Mermaid text on every operating system, so a rebuild that changes nothing shows no difference. Only the screenshot depends on the browser that took it.

A non-zero exit is never success. And a pass is not the same as having looked: say "the map passed its automated checks" unless you opened `preview.png` or the page yourself, and say which.

## 12. Mermaid rules

The Mermaid text is generated, so it is normally valid. If you write Mermaid by hand (a deployment sketch, a timeline):

- Give every node a short ID without spaces and put the display text in brackets or quotes.
- Quote any label containing parentheses, colons, slashes or other punctuation.
- Do not use `end` as a node ID.
- Keep to about fifteen nodes; split larger pictures.
- One statement per line.
- Check syntax when the tool is available: `python3 scripts/check_design_doc.py <doc> --validate-mermaid`.

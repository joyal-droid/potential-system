# Trailbook: System Design

| | |
|---|---|
| Status | Draft v0.1 |
| Date | 2026-12-18 |
| Authors | Requested by the club's volunteer developer. Drafted with the system-design skill; not yet reviewed by a second person |
| Sizing profile | Load S · Criticality C0 · Team T0 |
| Doc depth | lean |

**How to read this.** New to system design? Read section 1, the complexity budget in section 4.3 and the next steps in the last section; the glossary at the end explains every technical term used here. The other sections are reference material for when you build and run the system. Day-to-day operating instructions are in [RUNBOOK.md](RUNBOOK.md).

## 1. Summary

> **In plain words:** Trailbook is a private website where the members of a hiking club log their hikes and share photos. It is a set of web pages, a rented database that also handles sign-in, and a rented place to keep the photos. All three are on free plans, so it costs nothing to run. The free plans have catches, and this document names them: the database goes to sleep after a week without visitors and keeps no backups of its own, so the design adds a weekly backup that also costs nothing. There are no servers to look after, and nothing here needs more than an evening a month.

For a technical reader: a static single-page app on a free static host, a hosted PostgreSQL backend with built-in sign-in and row-level security, object storage for photos with direct uploads through signed addresses, and a scheduled weekly database export run by the code host's pipeline.

| Key decision | Choice | Main reason |
|---|---|---|
| Shape | Static web app talking to a hosted backend | Thirty people on a busy day; no server code to run. See [ADR-0001](adr/0001-use-a-hosted-backend-on-free-plans.md) |
| Photos | Object storage, resized in the browser before upload | Photos, not traffic, are what grows. See [ADR-0002](adr/0002-keep-photos-in-object-storage-resized-before-upload.md) |
| Backups | Weekly export by a free scheduled job | The free database plan has none, and backups are never skipped |

## 2. Context and goals

_Why this matters: a design is only "good" relative to what it is for. Non-goals are what keep the system small._

A hiking club of about 80 people shares routes and photos in a group chat, where they are lost within days. One member, a hobby developer, wants a simple private site. There is no money and no deadline.

**Goals**

- A member can log a hike (date, route, distance, notes) and add photos from a phone in under a minute.
- Only invited members can see anything.
- It costs nothing to run and needs almost no upkeep.
- Nothing the club has logged is lost if a provider changes its free plan.

**Non-goals**

- No public pages, comments, likes or notifications.
- No maps or route tracking; a link to a route on a mapping site is enough.
- No mobile app. The website works on a phone.

**Success measures**

- Half the club has logged a hike within two months.
- The developer spends less than two hours a month on it.

## 3. Requirements

_Why this matters: every later choice traces back to a line in this section. If a requirement is wrong, the design is wrong in the same place._

### 3.1 Functional

| # | Capability | Priority |
|---|---|---|
| F1 | Sign in with an emailed link; only invited email addresses are accepted | Must |
| F2 | Log a hike and edit or delete your own | Must |
| F3 | Add up to 10 photos to a hike from a phone | Must |
| F4 | Browse hikes by date and by member | Must |
| F5 | Download all of your own hikes and photos | Should |
| F6 | Yearly statistics for the club | Later |

### 3.2 Quality attributes

| Attribute | Target | In plain words | How it is measured |
|---|---|---|---|
| Availability | About 99% a month | If it is down for an evening, people log their hike tomorrow | A free external uptime check |
| Latency | Pages usable within 3 s on a phone; the first visit after a quiet week may take a minute | Nobody is in a hurry | Trying it on a phone |
| Data loss tolerated (RPO) | 7 days | Losing a week of entries would be annoying; losing years of them is not acceptable | Age of the newest backup file |
| Time to recover (RTO) | 2 days | It is run by a volunteer in spare time | A restore tried once |
| Consistency | Ordinary database consistency | Two people rarely edit the same thing | Not measured |
| Security / compliance | Members only; names, email addresses and photos of people are personal data | A leaked photo album would upset members | Access rules tested before launch |

### 3.3 Constraints

- One volunteer developer who knows JavaScript and some React, and has never run a server.
- Zero running budget (budget band B0). A domain name is the only possible expense.
- Members are in one country; an EU region is preferred for the data.

### 3.4 Assumptions

| ID | Assumption | Basis | If wrong | How to validate |
|---|---|---|---|---|
| A1 | About 80 members, 30 active on a busy day | Developer | Ten times more still fits the same design, on the first paid plans | Count sign-ins after two months |
| A2 | About 20 photos a day in season, 0.3 MB each after resizing | Estimate | Storage fills sooner; see the watchlist | Storage dashboard monthly |
| A3 | Members accept a slow first load after a quiet week | Developer | Pay for the database plan that never sleeps (about 25 a month) | Ask after the first winter |
| A4 | The free plans keep roughly their current limits | Provider pricing pages, checked 2026-12-18 | Move providers; the data is exportable by design | Re-check the pricing pages twice a year |

## 4. Sizing

_Why this matters: the size of the system decides how much machinery it deserves. Too much machinery costs months and money; too little breaks when users arrive or when something fails._

### 4.1 Capacity estimate

From `scripts/estimate.py` on 2026-12-18; inputs are in [design-inputs.json](design-inputs.json).

| Metric | Per day | Average | Peak |
|---|---|---|---|
| Requests | 990 | 0.01/s | 0.06/s |
| Changes saved | 90 | under 0.01/s | 0.01/s |

| Data | Year 1 | Kept for 5 years with growth | Free allowance |
|---|---|---|---|
| Hikes and members (database) | 49.3 MB | 650 MB | 500 MB |
| Photos (object storage) | 2.19 GB | 28.9 GB | 10 GB |

What this means: traffic is too small to matter; any free plan serves it thousands of times over. The only things that grow are the photos, which pass the free 10 GB in roughly three to four years, and much later the database. Both are on the growth watchlist with a cheap answer.

### 4.2 Sizing profile

| Axis | Value | What it drives in this design |
|---|---|---|
| Load | S | No server, no cache, no queue. Static pages and a hosted database |
| Criticality | C0 | A failure is an annoyance. Backups and safe sign-in are still required; standby copies and staging are not |
| Team | T0 | Nothing that needs regular attention |
| Budget | B0 | Free plans, with their catches written down and a paid step named for each |

### 4.3 Complexity budget

**Built now**

| Component | What earns it at this size |
|---|---|
| Static web app on a free host | Pages for 80 people need no server; the host gives TLS, a CDN and one-click rollback |
| Hosted PostgreSQL backend with sign-in | The developer cannot run a database or write safe sign-in code; row-level rules let the pages talk to it directly |
| Object storage for photos | Photos are the only thing that grows; the bundled 1 GB would fill in about five months |
| A small function that hands out upload addresses | Lets phones upload straight to storage without exposing the storage key |
| Weekly backup job | The free database plan keeps no backups; this is the one piece of machinery the design adds on purpose |

**Deliberately not built**

| Not building | Cheaper option used instead | Add it when (trigger) |
|---|---|---|
| Our own server or API | The hosted backend's generated API with row-level rules | Logic appears that cannot be expressed as rules or small functions |
| Paid database plan (about 25 a month) | The free plan, which sleeps after a week idle | The site is found asleep twice in a season, or members ask for it to be reliable |
| Paid photo storage | 10 GB free | Storage passes 8 GB (then about 0.02 per GB a month) |
| Thumbnails made on a server | Resizing in the browser before upload | Members want full-resolution originals kept |
| Staging environment | Preview deployments of the pages; a second free database project for trying changes | A change to the database goes wrong once |
| Monitoring beyond an uptime check | A free uptime check and the providers' dashboards | An outage goes unnoticed for more than a day |
| Native mobile app | The website, added to the phone's home screen | Members need to log hikes with no signal |

**Floor for this criticality (not skipped)**

- [x] Automated backups with a tested restore: a weekly export of the database to object storage, eight weeks kept; one restore into a second free project before launch.
- [x] Encrypted transport: TLS from both providers; nothing is served without it.
- [x] Proven authentication: the backend's emailed-link sign-in, limited to invited addresses. No passwords are stored.
- [x] Secrets outside the repository: the storage key and the backup credentials live in the providers' encrypted settings.
- [x] Least privilege: the pages use the public key, which can do only what the row-level rules allow; the powerful key exists only in the function and the backup job.
- [x] Error visibility and an uptime check that emails the developer.
- [x] Rollback: the static host keeps every deployment; the previous one is restored in one click.
- [x] Input validation: database constraints and rules; photos limited by type and size; dependencies updated monthly.

## 5. Architecture overview

_Why this matters: this is the map. Everyone who works on the system should be able to redraw it from memory._

The style is a **static web app with a hosted backend**: the pages run in the member's browser and talk directly to a rented database that enforces who may see and change what. It fits because there is no business logic beyond "members see the club's hikes and edit their own", and it leaves nothing running that a volunteer would have to keep alive.

![System map](atlas/system-map-light.svg)

Interactive version, with every part explained and the journeys playable: [atlas/index.html](atlas/index.html)

| Component | Responsibility | Owns | Depends on |
|---|---|---|---|
| Trailbook pages | Everything members see and do | Nothing durable | Backend, upload helper, photo storage |
| Backend | Sign-in, the database, and the rules for who may read and write | Members and hikes | Nothing |
| Upload helper | Hands a signed-in member a short-lived address to upload one photo | Nothing | Backend (to check the member), photo storage |
| Photo storage | Keeps the photos and the backup files | Photos, backups | Nothing |
| Backup job | Every week, exports the database and stores the file | Nothing | Backend, photo storage |
| Uptime check | Emails the developer when the site does not answer | Nothing | Nothing |

## 6. Technology stack

_Why this matters: each choice here is something the team has to learn, pay for and keep running. Fewer, well-understood pieces beat many fashionable ones._

This is the "Postgres backend kit" from the lean-stack guide, with photo storage moved to a provider whose free allowance fits the photos.

| Layer | Choice | Why | Alternatives considered | Revisit when |
|---|---|---|---|---|
| Pages | React with Vite, built to static files | The developer knows React; static files need no server | A full-stack framework (server code this project does not need) | Server-side logic becomes necessary |
| Hosting | Free static hosting with functions (Cloudflare Pages) | Free builds from Git, TLS, CDN, previews and rollback; the same account provides the photo storage | Other static hosts (equivalent; this one avoids a third account) | The free build or request allowance is reached |
| Database and sign-in | Hosted PostgreSQL backend, free plan (Supabase) | Sign-in, database and access rules in one place with nothing to operate; it is ordinary PostgreSQL, so it can be exported and moved | A document database service (harder to leave, and nothing here needs offline sync); a database on a rented server (the developer cannot run one) | The trigger for the paid plan fires |
| Photos | Object storage, free 10 GB, no charge for downloads (Cloudflare R2) | Photos are 2.19 GB in the first year; the backend's bundled 1 GB is too small | The backend's own file storage (simpler, one fewer piece, but full in about five months) | 8 GB used |
| Upload helper | One small function on the static host | Keeps the storage key off phones | Uploading through the backend's file storage (see above) | Not applicable |
| Backups and checks | The code host's scheduled pipeline (GitHub Actions) | Free minutes cover a weekly export and the build checks | A paid database plan with daily backups (about 25 a month) | The paid plan is adopted |

Versions, pricing and licences checked on: 2026-12-18, from the providers' pricing pages (free allowances and catches for the backend, static hosting, object storage and pipeline minutes). Not verified: each plan's current terms on commercial use, which do not apply to a club site; re-check before ever charging for it.

## 7. Data design

_Why this matters: code is easy to change, data is not. Mistakes in how data is stored are the most expensive ones to fix later._

```mermaid
erDiagram
  member ||--o{ hike : "logged by"
  hike ||--o{ photo : "belongs to"
  member {
    uuid id PK
    text email UK
    text name
    timestamptz joined_at
  }
  hike {
    uuid id PK
    uuid member_id FK
    date hiked_on
    text route
    numeric distance_km
    text notes
  }
  photo {
    uuid id PK
    uuid hike_id FK
    text storage_key UK
    timestamptz deleted_at
  }
```

| Data domain | Store | Access pattern | Consistency | Retention |
|---|---|---|---|---|
| Members and the invitation list | PostgreSQL | Read at sign-in | Strong | Until the member leaves; then removed within a month |
| Hikes | PostgreSQL | Listed by date and by member | Strong | Indefinitely; a member can delete their own |
| Photos | Object storage, with one row each in PostgreSQL | Uploaded once, viewed many times | The row is written after the upload succeeds | Kept until deleted by the member; removed from storage 30 days later |
| Backup files | Object storage, separate folder | Written weekly | Not applicable | 8 weeks |

Row-level rules: any signed-in member can read hikes and photos; only the owner can change or delete their own. Deleting a photo marks it deleted; the weekly job removes the file after 30 days, so a mistaken deletion can be undone. Schema changes are numbered SQL files in the repository, tried first on a second free project.

## 8. Key flows

_Why this matters: following one request from start to finish is the fastest way to understand a system, and the best way to find where it can fail._

### 8.1 Logging a hike with photos

![Logging a hike with photos](atlas/flow-log-a-hike-light.svg)

1. The member opens Trailbook on a phone and signs in with an emailed link.
2. They fill in the hike and choose photos. The page shrinks each photo to about 0.3 MB.
3. The page saves the hike to the backend.
4. For each photo, the page asks the upload helper for an upload address.
5. The helper checks with the backend that the member is signed in.
6. The page uploads the photo straight to storage, then records it against the hike.

When something fails: if the backend is asleep after a quiet week, the first request fails and the page says "waking up, try again in a minute". If an upload is interrupted, the hike is already saved and the page offers to retry the missing photos. A photo that reached storage without its row is harmless and is cleaned up by the weekly job.

### 8.2 The weekly backup

![The weekly backup](atlas/flow-weekly-backup-light.svg)

1. The scheduled job exports the whole database.
2. It stores the encrypted file in the backup folder and deletes files older than eight weeks.

When something fails: the pipeline emails the developer when a run fails, and the uptime service also watches a small "last backup" page that goes red when the newest file is older than nine days.

## 9. Running it

_Why this matters: this is how changes reach users safely and how the team finds out something is wrong before users do. Step-by-step instructions are in [RUNBOOK.md](RUNBOOK.md)._

Changes are made on a branch; the host builds a preview; merging publishes it; the previous version is one click away. The pipeline runs the formatter, the linter and a handful of tests of the access rules. Monitoring is deliberately small: the uptime check alerts the developer by email when the site stops answering, the pipeline emails when a backup fails, and members say so in the group chat. If the database is asleep, any visit wakes it; the developer can also wake it from the provider's dashboard. Nothing else needs attention between the monthly look described in the runbook.

## 10. Security and privacy

_Why this matters: a breach or a data-protection failure can end a product faster than any outage._

- **Who gets in.** Sign-in is by emailed link, and only addresses on the invitation list are accepted. There are no passwords to leak.
- **Who sees what.** Row-level rules in the database, tested with two accounts before launch: member A cannot change member B's hike, and a visitor who is not signed in sees nothing.
- **Photos.** Stored under unguessable names and served only through short-lived signed addresses, so a copied link stops working.
- **Keys.** The public key in the pages can do only what the rules allow. The storage key and the database's powerful key exist only in the provider settings of the upload helper and the backup job.
- **Personal data.** Names, email addresses and photos of people. Members can download and delete their own content; the club's organiser can remove a member. Backup files are encrypted and age out after eight weeks.
- **Main threats.** A mistake in the access rules (tested, and re-tested after any change to them); a leaked key (rotated from the provider dashboards, steps in the runbook); a lost provider account (two-factor sign-in on every account, and the weekly backup lives with a different provider than the database).

## 11. Cost

_Why this matters: architecture is also a monthly bill. Knowing the main cost drivers early prevents unpleasant surprises._

Prices checked on 2026-12-18. Planning figures, not quotes.

| Item | Launch | Horizon | Driver |
|---|---|---|---|
| Hosting, database, photos, pipeline | 0 | 0 to 26 | The database plan if it must never sleep (about 25); photos beyond 10 GB (well under 1) |
| Domain name (optional) | about 1 | about 1 | Fixed |
| **Total** | **0 to 1** | **0 to 27** | |

The first thing worth paying for is the database plan that never sleeps and keeps daily backups.

## 12. Delivery plan

_Why this matters: build the thinnest end-to-end version first, then widen it. The order of work matters as much as the design._

| Phase | Scope | Exit criteria |
|---|---|---|
| 1. Walking skeleton (two evenings) | Accounts, repository, pipeline; sign in with an emailed link; save and list one hike | The developer logs a hike on the live site from a phone |
| 2. Photos and rules (a weekend) | Upload helper, resizing, access rules with tests | A second account cannot edit the first account's hike; ten photos upload on mobile data |
| 3. Safety net (one evening) | Weekly backup, uptime check, one restore into a second project | The restore works and its date is written in the runbook |
| 4. Invite the club | Invitation list, a short "how to use it" note | Ten members have logged a hike |

## 13. Risks and open questions

| Risk | Likelihood | Impact | Mitigation or next step |
|---|---|---|---|
| A free plan changes its limits or terms | Medium | Medium | Standard PostgreSQL and S3-style storage, a weekly export and a tested restore make moving a weekend's work |
| The database sleeps and the first visitor thinks the site is broken | High | Low | A clear "waking up" message; the paid plan is the named answer |
| A mistake in the access rules exposes photos | Low | High | Rule tests in the pipeline; photos only through signed addresses |
| The only developer loses interest | Medium | Medium | The runbook is written for a successor; every member can download their own content |

**Accepted deviations from standard practice**

| Deviation | Standard practice | Why accepted | Risk | Revisit when |
|---|---|---|---|---|
| Backups weekly instead of daily | Daily backups for anything with real users' data | The owner's decision: free pipeline minutes, and a week of hike logs can be re-entered | Up to seven days of entries lost | The paid database plan is adopted, which includes daily backups |

**Open questions**

- Does the club want an organiser role that can remove any photo? Owner: the club. It adds one rule and one screen.
- Should members who leave keep their hikes on the site under their name? Owner: the club.

## 14. Decision log

_Why this matters: in six months someone will ask "why did we do it this way?". These records are the answer._

| ADR | Decision | Status |
|---|---|---|
| [0001](adr/0001-use-a-hosted-backend-on-free-plans.md) | Use a hosted backend on free plans | Accepted |
| [0002](adr/0002-keep-photos-in-object-storage-resized-before-upload.md) | Keep photos in object storage, resized before upload | Accepted |

## 15. Next steps

- [ ] Create the accounts (code host, static host with storage, backend in an EU region) with two-factor sign-in on each.
- [ ] Build the walking skeleton: emailed-link sign-in, save and list a hike.
- [ ] Write the access rules and the two-account test before adding photos.
- [ ] Add the upload helper and browser resizing.
- [ ] Set up the weekly backup, then restore one into a second free project and note the date.
- [ ] Add the uptime check, then invite five members to try it.

## Appendix A: Glossary

<!-- glossary:start -->
_Plain-language meanings of the technical terms used in this document and in the operating guide._

| Term | In plain words |
|---|---|
| **ADR (architecture decision record)** | A short note that records one important technical decision, why it was made and what was considered instead, so the reasoning is not lost. |
| **API** | The set of requests one program can make to another. It is the system's front door for other software. |
| **Authentication** | Proving who someone is, for example by signing in. |
| **Availability** | The share of time the system is up and answering correctly. 99.9% means about 43 minutes of downtime a month. |
| **Backup** | A stored copy of the data that can be used to rebuild the system after loss or corruption. It only counts once a restore has been tried. |
| **Cache** | A fast, temporary copy of data that is slow or expensive to fetch. It speeds things up but can be out of date. |
| **CDN (content delivery network)** | A worldwide network of servers that keeps copies of files close to users so pages and media load quickly. |
| **Consistency** | Whether everyone sees the same, latest data at the same moment. Strong consistency means always; eventual means after a short delay. |
| **Criticality** | How bad it is when the system fails or loses data. It decides how much care goes into redundancy, recovery and security. |
| **Deployment** | Putting a new version of the software where users can reach it. |
| **Encryption in transit** (here: "TLS") | Scrambling data while it travels over the network so nobody in between can read or change it. |
| **Environment** (here: "staging") | A separate running copy of the system. Production is the real one; staging is a rehearsal copy for testing changes safely. |
| **Health check** (here: "uptime check") | An automatic, regular test that a part of the system is alive and answering. |
| **Index** | A lookup structure in the database, like the index of a book, that makes finding rows fast. |
| **Latency** | How long a request takes from asking to answering. |
| **Least privilege** | Giving each person and program only the access it needs, so a mistake or a break-in can do limited harm. |
| **Modular monolith** | One application, deployed as a unit, whose code is divided into clearly separated areas. Simple to run and still tidy inside. |
| **Object storage** | A service for storing files of any size cheaply and durably, addressed by name rather than kept in a database. |
| **Personal data** | Information that identifies or relates to a person. Privacy laws set rules for collecting, protecting and deleting it. |
| **Queue** | A waiting line for tasks. The application adds work to it and answers the user straight away; a worker does the work shortly after. |
| **Region** | A geographic area where a cloud provider has data centres. Where the system runs affects speed for users and which laws apply. |
| **Retry** | Trying a failed request again. Useful for brief glitches and harmful if done without limits. |
| **Rollback** | Returning to the previous version of the software when a new release misbehaves. |
| **Row-level security** | Rules inside the database that decide, row by row, which user may see or change it. |
| **RPO (recovery point objective)** | The most data, measured in time, that you are prepared to lose in a disaster. An RPO of one hour means backups must be no more than an hour old. |
| **RTO (recovery time objective)** | The longest you are prepared to be out of service after a disaster. |
| **Runbook** | Written instructions for running the system day to day and for handling problems. |
| **Schema** | The defined structure of the data: which tables exist, their columns and the rules between them. |
| **Secrets** | Passwords, keys and tokens that programs use. They belong in a dedicated secure store, never in the code. |
| **Serverless** (here: "functions") | Running code without managing servers: the provider starts it on demand and bills per use. |
| **SQL and relational database** (here: "PostgreSQL") | A database that keeps data in tables with strict rules and lets you ask flexible questions of it. The safe default for most products. |
| **Standby** | A spare copy kept ready to take over if the main one fails. |
| **Token** | A temporary digital pass that proves a user or program has been granted access. |
| **Walking skeleton** | The thinnest possible version of the product that works end to end in production, built first so every later step adds to something real. |
<!-- glossary:end -->

## Appendix B: Further reading

- [Monolith First](https://martinfowler.com/bliki/MonolithFirst.html): why starting with the simplest shape is the safer path.
- [Choose Boring Technology](https://boringtechnology.club/): spend novelty only where the product is different.
- [The Twelve-Factor App](https://12factor.net/): keeping configuration and secrets out of the code.

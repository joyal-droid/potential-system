# {{NAME}}: Operating Guide

| | |
|---|---|
| Date | {{DATE}} |
| Owner | <!-- GUIDE: the person or role who keeps this guide true --> |
| Companion to | [DESIGN.md](DESIGN.md) (why the system is built this way) |

**How to use this.** This guide is for whoever runs the system day to day, including people who did not build it. Each section answers one question. Keep it short and keep it true: fix the guide in the same change that makes it wrong. Never write passwords, keys or tokens here; say where they are stored instead.

## 1. The system at a glance

<!-- GUIDE: two or three plain sentences on what the system is, then the table. One row per running part, including managed services. "How to check it is alive" must be something a newcomer can do in a minute (a URL, a dashboard, a command). -->

| Part | What it does, in plain words | Where it runs | How to check it is alive |
|---|---|---|---|

**Environments**

<!-- GUIDE: table of environments (local, staging, production) with their addresses and what each is for. -->

| Environment | Address | Used for |
|---|---|---|

**Who can do what**

<!-- GUIDE: roles, not names where possible: who can deploy, who can reach production data, who owns the cloud and domain accounts, and where credentials are stored. -->

## 2. Shipping a change

<!-- GUIDE: numbered steps from "code merged" to "running in production", naming the actual tools. Then the rollback steps. Then how database changes and configuration or secret changes are made safely. -->

**Deploy**

1. 

**Roll back**

<!-- GUIDE: the exact steps, and how long they take. Rolling back should be practised once before it is needed. -->

1. 

**Database changes**

<!-- GUIDE: how a migration is written, reviewed and applied; the rule for changes that cannot be undone (back up first, apply in two steps so old and new code both work). -->

**Configuration and secrets**

## 3. Is it healthy?

A healthy system answers four questions well: is it up, is it fast, is it failing, and is it running out of room.

<!-- GUIDE: 5-10 rows covering those four questions. "Healthy range" is a number. "Alert when" is the condition that should wake or notify someone, and "Who gets it" says who. -->

| Signal | Healthy range | Where to look | Alert when | Who gets it |
|---|---|---|---|---|

## 4. When something breaks

**First five minutes**

1. Confirm it is real: check the status page of your hosting and database providers, then your own health signals in section 3.
2. Say so: tell the team (and users, if they are affected) that you are looking into it, and name one person as the lead.
3. Ask "what changed?": a deploy, a configuration change, a traffic spike or an expired certificate, key or card explains most incidents.
4. Stop the bleeding before finding the cause: roll back the last change, switch off the failing feature, or add capacity.
5. Write down what you see and do, with times. You will need it for the review afterwards.

**Common problems**

<!-- GUIDE: one row per realistic failure of this system (take them from the failure table in DESIGN.md), written as a symptom someone would notice. -->

| Symptom | Likely cause | First thing to try | If that does not work |
|---|---|---|---|

**Who to contact**

<!-- GUIDE: escalation order inside the team, and the support channels of each provider the system depends on. -->

**Afterwards**

Within a few days, write a short blameless review: what happened, how it was noticed, what fixed it, and the one or two changes that would have prevented it or shortened it. Update this guide.

## 5. Backups and recovery

<!-- GUIDE: restate the recovery targets from DESIGN.md in plain words ("we can lose at most N minutes of data and should be back within N hours"). Then one row per data store. A backup that has never been restored is a hope, not a backup. -->

| Data | Backed up how often | Kept for | Stored where | How to restore | Last restore test |
|---|---|---|---|---|---|

**Restore drill**

<!-- GUIDE: numbered steps to restore the latest backup into a scratch environment and check the data is usable. -->

1. 

## 6. Growth watchlist

These are the things the design deliberately left out, each with the measurement that says it is time to add it. Check them monthly, or run the system-checkup skill, and record the latest value.

<!-- GUIDE: one row for every item in "Deliberately not built" in DESIGN.md section 4.3, plus any capacity limit worth watching (database size, connection count, queue depth, monthly cost). -->

| Watch | Where to see it | Threshold | When it crosses, do this | Latest value and date |
|---|---|---|---|---|

## 7. Routine care

<!-- GUIDE: keep the rows that apply, adjust the cadence to the criticality, and add anything specific to this system (certificate or domain renewals, data exports, licence renewals). -->

| How often | Task |
|---|---|
| Weekly | Skim error reports and slow requests; apply security updates to dependencies |
| Monthly | Review the growth watchlist and the cloud bill; check that backups ran and alerts still reach someone |
| Quarterly | Run the restore drill; review who has access and remove those who should not; rotate long-lived keys; run a system checkup |
| Yearly | Renew domains and certificates that are not automatic; revisit the design's assumptions and decision log |

<!-- BEGIN:standard+ -->
## 8. Cost watch

<!-- GUIDE: the monthly budget, the alert thresholds set in the cloud console, the three biggest cost drivers from DESIGN.md and what to do when each grows. -->

| Item | Budget | Alert at | If it grows, do this |
|---|---|---|---|

## 9. Security hygiene

<!-- GUIDE: tailor the list; keep it to things someone will actually do. -->

- [ ] Leavers lose access the day they leave (code host, cloud, database, third-party dashboards)
- [ ] Every person has their own account with two-factor sign-in; no shared logins
- [ ] Secrets live in the secret store, never in the repository; rotation dates are recorded
- [ ] Dependency and base-image updates are applied on a schedule
- [ ] Audit logs for sensitive actions are kept and looked at

<!-- END -->
## 10. Where to learn more

The glossary at the end of [DESIGN.md](DESIGN.md) explains the technical terms used here, and its further-reading appendix links to short illustrated guides on each topic.

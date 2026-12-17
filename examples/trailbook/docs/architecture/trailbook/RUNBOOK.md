# Trailbook: Operating Guide

| | |
|---|---|
| Date | 2026-12-18 |
| Owner | The club's volunteer developer. Hand this guide to whoever takes over |
| Companion to | [DESIGN.md](DESIGN.md) (why the system is built this way) |

**How to use this.** This guide is for whoever runs the system day to day, including people who did not build it. Each section answers one question. Keep it short and keep it true: fix the guide in the same change that makes it wrong. Never write passwords, keys or tokens here; say where they are stored instead.

> Written before the system exists. Addresses marked "to fill in" are completed when the accounts are created.

## 1. The system at a glance

Trailbook is a set of web pages, a rented database that also handles sign-in, and a rented place for photos. All are on free plans.

| Part | What it does, in plain words | Where it runs | How to check it is alive |
|---|---|---|---|
| Trailbook pages | What members see | Static host | Open the site (address to fill in) |
| Backend | Sign-in, hikes and members, and the rules for who sees what | Backend provider, EU region | Sign in. If it says "waking up", wait a minute and try again |
| Upload helper | Lets a signed-in member upload a photo | Static host's functions | Add a photo to a test hike |
| Photo storage | Keeps photos and backup files | Storage provider | Storage dashboard shows today's uploads |
| Backup job | Exports the database every week | Code host's pipeline | The "last backup" page on the site is green |
| Uptime check | Emails the developer if the site stops answering | Uptime service | Its dashboard |

**Environments**

| Environment | Address | Used for |
|---|---|---|
| Local | `localhost:5173`, pointing at the test project | Development |
| Preview | One address per branch, pointing at the test project | Trying a change |
| Production | To fill in | The club |

**Who can do what**

The developer owns the four accounts (code host, static host and storage, backend, uptime service), each with two-factor sign-in. Recovery codes are in the developer's password manager; the club's organiser holds a sealed copy.

## 2. Shipping a change

**Deploy**

1. Make the change on a branch and open a pull request. The pipeline runs the formatter, the linter and the access-rule tests, and the host builds a preview.
2. Try the preview on a phone.
3. Merge. The host publishes the new pages within a minute or two.

**Roll back**

1. In the static host's dashboard, open the list of deployments and restore the previous one. It takes under a minute.

**Database changes**

Each change is a numbered SQL file in the repository. Run it on the test project first and try the site against it. Run a backup by hand (pipeline, "run workflow") before applying it to production. Any change to the access rules must be followed by the two-account test.

**Configuration and secrets**

The storage key, the backend's powerful key and the backup encryption passphrase live in the providers' encrypted settings and in the password manager. To replace one: create the new key at the provider, update the setting, redeploy, check that uploads and backups work, then delete the old key.

## 3. Is it healthy?

A healthy system answers four questions well: is it up, is it fast, is it failing, and is it running out of room.

| Signal | Healthy range | Where to look | Alert when | Who gets it |
|---|---|---|---|---|
| Site answers | Yes | Uptime service | Two failed checks in a row | Developer, by email |
| Newest backup file | Under 9 days old | "Last backup" page; pipeline history | Older than 9 days, or a failed run | Developer, by email |
| Photo storage used | Under 8 GB | Storage dashboard | 8 GB | Checked monthly |
| Database size | Under 400 MB | Backend dashboard | 400 MB | Checked monthly |
| Sign-in emails arriving | Within a minute | Try it | A member reports none arrived | Developer |

## 4. When something breaks

**First five minutes**

1. Confirm it is real: check the status page of your hosting and database providers, then your own health signals in section 3.
2. Say so: tell the team (and users, if they are affected) that you are looking into it, and name one person as the lead.
3. Ask "what changed?": a deploy, a configuration change, a traffic spike or an expired certificate, key or card explains most incidents.
4. Stop the bleeding before finding the cause: roll back the last change, switch off the failing feature, or add capacity.
5. Write down what you see and do, with times. You will need it for the review afterwards.

For Trailbook, "say so" is a message in the club's group chat.

**Common problems**

| Symptom | Likely cause | First thing to try | If that does not work |
|---|---|---|---|
| "Waking up" message, or sign-in fails after a quiet week | The free database went to sleep | Wait a minute and reload; or wake it from the backend dashboard | Check the provider's status page |
| Site broken right after a change | A bad release | Restore the previous deployment (section 2) | Check whether a database change was applied without its code |
| Photos will not upload | Storage allowance reached, or the upload helper's key was replaced | Storage dashboard; the function's settings | Re-create the key and update the setting |
| A member sees or can edit something they should not | A mistake in the access rules | Take the site offline (pause the deployment), fix the rule, run the two-account test | Tell the affected members what was visible and for how long |
| Backup email says the job failed | Expired credential, or the database was asleep | Run the job again by hand | Replace the backup credential |
| A provider announces the end of its free plan | Terms changed | Run a backup now | Follow "Moving house" below |

**Moving house.** The database is ordinary PostgreSQL and the photos use the common storage interface. To move: create the new database, restore the newest backup into it, copy the photo folder, change two settings in the pages, redeploy.

**Who to contact**

The developer first, then the club's organiser, who can post in the group chat and open the sealed recovery codes. Providers offer community support only on free plans.

**Afterwards**

Within a few days, write a short blameless review: what happened, how it was noticed, what fixed it, and the one or two changes that would have prevented it or shortened it. Update this guide.

## 5. Backups and recovery

We can lose at most 7 days of entries and should be back within 2 days.

| Data | Backed up how often | Kept for | Stored where | How to restore | Last restore test |
|---|---|---|---|---|---|
| Database (members, hikes, photo records) | Weekly, encrypted export | 8 weeks | Photo storage, backup folder (a different provider from the database) | Restore the file into a new project and point the pages at it | To record before launch |
| Photos | Not copied; deletions are delayed 30 days | Until deleted | Photo storage | Clear the deleted mark on the row | Not applicable |
| Code and SQL files | Every commit | Indefinitely | Code host; the developer's laptop | Redeploy | Not applicable |

**Restore drill**

1. Download the newest backup file and decrypt it with the passphrase from the password manager.
2. Create a second free backend project and restore the file into it.
3. Point a preview of the pages at it and check that last week's hikes and their photos appear.
4. Delete the second project and write the date in the table above.

## 6. Growth watchlist

These are the things the design deliberately left out, each with the measurement that says it is time to add it. Check them monthly, or run the system-checkup skill, and record the latest value.

| Watch | Where to see it | Threshold | When it crosses, do this | Latest value and date |
|---|---|---|---|---|
| Our own server or API | The list of feature requests | Logic that rules and small functions cannot express | Add server functions before considering a server | None |
| Paid database plan | Uptime history; members' complaints | Found asleep twice in a season | Upgrade the plan (about 25 a month); it also adds daily backups | Not yet live |
| Paid photo storage | Storage dashboard | 8 GB | Turn on billing (about 0.02 per GB a month) | 0 GB |
| Server-made thumbnails | Requests from members | Members want originals kept | Store originals and add a resizing function | None asked |
| Staging environment | Incident notes | A database change goes wrong once | Keep the test project permanently in step with production | Test project only |
| More monitoring | Incident notes | An outage unnoticed for more than a day | Add error tracking on a free plan | Uptime check only |
| Native mobile app | Requests from members | Logging with no signal is needed | Make the site installable and cache the form offline first | None asked |
| Database size | Backend dashboard | 400 MB of the free 500 MB | Archive old years or move to the paid plan | 0 MB |

## 7. Routine care

| How often | Task |
|---|---|
| Monthly | Look at the "last backup" page, the storage and database sizes, and the uptime history; merge dependency updates |
| Twice a year | Run the restore drill; re-read the providers' pricing pages for changes to the free plans; review the invitation list with the organiser |
| Yearly | Renew the domain if there is one; replace the storage and backup keys; update this guide |

## 8. Where to learn more

The glossary at the end of [DESIGN.md](DESIGN.md) explains the technical terms used here, and its further-reading appendix links to short illustrated guides on each topic.

# Acme Booking: Operating Guide

| | |
|---|---|
| Date | 2026-12-17 |
| Owner | The founder (the only engineer). Review after every incident and every quarter |
| Companion to | [DESIGN.md](DESIGN.md) (why the system is built this way) |

**How to use this.** This guide is for whoever runs the system day to day, including people who did not build it. Each section answers one question. Keep it short and keep it true: fix the guide in the same change that makes it wrong. Never write passwords, keys or tokens here; say where they are stored instead.

> This guide was written before the system exists. Addresses and dashboard names marked "to fill in" are completed in phase 1 of the delivery plan, when the accounts are created.

## 1. The system at a glance

Acme Booking is one web application and one database. Clinics publish free appointment times, patients book and pay a deposit on the payment provider's page, and a timer inside the application sends emails and tidies up once a minute. Everything else is a service rented from someone else.

| Part | What it does, in plain words | Where it runs | How to check it is alive |
|---|---|---|---|
| Application | Shows the pages, applies the booking rules | Hosting platform, EU region | Open `/api/health`; it answers "ok" only if it can reach the database |
| Job runner | The same application, started by a timer every minute: expires unpaid holds, sends emails, checks payments | Hosting platform's scheduler | Staff console, "System" page: "last job run" is under 2 minutes old |
| Database | Keeps every booking, clinic, payment record and audit entry | Database provider, EU region | Provider dashboard shows the main branch as active; `/api/health` passes |
| Payment provider | Takes deposits on its own page and pays the clinic | Provider | Provider status page; a test-mode payment in a preview |
| Email service | Sends confirmations and reminders | Provider | Provider dashboard: delivery rate today; staff console shows no emails stuck for more than 10 minutes |
| Error tracker and uptime monitor | Tell the developer when something is wrong | Providers | Their dashboards; a test alert reaches the phone |

**Environments**

| Environment | Address | Used for |
|---|---|---|
| Local | `localhost:3000`, database in a container | Development. Never holds real patient data |
| Preview | One address per pull request (shown on the pull request), own database branch, payment test mode | Trying a change, especially a migration, before production. Never holds real patient data |
| Production | To fill in (custom domain) | Real clinics and patients |

**Who can do what**

- **Deploy:** anyone who can merge to the main branch (today: the founder). Merging requires all checks to pass.
- **Production data:** the application's own database role, which cannot bypass clinic isolation. A separate admin role exists for emergencies; its use is written to the audit log.
- **Accounts:** code host, hosting, database, payments, email, domain registrar, error tracker and uptime monitor are owned by the founder's work email, each with two-factor sign-in.
- **Credentials:** in the founder's password manager and in the hosting platform's encrypted environment settings. A sealed copy of the break-glass instructions is held by one trusted contact.

## 2. Shipping a change

**Deploy**

1. Open a pull request. The pipeline runs formatting, lint, type checks, tests (including the clinic-isolation and double-booking tests), a secret scan and a dependency audit. A preview with its own database branch is created.
2. Try the change in the preview. For anything touching booking or payments, make a test-mode payment.
3. Merge. The platform builds, runs pending migrations as a logged step, and switches traffic to the new version.
4. Watch the error tracker and the booking page for 10 minutes.

**Roll back**

1. In the hosting dashboard, open Deployments, pick the previous production deployment and promote it. This takes under 2 minutes.
2. Do not undo the migration. Migrations are written so that the previous version of the application still works.
3. Open an issue describing what went wrong before trying again.

Practise this once in phase 1, before the first clinic is live.

**Database changes**

- Every schema change is a numbered SQL migration file, reviewed in the pull request and run first in the preview's database branch.
- Changes are made in steps so old and new code both work: add the new column or table, release code that uses it, remove the old one in a later release.
- Before a migration that rewrites or deletes data: note the current time (a point-in-time restore can return to it), run it on a branch copied from production, check the result, then run it in production.
- Never edit production data by hand outside a migration or a reviewed script. If it is unavoidable in an incident, record the statement in the incident notes and in the audit log.

**Configuration and secrets**

- Settings and secrets live in the hosting platform's environment settings, separate for preview and production.
- To rotate a secret: create the new one at the provider, add it to the settings, redeploy, confirm it works, then revoke the old one. Record the date in the password manager entry.
- The payment notification signing secret and the link-signing key are the two whose leak matters most; rotate both immediately if exposure is suspected.

## 3. Is it healthy?

A healthy system answers four questions well: is it up, is it fast, is it failing, and is it running out of room.

| Signal | Healthy range | Where to look | Alert when | Who gets it |
|---|---|---|---|---|
| Booking page and `/api/health` reachable | 99.9% of checks in a month | Uptime monitor | 2 failed checks in a row (2 minutes) | Founder's phone |
| Server response time, 95th percentile | Under 500 ms | Hosting metrics | Above 1 s for 10 minutes | Email |
| Error rate | Under 0.5% of requests | Error tracker, hosting metrics | Above 2% for 5 minutes | Founder's phone |
| Jobs waiting | Oldest due job under 2 minutes old | Staff console, "System" page | Oldest due job over 10 minutes old, or any job failed 5 times | Founder's phone |
| Paid deposits without a confirmed booking | 0 | Daily summary; reconciliation job | Any mismatch older than 30 minutes | Founder's phone |
| Late payments refunded automatically | Fewer than 1 a week | Daily summary | 3 in a week | Email |
| Emails bounced or rejected | Under 2% | Email dashboard | Above 5% in a day | Email |
| Database storage and compute | Under 80% of the plan's limits | Database dashboard | Above 80% | Email |
| Spend this month | Under 60 in total | Each provider's billing page | Any provider's alert at its threshold (section 8) | Email |

## 4. When something breaks

**First five minutes**

1. Confirm it is real: check the status page of your hosting and database providers, then your own health signals in section 3.
2. Say so: tell the team (and users, if they are affected) that you are looking into it, and name one person as the lead.
3. Ask "what changed?": a deploy, a configuration change, a traffic spike or an expired certificate, key or card explains most incidents.
4. Stop the bleeding before finding the cause: roll back the last change, switch off the failing feature, or add capacity.
5. Write down what you see and do, with times. You will need it for the review afterwards.

For Acme Booking, "say so" means updating the status page and, if booking is down for more than 15 minutes in clinic hours, emailing the affected clinics so they can take bookings by phone.

**Common problems**

| Symptom | Likely cause | First thing to try | If that does not work |
|---|---|---|---|
| Booking page shows errors right after a release | A bad release | Roll back (section 2) | Check the migration step's log; if data was damaged, go to section 5 |
| Pages load but free times never appear | Database unreachable, or connections exhausted | Check the database dashboard and provider status; confirm the application uses the pooled connection address | Restart the database compute from the dashboard; contact provider support |
| A patient paid but has no confirmation | Payment notification delayed or failing | Look at the provider's notification log for errors; run the reconciliation job from the "System" page | Confirm or refund by hand through the staff console, which records it in the audit log |
| Patients say they were refunded unexpectedly | Payments arriving after holds expire | Check the late-payment count; lengthen the hold if it is rising | Check whether the payment page is slow or failing for one payment method |
| Confirmations or reminders are not arriving | Email service down, sender domain records broken, or the monthly quota reached | Email dashboard: status, bounces, quota. Queued emails retry for 24 hours on their own | Tell clinics; fix the domain records or raise the plan |
| Free times are being held and never paid for | Automated fake holds | Check holds per address in the "System" page; tighten the limit and turn the bot check to its strict mode | Block the source at the hosting platform's firewall |
| A clinic reports seeing data that is not theirs | A clinic-isolation fault. Treat as a security incident | Take the affected feature offline at once; keep the logs | Follow the breach steps below |
| Everything is down and the provider's status page is red | Hosting or database region outage | Update the status page; email clinics | Wait for the provider. Do not attempt a move mid-incident; data is safe |

**If personal data may have been exposed:** stop the exposure, preserve logs and the audit trail, write down what data and which clinics are affected, and tell those clinics without undue delay so they can meet their own 72-hour duty to the regulator. Then get advice before saying anything publicly.

**Who to contact**

1. The founder (phone number in the break-glass instructions).
2. The trusted contact, who can open the break-glass instructions, put up the status message and reach the providers.
3. Provider support, through each dashboard: hosting, database, payments, email. Support plans are the basic ones; expect email responses, not a phone call.

**Afterwards**

Within a few days, write a short blameless review: what happened, how it was noticed, what fixed it, and the one or two changes that would have prevented it or shortened it. Update this guide.

## 5. Backups and recovery

We can lose at most 5 minutes of data and should be back within 1 hour.

| Data | Backed up how often | Kept for | Stored where | How to restore | Last restore test |
|---|---|---|---|---|---|
| The whole database | Continuously (point-in-time restore) | 7 days | Database provider, EU region, across availability zones | Create a branch at the chosen minute, check it, switch the application's connection setting to it | To record in phase 1 |
| The whole database, logical export | Weekly, encrypted | 8 weeks | Object storage at a different provider, EU region | Restore the export into a new database | To record in phase 1 |
| Application code and migrations | Every commit | Indefinitely | Code host; a clone on the founder's machine | Redeploy from the repository | Not applicable |
| Settings and secrets | On change | Current values | Hosting settings; password manager | Re-enter from the password manager | To record in phase 1 |

**Restore drill**

Run before launch and every quarter. Time it; the target is under 1 hour.

1. Pick a moment 10 minutes ago and write it down.
2. In the database dashboard, create a new branch from the main branch at that moment.
3. Point a preview deployment at the new branch.
4. Check: the latest booking before that moment is present, a booking made after it is absent, and the isolation test passes.
5. Practise the switch: note which setting would change in production and how long a redeploy takes. Do not change production during a drill.
6. Delete the branch and record the date and the time taken in the table above.

For a real restore after bad data: restore to a branch as above, compare it with production, and copy back only the affected rows with a reviewed script. Switch production to the restored branch only when the damage is too wide to repair, because bookings made since that moment would be lost and must be re-entered from the provider's payment records and the email log.

## 6. Growth watchlist

These are the things the design deliberately left out, each with the measurement that says it is time to add it. Check them monthly, or run the system-checkup skill, and record the latest value.

| Watch | Where to see it | Threshold | When it crosses, do this | Latest value and date |
|---|---|---|---|---|
| Shared cache server | Hosting metrics: free-times response time; database CPU | 95th percentile above 300 ms for a week, or CPU above 60% in clinic hours | Tune the query and indexes first; then precompute free times; only then add a cache | Not yet measured |
| Message broker or event stream | "System" page: jobs per second, oldest waiting job | 50 jobs a second sustained, or a second service needs the events | Move jobs to a hosted queue | Not yet measured |
| Read replicas | Database dashboard: CPU, slow queries | Reports slow bookings, or CPU above 60% after tuning | Add a replica for reports | Not yet measured |
| Separate services | Team size; job wait time | A second team, or jobs waiting over 5 minutes at peak | Split the job runner out first | One developer |
| Second region | Contracts; where clinics are | A contract requires surviving a regional outage, or clinics outside Europe | Plan a standby region; revisit ADR-0005 | EU only |
| Text-message reminders | No-show rate per clinic | Email reminders do not cut no-shows by a third after three months | Add a messaging provider, priced per message to the clinic | Not yet measured |
| Native mobile apps | Requests from clinics | Staff need notifications a website cannot deliver | Start with web push notifications | None asked |
| Hosted login service | Requests from clinics; hours spent on sign-in issues | A clinic needs single sign-on, or upkeep passes a day a month | Move staff sign-in to a hosted identity provider | None asked |
| Search engine | Largest clinic's patient count | Above about 100,000 patients, or staff need fuzzy matching | Use the database's own text search first | Not yet measured |
| Data warehouse | Reporting requests | Cross-clinic reporting becomes a feature | Start with a read replica | None asked |
| Double-entry ledger | Product scope | Acme starts to hold balances or pay out itself | Stop and redesign payments with a ledger before building | Not planned |
| Database size | Database dashboard | 50 GB | Raise the plan; partition bookings by year | Under 1 GB |
| Availability and on-call (accepted deviation) | Contracts; number of live clinics | First uptime commitment, or 20 clinics | Revisit ADR-0005: a second responder | 0 clinics |
| Compliance scope (assumption A4) | Onboarding checklist | First clinic outside the EU or bound by US health-privacy law | Do not onboard until provider plans and agreements are changed | EU only |

## 7. Routine care

| How often | Task |
|---|---|
| Daily | Read the daily summary: bookings, failed jobs, refunds, late payments, mismatches |
| Weekly | Skim error reports and slow requests; merge the automated dependency updates after the checks pass; confirm the weekly export was written |
| Monthly | Review the growth watchlist and every provider's bill; send a test alert to confirm it reaches the phone; look through the audit log for admin-role use |
| Quarterly | Run the restore drill and record the time; review who has access to each account; rotate the signing keys; run a system checkup |
| Yearly | Renew the domain; review the privacy mapping and the agreements with clinics and providers; revisit the design's assumptions and decision log |

## 8. Cost watch

The budget is about 50 a month until there is revenue; the launch estimate is 50 to 60.

| Item | Budget | Alert at | If it grows, do this |
|---|---|---|---|
| Hosting | 20 | 40 | Find the route using the most compute; cache the public page harder; check for bot traffic |
| Database | 15 | 30 | Let it scale to zero outside clinic hours; look for a query scanning a whole table; shorten restore history only as a last resort |
| Email | 20 | 40 (or 80% of the monthly message quota) | Send reminders only for bookings made more than 48 hours ahead; compare usage-priced providers |
| Everything else | 2 | 10 | Check for a free plan that has started charging |

## 9. Security hygiene

- [ ] Every account in section 1 has two-factor sign-in, and recovery codes are in the password manager
- [ ] Anyone who stops working on the product loses access the same day: code host, hosting, database, payments, email, error tracker
- [ ] Secrets live only in the hosting settings and the password manager; the pipeline's secret scan is passing; rotation dates are recorded
- [ ] Automated dependency updates are merged weekly; a high-severity advisory is handled within two days
- [ ] The admin database role was not used this month, or each use has a reason in the audit log
- [ ] The clinic-isolation tests ran in the pipeline on the latest release
- [ ] Error reports and logs contain no patient names, emails or phone numbers (spot check monthly)
- [ ] A new table without an isolation policy fails the build (check after any schema change)

## 10. Where to learn more

The glossary at the end of [DESIGN.md](DESIGN.md) explains the technical terms used here, and its further-reading appendix links to short illustrated guides on each topic.

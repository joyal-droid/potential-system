# Messaging and asynchronous work

When to move work out of the request, what to move it into, and how to keep it correct when messages are delivered twice, late or out of order.

## Contents

1. When to go asynchronous
2. The ladder of options
3. Delivery guarantees
4. Idempotency
5. Publishing reliably: the outbox
6. Retries and dead letters
7. Ordering
8. Multi-step processes
9. Scheduled jobs
10. Backpressure
11. Designing events
12. What to monitor

## 1. When to go asynchronous

Move work out of the request when any of these is true:

- It takes longer than about a second (reports, media processing, imports).
- It calls a third party that can be slow or down (email, payment follow-ups, webhooks out).
- One action triggers many (notify followers, update several read models).
- It runs on a schedule.
- Traffic arrives in bursts that the downstream cannot absorb at the same rate.

The request then does the minimum: validate, record the intent durably, answer. The rest happens in a worker. Tell the client how to find out the result: a status endpoint, a push update, or an email.

## 2. The ladder of options

Start at the first rung that works. Each step up adds something to operate.

| Rung | What | Good for | Limits |
|---|---|---|---|
| 1 | A jobs table in the primary database, polled by a worker (most frameworks have a library) | Load S and much of M; jobs enqueue in the same transaction as the data change | Throughput of the database; long-running jobs need care |
| 2 | A managed cloud queue | Simple, cheap, very reliable job distribution | Limited routing and ordering; enqueue is not transactional with the database |
| 3 | A message broker | Routing, priorities, request-reply, many job types | A cluster to run unless managed |
| 4 | A streaming log (Kafka class) | Several independent consumers of the same events, replay, high sustained volume | Real operational weight; partitions and consumer groups to understand |
| 5 | A durable workflow engine | Long-running business processes with waits, timers, human steps and compensation | A new programming model |

A cache's list or pub-sub feature is not a durable queue unless persistence is configured; do not put work there that must not be lost.

## 3. Delivery guarantees

| Guarantee | Meaning | Fits |
|---|---|---|
| At most once | May be lost, never repeated | Metrics, best-effort notifications |
| At least once | Never lost, may repeat | Almost everything, with idempotent handlers |
| Exactly once | The effect happens once | Achieved as at-least-once delivery plus idempotent processing. Treat a product claim of "exactly once" as scoped to that product's boundary |

Assume duplicates. Assume delay. Design every consumer so that processing the same message twice is harmless.

## 4. Idempotency

An operation is idempotent when doing it twice has the same effect as doing it once.

- **Natural idempotency**: "set status to shipped", an upsert by key, "delete if exists". Prefer these shapes.
- **Idempotency keys**: the caller sends a unique key with each logical operation. The server stores the key with the result, in the same transaction as the effect, and returns the stored result when the key is seen again. Required for payments, order creation, and any create-something call a client may retry.
- **Processed-message table**: a consumer records each message ID it has handled, in the same transaction as its work, and skips repeats.
- **State checks**: before acting, check that the record is still in the state that makes the action valid.

Keys need a scope (per user or account) and a lifetime (hours to days).

## 5. Publishing reliably: the outbox

Writing to the database and then publishing a message are two steps; a crash between them loses the message or publishes a lie.

1. In the same database transaction as the business change, insert a row into an `outbox` table describing the event.
2. A relay process reads unsent rows, publishes them, and marks them sent. It may publish twice after a crash, which idempotent consumers absorb.

A jobs table in the same database (rung 1) gives this for free. Reading the database's change log (change data capture) is the same idea without the extra table.

## 6. Retries and dead letters

- Retry transient failures with exponential backoff, a cap and random jitter. Do not retry failures that will not change (validation errors).
- Limit attempts. After the limit, move the message to a dead-letter queue, alert a human, and provide a way to inspect and replay it.
- One poisonous message must not block the rest: isolate it after a few failures.
- Retry in one layer only. A retry in the client, the gateway and the service multiplies load on a struggling dependency.
- Give every job a timeout so a stuck one frees its worker.

## 7. Ordering

- Global ordering is expensive and rarely needed. Ask what actually must be ordered: usually the events of one entity (one account, one document, one order).
- Get per-entity order by routing all messages with the same key to the same partition or group and processing each key serially.
- Where order cannot be guaranteed, make handlers tolerate it: carry a version or timestamp and ignore anything older than what is stored.

## 8. Multi-step processes

When a business action spans several services or providers (reserve stock, charge the card, book the courier):

- Do not use a transaction across them. Use a **saga**: a sequence of local steps, each with a compensating step that undoes it.
- Prefer an **orchestrator** (one component that drives the steps and records progress) for anything involving money or more than three steps: there is one place to see what happened.
- Make each step idempotent and each compensation safe to repeat.
- Decide what the user sees while the process is in flight ("payment processing"), and what happens if it is stuck.

**Why not one big transaction across systems?** A *two-phase commit* asks every participant to promise, then tells them all to commit. It works inside one database product; across services and third parties it is slow, blocks everyone while any participant is unreachable, and is not offered by payment or email providers at all. That is why multi-step processes use the saga approach above: local transactions, each with an undo step.

## 9. Scheduled jobs

- Make them idempotent and safe to run late, twice or after a missed run.
- Ensure a single run across instances: a scheduler service, a database advisory lock, or a unique row per period.
- Process in batches with a checkpoint so a failure resumes rather than restarts.
- Alert on a job that did not run, not only on one that failed.

## 10. Backpressure

A queue hides overload until it explodes.

- Bound queues, and decide what happens when they are full: reject new work with a clear error, or shed the least important.
- Limit worker concurrency to what the database and third parties can take; respect their rate limits.
- Scale workers on queue depth or on the age of the oldest message.
- Separate queues by priority so a bulk import cannot starve password-reset emails.

## 11. Designing events

- Name events as facts in the past tense: `OrderPlaced`, `PaymentFailed`.
- Include the IDs and the fields consumers need, a unique event ID, the time it happened, and a schema version.
- Evolve schemas additively. Consumers ignore fields they do not know.
- Keep large payloads out: store the file or document and send a reference.
- Do not put secrets or unnecessary personal data in events; they are copied and retained.

## 12. What to monitor

- Queue depth and, more usefully, the age of the oldest message.
- Processing rate, failure rate, retry count.
- Dead-letter queue size (alert when it is not zero).
- For streams: consumer lag per partition.
- For scheduled jobs: last successful run.

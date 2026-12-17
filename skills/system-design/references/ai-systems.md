# Systems with AI features

How to design products that call language models or serve machine-learning models: when to use which pattern, how to keep cost and latency in hand, and how to keep the feature safe and testable. Model names, prices and limits change monthly; confirm them on the day and write the check date in the design.

## Contents

1. Start with the simplest thing
2. Reference shape
3. Hosted or self-hosted models
4. Retrieval (RAG)
5. Agents and tools
6. Cost and latency
7. Evaluation
8. Guardrails
9. Classic machine learning
10. Right-sizing AI

## 1. Start with the simplest thing

Climb this ladder only when the rung below fails a measured test.

| Rung | Approach | Good for |
|---|---|---|
| 1 | One model call with a clear prompt and examples | Classification, extraction, summarising, drafting |
| 2 | Structured output with validation and a retry | Anything the code must parse |
| 3 | Retrieval: fetch relevant documents and put them in the prompt | Answers grounded in your own or current data |
| 4 | A fixed chain of calls (plan, then act; draft, then check) | Multi-step tasks with a known shape |
| 5 | An agent: the model chooses tools in a loop | Open-ended tasks where the steps cannot be known in advance |
| 6 | Fine-tuning or training a model | A narrow task with a lot of examples, where prompting has plateaued or cost per call must drop |

Many "AI features" are rung 1 or 2. An agent where one call would do is overbuilding.

## 2. Reference shape

- **One internal model interface.** All model calls go through one small module that holds provider keys, timeouts, retries, logging, cost accounting and the choice of model. Swapping or routing models later then touches one place.
- **Prompts are code.** Version them in the repository, review changes, test them.
- **Long calls are asynchronous or streamed.** Stream tokens to the user (server-sent events fit well) or run the job in a worker and notify; do not hold a request open for a minute.
- **Store the conversation and results** in the main database like any other data, with the same privacy rules.
- **Log every call**: prompt version, model, tokens, latency, cost, outcome. Without this neither quality nor the bill can be explained.

## 3. Hosted or self-hosted models

| Choice | Choose when | Costs |
|---|---|---|
| A hosted model API | The default. Best quality per unit of effort, no infrastructure | Pay per token; data leaves your environment (check the provider's retention and training terms, and regional options) |
| A hosted model through your cloud provider | Data must stay inside an existing cloud agreement or region | Similar per-token pricing; fewer models |
| Open-weight models you host | Data may not leave your environment at all, very high steady volume makes owned capacity cheaper, or you need to customise the model | GPU capacity, serving software, scaling and upgrades become your job |

Self-hosting is rarely justified for a small team by cost alone. Decide on data constraints first, then on volume.

## 4. Retrieval (RAG)

Use retrieval when answers must come from specific documents or current data.

- **Ingestion**: split documents into passages with their source and metadata, compute embeddings, store them. Re-run when documents change; keep the pipeline idempotent.
- **Store**: start with a vector extension in the main database. Move to a dedicated vector database at millions of vectors or when filtering and latency demand it.
- **Retrieval quality matters more than the model.** Combine keyword and vector search, filter by metadata (tenant, permissions, date), and re-rank the top results.
- **Enforce access control at retrieval time**: a user must never receive passages from documents they cannot open.
- **Ground and cite**: instruct the model to answer from the passages and return which ones it used; show sources to the user.
- **Evaluate retrieval separately** from generation: does the right passage appear in the top results?

## 5. Agents and tools

- Give the model a small set of well-described tools with typed inputs. Fewer, clearer tools work better than many overlapping ones.
- Use a standard tool protocol where the ecosystem supports it, so tools are reusable across models and clients.
- **Tools act with the user's permissions, never more.** The model's output is untrusted input to the tool.
- Bound the loop: a maximum number of steps, a time limit and a spending limit per task.
- Require confirmation from a person for actions that cannot be undone: sending, paying, deleting, publishing.
- Make tool calls idempotent, since the loop may retry.
- Keep state outside the model (database rows, files); context is not durable storage.
- Record the whole trajectory for debugging and evaluation.

**Connecting tools through a standard.** The Model Context Protocol (MCP) is a common way to expose tools and data sources to models, so the same connector works across assistants. Use it when you want several AI clients to reach your system, or when a ready-made connector exists for a system you need. The rules above do not change: each tool runs with the user's permissions, input from tools is data and never instructions, and anything irreversible is confirmed by a person.

## 6. Cost and latency

- **Route by difficulty**: a small fast model for simple, high-volume steps; a larger one only where quality requires it.
- **Cache**: use the provider's prompt caching for long shared prefixes (system prompt, documents); cache whole responses for repeated identical requests.
- **Trim context**: send what the task needs. Long contexts cost money and can lower quality.
- **Batch** work that is not urgent where the provider offers a discounted batch interface.
- **Cap spending** per user, per tenant and per day; rate-limit the feature; alert on a jump.
- **Handle provider limits and outages**: timeouts, backoff on rate-limit errors, a queue for non-urgent work, and a fallback model or a clear "try again" message.
- Put token and cost estimates in the capacity section: calls per user per day, tokens in and out per call, price per million tokens on the day checked.

## 7. Evaluation

A feature built on a model has no compiler to say it still works. Tests are the only way to change prompts or models with confidence.

- Build a set of representative cases with expected properties before tuning anything, including hard and adversarial ones.
- Score automatically where possible (exact fields, format, citations present), and with a rubric judged by a model or a person where not.
- Run the set in CI on every prompt or model change; track the score over time.
- Sample real traffic for review; turn failures into new test cases.
- Decide the acceptable error rate from the cost of a wrong answer.

## 8. Guardrails

- **Treat everything the model reads as potentially hostile.** Text from users, web pages, documents and tool results can contain instructions (prompt injection). Never let retrieved or user content change what the system is permitted to do; enforce permissions in code.
- **Validate outputs** before acting on them: schema, allowed values, business rules.
- **Keep secrets and other users' data out of prompts.**
- **Filter** inputs and outputs where the product requires it; log and review what is blocked.
- **Human review** where a wrong answer causes harm: money, health, legal, safety.
- **Say that it is AI** and make it easy to reach a person or correct a result.

## 9. Classic machine learning

For recommendation, ranking, fraud scoring and prediction from your own data:

- Separate the **offline** side (data collection, feature computation, training, evaluation) from the **online** side (serving predictions within a latency budget).
- Many systems follow the same funnel: generate a few thousand candidates cheaply, filter, rank with a heavier model, then apply business rules.
- Compute features the same way for training and serving; a mismatch silently ruins quality.
- Ship behind an experiment; compare against the simple baseline.
- Monitor prediction quality and input drift after launch; plan retraining.
- Start with a heuristic or a simple model. It sets the baseline and is often enough.

## 10. Right-sizing AI

| Smell | Do instead |
|---|---|
| A multi-agent system for a task with fixed steps | A chain of calls |
| A vector database for a few hundred documents | Put them in the prompt, or use the database's vector extension |
| Fine-tuning before any evaluation set exists | Build the evaluation set, then improve prompts and retrieval |
| Self-hosted models with no data constraint and low volume | A hosted API |
| No spending cap, no logging | Add both before launch |
| Model output executed or sent without checks | Validate, and confirm irreversible actions |

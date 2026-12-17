# APIs and real-time communication

Interfaces are promises. This file covers choosing an API style, the conventions that keep an API safe to depend on, and how to deliver live updates.

## Contents

1. Choosing a style
2. Conventions for HTTP APIs
3. API security
4. Rate limiting
5. Real-time options
6. Webhooks
7. File transfer
8. Gateways

## 1. Choosing a style

| Style | Choose when | Mind |
|---|---|---|
| REST over HTTP with JSON | The default: public APIs, web and mobile clients, simple caching | Several round trips for composite screens |
| Typed RPC within one codebase (shared types between client and server) | One team owns both ends in one language | Not a public contract |
| GraphQL | Several clients with divergent data needs; aggregating many backends | Query cost control, caching and authorisation per field are your job |
| gRPC | Service-to-service calls at scale, streaming, strict contracts | Poor fit for browsers without a proxy |
| Webhooks | Telling other systems that something happened | Delivery, retries and verification (section 6) |
| Events on a queue or log | Decoupled reactions inside the system | `messaging-and-async.md` |

Pick one primary style. Describe it in a machine-readable contract (OpenAPI, a GraphQL schema, protobuf files) kept in the repository.

## 2. Conventions for HTTP APIs

- **Resources are nouns** (`/orders/123/items`); methods carry the verb. GET never changes state.
- **Status codes mean what they say**: 2xx success, 4xx the caller must change something, 5xx the server failed. Use 409 for conflicts, 422 for validation, 429 for rate limits.
- **One error shape everywhere**: a stable machine-readable code, a human message, the field at fault, a request ID.
- **Pagination on every list**, with a maximum page size. Use a cursor ("after this key") rather than an offset for large or changing sets.
- **Idempotency keys** on every POST that creates or charges something, so a retried request cannot act twice.
- **Versioning**: evolve by adding fields; never remove or change the meaning of one within a version. When a breaking change is unavoidable, release a new version, announce a retirement date for the old one and monitor who still uses it.
- **Timestamps** in ISO 8601 UTC; **IDs** opaque strings; **money** as integer minor units with a currency.
- **Concurrency control** for edits: return a version or ETag and reject updates based on a stale one.
- **Consistency** in naming, casing and filtering across the whole API matters more than which convention is chosen.

## 3. API security

Access control failures are the most common serious web vulnerability. Check on the server, on every request, that this caller may act on this specific object.

| Caller | Authenticate with |
|---|---|
| Your own web app | A session in a secure, HTTP-only, same-site cookie, with protection against cross-site request forgery |
| Your own mobile app, or third-party apps acting for a user | OAuth 2 and OpenID Connect using the authorization-code flow with PKCE; short-lived access tokens and rotating refresh tokens |
| Another server (yours or a customer's) | Scoped API keys, stored hashed, shown once, revocable; or client-credentials tokens |
| Incoming webhooks | A signature over the body with a shared secret, plus a timestamp |

Also:

- Validate every input against a schema; reject unknown fields where practical.
- Return only the fields the caller may see; do not rely on the client to hide data.
- Keep tokens and secrets out of URLs and logs.
- Restrict cross-origin access to the origins that need it.
- Use TLS everywhere, including between internal services.
- Log who did what to which object for sensitive operations.

Avoid the legacy OAuth flows (implicit, and passing the user's password to the client). Token-based sessions that cannot be revoked need short lifetimes.

## 4. Rate limiting

- Limit per user, per API key and per IP address, with different budgets for cheap and expensive endpoints.
- A token bucket (a steady refill rate with a burst allowance) suits most cases.
- Answer 429 with a `Retry-After` header; document the limits.
- Enforce as far out as possible: at the CDN or gateway for crude protection, in the application for per-account fairness. Share counters in a cache when there are several instances.
- Protect expensive and sensitive actions hardest: login, password reset, signup, search, exports, anything that sends email or money.

**The common limiting methods.** A fixed window counts requests per calendar minute: simple, but allows a double burst at the boundary. A sliding window counts the last sixty seconds from now, which removes that burst for a little more bookkeeping. A token bucket refills permits at a steady rate and lets short bursts through, which suits APIs used by real clients. A leaky bucket drains at a constant rate and smooths bursts, which suits protecting a fragile downstream. Pick the token bucket unless you have a reason; most platforms and gateways implement it for you.

## 5. Real-time options

Choose the simplest mechanism that meets the freshness the product needs.

| Mechanism | How it works | Choose when |
|---|---|---|
| Polling | The client asks every N seconds | Updates may be seconds late; few clients; simplest by far |
| Long polling | The server holds the request until there is news | Near-real-time without new infrastructure |
| Server-sent events | One long-lived HTTP stream, server to client | Live feeds, notifications, progress, streamed AI output. Works through ordinary HTTP infrastructure |
| WebSocket | A two-way persistent connection | Chat, collaboration, games, live trading screens |
| WebRTC | Peer-to-peer media and data | Voice and video calls |
| Push notifications | Through the platform's push service | Reaching a device when the app is closed |

Designing for persistent connections:

- Each instance holds a limited number of connections, so at scale this becomes its own tier of gateway servers with a publish-subscribe backplane to route a message to whichever instance holds the recipient.
- Store the message first, then deliver. On reconnect the client asks for everything after the last ID it saw. The stored history, not the socket, is the guarantee.
- Send heartbeats, detect dead connections, reconnect with backoff and jitter.
- Authenticate at connection time and re-check authorisation for each subscription.
- For a small team at load S or M, a managed real-time service (often part of the backend platform) avoids running this tier at all.

## 6. Webhooks

**Sending**

- Sign each delivery; include an event ID, a timestamp and the event type.
- Deliver from a queue with retries and backoff over hours or days; disable an endpoint that keeps failing and tell its owner.
- Send IDs and let the receiver fetch details, when payloads are sensitive or large.

**Receiving**

- Verify the signature and the timestamp before anything else.
- Record the event ID and ignore repeats; providers resend.
- Answer quickly with 2xx, then process from a queue.
- Do not trust order of arrival; fetch the current state from the provider when it matters.

## 7. File transfer

- Uploads go straight from the client to object storage with a short-lived signed URL; the API only issues the URL and records the result.
- Use multipart or resumable uploads for large files.
- Validate type and size, scan where the risk warrants it, and process asynchronously.
- Downloads of private files use signed, expiring URLs through the CDN.

## 8. Gateways

A load balancer plus middleware in the application covers authentication, rate limiting and routing for one backend. Add a gateway product when several backends sit behind one public API, when partners need keys, quotas and usage reports, or when policies must be uniform across teams. A backend-for-frontend per client type is justified only when clients need truly different data shapes.

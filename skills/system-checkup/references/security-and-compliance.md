# Security, privacy and compliance

Security is part of the design, not a phase after it. This file gives the decisions to make, the defaults to hold to, and what the common regulations change in the architecture. It is engineering guidance, not legal advice: for regulated products, say that a qualified person must confirm the obligations.

## Contents

1. A short threat model
2. Authentication
3. Authorization
4. Data protection
5. Secrets and keys
6. Application and API hardening
7. Infrastructure and supply chain
8. Logging, detection and response
9. What regulations change
10. Security by criticality

## 1. A short threat model

Spend twenty minutes on this for any real product; an hour or more at criticality C2.

1. **What are we protecting?** List the valuable things: customer data, money, credentials, availability, reputation.
2. **Who might attack, and from where?** Anonymous internet users, logged-in users probing others' data, a compromised dependency, a leaked key, an insider.
3. **Walk the data-flow diagram.** At each boundary ask: could someone pretend to be another, alter data, deny an action, read what they should not, knock it over, or gain more rights?
4. **Rank and decide.** For the top five to ten threats, record the mitigation in the design or accept the risk explicitly.

The categories that cause most real incidents, in the current OWASP Top 10: broken access control, security misconfiguration, software supply chain failures, cryptographic failures, injection, insecure design, authentication failures, software or data integrity failures, logging and alerting failures, and mishandled error conditions. Use the list as a checklist for the design.

## 2. Authentication

Do not build it. Use the hosting platform's identity service, a hosted identity provider or the framework's maintained authentication library.

| Decision | Default |
|---|---|
| Sign-in methods | Email with a magic link or one-time code, social sign-in, or passkeys. Passwords only if needed |
| If passwords are used | Follow current NIST guidance: favour length over composition rules (15 or more characters when it is the only factor), accept long passphrases, no forced periodic changes, check against known-breached passwords, allow password managers and paste, throttle attempts. Store only a salted hash from a slow password-hashing scheme (Argon2id, scrypt or bcrypt), never a fast hash |
| Second factor | Offer it to everyone; require it for administrators and at C2. Prefer passkeys or authenticator apps to text messages |
| Sessions for a web app | Server-side session with a random ID in a secure, HTTP-only, same-site cookie; rotate on sign-in; expire |
| Tokens for APIs and mobile | Short-lived access tokens with rotating refresh tokens, via the authorization-code flow with PKCE. Self-contained tokens cannot be revoked easily, so keep them short |
| Business customers | Single sign-on through OpenID Connect or SAML, usually a paid-tier feature |
| Service to service | Platform identities or short-lived credentials, not long-lived shared secrets |

Protect the account-recovery path as carefully as sign-in; it is the usual way around a strong login.

## 3. Authorization

- **Deny by default.** Every endpoint and every query states who may use it.
- **Check on the server, per object.** "Is this user allowed to read *this* invoice?", not merely "is this user logged in?". Missing object-level checks are the most common serious flaw.
- **Start with roles** (owner, admin, member, viewer) scoped to a tenant or workspace. Add attribute- or relationship-based rules only when roles cannot express the need (sharing individual documents, hierarchies).
- **Centralise the rule logic** in one module or policy layer so it can be tested and audited; do not scatter `if` statements.
- **Tenant isolation** is an authorization rule that must be impossible to forget: scope every query by tenant in one shared place, and add row-level security in the database as a second line where the platform supports it.
- **Least privilege for operators too**: separate admin accounts, logged admin actions, time-limited access to production data.

**Roles or attributes.** Start with role-based access control (RBAC): a handful of named roles, each with a fixed set of permissions. Move to attribute-based rules (ABAC), where the decision also looks at properties of the user and the record ("managers may approve expenses in their own department under 5,000"), only when roles start to multiply to express such conditions. Either way the check happens on the server, for the specific record.

## 4. Data protection

| Class | Examples | Handling |
|---|---|---|
| Public | Marketing pages | Integrity only |
| Internal | Business data, logs | Access control |
| Personal | Names, emails, addresses, usage tied to a person | Minimise, restrict access, support export and deletion, keep out of logs |
| Sensitive | Passwords, payment data, health data, government IDs, precise location | Avoid holding it if a provider can; otherwise encrypt at field level, log access, separate storage |

- **In transit**: TLS everywhere, including internal hops and database connections.
- **At rest**: turn on the platform's storage encryption. For sensitive fields add application-level encryption with managed keys, so a database dump alone is not enough.
- **Do not collect what you do not need.** The cheapest data to protect is the data you never stored.
- **Tokenise through a provider**: card numbers stay with the payment provider (hosted checkout), which keeps most of the card-security standard out of your systems.
- **Mask and minimise in non-production**: no real personal data in development or staging without masking.
- **Logs and analytics** must not contain secrets, tokens or sensitive personal data.

**How managed encryption works, in one paragraph.** Providers use envelope encryption: each piece of data is encrypted with its own data key, and the data keys are themselves encrypted with a master key held in a key management service (KMS) that never releases it. You get encryption at rest by turning it on. Add your own layer (encrypting a particular field in the application with a KMS-held key) only for the few fields whose exposure would be severe, such as identity numbers or access tokens for other systems, because it makes searching and migrating that field harder.

## 5. Secrets and keys

- Keep secrets in the platform's secret store or a secrets manager, injected at runtime. Never in the repository, the container image or client-side code.
- Scan the repository and its history for secrets in CI.
- One secret per environment and per service; rotate on a schedule and immediately when someone leaves or a leak is suspected.
- Prefer short-lived, automatically issued credentials to long-lived keys.
- Anything shipped to a browser or mobile app is public. Keys that must stay secret live on the server.

## 6. Application and API hardening

- Validate input at the boundary against a schema; encode output for its context.
- Use parameterised queries or the data-access library's safe interface. Never build queries by joining strings.
- Rate-limit login, signup, password reset, and anything expensive or that sends messages.
- Set standard security headers and a content security policy; restrict cross-origin access.
- Fail closed: an error in a permission check denies access. Do not leak stack traces or internal details in error responses.
- Treat uploaded files as hostile: check type and size, store outside the web root, serve from a separate origin.
- For features built on language models, see the guardrails section of `ai-systems.md`.

**Attacks through the browser.** Modern frameworks defend against these by default; the design's job is not to switch the defences off.

- **Cross-site scripting (XSS)**: an attacker gets their script to run in another user's page. Let the framework escape everything it renders, never build HTML from user input by hand, sanitise any rich text with a maintained library, and add a content security policy.
- **Cross-site request forgery (CSRF)**: another site makes the user's browser send a request with their cookies. Use same-site cookies and the framework's anti-forgery tokens for anything that changes data. APIs that authenticate with a header token instead of a cookie are not exposed to this.
- **Clickjacking and open redirects**: forbid framing of your pages, and only redirect to addresses on an allow-list.

## 7. Infrastructure and supply chain

- The database and internal services are not reachable from the public internet. Only the load balancer or platform edge is.
- Each service gets its own narrowly scoped cloud permissions; no shared administrator keys in applications.
- Pin dependency versions with a lock file, update them on a schedule with an automated tool, and scan for known vulnerabilities in CI.
- Build from a minimal base image; run as a non-root user.
- Protect the pipeline: required reviews or checks on the main branch, limited who can deploy, protected secrets in CI.
- Everyone with access uses individual accounts with two-factor sign-in, including for the code host, the cloud console and the domain registrar.

**Floods and hostile traffic.** A distributed denial-of-service (DDoS) attack tries to exhaust the system with traffic. Small systems do not fight this themselves: keep every public endpoint behind the hosting platform or a CDN that absorbs floods, add rate limits (`api-and-realtime.md`), and never expose the database or admin tools to the internet. A web application firewall (WAF), which filters requests matching known attack patterns, earns its place when you have public forms or APIs under real attack, or when a compliance standard asks for one; most platforms offer a managed one.

**Zero trust, at small scale.** The idea is that being "inside the network" proves nothing: every call authenticates and is authorised for what it does. For a small system this means three habits: internal endpoints and admin pages require sign-in like everything else, services use their own credentials with the least access they need, and nothing is trusted because of the address it came from.

## 8. Logging, detection and response

- Record security-relevant events: sign-ins and failures, permission changes, access to sensitive data, administrative actions, with who, what, when and from where.
- Alert on the obvious signs: a spike in failed logins or 403 responses, a new administrator, a large export.
- Keep audit logs where the application cannot alter them.
- Have a short incident plan: who decides, how to revoke keys and sessions, how to restore, who must be told and how quickly. Several privacy laws set deadlines for reporting a breach.

## 9. What regulations change

Identify which apply from the kind of data and where users are. Then translate them into design decisions.

| Regime | Applies when | Architectural consequences |
|---|---|---|
| Privacy law (GDPR and similar) | Personal data of people in those jurisdictions | A lawful basis and consent where needed; data minimisation; export and deletion paths; records of processors; breach notification; attention to where data is stored and transferred |
| Card payments standard (PCI DSS) | Card numbers touch your systems | Use hosted checkout or tokenisation so they do not. Holding card data yourself brings a heavy audit scope |
| Health data rules (HIPAA and similar) | Health information linked to a person | Providers that will sign the required agreements; encryption; access logging; strict access control; regional hosting |
| Assurance reports (SOC 2, ISO 27001) | Business customers ask for them | Documented controls: access reviews, change management, logging, backups, incident response. Mostly discipline rather than architecture, easier if designed in |
| Children's data, financial services, sector rules | The product targets them | Specialist advice before design is final |

State in the design which regimes were assumed to apply, what each changed, and that the assumption needs confirmation.

## 10. Security by criticality

| Level | Minimum |
|---|---|
| C0 | Proven authentication, TLS, secrets out of the repository, platform encryption at rest, dependency updates, backups |
| C1 | All of C0, plus per-object authorization tests, rate limiting, second factor for admins, an audit trail for admin actions, secret scanning and dependency scanning in CI, a deletion path for personal data, a written incident plan |
| C2 | All of C1, plus a recorded threat model, field-level encryption for sensitive data, logged access to sensitive data, separation of duties for production access, tested recovery, an independent security review or penetration test before launch |

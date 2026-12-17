---
tags: [system-checkup]
max_turns: 40
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, WebSearch, WebFetch]
---

We take card payments through a provider for about 20,000 users. Everything runs on one VPS with Postgres on the same box. Backups aren't configured yet and the API keys are in config.py in the repo. Are we okay?

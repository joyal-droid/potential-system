#!/usr/bin/env python3
"""Detect the existing stack of a repository from its manifests and config files.

Read-only and offline. Never opens `.env` or other secret files: for environment
hints it reads only the key names in `.env.example`-style files.

    scan_repo.py [path] [--format json|md] [--max-files 20000]

Output lists detected languages, frameworks, data stores, messaging, infrastructure,
hosting, CI, API styles and existing architecture docs, each with the files that are
the evidence. Treat it as a starting inventory to confirm, not as ground truth.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

SKIP_DIRS = {
    ".git", "node_modules", "vendor", "dist", "build", "out", "target", ".next", ".nuxt", ".svelte-kit",
    ".venv", "venv", "env", "__pycache__", ".tox", ".mypy_cache", ".pytest_cache", ".gradle", ".idea",
    ".vscode", "coverage", ".terraform", "Pods", "DerivedData", ".dart_tool", "bin", "obj", ".cache",
    ".turbo", ".parcel-cache", "bower_components", "site-packages",
}
MAX_READ_BYTES = 400_000

EXT_LANG = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".py": "Python", ".go": "Go", ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin", ".rb": "Ruby",
    ".php": "PHP", ".rs": "Rust", ".cs": "C#", ".swift": "Swift", ".dart": "Dart", ".ex": "Elixir",
    ".exs": "Elixir", ".scala": "Scala", ".c": "C", ".h": "C", ".cpp": "C++", ".cc": "C++", ".hpp": "C++",
    ".sql": "SQL", ".vue": "Vue", ".svelte": "Svelte", ".sh": "Shell", ".tf": "HCL", ".m": "Objective-C",
}

# (category, technology) keyed by dependency name. Matched against exact names and,
# when the key ends with '*', as a prefix.
DEPS = {
    # web / mobile front ends
    "next": ("frontend", "Next.js"), "react": ("frontend", "React"), "vue": ("frontend", "Vue"),
    "nuxt": ("frontend", "Nuxt"), "svelte": ("frontend", "Svelte"), "@sveltejs/kit": ("frontend", "SvelteKit"),
    "@angular/core": ("frontend", "Angular"), "@remix-run/*": ("frontend", "Remix"), "astro": ("frontend", "Astro"),
    "solid-js": ("frontend", "SolidJS"), "react-native": ("mobile", "React Native"), "expo": ("mobile", "Expo"),
    "electron": ("desktop", "Electron"), "tailwindcss": ("frontend", "Tailwind CSS"), "htmx.org": ("frontend", "htmx"),
    "flutter": ("mobile", "Flutter"),
    # back-end frameworks
    "express": ("backend", "Express"), "fastify": ("backend", "Fastify"), "@nestjs/core": ("backend", "NestJS"),
    "hono": ("backend", "Hono"), "koa": ("backend", "Koa"), "django": ("backend", "Django"),
    "flask": ("backend", "Flask"), "fastapi": ("backend", "FastAPI"), "starlette": ("backend", "Starlette"),
    "litestar": ("backend", "Litestar"), "rails": ("backend", "Ruby on Rails"), "sinatra": ("backend", "Sinatra"),
    "laravel/framework": ("backend", "Laravel"), "symfony/framework-bundle": ("backend", "Symfony"),
    "github.com/gin-gonic/gin": ("backend", "Gin"), "github.com/labstack/echo*": ("backend", "Echo"),
    "github.com/gofiber/fiber*": ("backend", "Fiber"), "github.com/go-chi/chi*": ("backend", "chi"),
    "spring-boot*": ("backend", "Spring Boot"), "io.quarkus*": ("backend", "Quarkus"),
    "io.micronaut*": ("backend", "Micronaut"), "io.ktor*": ("backend", "Ktor"),
    "axum": ("backend", "Axum"), "actix-web": ("backend", "Actix Web"), "rocket": ("backend", "Rocket"),
    "microsoft.aspnetcore*": ("backend", "ASP.NET Core"), "phoenix": ("backend", "Phoenix"),
    # API styles
    "graphql": ("api", "GraphQL"), "@apollo/server": ("api", "GraphQL"), "apollo-server": ("api", "GraphQL"),
    "strawberry-graphql": ("api", "GraphQL"), "graphene": ("api", "GraphQL"), "@trpc/server": ("api", "tRPC"),
    "grpcio": ("api", "gRPC"), "@grpc/grpc-js": ("api", "gRPC"), "google.golang.org/grpc": ("api", "gRPC"),
    "tonic": ("api", "gRPC"), "socket.io": ("api", "WebSocket (Socket.IO)"), "ws": ("api", "WebSocket"),
    "channels": ("api", "WebSocket (Django Channels)"),
    # data access and stores
    "prisma": ("data", "Prisma"), "@prisma/client": ("data", "Prisma"), "drizzle-orm": ("data", "Drizzle"),
    "typeorm": ("data", "TypeORM"), "sequelize": ("data", "Sequelize"), "sqlalchemy": ("data", "SQLAlchemy"),
    "alembic": ("data", "Alembic migrations"), "gorm.io/gorm": ("data", "GORM"), "ecto": ("data", "Ecto"),
    "microsoft.entityframeworkcore*": ("data", "Entity Framework Core"), "hibernate*": ("data", "Hibernate"),
    "pg": ("datastore", "PostgreSQL"), "psycopg": ("datastore", "PostgreSQL"), "psycopg2": ("datastore", "PostgreSQL"),
    "psycopg2-binary": ("datastore", "PostgreSQL"), "asyncpg": ("datastore", "PostgreSQL"),
    "github.com/jackc/pgx*": ("datastore", "PostgreSQL"), "npgsql*": ("datastore", "PostgreSQL"),
    "org.postgresql*": ("datastore", "PostgreSQL"), "postgres": ("datastore", "PostgreSQL"),
    "mysql2": ("datastore", "MySQL"), "mysqlclient": ("datastore", "MySQL"), "pymysql": ("datastore", "MySQL"),
    "mongoose": ("datastore", "MongoDB"), "mongodb": ("datastore", "MongoDB"), "pymongo": ("datastore", "MongoDB"),
    "motor": ("datastore", "MongoDB"), "redis": ("datastore", "Redis/Valkey"), "ioredis": ("datastore", "Redis/Valkey"),
    "github.com/redis/go-redis*": ("datastore", "Redis/Valkey"), "better-sqlite3": ("datastore", "SQLite"),
    "sqlite3": ("datastore", "SQLite"), "@libsql/client": ("datastore", "SQLite (libSQL)"),
    "@aws-sdk/client-dynamodb": ("datastore", "DynamoDB"), "cassandra-driver": ("datastore", "Cassandra"),
    "@elastic/elasticsearch": ("datastore", "Elasticsearch"), "elasticsearch": ("datastore", "Elasticsearch"),
    "opensearch-py": ("datastore", "OpenSearch"), "@opensearch-project/opensearch": ("datastore", "OpenSearch"),
    "meilisearch": ("datastore", "Meilisearch"), "typesense": ("datastore", "Typesense"),
    "clickhouse-connect": ("datastore", "ClickHouse"), "@clickhouse/client": ("datastore", "ClickHouse"),
    "neo4j": ("datastore", "Neo4j"), "neo4j-driver": ("datastore", "Neo4j"),
    "pgvector": ("datastore", "pgvector"), "qdrant-client": ("datastore", "Qdrant"),
    "@pinecone-database/pinecone": ("datastore", "Pinecone"), "pinecone-client": ("datastore", "Pinecone"),
    "weaviate-client": ("datastore", "Weaviate"), "chromadb": ("datastore", "Chroma"),
    "@supabase/supabase-js": ("platform", "Supabase"), "supabase": ("platform", "Supabase"),
    "firebase": ("platform", "Firebase"), "firebase-admin": ("platform", "Firebase"),
    "@aws-sdk/client-s3": ("datastore", "S3 object storage"), "boto3": ("cloud", "AWS SDK"),
    "@google-cloud/storage": ("datastore", "Google Cloud Storage"), "@azure/storage-blob": ("datastore", "Azure Blob Storage"),
    # messaging and background work
    "bullmq": ("messaging", "BullMQ (Redis queue)"), "bull": ("messaging", "Bull (Redis queue)"),
    "celery": ("messaging", "Celery"), "rq": ("messaging", "RQ"), "dramatiq": ("messaging", "Dramatiq"),
    "sidekiq": ("messaging", "Sidekiq"), "oban": ("messaging", "Oban"), "pg-boss": ("messaging", "pg-boss"),
    "kafkajs": ("messaging", "Kafka"), "kafka-python": ("messaging", "Kafka"), "confluent-kafka": ("messaging", "Kafka"),
    "github.com/segmentio/kafka-go": ("messaging", "Kafka"), "github.com/ibm/sarama": ("messaging", "Kafka"),
    "spring-kafka": ("messaging", "Kafka"), "kafka-clients": ("messaging", "Kafka"), "org.apache.kafka*": ("messaging", "Kafka"),
    "amqplib": ("messaging", "RabbitMQ"), "pika": ("messaging", "RabbitMQ"), "spring-boot-starter-amqp": ("messaging", "RabbitMQ"),
    "nats": ("messaging", "NATS"), "github.com/nats-io/nats.go": ("messaging", "NATS"),
    "@aws-sdk/client-sqs": ("messaging", "Amazon SQS"), "@google-cloud/pubsub": ("messaging", "Google Pub/Sub"),
    "@temporalio/client": ("messaging", "Temporal"), "temporalio": ("messaging", "Temporal"),
    "go.temporal.io/sdk": ("messaging", "Temporal"), "inngest": ("messaging", "Inngest"),
    "masstransit*": ("messaging", "MassTransit"), "apache-airflow": ("data-pipeline", "Airflow"),
    "dagster": ("data-pipeline", "Dagster"), "prefect": ("data-pipeline", "Prefect"),
    "dbt-core": ("data-pipeline", "dbt"), "pyspark": ("data-pipeline", "Spark"),
    # auth, payments, observability
    "next-auth": ("auth", "Auth.js / NextAuth"), "@auth/core": ("auth", "Auth.js"),
    "@clerk/nextjs": ("auth", "Clerk"), "@clerk/clerk-sdk-node": ("auth", "Clerk"),
    "jsonwebtoken": ("auth", "JSON Web Tokens (jsonwebtoken)"), "jose": ("auth", "JSON Web Tokens (jose)"), "better-auth": ("auth", "Better Auth"),
    "nodemailer": ("email", "Nodemailer (SMTP)"), "resend": ("email", "Resend"), "@sendgrid/mail": ("email", "SendGrid"),
    "passport": ("auth", "Passport"), "devise": ("auth", "Devise"), "django-allauth": ("auth", "django-allauth"),
    "better-auth": ("auth", "Better Auth"), "@auth0/nextjs-auth0": ("auth", "Auth0"), "auth0": ("auth", "Auth0"),
    "@workos-inc/node": ("auth", "WorkOS"), "keycloak-js": ("auth", "Keycloak"),
    "stripe": ("payments", "Stripe"), "@stripe/stripe-js": ("payments", "Stripe"),
    "@sentry/node": ("observability", "Sentry"), "@sentry/nextjs": ("observability", "Sentry"),
    "sentry-sdk": ("observability", "Sentry"), "@opentelemetry/api": ("observability", "OpenTelemetry"),
    "opentelemetry-api": ("observability", "OpenTelemetry"), "go.opentelemetry.io/otel": ("observability", "OpenTelemetry"),
    "prom-client": ("observability", "Prometheus metrics"), "prometheus-client": ("observability", "Prometheus metrics"),
    "dd-trace": ("observability", "Datadog"), "ddtrace": ("observability", "Datadog"),
    # AI / ML
    "@anthropic-ai/sdk": ("ai", "Anthropic API"), "anthropic": ("ai", "Anthropic API"),
    "openai": ("ai", "OpenAI API"), "@google/generative-ai": ("ai", "Google Gemini API"),
    "ai": ("ai", "Vercel AI SDK"), "langchain": ("ai", "LangChain"), "@langchain/core": ("ai", "LangChain"),
    "langgraph": ("ai", "LangGraph"), "llama-index": ("ai", "LlamaIndex"), "llamaindex": ("ai", "LlamaIndex"),
    "@modelcontextprotocol/sdk": ("ai", "Model Context Protocol"), "mcp": ("ai", "Model Context Protocol"),
    "transformers": ("ai", "Hugging Face Transformers"), "torch": ("ai", "PyTorch"),
    "tensorflow": ("ai", "TensorFlow"), "scikit-learn": ("ai", "scikit-learn"),
    # testing
    "jest": ("testing", "Jest"), "vitest": ("testing", "Vitest"), "@playwright/test": ("testing", "Playwright"),
    "cypress": ("testing", "Cypress"), "pytest": ("testing", "pytest"), "rspec": ("testing", "RSpec"),
    "rspec-rails": ("testing", "RSpec"), "junit*": ("testing", "JUnit"), "k6": ("testing", "k6"),
    "locust": ("testing", "Locust"),
}

IMAGE_HINTS = [
    ("postgres", "datastore", "PostgreSQL"), ("postgis", "datastore", "PostgreSQL + PostGIS"),
    ("timescale", "datastore", "TimescaleDB"), ("pgvector", "datastore", "pgvector"),
    ("mysql", "datastore", "MySQL"), ("mariadb", "datastore", "MariaDB"), ("mongo", "datastore", "MongoDB"),
    ("redis", "datastore", "Redis/Valkey"), ("valkey", "datastore", "Redis/Valkey"),
    ("memcached", "datastore", "Memcached"), ("elasticsearch", "datastore", "Elasticsearch"),
    ("opensearch", "datastore", "OpenSearch"), ("clickhouse", "datastore", "ClickHouse"),
    ("cassandra", "datastore", "Cassandra"), ("scylla", "datastore", "ScyllaDB"), ("neo4j", "datastore", "Neo4j"),
    ("minio", "datastore", "S3-compatible object storage"), ("qdrant", "datastore", "Qdrant"),
    ("weaviate", "datastore", "Weaviate"), ("milvus", "datastore", "Milvus"),
    ("meilisearch", "datastore", "Meilisearch"), ("typesense", "datastore", "Typesense"),
    ("rabbitmq", "messaging", "RabbitMQ"), ("kafka", "messaging", "Kafka"), ("redpanda", "messaging", "Redpanda (Kafka API)"),
    ("nats", "messaging", "NATS"), ("temporal", "messaging", "Temporal"), ("localstack", "cloud", "AWS (LocalStack)"),
    ("prometheus", "observability", "Prometheus"), ("grafana", "observability", "Grafana"),
    ("jaeger", "observability", "Jaeger"), ("otel", "observability", "OpenTelemetry Collector"),
    ("nginx", "infra", "nginx"), ("traefik", "infra", "Traefik"), ("caddy", "infra", "Caddy"),
    ("keycloak", "auth", "Keycloak"), ("envoy", "infra", "Envoy"),
]

FILE_HINTS = {
    "vercel.json": ("hosting", "Vercel"), "netlify.toml": ("hosting", "Netlify"), "fly.toml": ("hosting", "Fly.io"),
    "render.yaml": ("hosting", "Render"), "railway.json": ("hosting", "Railway"), "railway.toml": ("hosting", "Railway"),
    "Procfile": ("hosting", "Heroku-style PaaS"), "app.yaml": ("hosting", "Google App Engine"),
    "wrangler.toml": ("hosting", "Cloudflare Workers"), "wrangler.jsonc": ("hosting", "Cloudflare Workers"),
    "wrangler.json": ("hosting", "Cloudflare Workers"), "firebase.json": ("hosting", "Firebase"),
    "amplify.yml": ("hosting", "AWS Amplify"), "serverless.yml": ("hosting", "Serverless Framework"),
    "serverless.yaml": ("hosting", "Serverless Framework"), "sst.config.ts": ("hosting", "SST"),
    "samconfig.toml": ("hosting", "AWS SAM"), "cdk.json": ("iac", "AWS CDK"), "Pulumi.yaml": ("iac", "Pulumi"),
    "Chart.yaml": ("infra", "Helm"), "kustomization.yaml": ("infra", "Kustomize"), "skaffold.yaml": ("infra", "Skaffold"),
    "Tiltfile": ("infra", "Tilt"), "docker-compose.yml": ("infra", "Docker Compose"),
    "docker-compose.yaml": ("infra", "Docker Compose"), "compose.yaml": ("infra", "Docker Compose"),
    "compose.yml": ("infra", "Docker Compose"), "Dockerfile": ("infra", "Docker"),
    ".gitlab-ci.yml": ("ci", "GitLab CI"), "Jenkinsfile": ("ci", "Jenkins"),
    "azure-pipelines.yml": ("ci", "Azure Pipelines"), "bitbucket-pipelines.yml": ("ci", "Bitbucket Pipelines"),
    "turbo.json": ("monorepo", "Turborepo"), "nx.json": ("monorepo", "Nx"), "pnpm-workspace.yaml": ("monorepo", "pnpm workspaces"),
    "lerna.json": ("monorepo", "Lerna"), "WORKSPACE": ("monorepo", "Bazel"), "MODULE.bazel": ("monorepo", "Bazel"),
    "go.work": ("monorepo", "Go workspaces"), "schema.prisma": ("data", "Prisma"),
    "openapi.yaml": ("api", "OpenAPI (REST)"), "openapi.yml": ("api", "OpenAPI (REST)"),
    "openapi.json": ("api", "OpenAPI (REST)"), "swagger.yaml": ("api", "OpenAPI (REST)"),
    "swagger.json": ("api", "OpenAPI (REST)"), "schema.graphql": ("api", "GraphQL"),
    "mkdocs.yml": ("docs", "MkDocs"), "kamal.yml": ("hosting", "Kamal"), "deploy.yml": ("hosting", "Kamal"),
}
ENV_EXAMPLE_NAMES = {".env.example", ".env.sample", ".env.template", ".env.dist", "example.env"}
ENV_KEY_HINTS = [
    ("STRIPE", "payments", "Stripe"), ("SENTRY", "observability", "Sentry"), ("DATADOG", "observability", "Datadog"),
    ("REDIS", "datastore", "Redis/Valkey"), ("MONGO", "datastore", "MongoDB"), ("POSTGRES", "datastore", "PostgreSQL"),
    ("AWS_", "cloud", "AWS"), ("GOOGLE_CLOUD", "cloud", "Google Cloud"), ("GCP_", "cloud", "Google Cloud"),
    ("AZURE_", "cloud", "Azure"), ("OPENAI", "ai", "OpenAI API"), ("ANTHROPIC", "ai", "Anthropic API"),
    ("AUTH0", "auth", "Auth0"), ("CLERK", "auth", "Clerk"), ("SUPABASE", "platform", "Supabase"),
    ("TWILIO", "integration", "Twilio"), ("SENDGRID", "integration", "SendGrid"), ("RESEND", "integration", "Resend"),
    ("KAFKA", "messaging", "Kafka"), ("RABBITMQ", "messaging", "RabbitMQ"), ("ELASTIC", "datastore", "Elasticsearch"),
    ("S3_", "datastore", "S3 object storage"), ("CLOUDFLARE", "cloud", "Cloudflare"),
]
TF_PROVIDERS = {"aws": "AWS", "google": "Google Cloud", "azurerm": "Azure", "cloudflare": "Cloudflare",
                "kubernetes": "Kubernetes", "digitalocean": "DigitalOcean", "hcloud": "Hetzner Cloud",
                "vercel": "Vercel", "fly": "Fly.io", "datadog": "Datadog", "helm": "Helm"}


def _read(path: str) -> str:
    try:
        with open(path, "rb") as fh:
            return fh.read(MAX_READ_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return ""


class Scan:
    def __init__(self, root: str):
        self.root = os.path.abspath(root)
        self.found = defaultdict(lambda: defaultdict(set))  # category -> tech -> evidence files
        self.languages = Counter()
        self.components = {}
        self.env_keys = set()
        self.notes = []
        self.files_seen = 0
        self.truncated = False

    def rel(self, path: str) -> str:
        return os.path.relpath(path, self.root).replace(os.sep, "/")

    def add(self, category: str, tech: str, path: str):
        self.found[category][tech].add(self.rel(path))

    def match_deps(self, names, path: str):
        matched = []
        for raw in names:
            name = raw.strip().lower()
            if not name:
                continue
            hit = DEPS.get(name)
            if hit is None:
                for key, value in DEPS.items():
                    if key.endswith("*") and name.startswith(key[:-1]):
                        hit = value
                        break
            if hit:
                self.add(hit[0], hit[1], path)
                matched.append(hit[1])
        if matched:
            comp = self.components.setdefault(self.rel(os.path.dirname(path)) or ".", {"manifests": [], "stack": set()})
            comp["manifests"].append(os.path.basename(path))
            comp["stack"].update(matched)

    # ---- manifest parsers (deliberately forgiving; regex over full parsers)
    def package_json(self, path):
        try:
            data = json.loads(_read(path))
        except ValueError:
            return
        if not isinstance(data, dict):
            return
        names = []
        for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
            if isinstance(data.get(key), dict):
                names.extend(data[key].keys())
        self.match_deps(names, path)
        if data.get("workspaces"):
            self.add("monorepo", "npm/yarn workspaces", path)
        engines = data.get("engines") if isinstance(data.get("engines"), dict) else {}
        if engines.get("node"):
            self.notes.append(f"{self.rel(path)}: node engine {engines['node']}")

    def python_reqs(self, path):
        text = _read(path)
        names = re.findall(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(?:[=<>!~;@]|$)", text, re.M)
        self.match_deps(names, path)

    def pyproject(self, path):
        text = _read(path)
        names = re.findall(r"[\"']([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(?:[=<>!~^;@ ][^\"']*)?[\"']", text)
        names += re.findall(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*=", text, re.M)
        self.match_deps(names, path)

    def generic_names(self, path, pattern):
        self.match_deps(re.findall(pattern, _read(path), re.M), path)

    def jvm(self, path):
        text = _read(path).lower()
        names = set(re.findall(r"<artifactid>\s*([^<\s]+)\s*</artifactid>", text))
        names |= set(re.findall(r"<groupid>\s*([^<\s]+)\s*</groupid>", text))
        for group, artifact in re.findall(r"[\"']([a-z0-9_.-]+):([a-z0-9_.-]+)(?::[^\"']*)?[\"']", text):
            names.add(group)
            names.add(artifact)
        if "org.springframework.boot" in text:
            names.add("spring-boot")
        if "com.android.application" in text:
            self.add("mobile", "Android (native)", path)
        self.match_deps(names, path)

    def compose(self, path):
        for image in re.findall(r"^\s*image:\s*[\"']?([^\s\"'#]+)", _read(path), re.M):
            low = image.lower()
            for needle, category, tech in IMAGE_HINTS:
                if needle in low:
                    self.add(category, tech, path)
                    break

    def terraform(self, path):
        text = _read(path)
        providers = set(re.findall(r'provider\s+"([a-z0-9_]+)"', text))
        providers |= {m.split("_")[0] for m in re.findall(r'resource\s+"([a-z0-9_]+)"', text)}
        self.add("iac", "Terraform/OpenTofu", path)
        for p in providers:
            if p in TF_PROVIDERS:
                self.add("cloud", TF_PROVIDERS[p], path)

    def yaml_kind(self, path):
        text = _read(path)
        if re.search(r"^apiVersion:\s*\S+", text, re.M) and re.search(r"^kind:\s*(Deployment|StatefulSet|Service|Ingress|CronJob|DaemonSet|Job|HorizontalPodAutoscaler)\b", text, re.M):
            self.add("infra", "Kubernetes manifests", path)
        if re.search(r"^AWSTemplateFormatVersion:|^Transform:\s*AWS::Serverless", text, re.M):
            self.add("iac", "CloudFormation/SAM", path)

    def env_example(self, path):
        for key in re.findall(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]{2,})\s*=", _read(path), re.M):
            self.env_keys.add(key)
            for needle, category, tech in ENV_KEY_HINTS:
                if needle in key:
                    self.add(category, tech, path)

    def dotnet(self, path):
        names = re.findall(r'PackageReference\s+Include="([^"]+)"', _read(path))
        text = _read(path)
        if "Microsoft.NET.Sdk.Web" in text:
            names.append("microsoft.aspnetcore")
        self.match_deps(names, path)

    # ---- walk
    def run(self, max_files: int):
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.endswith(".egg-info"))
            rel_dir = self.rel(dirpath)
            depth = 0 if rel_dir == "." else rel_dir.count("/") + 1
            if depth > 8:
                dirnames[:] = []
                continue
            for name in sorted(filenames):
                self.files_seen += 1
                if self.files_seen > max_files:
                    self.truncated = True
                    return
                path = os.path.join(dirpath, name)
                ext = os.path.splitext(name)[1].lower()
                if ext in EXT_LANG:
                    self.languages[EXT_LANG[ext]] += 1
                self.inspect(path, name, ext, rel_dir)

    def inspect(self, path, name, ext, rel_dir):
        low = name.lower()
        if name in FILE_HINTS:
            if name == "deploy.yml" and not rel_dir.endswith("config"):
                pass
            elif name == "app.yaml" and "runtime:" not in _read(path):
                pass
            else:
                self.add(*FILE_HINTS[name], path)
        if name == "package.json":
            self.package_json(path)
        elif low.startswith("requirements") and ext == ".txt" or name in ("Pipfile",):
            self.python_reqs(path)
        elif name == "pyproject.toml" or name == "setup.py" or name == "setup.cfg":
            self.pyproject(path)
        elif name == "go.mod":
            self.generic_names(path, r"^\s*(?:require\s+)?([a-zA-Z0-9][\w./-]+\.[\w./-]+)\s+v[\d]")
        elif name in ("pom.xml", "build.gradle", "build.gradle.kts"):
            self.jvm(path)
        elif name == "Gemfile":
            self.generic_names(path, r"^\s*gem\s+[\"']([^\"']+)[\"']")
        elif name == "composer.json":
            try:
                data = json.loads(_read(path))
                names = list((data.get("require") or {}).keys()) + list((data.get("require-dev") or {}).keys())
                self.match_deps(names, path)
            except (ValueError, AttributeError):
                pass
        elif name == "Cargo.toml":
            self.generic_names(path, r"^\s*([a-zA-Z0-9_-]+)\s*=\s*(?:\"|\{)")
        elif name == "mix.exs":
            self.generic_names(path, r"\{:([a-z0-9_]+),")
        elif name == "pubspec.yaml":
            self.generic_names(path, r"^\s{2}([a-z0-9_]+):")
        elif ext == ".csproj":
            self.dotnet(path)
        elif low in ("docker-compose.yml", "docker-compose.yaml", "compose.yaml", "compose.yml") or (low.startswith("docker-compose") and ext in (".yml", ".yaml")):
            self.add("infra", "Docker Compose", path)
            self.compose(path)
        elif low.startswith("dockerfile") or low.endswith(".dockerfile"):
            self.add("infra", "Docker", path)
        elif ext == ".tf":
            self.terraform(path)
        elif ext == ".bicep":
            self.add("iac", "Bicep", path)
            self.add("cloud", "Azure", path)
        elif ext == ".proto":
            self.add("api", "gRPC / Protocol Buffers", path)
        elif ext in (".graphql", ".gql"):
            self.add("api", "GraphQL", path)
        elif ext in (".yml", ".yaml"):
            norm = rel_dir + "/"
            if norm.startswith(".github/workflows/"):
                self.add("ci", "GitHub Actions", path)
            elif norm.startswith(".circleci/"):
                self.add("ci", "CircleCI", path)
            elif norm.startswith(".buildkite/"):
                self.add("ci", "Buildkite", path)
            else:
                self.yaml_kind(path)
        elif name in ENV_EXAMPLE_NAMES:
            self.env_example(path)
        elif ext == ".xcodeproj" or name == "Package.swift":
            self.add("mobile", "iOS / Swift", path)
        if low in ("architecture.md", "design.md", "system-design.md") or re.search(r"(^|/)(adr|adrs|decisions)(/|$)", rel_dir + "/"):
            self.add("docs", "existing architecture docs / ADRs", path)
        if re.search(r"(^|/)(migrations|migrate)(/|$)", rel_dir + "/") and ext in (".sql", ".py", ".rb", ".ts", ".js"):
            self.add("data", "schema migrations", os.path.dirname(path))

    def result(self) -> dict:
        categories = {
            cat: [{"name": tech, "evidence": sorted(files)[:5]} for tech, files in sorted(techs.items())]
            for cat, techs in sorted(self.found.items())
        }
        components = [
            {"path": path, "manifests": sorted(set(c["manifests"])), "stack": sorted(c["stack"])}
            for path, c in sorted(self.components.items())
        ]
        deployables = [c for c in components if c["path"] != "."]
        summary = {
            "primary_languages": [name for name, _ in self.languages.most_common(4)],
            "has_code": bool(self.languages),
            "is_monorepo": "monorepo" in self.found or len(deployables) >= 2,
            "component_count": len(components),
            "datastores": sorted(self.found.get("datastore", {})),
            "has_ci": "ci" in self.found,
            "has_iac": "iac" in self.found,
            "has_containers": any(name.startswith("Docker") for name in self.found.get("infra", {})),
            "has_kubernetes": any(k in self.found.get("infra", {}) for k in ("Kubernetes manifests", "Helm", "Kustomize")),
            "has_architecture_docs": "docs" in self.found,
        }
        return {
            "root": self.root,
            "files_scanned": min(self.files_seen, 10**9),
            "truncated": self.truncated,
            "summary": summary,
            "languages": [{"name": n, "files": c} for n, c in self.languages.most_common(12)],
            "components": components,
            "detected": categories,
            "env_keys": sorted(self.env_keys)[:60],
            "notes": self.notes[:20],
        }


def to_markdown(r: dict) -> str:
    s = r["summary"]
    L = [f"### Repository scan: `{r['root']}`", ""]
    if not s["has_code"]:
        L.append("No source code detected. Treat this as a greenfield design.")
        return "\n".join(L) + "\n"
    L.append(f"- Languages: {', '.join(s['primary_languages']) or 'none detected'}")
    L.append(f"- Components with their own manifest: {s['component_count']}{' (monorepo)' if s['is_monorepo'] else ''}")
    L.append(f"- Data stores: {', '.join(s['datastores']) or 'none detected'}")
    L.append(f"- CI: {'yes' if s['has_ci'] else 'no'}; IaC: {'yes' if s['has_iac'] else 'no'}; containers: {'yes' if s['has_containers'] else 'no'}; Kubernetes: {'yes' if s['has_kubernetes'] else 'no'}")
    L.append("")
    L.append("| Category | Technology | Evidence |")
    L.append("|---|---|---|")
    for category, items in r["detected"].items():
        for item in items:
            L.append(f"| {category} | {item['name']} | {', '.join('`' + e + '`' for e in item['evidence'][:3])} |")
    if r["env_keys"]:
        L.append("")
        L.append("Environment keys named in example env files: " + ", ".join(f"`{k}`" for k in r["env_keys"][:25]))
    if r["truncated"]:
        L.append("")
        L.append("_Scan stopped at the file limit; results are partial._")
    return "\n".join(L) + "\n"


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Detect a repository's existing stack from manifests and config files.")
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--format", choices=["json", "md"], default="json")
    ap.add_argument("--max-files", type=int, default=20_000)
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if not os.path.isdir(args.path):
        print(f"scan_repo.py: not a directory: {args.path}", file=sys.stderr)
        return 2
    scan = Scan(args.path)
    scan.run(args.max_files)
    result = scan.result()
    print(to_markdown(result) if args.format == "md" else json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

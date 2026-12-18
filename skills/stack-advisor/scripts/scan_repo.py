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
    ".gd": "GDScript", ".gdshader": "Godot shader", ".clj": "Clojure", ".cljs": "Clojure", ".cljc": "Clojure",
    ".hs": "Haskell", ".erl": "Erlang", ".lua": "Lua", ".pl": "Perl", ".pm": "Perl", ".r": "R", ".jl": "Julia", ".zig": "Zig", ".fs": "F#", ".vb": "Visual Basic", ".groovy": "Groovy", ".sol": "Solidity", ".f90": "Fortran", ".mm": "Objective-C", ".hh": "C++", ".cxx": "C++", ".cjs": "JavaScript", ".mts": "TypeScript", ".cts": "TypeScript", ".ps1": "PowerShell", ".astro": "Astro", ".nim": "Nim", ".ml": "OCaml", ".cr": "Crystal",
}

# (category, technology) keyed by dependency name. Matched against exact names and,
# when the key ends with '*', as a prefix.
DEPS = {
    # web / mobile front ends
    "next": ("frontend", "Next.js"), "react": ("frontend", "React"), "vue": ("frontend", "Vue"),
    "nuxt": ("frontend", "Nuxt"), "svelte": ("frontend", "Svelte"), "@sveltejs/kit": ("frontend", "SvelteKit"),
    "@angular/core": ("frontend", "Angular"), "@remix-run/*": ("frontend", "Remix"), "astro": ("frontend", "Astro"),
    "solid-js": ("frontend", "SolidJS"), "react-native": ("mobile", "React Native"), "expo": ("mobile", "Expo"),
    "wry": ("desktop", "WebView window (wry)"), "tao": ("desktop", "native window (tao)"), "tauri": ("desktop", "Tauri"),
    "rusqlite": ("datastore", "SQLite"), "cedar-policy": ("auth", "Cedar policy engine"),
    "io.dropwizard*": ("backend", "Dropwizard"),
    "com.badlogicgames.gdx": ("engine", "libGDX"),
    "pyramid": ("backend", "Pyramid"), "tornado": ("backend", "Tornado"),
    "winit": ("desktop", "native window (winit)"), "gpui": ("desktop", "GPUI"), "iced": ("desktop", "Iced"), "gtk4": ("desktop", "GTK 4"),
    "postgrex": ("datastore", "PostgreSQL"), "ecto_ch": ("datastore", "ClickHouse"),
    "microsoft.entityframeworkcore.sqlite*": ("datastore", "SQLite"), "microsoft.data.sqlite*": ("datastore", "SQLite"),
    "electron": ("desktop", "Electron"), "tailwindcss": ("frontend", "Tailwind CSS"), "htmx.org": ("frontend", "htmx"),
    "flutter": ("mobile", "Flutter"),
    # back-end frameworks
    "express": ("backend", "Express"), "fastify": ("backend", "Fastify"), "@nestjs/core": ("backend", "NestJS"),
    "hono": ("backend", "Hono"), "koa": ("backend", "Koa"), "django": ("backend", "Django"),
    "flask": ("backend", "Flask"), "fastapi": ("backend", "FastAPI"), "starlette": ("backend", "Starlette"),
    "litestar": ("backend", "Litestar"), "rails": ("backend", "Ruby on Rails"), "railties": ("backend", "Ruby on Rails"), "sinatra": ("backend", "Sinatra"),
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


SECRET_NAMES = {"id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials", "credentials.json", "secrets.json", "secrets.yaml", "secrets.yml",
                "secrets.toml", ".npmrc", ".netrc", ".pypirc", ".htpasswd", ".pgpass", "terraform.tfvars", "service-account.json", "export_credentials.cfg",
                "wp-config.php", "local_settings.py", "database.yml", "master.key", "keystore.properties"}
SECRET_ENDINGS = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".tfvars", ".tfstate", ".kdbx")
SECRET_FOLDERS = {".ssh", ".aws", ".gnupg", ".azure", ".kube"}
SOURCE_CODE = {".go", ".rs", ".java", ".kt", ".kts", ".scala", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".c", ".cc", ".cpp", ".h", ".hpp",
               ".cs", ".swift", ".m", ".mm", ".ex", ".exs", ".erl", ".hs", ".dart", ".vue", ".svelte", ".py", ".rb", ".php", ".lua", ".zig", ".clj"}


def is_secret(path: str) -> bool:
    """A file that by its name or place is likely to hold keys or passwords. Such a file is never opened."""
    parts = path.replace("\\", "/").lower().split("/")
    name = parts[-1]
    if name.startswith(".env"):
        return not name.endswith((".example", ".sample", ".template", ".dist"))
    stem, ext = os.path.splitext(name)
    if ("secret" in name or "credential" in name) and not name.endswith((".md", ".rst", ".txt", ".adoc", ".html", ".example", ".sample", ".template")):
        # program code that handles secrets (secret.go, credential.rs) is code, not a secret; a settings script named for them is not
        if ext not in SOURCE_CODE or (ext in (".py", ".rb", ".php", ".js", ".mjs", ".cjs") and stem in ("secret", "secrets", "credential", "credentials", "client_secret")):
            return True
    if (re.match(r"(?:application|appsettings|config|settings|values|database|db|env|environment|secrets?)[._-](?:[\w.-]*[._-])?(?:prod|production|staging|live)(?:[._-]|$)", name)
            and name.endswith((".yml", ".yaml", ".properties", ".json", ".toml", ".ini", ".conf", ".cfg", ".xml"))):
        return True  # settings for a real environment, which tend to carry its passwords
    return name in SECRET_NAMES or name.endswith(SECRET_ENDINGS) or any(part in SECRET_FOLDERS for part in parts[:-1])


def git_ignored(root: str):
    """Paths that git is told to ignore: not part of the shared project, and often local settings with keys in them.
    Returns (files, folders) relative to root, or two empty sets when root is not in a git repository."""
    import subprocess
    try:
        done = subprocess.run(["git", "-C", root, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z"],
                              capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return set(), set()
    if done.returncode != 0:
        return set(), set()
    names = [n.decode("utf-8", "replace") for n in done.stdout.split(b"\0") if n]
    return {n for n in names if not n.endswith("/")}, {n.rstrip("/") for n in names if n.endswith("/")}


def is_ignored(rel: str, ignored) -> bool:
    files, folders = ignored
    if rel in files:
        return True
    parts = rel.split("/")
    return any("/".join(parts[:i]) in folders for i in range(1, len(parts) + 1))


def _read(path: str) -> str:
    if is_secret(path):
        return ""
    try:
        with open(path, "rb") as fh:
            return fh.read(MAX_READ_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return ""


COUNT_LIMIT = 400_000  # files counted for languages after the reading limit is reached
SELF_WORDS = re.compile(r"\b(library|framework|toolkit|sdk|engine|plugin|extension|package|module|bindings|driver|compiler|runtime|programming language"
                        r"|template|boilerplate|starter|cli|command[- ]line|tool|utility|generator|bundler|linter|formatter|interpreter|toolchain|multiplexer|emulator"
                        r"|book|course|handbook|curriculum|app|application|game|website|site|server|database|platform|service|system|suite|manager|tracker|dashboard"
                        r"|editor|browser|client|store|shop|crm|cms|erp)s?\b(?!-)", re.I)  # "database-based" describes, it does not name
# Words that say "others build with this": enough to doubt an application kind found in the files.
BUILDING_BLOCKS = {"library", "framework", "toolkit", "sdk", "plugin", "extension", "package", "module", "bindings", "driver", "compiler", "runtime",
                   "programming language", "generator", "bundler", "linter", "formatter", "interpreter", "toolchain", "cli", "command-line", "command line",
                   "book", "course", "handbook", "curriculum"}
# Words that fit a tool as well as a product: they name the project when no application was found, and never contradict one that was.
LOOSE_BLOCKS = BUILDING_BLOCKS | {"tool", "utility", "engine", "multiplexer", "emulator", "template", "boilerplate", "starter"}
# Words that say "people use this as it is": they confirm an application found in the files.
PRODUCT_WORDS = {"app", "application", "game", "website", "site", "server", "database", "platform", "service", "suite", "manager", "tracker",
                 "dashboard", "editor", "browser", "client", "store", "shop", "crm", "cms", "erp"}
SENTENCE_END = re.compile(r"\b(?:for|that|which|written|built|powered|based|using|with|to|on|in|designed|made)\b", re.I)


# Folders that hold examples, test material or documentation: what is found only there describes something else, not this system.
SUPPORT_DIRS = {"examples", "example", "samples", "sample", "fixtures", "fixture", "__fixtures__", "testdata", "test-data", "test_data",
                "demo", "demos", "evals", "benchmarks", "benchmark", "tests", "test", "__tests__", "spec", "e2e", "docs", "doc", "documentation"}
FOUND_WHERE_IT_BELONGS = {"docs", "agents", "ci"}


def in_support(rel: str) -> bool:
    return any(part.lower() in SUPPORT_DIRS for part in rel.split("/")[:-1])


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
        self.depth_reached = 0
        self.embedded = []
        self.own_code_files = 0
        self.code_dirs = Counter()
        self.ignored = git_ignored(self.root)
        self.ignored_skipped = 0
        self.serves = []
        self.go_files_read, self.go_server = 0, False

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
            if hit is None:  # the longest pattern that fits is the most specific one
                keys = [key for key in DEPS if key.endswith("*") and name.startswith(key[:-1])]
                if keys:
                    hit = DEPS[max(keys, key=len)]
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
        own = {n.lower().replace("_", "-") for n in re.findall(r"^\s*name\s*=\s*[\"']([^\"']+)[\"']", text, re.M)}
        names = [n for n in names if n.lower().replace("_", "-") not in own]  # a package is not its own dependency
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

    def component(self, path, manifest: str, stack: str, library: bool = False):
        comp = self.components.setdefault(self.rel(os.path.dirname(path)) or ".", {"manifests": [], "stack": set()})
        if manifest not in comp["manifests"]:
            comp["manifests"].append(manifest)
        comp["stack"].add(stack)
        if library:
            comp["library"] = True

    def cargo(self, path):
        text = _read(path)
        self.generic_names(path, r"^\s*([a-zA-Z0-9_-]+)\s*=\s*(?:\"|\{)")
        if re.search(r"^\[workspace\]", text, re.M):
            self.add("build", "Cargo workspace", path)
        if re.search(r"^\[package\]", text, re.M):
            folder = os.path.dirname(path)
            is_library = os.path.isfile(os.path.join(folder, "src", "lib.rs")) and not os.path.isfile(os.path.join(folder, "src", "main.rs"))
            self.component(path, "Cargo.toml", "Rust", library=is_library)

    def xcode(self, path):
        """An Xcode project is an app only when it builds one; a Swift package or a framework is a library."""
        if is_secret(path):
            return
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read(8_000_000)
        except OSError:
            return
        if "com.apple.product-type.application" not in text:
            return
        if re.search(r"SDKROOT = iphoneos|IPHONEOS_DEPLOYMENT_TARGET", text):
            self.add("mobile", "iOS app", path)
        elif re.search(r"SDKROOT = macosx|MACOSX_DEPLOYMENT_TARGET", text):
            self.add("desktop", "macOS app", path)

    def android_manifest(self, path):
        if "android.intent.category.LAUNCHER" not in _read(path):  # only an app has an icon on the home screen
            return
        self.add("mobile", "Android app", path)
        module = os.path.dirname(path)
        for tail in ("main", "src"):  # app/src/main/AndroidManifest.xml belongs to the module app
            if os.path.basename(module) == tail:
                module = os.path.dirname(module)
        comp = self.components.setdefault(self.rel(module) or ".", {"manifests": [], "stack": set()})
        if "AndroidManifest.xml" not in comp["manifests"]:
            comp["manifests"].append("AndroidManifest.xml")
        comp["stack"].add("Android app")

    def godot(self, path):
        version = re.search(r'config/features=PackedStringArray\("([0-9][0-9.]*)"', _read(path))
        self.add("engine", "Godot" + (f" {version.group(1)}" if version else ""), path)
        self.component(path, "project.godot", "Godot")

    def dotnet(self, path):
        names = re.findall(r'PackageReference\s+Include="([^"]+)"', _read(path))
        text = _read(path)
        if "Microsoft.NET.Sdk.Web" in text:
            names.append("microsoft.aspnetcore")
        self.match_deps(names, path)
        if re.search(r"<OutputType>\s*WinExe|<Use(?:WPF|WindowsForms|WinUI)>\s*true", text, re.I):  # a program with a window, not a console tool or a library
            self.add("desktop", "Windows program (.NET)", path)
            self.component(path, os.path.basename(path), ".NET")

    # ---- walk
    def run(self, max_files: int):
        """Read folders level by level, so that what sits near the top is seen before a deep tree of assets uses up the limit."""
        queue = [(self.root, 0)]
        while queue:
            dirpath, depth = queue.pop(0)
            try:
                entries = sorted(os.scandir(dirpath), key=lambda e: e.name)
            except OSError:
                continue
            rel_dir = self.rel(dirpath)
            self.depth_reached = max(self.depth_reached, depth)
            for entry in entries:
                try:
                    is_dir = entry.is_dir(follow_symlinks=False)
                except OSError:
                    continue
                if is_ignored(self.rel(entry.path), self.ignored):  # ignored by git: local, not shared, maybe secret
                    self.ignored_skipped += 1
                    continue
                if is_dir:
                    if depth < 8 and entry.name not in SKIP_DIRS and not entry.name.endswith(".egg-info"):
                        if os.path.exists(os.path.join(entry.path, ".git")):  # a repository of its own, kept inside this one
                            self.embedded.append(self.rel(entry.path))
                        else:
                            queue.append((entry.path, depth + 1))
                    continue
                self.files_seen += 1
                reading = self.files_seen <= max_files  # the limit is on files opened; every file is still counted
                if not reading:
                    self.truncated = True
                    if self.files_seen > COUNT_LIMIT:
                        return
                ext = os.path.splitext(entry.name)[1].lower()
                if ext in EXT_LANG:
                    self.languages[EXT_LANG[ext]] += 1
                    if not in_support(self.rel(entry.path)):
                        self.own_code_files += 1
                        self.code_dirs[rel_dir] += 1
                if reading:
                    self.inspect(entry.path, entry.name, ext, rel_dir)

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
        elif ext == ".txt" and (low.startswith("requirements") or os.path.basename(rel_dir).lower() == "requirements") or name in ("Pipfile",):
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
            self.cargo(path)
        elif name == "project.godot":
            self.godot(path)
        elif name == "AndroidManifest.xml":
            self.android_manifest(path)
        elif name == "ProjectVersion.txt" and os.path.basename(os.path.dirname(path)) == "ProjectSettings":
            version = re.search(r"^m_EditorVersion:\s*(\S+)", _read(path), re.M)
            self.add("engine", "Unity" + (f" {version.group(1)}" if version else ""), path)
            project = os.path.dirname(os.path.dirname(path))
            comp = self.components.setdefault(self.rel(project) or ".", {"manifests": [], "stack": set()})
            comp["manifests"].append("ProjectSettings/ProjectVersion.txt")
            comp["stack"].add("Unity")
        elif name == "export_presets.cfg":
            # Godot 3.x and 4.0 may keep passwords in this file; open it only when the project says it is Godot 4.1 or later
            version = re.search(r'config/features=PackedStringArray\("(\d+)\.(\d+)', _read(os.path.join(os.path.dirname(path), "project.godot")))
            if not version or (int(version.group(1)), int(version.group(2))) < (4, 1):
                return
            platforms = sorted(set(re.findall(r'^platform="([^"]+)"', _read(path), re.M)))
            if platforms:
                self.notes.append(f"{self.rel(path)}: exports for {', '.join(platforms)}")
        elif name == "mix.exs":
            self.generic_names(path, r"\{:([a-z0-9_]+),")
        elif name == "pubspec.yaml" and not (os.path.isfile(os.path.join(os.path.dirname(path), "lib", "main.dart"))
                                            or os.path.isdir(os.path.join(os.path.dirname(path), "android"))
                                            or os.path.isdir(os.path.join(os.path.dirname(path), "ios"))):
            pass  # a Dart package with no app of its own: others build apps with it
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
        elif low.startswith("project") and ext in (".yml", ".yaml") and rel_dir in (".", ""):
            text = _read(path)  # XcodeGen: the Xcode project is generated from this file, so it is the place to look
            if re.search(r"^\s+type:\s*application\b", text, re.M) and re.search(r"^\s+platform:\s*iOS\b", text, re.M):
                self.add("mobile", "iOS app", path)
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
        elif name in ENV_EXAMPLE_NAMES or (low.startswith(".env") and low.endswith((".example", ".sample", ".template", ".dist"))):
            self.env_example(path)  # a file of key names for others to copy; a real .env is never opened
        elif name == "project.pbxproj":
            self.xcode(path)
        elif ext == ".cabal":
            text = _read(path)
            if re.search(r"^executable\s", text, re.M | re.I) and re.search(r"\b(?:warp|servant|scotty|yesod|snap-server)\b", text):
                self.add("backend", "Haskell web server", path)
        if (ext == ".go" and not name.endswith("_test.go") and self.go_files_read < 800 and not self.go_server
                and not re.search(r"debug|mock|fake|test|pprof|example", low) and not in_support(rel_dir + "/x")
                and not {"script", "scripts", "hack", "tools", "tool", "mock", "mocks", "testutil", "testing", "debug", "internal_debug"} & set(rel_dir.lower().split("/"))):
            self.go_files_read += 1  # a server written with the language's own library names no framework in its manifest
            try:
                if re.search(r"http\.ListenAndServe(?:TLS)?\(|&?http\.Server\{", _read(path)[:60_000]):
                    self.go_server = True
                    self.add("backend", "Go HTTP server (standard library)", path)
            except OSError:
                pass
        elif name == "CMakeLists.txt" and re.search(r"find_package\(\s*Qt[56]\b", _read(path)):
            self.add("desktop", "Qt", path)
        elif name == "style.css" and rel_dir in (".", "") and re.search(r"^\s*Theme Name:", _read(path)[:2000], re.M):
            self.notes.append("style.css: a WordPress theme, which runs inside a WordPress site and is not a system on its own")
        elif name == "index.php" and rel_dir in (".", "", "public", "web", "htdocs", "public_html", "www"):
            self.add("backend", "PHP application", path)
        if (low == "procfile" or low.startswith("dockerfile") or re.match(r"(?:docker-)?compose[\w.-]*\.ya?ml$", low)) and rel_dir in (".", ""):
            text = _read(path)  # a second signal that something answers on a network, whatever it is built with
            port = re.search(r"^EXPOSE\s+(\d+)", text, re.M) if low.startswith("dockerfile") else None
            if port or (low == "procfile" and re.search(r"^web:", text, re.M)) or (low.endswith(("yml", "yaml")) and re.search(r"^\s+ports:", text, re.M)):
                self.serves.append(self.rel(path) + (f" (port {port.group(1)})" if port else ""))
        if name in ("AGENTS.md", "CLAUDE.md") or (rel_dir + "/").startswith(".cursor/rules/"):
            self.add("agents", "instructions for coding agents", path)
        if low in ("architecture.md", "design.md", "system-design.md") or (
                ext in (".md", ".mdx", ".adoc", ".rst", ".txt") and re.search(r"(^|/)(adr|adrs|decisions)(/|$)", rel_dir + "/")):  # documents, not code in a folder of that name
            self.add("docs", "existing architecture docs / ADRs", path)
        if re.search(r"(^|/)(migrations|migrate)(/|$)", rel_dir + "/") and ext in (".sql", ".py", ".rb", ".ts", ".js"):
            self.add("data", "schema migrations", os.path.dirname(path))

    def set_support_material_aside(self) -> list:
        kept, aside = defaultdict(lambda: defaultdict(set)), []
        for category, techs in self.found.items():
            for tech, paths in techs.items():
                real = {p for p in paths if category in FOUND_WHERE_IT_BELONGS or not in_support(p)}
                if real:
                    kept[category][tech] = real
                else:
                    aside.append({"category": category, "name": tech, "evidence": sorted(paths)[:3]})
        components = {path: c for path, c in self.components.items() if not in_support(path + "/x")}
        if not aside:
            return []
        if not kept and not components and not self.own_code_files:
            self.notes.append("Everything found is in example, test or documentation folders. It is reported as the project because nothing else was found.")
            return []
        self.found, self.components = kept, components
        return sorted(aside, key=lambda item: (item["category"], item["name"]))

    def describes_itself(self) -> dict:
        """What the project's own README says it is: an independent check on what the files suggest."""
        try:
            name = next((n for n in sorted(os.listdir(self.root)) if n.lower().split(".")[0] == "readme"), None)
        except OSError:
            name = None
        if not name:
            return self.manifest_description()
        seen = 0
        for line in _read(os.path.join(self.root, name))[:8000].splitlines():
            text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)|<[^>]+>|[`*_#>|]", r"\1", line).strip()
            if len(text) < 25 or text.lower().startswith(("http", "copyright", "license")):
                continue
            seen += 1
            # only a sentence that says what the thing is: "X is a ... library", "A ... framework for ..."
            clause = re.search(r"^[A-Z\u00c0-\u024f][\w.+#'-]*(?:\s+[\w.+#'-]+){0,3}\s+(?:is|are)\s+(?:an?|the)\s+([^.;:,(]{3,90})", text)
            if not clause and seen <= 3:
                clause = re.search(r"^(?:An?|The)\s+([^.;:,(]{3,90})", text)
            head = SENTENCE_END.split(clause.group(1), maxsplit=1)[0] if clause else ""  # the noun comes before "for", "that", "written in"
            words = [m.group(1).lower() for m in SELF_WORDS.finditer(head)]
            if words:
                return {"file": name, "line": text[:200], "words": [words[-1]]}  # the last such word is the noun: "web application framework"
            if seen >= 12:
                break
        return self.manifest_description()

    def manifest_description(self) -> dict:
        """When the README does not say what the project is, its own manifest often does, in one line."""
        for name, pattern in (("package.json", r'"description"\s*:\s*"([^"]{8,300})"'), ("pyproject.toml", r'(?m)^description\s*=\s*"([^"]{8,300})"'),
                              ("Cargo.toml", r'(?m)^description\s*=\s*"([^"]{8,300})"'), ("composer.json", r'"description"\s*:\s*"([^"]{8,300})"')):
            path = os.path.join(self.root, name)
            if os.path.isfile(path):
                found = re.search(pattern, _read(path))
                words = [m.group(1).lower() for m in SELF_WORDS.finditer(SENTENCE_END.split(found.group(1), maxsplit=1)[0])] if found else []
                if words:
                    return {"file": name, "line": found.group(1)[:200], "words": [words[-1]]}
        return {}

    def published_as_package(self) -> str:
        """A third signal: does the top of the project declare a package that others install? Returns the evidence, or ''."""
        top = lambda name: os.path.join(self.root, name)
        try:
            names = os.listdir(self.root)
        except OSError:
            return ""
        gemspec = next((n for n in names if n.endswith(".gemspec")), None)
        if gemspec:
            return gemspec
        if "composer.json" in names and not any(os.path.exists(top(n)) for n in ("artisan", "index.php", os.path.join("public", "index.php"), "wp-config-sample.php")):
            try:
                kind = (json.loads(_read(top("composer.json"))) or {}).get("type") or "library"
            except (ValueError, AttributeError):
                kind = ""
            if kind in ("library", "symfony-bundle", "wordpress-plugin", "laravel-package"):
                return "composer.json (type " + kind + ")"
        if "package.json" in names:
            try:
                data = json.loads(_read(top("package.json")))
            except ValueError:
                data = None
            if isinstance(data, dict) and not data.get("private") and any(k in data for k in ("exports", "main", "module", "bin", "types")):
                return "package.json (published: " + ", ".join(k for k in ("exports", "main", "module", "bin", "types") if k in data) + ")"
        if "Cargo.toml" in names and os.path.isfile(top(os.path.join("src", "lib.rs"))) and not os.path.isfile(top(os.path.join("src", "main.rs"))):
            return "Cargo.toml (a library crate)"
        return ""

    def share_of_code(self, folders) -> float:
        if not self.own_code_files:
            return 1.0
        inside = sum(n for d, n in self.code_dirs.items() if any(f in (".", "") or d == f or d.startswith(f + "/") for f in folders))
        return inside / self.own_code_files

    @staticmethod
    def part_folder(path: str) -> str:
        if not re.search(r"\.(?:toml|json|ya?ml|xml|gradle|kts|txt|cfg|godot|pbxproj|csproj|exs|lock)$|(?:^|/)(?:Gemfile|Pipfile)$", path):
            return "."  # found in the code itself, so it speaks for the whole project
        folder = os.path.dirname(path)
        folder = re.sub(r"/src/main$|/src$|/ProjectSettings$|/[^/]+\.xcodeproj$|^[^/]+\.xcodeproj$", "", folder)
        return folder or "."

    def result(self) -> dict:
        support_only = self.set_support_material_aside()
        if "Supabase" in self.found.get("platform", {}):  # its database is Postgres; the migrations are the evidence
            migrations = sorted(p for p in self.found.get("data", {}).get("schema migrations", ()) if "supabase" in p.split("/"))
            if migrations:
                self.found["datastore"]["PostgreSQL (Supabase)"].update(migrations[:3])
        kinds = [label for category, label in (("engine", "game"), ("desktop", "desktop application"), ("mobile", "mobile app")) if category in self.found]
        shell = {path for category in ("desktop", "mobile") for paths in self.found.get(category, {}).values() for path in paths}
        own_pages = any(path not in shell for paths in self.found.get("frontend", {}).values() for path in paths)
        if "backend" in self.found or own_pages:  # page libraries inside a desktop or mobile app's own manifest are that app, not a website
            kinds.append("web application")
        # Break the answer into parts: where does each kind live, and how much of the code is there?
        where = {"game": "engine", "desktop application": "desktop", "mobile app": "mobile"}
        parts = {}
        for kind in kinds:
            cats = [where[kind]] if kind in where else ["backend", "frontend"]
            paths = [p for c in cats for ps in self.found.get(c, {}).values() for p in ps if not (kind == "web application" and c == "frontend" and p in shell)]
            folders = sorted({self.part_folder(p) for p in paths})
            parts[kind] = {"folders": folders[:4], "share": round(self.share_of_code(folders), 3)}
        said = self.describes_itself()
        says_block = bool(said) and all(w in BUILDING_BLOCKS for w in said["words"])
        small = [k for k in kinds if self.own_code_files >= 200 and parts[k]["share"] < 0.03]
        also = []
        if small and (len(small) < len(kinds) or says_block):  # a small side part beside a main one, or beside a README that calls this a building block
            also = [{"kind": k, "where": parts[k]["folders"][0], "share": parts[k]["share"]} for k in small]
            kinds = [k for k in kinds if k not in small]
        if not kinds and self.serves and not says_block:
            kinds = ["network service"]
        stores = {}
        for tech, paths in self.found.get("datastore", {}).items():  # which part uses which store
            folders = sorted({self.part_folder(p) for p in paths})
            stores[tech] = {"folders": folders[:3], "side_part_only": bool(also) and all(any(f == a["where"] or f.startswith(a["where"] + "/") for a in also) for f in folders)}
        nature = None
        if not kinds and said and all(w in LOOSE_BLOCKS for w in said["words"]):
            nature = "a building block or tool, by its own description"
        published = self.published_as_package()
        if not kinds and not nature and published:
            nature = "a building block: published as a package for others to use (" + published + ")"
        disagree = bool(kinds) and says_block
        thin = [k for k in kinds if k in parts and parts[k]["share"] < 0.2 and self.own_code_files >= 200]
        if disagree:
            sure = "in doubt: the files and the project's own description disagree"
        elif kinds and published and not (said and said["words"][0] in PRODUCT_WORDS):
            sure = f"uncertain: the project is published as a package ({published}), so the application parts may be its examples or tooling"
        elif kinds and said and said["words"][0] in LOOSE_BLOCKS:
            sure = f"uncertain: the project calls itself a {said['words'][0]}, which fits a tool as well as a product"
        elif kinds and said and said["words"][0] in PRODUCT_WORDS:
            sure = "the files and the project's own description agree"
        elif thin:
            sure = f"uncertain: it rests on a part holding about {parts[thin[0]]['share']:.0%} of the code, and the project does not say what it is"
        elif nature and said and published:
            sure = "the project's own description and its package manifest agree"
        elif kinds or nature:
            sure = "from one signal only: " + ("the files" if kinds else "the project's own description" if said else "its package manifest")
        else:
            sure = "nothing in the files or the description says what this is: ask the owner"
        categories = {
            cat: [{"name": tech, "evidence": sorted(files)[:5]} for tech, files in sorted(techs.items())]
            for cat, techs in sorted(self.found.items())
        }
        components = [
            {"path": path, "manifests": sorted(set(c["manifests"])), "stack": sorted(c["stack"])}
            for path, c in sorted(self.components.items())
        ]
        version_control, folder = None, self.root
        while True:  # the project may be a folder inside a larger repository
            if os.path.exists(os.path.join(folder, ".git")):
                version_control = "git"
                break
            parent = os.path.dirname(folder)
            if parent == folder:
                break
            folder = parent
        libraries = {path for path, c in self.components.items() if c.get("library")}
        deployables = [c for c in components if c["path"] != "." and c["path"] not in libraries]
        summary = {
            "primary_languages": [name for name, _ in self.languages.most_common(4)],
            "has_code": bool(self.languages) or bool(self.components),
            "kinds": kinds,
            "also_contains": also,
            "nature": nature,
            "self_description": said,
            "kind_parts": {k: parts[k] for k in kinds if k in parts},
            "files_and_readme_disagree": disagree,
            "kind_confidence": sure,
            "published_as": published,
            "serves": self.serves[:3],
            "datastore_parts": stores,
            "version_control": version_control,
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
            "depth_reached": self.depth_reached,
            "embedded_repositories": sorted(self.embedded),
            "support_only": support_only,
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
    L.append(f"- Kind of system: {', '.join(s.get('kinds') or []) or (s.get('nature') or 'not determined from the files')}")
    for kind, part in (s.get("kind_parts") or {}).items():
        if len(s.get("kinds") or []) > 1 or s.get("also_contains"):
            L.append(f"  - {kind}: in `{part['folders'][0]}`" + (f" and {len(part['folders']) - 1} more" if len(part["folders"]) > 1 else "") + f", about {part['share']:.0%} of the code")
    for item in s.get("also_contains") or []:
        L.append(f"- Also contains a {item['kind']} in `{item['where']}`, about {item['share']:.0%} of the code: a side part, not what the project is")
    if (s.get("kinds") or []) == ["network service"]:
        L.append(f"  - no web framework is named, but it answers on a network: `{s['serves'][0]}`")
    if s.get("kind_confidence"):
        L.append(f"  - How sure: {s['kind_confidence']}")
    said = s.get("self_description") or {}
    if said:
        L.append(f"- It describes itself as: \"{said['line'][:160]}\" (`{said['file']}`)")
    if s.get("nature"):
        L.append("  - Treat it as a library or tool: the sizing tiers and the checks for a running product do not apply as they stand. Say so, and use the parts that still apply.")
    if (s.get("kinds") or []) == ["network service"]:
        L.append("  - Ask the owner what it serves and to whom before choosing a tier.")
    if s.get("also_contains"):
        L.append("  - Size and check the main part. Mention a side part only where a finding is about it.")
    if s.get("files_and_readme_disagree"):
        L.append("- The files and the README do not agree on what this is. Ask the owner before relying on the kind.")
    L.append(f"- Languages: {', '.join(s['primary_languages']) or 'none detected'}")
    L.append(f"- Components with their own manifest: {s['component_count']}{' (monorepo)' if s['is_monorepo'] else ''}")
    parts = s.get("datastore_parts") or {}
    shown = [name + (f" (in `{parts[name]['folders'][0]}`" + (", a side part only)" if parts[name]["side_part_only"] else ")") if name in parts and (len(parts) > 1 or parts[name]["side_part_only"]) else "")
             for name in s["datastores"]]
    L.append(f"- Data stores: {', '.join(shown) or 'none detected'}")
    L.append(f"- Version control: {s.get('version_control') or 'none found in this folder or above it'}")
    L.append(f"- CI: {'yes' if s['has_ci'] else 'no'}; IaC: {'yes' if s['has_iac'] else 'no'}; containers: {'yes' if s['has_containers'] else 'no'}; Kubernetes: {'yes' if s['has_kubernetes'] else 'no'}")
    L.append("")
    L.append("| Category | Technology | Evidence |")
    L.append("|---|---|---|")
    for category, items in r["detected"].items():
        for item in items:
            L.append(f"| {category} | {item['name']} | {', '.join('`' + e + '`' for e in item['evidence'][:3])} |")
    embedded = r.get("embedded_repositories") or []
    if embedded:
        L.append("")
        L.append(f"Other repositories kept inside this folder ({len(embedded)}), not read and not counted as part of this system: "
                 + ", ".join(f"`{e}`" for e in embedded[:8]) + (f" and {len(embedded) - 8} more" if len(embedded) > 8 else ""))
    support = r.get("support_only") or []
    if support:
        L.append("")
        L.append("Found only in example, test or documentation folders, so not counted as part of this system: "
                 + ", ".join(f"{s['name']} (`{s['evidence'][0]}`)" for s in support[:8]) + (f" and {len(support) - 8} more" if len(support) > 8 else ""))
    if r.get("notes"):
        L.append("")
        L += [f"- {note}" for note in r["notes"][:8]]
    if r["env_keys"]:
        L.append("")
        L.append("Environment keys named in example env files: " + ", ".join(f"`{k}`" for k in r["env_keys"][:25]))
    if r["truncated"]:
        L.append("")
        L.append(f"_Scan stopped at the file limit while reading folders {r.get('depth_reached', 0)} levels down. Everything nearer the top was read; deeper folders are partial._")
    if set(s.get("kinds") or []) & {"game", "desktop application"} and "web application" not in (s.get("kinds") or []):
        L.append("")
        L.append("_The sizing tiers in these skills were written for systems that serve requests over a network. For this kind of system, do not force a tier: use `references/desktop-and-games.md` in the system-design skill for what to size and check, and the parts that still apply (confirmed facts, decisions, code quality, memory, the map)._")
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
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")

#!/usr/bin/env python3
"""Regenerate skills/system-design/references/further-reading.md.

    python3 tools/build_further_reading.py /path/to/clone/of/ByteByteGoHq/system-design-101

Links to ByteByteGo guides are resolved from the clone (titles and slugs only; no guide text is
copied, because that repository is licensed CC BY-NC-ND 4.0). The curated selection and the
grouping are this project's own.
"""
import os
import re
import sys

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "skills", "system-design", "references", "further-reading.md")

BYTEBYTEGO = [
    ("Right-sizing and the overall process", "right-sizing.md, requirements-and-estimation.md", [
        "How to Design Stack Overflow", "Amazon Prime Video Monitoring Service",
        "How Levelsfyi Scaled to Millions of Users with Google Sheets", "Is Microservice Architecture the Silver Bullet?",
        "10 System Design Tradeoffs You Cannot Ignore", "Tools for Shipping Code to Production",
        "Scaling Websites for Millions of Users", "8 Must-Know Scalability Strategies",
        "A cheat sheet for system designs", "How to Ace System Design Interviews", "Which Latency Numbers Should You Know?",
    ]),
    ("Architecture styles", "architecture-styles.md", [
        "6 Software Architectural Patterns You Must Know", "Typical Microservice Architecture",
        "Orchestration vs. Choreography in Microservices", "9 Best Practices for Building Microservices",
        "8 Key Concepts in Domain-Driven Design", "The 12-Factor App", "Monorepo vs. Microrepo: Which is Best?",
        "0 to 1.5 Billion Guests: Airbnb's Architectural Evolution", "Evolution of the Netflix API Architecture",
    ]),
    ("Data", "data-design.md", [
        "How to Choose the Right Database", "Is PostgreSQL Eating the Database World?",
        "7 Must-Know Strategies to Scale Your Database", "A Crash Course on Database Sharding", "Read Replica Pattern",
        "Database Isolation Levels", "Pessimistic vs Optimistic Locking", "B-Tree vs. LSM-Tree",
        "CAP Theorem: One of the Most Misunderstood Terms", "Change Data Capture: Key to Leverage Real-time Data",
        "100X Postgres Scaling at Figma", "How Discord Stores Trillions of Messages", "Storage Systems Overview",
        "Consistent Hashing Explained", "Explaining 5 Unique ID Generators",
    ]),
    ("Messaging and asynchronous work", "messaging-and-async.md", [
        "Delivery Semantics", "Top 6 Cloud Messaging Patterns", "Top 6 Cases to Apply Idempotency",
        "Can Kafka Lose Messages?", "The Ultimate Kafka 101 You Cannot Miss",
        "IBM MQ -> RabbitMQ -> Kafka -> Pulsar: Message Queue Evolution",
        "How do we incorporate Event Sourcing into systems?", "Top Eventual Consistency Patterns You Must Know",
    ]),
    ("Caching and performance", "caching-and-performance.md", [
        "Top 5 Caching Strategies", "How Can Cache Systems Go Wrong?", "Cache Systems Every Developer Should Know",
        "How Does CDN Work?", "Top 5 Common Ways to Improve API Performance", "How can Redis be used?",
    ]),
    ("APIs and real-time", "api-and-realtime.md", [
        "A cheat sheet for API designs", "How do we Perform Pagination in API Design?", "REST API vs. GraphQL",
        "Short/long polling, SSE, WebSocket", "Polling vs Webhooks", "Reverse Proxy vs. API Gateway vs. Load Balancer",
        "What Does an API Gateway Do?", "How does gRPC work?",
    ]),
    ("Reliability and scaling", "reliability-and-scaling.md", [
        "How to Design for High Availability", "A Cheat Sheet for Designing Fault-Tolerant Systems", "Resiliency Patterns",
        "Retry Strategies for System Failures", "Cloud Disaster Recovery Strategies", "How to Handle Web Request Errors",
        "Deployment Strategies",
    ]),
    ("Security", "security-and-compliance.md", [
        "How to Design a Secure System", "Designing a Permission System", "Session-based Authentication vs. JWT",
        "OAuth 2.0 Explained With Simple Terms", "Storing Passwords Safely: A Comprehensive Guide",
        "Encoding vs Encryption vs Tokenization", "How do we manage sensitive data in a system?",
        "A Cheatsheet to Build Secure APIs", "Is PassKey Shaping a Passwordless Future?",
    ]),
    ("Operations and cost", "operations.md", [
        "CI/CD Pipeline Explained in Simple Terms", "Logging, Tracing, and Metrics",
        "How do Companies Ship Code to Production?", "Cloud Cost Reduction Techniques", "Hidden Costs of the Cloud",
        "DevOps vs. SRE vs. Platform Engineering", "Cloud Native Anti-Patterns",
    ]),
    ("Kinds of system", "archetypes.md", [
        "Payment System", "How to Avoid Double Payment", "Reconciliation in Payment", "Money Movement",
        "Handling Hotspot Accounts", "10 Principles for Building Resilient Payment Systems",
        "Designing a Chat Application", "What is the Journey of a Slack Message?",
        "How Does a Typical Push Notification System Work?", "How to Design Google Docs", "Live Streaming Explained",
        "How to Upload a Large File to S3", "Proximity Service", "Design Google Maps", "Design Stock Exchange",
        "Low Latency Stock Exchange", "How Do Search Engines Work?", "Reddit's Core Architecture", "E-commerce Workflow",
        "Choose the Right Database for Metric Collection", "Data Pipelines Overview",
    ]),
    ("AI systems", "ai-systems.md", [
        "What is an AI Agent?", "The Open Source AI Stack", "How does ChatGPT work?",
    ]),
]

OTHER = [
    ("Principles and frameworks", [
        ("AWS Well-Architected Framework", "https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html"),
        ("Azure Well-Architected Framework: pillars", "https://learn.microsoft.com/en-us/azure/well-architected/pillars"),
        ("Azure Architecture Center: choosing a compute service", "https://learn.microsoft.com/en-us/azure/architecture/guide/technology-choices/compute-decision-tree"),
        ("Google SRE book: Service Level Objectives", "https://sre.google/sre-book/service-level-objectives/"),
        ("The Twelve-Factor App", "https://12factor.net/"),
        ("Dan McKinley: Choose Boring Technology", "https://mcfunley.com/choose-boring-technology"),
        ("Martin Fowler: MonolithFirst", "https://martinfowler.com/bliki/MonolithFirst.html"),
        ("Shopify Engineering: Deconstructing the Monolith", "https://shopify.engineering/deconstructing-monolith-designing-software-maximizes-developer-productivity"),
        ("Team Topologies: key concepts", "https://teamtopologies.com/key-concepts"),
        ("Thoughtworks Technology Radar", "https://www.thoughtworks.com/radar"),
    ]),
    ("Reliability, payments and security", [
        ("Amazon Builders' Library: Timeouts, retries, and backoff with jitter", "https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/"),
        ("Stripe: Designing robust and predictable APIs with idempotency", "https://stripe.com/blog/idempotency"),
        ("OWASP Top 10:2025", "https://top10.owasp.org/2025/"),
        ("NIST SP 800-63B: authentication and passwords", "https://pages.nist.gov/800-63-4/sp800-63b.html"),
    ]),
    ("Documentation and diagrams", [
        ("The C4 model for visualising software architecture", "https://c4model.com/"),
        ("Michael Nygard: Documenting Architecture Decisions", "https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions"),
    ]),
    ("Code review, testing and delivery", [
        ("Google Engineering Practices: code review", "https://google.github.io/eng-practices/review/"),
        ("Software Engineering at Google, chapter 9: Code Review", "https://abseil.io/resources/swe-book/html/ch09.html"),
        ("Conventional Comments", "https://conventionalcomments.org/"),
        ("Trunk Based Development", "https://trunkbaseddevelopment.com/"),
        ("Martin Fowler: The Practical Test Pyramid", "https://martinfowler.com/articles/practical-test-pyramid.html"),
        ("Martin Fowler: Is High Quality Software Worth the Cost?", "https://martinfowler.com/articles/is-quality-worth-cost.html"),
        ("Google Testing Blog: Code Coverage Best Practices", "https://testing.googleblog.com/2020/08/code-coverage-best-practices.html"),
        ("DORA: software delivery performance metrics", "https://dora.dev/guides/dora-metrics-four-keys/"),
        ("Addy Osmani: Code Review in the Age of AI", "https://addyosmani.com/blog/code-review-in-the-age-of-ai/"),
        ("SmartBear: Best Practices for Peer Code Review (vendor study)", "https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/"),
    ]),
    ("Pricing pages (check before relying on any figure)", [
        ("Cloudflare Workers", "https://developers.cloudflare.com/workers/platform/pricing/"),
        ("Cloudflare R2", "https://developers.cloudflare.com/r2/pricing/"),
        ("Supabase", "https://supabase.com/pricing"),
        ("Neon", "https://neon.com/pricing"),
        ("Firebase", "https://firebase.google.com/pricing"),
        ("Vercel", "https://vercel.com/pricing"),
        ("Netlify", "https://www.netlify.com/pricing/"),
        ("Render", "https://render.com/pricing"),
        ("Railway", "https://railway.com/pricing"),
        ("Fly.io", "https://fly.io/docs/about/pricing/"),
        ("Upstash", "https://upstash.com/pricing/redis"),
        ("Turso", "https://turso.tech/pricing"),
        ("Clerk", "https://clerk.com/pricing"),
        ("Resend", "https://resend.com/pricing"),
        ("Software end-of-life dates", "https://endoflife.date/"),
    ]),
]


def norm(text):
    text = text.lower().replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", text).strip()


def load_guides(clone):
    guides = {}
    folder = os.path.join(clone, "data", "guides")
    readme = open(os.path.join(clone, "README.md"), encoding="utf-8").read()
    for name in os.listdir(folder):
        if not name.endswith(".md"):
            continue
        head = open(os.path.join(folder, name), encoding="utf-8", errors="replace").read(1500)
        m = re.search(r'^title:\s*["\']?(.*?)["\']?\s*$', head, re.M)
        if not m:
            continue
        slug = name[:-3]
        in_readme = f"/guides/{slug})" in readme or f"/guides/{slug}/" in readme
        guides[norm(m.group(1))] = (m.group(1), f"https://bytebytego.com/guides/{slug}", in_readme)
    return guides


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main():
    _utf8_console()
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    guides = load_guides(sys.argv[1])
    missing = []
    lines = [
        "# Further reading", "",
        "Short illustrated explanations and primary sources for the topics in these references. Use them two ways: "
        "link three to six in a design's further-reading appendix, chosen for that design's hard parts, and point a "
        "developer who wants to understand a decision at the matching guide.", "",
        "The ByteByteGo guides are published by ByteByteGo under CC BY-NC-ND 4.0. They are linked here, not reproduced; "
        "the text of these references is this project's own.", "",
        "## Contents", "",
        "1. ByteByteGo visual guides by topic", "2. Other sources", "",
        "## 1. ByteByteGo visual guides by topic", "",
    ]
    count = 0
    for heading, ref, titles in BYTEBYTEGO:
        lines += [f"### {heading}", "", f"Goes with `{ref}`.", ""]
        for title in titles:
            hit = guides.get(norm(title))
            if not hit:
                missing.append(title)
                continue
            lines.append(f"- [{hit[0]}]({hit[1]})")
            count += 1
        lines.append("")
    lines += ["All 400 guides, by category: <https://bytebytego.com/guides>. Source repository: "
              "<https://github.com/ByteByteGoHq/system-design-101>.", "", "## 2. Other sources", ""]
    for heading, items in OTHER:
        lines += [f"### {heading}", ""]
        lines += [f"- [{title}]({url})" for title, url in items]
        lines.append("")
    if missing:
        sys.exit("Titles not found in the clone: " + "; ".join(missing))
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines).rstrip() + "\n")
    print(f"wrote {OUT}: {count} ByteByteGo links, {sum(len(i) for _, i in OTHER)} other links")


if __name__ == "__main__":
    main()

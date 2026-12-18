#!/usr/bin/env python3
"""Back-of-envelope capacity estimator and load-tier classifier.

Turns a handful of product numbers (daily users, actions per user, payload sizes)
into traffic, storage, bandwidth and instance-count estimates, then classifies the
load tier (S / M / L / XL) so the design can be sized to match.

Standard library only. Decimal units throughout: 1 KB = 1,000 bytes.

    estimate.py --example > design-inputs.json      # starter input file
    estimate.py --input design-inputs.json          # Markdown report on stdout
    estimate.py --input design-inputs.json --format json
    estimate.py --input design-inputs.json --out-md capacity.md --out-json estimate.json
    estimate.py --dau 200000 --reads 40 --writes 4  # quick run from flags

Every figure is a planning number. The per-instance capacities under "planning"
are conservative defaults; replace them with measurements as soon as you have any.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import sys

SECONDS_PER_DAY = 86_400

# Upper bounds (exclusive) per load tier. The highest tier any single metric
# reaches is the load tier. Keep in sync with references/right-sizing.md
# (tests/test_repo_integrity.py compares the two).
TIER_LIMITS = [
    ("S", {"peak_rps": 50, "peak_write_tps": 10, "data_gb": 50, "realtime_conns": 5_000, "dau": 20_000}),
    ("M", {"peak_rps": 1_000, "peak_write_tps": 200, "data_gb": 1_000, "realtime_conns": 100_000, "dau": 1_000_000}),
    ("L", {"peak_rps": 20_000, "peak_write_tps": 5_000, "data_gb": 50_000, "realtime_conns": 2_000_000, "dau": 20_000_000}),
]
TIER_ORDER = ["S", "M", "L", "XL"]
METRIC_LABELS = {
    "peak_rps": "peak requests/s",
    "peak_write_tps": "peak writes/s",
    "data_gb": "stored data",
    "realtime_conns": "concurrent realtime connections",
    "dau": "daily active users",
}

DEFAULTS = {
    "name": "system",
    "dau": None,
    "mau": None,
    "reads_per_user_per_day": 20,
    "writes_per_user_per_day": 2,
    "peak_factor": 3.0,
    "request_kb": 1.0,
    "response_kb": 5.0,
    "record_kb": 1.0,
    "index_overhead": 0.5,
    "replication_factor": 3,
    "retention_years": 3,
    "cache_hit_ratio": 0.8,
    "media": {
        "uploads_per_day": 0,
        "avg_mb": 1.0,
        "derivatives_factor": 1.0,
        "views_per_day": 0,
        "cdn_offload": 0.9,
    },
    "cache": {"hot_fraction": 0.2, "object_kb": None, "cacheable_objects": None},
    "realtime": {"peak_concurrent_fraction": 0.0, "messages_per_connection_per_min": 1},
    "growth": {"yearly_multiplier": 2.0, "years": 3},
    "planning": {
        "app_rps_per_instance": 200,
        "target_utilization": 0.6,
        "min_instances": 2,
        "connections_per_instance": 20_000,
        "db_primary_write_tps": 2_000,
        "db_node_read_qps": 5_000,
    },
}

EXAMPLE = {
    "name": "example-marketplace",
    "dau": 200_000,
    "mau": 600_000,
    "reads_per_user_per_day": 40,
    "writes_per_user_per_day": 4,
    "peak_factor": 3,
    "request_kb": 1,
    "response_kb": 8,
    "record_kb": 1.5,
    "retention_years": 3,
    "media": {"uploads_per_day": 20_000, "avg_mb": 1.5, "derivatives_factor": 1.3, "views_per_day": 2_000_000, "cdn_offload": 0.9},
    "realtime": {"peak_concurrent_fraction": 0.05, "messages_per_connection_per_min": 2},
    "growth": {"yearly_multiplier": 2, "years": 3},
}


class InputError(ValueError):
    pass


# ---------------------------------------------------------------- formatting

def fmt_num(x: float) -> str:
    """Human number: thousands separators, at most 2 decimals, no trailing zeros."""
    if x is None:
        return "-"
    ax = abs(x)
    if ax >= 100:
        return f"{x:,.0f}"
    if ax >= 10:
        s = f"{x:,.1f}"
    else:
        s = f"{x:,.2f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def fmt_bytes(b: float) -> str:
    units = ["B", "KB", "MB", "GB", "TB", "PB", "EB"]
    v = float(b)
    i = 0
    while abs(v) >= 1000 and i < len(units) - 1:
        v /= 1000.0
        i += 1
    return f"{fmt_num(v)} {units[i]}"


def fmt_bps(bits_per_s: float) -> str:
    units = ["bps", "Kbps", "Mbps", "Gbps", "Tbps"]
    v = float(bits_per_s)
    i = 0
    while abs(v) >= 1000 and i < len(units) - 1:
        v /= 1000.0
        i += 1
    return f"{fmt_num(v)} {units[i]}"


# ---------------------------------------------------------------- inputs

def _merge(base: dict, override: dict, given: set, prefix: str = "") -> dict:
    out = {}
    for key, default in base.items():
        path = f"{prefix}{key}"
        if isinstance(default, dict):
            sub = override.get(key) if isinstance(override.get(key), dict) else {}
            out[key] = _merge(default, sub, given, path + ".")
        elif key in override and override[key] is not None:
            out[key] = override[key]
            given.add(path)
        else:
            out[key] = default
    unknown = [k for k in override if k not in base and not k.startswith("_")]
    if unknown:
        raise InputError(f"Unknown input key(s) under '{prefix or 'root'}': {', '.join(sorted(unknown))}")
    return out


def _check_number(value, path, minimum=0.0, maximum=None, allow_none=False):
    if value is None:
        if allow_none:
            return
        raise InputError(f"'{path}' is required")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"'{path}' must be a number, got {value!r}")
    if math.isnan(value) or math.isinf(value):
        raise InputError(f"'{path}' must be finite")
    if value < minimum:
        raise InputError(f"'{path}' must be >= {minimum}, got {value}")
    if maximum is not None and value > maximum:
        raise InputError(f"'{path}' must be <= {maximum}, got {value}")


def normalize(raw: dict):
    """Apply defaults and validate. Returns (inputs, set_of_given_dotted_keys)."""
    if not isinstance(raw, dict):
        raise InputError("Input must be a JSON object")
    given: set = set()
    inp = _merge(DEFAULTS, raw, given)
    _check_number(inp["dau"], "dau", minimum=1)
    _check_number(inp["mau"], "mau", minimum=1, allow_none=True)
    for key in ("reads_per_user_per_day", "writes_per_user_per_day", "request_kb", "response_kb", "record_kb", "index_overhead"):
        _check_number(inp[key], key)
    _check_number(inp["peak_factor"], "peak_factor", minimum=1)
    _check_number(inp["replication_factor"], "replication_factor", minimum=1)
    _check_number(inp["retention_years"], "retention_years", minimum=0.01)
    _check_number(inp["cache_hit_ratio"], "cache_hit_ratio", maximum=1)
    m = inp["media"]
    for key in ("uploads_per_day", "avg_mb", "views_per_day"):
        _check_number(m[key], f"media.{key}")
    _check_number(m["derivatives_factor"], "media.derivatives_factor", minimum=1)
    _check_number(m["cdn_offload"], "media.cdn_offload", maximum=1)
    c = inp["cache"]
    _check_number(c["hot_fraction"], "cache.hot_fraction", maximum=1)
    _check_number(c["object_kb"], "cache.object_kb", allow_none=True)
    _check_number(c["cacheable_objects"], "cache.cacheable_objects", allow_none=True)
    r = inp["realtime"]
    _check_number(r["peak_concurrent_fraction"], "realtime.peak_concurrent_fraction", maximum=1)
    _check_number(r["messages_per_connection_per_min"], "realtime.messages_per_connection_per_min")
    g = inp["growth"]
    _check_number(g["yearly_multiplier"], "growth.yearly_multiplier", minimum=0.1)
    _check_number(g["years"], "growth.years", maximum=10)
    g["years"] = int(g["years"])
    p = inp["planning"]
    for key in ("app_rps_per_instance", "connections_per_instance", "db_primary_write_tps", "db_node_read_qps"):
        _check_number(p[key], f"planning.{key}", minimum=1)
    _check_number(p["target_utilization"], "planning.target_utilization", minimum=0.05, maximum=1)
    _check_number(p["min_instances"], "planning.min_instances", minimum=1)
    return inp, given


# ---------------------------------------------------------------- maths

def classify(metrics: dict):
    """Return (tier, per_metric_tier, drivers). Drivers are the metrics that set the tier."""
    per_metric = {}
    for name, value in metrics.items():
        tier = "XL"
        for label, limits in TIER_LIMITS:
            if value < limits[name]:
                tier = label
                break
        per_metric[name] = tier
    overall = max(per_metric.values(), key=TIER_ORDER.index)
    drivers = [m for m, t in per_metric.items() if t == overall]
    return overall, per_metric, drivers


def stored_after(years: float, yearly_volume: float, growth: float, retention: float) -> float:
    """Volume retained after `years`, with yearly growth and a rolling retention window."""
    if years <= 0:
        return 0.0
    window_start = max(0.0, years - retention)
    total = 0.0
    for i in range(int(math.ceil(years))):
        overlap = min(i + 1, years) - max(i, window_start)
        if overlap > 0:
            total += overlap * yearly_volume * (growth ** i)
    return total


def _instances(load: float, per_instance: float, utilization: float, minimum: int) -> int:
    needed = math.ceil(load / (per_instance * utilization)) if load > 0 else 0
    return int(max(minimum, needed + 1))  # +1 so one instance can fail or be deployed


def estimate(raw: dict) -> dict:
    inp, given = normalize(raw)
    dau = float(inp["dau"])
    peak = float(inp["peak_factor"])
    growth = float(inp["growth"]["yearly_multiplier"])
    horizon_years = int(inp["growth"]["years"])
    retention = float(inp["retention_years"])
    plan = inp["planning"]
    util = float(plan["target_utilization"])
    media = inp["media"]
    cache = inp["cache"]
    rt = inp["realtime"]

    def traffic(d: float) -> dict:
        reads_day = d * inp["reads_per_user_per_day"]
        writes_day = d * inp["writes_per_user_per_day"]
        return {
            "reads_per_day": reads_day,
            "writes_per_day": writes_day,
            "avg_read_rps": reads_day / SECONDS_PER_DAY,
            "avg_write_tps": writes_day / SECONDS_PER_DAY,
            "avg_rps": (reads_day + writes_day) / SECONDS_PER_DAY,
            "peak_read_rps": reads_day / SECONDS_PER_DAY * peak,
            "peak_write_tps": writes_day / SECONDS_PER_DAY * peak,
            "peak_rps": (reads_day + writes_day) / SECONDS_PER_DAY * peak,
        }

    t = traffic(dau)

    # Structured data (bytes)
    year1_raw = t["writes_per_day"] * inp["record_kb"] * 1000 * 365
    index_mult = 1 + inp["index_overhead"]

    def structured_bytes(years: float) -> float:
        return stored_after(years, year1_raw, growth, retention) * index_mult

    # Media (bytes); object stores replicate internally, so no replication multiplier.
    media_year1 = media["uploads_per_day"] * media["avg_mb"] * 1e6 * media["derivatives_factor"] * 365

    def media_bytes(years: float) -> float:
        return stored_after(years, media_year1, growth, retention)

    # Network (bits per second)
    api_in_avg = (t["reads_per_day"] + t["writes_per_day"]) * inp["request_kb"] * 1000 * 8 / SECONDS_PER_DAY
    api_out_avg = t["reads_per_day"] * inp["response_kb"] * 1000 * 8 / SECONDS_PER_DAY
    media_in_avg = media["uploads_per_day"] * media["avg_mb"] * 1e6 * 8 / SECONDS_PER_DAY
    media_out_avg = media["views_per_day"] * media["avg_mb"] * 1e6 * 8 / SECONDS_PER_DAY
    cdn_out_avg = media_out_avg * media["cdn_offload"]
    origin_media_out_avg = media_out_avg - cdn_out_avg

    # Cache
    object_kb = cache["object_kb"] if cache["object_kb"] is not None else inp["response_kb"]
    if cache["cacheable_objects"] is not None:
        cache_bytes = cache["cacheable_objects"] * cache["hot_fraction"] * object_kb * 1000
        cache_basis = "hot fraction of the stated cacheable objects"
    else:
        cache_bytes = t["reads_per_day"] * cache["hot_fraction"] * object_kb * 1000
        cache_basis = "upper bound: hot fraction of one day of read responses (set cache.cacheable_objects for a real figure)"

    # Realtime
    rt_conns = dau * rt["peak_concurrent_fraction"]
    rt_msgs = rt_conns * rt["messages_per_connection_per_min"] / 60.0
    rt_instances = _instances(rt_conns, plan["connections_per_instance"], util, int(plan["min_instances"])) if rt_conns > 0 else 0

    # Compute
    app_instances = _instances(t["peak_rps"], plan["app_rps_per_instance"], util, int(plan["min_instances"]))
    db_reads_peak = t["peak_read_rps"] * (1 - inp["cache_hit_ratio"])
    read_nodes = max(1, math.ceil(db_reads_peak / (plan["db_node_read_qps"] * util)))
    write_load = t["peak_write_tps"] / plan["db_primary_write_tps"]

    retained_now = structured_bytes(min(1.0, retention))
    metrics_now = {
        "peak_rps": t["peak_rps"],
        "peak_write_tps": t["peak_write_tps"],
        "data_gb": retained_now / 1e9,
        "realtime_conns": rt_conns,
        "dau": dau,
    }
    tier_now, per_metric_now, drivers_now = classify(metrics_now)

    projection = []
    for year in range(1, max(horizon_years, 1) + 1):
        d = dau * growth ** (year - 1)
        ty = traffic(d)
        data = structured_bytes(float(year))
        m = {
            "peak_rps": ty["peak_rps"],
            "peak_write_tps": ty["peak_write_tps"],
            "data_gb": data / 1e9,
            "realtime_conns": d * rt["peak_concurrent_fraction"],
            "dau": d,
        }
        tier, _, drivers = classify(m)
        projection.append({
            "year": year,
            "dau": d,
            "peak_rps": ty["peak_rps"],
            "peak_write_tps": ty["peak_write_tps"],
            "structured_bytes": data,
            "media_bytes": media_bytes(float(year)),
            "tier": tier,
            "drivers": drivers,
        })
    tier_horizon = projection[-1]["tier"]

    structured_retained = structured_bytes(retention)
    result = {
        "name": inp["name"],
        "generated_on": _dt.date.today().isoformat(),
        "units": "decimal (1 KB = 1,000 bytes)",
        "inputs": inp,
        "given_inputs": sorted(given),
        "traffic": t,
        "storage": {
            "structured_year1_raw_bytes": year1_raw,
            "structured_year1_bytes": structured_bytes(min(1.0, retention)),
            "structured_retained_bytes": structured_retained,
            "structured_provisioned_bytes": structured_retained * inp["replication_factor"],
            "media_year1_bytes": media_year1,
            "media_retained_bytes": media_bytes(retention),
            "cache_bytes": cache_bytes,
            "cache_basis": cache_basis,
        },
        "network": {
            "api_ingress_avg_bps": api_in_avg,
            "api_ingress_peak_bps": api_in_avg * peak,
            "api_egress_avg_bps": api_out_avg,
            "api_egress_peak_bps": api_out_avg * peak,
            "media_ingress_avg_bps": media_in_avg,
            "media_origin_egress_avg_bps": origin_media_out_avg,
            "media_cdn_egress_avg_bps": cdn_out_avg,
            "media_cdn_egress_peak_bps": cdn_out_avg * peak,
        },
        "compute": {
            "app_instances": app_instances,
            "db_reads_peak_after_cache": db_reads_peak,
            "db_read_nodes": read_nodes,
            "db_primary_write_load": write_load,
            "realtime_connections_peak": rt_conns,
            "realtime_messages_per_s": rt_msgs,
            "realtime_gateway_instances": rt_instances,
        },
        "tier": {
            "now": tier_now,
            "now_drivers": drivers_now,
            "now_per_metric": per_metric_now,
            "horizon": tier_horizon,
            "horizon_years": max(horizon_years, 1),
            "horizon_drivers": projection[-1]["drivers"],
            "limits": {label: limits for label, limits in TIER_LIMITS},
        },
        "projection": projection,
    }
    result["signals"] = _signals(result)
    result["doc_figures"] = _doc_figures(result)
    return result


def _signals(r: dict) -> list:
    """What the numbers alone justify. Verdicts: earned | not_yet | judgment."""
    t, s, c, inp = r["traffic"], r["storage"], r["compute"], r["inputs"]
    plan = inp["planning"]
    out = []

    def add(component, verdict, reason):
        out.append({"component": component, "verdict": verdict, "reason": reason})

    has_media = inp["media"]["uploads_per_day"] > 0 or inp["media"]["views_per_day"] > 0
    if has_media:
        add("object storage + CDN", "earned", "user media is uploaded or served; keep files out of the database and off the app servers")
    else:
        add("CDN for static assets", "earned", "near-zero cost and effort for any public web front end; skip only for internal tools")

    if t["peak_read_rps"] >= 200:
        add("distributed cache", "earned", f"peak reads of {fmt_num(t['peak_read_rps'])}/s make a shared cache worthwhile for hot data")
    else:
        add("distributed cache", "not_yet", f"peak reads of {fmt_num(t['peak_read_rps'])}/s fit on the database with good indexes; use HTTP and in-process caching first")

    if c["db_reads_peak_after_cache"] > plan["db_node_read_qps"] * plan["target_utilization"]:
        add("read replicas for capacity", "earned", f"{fmt_num(c['db_reads_peak_after_cache'])} database reads/s at peak exceed one node's planning capacity")
    elif r["tier"]["now"] in ("M", "L", "XL"):
        add("read replica / standby", "judgment", "not needed for read capacity; add one standby for availability if the uptime target is 99.9% or higher")
    else:
        add("read replicas", "not_yet", "one database node has ample read headroom; rely on backups plus a managed standby only if uptime demands it")

    if c["db_primary_write_load"] > plan["target_utilization"]:
        add("write scaling (partition, shard or a distributed store)", "earned", f"peak writes of {fmt_num(t['peak_write_tps'])}/s exceed the planning headroom of a single primary")
    elif s["structured_retained_bytes"] >= 500e9:
        add("table partitioning + archival", "earned", f"{fmt_bytes(s['structured_retained_bytes'])} of retained data: partition the large tables by time or tenant and archive cold rows; sharding is still not needed for writes")
    else:
        add("sharding / distributed database", "not_yet", f"peak writes of {fmt_num(t['peak_write_tps'])}/s and {fmt_bytes(s['structured_retained_bytes'])} retained fit one primary with room to spare")

    if c["realtime_connections_peak"] >= 10_000:
        add("dedicated realtime gateway tier", "earned", f"{fmt_num(c['realtime_connections_peak'])} concurrent connections deserve their own horizontally scaled tier with a pub/sub backplane")
    elif c["realtime_connections_peak"] > 0:
        add("dedicated realtime gateway tier", "not_yet", f"{fmt_num(c['realtime_connections_peak'])} concurrent connections can live in the main app processes or a managed realtime service")

    add("queue + background workers", "judgment", "numbers cannot decide this: add it for work slower than about a second, flaky third-party calls, fan-out or scheduled jobs (a database-backed queue is enough at tier S)")
    add("multi-region", "judgment", "driven by latency for a global audience, data residency or a regional-outage recovery target, not by request volume")
    add("microservices", "judgment", "driven by team count and by parts with very different scaling or availability needs, not by request volume")
    return out


def _doc_figures(r: dict) -> list:
    t, s = r["traffic"], r["storage"]
    figures = [
        fmt_num(t["avg_rps"]),
        fmt_num(t["peak_rps"]),
        fmt_num(t["peak_write_tps"]),
        fmt_bytes(s["structured_retained_bytes"]),
    ]
    if s["media_retained_bytes"] > 0:
        figures.append(fmt_bytes(s["media_retained_bytes"]))
    return figures


# ---------------------------------------------------------------- rendering

def _flatten(d: dict, prefix: str = ""):
    for key, value in d.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            yield from _flatten(value, path + ".")
        else:
            yield path, value


def to_markdown(r: dict) -> str:
    inp, t, s, n, c, tier = r["inputs"], r["traffic"], r["storage"], r["network"], r["compute"], r["tier"]
    given = set(r["given_inputs"])
    peak = fmt_num(inp["peak_factor"])
    L = []
    L.append(f"### Capacity estimate: {r['name']}")
    L.append("")
    L.append(f"_Planning numbers generated by `estimate.py` on {r['generated_on']}; {r['units']}. Replace defaults and per-instance assumptions with measurements when you have them._")
    L.append("")
    L.append("**Inputs**")
    L.append("")
    L.append("| Input | Value | Source |")
    L.append("|---|---|---|")
    skip_groups = []
    if inp["media"]["uploads_per_day"] == 0 and inp["media"]["views_per_day"] == 0:
        skip_groups.append("media.")
    if inp["realtime"]["peak_concurrent_fraction"] == 0:
        skip_groups.append("realtime.")
    for path, value in _flatten(inp):
        if path == "name" or value is None or any(path.startswith(g) for g in skip_groups):
            continue
        shown = fmt_num(value) if isinstance(value, (int, float)) else str(value)
        L.append(f"| `{path}` | {shown} | {'given' if path in given else 'default'} |")
    L.append("")
    L.append("**Traffic**")
    L.append("")
    L.append(f"| Metric | Per day | Average | Peak (x{peak}) |")
    L.append("|---|---|---|---|")
    L.append(f"| Reads | {fmt_num(t['reads_per_day'])} | {fmt_num(t['avg_read_rps'])}/s | {fmt_num(t['peak_read_rps'])}/s |")
    L.append(f"| Writes | {fmt_num(t['writes_per_day'])} | {fmt_num(t['avg_write_tps'])}/s | {fmt_num(t['peak_write_tps'])}/s |")
    L.append(f"| Total | {fmt_num(t['reads_per_day'] + t['writes_per_day'])} | {fmt_num(t['avg_rps'])}/s | {fmt_num(t['peak_rps'])}/s |")
    L.append("")
    L.append("**Data**")
    L.append("")
    L.append("| Item | Size | Basis |")
    L.append("|---|---|---|")
    L.append(f"| Structured data, year 1 | {fmt_bytes(s['structured_year1_bytes'])} | writes x record size x 365, plus {fmt_num(inp['index_overhead'] * 100)}% for indexes |")
    L.append(f"| Structured data retained | {fmt_bytes(s['structured_retained_bytes'])} | {fmt_num(inp['retention_years'])}-year retention with x{fmt_num(inp['growth']['yearly_multiplier'])} yearly growth, single copy |")
    L.append(f"| Structured data provisioned | {fmt_bytes(s['structured_provisioned_bytes'])} | x{fmt_num(inp['replication_factor'])} for standby, replicas and backups |")
    if s["media_year1_bytes"] > 0:
        L.append(f"| Media, year 1 | {fmt_bytes(s['media_year1_bytes'])} | uploads x size x derivatives x 365 (object storage) |")
        L.append(f"| Media retained | {fmt_bytes(s['media_retained_bytes'])} | same retention and growth |")
    L.append(f"| Cache memory | {fmt_bytes(s['cache_bytes'])} | {s['cache_basis']} |")
    L.append("")
    L.append("**Network**")
    L.append("")
    L.append("| Path | Average | Peak |")
    L.append("|---|---|---|")
    L.append(f"| API ingress | {fmt_bps(n['api_ingress_avg_bps'])} | {fmt_bps(n['api_ingress_peak_bps'])} |")
    L.append(f"| API egress | {fmt_bps(n['api_egress_avg_bps'])} | {fmt_bps(n['api_egress_peak_bps'])} |")
    if n["media_ingress_avg_bps"] > 0 or n["media_cdn_egress_avg_bps"] > 0:
        L.append(f"| Media upload | {fmt_bps(n['media_ingress_avg_bps'])} | {fmt_bps(n['media_ingress_avg_bps'] * inp['peak_factor'])} |")
        L.append(f"| Media served by CDN | {fmt_bps(n['media_cdn_egress_avg_bps'])} | {fmt_bps(n['media_cdn_egress_peak_bps'])} |")
        L.append(f"| Media served by origin | {fmt_bps(n['media_origin_egress_avg_bps'])} | {fmt_bps(n['media_origin_egress_avg_bps'] * inp['peak_factor'])} |")
    L.append("")
    L.append("**Compute (planning assumptions, not benchmarks)**")
    L.append("")
    L.append("| Item | Estimate | Basis |")
    L.append("|---|---|---|")
    plan = inp["planning"]
    L.append(f"| App instances | {c['app_instances']} | peak load at {fmt_num(plan['app_rps_per_instance'])} req/s per instance and {fmt_num(plan['target_utilization'] * 100)}% target utilization, plus one spare |")
    L.append(f"| Database reads at peak | {fmt_num(c['db_reads_peak_after_cache'])}/s | after a {fmt_num(inp['cache_hit_ratio'] * 100)}% cache hit ratio; {c['db_read_nodes']} read node(s) at {fmt_num(plan['db_node_read_qps'])} qps each |")
    L.append(f"| Primary write load | {fmt_num(c['db_primary_write_load'] * 100)}% | peak writes against {fmt_num(plan['db_primary_write_tps'])} tps planning capacity for one primary |")
    if c["realtime_connections_peak"] > 0:
        L.append(f"| Realtime connections | {fmt_num(c['realtime_connections_peak'])} | {fmt_num(c['realtime_messages_per_s'])} messages/s; {c['realtime_gateway_instances']} gateway instance(s) at {fmt_num(plan['connections_per_instance'])} connections each |")
    L.append("")
    L.append("**Growth projection**")
    L.append("")
    L.append("| Year | DAU | Peak req/s | Peak writes/s | Structured data | Media | Load tier |")
    L.append("|---|---|---|---|---|---|---|")
    for p in r["projection"]:
        L.append(f"| {p['year']} | {fmt_num(p['dau'])} | {fmt_num(p['peak_rps'])} | {fmt_num(p['peak_write_tps'])} | {fmt_bytes(p['structured_bytes'])} | {fmt_bytes(p['media_bytes']) if p['media_bytes'] else '-'} | {p['tier']} |")
    L.append("")
    now_drivers = ", ".join(METRIC_LABELS[d] for d in tier["now_drivers"])
    hz_drivers = ", ".join(METRIC_LABELS[d] for d in tier["horizon_drivers"])
    lowest = TIER_LIMITS[0][0]
    now_why = "every metric is inside this tier" if tier["now"] == lowest else f"set by {now_drivers}"
    hz_why = "every metric is inside this tier" if tier["horizon"] == lowest else f"set by {hz_drivers}"
    L.append(f"**Load tier now: {tier['now']}** ({now_why}). **Year {tier['horizon_years']}: {tier['horizon']}** ({hz_why}).")
    if tier["now"] == tier["horizon"]:
        L.append(f"Build for tier {tier['now']}; the projection stays inside it.")
    else:
        L.append(f"Build for tier {tier['now']} now. Keep the path to tier {tier['horizon']} open, but do not build it until the triggers in the design fire.")
    L.append("")
    L.append("**What the numbers do and do not justify**")
    L.append("")
    L.append("| Component | Verdict | Why |")
    L.append("|---|---|---|")
    labels = {"earned": "Earned", "not_yet": "Not yet", "judgment": "Judgment call"}
    for sig in r["signals"]:
        L.append(f"| {sig['component']} | {labels[sig['verdict']]} | {sig['reason']} |")
    L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------- CLI

def _parse_args(argv):
    ap = argparse.ArgumentParser(description="Back-of-envelope capacity estimate and load-tier classification.")
    ap.add_argument("--input", "-i", help="JSON file with inputs ('-' for stdin)")
    ap.add_argument("--example", action="store_true", help="print an example input file and exit")
    ap.add_argument("--format", choices=["md", "json", "both"], default="md")
    ap.add_argument("--out-md", help="also write the Markdown report to this file")
    ap.add_argument("--out-json", help="also write the JSON result to this file")
    ap.add_argument("--name")
    ap.add_argument("--dau", type=float)
    ap.add_argument("--mau", type=float)
    ap.add_argument("--reads", type=float, help="reads per user per day")
    ap.add_argument("--writes", type=float, help="writes per user per day")
    ap.add_argument("--peak-factor", type=float)
    ap.add_argument("--request-kb", type=float)
    ap.add_argument("--response-kb", type=float)
    ap.add_argument("--record-kb", type=float)
    ap.add_argument("--retention-years", type=float)
    ap.add_argument("--growth", type=float, help="yearly growth multiplier, e.g. 2 for doubling")
    ap.add_argument("--years", type=int, help="projection horizon in years")
    ap.add_argument("--media-uploads", type=float, help="media uploads per day")
    ap.add_argument("--media-mb", type=float, help="average media size in MB")
    ap.add_argument("--media-views", type=float, help="media views per day")
    ap.add_argument("--concurrent-fraction", type=float, help="share of DAU connected in realtime at peak (0-1)")
    return ap.parse_args(argv)


def _raw_from_args(args) -> dict:
    raw: dict = {}
    if args.input:
        text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        try:
            raw = json.loads(text)
        except json.JSONDecodeError as exc:
            raise InputError(f"Input is not valid JSON: {exc}") from exc
        if not isinstance(raw, dict):
            raise InputError("Input must be a JSON object")
    flat = {
        "name": args.name, "dau": args.dau, "mau": args.mau,
        "reads_per_user_per_day": args.reads, "writes_per_user_per_day": args.writes,
        "peak_factor": args.peak_factor, "request_kb": args.request_kb,
        "response_kb": args.response_kb, "record_kb": args.record_kb,
        "retention_years": args.retention_years,
    }
    for key, value in flat.items():
        if value is not None:
            raw[key] = value
    nested = {
        "growth": {"yearly_multiplier": args.growth, "years": args.years},
        "media": {"uploads_per_day": args.media_uploads, "avg_mb": args.media_mb, "views_per_day": args.media_views},
        "realtime": {"peak_concurrent_fraction": args.concurrent_fraction},
    }
    for group, values in nested.items():
        for key, value in values.items():
            if value is not None:
                raw.setdefault(group, {})[key] = value
    return raw


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    if args.example:
        print(json.dumps(EXAMPLE, indent=2))
        return 0
    try:
        raw = _raw_from_args(args)
        if "dau" not in raw:
            raise InputError("Provide --dau or an --input file with 'dau'. Run with --example for a starter file.")
        result = estimate(raw)
    except InputError as exc:
        print(f"estimate.py: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"estimate.py: cannot read input: {exc}", file=sys.stderr)
        return 2
    md = to_markdown(result)
    js = json.dumps(result, indent=2)
    if args.out_md:
        with open(args.out_md, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(md + "\n")
    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(js + "\n")
    if args.format == "md":
        print(md)
    elif args.format == "json":
        print(js)
    else:
        print(md)
        print("\n```json")
        print(js)
        print("```")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OverflowError:
        sys.exit("estimate.py: one of the numbers is too large to calculate with. Check the inputs: years, growth and sizes.")
    except OSError as exc:
        sys.exit(f"estimate.py: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")

#!/usr/bin/env python3
"""Verify the HTTP Runtime 2.3.1 Pi 5 evidence and published result tables."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re
from statistics import median


ROOT = Path(__file__).resolve().parent
CORE_SOURCE = "8a66dce5f1e59daca63185e07fabd2cedab65483"
CORE_IMAGE = "a3dfd639bf144bbc663928c697af71a977f001e92392e0b47ec254ddf0c0133b"
CORE_ARCHIVE = "coakka-http-runtime-native-2.3.0-linux-aarch64.tar.gz"
ARCHIVE_SHA = "0a80c7b43af2220d6cfaeae73e334df93baa70c299d57232b3a476df556b4a95"
GENERATOR_SHA = "5090ade148c09fd5b692cefabbfb1b6e219066c5e14b190205ab15f22c507720"
WORKLOAD = {
    "protocol": "HTTP/1.1", "path": "/fixed", "response_bytes": 32, "connections": 64,
    "duration_seconds": 10, "server_cpus": [0, 1], "generator_cpus": [2, 3],
}
RELEASE = (
    "native-c", "native-cpp", "go-coakka", "node-coakka", "bun-coakka", "python-coakka",
    "kotlin-coakka", "csharp-coakka", "swift-coakka",
)
FRAMEWORKS = (
    "go-coakka", "go-chi", "go-gin", "node-coakka", "node-express", "node-fastify",
    "bun-coakka", "bun-elysia", "bun-hono", "python-coakka", "python-fastapi", "python-starlette",
)
MANAGED = ("csharp-coakka", "csharp-kestrel", "swift-coakka", "swift-vapor", "swift-hummingbird")
JVM = (
    "kotlin-coakka", "jvm-tomcat-direct", "kotlin-jetty", "kotlin-webflux",
    "kotlin-mvc-tomcat", "kotlin-undertow", "kotlin-vertx",
)
BUN_PAIR = ("bun-coakka", "bun-direct")
CPU = ("node-coakka", "node-fastify", *BUN_PAIR)
CAMPAIGNS = {
    "release-confirmation": ("Release confirmation", RELEASE, "separate"),
    "framework": ("Framework comparison", FRAMEWORKS + MANAGED, "same-connections"),
    "bun-serve": ("Bun.serve() paired comparison", BUN_PAIR, "same-connections"),
    "jvm": ("JVM framework comparison", JVM, "same-connections"),
    "node-bun-cpu": ("CPU efficiency", CPU, "middle-10-seconds"),
}
LABELS = dict(zip(RELEASE, (
    "Native C", "Native C++", "CoAkka Go", "CoAkka Node.js", "CoAkka Bun", "CoAkka Python",
    "CoAkka JVM", "CoAkka C#", "CoAkka Swift",
), strict=True))
LABELS.update({
    "go-chi": "Chi 5.3.2", "go-gin": "Gin 1.12.0", "node-express": "Express 5.2.1",
    "node-fastify": "Fastify 5.12.4", "bun-direct": "Bun.serve()", "bun-elysia": "Elysia 1.4.30",
    "bun-hono": "Hono 4.13.7", "python-fastapi": "FastAPI 0.141.1 + Uvicorn 0.52.4",
    "python-starlette": "Starlette 1.6.0 + Uvicorn 0.52.4", "jvm-tomcat-direct": "Tomcat direct servlet",
    "kotlin-jetty": "Jetty 12.1.13", "kotlin-webflux": "Spring WebFlux 6.2.19 + Reactor Netty 1.2.18",
    "kotlin-mvc-tomcat": "Spring MVC 6.2.19 + Tomcat 10.1.50", "kotlin-undertow": "Undertow 2.3.26.Final",
    "kotlin-vertx": "Vert.x Web 4.5.34", "csharp-kestrel": "ASP.NET Core Minimal APIs + Kestrel",
    "swift-vapor": "Vapor", "swift-hummingbird": "Hummingbird",
})


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha256(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def round_number(row):
    return int(row["attempt"].split("-", 1)[0])


def verify_identity(row, key):
    loaded = row["loaded"]
    require(row["identity_stable"] is True and sha256(loaded["sha256"]), f"{key}: loaded identity")
    native = loaded["native"]
    require(all(Path(name).name == name and sha256(digest) for name, digest in native.items()),
            f"{key}: native identities")
    core = [digest for name, digest in native.items() if name.startswith("libcoakka_http_host.so")]
    expected = [CORE_IMAGE] if row["lane"] in RELEASE else []
    require(core == expected, f"{key}: mapped Core image")


def verify_response_counts(row, campaign, key):
    result = row["metrics"]
    requests = result["requests"]
    histogram = result["latency_us_counts"]
    require(type(requests) is int and requests > 0 and bool(histogram)
            and all(type(latency) is int and latency >= 0 and type(count) is int and count > 0
                    for latency, count in histogram)
            and [latency for latency, _ in histogram] == sorted({latency for latency, _ in histogram})
            and sum(count for _, count in histogram) == requests, f"{key}: latency frequencies")
    require(result["req_s"] == requests / WORKLOAD["duration_seconds"], f"{key}: throughput window")
    total = row["http_200_total"]
    require(type(total) is int and (total >= requests if campaign == "node-bun-cpu" else total == requests),
            f"{key}: HTTP 200 accounting")
    for percentile in (50, 95, 99):
        target = (requests * percentile + 99) // 100
        cumulative = 0
        for latency, count in histogram:
            cumulative += count
            if cumulative >= target:
                require(result[f"p{percentile}_ms"] == latency / 1000, f"{key}: p{percentile} drift")
                break
    if row["lane"] in ("native-c", "native-cpp"):
        terminal = row["native_totals"]
        require(terminal["terminals"] >= terminal["requests"] >= requests and terminal["other"] == 0,
                f"{key}: native terminal accounting")


def verify_run(row, campaign):
    _, fixtures, warmup_mode = CAMPAIGNS[campaign]
    lane = row["lane"]
    key = f"{campaign}/{row['attempt']}"
    require(lane in fixtures and re.fullmatch(rf"(?:0[1-3])-{re.escape(lane)}-[1-9][0-9]*", row["attempt"]),
            f"{key}: fixture or round")
    warmup = row["warmup_seconds"]
    expected_warmup = (30, 40) if campaign == "jvm" else (
        (30,) if lane in ("kotlin-coakka", "csharp-coakka", "csharp-kestrel") else (5,)
    )
    require(row["warmup_mode"] == warmup_mode and warmup in expected_warmup, f"{key}: warm-up profile")
    require((warmup != 40 or round_number(row) == 1), f"{key}: warm-up check round")
    require(row["outcome"] in ("admitted", "thermal-rejected", "rejected", "client-limited")
            and row["admitted"] is (row["outcome"] == "admitted"), f"{key}: admission status")
    if not row["admitted"]:
        require(isinstance(row["reason"], str) and bool(row["reason"].strip()), f"{key}: exclusion reason")
        return

    samples = [sample for sample in row["thermal"] if sample["phase"] != "cooldown"]
    require(bool(samples) and all(0 < sample["temp_mC"] < 49600
            and sample["throttled"] == "throttled=0x0" and sample["fan_state"] == 4 for sample in samples),
            f"{key}: thermal admission")
    use = row["resource_use"]
    intervals = use["generator_busy_intervals"]
    require(bool(intervals) and all(set(sample) == {"cpu2", "cpu3"}
            and all(0 <= value < 90 for value in sample.values()) for sample in intervals)
            and use["generator_cpu_peak_percent"] == max(value for sample in intervals for value in sample.values()),
            f"{key}: generator headroom")
    for side in ("server", "client"):
        cpu_seconds = use[f"{side}_cpu_user_s"] + use[f"{side}_cpu_system_s"]
        require(use["elapsed_seconds"] > 0 and 0 < use[f"{side}_cpu_percent"] <= 202
                and math.isclose(use[f"{side}_cpu_percent"], 100 * cpu_seconds / use["elapsed_seconds"])
                and 0 < use[f"{side}_rss_median_kib"] <= use[f"{side}_rss_sampled_peak_kib"],
                f"{key}: {side} CPU/RSS accounting")
    network = row["network"]
    require(network["mode"] == "isolated-linux-loopback" and network["interfaces"] == ["lo"]
            and network["nft_tables"] == [] and not any(network["legacy_tables"].values())
            and network["conntrack_entries"] in (0, None)
            and network["namespace"] and network["host_namespace"]
            and network["namespace"] != network["host_namespace"]
            and network["namespace"] == use["network_namespace"], f"{key}: isolated loopback")
    allowed_exit = (0, 143) if lane in JVM else (0,)
    require(row["server_exit"] in allowed_exit and sha256(row["request_log_sha256"])
            and sha256(row["runner_sha256"]), f"{key}: clean shutdown and evidence hashes")
    verify_identity(row, key)
    verify_response_counts(row, campaign, key)
    cpu_seconds = use["server_cpu_user_s"] + use["server_cpu_system_s"]
    require(math.isclose(use["server_cpu_s_per_million_responses"],
                         cpu_seconds * 1_000_000 / row["metrics"]["requests"]),
            f"{key}: server CPU efficiency denominator")


def load_evidence(campaign, root=ROOT):
    title, fixtures, _ = CAMPAIGNS[campaign]
    data = json.loads((root / f"{campaign}-evidence-rpi5.json").read_text())
    require((data["schema"], data["campaign"], data["connector_version"], data["core_sdk_version"],
             data["core_release_seal"], data["core_source_revision"], data["c_abi"])
            == (4, title, "2.3.1", "2.3.0", "af7116c6", CORE_SOURCE, 10),
            f"{campaign}: release identity")
    host = data["host"]
    require("Raspberry Pi 5" in host["board"] and bool(host["kernel"].strip())
            and host["generator_version"] == "1.64.0" and host["generator_sha256"] == GENERATOR_SHA
            and host["governors_restored"] is True and host["native_archive_sha256"] == ARCHIVE_SHA,
            f"{campaign}: host and generator")
    require(data["workload"] == WORKLOAD and data["expected_fixtures"] == list(fixtures),
            f"{campaign}: workload or fixture drift")
    packages = data["package_inputs_sha256"]
    require(packages[CORE_ARCHIVE] == ARCHIVE_SHA
            and all(Path(name).name == name and sha256(digest) for name, digest in packages.items()),
            f"{campaign}: package input digests")
    rows = data["runs"]
    require({row["lane"] for row in rows} == set(fixtures), f"{campaign}: absent fixture evidence")
    keys = [(row["cohort"], row["attempt"]) for row in rows]
    require(len(keys) == len(set(keys)), f"{campaign}: duplicate attempt")
    for row in rows:
        verify_run(row, campaign)
    return rows


def qualified_fixtures(rows, campaign):
    measures, warmups = defaultdict(list), defaultdict(list)
    for row in rows:
        if row["admitted"]:
            destination = warmups if row["warmup_seconds"] == 40 else measures
            destination[row["lane"]].append(row)
    qualified, excluded = {}, {}
    for lane in CAMPAIGNS[campaign][1]:
        baseline, checks = measures[lane], warmups[lane]
        rounds = [round_number(row) for row in baseline]
        require(len(rounds) == len(set(rounds)) and len(checks) <= 1, f"{campaign}/{lane}: duplicate admitted round")
        if baseline:
            require(all(row["loaded"] == baseline[0]["loaded"] for row in baseline),
                    f"{campaign}/{lane}: mixed loaded identities")
        reason = None
        if sorted(rounds) != [1, 2, 3] or (campaign == "jvm" and not checks):
            reason = f"{len(baseline)}/3 timed runs and {len(checks)}/1 warm-up checks passed"
            warmup = len(baseline) == 3
            if any(row["lane"] == lane and (row["warmup_seconds"] == 40) == warmup
                   and row["outcome"] == "thermal-rejected"
                   and any(sample["phase"] != "cooldown" for sample in row["thermal"]) for row in rows):
                reason += ". A required run reached the 49.60°C cutoff"
        elif campaign == "jvm":
            ratio = checks[0]["metrics"]["req_s"] / median(row["metrics"]["req_s"] for row in baseline)
            if checks[0]["loaded"] != baseline[0]["loaded"]:
                reason = "warm-up check loaded different artifacts"
            elif abs(ratio - 1) > 0.05:
                reason = f"40 s check was {(ratio - 1) * 100:+.2f}% from the 30 s median"
        if reason is None:
            qualified[lane] = baseline
        else:
            require(campaign == "jvm", f"{campaign}/{lane}: incomplete qualified campaign")
            excluded[lane] = reason
    return qualified, excluded


def summary_row(lane, rows, *, cpu_efficiency=False):
    def usage(name):
        return median(row["resource_use"][name] for row in rows)

    def peak_rss(side):
        return max(row["resource_use"][f"{side}_rss_sampled_peak_kib"] for row in rows) / 1024

    if cpu_efficiency:
        middle = sorted(rows, key=lambda row: row["resource_use"]["server_cpu_s_per_million_responses"])[1]
        secondary = f"{1_000_000 / middle['resource_use']['server_cpu_s_per_million_responses']:,.1f}"
        server_rss, client_rss = f"{peak_rss('server'):.2f}", f"{peak_rss('client'):.2f}"
    else:
        ordered = sorted(rows, key=lambda row: row["metrics"]["req_s"])
        middle = ordered[1]
        secondary = f"{ordered[0]['metrics']['req_s']:,.1f}–{ordered[2]['metrics']['req_s']:,.1f}"
        idle = median(row["server_rss_idle_kib"] for row in rows) / 1024
        recovered = median(row["server_rss_recovered_kib"] for row in rows) / 1024
        server_rss = f"{idle:.2f} / {usage('server_rss_median_kib') / 1024:.2f} / {peak_rss('server'):.2f} / {recovered:.2f}"
        client_rss = f"{usage('client_rss_median_kib') / 1024:.2f} / {peak_rss('client'):.2f}"
    peak_temperature = max(sample["temp_mC"] for row in rows for sample in row["thermal"]) / 1000
    return [
        LABELS[lane], f"{middle['metrics']['req_s']:,.1f}", secondary, f"{middle['metrics']['p99_ms']:.3f}",
        f"{usage('server_cpu_percent'):.1f}", f"{usage('client_cpu_percent'):.1f}",
        server_rss, client_rss, f"{peak_temperature:.2f}",
    ]


def verify_summary_tables(page, expected, excluded=None):
    lines = page.read_text().splitlines()
    rows = []
    for index, heading in enumerate(lines):
        if not (heading.startswith("| Fixture | Median req/s |") or
                heading.startswith("| Fixture | Req/s | Median req/CPU-s |")):
            continue
        for line in lines[index + 2:]:
            if not line.startswith("|"):
                break
            rows.append([cell.strip() for cell in line.strip("|").split("|")])
    require(rows == expected, f"{page.name}: summary table drift")
    if excluded is not None:
        notes = [f"- {LABELS[lane]} — {reason}." for lane, reason in excluded.items()]
        actual = []
        for index, heading in enumerate(lines):
            if heading.lstrip("#").strip() == "Excluded from the comparison":
                for line in lines[index + 2:]:
                    if not line.startswith("- "):
                        break
                    actual.append(line)
        require(actual == notes, f"{page.name}: JVM exclusions drift")


def verify(root):
    runs = {name: load_evidence(name, root) for name in CAMPAIGNS}
    qualified = {}
    for name, rows in runs.items():
        qualified[name], excluded = qualified_fixtures(rows, name)
        if name == "jvm":
            jvm_excluded = excluded

    def tables(campaign, lanes):
        return [summary_row(lane, qualified[campaign][lane], cpu_efficiency=campaign == "node-bun-cpu")
                for lane in lanes]

    confirmations = tables("release-confirmation", RELEASE)
    frameworks = tables("framework", FRAMEWORKS)
    managed = tables("framework", MANAGED)
    jvm = tables("jvm", qualified["jvm"])
    verify_summary_tables(root / "README.md", confirmations[:2] + frameworks + jvm + managed, jvm_excluded)
    verify_summary_tables(root / "benchmark-runs-rpi5.md", confirmations + managed)
    verify_summary_tables(root / "release-2.3.1.md", confirmations)
    verify_summary_tables(root / "framework-runs-rpi5.md", frameworks)
    verify_summary_tables(root / "bun-serve-runs-rpi5.md", tables("bun-serve", BUN_PAIR))
    verify_summary_tables(root / "node-bun-cpu-runs-rpi5.md", tables("node-bun-cpu", CPU))
    for page in ("jvm-full-runs-rpi5.md", "jvm-framework-runs-rpi5.md"):
        verify_summary_tables(root / page, jvm, jvm_excluded)
    return sum(row["admitted"] for rows in runs.values() for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="benchmark report directory")
    args = parser.parse_args()
    try:
        admitted = verify(args.root)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(1, f"Evidence check failed: {error}\n")
    print(f"Verified {admitted} admitted runs and their qualified report tables.")


if __name__ == "__main__":
    main()

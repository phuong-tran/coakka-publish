#!/usr/bin/env python3
"""Verify HTTP Runtime Pi 5 evidence and published result tables."""

import argparse
from collections import defaultdict, Counter
import json
import math
from pathlib import Path
import re
from statistics import median, mean


ROOT = Path(__file__).resolve().parent
CORE_SOURCE = "20ea61afd8284dc257b6ed84b3977bb71b9ea65f"
CORE_IMAGE = "32e3c3b254d239b1d86c8fa461c1bc1c87857db5bd9bb050286d0ebfd1534fda"
CORE_ARCHIVE = "coakka-http-runtime-native-2.5.0-linux-aarch64.tar.gz"
ARCHIVE_SHA = "e2b992714a187404498126fc42d0d6d0132925a28deb07c8b76c5b43045d7f48"
GENERATOR_SHA = "5090ade148c09fd5b692cefabbfb1b6e219066c5e14b190205ab15f22c507720"
EXTENDED = {
    "release-confirmation": [
        "bun-coakka",
        "kotlin-coakka",
        "node-coakka",
        "python-coakka"
    ],
    "framework": [
        "python-coakka"
    ],
    "bun-serve": [
        "bun-coakka"
    ],
    "node-bun-cpu": [
        "bun-coakka",
        "node-coakka"
    ],
    "rust": [],
    "jvm": []
}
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
RUST = ("rust-coakka", "rust-rocket", "rust-hyper", "rust-actix", "rust-axum")
STABILITY_CHECKS = ("jvm", "rust")
BUN_PAIR = ("bun-coakka", "bun-direct")
CPU = ("node-coakka", "node-fastify", *BUN_PAIR)
CAMPAIGNS = {
    "release-confirmation": ("Release confirmation", RELEASE, "separate"),
    "framework": ("Framework comparison", FRAMEWORKS + MANAGED, "same-connections"),
    "bun-serve": ("Bun.serve() paired comparison", BUN_PAIR, "same-connections"),
    "jvm": ("JVM framework comparison", JVM, "same-connections"),
    "node-bun-cpu": ("CPU efficiency", CPU, "middle-10-seconds"),
    "rust": ("Rust framework comparison", RUST, "same-connections"),
}
LABELS = dict(zip(RELEASE, (
    "Native C", "Native C++", "CoAkka Go", "CoAkka Node.js", "CoAkka Bun", "CoAkka Python",
    "CoAkka JVM", "CoAkka C#", "CoAkka Swift",
), strict=True))
LABELS.update({
    "rust-coakka": "CoAkka Rust 2.5.2 (AUTO)", "rust-rocket": "Rocket 0.5.4",
    "rust-hyper": "Hyper 1.13.1", "rust-actix": "Actix Web 4.25.0", "rust-axum": "Axum 0.8.9",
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
    expected = [CORE_IMAGE] if row["lane"] in (*RELEASE, "rust-coakka") else []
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


def required_runs(campaign, lane):
    if lane in ("native-c", "native-cpp"):
        return 5
    return 5 if lane in EXTENDED[campaign] else 3


RECHECKS = {
    "release-confirmation": ("native-cpp", "go-coakka", "node-coakka", "python-coakka",
                             "csharp-coakka", "swift-coakka"),
    "framework": ("bun-coakka", "python-coakka", "csharp-coakka", "swift-coakka"),
    "bun-serve": ("bun-coakka",),
    "node-bun-cpu": ("node-coakka", "bun-coakka"),
    "jvm": (),
}
SWIFT_HOSTS = (
    "02104278643ef8c43e437f3cb6240d56951091166ca743c89142860f658d9eda",
    "0d834e5fb41f8c8e1eec09c775bcceb0fe1ada6706055015927a87418f03c59b",
)


def series_rate(campaign, rows):
    if campaign == "node-bun-cpu":
        return mean(1_000_000 / row["resource_use"]["server_cpu_s_per_million_responses"]
                    for row in rows)
    return sum(row["metrics"]["requests"] for row in rows) / (WORKLOAD["duration_seconds"] * len(rows))


def compare_series(campaign, lane, initial, repeat):
    """Validate both complete series before comparing their unrounded means."""
    label = f"{campaign}/{lane}"
    for cohort, observations, size in (("initial", initial, required_runs(campaign, lane)),
                                       ("recheck", repeat, 5)):
        require(sorted(map(round_number, observations)) == list(range(1, size + 1)),
                f"{label}: incomplete {cohort} series")
        require(all(row["lane"] == lane and row["admitted"] and row.get("series", "initial") == cohort
                    for row in observations), f"{label}: series membership")
        require(all(row["loaded"] == observations[0]["loaded"] for row in observations),
                f"{label}: mixed loaded identities")
    both = initial + repeat
    require(len({row["request_log_sha256"] for row in both}) == len(both), f"{label}: duplicate load")
    require(max(row["metrics"]["request_window_unix_us"][1] for row in initial) <
            min(row["metrics"]["request_window_unix_us"][0] for row in repeat),
            f"{label}: overlapping series")
    require(all(row["observed_configuration"] == initial[0]["observed_configuration"] for row in both),
            f"{label}: different observed configuration")
    expected = initial[0]["loaded"].copy()
    if lane == "swift-coakka":
        require(expected["sha256"] == SWIFT_HOSTS[0], f"{label}: initial Swift host")
        expected["sha256"] = SWIFT_HOSTS[1]
    require(repeat[0]["loaded"] == expected, f"{label}: different mapped identities")
    first, second = (series_rate(campaign, observations) for observations in (initial, repeat))
    return "recheck" if second > first else "initial"


def check_selection(data, campaign):
    choices = data["selected_series"]
    alternate = data["other_series"]
    require(set(choices) == set(RECHECKS[campaign]) == set(alternate), f"{campaign}: recheck scope")
    for lane in RECHECKS[campaign]:
        selected = [row for row in data["runs"] if row["lane"] == lane]
        other = alternate[lane]
        for row in other:
            verify_run(row, campaign)
        initial, repeat = (selected, other) if choices[lane] == "initial" else (other, selected)
        require(compare_series(campaign, lane, initial, repeat) == choices[lane],
                f"{campaign}/{lane}: wrong series selected")


def selection_table(root):
    output = []
    for campaign, lanes in RECHECKS.items():
        if not lanes:
            continue
        data = json.loads((root / f"{campaign}-evidence-rpi5.json").read_bytes())
        for lane in lanes:
            choice = data["selected_series"][lane]
            selected = [row for row in data["runs"] if row["lane"] == lane]
            other = data["other_series"][lane]
            series = (selected, other) if choice == "initial" else (other, selected)
            row = [CAMPAIGNS[campaign][0], LABELS[lane],
                   "req/CPU-s" if campaign == "node-bun-cpu" else "req/s"]
            for observations in series:
                temps = [max(r["thermal_window"][field] for r in observations) / 1000
                         for field in ("start_temp_mC", "measured_peak_mC", "post_run_mC")]
                row.extend([f"{series_rate(campaign, observations):,.2f} ({len(observations)})",
                            " / ".join(f"{t:.2f}" for t in temps)])
            output.append([*row, choice.capitalize()])
    return output


def attempt_row(row):
    window = row.get("thermal_window")
    temperature = " / ".join(f"{window[k] / 1000:.2f}" for k in ("start_temp_mC", "measured_peak_mC")) if window else "—"
    metrics = row.get("metrics")
    use = row.get("resource_use")
    values = [LABELS[row["lane"]], row["attempt"], str(row["warmup_seconds"]),
              f"{metrics['req_s']:,.1f}" if metrics else "—", f"{metrics['p99_ms']:.3f}" if metrics else "—",
              f"{use['server_cpu_user_s'] + use['server_cpu_system_s']:.2f}" if use else "—",
              temperature, "Admitted" if row["admitted"] else row["reason"]]
    for side in ("server", "client"):
        values.append(f"{use[side + '_cpu_percent']:.1f}" if use else "—")
    for side in ("server", "client"):
        values.append(" / ".join(f"{use[side + '_rss_' + key + '_kib'] / 1024:.2f}"
                                 for key in ("median", "sampled_peak")) if use else "—")
    return values


def verify_run(row, campaign):
    fixtures = CAMPAIGNS[campaign][1]
    lane = row["lane"]
    key = f"{campaign}/{row['attempt']}"
    require(lane in fixtures and re.fullmatch(rf"(?:0[1-5])-{re.escape(lane)}-[1-9][0-9]*", row["attempt"]),
            f"{key}: fixture or round")
    extra = row["cohort"].startswith("more-")
    require(extra == (round_number(row)>3), f"{key}: round and cohort mismatch")
    if lane in ("native-c", "native-cpp"):
        cohort = "more-native-five" if extra else "native-five"
        require(row["cohort"] == cohort, f"{key}: expected fresh native measurement")
    elif extra:
        scheduled = RECHECKS[campaign] if row.get("series") == "recheck" else EXTENDED[campaign]
        require(lane.endswith("-coakka") and lane in scheduled,
                f"{key}: unscheduled extra measurement")
    if extra:
        expected = f"{round_number(row)-3:02d}"+row["attempt"][2:]
        require(row["source_attempt"] == expected, f"{key}: original attempt")
    verify_measurement(row, campaign)


def verify_measurement(row, campaign):
    """Apply the same admission rules to scheduled and standalone measurements."""
    lane = row["lane"]
    key = f"{campaign}/{row['attempt']}"
    warmup_mode = CAMPAIGNS[campaign][2]
    warmup = row["warmup_seconds"]
    expected_warmup = (30, 40) if campaign in STABILITY_CHECKS else (
        (30,) if lane in ("kotlin-coakka", "csharp-coakka", "csharp-kestrel") else (5,)
    )
    require(row["warmup_mode"] == warmup_mode and warmup in expected_warmup, f"{key}: warm-up profile")
    require((warmup != 40 or round_number(row) == 1), f"{key}: warm-up check round")
    require(row["outcome"] in ("admitted", "thermal-rejected", "rejected", "client-limited")
            and row["admitted"] is (row["outcome"] == "admitted"), f"{key}: admission status")
    if not row["admitted"]:
        require(isinstance(row["reason"], str) and bool(row["reason"].strip()), f"{key}: exclusion reason")
        if campaign != "rust":
            return

    samples = row["thermal"]
    require(bool(samples) and all(sample["throttled"] == "throttled=0x0" and sample["fan_state"] == 4
                                  for sample in samples), f"{key}: fan or throttling")
    timed = [s for s in samples if s["phase"] == "timed"]
    start, end = row["resource_use"].get("resource_window_unix_us", row["metrics"]["request_window_unix_us"])
    before = [s for s in samples if s["phase"] in ("timed-start", "timed") and s["unix_us"] < start]
    active = [s["temp_mC"] for s in timed if start <= s["unix_us"] <= end]
    post = [s["temp_mC"] for s in samples if s["phase"] == "timed-end"]
    require(before and active and len(post) == 1, f"{key}: thermal sampling")
    window = row["thermal_window"]
    require(window == {"start_temp_mC": before[-1]["temp_mC"], "measured_peak_mC": max(active),
                       "post_run_mC": post[0]}, f"{key}: thermal window")
    if not row["admitted"]:
        return
    require(0 < window["start_temp_mC"] < 50000 and 0 < max(active) <= 50000
            and 0 < post[0] <= 50000, f"{key}: thermal admission")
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


def verify_cpp_followup(data):
    """Keep the independent C++ load outside both five-run series."""
    row = data["latest_cpp_run"]
    require(row["lane"] == "native-cpp" and row["cohort"] == "cpp-single"
            and row["attempt"] == "01-native-cpp-1" and row["admitted"] is True
            and "series" not in row, "C++ follow-up: expected one admitted run")
    verify_measurement(row, "release-confirmation")
    previous = [r for r in data["runs"] if r["lane"] == "native-cpp"]
    previous.extend(data["other_series"]["native-cpp"])
    for prior in previous:
        if not prior["admitted"]:
            continue
        require(all(row[field] == prior[field] for field in
                    ("loaded", "observed_configuration", "runner_sha256")),
                "C++ follow-up: different fixture or runner")
        require(row["request_log_sha256"] != prior["request_log_sha256"]
                and row["metrics"]["request_window_unix_us"][0]
                > prior["metrics"]["request_window_unix_us"][1],
                "C++ follow-up: reused or overlapping run")
    return row


def rust_exclusion(row):
    window = row["thermal_window"]
    start, peak = window["start_temp_mC"], window["measured_peak_mC"]
    busy = row["resource_use"]["generator_cpu_peak_percent"]
    reason = f"Measured peak {peak / 1000:.2f}°C"
    if start >= 50000:
        reason = f"Timed start {start / 1000:.2f}°C, measured peak {peak / 1000:.2f}°C"
    reason += f". One generator core reached {busy:.2f}%"
    if row["server_exit"]:
        reason += f'. The server exited with status {row["server_exit"]} ({row["shutdown_error"]})'
    return reason


def verify_rust_attempt(row, fixture):
    """Keep the HTTP window independent of whole-process terminal counts."""
    key = row["attempt"]
    count = row["metrics"]["requests"]
    counts = row["http_counts"]
    require(counts["done"] == counts["succeeded"] == counts["status_200_log_rows"] == count
            and 0 <= counts["started"] - count <= WORKLOAD["connections"]
            and counts["failed"] == counts["errored"] == counts["timeout"] == 0,
            f"{key}: HTTP counters")
    duration = row["warmup_seconds"] + WORKLOAD["duration_seconds"]
    require(duration <= row["elapsed_reported_s"] <= duration + 0.5
            and row["cooldown_start_ceiling_mC"] == 40000
            and row["cohort"] == ("check" if row["warmup_seconds"] == 40 else "series"),
            f"{key}: Rust timing")
    require(row["loaded"]["sha256"] == fixture["exe_sha256"] and sha256(fixture["exe_sha256"])
            and sha256(row["request_log_sha256"]), f"{key}: Rust fixture")
    expected_bytes = 266 if row["lane"] == "rust-rocket" else 148
    require(row["response_wire_bytes"] == expected_bytes, f"{key}: HTTP response size")
    if row["lane"] == "rust-coakka":
        require(row["requested_cpu_policy"] == "AUTO" and row["observed_configuration"] == {
            "abi": 10, "active_loops": 2, "request_batch": 8, "terminal_batch": 8,
            "io_uring": False, "route": "get", "header": "owned",
        }, f"{key}: Rust AUTO configuration")
        totals = row["native_totals"]
        require(totals["terminals"] >= totals["requests"] >= count
                and totals["requests"] == totals["accepted"] + totals["stale"]
                and totals["other"] == 0, f"{key}: Rust host accounting")

    if not row["admitted"]:
        # Thermal checks can stop a turn before the post-load image check.
        # Hyper also exited nonzero, so its final outcome is a general rejection.
        verify_response_counts(row, "rust", key)
        busy = max(value for pair in row["resource_use"]["generator_busy_intervals"] for value in pair.values())
        require(row["outcome"] in ("thermal-rejected", "rejected")
                and busy == row["resource_use"]["generator_cpu_peak_percent"] >= 90
                and row["thermal_window"]["measured_peak_mC"] > 50000
                and row["reason"].startswith("ThermalLimit("), f"{key}: Rust exclusion")
        if row["lane"] == "rust-hyper":
            require(row["server_exit"] == 1 and row["shutdown_error"] == "IncompleteMessage",
                    f"{key}: Hyper shutdown")


def load_rust_evidence(data):
    """Rust 2.5.2 has its own crate hashes and no series-selection round."""
    host = data["host"]
    require((data["schema"], data["campaign"], data["connector_version"], data["core_sdk_version"],
             data["core_release_seal"], data["core_source_revision"], data["c_abi"])
            == (1, CAMPAIGNS["rust"][0], "2.5.2", "2.5.0", "ce4a86d5", CORE_SOURCE, 10),
            "Rust release identity")
    require("Raspberry Pi 5" in host["board"] and host["architecture"] == "aarch64"
            and host["generator_version"] == "1.64.0" and host["generator_sha256"] == GENERATOR_SHA
            and host["governors_restored"] is True and data["workload"] == WORKLOAD
            and data["expected_fixtures"] == list(RUST), "Rust host or workload")
    require(data["request"] == {
        "method": "GET", "body_bytes": 0, "tls": False, "in_flight_per_connection": 1,
        "generator_threads": 2, "content_type": "application/octet-stream",
        "response_ascii": "0123456789abcdef0123456789abcdef",
    }, "Rust request profile")
    packages = data["package_inputs_sha256"]
    require(packages["coakka-http-runtime-rust-2.5.2.crate"]
            == "6f621c6d9805f911dc4b24b62d4c092a308de9aab7d3f3b455181707e2d77578"
            and packages["coakka-http-runtime-rust-native-linux-aarch64-2.5.2.crate"]
            == "c6c42ad38cc358251b5f5c21307ff3c40b5d6ccc7375d89f070e778bdd1e2992",
            "Rust crate identity")
    rows = data["runs"]
    require({row["lane"] for row in rows} == set(RUST)
            and len({row["request_log_sha256"] for row in rows}) == len(rows),
            "Rust missing fixture or reused log")
    last_end = 0
    for row in rows:
        fixture = data["fixtures"][row["lane"]]
        require(sha256(packages[f"{fixture['package']}-{fixture['version']}.crate"])
                and all(sha256(value) for value in fixture["inputs_sha256"].values())
                and row["runner_sha256"] == host["runner_sha256"], "Rust inputs")
        verify_run(row, "rust")
        verify_rust_attempt(row, fixture)
        start, end = row["metrics"]["request_window_unix_us"]
        require(last_end < start < end, "Rust overlapping or unordered windows")
        last_end = end
    return rows


def load_evidence(campaign, root=ROOT):
    title, fixtures, _ = CAMPAIGNS[campaign]
    data = json.loads((root / f"{campaign}-evidence-rpi5.json").read_text())
    if campaign == "rust":
        return load_rust_evidence(data)
    require((data["schema"], data["campaign"], data["connector_version"], data["core_sdk_version"],
             data["core_release_seal"], data["core_source_revision"], data["c_abi"])
            == (4, title, "2.5.1", "2.5.0", "ce4a86d5", CORE_SOURCE, 10),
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
    require(data["extended_receivers"] == EXTENDED[campaign], f"{campaign}: repeat group mismatch")
    require(data["go_module"]["version"] == "v2.5.1"
            and data["go_module"]["module_sum"] == "h1:cxURUwbIAqUemkzkNkR6BliLpsoQaJ0uNq4Iux7+BlU=",
            f"{campaign}: Go module identity")
    rows = data["runs"]
    require({row["lane"] for row in rows} == set(fixtures), f"{campaign}: absent fixture evidence")
    keys = [(row["cohort"], row["attempt"]) for row in rows]
    require(len(keys) == len(set(keys)), f"{campaign}: duplicate attempt")
    for row in rows:
        verify_run(row, campaign)
    check_selection(data, campaign)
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
        needed = required_runs(campaign, lane)
        if baseline and baseline[0].get("series") == "recheck":
            needed = 5
        if sorted(rounds) != list(range(1,needed+1)) or (campaign in STABILITY_CHECKS and not checks):
            reason = f"{len(baseline)}/{needed} timed runs and {len(checks)}/1 warm-up checks passed"
            if any(r["lane"] == lane and r["outcome"] == "client-limited" for r in rows):
                reason += ". The generator reached the 90% per-core limit"
            if any(r["lane"] == lane and r.get("generator_counts") for r in rows):
                reason += ". The generator reported more completed requests than starts"
            warmup = len(baseline) == needed
            if any(row["lane"] == lane and (row["warmup_seconds"] == 40) == warmup
                   and row["outcome"] == "thermal-rejected"
                   and any(sample["phase"] != "cooldown" for sample in row["thermal"]) for row in rows):
                reason += ". A required run did not meet the temperature requirements"
        elif campaign in STABILITY_CHECKS:
            original = median(row["metrics"]["req_s"] for row in baseline if round_number(row) <= 3)
            ratio = checks[0]["metrics"]["req_s"] / original
            extended = checks[0]["metrics"]["req_s"] / mean(row["metrics"]["req_s"] for row in baseline)
            if checks[0]["loaded"] != baseline[0]["loaded"]:
                reason = "warm-up check loaded different artifacts"
            elif abs(ratio - 1) > 0.05:
                reason = f"40 s check was {(ratio - 1) * 100:+.2f}% from the original three-run median"
            elif needed == 5 and abs(extended - 1) > 0.05:
                reason = f"40 s check was {(extended - 1) * 100:+.2f}% from the five-run mean"
        if campaign == "jvm":
            thermal_rejections = [row for row in rows
                                  if row["lane"] == lane and row["outcome"] == "thermal-rejected"]
            if thermal_rejections:
                highest = max(s["temp_mC"] for row in thermal_rejections for s in row["thermal"])
                reason = f"Temperature outside the admission limits (maximum {highest / 1000:.2f}°C). All results for this receiver are excluded"
        if campaign == "rust":
            failures = [row for row in rows if row["lane"] == lane and not row["admitted"]]
            if failures:
                reason = rust_exclusion(failures[0])
        if reason is None:
            qualified[lane] = baseline
        else:
            require(campaign in STABILITY_CHECKS, f"{campaign}/{lane}: incomplete qualified campaign")
            excluded[lane] = reason
    return qualified, excluded


def pooled_p99(rows):
    counts = Counter()
    for row in rows:
        counts.update(dict(row["metrics"]["latency_us_counts"]))
    target = (sum(counts.values()) * 99 + 99) // 100
    for value in sorted(counts):
        target -= counts[value]
        if target <= 0:
            return value / 1000
    raise ValueError("missing response observations")


def summary_row(lane, rows, *, cpu_efficiency=False):
    """Keep latency and throughput from the same representative run."""
    require(len(rows) in (3, 5), f"{lane}: expected three or five qualified runs")
    return format_summary(lane, rows, cpu_efficiency=cpu_efficiency)


def format_summary(lane, rows, *, cpu_efficiency=False):
    def usage(field):
        return median(row["resource_use"][field] for row in rows)

    def peak(side):
        return max(row["resource_use"][f"{side}_rss_sampled_peak_kib"] for row in rows) / 1024

    if cpu_efficiency:
        ordered = sorted(rows, key=lambda row: row["resource_use"]["server_cpu_s_per_million_responses"])
        middle = ordered[len(ordered) // 2]
        efficiency = 1_000_000 / middle["resource_use"]["server_cpu_s_per_million_responses"]
        secondary = f"{efficiency:,.1f}"
        server_rss = f"{peak('server'):.2f}"
        client_rss = f"{peak('client'):.2f}"
    else:
        ordered = sorted(rows, key=lambda row: row["metrics"]["req_s"])
        middle = ordered[len(ordered) // 2]
        secondary = "—"
        if len(ordered) > 1:
            secondary = f"{ordered[0]['metrics']['req_s']:,.1f}–{ordered[-1]['metrics']['req_s']:,.1f}"
        idle = median(row["server_rss_idle_kib"] for row in rows) / 1024
        recovered = median(row["server_rss_recovered_kib"] for row in rows) / 1024
        server_rss = (f"{idle:.2f} / {usage('server_rss_median_kib') / 1024:.2f} / "
                      f"{peak('server'):.2f} / {recovered:.2f}")
        client_rss = f"{usage('client_rss_median_kib') / 1024:.2f} / {peak('client'):.2f}"
    temperature = max(sample["temp_mC"] for row in rows for sample in row["thermal"]) / 1000
    return [
        LABELS[lane], f"{middle['metrics']['req_s']:,.1f}", secondary, f"{middle['metrics']['p99_ms']:.3f}",
        f"{usage('server_cpu_percent'):.1f}", f"{usage('client_cpu_percent'):.1f}",
        server_rss, client_rss, f"{temperature:.2f}",
    ]


def average_row(campaign, lane, rows):
    seconds = WORKLOAD["duration_seconds"] * len(rows)
    rate = sum(row["metrics"]["requests"] for row in rows) / seconds
    efficiency = mean(1_000_000 / row["resource_use"]["server_cpu_s_per_million_responses"]
                      for row in rows)
    return [
        CAMPAIGNS[campaign][0], LABELS[lane], str(len(rows)),
        f"{rate:,.2f}", f"{efficiency:,.2f}", f"{pooled_p99(rows):.3f}",
    ]


def verify_summary_tables(page, expected, excluded=None):
    lines = page.read_text().splitlines()
    rows = []
    for index, heading in enumerate(lines):
        if not heading.startswith(("| Fixture | Median req/s |", "| Fixture | Req/s | Median req/CPU-s |",
                                   "| Fixture | Req/s | Req/s range |",
                                   "| Campaign | Fixture | Runs | Mean req/s |")):
            continue
        for line in lines[index + 2:]:
            if not line.startswith("|"):
                break
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if cells[0] == "Native C++ (latest run)":
                require(heading.startswith("| Fixture | Req/s | Req/s range |"),
                        f"{page.name}: standalone C++ result labeled as a median")
            rows.append(cells)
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
        require(actual == notes, f"{page.name}: exclusions drift")


def detail_rows(page, prefix):
    rows = []
    lines = page.read_text().splitlines()
    for i, line in enumerate(lines):
        if line.startswith(prefix):
            for line in lines[i+2:]:
                if not line.startswith("|"):
                    break
                rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows


def verify_detail_tables(root, runs):
    """Check every displayed attempt against the same series as its summary."""
    selected = selection_table(root)
    evidence = root / "evidence-rpi5.md"
    require(detail_rows(evidence, "| Campaign | Fixture | Unit |") == selected, "series comparison drift")

    def attempts(campaign, names):
        return [attempt_row(row) for name in names for row in runs[campaign] if row["lane"] == name]

    native = attempts("release-confirmation", RELEASE)
    app_hosts = attempts("framework", MANAGED)
    # Excluded thermal receivers remain in the JSON with all of their original readings.
    thermal = {r["lane"] for r in runs["jvm"] if r["outcome"] == "thermal-rejected"}
    jvm = attempts("jvm", [lane for lane in JVM if lane not in thermal])
    pages = {
        "benchmark-runs-rpi5.md": native + app_hosts,
        "framework-runs-rpi5.md": attempts("framework", FRAMEWORKS),
        "bun-serve-runs-rpi5.md": attempts("bun-serve", BUN_PAIR),
        "node-bun-cpu-runs-rpi5.md": attempts("node-bun-cpu", CPU),
        "jvm-framework-runs-rpi5.md": jvm,
        "jvm-full-runs-rpi5.md": jvm,
    }
    for name, expected in pages.items():
        displayed = detail_rows(root / name, "| Fixture | Attempt |")
        require(displayed == expected, f"{name}: attempt table drift")


def rust_check_row(lane, series, rows):
    baseline = median(row["metrics"]["req_s"] for row in series)
    check, = [r["metrics"]["req_s"] for r in rows if r["lane"] == lane and r["warmup_seconds"] == 40]
    return [LABELS[lane], f"{baseline:,.1f}", f"{check:,.1f}", f"{100 * (check / baseline - 1):+.2f}%"]


def verify_rust_details(page, rows, qualified):
    attempts = [attempt_row(row) for lane in qualified for row in rows if row["lane"] == lane]
    checks = [rust_check_row(lane, series, rows) for lane, series in qualified.items()]
    require(detail_rows(page, "| Fixture | Attempt |") == attempts, "Rust attempts drift")
    require(detail_rows(page, "| Fixture | 30 s observed median") == checks, "Rust stability checks drift")


def verify(root):
    runs = {name: load_evidence(name, root) for name in CAMPAIGNS}
    qualified = {}
    for name, rows in runs.items():
        qualified[name], excluded = qualified_fixtures(rows, name)
        if name == "jvm":
            jvm_excluded = excluded
        elif name == "rust":
            rust_excluded = excluded

    def tables(campaign, lanes):
        return [summary_row(lane, qualified[campaign][lane], cpu_efficiency=campaign == "node-bun-cpu")
                for lane in lanes]

    confirmations = tables("release-confirmation", RELEASE)
    data = json.loads((root / "release-confirmation-evidence-rpi5.json").read_bytes())
    latest = verify_cpp_followup(data)
    cpp = RELEASE.index("native-cpp")
    confirmations[cpp][0] = "Native C++ (five-run median)"
    confirmations.insert(cpp, ["Native C++ (latest run)", *format_summary("native-cpp", [latest])[1:]])
    frameworks = tables("framework", FRAMEWORKS)
    managed = tables("framework", MANAGED)
    jvm = tables("jvm", qualified["jvm"])
    rust = tables("rust", qualified["rust"])
    verify_summary_tables(root / "README.md", confirmations[:3] + frameworks + jvm + managed + rust,
                          {**jvm_excluded, **rust_excluded})
    rust_page = root / "rust-full-runs-rpi5.md"
    verify_summary_tables(rust_page, rust, rust_excluded)
    verify_rust_details(rust_page, runs["rust"], qualified["rust"])
    verify_summary_tables(root / "benchmark-runs-rpi5.md", confirmations + managed)
    verify_summary_tables(root / "release-2.5.1.md", confirmations)
    verify_summary_tables(root / "framework-runs-rpi5.md", frameworks)
    verify_summary_tables(root / "bun-serve-runs-rpi5.md", tables("bun-serve", BUN_PAIR))
    verify_summary_tables(root / "node-bun-cpu-runs-rpi5.md", tables("node-bun-cpu", CPU))
    for page in ("jvm-full-runs-rpi5.md", "jvm-framework-runs-rpi5.md"):
        verify_summary_tables(root / page, jvm, jvm_excluded)
    averages = [average_row(name, lane, rows)
                for name in CAMPAIGNS
                for lane, rows in qualified[name].items()]
    verify_summary_tables(root / "evidence-rpi5.md", averages)
    verify_detail_tables(root, runs)
    return int(latest["admitted"]) + sum(row["admitted"] for rows in runs.values() for row in rows)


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

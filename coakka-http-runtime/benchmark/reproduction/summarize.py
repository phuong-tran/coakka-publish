#!/usr/bin/env python3
"""Summarize admitted runs for the full matrix or a selected group."""

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

from release_controls import check_thermal_window, thermal_window


def read_json(path):
    return json.loads(path.read_text())


def verify_isolated_receipt(row, receipt):
    network = row.get("network", {})
    namespace = network.get("namespace")
    if (
        network.get("mode") != "isolated-linux-loopback"
        or not namespace
        or not network.get("host_namespace")
        or namespace == network["host_namespace"]
        or network.get("interfaces") != ["lo"]
        or network.get("nft_tables") != []
        or any(network.get("legacy_tables", {}).values())
        or network.get("conntrack_entries") not in (0, None)
        or row["timed"].get("network_namespace") != namespace
    ):
        raise ValueError(f"missing or incompatible isolated loopback evidence: {receipt}")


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


def summary(rows):
    if len(rows) not in (3, 5):
        raise ValueError("a complete series needs three or five measurements")

    def field(name):
        return statistics.median(row["timed"][name] for row in rows)

    def efficiency(row):
        return 1_000_000 / row["timed"]["server_cpu_s_per_million_responses"]

    def rate(row):
        return row["metrics"]["req_s"]

    # The CPU table uses both throughput and p99 from the median-efficiency run.
    rank_by = efficiency if rows[0]["warmup_mode"] == "middle-10-seconds" else rate
    middle = sorted(rows, key=rank_by)[len(rows) // 2]
    rates = [rate(row) for row in rows]
    return {
        "requests_per_second": rate(middle),
        "p99_ms": middle["metrics"]["p99_ms"],
        "request_rate_range": [min(rates), max(rates)],
        "median_requests_per_second": statistics.median(rates),
        "median_requests_per_server_cpu_second": statistics.median(map(efficiency, rows)),
        "mean_requests_per_second": statistics.mean(rates),
        "mean_requests_per_server_cpu_second": statistics.mean(map(efficiency, rows)),
        "pooled_p99_ms": pooled_p99(rows),
        "server_cpu_percent": field("server_cpu_percent"),
        "client_cpu_percent": field("client_cpu_percent"),
        "server_cpu_seconds_per_million": field("server_cpu_s_per_million_responses"),
        "server_rss_mib": {
            "idle": statistics.median(row["server_rss_idle_kib"] for row in rows) / 1024,
            "steady": field("server_rss_median_kib") / 1024,
            "sampled_peak": max(row["timed"]["server_rss_sampled_peak_kib"] for row in rows) / 1024,
            "recovered": statistics.median(row["server_rss_recovered_kib"] for row in rows) / 1024,
        },
        "client_rss_mib": {
            "steady": field("client_rss_median_kib") / 1024,
            "sampled_peak": max(row["timed"]["client_rss_sampled_peak_kib"] for row in rows) / 1024,
        },
        "peak_temperature_c": max(sample["temp_mC"] for row in rows for sample in row["thermal"])
        / 1000,
        "thermal_windows": [row["thermal_window"] for row in rows],
        "generator_peak_percent": max(row["timed"]["generator_cpu_peak_percent"] for row in rows),
        "http_200_responses": sum(row["metrics"]["requests"] for row in rows),
    }


def verify_observations(row, receipt):
    verify_isolated_receipt(row, receipt)
    samples = row["thermal"]
    if "thermal_window" not in row:
        # The first Go driver sampled temperature immediately before each CPU reading.
        # It has no explicit timestamps on the temperature samples.
        if (
            row["runner_sha256"]
            != "13c7e3ddb5d42d19b6d094819a90997621700193c1d47dbcd3e24964bb361e03"
        ):
            raise ValueError(f"missing thermal window: {receipt}")
        timed = (sample for sample in samples if sample["phase"] == "timed")
        for sample, cpu in zip(timed, row["timed"]["samples"], strict=True):
            sample["unix_us"] = cpu["unix_us"]
        if any(sample["temp_mC"] >= 49_600 for sample in samples):
            raise ValueError(f"exceeded the Go runner limit: {receipt}")

    bounds = row["timed"].get("resource_window_unix_us", row["metrics"]["request_window_unix_us"])
    window = thermal_window(samples, bounds)
    check_thermal_window(window)
    if window != row.setdefault("thermal_window", window):
        raise ValueError(f"recorded thermal window differs: {receipt}")
    if row["timed"]["generator_cpu_peak_percent"] >= 90 or any(
        sample["throttled"] != "throttled=0x0" for sample in samples
    ):
        raise ValueError(f"admitted receipt violates the measurement gates: {receipt}")
    if row["loaded_before"] != row["loaded_after"]:
        raise ValueError(f"loaded identity changed during the run: {receipt}")


def identity(row):
    return tuple(
        row["loaded_before"][key] for key in ("sha256", "native", "loaded_files", "file_inputs")
    )


def jvm_exclusion(rows, check):
    if not check:
        return "missing admitted 40-second warm-up check"
    if identity(check) != identity(rows[0]):
        return "warm-up check loaded different artifacts"
    median_rate = statistics.median(row["metrics"]["req_s"] for row in rows)
    if abs(check["metrics"]["req_s"] - median_rate) > 0.05 * median_rate:
        return "40-second warm-up check outside 5% of the 30-second median"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_dirs", type=Path, nargs="+")
    parser.add_argument("--matrix", type=Path, default=Path(__file__).with_name("matrix.json"))
    parser.add_argument(
        "--lane",
        action="append",
        default=[],
        help="select a fixture to report (repeat for more fixtures)",
    )
    parser.add_argument(
        "--complete",
        action="store_true",
        help="require three or five scheduled runs for every reported fixture",
    )
    parser.add_argument(
        "--additional",
        type=Path,
        action="append",
        default=[],
        help="two separate rounds in reverse then forward order",
    )
    parser.add_argument("--profile", help="campaign or recheck profile from the replay guide")
    args = parser.parse_args()
    repeats = read_json(Path(__file__).with_name("repeats.json"))
    extra = set(repeats.get(args.profile, []))
    recheck = (args.profile or "").startswith("recheck-")
    if recheck and not extra:
        parser.error("unknown recheck profile")
    if args.additional and not extra:
        parser.error("select a profile listed in repeats.json to include extra runs")
    lanes = read_json(args.matrix)["lanes"]
    ids = {lane["id"] for lane in lanes}
    if len(ids) != len(lanes):
        raise ValueError("matrix contains duplicate lanes")
    requested = set(args.lane) or (extra if recheck else ids)
    if recheck and not requested <= extra:
        parser.error("select only receivers scheduled for this recheck")
    if unknown := requested - ids:
        parser.error("unknown fixture: " + ", ".join(sorted(unknown)))
    expected_mode = None
    if args.profile in ("release", "native", "recheck-release-confirmation", "recheck-native-cpp"):
        expected_mode = "separate"
    elif args.profile in ("js-cpu", "recheck-node-bun-cpu"):
        expected_mode = "middle-10-seconds"
    elif args.profile:
        expected_mode = "same-connections"

    accepted = {}
    jvm_checks = {}
    thermal_rejections = set()
    for directory in args.result_dirs + args.additional:
        host = read_json(directory / "host.json")
        if not host["governors_restored"] or host["core_release_seal"] != "ce4a86d5":
            raise ValueError(f"mixed or unfinished campaign: {directory}")
        for receipt in sorted(directory.glob("*/receipt.json")):
            row = read_json(receipt)
            lane = row["lane"]
            if lane not in ids:
                raise ValueError(f"unknown fixture in receipt: {receipt}")
            if lane not in requested:
                continue
            if row["outcome"] == "thermal-rejected":
                thermal_rejections.add(lane)
            if row["outcome"] != "admitted":
                continue
            verify_observations(row, receipt)
            mode = row["warmup_mode"]
            if expected_mode and mode != expected_mode:
                raise ValueError(f"wrong warm-up profile: {receipt}")
            key = lane, int(receipt.parent.name.split("-")[0])
            if recheck and row["warmup_seconds"] != (30 if lane == "csharp-coakka" else 5):
                raise ValueError(f"wrong recheck warm-up duration: {receipt}")
            if row["warmup_seconds"] == 40:
                if mode != "same-connections" or key[1] != 1 or lane in jvm_checks:
                    raise ValueError(f"unexpected or duplicate 40-second check: {receipt}")
                jvm_checks[lane] = row
                continue
            if directory in args.additional:
                if lane not in extra or key[1] not in (1, 2):
                    raise ValueError("additional group must contain exactly rounds one and two")
                key = lane, key[1] + 3
            elif recheck and key[1] not in (1, 2, 3):
                raise ValueError(f"expected recheck rounds one through three: {receipt}")
            if key in accepted:
                raise ValueError(f"duplicate admitted round: {receipt}")
            accepted[key] = row

    results = []
    for lane in lanes:
        name = lane["id"]
        if name not in requested:
            continue
        indices = sorted(i for fixture, i in accepted if fixture == name)
        rows = [accepted[name, i] for i in indices]
        result = {**lane, "admitted": len(rows)}
        results.append(result)
        is_jvm = lane["receiver"] in ("Kotlin/JVM", "JVM")
        # A retry cannot erase a JVM thermal rejection, including during the check.
        if (
            is_jvm
            and name in thermal_rejections
            and (
                args.profile == "jvm"
                or name in jvm_checks
                or any(row["warmup_mode"] == "same-connections" for row in rows)
            )
        ):
            result["excluded"] = "thermal rejection during a measurement or warm-up check"
            continue
        expected = 5 if name in extra or name in ("native-c", "native-cpp") else 3
        if indices != list(range(1, expected + 1)):
            result["excluded"] = f"expected rounds 1 through {expected}"
            continue
        if recheck and len({row["request_log_sha256"] for row in rows}) != expected:
            raise ValueError(f"repeated request log in the recheck for {name}")
        profiles = {(row["warmup_mode"], row["warmup_seconds"]) for row in rows}
        if len(profiles) != 1 or any(identity(row) != identity(rows[0]) for row in rows[1:]):
            raise ValueError(f"mixed profile or loaded identity for {name}")
        if is_jvm and rows[0]["warmup_mode"] == "same-connections":
            if rows[0]["warmup_seconds"] != 30:
                raise ValueError(f"expected a 30-second JVM warm-up for {name}")
            check = jvm_checks.get(name)
            reason = jvm_exclusion(rows, check)
            if reason:
                result["excluded"] = reason
                continue
            result["warmup_check_requests_per_second"] = check["metrics"]["req_s"]
        elif name in jvm_checks or args.profile == "jvm":
            raise ValueError(f"wrong fixture or warm-up mode for JVM comparison: {name}")
        result.update(summary(rows))

    complete = all("requests_per_second" in lane for lane in results)
    report = {"complete": complete, "results": results}
    if recheck:
        report["profile"] = args.profile
        report["selection_metric"] = (
            "mean_requests_per_server_cpu_second"
            if expected_mode == "middle-10-seconds"
            else "mean_requests_per_second"
        )
    print(json.dumps(report, indent=2))
    return int(args.complete and not complete)


if __name__ == "__main__":
    raise SystemExit(main())

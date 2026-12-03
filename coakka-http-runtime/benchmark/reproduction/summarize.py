#!/usr/bin/env python3
"""Summarize admitted runs for the full matrix or a selected group."""

import argparse
import json
from pathlib import Path
import statistics

from release_controls import check_thermal_window, thermal_window


def read_json(path):
    return json.loads(path.read_text())


def verify_isolated_receipt(row, receipt):
    network = row.get("network", {})
    namespace = network.get("namespace")
    if (network.get("mode") != "isolated-linux-loopback"
            or not namespace or not network.get("host_namespace")
            or namespace == network["host_namespace"]
            or network.get("interfaces") != ["lo"]
            or network.get("nft_tables") != []
            or any(network.get("legacy_tables", {}).values())
            or network.get("conntrack_entries") not in (0, None)
            or row["timed"].get("network_namespace") != namespace):
        raise ValueError(f"missing or incompatible isolated loopback evidence: {receipt}")


def summary(rows):
    def field(group, name):
        return statistics.median(row[group][name] for row in rows)

    ranked = sorted(rows, key=lambda row: row["metrics"]["req_s"])
    rates = [row["metrics"]["req_s"] for row in ranked]
    median_run = ranked[len(ranked) // 2]
    return {
        "requests_per_second": statistics.median(rates),
        "request_rate_range": [min(rates), max(rates)],
        "p99_ms": median_run["metrics"]["p99_ms"],
        "server_cpu_percent": field("timed", "server_cpu_percent"),
        "client_cpu_percent": field("timed", "client_cpu_percent"),
        "server_cpu_seconds_per_million": field("timed", "server_cpu_s_per_million_responses"),
        "server_rss_mib": {
            "idle": statistics.median(row["server_rss_idle_kib"] for row in rows) / 1024,
            "steady": field("timed", "server_rss_median_kib") / 1024,
            "sampled_peak": max(row["timed"]["server_rss_sampled_peak_kib"] for row in rows) / 1024,
            "recovered": statistics.median(row["server_rss_recovered_kib"] for row in rows) / 1024,
        },
        "client_rss_mib": {
            "steady": field("timed", "client_rss_median_kib") / 1024,
            "sampled_peak": max(row["timed"]["client_rss_sampled_peak_kib"] for row in rows) / 1024,
        },
        "peak_temperature_c": max(
            row["thermal_window"]["measured_peak_mC"] if "thermal_window" in row
            else max(sample["temp_mC"] for sample in row["thermal"])
            for row in rows
        ) / 1000,
        "generator_peak_percent": max(row["timed"]["generator_cpu_peak_percent"] for row in rows),
        "http_200_responses": sum(row["metrics"]["requests"] for row in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_dirs", type=Path, nargs="+")
    parser.add_argument("--matrix", type=Path, default=Path(__file__).with_name("matrix.json"))
    parser.add_argument("--lane", action="append", default=[],
                        help="select a fixture to report (repeat for more fixtures)")
    parser.add_argument("--complete", action="store_true",
                        help="require three admitted runs for every reported fixture")
    args = parser.parse_args()
    lanes = read_json(args.matrix)["lanes"]
    ids = {lane["id"] for lane in lanes}
    if len(ids) != len(lanes):
        raise ValueError("matrix contains duplicate lanes")
    requested = set(args.lane) or ids
    if unknown := requested - ids:
        parser.error("unknown fixture: " + ", ".join(sorted(unknown)))
    accepted = {}
    for directory in args.result_dirs:
        host = read_json(directory / "host.json")
        if not host["governors_restored"] or host["core_release_seal"] != "af7116c6":
            raise ValueError(f"mixed or unfinished campaign: {directory}")
        for receipt in sorted(directory.glob("*/receipt.json")):
            row = read_json(receipt)
            if row["outcome"] != "admitted":
                continue
            lane = row["lane"]
            if lane not in ids:
                raise ValueError(f"unknown fixture in receipt: {receipt}")
            if lane not in requested:
                continue
            verify_isolated_receipt(row, receipt)
            key = lane, int(receipt.parent.name.split("-")[0])
            if key in accepted:
                raise ValueError(f"duplicate admitted round: {receipt}")
            has_window = "thermal_window" in row
            if has_window:
                bounds = row["timed"].get("resource_window_unix_us", row["metrics"]["request_window_unix_us"])
                window = thermal_window(row["thermal"], bounds)
                check_thermal_window(window)
                if window != row["thermal_window"]:
                    raise ValueError(f"recorded thermal window differs: {receipt}")
            if (row["timed"]["generator_cpu_peak_percent"] >= 90 or
                    any(sample["throttled"] != "throttled=0x0" or
                        (not has_window and sample["temp_mC"] >= 50_000)
                        for sample in row["thermal"] if sample["phase"] != "cooldown")):
                raise ValueError(f"admitted receipt violates the measurement gates: {receipt}")
            accepted[key] = row
    results = []
    for lane in lanes:
        if lane["id"] not in requested:
            continue
        rows = [row for (name, _), row in accepted.items() if name == lane["id"]]
        result = {**lane, "admitted": len(rows)}
        if len(rows) == 3:
            identities = [
                (row["warmup_mode"], row["warmup_seconds"],
                 {key: row["loaded_before"][key] for key in
                  ("sha256", "native", "loaded_files", "file_inputs")})
                for row in rows
            ]
            if any(identity != identities[0] for identity in identities[1:]):
                raise ValueError(f"mixed profile or loaded identity for {lane['id']}")
            result.update(summary(rows))
        results.append(result)
    complete = all(lane["admitted"] == 3 for lane in results)
    print(json.dumps({"complete": complete, "results": results}, indent=2))
    return int(args.complete and not complete)


if __name__ == "__main__":
    raise SystemExit(main())

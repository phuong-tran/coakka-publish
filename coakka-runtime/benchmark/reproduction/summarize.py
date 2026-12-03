#!/usr/bin/env python3
"""Summarize complete Runtime 3.3 replay cohorts."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import median


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    path = parser.parse_args().campaign
    cleanup = json.loads((path / "cleanup.json").read_text())
    governors = cleanup["governors"]
    if not governors or any(state["before"] != state["after"] for state in governors.values()):
        raise ValueError("governor restoration receipt differs")
    host = json.loads((path / "host.json").read_text())
    arms = defaultdict(list)
    for row in json.loads((path / "rows.json").read_text()):
        if row["status"] != "pass" or row["smoke"] or row["throttle"] != "throttled=0x0":
            raise ValueError("requires admitted timed runs")
        result = row["result"]
        seconds = result["seconds"]
        resources = {}
        timed = [sample for sample in row["samples"] if sample["stage"] == "measurement"]
        sides = ("server", "client")
        # An older observer could label the final temperature sample before
        # the drain transition and check whether to read RSS after it.
        if timed and all(side not in timed[-1] for side in sides):
            timed.pop()
        if not timed or any(side not in sample for sample in timed for side in sides):
            raise ValueError(
                f"missing paired RSS samples for {row['host']} C{row['concurrency']} turn {row['turn']}"
            )
        for side in sides:
            before, after = row["before"][side], row["after"][side]
            ticks = sum(after[key] - before[key] for key in ("user_ticks", "system_ticks"))
            rss = [sample[side]["rss_KiB"] / 1024 for sample in timed]
            resources[side] = (
                100 * ticks / host["clock_ticks"] / seconds,
                median(rss),
                max(*rss, before["rss_KiB"] / 1024, after["rss_KiB"] / 1024),
            )
        if "measurement_start_temperature_C" in row:
            start = row["measurement_start_temperature_C"]
            peak = max([start, *(sample["temperature_C"] for sample in row["samples"]
                                 if sample["stage"] == "measurement")])
            if (start >= 50.0 or peak > 50.0 or row["end_temperature_C"] > 50.0
                    or peak != row["measured_peak_temperature_C"]):
                raise ValueError("recorded thermal admission differs")
        else:
            peak = max(row["admission"]["temperature_C"], row["end_temperature_C"],
                       *(sample["temperature_C"] for sample in row["samples"]))
        arms[row["host"], row["concurrency"]].append((row["turn"], result, resources, peak))
    if not arms or any(len(arm) != 3 or {entry[0] for entry in arm} != {0, 1, 2} for arm in arms.values()):
        raise ValueError("a complete cohort requires three measured pairs")
    print("| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for (receiver, concurrency), arm in sorted(arms.items()):
        rate = median(result["roundtrips_per_second"] for _, result, _, _ in arm)
        p99 = median(result["latency_p99_us"] for _, result, _, _ in arm)
        def usage(side):
            values = [resources[side] for _, _, resources, _ in arm]
            return median(value[0] for value in values), median(value[1] for value in values), max(value[2] for value in values)
        server_cpu, server_steady, server_peak = usage("server")
        client_cpu, client_steady, client_peak = usage("client")
        peak = max(temperature for _, _, _, temperature in arm)
        print(f"| {receiver} | {concurrency} | {rate:,.1f} | {p99:.2f} | {server_cpu:.1f} | {client_cpu:.1f} | "
              f"{server_steady:.2f} / {server_peak:.2f} | {client_steady:.2f} / {client_peak:.2f} | {peak:.2f} |")


if __name__ == "__main__":
    main()

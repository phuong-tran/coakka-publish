#!/usr/bin/env python3
"""Run fixed-response HTTP/1.1 Native → App Host measurements on a Pi 5."""

from __future__ import annotations

import argparse
import fcntl
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import statistics
import subprocess
import tempfile
import time

from release_controls import (
    FAN,
    GOVERNORS,
    H2LOAD_SHA,
    ThermalLimit,
    cpu_busy,
    governors,
    probe,
    reduce_log,
    sha,
    thermal,
    thermal_window,
    check_thermal_window,
    THERMAL_LIMIT_MILLICELSIUS,
    timed_counts,
    write_json,
)

NATIVE_SHA = "a3dfd639bf144bbc663928c697af71a977f001e92392e0b47ec254ddf0c0133b"
CORE_SEAL = "af7116c6"
SDK_SHA = "0a80c7b43af2220d6cfaeae73e334df93baa70c299d57232b3a476df556b4a95"
SDK_METADATA = "share/coakka-http-runtime/coakka-http-runtime.artifact.json"
SOURCE_REVISION = "8a66dce5f1e59daca63185e07fabd2cedab65483"
BASELINE_SDK_SHA = "de9f021dc0d868a7508d2a472530824917d57a1f8bb5de83e748f6ad3ec943ea"
BASELINE_NATIVE_SHA = "b2390336057fab867e95d6e3abe50f994a4f85d7c0ee9e91d4fa24a63243b02b"
BASELINE_SOURCE = "e9276e5ff45ee49c58a2f45e3810647f2fd60a60"
SERVER_CPUS = {0, 1}
LOAD_CPUS = {2, 3}
DURATION = 10
SAMPLE = 0.25
RECOVERY_SECONDS = 5
TICKS = os.sysconf("SC_CLK_TCK")
PAGE_KIB = os.sysconf("SC_PAGE_SIZE") // 1024
H2LOAD = "/usr/bin/h2load"


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def verify_network():
    """Admit only the loopback-only namespace created by the launcher."""
    host = os.environ.get("COAKKA_BENCH_HOST_NETNS")
    current = os.readlink("/proc/self/ns/net")
    require(host and current != host, "launch the Pi benchmark with bash run-isolated.sh")
    links = json.loads(subprocess.check_output(["ip", "-j", "link", "show"]))
    require(len(links) == 1 and links[0]["ifname"] == "lo" and "UP" in links[0]["flags"],
            "benchmark namespace must have only an enabled loopback device")
    tables = json.loads(subprocess.check_output(["sudo", "-n", "/usr/sbin/nft", "-j", "list", "tables"]))
    nft_table_names = [item["table"]["name"] for item in tables["nftables"] if "table" in item]
    legacy_tables = {}
    for name in ("ip_tables_names", "ip6_tables_names"):
        path = Path("/proc/net") / name
        legacy_tables[name] = path.read_text().split() if path.exists() else []
    conntrack = Path("/proc/sys/net/netfilter/nf_conntrack_count")
    entries = int(conntrack.read_text()) if conntrack.exists() else None
    require(not nft_table_names and not any(legacy_tables.values()) and entries in (0, None),
            "benchmark namespace has netfilter tables or tracked connections")
    return {
        "mode": "isolated-linux-loopback",
        "namespace": current,
        "host_namespace": host,
        "interfaces": ["lo"],
        "nft_tables": nft_table_names,
        "legacy_tables": legacy_tables,
        "conntrack_entries": entries,
    }


def read_cpu():
    counters = {}
    for line in Path("/proc/stat").read_text().splitlines():
        row = line.split()
        if row and row[0] in ("cpu0", "cpu1", "cpu2", "cpu3"):
            counters[row[0]] = (sum(map(int, row[1:9])), int(row[4]) + int(row[5]))
    require(len(counters) == 4, "Pi CPU counters are incomplete")
    return counters


def cooldown(trace, ceiling_millicelsius):
    start = time.monotonic()
    deadline = start + 210
    clean = 0
    time.sleep(19)
    while time.monotonic() < deadline:
        before = read_cpu()
        time.sleep(1)
        busy = cpu_busy(before, read_cpu(), before)
        temperature = thermal("cooldown", trace)
        trace[-1]["busy_by_cpu"] = busy
        clean = clean + 1 if temperature <= ceiling_millicelsius and max(busy.values()) <= 5 else 0
        if clean >= 3 and time.monotonic() - start >= 30:
            return
        time.sleep(4)
    raise ThermalLimit("cooldown admission timed out")


def processes(owner):
    """Include children of any thread in the measured application's tree."""
    remaining = [owner]
    observed = set()
    while remaining:
        pid = remaining.pop()
        observed.add(pid)
        for task in Path(f"/proc/{pid}/task").iterdir():
            try:
                children = (task / "children").read_text().split()
            except FileNotFoundError:
                continue  # An application thread can exit between these reads.
            remaining.extend(child for item in children if (child := int(item)) not in observed)
    return observed


def process_metrics(members):
    user = system = rss = 0
    for pid in members:
        stat = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        user += int(stat[11])
        system += int(stat[12])
        rss += int(stat[21]) * PAGE_KIB
    return {"user_ticks": user, "system_ticks": system, "rss_kib": rss}


def verify_identity(pid, lane, log):
    require(os.readlink(f"/proc/{pid}/ns/net") == os.readlink("/proc/self/ns/net"),
            "service escaped the benchmark network namespace")
    executable = Path(f"/proc/{pid}/exe").resolve(strict=True)
    require(executable == Path(lane["argv"][0]).resolve(), "unexpected loaded executable")
    require(sha(executable) == lane["exe_sha256"], "loaded executable hash changed")
    for child in processes(pid):
        for thread in Path(f"/proc/{child}/task").iterdir():
            try:
                affinity = os.sched_getaffinity(int(thread.name))
            except ProcessLookupError:
                continue
            require(affinity <= SERVER_CPUS, f"server thread {thread.name} escaped CPU budget")
    loaded_native = {
        line.split(maxsplit=5)[-1]
        for line in Path(f"/proc/{pid}/maps").read_text().splitlines()
        if "/" in line and "coakka_http" in line
    }
    native = lane["native"]
    require(loaded_native == set(native), f"unexpected mapped images: {loaded_native}")
    require(all(sha(path) == digest for path, digest in native.items()), "mapped native hash mismatch")
    setup = log.read_text().splitlines()
    for line in lane["expected_startup"]:
        require(line in setup, f"missing effective configuration: {line}")
    required_files = lane.get("required_loaded_files", {})
    file_inputs = lane.get("file_inputs", {})
    require(all(sha(path) == digest for path, digest in file_inputs.items()),
            "a sealed launch input changed")
    observed_files = {}
    for line in setup:
        match = re.fullmatch(r"identity-(?:fixture|module)=(.+)\t([0-9a-f]{64})", line)
        if match:
            path, digest = match.groups()
            require(sha(path) == digest, f"loaded host file hash mismatch: {path}")
            observed_files[path] = digest
    require(all(observed_files.get(path) == digest for path, digest in required_files.items()),
            "one or more expected app-host files were not reported by the running service")
    return {
        "executable": str(executable),
        "sha256": lane["exe_sha256"],
        "native": native,
        "loaded_files": observed_files,
        "file_inputs": file_inputs,
        "startup": setup,
    }


def readiness(server, port, trace):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        thermal("startup", trace)
        require(server.poll() is None, "server exited before readiness")
        try:
            probe(port)
            # Check that the actual listener serves two requests on the same connection.
            with socket.create_connection(("127.0.0.1", port), timeout=1) as sock:
                request = b"GET /fixed HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n"
                for _ in range(2):
                    sock.sendall(request)
                    with http.client.HTTPResponse(sock) as response:
                        response.begin()
                        require(response.status == 200 and not response.will_close,
                                "HTTP/1.1 connection is not persistent")
                        require(response.read() == b"0123456789abcdef0123456789abcdef",
                                "wrong fixed response on persistent connection")
            return
        except (OSError, http.client.HTTPException):
            time.sleep(0.25)
    raise TimeoutError("server readiness timed out")


def stop_group(process, timeout):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            raise TimeoutError("process group required forced shutdown")
    return process.returncode


def load(command, seconds, server, trace, log, phase):
    """Keep resource collection out of the request loop and reap the native driver once."""
    members = processes(server.pid)
    before = process_metrics(members)
    cpu_before = read_cpu()
    samples, intervals = [], []
    started = last_cpu = time.monotonic()
    observer_cpu = time.process_time()
    initial = thermal(f"{phase}-start", trace, unix_us=time.time_ns() // 1000)
    if initial >= THERMAL_LIMIT_MILLICELSIUS:
        raise ThermalLimit(f"{phase} must start below 50°C, got {initial / 1000:.2f}°C")
    with log.open("w") as output:
        client = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT,
                                  start_new_session=True)
        try:
            client_network = os.readlink(f"/proc/{client.pid}/ns/net")
            require(client_network == os.readlink("/proc/self/ns/net"),
                    "generator escaped the benchmark network namespace")
            while True:
                pid, status, usage = os.wait4(client.pid, os.WNOHANG)
                now = time.monotonic()
                if pid:
                    client.returncode = os.waitstatus_to_exitcode(status)
                    require(client.returncode == 0, f"native generator exited {client.returncode}")
                    break
                observed_at = time.time_ns() // 1000
                thermal(phase, trace, unix_us=observed_at)
                require(processes(server.pid) == members, "server process membership changed")
                sample = {
                    "seconds": now - started,
                    "unix_us": observed_at,
                    "server": process_metrics(members),
                }
                try:
                    sample["client"] = process_metrics({client.pid})
                    samples.append(sample)
                except FileNotFoundError:
                    continue  # The next wait4 records the completed generator.
                if now - last_cpu >= 1:
                    cpu_after = read_cpu()
                    busy = cpu_busy(cpu_before, cpu_after, ["cpu2", "cpu3"])
                    intervals.append(busy)
                    cpu_before, last_cpu = cpu_after, now
                if now - started > seconds + 12:
                    raise TimeoutError(f"{phase} exceeded generator deadline")
                time.sleep(SAMPLE)
        finally:
            if client.returncode is None:
                stop_group(client, 5)
    elapsed = now - started
    thermal(f"{phase}-end", trace)
    require(processes(server.pid) == members, "server process membership changed")
    after = process_metrics(members)
    require(samples and intervals, "resource samples or generator headroom missing")
    user = (after["user_ticks"] - before["user_ticks"]) / TICKS
    system = (after["system_ticks"] - before["system_ticks"]) / TICKS
    return {
        "elapsed_seconds": elapsed,
        "network_namespace": client_network,
        "server_cpu_user_s": user,
        "server_cpu_system_s": system,
        "server_cpu_percent": 100 * (user + system) / elapsed,
        "client_cpu_user_s": usage.ru_utime,
        "client_cpu_system_s": usage.ru_stime,
        "client_cpu_percent": 100 * (usage.ru_utime + usage.ru_stime) / elapsed,
        "client_rss_lifetime_peak_kib": usage.ru_maxrss,
        **{
            f"{side}_rss_{statistic}_kib": reducer(sample[side]["rss_kib"] for sample in samples)
            for side in ("server", "client")
            for statistic, reducer in (("median", statistics.median), ("sampled_peak", max))
        },
        "sample_interval_target_seconds": SAMPLE,
        "generator_busy_intervals": intervals,
        "generator_cpu_peak_percent": max(max(sample.values()) for sample in intervals),
        "observer_cpu_s": time.process_time() - observer_cpu,
        "samples": samples,
        "exit_cpu_observation": {
            "unix_us": time.time_ns() // 1000,
            "server": after,
            "client": {"user_ticks": usage.ru_utime * TICKS, "system_ticks": usage.ru_stime * TICKS},
        },
    }


def measure_request_window(resources, bounds):
    """Interpolate CPU ticks around the timed request log after the driver exits."""
    samples = resources["samples"]
    timestamps = [item["unix_us"] for item in samples]
    observations = [*samples, resources["exit_cpu_observation"]]
    start, end = bounds
    elapsed = (end - start) / 1_000_000
    require(elapsed > 0 and all(a["unix_us"] < b["unix_us"] for a, b in zip(observations, observations[1:])),
            "wall-clock jumps invalidated the resource window")

    def cpu_seconds(instant, side, field):
        for left, right in zip(observations, observations[1:]):
            a, b = left["unix_us"], right["unix_us"]
            if a <= instant <= b:
                lo = left[side][field]
                hi = right[side][field]
                return (lo + (instant - a) * (hi - lo) / (b - a)) / TICKS
        raise ValueError("request window falls outside the sampled CPU observations")

    steady = [row for row, stamp in zip(samples, timestamps) if start <= stamp <= end]
    require(len(steady) >= 2, "missing timed resource observations")
    resources["process_window_seconds"] = resources["elapsed_seconds"]
    resources["elapsed_seconds"] = elapsed
    resources["resource_window"] = "timed request log bounds; CPU interpolated at 250 ms cadence"
    resources["resource_window_unix_us"] = bounds
    for side in ("server", "client"):
        for field in ("user", "system"):
            name = f"{field}_ticks"
            seconds = cpu_seconds(end, side, name) - cpu_seconds(start, side, name)
            resources[f"{side}_cpu_{field}_s"] = seconds
        seconds = resources[f"{side}_cpu_user_s"] + resources[f"{side}_cpu_system_s"]
        resources[f"{side}_cpu_percent"] = 100 * seconds / elapsed
        memory = [row[side]["rss_kib"] for row in steady]
        resources[f"{side}_rss_median_kib"] = statistics.median(memory)
        resources[f"{side}_rss_sampled_peak_kib"] = max(memory)


def native_lanes(build, sdk, *, source_revision=SOURCE_REVISION, native_sha=NATIVE_SHA):
    artifact = json.loads((sdk / SDK_METADATA).read_text())
    core = sdk / "lib" / artifact["file"]
    require(
        artifact["source_revision"] == source_revision
        and artifact["target"] == "linux-aarch64"
        and artifact["sha256"] == native_sha == sha(core),
        "installed SDK is not the released Linux ARM64 image",
    )
    configuration = [
        "host-batch-config request=64 terminal=32",
        "host-execution configured=2 active=2",
    ]
    lanes = {}
    for language in ("c", "cpp"):
        executable = build / f"http-fixed-{language}"
        lanes[f"native-{language}"] = {
            "argv": [str(executable), "{port}", "full", "32", "64", "2"],
            "exe_sha256": sha(executable),
            "native": {str(core): native_sha},
            "env": {"LD_LIBRARY_PATH": str(sdk / "lib")},
            "expected_startup": configuration,
            "warmup_seconds": 5,
            "native_terminal_accounting": True,
        }
    return lanes


def run_attempt(lane, name, destination, warm_before_millicelsius, check_only, original, profile):
    receipt = {
        "lane": name,
        "outcome": "rejected",
        "thermal": [],
        "runner_sha256": sha(__file__),
        "warmup_mode": profile,
        "warmup_seconds": lane["warmup_seconds"],
        "cooldown_start_ceiling_mC": warm_before_millicelsius,
    }
    trace = receipt["thermal"]
    server = None
    changed_governor = False
    try:
        receipt["network"] = verify_network()
        if not check_only:
            cooldown(trace, warm_before_millicelsius)
            changed_governor = True
            governors(["performance"] * len(original))
            require(all(path.read_text().strip() == "performance" for path in GOVERNORS),
                    "CPU governor did not enter performance mode")
        if "port" in lane:
            port = lane["port"]
        else:
            with socket.socket() as reservation:
                reservation.bind(("127.0.0.1", 0))
                port = reservation.getsockname()[1]
        argv = ["taskset", "-c", "0-1", *(part.replace("{port}", str(port)) for part in lane["argv"])]
        receipt["server_argv"] = argv
        log = destination / "server.log"
        environment = {key: os.environ[key] for key in ("HOME", "LANG", "PATH") if key in os.environ}
        environment.update(lane.get("env", {}))
        with log.open("w") as output:
            server = subprocess.Popen(argv, env=environment, stdout=output, stderr=subprocess.STDOUT,
                                      start_new_session=True)
        readiness(server, port, trace)
        if marker := lane.get("ready_marker"):
            deadline = time.monotonic() + 10
            while marker not in log.read_text():
                require(server.poll() is None and time.monotonic() < deadline,
                        f"service did not report {marker}")
                time.sleep(SAMPLE)
        receipt["loaded_before"] = verify_identity(server.pid, lane, log)
        receipt["server_rss_idle_kib"] = process_metrics(processes(server.pid))["rss_kib"]
        if not check_only:
            url = f"http://127.0.0.1:{port}/fixed"
            command = ["taskset", "-c", "2-3", H2LOAD, "--h1", "-c", "64", "-t", "2", "-m", "1"]
            warmup = lane["warmup_seconds"]
            if profile == "separate":
                warmup_argv = [*command, "-D", f"{warmup}s", url]
                receipt["warmup_argv"] = warmup_argv
                load(warmup_argv, warmup, server, trace, destination / "warmup.log", "warmup")
                timed_counts(destination / "warmup.log", warmup)
                receipt["loaded_after_warmup"] = verify_identity(server.pid, lane, log)
            require(shutil.disk_usage("/dev/shm").free > 128 * 1024 * 1024, "request log tmpfs capacity unavailable")
            with tempfile.TemporaryDirectory(prefix="coakka-http-bench-", dir="/dev/shm") as scratch:
                latency_log = Path(scratch) / "requests.tsv"
                seconds = DURATION
                timing = ["-D", f"{seconds}s"]
                if profile == "same-connections":
                    seconds += warmup
                    timing = [f"--duration={DURATION}s", f"--warm-up-time={warmup}s"]
                elif profile == "middle-10-seconds":
                    seconds = 17
                    timing = ["-D", "17s"]
                timed_argv = [*command, *timing, f"--log-file={latency_log}", url]
                receipt["timed_argv"] = timed_argv
                receipt["timed"] = load(timed_argv, seconds, server, trace, destination / "timed.log", "timed")
                recovered_at = time.monotonic() + RECOVERY_SECONDS
                expected = timed_counts(destination / "timed.log", seconds)
                window = None
                if profile == "middle-10-seconds":
                    # The prior CPU campaign anchored its window to the first
                    # row of the 17-second request log.
                    with latency_log.open() as source:
                        first_row_start = int(source.readline().split()[0])
                    window = (first_row_start + 5_000_000, first_row_start + 15_000_000)
                receipt["metrics"] = reduce_log(latency_log, expected, window)
                receipt["http_200_total"] = expected
                bounds = window or receipt["metrics"]["request_window_unix_us"]
                receipt["thermal_window"] = thermal_window(trace, bounds)
                check_thermal_window(receipt["thermal_window"])
                if profile != "separate":
                    measure_request_window(receipt["timed"], bounds)
                receipt["request_log_sha256"] = sha(latency_log)
                measured = receipt["metrics"]["requests"]
                require((0 < measured < expected) if window else measured == expected,
                        "timed response accounting mismatch")
                server_cpu = receipt["timed"]["server_cpu_user_s"] + receipt["timed"]["server_cpu_system_s"]
                receipt["timed"]["server_cpu_s_per_million_responses"] = server_cpu * 1_000_000 / measured
                time.sleep(max(0, recovered_at - time.monotonic()))
                receipt["server_rss_recovered_kib"] = process_metrics(processes(server.pid))["rss_kib"]
                receipt["loaded_after"] = verify_identity(server.pid, lane, log)
                probe(port)
                require(verify_network() == receipt["network"], "network setup changed during the attempt")
            receipt["outcome"] = "admitted" if receipt["timed"]["generator_cpu_peak_percent"] < 90 else "client-limited"
        else:
            receipt["outcome"] = "smoke-pass"
    except (Exception, KeyboardInterrupt) as error:
        receipt["reason"] = repr(error)
        if isinstance(error, ThermalLimit):
            receipt["outcome"] = "thermal-rejected"
        if isinstance(error, KeyboardInterrupt):
            raise
    finally:
        try:
            if server is not None:
                receipt["server_exit"] = stop_group(server, 15)
                require(receipt["server_exit"] in lane.get("exit_codes", [0]), "server did not shut down cleanly")
                if marker := lane.get("shutdown_marker"):
                    require(marker in log.read_text(), "connector did not report completed shutdown")
                if lane.get("native_terminal_accounting"):
                    counts = re.search(r"host-event-accounting requests=(\d+) terminals=(\d+) other=(\d+)", log.read_text())
                    require(counts, "native terminal accounting is missing")
                    requests, terminals, other = map(int, counts.groups())
                    receipt["native_totals"] = {"requests": requests, "terminals": terminals, "other": other}
                    require(terminals >= requests >= receipt.get("metrics", {}).get("requests", 0)
                            and other == 0, "native terminal accounting did not reconcile")
        except Exception as error:
            receipt["outcome"] = "rejected"
            receipt.setdefault("reason", repr(error))
            receipt["shutdown_error"] = repr(error)
        try:
            if changed_governor:
                governors(original)
                require(original == [path.read_text().strip() for path in GOVERNORS],
                        "CPU governor restoration failed")
        finally:
            write_json(destination / "receipt.json", receipt)
    return receipt


def main():
    require(__debug__, "benchmark admission requires Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=Path("build"))
    parser.add_argument("--sdk", type=Path, default=Path("sdk"))
    parser.add_argument("--baseline-sdk", type=Path,
                        help="compare the released SDK 2.2.0 with 2.3.0 using the same C fixture")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--supplemental-lanes", type=Path)
    parser.add_argument("--lane", action="append")
    parser.add_argument("--rounds", type=int, default=3, choices=(1, 2, 3))
    parser.add_argument("--warmup-seconds", type=int, choices=(30, 40))
    profile_group = parser.add_mutually_exclusive_group()
    profile_group.add_argument("--same-connections", action="store_const", dest="profile",
                               const="same-connections", help="reuse warm connections for framework measurements")
    profile_group.add_argument("--middle-10-seconds", action="store_const", dest="profile",
                               const="middle-10-seconds", help="keep seconds 5 through 15 of a continuous 17-second load")
    parser.set_defaults(profile="separate")
    parser.add_argument("--start-at-most-millicelsius", type=int, default=43_000,
                        help="lower the pre-launch cooling ceiling without changing measured work")
    parser.add_argument("--resume", action="store_true", help="retain accepted rounds and retry missing rounds")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    require("Raspberry Pi 5" in Path("/proc/device-tree/model").read_text()
            and os.uname().machine == "aarch64", "measurements require a physical Pi 5")
    require(sha(H2LOAD) == H2LOAD_SHA, "unexpected native generator image")
    require(int(FAN.read_text()) == 4, "Pi fan differs from the agreed state")
    selected = native_lanes(args.build.resolve(strict=True), args.sdk.resolve(strict=True))
    if args.baseline_sdk:
        baseline = native_lanes(args.build.resolve(strict=True), args.baseline_sdk.resolve(strict=True),
                                source_revision=BASELINE_SOURCE, native_sha=BASELINE_NATIVE_SHA)
        selected["native-c-sdk-2.2.0"] = baseline["native-c"]
        for name in ("native-c-sdk-2.2.0", "native-c"):
            selected[name]["port"] = 18431
    if args.supplemental_lanes:
        additional = json.loads(args.supplemental_lanes.read_text())
        require(not (set(selected) & set(additional)), "supplemental lane redefines a native control")
        selected.update(additional)
    names = args.lane or (["native-c-sdk-2.2.0", "native-c"] if args.baseline_sdk else list(selected))
    require(len(names) == len(set(names)) and all(name in selected for name in names), "unknown or duplicated lane")
    if args.warmup_seconds:
        require(all(selected[name]["warmup_seconds"] >= 30 for name in names),
                "extended warm-up is a managed-runtime check")
        for name in names:
            selected[name]["warmup_seconds"] = args.warmup_seconds
    require(0 < args.start_at_most_millicelsius <= 43_000, "invalid cooldown start ceiling")
    ceilings = tuple(dict.fromkeys(
        min(ceiling, args.start_at_most_millicelsius) for ceiling in (43_000, 41_000, 39_000)
    ))
    require(args.profile != "middle-10-seconds"
            or all(selected[name]["warmup_seconds"] == 5 for name in names),
            "the 17-second CPU fixture requires five seconds of warm-up")
    require(not args.resume or args.out.is_dir(), "resume requires existing receipts")
    network = verify_network()
    args.out.mkdir(exist_ok=args.resume)
    os.sched_setaffinity(0, LOAD_CPUS)
    with (Path.home() / ".coakka-pi-performance.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = [item.read_text().strip() for item in GOVERNORS]
        require(original, "no CPU governor is available")
        host = {
            "kernel": os.uname().release,
            "board": Path("/proc/device-tree/model").read_text().rstrip("\0"),
            "os": Path("/etc/os-release").read_text(),
            "core_release_seal": CORE_SEAL,
            "core_source_revision": SOURCE_REVISION,
            "native_archive_sha256": SDK_SHA,
            "native_generator_sha256": H2LOAD_SHA,
            "runner_sha256": sha(__file__),
            "cooldown_start_ceilings_mC": ceilings,
            "thermal_limit_mC": THERMAL_LIMIT_MILLICELSIUS,
            "server_cpus": sorted(SERVER_CPUS),
            "generator_cpus": sorted(LOAD_CPUS),
            "governors_before": original,
            "network": network,
            "cpu_frequency_khz": {
                str(path.parent.name): path.read_text().strip()
                for path in Path("/sys/devices/system/cpu/cpufreq").glob("policy*/scaling_max_freq")
            },
        }
        if args.baseline_sdk:
            host["baseline_source_revision"] = BASELINE_SOURCE
            host["baseline_archive_sha256"] = BASELINE_SDK_SHA

        def interrupted(signum, _frame):
            raise KeyboardInterrupt(f"signal {signum}")

        signal.signal(signal.SIGTERM, interrupted)
        signal.signal(signal.SIGINT, interrupted)
        failures = 0
        try:
            for round_number in range(1, 2 if args.check else args.rounds + 1):
                for name in (names if round_number % 2 else reversed(names)):
                    old_runs = list(args.out.glob(f"{round_number:02d}-{name}-*"))
                    previous_receipts = [
                        json.loads(path.read_text())
                        for candidate in old_runs
                        if (path := candidate / "receipt.json").is_file()
                    ]
                    admitted = [row for row in previous_receipts if row["outcome"] == "admitted"]
                    if args.resume and admitted:
                        require(len(admitted) == 1 and
                                admitted[0].get("network", {}).get("mode") == network["mode"] and
                                admitted[0].get("warmup_mode", "separate") == args.profile and
                                admitted[0]["warmup_seconds"] == selected[name]["warmup_seconds"] and
                                admitted[0]["loaded_before"]["sha256"] == selected[name]["exe_sha256"] and
                                admitted[0]["loaded_before"]["native"] == selected[name]["native"],
                                "resume found a duplicate or mismatched admitted run")
                        continue
                    next_attempt = max((int(p.name.rsplit("-", 1)[1]) for p in old_runs), default=0) + 1
                    for offset, ceiling in enumerate(ceilings):
                        attempt = next_attempt + offset
                        run = args.out / f"{round_number:02d}-{name}-{attempt}"
                        run.mkdir()
                        receipt = run_attempt(selected[name], name, run, ceiling, args.check, original,
                                              args.profile)
                        print(run.name, receipt["outcome"], receipt.get("metrics", {}).get("req_s"),
                              receipt.get("reason", ""), flush=True)
                        if receipt["outcome"] != "thermal-rejected" or args.check:
                            break
                    failures += receipt["outcome"] not in ("admitted", "smoke-pass")
                    if receipt["outcome"] == "rejected":
                        return 1
        finally:
            if not args.check:
                governors(original)
            host["governors_restored"] = original == [item.read_text().strip() for item in GOVERNORS]
            write_json(args.out / "host.json", host)
            require(host["governors_restored"], "CPU governor restoration failed")
    return min(failures, 1)


if __name__ == "__main__":
    raise SystemExit(main())

"""Pi controls carried forward from the public HTTP release confirmation."""

import collections
import hashlib
import http.client
import json
import math
from pathlib import Path
import re
import subprocess
import time

BODY = b"0123456789abcdef0123456789abcdef"
TEMP = Path("/sys/class/thermal/thermal_zone0/temp")
FAN = Path("/sys/class/thermal/cooling_device0/cur_state")
GOVERNORS = sorted(Path("/sys/devices/system/cpu/cpufreq").glob("policy*/scaling_governor"))
H2LOAD_SHA = "5090ade148c09fd5b692cefabbfb1b6e219066c5e14b190205ab15f22c507720"
THERMAL_LIMIT_MILLICELSIUS = 50_000


class ThermalLimit(RuntimeError):
    pass


def sha(path):
    with open(path, "rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def cpu_busy(before, after, names):
    return {
        name: 100 * (1 - (after[name][1] - before[name][1]) / (after[name][0] - before[name][0]))
        for name in names
        if after[name][0] > before[name][0]
    }


def thermal(phase, samples, *, unix_us=None):
    reading = int(TEMP.read_text())
    throttle = subprocess.check_output(["vcgencmd", "get_throttled"], text=True).strip()
    fan = int(FAN.read_text())
    sample = {"phase": phase, "monotonic": time.monotonic(),
              "temp_mC": reading, "throttled": throttle, "fan_state": fan}
    if unix_us is not None:
        sample["unix_us"] = unix_us
    samples.append(sample)
    if throttle != "throttled=0x0":
        raise RuntimeError(f"Pi throttle state {throttle}")
    if fan != 4:
        raise RuntimeError(f"unexpected fan state {fan}")
    return reading


def thermal_window(samples, bounds):
    # Continuous h2load profiles include warm-up in the same process.
    # Use the request-log window to select the actual measured samples.
    start, end = bounds
    timed = [sample for sample in samples if sample["phase"] == "timed"]
    anchors = [sample for sample in samples if sample["phase"] == "timed-start"]
    before = [sample for sample in anchors + timed if sample["unix_us"] < start]
    measured = [sample["temp_mC"] for sample in timed if start <= sample["unix_us"] <= end]
    if not before or not measured:
        raise ValueError("thermal samples do not cover the timed window")
    start_temp = max(before, key=lambda sample: sample["unix_us"])["temp_mC"]
    post = [sample["temp_mC"] for sample in samples if sample["phase"] == "timed-end"]
    if len(post) != 1:
        raise ValueError("missing or duplicate post-run temperature sample")
    return {"start_temp_mC": start_temp, "measured_peak_mC": max(measured), "post_run_mC": post[0]}


def check_thermal_window(window):
    for key, label in (("start_temp_mC", "timed start"),
                       ("measured_peak_mC", "measured"),
                       ("post_run_mC", "post-run")):
        reading = window[key]
        if key == "start_temp_mC":
            if reading >= THERMAL_LIMIT_MILLICELSIUS:
                raise ThermalLimit(f"{label} must be below 50°C, got {reading / 1000:.3f}°C")
        elif reading > THERMAL_LIMIT_MILLICELSIUS:
            raise ThermalLimit(f"{label} temperature exceeded 50°C, got {reading / 1000:.3f}°C")


def probe(port):
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=0.3)
    try:
        client.request("GET", "/fixed")
        with client.getresponse() as response:
            assert response.status == 200 and response.version == 11
            assert response.getheader("Content-Type") == "application/octet-stream"
            assert response.read() == BODY
    finally:
        client.close()


def timed_counts(log, seconds):
    text = log.read_text()
    duration = re.search(r"^finished in (\d+(?:\.\d+)?)s,", text, re.MULTILINE)
    request = re.search(r"requests:\s+\d+ total,\s+(\d+) started,\s+(\d+) done,\s+(\d+) succeeded,\s+0 failed,\s+0 errored,\s+0 timeout", text)
    status = re.search(r"status codes:\s+(\d+) 2xx,\s+0 3xx,\s+0 4xx,\s+0 5xx", text)
    assert duration and request and status, text[-1000:]
    assert seconds <= float(duration[1]) <= seconds + 0.50, duration[0]
    started, done, succeeded = map(int, request.groups())
    assert 0 <= started - done <= 64, request[0]
    assert done == succeeded == int(status[1]) > 0, request[0]
    return done


def reduce_log(path, expected, window=None):
    histogram, count = collections.Counter(), 0
    first_start, last_completion = None, None
    with path.open() as source:
        for row in source:
            started, status, usec = map(int, row.split())
            assert status == 200, row
            count += 1
            if window is None or window[0] <= started + usec < window[1]:
                histogram[usec] += 1
                completed = started + usec
                first_start = started if first_start is None else min(first_start, started)
                last_completion = completed if last_completion is None else max(last_completion, completed)
    assert count == expected, (count, expected)
    total = histogram.total()
    assert total > 0
    ordered = sorted(histogram.items())
    percentiles = {}
    for label, fraction in (("p50", 0.50), ("p95", 0.95), ("p99", 0.99)):
        seen = 0
        for latency, frequency in ordered:
            seen += frequency
            if seen >= math.ceil(total * fraction):
                percentiles[f"{label}_ms"] = latency / 1000
                break
    return {
        "requests": total,
        "req_s": total / 10,
        "latency_us_counts": ordered,
        "request_window_unix_us": [first_start, last_completion],
        **percentiles,
    }


def governors(values):
    for path, value in zip(GOVERNORS, values, strict=True):
        subprocess.run(["sudo", "-n", "tee", str(path)], input=value, text=True,
                       stdout=subprocess.DEVNULL, check=True)

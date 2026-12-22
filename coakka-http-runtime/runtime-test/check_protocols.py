"""Run version-forced loopback requests against the installed SDK fixture."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import tempfile

FLAGS = {"1.1": "--http1.1", "2": "--http2", "3": "--http3-only"}


def probe(curl, directory, url, version, body="protocol-ok"):
    result = subprocess.run(
        [curl, "-q", "--silent", "--show-error", "--noproxy", "*",
         "--cacert", "root.pem", FLAGS[version], "--max-time", "8",
         "--write-out", "\n%{http_code} %{http_version}", url],
        cwd=directory, capture_output=True, text=True, timeout=10,
    )
    if result.returncode != 0:
        raise RuntimeError(f"HTTP/{version} curl exited {result.returncode}: {result.stderr}")
    expected = f"{body}\n200 {version}"
    if result.stdout != expected:
        raise RuntimeError(f"Expected {expected!r}, received {result.stdout!r}")
    return f"HTTP/{version}"


def check_endpoint(fixture, curl, profile, mode=None):
    capacity = mode is not None
    response_limit = {
        "capacity": 1024,
        "capacity-equal": 16384,
        "capacity-small-request": 16385,
    }.get(mode)
    versions = list(FLAGS) if profile == "mixed" else [profile]
    with tempfile.TemporaryDirectory(prefix="http-protocols-", dir=Path.cwd()) as work:
        command = [fixture, profile]
        if capacity:
            command.append(mode)
        with subprocess.Popen(
            command, cwd=work, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, text=True,
        ) as server, ThreadPoolExecutor(max_workers=3) as pool:
            try:
                line = pool.submit(server.stdout.readline, 160).result(timeout=10)
                ready = json.loads(line)
                port = ready.get("port")
                if type(port) is not int or not 0 < port <= 65535:
                    raise RuntimeError(f"Fixture did not publish a valid port: {ready!r}")
                url = f"https://127.0.0.1:{port}/protocol"
                if capacity:
                    # Read each response to completion before opening the next
                    # exchange, so terminal accounting has one unambiguous owner.
                    observed = [probe(curl, work, url, version, "a" * response_limit)
                                for version in versions]
                    for version in versions:
                        probe(curl, work, url, version)
                else:
                    requests = [pool.submit(probe, curl, work, url, version)
                                for version in versions]
                    observed = [request.result() for request in requests]
                stdout, _ = server.communicate(input="\n", timeout=10)
                receipt = json.loads(stdout)
                if (server.returncode != 0 or not receipt["ok"] or
                        not receipt["cleanup"] or receipt["abi"] != 10):
                    raise RuntimeError(f"Listener teardown failed: {stdout!r}")
                report = {"endpoint": url, "profile": profile,
                          "observed_protocols": observed, "abi": receipt["abi"]}
                if profile == "mixed":
                    report["admitting_protocols"] = ready["admitting_protocols"]
                if capacity:
                    report["response_limit_bytes"] = response_limit
                    if mode != "capacity":
                        report["request_limit_bytes"] = 16384
                    report["passed_followup_requests"] = len(versions)
                return report
            finally:
                if server.poll() is None:
                    server.kill()
                    server.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("curl", type=Path)
    parser.add_argument("profile", choices=[*FLAGS, "mixed"])
    parser.add_argument("--capacity", action="store_true")
    args = parser.parse_args()
    fixture = args.fixture.resolve(strict=True)
    curl = args.curl.resolve(strict=True)
    report = check_endpoint(fixture, curl, args.profile, "capacity" if args.capacity else None)
    if args.capacity:
        report["equal_limits"] = check_endpoint(fixture, curl, args.profile, "capacity-equal")
        report["smaller_request"] = check_endpoint(
            fixture, curl, args.profile, "capacity-small-request"
        )
    print(json.dumps(report))


if __name__ == "__main__":
    main()

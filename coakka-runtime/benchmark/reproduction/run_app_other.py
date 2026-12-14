#!/usr/bin/env python3
"""Run installed app-hosts against the sealed C driver on the Pi."""

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import selectors
import signal
import socket
import subprocess
import threading
import time

from native_bench_process import BenchChild
import run as pi


class AppChild(BenchChild):
    """An app-host can spawn a renderer. The controller owns its session."""

    def __init__(self, command, env):
        self.selector = selectors.DefaultSelector()
        try:
            self.process = subprocess.Popen(
                command, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, bufsize=0, start_new_session=True,
            )
        except BaseException:
            self.selector.close()
            raise
        self.output = bytearray()
        self.errors = bytearray()
        self.selector.register(self.process.stdout, selectors.EVENT_READ, "output")
        self.selector.register(self.process.stderr, selectors.EVENT_READ, "errors")
        self.finished = False

    def finish(self):
        super().finish()
        self.finished = True

    def close(self):
        if not self.finished:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        super().close()


def field(record, path):
    for key in path.split("."):
        record = record[key]
    return record


def descendants(root):
    pending = [root]
    found = set()
    while pending:
        pid = pending.pop()
        found.add(pid)
        for task in Path(f"/proc/{pid}/task").iterdir():
            try:
                values = (task / "children").read_text().split()
            except FileNotFoundError:
                continue
            pending.extend(child for part in values if (child := int(part)) not in found)
    return sorted(found)


def process_snapshot(pids):
    counters = {}
    for pid in pids:
        for key, value in pi.snapshot(pid).items():
            if isinstance(value, int):
                counters[key] = counters.get(key, 0) + value
    return counters


def admit_app(server, lane, ready, namespace):
    children = descendants(server.process.pid)
    listener = field(ready, lane["ready_pid_field"]) if "ready_pid_field" in lane else server.process.pid
    assert type(listener) is int and listener in children, ("listener is outside owned tree", listener, children)
    assert os.getpgid(listener) == server.process.pid, ("unowned listener process group", listener)
    namespaces = {pid: os.readlink(f"/proc/{pid}/ns/net") for pid in children}
    assert namespaces[listener] == namespace, ("unexpected listener network namespace", namespace, namespaces)
    if lane.get("process_scope") != "owned-group":
        assert all(value == namespace for value in namespaces.values()), (
            "unexpected app-host network namespaces", namespace, namespaces)
    # Sandboxed desktop helpers may enter their own network namespaces.
    # The actual Core listener must still share the generator's loopback.
    affinity = {pid: pi.thread_masks(pid) for pid in children}
    wrong_masks = {pid: {tid: mask for tid, mask in tasks.items() if mask not in {"0", "1", "0-1"}}
                   for pid, tasks in affinity.items() if any(mask not in {"0", "1", "0-1"} for mask in tasks.values())}
    assert not wrong_masks, ("app-host threads exceed the 2-CPU budget", wrong_masks)

    admitted = []
    for image in lane["images"]:
        file = Path(field(ready, image["path_field"])).resolve(strict=True)
        assert pi.digest(file) == image["sha256"], (image["path_field"], file)
        if image.get("hash_field"):
            assert field(ready, image["hash_field"]) == image["sha256"]
        admitted.append({"path": str(file), "sha256": image["sha256"]})
    core = {entry["path"] for entry in admitted if entry["sha256"] == pi.CORE_SHA}
    assert core, "app-host did not identify the expected Core before measurement"
    mapped = set()
    for line in Path(f"/proc/{listener}/maps").read_text().splitlines():
        parts = line.split(maxsplit=5)
        if len(parts) == 6 and parts[5] in core and "x" in parts[1]:
            path = Path(parts[5])
            info = path.stat()
            device = tuple(int(value, 16) for value in parts[3].split(":"))
            assert int(parts[4]) == info.st_ino and device == (os.major(info.st_dev), os.minor(info.st_dev))
            mapped.add(str(path))
    assert core == mapped, (core, mapped)
    return {"members": children, "listener": listener, "images": admitted, "threads": affinity,
            "network_namespaces": namespaces}


def expand(value, bindings):
    if isinstance(value, str):
        return value.format_map(bindings)
    if isinstance(value, dict):
        return {key: entry if key in {"request", "reply"} else expand(entry, bindings)
                for key, entry in value.items()}
    if isinstance(value, list):
        return [expand(item, bindings) for item in value]
    return value


def run_one(root, lane_name, template, plan, output, concurrence, turn, seals, smoke,
            start_at_most_millicelsius, cooldown_governors):
    directory = output / f"{lane_name}-c{concurrence}-{turn}"
    directory.mkdir()
    prepared = root / f"{lane_name}-prepared.json"
    bindings = json.loads(prepared.read_text()) if prepared.is_file() else {}
    if bindings:
        assert bindings["lane"] == lane_name
    # The preparation receipt's lane field is a label. Template paths are
    # owned by the controller and always resolve beneath its plan/run roots.
    bindings.update(root=str(root), lane=str(root / lane_name), run=str(directory))
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        bindings["port"] = reservation.getsockname()[1]
    lane = expand(template, bindings)
    record = {
        "host": lane_name, "concurrency": concurrence, "turn": turn, "smoke": smoke,
        "artifact": lane["archive"], "artifact_sha256": lane["archive_sha256"],
        "samples": [],
    }
    stopped = threading.Event()
    violations = []
    stage = "startup"
    observer = server = client = None
    pids = None

    try:
        for policy, governor in cooldown_governors.items():
            pi.set_governor(policy, governor)
        record["admission"] = pi.cool(smoke, start_at_most_millicelsius=start_at_most_millicelsius)
        for policy in cooldown_governors:
            pi.set_governor(policy, "performance")
        pi.throttle()
        network = pi.verify_network()
        record["network"] = network
        namespace = network["namespace"]
        assert pi.digest(pi.BINARY) == seals["native"]
        environment = pi.environment()
        for key in list(environment):
            if key.startswith(("DOTNET_", "COMPLUS_")) or key in (
                "JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "PYTHONPATH", "LD_AUDIT",
            ):
                environment.pop(key)
        environment.update(lane["env"])
        with ExitStack() as owners:
            server = AppChild(["taskset", "-c", "0-1", *lane["argv"]], environment)
            owners.callback(server.close)

            def observe():
                try:
                    while not stopped.wait(0.1):
                        # A read that overlaps drain belongs to post-run observation.
                        sample_stage = stage
                        reading = pi.temperature()
                        if sample_stage == "measurement" and stage == "drained":
                            sample_stage = "drained"
                        sample = {"stage": sample_stage, "temperature_C": reading}
                        if sample_stage == "measurement":
                            sample["server"] = process_snapshot(pids)
                            sample["client"] = pi.snapshot(client.process.pid)
                        if len(record["samples"]) >= 1800:
                            raise RuntimeError("resource observation exceeded campaign bound")
                        record["samples"].append(sample)
                except BaseException as error:
                    violations.append(repr(error))
                    if client is not None and client.process.poll() is None:
                        client.process.kill()
                    elif server.process.poll() is None:
                        server.process.kill()

            observer = threading.Thread(target=observe, daemon=True)
            observer.start()
            ready = server.phase("ready", timeout=65)
            record["running_server"] = ready
            port = field(ready, lane.get("ready_port_field", "port"))
            assert type(port) is int and 0 < port <= 65535
            assert lane.get("port_selected_by_service") or port == bindings["port"]
            application = admit_app(server, lane, ready, namespace)
            pids = application["members"]
            record["identity_server_before"] = application
            duration = 250 if smoke else 10_000
            warmup = 100 if smoke else 5_000
            request = lane.get("request", chr(int(plan["request_fill_hex"], 16)) * 32)
            reply = lane.get("reply", chr(int(plan["reply_fill_hex"], 16)) * 32)
            message_type = lane.get("message_type", "-")
            record.update(duration_ms=duration, warmup_ms=warmup,
                          payload_encoding="json" if message_type != "-" else "opaque_bytes",
                          shape=[len(request.encode()), len(reply.encode())])
            assert record["shape"] == [32, 32]
            argv = ["taskset", "-c", "2-3", str(pi.BINARY), "--client", str(port),
                    lane.get("route", lane.get("target", plan["route"])),
                    str(concurrence), str(warmup), str(duration), request, reply, message_type]
            record["client_command"] = argv
            record["server_command"] = lane["argv"]
            stage = "warmup"
            client = BenchChild(argv, pi.native_environment(seals["native"], 32))
            owners.callback(client.close)
            client_ready = client.phase("ready", timeout=60)
            record["identity_client_before"] = pi.verify_live(
                client, pi.BINARY, seals["native"], {"2", "3", "2-3"}, namespace,
            )
            witnesses = pi.connections(application["listener"], port)
            load_connections = pi.connections(client.process.pid, port)
            assert any((peer, local) in load_connections for local, peer in witnesses)
            record["tcp_witness"] = {"server": witnesses, "client": load_connections}
            record["before"] = {"server": process_snapshot(pids), "client": pi.snapshot(client.process.pid)}
            record["measurement_start_temperature_C"] = pi.measurement_start_temperature()
            stage = "measurement"
            client.send("go")
            client.phase("done", timeout=45)
            stage = "drained"
            record["end_temperature_C"] = pi.temperature()
            record["after"] = {"server": process_snapshot(pids), "client": pi.snapshot(client.process.pid)}
            stopped.set()
            observer.join(timeout=2)
            assert not observer.is_alive() and not violations, violations
            record["identity_client_after"] = pi.verify_live(
                client, pi.BINARY, seals["native"], {"2", "3", "2-3"}, namespace,
            )
            record["identity_server_after"] = admit_app(server, lane, ready, namespace)
            assert record["identity_server_after"]["members"] == pids
            assert pi.verify_network() == network
            client.send("finish")
            result = client.receive()
            record["result"] = result
            assert result["status"] == "pass" and result["concurrency"] == concurrence
            assert result["warmup_requests"] == client_ready["warmup_requests"] > 0
            assert result["responses"] == result["logical_submits"] == result["latency_samples"] == result["requests"] > 0
            assert result["payload_validation"] and result["deadletters"] == result["connect_failures"] == 0
            assert result["profile"] == "native_auto_multiplexed" and result["client_runtimes"] == 1
            assert duration / 1000 - 0.015 <= result["seconds"] <= duration / 1000 + 1.0
            client.finish()
            server.send("stop")
            record["server_stopped"] = server.phase("stopped", timeout=30)
            if lane.get("delivered_field"):
                delivered = field(record["server_stopped"], lane["delivered_field"])
                assert delivered == result["requests"] + result["warmup_requests"], delivered
            server.finish()
            record["throttle"] = pi.throttle()
            pi.check_measured_temperature(record)
            record["status"] = "pass"
            print(lane_name, f"C{concurrence}", turn, result["roundtrips_per_second"],
                  result["latency_p99_us"], flush=True)
    except (Exception, KeyboardInterrupt) as error:
        record.update(status="failed", failure=repr(error), violations=violations)
        print(lane_name, f"C{concurrence}", turn, "REJECTED", repr(error), violations, flush=True)
        if isinstance(error, KeyboardInterrupt):
            raise
    finally:
        stopped.set()
        if observer is not None:
            observer.join(timeout=2)
        for who, child in (("server", server), ("client", client)):
            if child is not None:
                (directory / f"{who}.stderr").write_bytes(child.errors)
        pi.save(directory / "receipt.json", record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--lane", action="append")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument(
        "--start-at-most-millicelsius", type=int, default=pi.TIMED_START_CEILING_MILLICELSIUS,
        help="lower the starting temperature for each timed turn",
    )
    parser.add_argument(
        "--cool-with-original-governor", action="store_true",
        help="use the original governor while idle, then select performance before starting the receiver",
    )
    args = parser.parse_args()
    if not 0 < args.start_at_most_millicelsius <= pi.TIMED_START_CEILING_MILLICELSIUS:
        parser.error(f"the timed start ceiling must be positive and at most {pi.TIMED_START_CEILING_MILLICELSIUS} m°C")
    assert __debug__ and "Raspberry Pi 5" in Path("/proc/device-tree/model").read_text()
    assert os.uname().machine == "aarch64"
    assert Path("/proc/sys/kernel/sched_schedstats").read_text().strip() == "0"
    assert Path("/sys/class/thermal/cooling_device0/cur_state").read_text().strip() == "4"
    os.sched_setaffinity(0, {2, 3})
    plan = json.loads(args.plan.read_text())
    assert plan["core_commit"] == pi.COMMIT and plan["core_sha256"] == pi.CORE_SHA
    assert len(args.lane or plan["lanes"]) == len(set(args.lane or plan["lanes"]))
    seals = json.loads((pi.ROOT / "service-inputs.json").read_text())
    pi.admit_inputs(seals)
    output = args.output.resolve()
    output.mkdir()
    pi.save(output / "host.json", dict(
        core=pi.COMMIT, native_image_sha256=pi.CORE_SHA, sdk_archive_sha256=pi.SDK_SHA,
        board=Path("/proc/device-tree/model").read_text().rstrip("\0"),
        kernel=os.uname().release, clock_ticks=os.sysconf("SC_CLK_TCK"),
        service_cpus=[0, 1], generator_cpus=[2, 3], network=pi.verify_network(),
        connection_mode="Core default multiplex", cache=False,
        start_at_most_millicelsius=args.start_at_most_millicelsius,
        cool_with_original_governor=args.cool_with_original_governor,
        controller_sha256=pi.digest(Path(__file__)), inputs=seals,
        plan_sha256=pi.digest(args.plan),
    ))
    policies = {p.resolve() for p in Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/scaling_governor")}
    original = {p: p.read_text().strip() for p in policies}
    cooldown_governors = original if args.cool_with_original_governor else {}
    rows = []

    def interrupted(_number, _frame):
        raise KeyboardInterrupt("app-host benchmark interrupted")

    for signum in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, interrupted)
    try:
        for p in original:
            pi.set_governor(p, "performance")
        for name in args.lane or plan["lanes"]:
            print("Starting", name, "smoke" if args.smoke else "measured", flush=True)
            for turn in range(1 if args.smoke else 3):
                order = (8, 16) if turn % 2 == 0 else (16, 8)
                for concurrency in order:
                    row = run_one(args.plan.resolve().parent, name, plan["lanes"][name],
                                  plan, output, concurrency, turn, seals, args.smoke,
                                  args.start_at_most_millicelsius, cooldown_governors)
                    rows.append(row)
                    pi.save(output / "rows.json", rows)
                    if row["status"] != "pass":
                        break
                if rows[-1]["status"] != "pass":
                    break
    finally:
        restoration = {}
        for p, value in original.items():
            pi.set_governor(p, value)
            restoration[str(p)] = {"before": value, "after": p.read_text().strip()}
        pi.save(output / "cleanup.json", {"governors": restoration, "pid": os.getpid()})
    return int(any(row["status"] != "pass" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())

"""Paired Native Runtime C8/C16 measurement, with no timed-loop probes."""

import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import threading
import time

from native_bench_process import BenchChild


ROOT = Path(__file__).resolve().parent
CAMPAIGN = ROOT
CORE = ROOT / 'build/sdk/native/linux-aarch64/libcoakka_runtime_v2.so'
BINARY = ROOT / 'build/native-c-client'
SERVERS = {'c': ROOT / 'build/native-c-server', 'cpp': ROOT / 'build/native-cpp-server'}
PAYLOAD = 'x' * 32
CORE_SHA = '4f428b1dcae65c789cd0af46b9c953e405b0073230aa782811b4f9685b70096e'
COMMIT = '2af7d7bbff82400ef7a4193ea74e764c67c8e5e8'
SDK_SHA = '79e06520d250fb234ee3d8dc6413b65d10649dddf54840b55e13045a15395d0a'
SHAPES = [(32, 32)]
THERMAL = Path('/sys/class/thermal/thermal_zone0/temp')
TIMED_START_CEILING_MILLICELSIUS = 46_000
THERMAL_LIMIT_C = 50.0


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


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')


def temperature():
    return int(THERMAL.read_text()) / 1000


def measurement_start_temperature():
    value = temperature()
    if value >= THERMAL_LIMIT_C:
        raise RuntimeError(f'timed start temperature must be below 50°C, got {value:.2f}°C')
    return value


def check_measured_temperature(record):
    measured = [sample['temperature_C'] for sample in record['samples']
                if sample['stage'] == 'measurement']
    peak = max([record['measurement_start_temperature_C'], *measured])
    record['measured_peak_temperature_C'] = peak
    if peak > THERMAL_LIMIT_C:
        raise RuntimeError(f'measured temperature exceeded 50°C, got {peak:.2f}°C')
    end = record['end_temperature_C']
    if end > THERMAL_LIMIT_C:
        raise RuntimeError(f'post-run temperature exceeded 50°C, got {end:.2f}°C')


def throttle():
    value = subprocess.check_output(['vcgencmd', 'get_throttled'], text=True).strip()
    if value != 'throttled=0x0':
        raise RuntimeError('throttle admission refused: ' + value)
    return value


def cpu_ticks():
    return [list(map(int, row.split()[1:])) for row in Path('/proc/stat').read_text().splitlines()
            if row.startswith('cpu') and row[3:4].isdigit()]


def cool(smoke, *, start_at_most_millicelsius=TIMED_START_CEILING_MILLICELSIUS):
    start = time.monotonic()
    previous = cpu_ticks()
    quiet = 0
    while time.monotonic() - start < 180:
        time.sleep(1)
        current = cpu_ticks()
        busiest = 0
        for before, after in zip(previous, current):
            delta = [b - a for a, b in zip(before, after)]
            total = sum(delta)
            busiest = max(busiest, 100 * (total - delta[3] - delta[4]) / total if total else 100)
        previous = current
        millidegrees = int(THERMAL.read_text())
        # Smoke checks API compatibility at the thermal safety cutoff.
        # A colder timed start is useful when rechecking a fixture in isolation.
        temperature_ready = (millidegrees < 50_000 if smoke
                             else millidegrees <= start_at_most_millicelsius)
        quiet = quiet + 1 if temperature_ready and busiest < 5 else 0
        if quiet >= 3 and (smoke or time.monotonic() - start >= 6):
            return {'seconds': time.monotonic() - start, 'temperature_C': millidegrees / 1000,
                    'busiest_cpu_percent': busiest}
    raise TimeoutError('quiet/cooling admission deadline')


def snapshot(pid):
    root = Path('/proc') / str(pid)
    fields = (root / 'stat').read_text().rsplit(') ', 1)[1].split()
    status = dict(row.split(':', 1) for row in (root / 'status').read_text().splitlines())
    return {
        'user_ticks': int(fields[11]), 'system_ticks': int(fields[12]),
        'minor_faults': int(fields[7]), 'major_faults': int(fields[9]),
        'rss_KiB': int(status['VmRSS'].split()[0]), 'threads': int(status['Threads']),
        'fds': len(list((root / 'fd').iterdir())),
        'process_cpus': status['Cpus_allowed_list'].strip(),
    }


def thread_masks(pid):
    values = {}
    for task in (Path('/proc') / str(pid) / 'task').iterdir():
        try:
            status = dict(row.split(':', 1) for row in (task / 'status').read_text().splitlines())
            values[task.name] = status['Cpus_allowed_list'].strip()
        except FileNotFoundError:
            pass
    return values


def connections(pid, port):
    root = Path('/proc') / str(pid)
    inodes = set()
    for descriptor in (root / 'fd').iterdir():
        try:
            target = os.readlink(descriptor)
        except FileNotFoundError:
            continue
        if target.startswith('socket:['):
            inodes.add(target[8:-1])
    pairs = []
    for line in (root / 'net/tcp').read_text().splitlines()[1:]:
        fields = line.split()
        local, peer = fields[1:3]
        if fields[9] in inodes and fields[3] == '01':
            if all(endpoint.startswith('0100007F:') for endpoint in (local, peer)):
                if any(int(endpoint.split(':')[1], 16) == port for endpoint in (local, peer)):
                    pairs.append((local, peer))
    return pairs


def environment():
    return {key: value for key, value in os.environ.items()
            if not key.upper().startswith(('COAKKA_', 'MALLOC_', 'ASAN_', 'LSAN_', 'UBSAN_', 'TSAN_'))
            and key.upper() not in ('GLIBC_TUNABLES', 'LD_PRELOAD', 'LD_LIBRARY_PATH',
                                    'LD_AUDIT', 'NODE_OPTIONS', 'NODE_PATH', 'UV_THREADPOOL_SIZE')}


def native_environment(host_hash, reply):
    result = environment()
    result.update(
        LD_LIBRARY_PATH=str(CORE.parent), COAKKA_PERF_CORE_PATH=str(CORE),
        COAKKA_PERF_CORE_SHA256=CORE_SHA, COAKKA_PERF_CORE_COMMIT=COMMIT,
        COAKKA_PERF_HOST_SHA256=host_hash, COAKKA_V2_BENCH_NATIVE_PRODUCT='1',
        COAKKA_V2_BENCH_CLIENT_TOPOLOGY='shared', COAKKA_V2_BENCH_RESPONSE_BYTES=str(reply),
        # Existing native fixture verifies Core's accepted default; no manual
        # connection configuration is applied in that branch.
        COAKKA_V2_PUBLIC_TCP_CONNECTION_MODE='multiplexed',
    )
    return result


def admit_inputs(seals):
    assert digest(BINARY) == seals['native']
    assert digest(CORE) == CORE_SHA
    assert digest(Path(__file__)) == seals['controller']
    assert digest(ROOT / 'native_bench_process.py') == seals['process_helper']
    for name, path in SERVERS.items():
        assert digest(path) == seals['servers'][name]


def io_uring_fds(proc):
    rings = []
    for fd in (proc / 'fd').iterdir():
        try:
            if os.readlink(fd) == 'anon_inode:[io_uring]':
                rings.append(fd.name)
        except FileNotFoundError:
            # A cold startup or shutdown may close unrelated descriptors.
            continue
    return rings


def verify_live(child, binary, host_hash, allowed, namespace):
    pid = child.process.pid
    proc = Path('/proc') / str(pid)
    executable = (proc / 'exe').resolve()
    assert executable == binary and digest(executable) == host_hash
    assert os.readlink(proc / 'ns/net') == namespace
    core = CORE.resolve(strict=True)
    mapping = core.stat()
    seen = set()
    executable_mapping = False
    for line in (proc / 'maps').read_text().splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) != 6 or 'libcoakka_runtime_v2.so' not in fields[5]:
            continue
        seen.add(fields[5])
        major, minor = (int(value, 16) for value in fields[3].split(':'))
        assert int(fields[4]) == mapping.st_ino
        assert (major, minor) == (os.major(mapping.st_dev), os.minor(mapping.st_dev))
        executable_mapping |= 'x' in fields[1]
    assert seen == {str(core)} and executable_mapping and digest(core) == CORE_SHA
    rings = io_uring_fds(proc)
    assert not rings, f'io_uring active in benchmark endpoint {pid}: {rings}'
    masks = thread_masks(pid)
    assert masks and set(masks.values()) <= allowed
    return dict(pid=pid, executable=str(executable), executable_sha256=host_hash,
                core=str(core), core_sha256=CORE_SHA, core_inode=mapping.st_ino,
                namespace=namespace, thread_masks=masks, io_uring_fds=rings)


def one(output, host, kind, shape, turn, smoke, seals):
    request, reply = shape
    directory = output / f'{host}-{kind}-{request}-{reply}-{turn}'
    directory.mkdir()
    concurrency = int(kind.removeprefix('native-c'))
    record = {'host': host, 'concurrency': concurrency, 'kind': kind, 'shape': list(shape), 'turn': turn, 'smoke': smoke, 'samples': []}
    stage = 'warmup'
    observer_stop = threading.Event()
    violations = []
    observer = None
    server = client = None
    try:
        admit_inputs(seals)
        record['admission'] = cool(smoke)
        throttle()
        record['network'] = verify_network()
        with ExitStack() as owners:
            assert kind in ('native-c8', 'native-c16')
            receiver = SERVERS[host]
            server_hash = seals['servers'][host]
            command = ['taskset', '-c', '0-1', str(receiver), '--server', str(request)]
            env = native_environment(server_hash, reply)
            record['server_command'] = command
            server = BenchChild(command, env)
            owners.callback(server.close)
            ready = server.phase('ready')
            record['running_server'] = ready
            port = ready['port']
            duration = 250 if smoke else 10_000
            warmup = 100 if smoke else 5_000
            record.update(duration_ms=duration, warmup_ms=warmup)
            command = ['taskset', '-c', '2-3', str(BINARY), '--client', str(port),
                       'svc.echo', str(concurrency), str(warmup), str(duration),
                       PAYLOAD, PAYLOAD, '-']
            record['client_command'] = command
            client = BenchChild(command, native_environment(seals['native'], reply))
            owners.callback(client.close)
            assert server_hash in server.errors.decode() and CORE_SHA in server.errors.decode()

            def sample():
                try:
                    while not observer_stop.wait(0.1):
                        if len(record['samples']) >= 1200:
                            raise RuntimeError('observer sample bound exceeded')
                        sample_stage = stage
                        reading = temperature()
                        if sample_stage == 'measurement' and stage == 'drained':
                            sample_stage = 'drained'
                        record['samples'].append({
                            'stage': sample_stage, 'temperature_C': reading,
                            'server': snapshot(server.process.pid), 'client': snapshot(client.process.pid),
                        })
                except BaseException as error:
                    violations.append(repr(error))
                    if client.process.poll() is None:
                        client.process.kill()

            observer = threading.Thread(target=sample, daemon=True)
            observer.start()
            client_ready = client.phase('ready', timeout=60)
            record['running_client'] = client_ready
            assert seals['native'] in client.errors.decode() and CORE_SHA in client.errors.decode()
            record['tcp_witness'] = {
                'server': connections(server.process.pid, port),
                'client': connections(client.process.pid, port),
            }
            assert any((peer, local) in record['tcp_witness']['client']
                       for local, peer in record['tcp_witness']['server'])
            namespace = record['network']['namespace']
            record['identity_before'] = {
                'server': verify_live(server, receiver, server_hash, {'0', '1', '0-1'}, namespace),
                'client': verify_live(client, BINARY, seals['native'], {'2', '3', '2-3'}, namespace),
            }
            record['before'] = {'server': snapshot(server.process.pid), 'client': snapshot(client.process.pid)}
            record['measurement_start_temperature_C'] = measurement_start_temperature()
            stage = 'measurement'
            client.send('go')
            client.phase('done', timeout=90)
            stage = 'drained'
            record['end_temperature_C'] = temperature()
            record['after'] = {'server': snapshot(server.process.pid), 'client': snapshot(client.process.pid)}
            observer_stop.set()
            observer.join(timeout=2)
            assert not observer.is_alive() and not violations, violations
            record['identity_after'] = {
                'server': verify_live(server, receiver, server_hash, {'0', '1', '0-1'}, namespace),
                'client': verify_live(client, BINARY, seals['native'], {'2', '3', '2-3'}, namespace),
            }
            assert verify_network() == record['network']
            client.send('finish')
            result = client.receive()
            record['result'] = result
            assert result['status'] == 'pass' and result['concurrency'] == concurrency
            assert result['warmup_requests'] == client_ready['warmup_requests'] > 0
            assert result['profile'] == 'native_auto_multiplexed'
            assert result['client_topology'] == 'shared' and result['client_runtimes'] == 1
            assert result['security_mode'] == 'plaintext'
            assert result['transport'] == 'tcp-loopback'
            assert result['request_payload_bytes'] == request and result['response_payload_bytes'] == reply
            assert result['latency_samples'] == result['requests']
            assert result['responses'] == result['logical_submits'] == result['requests'] > 0
            assert result['payload_validation'] is True
            assert result['deadletters'] == result['connect_failures'] == 0
            assert duration / 1000 - 0.015 <= result['seconds'] <= duration / 1000 + 1
            client.finish()
            server.send('stop')
            record['server_stopped'] = server.phase('stopped')
            server.finish()
            record['throttle'] = throttle()
            check_measured_temperature(record)
            record['status'] = 'pass'
            print(kind, request, reply, turn, result['roundtrips_per_second'],
                  result['latency_p99_us'], flush=True)
            return record
    except BaseException as error:
        record.update(status='failed', failure=repr(error), violations=violations)
        raise
    finally:
        observer_stop.set()
        if observer is not None:
            observer.join(timeout=2)
        record['identity_stderr'] = {
            'server': None if server is None else server.errors.decode(errors='replace'),
            'client': None if client is None else client.errors.decode(errors='replace'),
        }
        save(directory / 'receipt.json', record)


def set_governor(path, value):
    subprocess.run(['sudo', '-n', 'tee', str(path)], input=value + '\n', text=True,
                   stdout=subprocess.DEVNULL, check=True, timeout=5)
    assert path.read_text().strip() == value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    assert 'Raspberry Pi 5' in Path('/proc/device-tree/model').read_text()
    assert __debug__
    assert Path('/proc/sys/kernel/sched_schedstats').read_text().strip() == '0'
    assert Path('/sys/class/thermal/cooling_device0/cur_state').read_text().strip() == '4'
    assert os.uname().machine == 'aarch64'
    os.sched_setaffinity(0, {2, 3})
    network = verify_network()
    seals = json.loads((ROOT / 'service-inputs.json').read_text())
    admit_inputs(seals)
    args.output.mkdir(exist_ok=False)
    save(args.output / 'host.json', dict(
        board=Path('/proc/device-tree/model').read_text().rstrip('\0'),
        kernel=os.uname().release, clock_ticks=os.sysconf('SC_CLK_TCK'),
        core=COMMIT, native_image_sha256=CORE_SHA, sdk_archive_sha256=SDK_SHA,
        service_cpus=[0, 1], generator_cpus=[2, 3], network=network,
        connection_mode='Core default multiplex', cache=False, inputs=seals,
    ))
    # Snapshot every unique underlying policy before the first mutation.
    policies = {path.resolve() for path in Path('/sys/devices/system/cpu').glob('cpu*/cpufreq/scaling_governor')}
    original = {path: path.read_text().strip() for path in policies}
    rows = []

    def interrupted(_number, _frame):
        raise KeyboardInterrupt('service baseline interrupted')

    for signum in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, interrupted)
    lease = CAMPAIGN / 'service-benchmark.lock'
    descriptor = os.open(lease, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.write(descriptor, str(os.getpid()).encode())
    os.close(descriptor)
    try:
        for path in original:
            set_governor(path, 'performance')
        turns = 1 if args.smoke else 3
        for host in SERVERS:
            for turn in range(turns):
                order = ('native-c8', 'native-c16') if turn % 2 == 0 else ('native-c16', 'native-c8')
                for shape in SHAPES:
                    for kind in order:
                        print('starting', host, kind, shape, turn, flush=True)
                        rows.append(one(args.output, host, kind, shape, turn, args.smoke, seals))
                        save(args.output / 'rows.json', rows)
    finally:
        restoration = {}
        for path, value in original.items():
            set_governor(path, value)
            restoration[str(path)] = {'before': value, 'after': path.read_text().strip()}
        save(args.output / 'cleanup.json', {'governors': restoration, 'pid': os.getpid()})
        lease.unlink()


if __name__ == '__main__':
    main()

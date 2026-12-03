# Pi workload. Transport and all runtime handles go through the installed module.
from coakka_runtime import (
    Endpoint, NetworkSpec, RouteSpec, RuntimeHost, StartSpec,
)
from std.ffi import c_int, external_call
from std.sys import argv, get_defined_string
from std.time import perf_counter_ns

comptime FixtureSHA = get_defined_string["COAKKA_MOJO_FIXTURE_SHA"]()
comptime ConnectorSHA = get_defined_string["COAKKA_MOJO_CONNECTOR_SHA"]()
comptime Target = "svc.echo"
comptime Loopback = "127.0.0.1"


struct PollFd:
    var fd: c_int
    var events: Int16
    var returned: Int16

    def __init__(out self):
        self.fd = c_int(0)
        self.events = Int16(1)
        self.returned = Int16(0)


def command(expected: String) raises:
    var line = String()
    for _ in range(16):
        var value = UInt8(0)
        var count = external_call["read", Int64](c_int(0), UnsafePointer(to=value), UInt64(1))
        if count != 1:
            raise Error("observer command pipe closed or read failed")
        if value == 10:
            if line != expected:
                raise Error("expected command " + expected + " but got " + line)
            return
        line += chr(Int(value))
    raise Error("observer command exceeds bound")


def control_ready() raises -> Bool:
    var control = PollFd()
    var observed = external_call["poll", c_int](
        UnsafePointer(to=control), UInt64(1), c_int(0)
    )
    if observed < 0:
        raise Error("observer poll failed")
    return observed > 0


def setup(port: UInt16, service: Bool) raises -> RuntimeHost:
    var name = String("benchmark-service") if service else String("benchmark-client")
    var spec = StartSpec(name.copy(), name^)
    spec.route_generation = Optional[UInt64](1)
    spec.queue_capacity = 256
    spec.strict_no_drop = True
    var network = NetworkSpec.node(Loopback, port) if service else NetworkSpec.outbound_only()
    spec.network = Optional[NetworkSpec](network^)
    spec.routes.append(RouteSpec.single_owner(Target, Endpoint(Loopback, port, local=service)))
    return RuntimeHost(spec^)


def announce(ref host: RuntimeHost, phase: String, port: UInt16) raises:
    var f = host.startup_facts()
    var monitor = "true" if f.monitor else "false"
    var identity = (
        '{"abi":' + String(f.abi)
        + ',"core_commit":"' + f.core_commit + '"'
        + ',"core_version":"' + f.core_version + '"'
        + ',"fixture_sha256":"' + FixtureSHA + '"'
        + ',"connector_sha256":"' + ConnectorSHA + '"}'
    )
    var facts = (
        '{"selected_cpus":[' + String(f.selected_cpu0) + ',' + String(f.selected_cpu1) + ']'
        + ',"requested_cpu_policy":' + String(f.requested_cpu_policy)
        + ',"connection_mode":' + String(f.connection_mode)
        + ',"configured_connection_fields":' + String(f.configured_connection_fields)
        + ',"queue_capacity":' + String(f.queue_capacity)
        + ',"monitor":' + monitor
        + ',"security_mode":' + String(f.security_mode)
        + ',"network_mode":' + String(f.network_mode)
        + ',"request_mode":' + String(f.request_mode)
        + ',"response_mode":' + String(f.response_mode)
        + ',"remote_batch_max_calls":' + String(f.remote_batch_max_calls) + '}'
    )
    print(
        '{"control_schema":1,"phase":"' + phase + '","port":' + String(port)
        + ',"identity":' + identity + ',"effective":' + facts + '}',
        flush=True,
    )


def serve(port: UInt16, size: Int) raises:
    var host = setup(port, True)
    var reader = host.request_reader()
    var payload = List[UInt8](length=size, fill=UInt8(120))
    var delivered = 0
    var source = String(Target)
    announce(host, "ready", port)
    while True:
        var outcome = reader.read(UInt32(100))
        if outcome.status.is_pending():
            if control_ready():
                command("stop")
                break
            continue
        outcome.status.require_ok("read request")
        if not outcome.has_request() or len(outcome.payload()) != size:
            raise Error("unexpected delivered request payload")
        outcome.reply(source, Span(payload)).require_ok("submit reply")
        delivered += 1
        outcome^.release()
    reader.close().require_ok("close reader")
    var started = UInt64(perf_counter_ns())
    host.close().require_ok("close host")
    var close_ns = UInt64(perf_counter_ns()) - started
    print(
        '{"control_schema":1,"phase":"stopped","delivered":' + String(delivered)
        + ',"handler_panics":0,"pending_requests":0,"close_ms":'
        + String(Float64(close_ns) / 1_000_000.0) + '}',
        flush=True,
    )


def validated_payload(value: String) raises -> Int:
    var size = Int(value)
    if size != 32 and size != 1_048_576:
        raise Error("payload must be 32 or 1048576 bytes")
    return size



def main() raises:
    var args = argv()
    if len(args) != 6 or String(args[1]) != "service":
        raise Error("expected service PORT SIZE FIXTURE_SHA CONNECTOR_SHA")
    var port = Int(String(args[2]))
    if port < 1 or port > 65535:
        raise Error("invalid port")
    if String(args[4]) != FixtureSHA or String(args[5]) != ConnectorSHA:
        raise Error("configured identity differs from the compiled fixture")
    serve(UInt16(port), validated_payload(String(args[3])))

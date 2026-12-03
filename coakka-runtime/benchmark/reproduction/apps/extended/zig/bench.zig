const std = @import("std");
const runtime = @import("runtime");
const identity = @import("identity");
const message = runtime.message;

const target = "svc.echo";
const loopback = "127.0.0.1";
const allocator = std.heap.c_allocator;

extern "c" fn read(c_int, [*]u8, usize) isize;
extern "c" fn write(c_int, [*]const u8, usize) isize;
extern "c" fn poll(*PollFd, c_ulong, c_int) c_int;
extern "c" fn memcmp([*]const u8, [*]const u8, usize) c_int;
const PollFd = extern struct { fd: c_int = 0, events: c_short = 1, revents: c_short = 0 };

fn emit(comptime format: []const u8, args: anytype) !void {
    var scratch: [4096]u8 = undefined;
    const bytes = try std.fmt.bufPrint(&scratch, format, args);
    if (write(1, bytes.ptr, bytes.len) != bytes.len) return error.ObserverWrite;
}

fn command(expected: []const u8) !void {
    var buffer: [16]u8 = undefined;
    for (0..buffer.len) |index| {
        if (read(0, buffer[index..].ptr, 1) != 1) return error.ObserverRead;
        if (buffer[index] == '\n') {
            if (!std.mem.eql(u8, buffer[0..index], expected)) return error.ObserverCommand;
            return;
        }
    }
    return error.ObserverCommand;
}

fn controlReady() !bool {
    var control: PollFd = .{};
    const observed = poll(&control, 1, 0);
    if (observed < 0) return error.ObserverPoll;
    return observed > 0;
}

fn now(io: std.Io) u64 {
    return @intCast(std.Io.Clock.awake.now(io).nanoseconds);
}

fn setup(native: *runtime.NativeRuntime, port: u16, service: bool, security: ?runtime.TcpSecuritySpec) !runtime.RuntimeHost {
    const name = if (service) "benchmark-service" else "benchmark-client";
    const result = try native.startHost(.{
        .system_name = name,
        .node_id = name,
        .queue_capacity = 256,
        .network = if (service) .networkNode(loopback, port, loopback, port) else .outboundOnly(),
        .routes = &.{.{ .target = target, .host = loopback, .port = port, .local = service }},
        .security = security,
    });
    switch (result) {
        .started => |host| return host,
        .startup_rejected, .network_rejected => |status| std.debug.print("startup rejected {d}\n", .{status.value}),
        .security_rejected => |status| std.debug.print("security rejected {d}\n", .{status.status.value}),
    }
    return error.StartupRejected;
}

fn announce(host: *runtime.RuntimeHost, phase: []const u8, port: u16) !void {
    const info = try host.native.readInfo();
    const start = try host.startupConfig();
    const connection = try host.connectionConfig();
    const network = try host.networkConfig();
    const security = try host.securityInfo();
    const delivery = try host.deliveryConfig();
    if (start.execution.selected_cpu_count != 2 or start.execution.startup_applied != 1) return error.CoreCpuPlacement;
    try emit("{{\"control_schema\":1,\"phase\":\"{s}\",\"port\":{d},\"identity\":{{\"abi\":{d},\"core_commit\":\"{s}\",\"core_version\":\"{s}\",\"fixture_sha256\":\"{s}\",\"connector_sha256\":\"{s}\"}},\"effective\":{{\"selected_cpus\":[{d},{d}],\"requested_cpu_policy\":{d},\"connection_mode\":{d},\"configured_connection_fields\":{d},\"queue_capacity\":{d},\"monitor\":{},\"security_mode\":{d},\"network_mode\":{d},\"request_mode\":{d},\"response_mode\":{d},\"remote_batch_max_calls\":{d}}}}}\n", .{
        phase,                               port,                                info.abi_version,                 std.mem.span(info.git_commit.?), std.mem.span(info.runtime_version.?),    identity.fixture,     identity.connector,
        start.execution.selected_cpu_ids[0], start.execution.selected_cpu_ids[1], start.execution.requested_policy, connection.mode.value,           connection.explicitly_configured_fields, start.queue_capacity, start.monitor.enabled != 0,
        security.mode.value,          network.mode,                        delivery.request_mode,            delivery.response_mode,          delivery.remote_batch_max_calls,
    });
}

const Service = struct {
    host: *runtime.RuntimeHost,
    body: []const u8,
    storage: message.Storage,
    delivered: usize = 0,

    fn run(self: *Service, reader: *runtime.ReaderScope) !void {
        while (true) {
            switch (try reader.serveOne(100, self.storage, self, reply)) {
                .pending => {
                    if (try controlReady()) {
                        try command("stop");
                        return;
                    }
                },
                .delivered => self.delivered += 1,
                .refused => |status| {
                    std.debug.print("service refusal {d}\n", .{status.value});
                    return error.ServiceRefused;
                },
            }
        }
    }

    fn reply(self: *Service, request: message.Message) !?message.Reply {
        if (request.payload.len != self.body.len) return error.UnexpectedRequestSize;
        return .{ .source = target, .payload = self.body };
    }
};

fn serve(native: *runtime.NativeRuntime, port: u16, size: usize, io: std.Io, security: ?runtime.TcpSecuritySpec) !void {
    var host = try setup(native, port, true, security);
    defer host.deinit();
    if (security) |initial| {
        var fresh = initial;
        fresh.credential_generation = 2;
        const reload = try host.applySecurity(fresh);
        if (!reload.applied() or !reload.changed) return error.ReloadFailed;
        const stale = try host.applySecurity(initial);
        if (stale.applied() or stale.changed) return error.StaleCredentialAccepted;
    }
    const payload = try allocator.alloc(u8, size);
    defer allocator.free(payload);
    @memset(payload, 120);
    const bytes = try allocator.alloc(u8, size + 4096);
    defer allocator.free(bytes);
    var props: [32]message.Property = undefined;
    var handler: Service = .{ .host = &host, .body = payload, .storage = .{ .bytes = bytes, .properties = &props } };
    try announce(&host, "ready", port);
    try host.withReader(&handler, Service.run);
    const start = now(io);
    try host.close();
    const elapsed = now(io) - start;
    try emit("{{\"control_schema\":1,\"phase\":\"stopped\",\"delivered\":{d},\"handler_panics\":0,\"pending_requests\":0,\"close_ms\":{d}}}\n", .{ handler.delivered, @as(f64, @floatFromInt(elapsed)) / 1e6 });
}

fn sizeArgument(arg: []const u8) !usize {
    const size = try std.fmt.parseUnsigned(usize, arg, 10);
    if (size != 32 and size != 1_048_576) return error.InvalidPayloadSize;
    return size;
}


pub fn main(init: std.process.Init) !void {
    const args = try init.minimal.args.toSlice(init.arena.allocator());
    if (args.len != 6 or !std.mem.eql(u8, args[1], "service")) return error.InvalidArguments;
    if (!std.mem.eql(u8, args[4], identity.fixture) or !std.mem.eql(u8, args[5], identity.connector))
        return error.InvalidIdentity;
    const port = try std.fmt.parseUnsigned(u16, args[2], 10);
    if (port == 0) return error.InvalidPort;
    const path = init.environ_map.get("COAKKA_RUNTIME_LIB") orelse return error.MissingCorePath;
    var native = try runtime.NativeRuntime.open(path);
    defer native.close();
    try serve(&native, port, try sizeArgument(args[3]), init.io, null);
}

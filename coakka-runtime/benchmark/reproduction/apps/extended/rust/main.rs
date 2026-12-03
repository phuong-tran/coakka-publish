//! Service fixture for the public Rust connector. RuntimeHost owns routing and terminal matching.
use coakka_runtime::{
    BusinessStatus, ConnectorStartSpec, DeliveryHint, MessageKind, RouteSpec, RuntimeHost,
    RuntimeNetworkConfig, RuntimeNetworkMode, TcpConnectionMode, TcpSecurityMode,
    TransportEnvelope,
};
use std::{
    env,
    error::Error,
    io::{self, Write},
    time::Instant,
};

type Result<T> = std::result::Result<T, Box<dyn Error + Send + Sync>>;

const TARGET: &str = "svc.echo";
const ADDRESS: &str = "127.0.0.1";
const ARCHIVE_SHA: &str = env!("COAKKA_BENCH_ARCHIVE_SHA");
const PACKAGE_MANIFEST_SHA: &str = env!("COAKKA_BENCH_PACKAGE_MANIFEST_SHA");
const FIXTURE_SHA: &str = env!("COAKKA_BENCH_SOURCE_SHA");

fn command(expected: &str) -> Result<()> {
    let mut line = String::new();
    io::stdin().read_line(&mut line)?;
    if line.trim_end() != expected {
        return Err(format!("expected controller command {expected:?}, got {line:?}").into());
    }
    Ok(())
}

fn emit(line: &str) -> Result<()> {
    let mut output = io::stdout().lock();
    writeln!(output, "{line}")?;
    output.flush()?;
    Ok(())
}

fn json_string(value: &str) -> String {
    let mut result = String::from("\"");
    for character in value.chars() {
        match character {
            '"' => result.push_str("\\\""),
            '\\' => result.push_str("\\\\"),
            c if c <= '\u{1f}' => result.push_str(&format!("\\u{:04x}", c as u32)),
            c => result.push(c),
        }
    }
    result.push('"');
    result
}

fn announce(
    runtime: &RuntimeHost,
    phase: &str,
    port: u16,
    network_mode: RuntimeNetworkMode,
) -> Result<()> {
    let info = runtime.runtime_info()?;
    let startup = runtime.runtime_startup_config()?;
    let delivery = runtime.runtime_delivery_config()?;
    let security = runtime.tcp_security_info()?;
    let network = runtime.runtime_network_config()?;
    let selected_cpus = if network_mode == RuntimeNetworkMode::NetworkNode {
        [0, 1]
    } else {
        [2, 3]
    };
    if info.abi_version != 1
        || startup.execution.requested_policy != 0
        || !startup.execution.startup_applied
        || startup.execution.selected_cpu_count != 2
        || startup.execution.selected_cpu_ids != selected_cpus
        || startup.connection.mode != TcpConnectionMode::MULTIPLEXING
        || startup.connection.explicitly_configured_fields != 0
        || startup.monitor.enabled
        || startup.queue_capacity != 256
        || !startup.strict_no_drop
        || security.mode != TcpSecurityMode::PLAINTEXT
        || network.mode != network_mode as u32
        || !network.explicit_policy
        || !delivery.compiled
        || delivery.request_mode != 2
        || delivery.response_mode != 2
        || delivery.remote_batch_max_calls != 8
    {
        return Err(format!(
            "unexpected effective Core facts: {info:?} {startup:?} {delivery:?} {network:?}"
        )
        .into());
    }
    if network_mode == RuntimeNetworkMode::NetworkNode
        && (network.bind_host != ADDRESS
            || network.bind_port != port
            || network.advertise_host != ADDRESS
            || network.advertise_port != port)
    {
        return Err(format!("unexpected effective listener: {network:?}").into());
    }
    emit(&format!(
        concat!(
            "{{\"control_schema\":1,\"phase\":\"{phase}\",\"port\":{port},",
            "\"identity\":{{\"executable\":{executable},\"core\":{library},\"abi\":{abi},",
            "\"core_commit\":{core_commit},\"core_version\":{core_version},",
            "\"archive_sha256\":\"{archive}\",\"manifest_sha256\":\"{manifest}\",",
            "\"fixture_sha256\":\"{fixture}\"}},",
            "\"effective\":{{\"selected_cpus\":{cpus:?},\"connection_mode\":{connection},",
            "\"configured_connection_fields\":{connection_fields},\"queue_capacity\":{capacity},",
            "\"monitor\":{monitor},\"security_mode\":{security},\"network_mode\":{network},",
            "\"request_mode\":{request_mode},\"response_mode\":{response_mode},",
            "\"remote_batch_max_calls\":{batch}}}}}"
        ),
        phase = phase,
        port = port,
        executable = json_string(env::current_exe()?.to_str().ok_or("unnamed executable")?),
        library = json_string(
            runtime
                .runtime_lib_path()
                .to_str()
                .ok_or("unnamed library")?
        ),
        abi = info.abi_version,
        core_commit = json_string(&info.git_commit),
        core_version = json_string(&info.runtime_version),
        archive = ARCHIVE_SHA,
        manifest = PACKAGE_MANIFEST_SHA,
        fixture = FIXTURE_SHA,
        cpus = selected_cpus,
        connection = startup.connection.mode.0,
        connection_fields = startup.connection.explicitly_configured_fields,
        capacity = startup.queue_capacity,
        monitor = startup.monitor.enabled,
        security = security.mode.0,
        network = network.mode,
        request_mode = delivery.request_mode,
        response_mode = delivery.response_mode,
        batch = delivery.remote_batch_max_calls,
    ))
}

fn make_reply(mut request: TransportEnvelope, response: &[u8]) -> TransportEnvelope {
    // Native requests and Rust requests supply message_id == correlation_id.
    // Move received identity into the reply and copy the public owned payload.
    request.message_id.push_str(".reply");
    request.target = request.source;
    request.source = TARGET.to_owned();
    request.reply_to.clear();
    request.kind = MessageKind::Response;
    request.payload = response.to_vec();
    request.delivery_hint = DeliveryHint::RouterDefault;
    request.status = BusinessStatus::Ok;
    request
}

fn service(port: u16, payload: usize) -> Result<()> {
    let mut spec = ConnectorStartSpec::new("benchmark-service", "benchmark-service");
    spec.queue_capacity = 256;
    spec.routes = vec![RouteSpec::single_local(TARGET, ADDRESS, port)];
    spec.network = Some(RuntimeNetworkConfig::network_node(
        ADDRESS, port, ADDRESS, port,
    ));
    let runtime = RuntimeHost::start(spec)?;
    let response = vec![b'x'; payload];
    runtime.register_handler(TARGET, move |request| Some(make_reply(request, &response)))?;
    announce(&runtime, "ready", port, RuntimeNetworkMode::NetworkNode)?;
    command("stop")?;
    let stats = runtime.client_stats();
    let close_start = Instant::now();
    drop(runtime);
    emit(&format!(
        concat!(
            "{{\"control_schema\":1,\"phase\":\"stopped\",\"delivered\":{},",
            "\"handler_panics\":{},\"pending_requests\":{},\"close_ms\":{:.6}}}"
        ),
        stats.delivered_requests,
        stats.handler_panics,
        stats.pending_requests,
        close_start.elapsed().as_secs_f64() * 1000.0
    ))
}

fn validate_payload(payload: usize) -> Result<usize> {
    if matches!(payload, 32 | 1_048_576) {
        Ok(payload)
    } else {
        Err("payload must be 32 or 1048576 bytes".into())
    }
}

fn main() -> Result<()> {
    let arguments = env::args().skip(1).collect::<Vec<_>>();
    match arguments.as_slice() {
        [role, port, bytes] if role == "service" => {
            service(port.parse()?, validate_payload(bytes.parse()?)?)
        }
        _ => Err("expected service PORT BYTES".into()),
    }
}

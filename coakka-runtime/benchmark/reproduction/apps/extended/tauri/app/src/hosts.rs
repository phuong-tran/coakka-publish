//! The app owns its dispatcher. Runtime owns routing and terminal matching.
use coakka_runtime::{ConnectorStartSpec, RouteSpec, RuntimeNetworkConfig, TcpConnectionMode};
use coakka_tauri_intents::{IntentError, RuntimeIntentDispatcher};
use serde_json::{json, Value};

const TARGET: &str = "svc.echo";

pub fn facts(host: &RuntimeIntentDispatcher) -> Value {
    let startup = host.runtime_startup_config().expect("Core startup facts");
    let delivery = host.runtime_delivery_config().expect("Core delivery facts");
    let info = host.runtime_info().expect("Core identity");
    assert_eq!(info.git_commit, "16bdd692faf918d1a959c073ad20318392659f4b");
    assert_eq!(info.abi_version, 1);
    assert_eq!(startup.execution.requested_policy, 0);
    assert_eq!(startup.execution.selected_cpu_count, 2);
    assert_eq!(startup.connection.mode, TcpConnectionMode::MULTIPLEXING);
    assert_eq!(startup.queue_capacity, 256);
    assert!(!startup.monitor.enabled);
    assert!(delivery.compiled);
    assert_eq!((delivery.request_mode, delivery.response_mode), (2, 2));
    json!({"commit":info.git_commit, "abi":info.abi_version, "version":info.runtime_version,
        "requestedCpuPolicy":startup.execution.requested_policy,
        "selectedCpuCount":startup.execution.selected_cpu_count,
        "cpuSupported":startup.execution.supported,
        "availableCpuCount":startup.execution.available_cpu_count,
        "selectedCpuIds":startup.execution.selected_cpu_ids,
        "startupApplied":startup.execution.startup_applied,
        "connectionMode":startup.connection.mode.0, "queueCapacity":startup.queue_capacity,
        "monitorEnabled":startup.monitor.enabled, "defaultedGroups":startup.defaulted_groups,
        "requestMode":delivery.request_mode, "responseMode":delivery.response_mode})
}

pub fn start_server(port: u16) -> RuntimeIntentDispatcher {
    let mut spec = ConnectorStartSpec::new("gui-benchmark-server", "gui-benchmark-server");
    spec.queue_capacity = 256;
    spec.routes = vec![RouteSpec::single_local(TARGET, "127.0.0.1", port)];
    spec.network = Some(RuntimeNetworkConfig::network_node(
        "127.0.0.1",
        port,
        "127.0.0.1",
        port,
    ));
    let server = RuntimeIntentDispatcher::start(spec).expect("start packaged server");
    // JSON string delimiters make each serialized payload 32 bytes.
    let request = Value::String("x".repeat(30));
    let response = Value::String("y".repeat(30));
    server
        .register_json_handler(TARGET, move |input| {
            if input.payload != request {
                return Err(IntentError::application("benchmark payload mismatch", None));
            }
            Ok(response.clone())
        })
        .expect("register benchmark handler");
    server
}

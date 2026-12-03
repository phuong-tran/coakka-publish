//! Native load enters through the Tauri application's Runtime dispatcher.
mod hosts;

use serde_json::{json, Value};
use std::io::{self, BufRead, Read, Write};
use tauri::RunEvent;

// The fixture builder supplies the checksum of the public connector archive.
const SOURCE_ARCHIVE_SHA256: &str = env!("COAKKA_TAURI_SOURCE_ARCHIVE_SHA256");

fn announce(phase: &str, fields: Value) {
    println!(
        "{}",
        json!({"control_schema": 1, "phase": phase, "fields": fields})
    );
    io::stdout().flush().expect("flush benchmark phase");
}

fn wait_for(command: &str) {
    let mut input = String::new();
    io::stdin()
        .lock()
        .take(16)
        .read_line(&mut input)
        .expect("read benchmark control");
    assert_eq!(input.strip_suffix('\n'), Some(command));
}

struct FixtureLog;
static FIXTURE_LOG: FixtureLog = FixtureLog;
impl log::Log for FixtureLog {
    fn enabled(&self, metadata: &log::Metadata<'_>) -> bool {
        metadata.level() <= log::Level::Warn
    }
    fn log(&self, record: &log::Record<'_>) {
        if self.enabled(record.metadata()) {
            eprintln!(
                "fixture framework {} {} {}",
                record.level(),
                record.target(),
                record.args()
            );
        }
    }
    fn flush(&self) {}
}

fn run_server(port: u16) {
    let owner = hosts::start_server(port);
    let core = hosts::facts(&owner);
    tauri::Builder::default()
        .setup(move |app| {
            let app = app.handle().clone();
            tauri::async_runtime::spawn_blocking(move || {
                announce(
                    "ready",
                    json!({"role":"server", "port":port, "pid":std::process::id(),
                          "archive":SOURCE_ARCHIVE_SHA256, "core":core}),
                );
                wait_for("stop");
                assert_eq!(hosts::facts(&owner), core);
                let counts = owner.runtime_client_stats();
                assert_eq!(
                    (
                        counts.pending_requests,
                        counts.matched_deadletters,
                        counts.handler_panics
                    ),
                    (0, 0, 0)
                );
                drop(owner);
                announce("stopped", json!({"delivered": counts.delivered_requests}));
                app.exit(0);
            });
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("build benchmark service application")
        .run(|_, event| {
            if let RunEvent::ExitRequested {
                api, code: None, ..
            } = event
            {
                api.prevent_exit();
            }
        });
}

fn main() {
    log::set_logger(&FIXTURE_LOG).expect("fixture logger");
    log::set_max_level(log::LevelFilter::Warn);
    let port = std::env::var("COAKKA_GUI_BENCH_PORT")
        .expect("loopback port")
        .parse::<u16>()
        .expect("valid loopback port");
    assert_ne!(port, 0);
    run_server(port);
}

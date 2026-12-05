# CoAkka Runtime on Raspberry Pi 5

[Methodology](benchmark-rpi5.md) · [Individual runs](benchmark-runs-rpi5.md) · [Start on a Pi 5](../../docs/pi5-benchmark-quickstart.md) · [Pi 5 source and run commands](reproduction/README.md)

Core and native SDK **3.3** (`16bdd692f`). Connector revisions are listed with their results.

The same C11 client drives each app-host over TCP loopback. Holding the
request source and its CPU budget fixed makes it possible to observe how
each app-host accepts requests and returns replies. The C and C++ receivers
provide separate native references through the same public C ABI.

Each row uses **32 B of payload per direction inside a Runtime envelope**.
C8 and C64 mean 8 and 64 concurrent logical requests from one client
runtime using default multiplex. The client uses CPUs 2–3 and the server
uses CPUs 0–1. The [methodology](benchmark-rpi5.md) defines the workload
and the conditions for admitting a run.

## Contents

[C](#native-c) · [C++](#native-c-host) · [Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python) · [JVM](#jvm) · [C#](#c-on-net) · [Swift](#swift) · [Rust](#rust) · [Zig](#zig) · [Mojo](#mojo) · [Electron](#electron) · [Tauri](#tauri)

[Connector 3.3.2 comparison](#connector-332-comparison) · [Choosing concurrency](#start-with-c8-for-small-requests) · [Reading the HTTP Runtime comparison](#reading-the-http-runtime-comparison) · [Where Runtime fits](#where-runtime-fits) · [Coverage](#coverage)

## Results at a glance

All 84 timed runs in the original 3.3.1 campaign passed. The client validated 60,305,804 replies and the
highest recorded temperature was 49.05°C with clear throttle flags.

The December 4 npm 3.3.2 update admitted all 18 measured Node.js, Bun and Electron runs. It validated 7,237,551 replies with zero deadletters or connection failures. The measured temperature peaked at 48.50°C. [npm archive identities and setup](../../docs/pi5-benchmark-reproduction-2026-12-03.md#coakka-runtime-33-npm-332-replay).

## Connector 3.3.2 comparison

In `3.3.2`, **3.3** is the Core generation and the final **2** is the
connector revision. Node.js, Bun, Electron, Rust and Tauri all use the
same Core 3.3 build (`16bdd692f`) as their 3.3.1 releases. The 3.3.2
changes are in the connector packages.

The table compares median results for 3.3.2 against 3.3.1 on the 32 B
Native C → app-host Pi 5 workload. A lower p99 means shorter tail latency.

| App-host | C8 throughput | C8 p99 | C64 throughput | C64 p99 |
| --- | ---: | ---: | ---: | ---: |
| [Node.js](benchmark-runs-rpi5.md#nodejs) | +3.40% | −2.84% | +2.55% | +0.55% |
| [Bun](benchmark-runs-rpi5.md#bun) | +5.20% | −4.58% | +6.08% | −2.53% |
| [Electron](benchmark-runs-rpi5.md#electron) | +0.70% | −1.33% | −3.72% | +1.35% |
| [Rust](benchmark-runs-rpi5.md#rust) | +21.85% | −31.25% | +28.54% | −20.85% |
| [Tauri](benchmark-runs-rpi5.md#tauri) | −0.36% | +2.31% | −2.32% | −2.27% |

Node.js, Bun and Rust gained throughput at C8 and C64. Bun and Rust also
lowered p99 at both levels. Electron and Tauri were close to 3.3.1 at
C8 and recorded lower throughput at C64. Tauri 3.3.2 bundles Rust 3.3.2.
Its results cover the Tauri intent dispatcher.

[Node.js, Bun and Electron release notes](../../docs/coakka-runtime/releases/2026-12-04-npm-node-bun-electron-runtime-3.3.2.md) · [Rust release notes](../../docs/coakka-runtime/releases/2026-12-03-rust-runtime-3.3.2-source.md) · [Tauri release notes](../../docs/coakka-runtime/releases/2026-12-04-tauri-runtime-3.3.2-source.md) · [Replay setup and checksums](../../docs/pi5-benchmark-reproduction-2026-12-03.md)

## Start with C8 for small requests

**Start with C8 for latency-sensitive, small request/reply workloads.**
C8 produced a lower median p99 on every receiver in this campaign.
For native C, increasing from C8 to C64 raised throughput by 1.9%,
from 94,882.9 to 96,721.9 round-trips/s, while p99 rose from 0.118 to
0.874 ms. Native C++ gained 3.5% throughput while p99 rose from 0.119 to
0.861 ms. Use C64 to see how the handler and queues behave with more
concurrent work. Measure sustained load with your own handlers and
latency budget before choosing a deployment limit.

## Reading the HTTP Runtime comparison

Both campaigns ran on a Pi 5. The 32 B label describes different
application data, and the two clients perform different timed work.

| | CoAkka Runtime | CoAkka HTTP Runtime |
| --- | --- | --- |
| What 32 B means | Payload of the request and payload of the reply. Each is carried inside a Runtime envelope. | Body of the fixed HTTP 200 response to `GET /fixed`. HTTP request and response headers are additional bytes. |
| What the client drives | 8 or 64 concurrent logical requests using one C11 client runtime with default multiplex. | `h2load` drives 64 persistent HTTP/1.1 connections. |
| Application protocol | Runtime messages over TCP, with named targets and correlated replies. | HTTP/1.1 request and response over TCP for this benchmark. |

The Runtime envelope carries the target and message identity needed to
route application work and match a reply to its pending request. The
client also validates correlation and the reply payload in the timed
round trip. The figures cover those complete paths. Isolating envelope
handling would require an experiment that holds the client, messages and
connection model fixed. [HTTP Runtime results and methodology](../../coakka-http-runtime/benchmark/README.md)

## Where Runtime fits

Use CoAkka Runtime for service-to-service work across processes and
languages. Core routes requests by target, applies bounded admission,
and exposes reply, deadletter and timeout outcomes so applications can
respond to delivery failure and expired wait budgets. Optional monitoring
provides runtime observations when enabled. [Routing and message outcomes](../../docs/coakka-runtime/explanation/runtime-message-and-routing-model.md) · [Runtime monitoring](../../docs/coakka-runtime/operations/runtime-monitoring.md)

HTTP Runtime fits browser-facing frontends and HTTP APIs. A service can
serve HTTP at its edge and use Runtime to reach application peers. Runtime
also supports TLS and mutual TLS in Core for peers across network
boundaries, with explicitly configured certificate trust. This benchmark
used plaintext with monitoring off. See the deployment evidence for
sustained load, failures and security checks. [TLS and mTLS](../../docs/coakka-runtime/reference/tls-and-mtls.md) · [Production evidence](../../docs/coakka-runtime/operations/production-evidence.md)

## Native C

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 94,882.9 | 94,849.9–94,936.6 | 0.118 | 118.2 | 126.2 | 9.47 / 9.47 | 25.80 / 25.80 | 47.40 |
| 64 | 96,721.9 | 92,855.1–99,703.0 | 0.874 | 123.1 | 130.2 | 9.45 / 9.47 | 28.97 / 29.14 | 48.50 |

[Individual C runs](benchmark-runs-rpi5.md#native-c)

## Native C++ host

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 93,604.8 | 93,248.9–94,020.8 | 0.119 | 116.7 | 124.7 | 11.14 / 11.14 | 25.81 / 25.81 | 47.95 |
| 64 | 96,842.9 | 96,783.9–97,018.4 | 0.861 | 120.7 | 129.7 | 11.14 / 11.14 | 28.91 / 29.08 | 48.50 |

[Individual C++ runs](benchmark-runs-rpi5.md#native-c-host)

## Go

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 85,842.2 | 85,624.3–86,559.3 | 0.148 | 124.5 | 115.1 | 21.71 / 24.19 | 25.80 / 25.81 | 48.50 |
| 64 | 85,696.6 | 84,059.3–86,347.0 | 1.044 | 120.0 | 114.0 | 21.42 / 23.42 | 28.97 / 29.12 | 47.95 |

[Individual Go runs](benchmark-runs-rpi5.md#go)

## Node.js

Connector **3.3.2** from npm.

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 56,468.4 | 56,200.6–56,634.8 | 0.274 | 134.7 | 80.1 | 67.73 / 68.33 | 25.80 / 25.81 | 47.95 |
| 64 | 54,171.3 | 53,674.9–54,275.6 | 2.208 | 132.2 | 82.3 | 68.86 / 69.23 | 29.08 / 29.36 | 47.95 |

[Individual Node.js runs](benchmark-runs-rpi5.md#nodejs)

## Bun

Connector **3.3.2** from npm.

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 58,905.4 | 58,527.1–59,531.8 | 0.375 | 135.2 | 84.9 | 70.47 / 71.02 | 25.80 / 25.80 | 47.95 |
| 64 | 57,713.9 | 56,568.5–57,914.1 | 1.692 | 138.5 | 86.5 | 70.72 / 71.33 | 28.95 / 29.19 | 48.50 |

[Individual Bun runs](benchmark-runs-rpi5.md#bun)

## Python

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 72,521.8 | 71,146.6–73,280.7 | 0.181 | 137.7 | 99.6 | 36.58 / 36.59 | 25.80 / 25.81 | 48.50 |
| 64 | 65,815.3 | 65,290.9–68,626.6 | 1.244 | 122.6 | 92.1 | 36.59 / 36.61 | 29.08 / 29.22 | 47.95 |

[Individual Python runs](benchmark-runs-rpi5.md#python)

## JVM

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 80,592.2 | 80,463.5–80,690.6 | 0.204 | 119.7 | 108.5 | 113.53 / 129.20 | 25.81 / 25.81 | 48.50 |
| 64 | 81,864.6 | 79,271.4–82,946.9 | 1.013 | 120.7 | 112.7 | 105.38 / 129.52 | 28.97 / 29.09 | 48.50 |

[Individual JVM runs](benchmark-runs-rpi5.md#jvm)

## C# on .NET

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 82,844.9 | 81,644.1–85,055.4 | 0.213 | 127.1 | 113.0 | 55.36 / 55.42 | 25.81 / 25.81 | 48.50 |
| 64 | 81,325.2 | 80,169.9–82,461.9 | 1.082 | 117.2 | 109.4 | 55.44 / 55.48 | 28.94 / 29.08 | 48.50 |

[Individual C# runs](benchmark-runs-rpi5.md#c-on-net)

## Swift

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 74,319.5 | 74,265.7–81,599.9 | 0.222 | 120.4 | 100.9 | 26.45 / 26.45 | 25.80 / 25.81 | 47.95 |
| 64 | 79,558.0 | 73,521.0–82,153.2 | 1.000 | 119.4 | 108.8 | 26.44 / 26.44 | 29.00 / 29.12 | 47.95 |

[Individual Swift runs](benchmark-runs-rpi5.md#swift)

## Rust

Native C → Rust connector **3.3.2** uses the envelope request/reply API.
Each direction carries 32 B of application payload.

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 84,398.8 | 83,897.1–85,320.8 | 0.132 | 123.9 | 113.5 | 22.81 / 22.83 | 25.81 / 25.81 | 49.05 |
| 64 | 85,112.5 | 80,415.1–85,158.2 | 1.040 | 123.3 | 113.3 | 22.81 / 22.83 | 28.91 / 29.05 | 48.50 |

[Individual Rust runs and historical 3.3.1 results](benchmark-runs-rpi5.md#rust) · [Reproduction fixture](reproduction/README.md)

## Zig

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 92,755.6 | 92,320.2–93,200.4 | 0.121 | 127.7 | 124.0 | 25.86 / 25.88 | 25.78 / 25.80 | 48.50 |
| 64 | 89,995.8 | 89,701.2–90,206.3 | 0.932 | 118.5 | 119.2 | 25.86 / 25.88 | 28.97 / 29.14 | 47.95 |

[Individual Zig runs](benchmark-runs-rpi5.md#zig)

## Mojo

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 93,535.1 | 93,018.0–93,859.2 | 0.121 | 128.6 | 124.9 | 41.53 / 41.53 | 25.81 / 25.81 | 49.05 |
| 64 | 89,801.5 | 86,758.0–91,623.7 | 0.941 | 116.8 | 120.6 | 41.53 / 41.53 | 28.89 / 29.14 | 48.50 |

[Individual Mojo runs](benchmark-runs-rpi5.md#mojo)

## Electron

Connector **3.3.2** from npm.

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 7,251.8 | 7,206.7–7,457.6 | 3.645 | 128.6 | 28.2 | 607.82 / 609.48 | 25.88 / 25.88 | 46.85 |
| 64 | 7,094.8 | 6,869.9–7,219.0 | 13.916 | 127.6 | 27.1 | 602.70 / 609.19 | 28.56 / 28.56 | 47.40 |

[Individual Electron runs](benchmark-runs-rpi5.md#electron)

The Electron service handles a 32 B typed JSON payload through its
main-process intent API.

## Tauri

Native C → Tauri Intents **3.3.2** exercises the trusted application
dispatcher. Each envelope carries a 32 B serialized JSON string per
direction. The nested Rust connector is 3.3.2.

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 54,944.8 | 53,605.0–56,749.2 | 0.266 | 133.2 | 139.1 | 197.66 / 197.73 | 25.91 / 25.91 | 49.60 |
| 64 | 46,633.3 | 46,071.9–46,986.4 | 2.196 | 87.8 | 105.9 | 197.67 / 197.72 | 29.80 / 30.42 | 47.40 |

[Individual Tauri runs and historical 3.3.1 results](benchmark-runs-rpi5.md#tauri) · [Reproduction fixture](reproduction/README.md)

There is still room to profile the dispatcher and its JSON projection.
The desktop WebView's interactive request-generation path has a different workload.

## Coverage

These figures describe one small-message request/reply workload on a Pi 5.
The Android AAR requires an Android process, so this Linux Pi campaign has
no Android row. See the [measurement scope](benchmark-rpi5.md#workload-and-cpu-budgets)
for the connection model and desktop payload details.

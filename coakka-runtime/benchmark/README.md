# CoAkka Runtime on Raspberry Pi 5

[Methodology](benchmark-rpi5.md) · [Individual runs](benchmark-runs-rpi5.md) · [Replay on Pi 5](reproduction/README.md)

Core and native SDK **3.4** (`2af7d7bbf`). The C11 generator drives each receiver over TCP loopback with the default multiplex strategy. Each direction carries a **32 B payload** inside a Runtime envelope. C8 and C16 mean 8 and 16 concurrent logical requests. The client uses CPUs 2–3 and the server uses CPUs 0–1.

Core supports opt-in `io_uring` on Linux. **Core `io_uring` was off for every run below.** The Pi 5 fan stayed at maximum, state 4/4.

## Contents

[Native C](#native-c) · [Native C++ host](#native-c-host) · [Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python) · [JVM](#jvm) · [C# on .NET](#c-on-net) · [Swift](#swift) · [Rust](#rust) · [Zig](#zig) · [Mojo](#mojo) · [Electron](#electron) · [Tauri](#tauri)

## Results at a glance

In the original comparison, 84 timed runs across 14 receivers passed with 61,503,113 validated replies, zero deadletters and zero connection failures. The highest admitted temperature was 49.60°C. Every admitted run reported `throttled=0x0`.

The separate [Rust measurement](#rust) adds four runs on Core 3.4 with
3,373,739 validated replies. These runs are outside the original totals.

## Start with C8 for small requests

Use C8 as the starting point for latency-sensitive, small request/reply work. Measure C16 with your own handler and latency budget when increasing concurrency. The tables include tail latency and the CPU budget at each level.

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

Native C → Native C using Core 3.4 C ABI.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 93,821.4 | 93,425.3–94,052.1 | 93,766.3 | 0.120 | 115.6 | 125.8 | 9.45 / 9.47 | 25.80 / 25.81 | 47.40 |
| C16 | 95,731.4 | 92,022.2–95,838.8 | 94,530.8 | 0.272 | 116.6 | 128.1 | 9.45 / 9.47 | 26.19 / 26.19 | 49.05 |

[Individual Native C runs](benchmark-runs-rpi5.md#native-c)

## Native C++ host

Native C → Native C++ host using Core 3.4 C ABI.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 93,660.6 | 93,315.3–94,652.2 | 93,876.0 | 0.119 | 116.4 | 125.9 | 11.12 / 11.12 | 25.80 / 25.81 | 49.60 |
| C16 | 95,209.1 | 94,104.7–97,080.9 | 95,464.9 | 0.281 | 119.0 | 129.3 | 11.12 / 11.12 | 26.20 / 26.20 | 49.60 |

[Individual Native C++ host runs](benchmark-runs-rpi5.md#native-c-host)

## Go

Native C → Go using `proxy/github.com/phuong-tran/coakka-runtime-go/v3/@v/v3.4.1.zip`.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 86,502.7 | 82,456.6–86,772.0 | 85,243.8 | 0.148 | 127.3 | 116.5 | 23.45 / 24.72 | 25.81 / 25.81 | 49.60 |
| C16 | 84,220.1 | 83,524.7–85,238.2 | 84,327.7 | 0.307 | 120.3 | 114.3 | 21.56 / 22.23 | 26.19 / 26.19 | 49.60 |

[Individual Go runs](benchmark-runs-rpi5.md#go)

## Node.js

Native C → Node.js using `coakka-runtime-node-3.4.1.tgz`.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 56,264.6 | 55,977.1–56,269.9 | 56,170.5 | 0.276 | 136.3 | 80.4 | 66.45 / 68.28 | 25.80 / 25.80 | 49.60 |
| C16 | 55,543.7 | 55,171.6–56,069.4 | 55,594.9 | 0.532 | 134.0 | 80.5 | 66.34 / 69.47 | 26.20 / 26.20 | 49.60 |

[Individual Node.js runs](benchmark-runs-rpi5.md#nodejs)

## Bun

Native C → Bun using `coakka-runtime-bun-3.4.1.tgz`.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 58,049.5 | 57,933.7–58,585.4 | 58,189.5 | 0.383 | 136.2 | 83.1 | 70.41 / 71.09 | 25.80 / 25.81 | 49.60 |
| C16 | 57,782.7 | 57,634.5–58,159.2 | 57,858.8 | 0.754 | 138.1 | 83.3 | 70.47 / 71.11 | 26.19 / 26.20 | 49.60 |

[Individual Bun runs](benchmark-runs-rpi5.md#bun)

## Python

Native C → Python using `coakka_v2_connector-3.4.1-cp311-abi3-manylinux_2_36_aarch64.whl`.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 70,147.5 | 69,128.7–70,521.6 | 69,932.6 | 0.208 | 135.2 | 98.9 | 36.06 / 36.06 | 25.80 / 25.80 | 49.05 |
| C16 | 68,975.3 | 68,808.3–70,365.1 | 69,382.9 | 0.362 | 127.8 | 96.6 | 36.06 / 36.06 | 26.20 / 26.20 | 49.05 |

[Individual Python runs](benchmark-runs-rpi5.md#python)

## JVM

Native C → JVM using `runtime-3.4.1.jar`.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 81,191.2 | 81,016.2–81,505.2 | 81,237.5 | 0.205 | 122.1 | 110.6 | 113.52 / 130.64 | 25.80 / 25.81 | 49.60 |
| C16 | 82,775.0 | 81,982.1–82,859.7 | 82,538.9 | 0.325 | 120.4 | 112.2 | 106.88 / 115.44 | 26.20 / 26.20 | 49.60 |

[Individual JVM runs](benchmark-runs-rpi5.md#jvm)

## C# on .NET

Native C → C# on .NET using `coakka.runtime.3.4.1.nupkg`.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 80,476.5 | 79,697.8–81,449.9 | 80,541.4 | 0.215 | 121.6 | 110.1 | 55.38 / 55.41 | 25.80 / 25.81 | 49.60 |
| C16 | 83,114.4 | 82,769.6–83,491.3 | 83,125.1 | 0.344 | 120.6 | 111.1 | 55.56 / 57.28 | 26.19 / 26.20 | 49.60 |

[Individual C# on .NET runs](benchmark-runs-rpi5.md#c-on-net)

## Swift

Native C → Swift using `coakka-runtime-swift v3.4.1 at 90a5d591a959d9d4fcdbff8e4f7887a181d52043, Package.resolved`.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 82,736.9 | 82,098.5–82,979.4 | 82,605.0 | 0.197 | 123.3 | 111.2 | 26.53 / 26.53 | 25.81 / 25.81 | 49.60 |
| C16 | 82,024.3 | 75,990.2–82,565.6 | 80,193.4 | 0.321 | 115.3 | 110.1 | 26.53 / 26.55 | 26.19 / 26.20 | 49.60 |

[Individual Swift runs](benchmark-runs-rpi5.md#swift)

## Rust

### Native C → Rust on Core 3.4

The December 26, 2026 series used a pre-release **3.4.1 crate**. Both C8
and C16 had higher pooled throughput than the 3.4.2 recheck on the same
Core library. Each row includes both runs at that concurrency.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 84,217.5 | 83,610.4–84,824.6 | 84,217.5 | 0.141 | 125.4 | 112.9 | 22.80 / 22.80 | 25.81 / 25.81 | 44.10 |
| C16 | 84,465.6 | 82,518.1–86,413.0 | 84,465.6 | 0.297 | 125.3 | 114.7 | 22.80 / 22.80 | 26.20 / 26.20 | 44.65 |

[Individual runs and measured crate](benchmark-runs-rpi5.md#rust) · [Selection method](benchmark-rpi5.md#rust) · [Rust 3.4.2 on crates.io](https://crates.io/crates/coakka-runtime-rust/3.4.2)

### Original three-pair comparison

Native C → Rust using `coakka-runtime-rs-3.4.1.tar.gz` (locked source candidate).
The [replay manifest](reproduction/apps/extended/rust/input.json) identifies the measured archive.
The [crates.io package](https://crates.io/crates/coakka-runtime-rust/3.4.1)
shares the version number and has a separate distribution and checksum.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 82,735.4 | 82,722.0–83,825.9 | 83,094.4 | 0.135 | 123.4 | 112.6 | 22.83 / 22.83 | 25.81 / 25.81 | 49.60 |
| C16 | 83,578.5 | 80,695.1–84,817.9 | 83,030.5 | 0.301 | 121.4 | 114.2 | 22.80 / 22.83 | 26.20 / 26.20 | 49.05 |

[Original Rust runs](benchmark-runs-rpi5.md#original-three-pair-comparison)

## Zig

Native C → Zig using `coakka-runtime-zig-3.4.1-source.tar.gz` (locked source candidate).

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 92,424.0 | 92,423.9–92,970.3 | 92,606.1 | 0.124 | 126.7 | 125.0 | 25.78 / 25.78 | 25.81 / 25.81 | 49.60 |
| C16 | 92,159.6 | 86,853.9–92,484.5 | 90,499.3 | 0.286 | 121.6 | 122.7 | 25.77 / 25.78 | 26.20 / 26.20 | 49.60 |

[Individual Zig runs](benchmark-runs-rpi5.md#zig)

## Mojo

Native C → Mojo using `coakka-runtime-mojo-3.4.1-source.tar.gz` (locked source candidate).

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 92,695.8 | 92,413.6–93,702.8 | 92,937.4 | 0.126 | 130.5 | 126.9 | 41.33 / 41.34 | 25.81 / 25.81 | 49.60 |
| C16 | 88,098.9 | 87,701.2–89,190.5 | 88,330.2 | 0.294 | 113.6 | 118.7 | 41.33 / 41.33 | 26.20 / 26.20 | 49.60 |

[Individual Mojo runs](benchmark-runs-rpi5.md#mojo)

## Electron

Native C → Electron using `coakka-runtime-electron-3.4.1.tgz`.

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 7,006.7 | 6,831.2–7,309.5 | 7,049.1 | 3.672 | 127.6 | 25.2 | 607.81 / 609.89 | 25.89 / 25.89 | 47.95 |
| C16 | 7,056.0 | 7,032.9–7,110.2 | 7,066.4 | 6.494 | 127.4 | 24.5 | 607.75 / 609.09 | 26.30 / 26.30 | 47.40 |

[Individual Electron runs](benchmark-runs-rpi5.md#electron)

## Tauri

Native C → Tauri using `coakka-runtime-tauri-intents-3.4.1-source.tar.gz` (locked source candidate).

| Concurrency | Median round-trips/s | Range round-trips/s | Pooled round-trips/s | Median p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8 | 54,736.4 | 53,533.6–55,335.1 | 54,535.0 | 0.273 | 130.8 | 138.6 | 197.88 / 197.94 | 25.89 / 25.91 | 49.60 |
| C16 | 46,114.3 | 45,174.8–47,687.5 | 46,325.5 | 0.567 | 74.9 | 94.0 | 197.83 / 197.88 | 26.27 / 26.28 | 47.40 |

[Individual Tauri runs](benchmark-runs-rpi5.md#tauri)

## Coverage

The measured workload is small-message TCP request/reply between separate processes on one Pi 5. The Android AAR runs in an Android process. The [measurement scope](benchmark-rpi5.md#workload-and-cpu-budgets) describes the desktop payloads and the CPU budgets.

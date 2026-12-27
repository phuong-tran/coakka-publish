# Raspberry Pi 5 Benchmark Methodology

[Benchmark overview](README.md) · [Individual runs](benchmark-runs-rpi5.md) · [Replay from the locked SDK](reproduction/README.md)

## Artifact scope

| Input | Recorded value |
| --- | --- |
| Core and native SDK | 3.4, ABI 1, source `2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| Native SDK archive SHA-256 | `79e06520d250fb234ee3d8dc6413b65d10649dddf54840b55e13045a15395d0a` |
| Loaded Linux arm64 Core SHA-256 | `4f428b1dcae65c789cd0af46b9c953e405b0073230aa782811b4f9685b70096e` |
| Connector releases | See each receiver in the [benchmark overview](README.md) and [individual runs](benchmark-runs-rpi5.md) |
| C load generator SHA-256 | `531c32692fccabd0285d69e3087de1e971556890a43f532db64d1ae344f692d4` |
| Native build | clang 19.1.7, C11 client and C receiver, C++20 receiver, `-O3 -DNDEBUG` |

The C and C++ services are separate host processes using the same
published C ABI. Each connector service uses its application-facing
API. The controller verifies the loaded module or executable as applicable
and checks the mapped Core library against its release digest before
starting timed load.

## Machine record

| Field | Recorded value |
| --- | --- |
| Board | Physical Raspberry Pi 5 Model B Rev 1.1 |
| Architecture and kernel | Linux arm64, `6.18.50+rpt-rpi-2712` |
| OS-visible RAM | 16,607,536 KiB |
| Cooling | Fan at maximum, state 4/4 |
| Governor | Performance during warm-up and timed work. The original setting is restored afterward. |
| Service CPU affinity | CPUs 0–1 |
| Client CPU affinity | CPUs 2–3 |

## Workload and CPU budgets

The client sends a request to an echo service and waits for its matching
reply. Both payloads are 32 bytes. Runtime carries each payload inside a
full request or reply envelope. The client validates correlation and
returned payload bytes as part of each round trip.

One client runtime uses Core's default multiplex over real plaintext
IPv4 TCP on `127.0.0.1`. The client and listener share an isolated Linux
network namespace with loopback enabled. Monitoring and the optional
reply buffer cache are off. Core supports opt-in `io_uring` on Linux.
Core `io_uring` is off in this campaign. C8
and C16 allow 8 and 16 concurrent logical requests respectively.

| Receiver profile | Payload and application path |
| --- | --- |
| Native C, Native C++ and language connectors | Opaque 32-byte payload in each direction |
| Electron | 32-byte serialized JSON object through the main-process intent handler |
| Tauri | 32-byte serialized JSON string in each direction through the application’s Runtime intent dispatcher |

## Warm-up and cooldown

Each receiver in the original comparison runs three pairs in this order. The [separate Rust measurement](#rust) uses the first two pairs.

| Pair | First run | Second run |
| ---: | --- | --- |
| 1 | C8 | C16 |
| 2 | C16 | C8 |
| 3 | C8 | C16 |

Every run starts a fresh server. The controller waits at least six seconds
and requires three consecutive idle readings at or below the cohort's
cooldown ceiling, with busiest-CPU activity under 5%. The default ceiling
is 46°C. The individual runs record any lower ceiling used for a cohort.
The client performs a five-second serial warm-up. It submits new requests
for ten seconds and drains the outstanding requests before ending the
timed window.

### Temperature admission

The Raspberry Pi 5 must be below 50°C immediately before measurement.
A sample above 50°C during measurement or at the immediate post-run
reading excludes the turn. Exactly 50°C is eligible at either of those
points. The receipt records the temperature before measurement, the
measured peak and the immediate post-run reading separately. Require
`throttled=0x0` and keep the colder cooldown ceiling for repeatability.

## Metrics and accounting

| Metric | Reporting rule |
| --- | --- |
| Throughput | Valid replies divided by the elapsed timed window, including drain. Report the median and range of the three runs for each concurrency. |
| Latency | Client-observed round-trip p50 and p99 per run. The overview uses the median of the three p99 observations. |
| CPU | User and system CPU time during the timed window, reported separately by endpoint. 100% represents one CPU. |
| RSS | Samples taken every 100 ms during measurement. Report steady RSS as the median sample within each run and the maximum sampled RSS as the peak. The overview uses the median of the three steady values and the highest peak for each endpoint. |
| Temperature | Report the start, measured peak and immediate post-run readings for each run. The overview shows the highest measured peak across the three runs. |
| Terminal accounting | Each timed submission must produce one validated reply. A deadletter, connection failure or unreconciled count fails admission. |

Desktop RSS sums the owned process tree and may count shared pages more
than once. Peak RSS is a sampled value. The campaign records p50 and p99
and does not collect idle or post-load recovery RSS.

## Rust

The [December 26 measurement](benchmark-runs-rpi5.md#rust) uses the same
native C generator, loaded Core 3.4 library, CPU split and 32-byte payload
in each direction as the original comparison. The Rust package and the
number of runs differ. After cooling to 42°C or below before each run, we
measured C8, C16, C16 and C8 in order. Each timed window follows a five-second
warm-up and includes the drain after ten seconds of submissions.

For each concurrency, divide total validated replies by total elapsed
seconds. We compared that rate with the complete 3.4.2 series, including
the extra C8 run, and retained the series with higher pooled throughput.
This favors higher results. All metrics in the selected row come from
the same two runs. We report the median p99, CPU and steady RSS, and the
highest sampled RSS and measured temperature. The comparison cannot isolate
the effect of the connector revision.

The [Rust replay commands](reproduction/README.md#run-rust-zig-mojo-electron-or-tauri)
target the [original three-pair comparison](benchmark-runs-rpi5.md#original-three-pair-comparison).
The two-pair measurement used the same [receiver source](reproduction/apps/extended/rust/main.rs)
with a pre-release crate unavailable on crates.io. The replay archive and
the registry packages have different checksums, so they cannot reproduce
those exact inputs.

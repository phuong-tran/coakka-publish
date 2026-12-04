# Raspberry Pi 5 Benchmark Methodology

[Benchmark overview](README.md) · [Individual runs](benchmark-runs-rpi5.md) · [Replay from the published SDK](reproduction/README.md)

## Artifact scope

| Input | Recorded value |
| --- | --- |
| Core and native SDK | 3.3, source `16bdd692faf918d1a959c073ad20318392659f4b` |
| Native SDK archive SHA-256 | `5d0f27c564ab92f09ef2c3ffb551fb4295f4ed74771fec1cced29bf5e524f504` |
| Loaded Linux arm64 Core SHA-256 | `caee625657621a0735f351b80eed993c59b668f330bfc775e1898986111aeb6d` |
| Connector releases | See each receiver in the [benchmark overview](README.md) and [individual runs](benchmark-runs-rpi5.md) |
| Original campaign C load generator SHA-256 | `872b908d1a9e7c8f6aa7bbbf7c649ec0449be90896a5d6045bc578f537d623c4` |
| Native build | clang 19.1.7, C11 client and C receiver, C++20 receiver, `-O3 -DNDEBUG` |

The C and C++ services are separate host processes using the same
published C ABI. Each connector service uses its application-facing
API. The controller verifies the loaded module or executable as applicable
and checks the mapped Core library against its release digest before
starting timed load.
The [npm 3.3.2 replay](../../docs/pi5-benchmark-reproduction-2026-12-03.md#coakka-runtime-33-npm-332-replay)
records its separately built C generator and verified package hashes.

## Machine record

| Field | Recorded value |
| --- | --- |
| Board | Physical Raspberry Pi 5 Model B Rev 1.1 |
| Architecture and kernel | Linux arm64, `6.18.50+rpt-rpi-2712` |
| OS-visible RAM | 16,607,536 KiB |
| Cooling | Fan state 4 |
| Governor | Performance during the campaign, restored afterward |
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
reply buffer cache are off. C8 and C64 set the number of concurrent
logical requests. The HTTP Runtime comparison uses 64 persistent
HTTP connections, a separate transport profile.

| Receiver profile | Payload and application path |
| --- | --- |
| Native C, Native C++ and language connectors | Opaque 32-byte payload in each direction |
| Electron | 32-byte serialized JSON object through the main-process intent handler |
| Tauri | 32-byte serialized JSON string in each direction through the application’s Runtime intent dispatcher |

## Warm-up and cooldown

Each receiver runs three pairs in this order.

| Pair | First run | Second run |
| ---: | --- | --- |
| 1 | C8 | C64 |
| 2 | C64 | C8 |
| 3 | C8 | C64 |

Every run starts a fresh server. The controller waits at least six seconds
and requires three consecutive idle readings at or below 42°C, with
busiest-CPU activity under 5%. The client performs a five-second serial
warm-up. It submits new requests for ten seconds and drains the outstanding
requests before ending the timed window.

### Temperature admission for new runs

The Raspberry Pi 5 must be below 50°C immediately before measurement.
A sample above 50°C during measurement or at the immediate post-run
reading excludes the turn. Exactly 50°C is eligible at either of those
points. The receipt records the temperature before measurement, the
measured peak and the immediate post-run reading separately. Require
`throttled=0x0` and keep the colder cooldown ceiling for repeatability.

[Pi setup and run guide](../../docs/pi5-benchmark-quickstart.md) ·
[Recheck results under the 50°C rule](../../docs/pi5-benchmark-reproduction-2026-12-03.md#isolated-temperature-rechecks)

## Metrics and accounting

| Metric | Reporting rule |
| --- | --- |
| Throughput | Valid replies divided by the elapsed timed window, including drain. Report the median and range of the three runs for each concurrency. |
| Latency | Client-observed round-trip p50 and p99 per run. The overview uses the median of the three p99 observations. |
| CPU | User and system CPU time during the timed window, reported separately by endpoint. 100% represents one CPU. |
| RSS | Samples taken every 100 ms during measurement. Report steady RSS as the median sample within each run and the maximum sampled RSS as the peak. The overview uses the median of the three steady values and the highest peak for each endpoint. |
| Temperature | Report the start, measured peak and immediate post-run readings for each new run. The overview shows the highest measured peak across the three runs. |
| Terminal accounting | Each timed submission must produce one validated reply. A deadletter, connection failure or unreconciled count fails admission. |

Desktop RSS sums the owned process tree and may count shared pages more
than once. Peak RSS is a sampled value. The campaign records p50 and p99
and does not collect idle or post-load recovery RSS.

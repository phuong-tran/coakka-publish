# CoAkka Runtime on Raspberry Pi 5

[Methodology](benchmark-rpi5.md) · [Individual runs](benchmark-runs-rpi5.md)

Core and native SDK **3.3** (`16bdd692f`). Connector releases **3.3.1**.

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

[Coverage](#coverage)

## Results at a glance

All 84 timed runs passed. The client validated 60,305,804 replies and the
highest recorded temperature was 49.05°C with clear throttle flags.
C64 increased median throughput by 1.9% for C and 3.5% for C++. Median
p99 increased for every receiver.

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

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 54,610.9 | 54,516.4–55,089.5 | 0.282 | 138.0 | 81.9 | 67.33 / 68.48 | 25.80 / 25.80 | 48.50 |
| 64 | 52,825.1 | 52,255.8–52,970.0 | 2.196 | 133.3 | 82.0 | 66.66 / 68.44 | 29.11 / 29.28 | 47.95 |

[Individual Node.js runs](benchmark-runs-rpi5.md#nodejs)

## Bun

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 55,994.1 | 55,579.0–56,294.8 | 0.393 | 139.4 | 83.9 | 70.16 / 70.69 | 25.81 / 25.81 | 48.50 |
| 64 | 54,407.6 | 54,381.2–54,485.7 | 1.736 | 137.0 | 83.3 | 70.22 / 70.84 | 29.09 / 29.30 | 48.50 |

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

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 69,262.8 | 67,378.2–70,058.0 | 0.192 | 116.8 | 133.7 | 22.89 / 22.91 | 25.89 / 25.89 | 48.50 |
| 64 | 66,216.7 | 65,333.3–68,327.6 | 1.314 | 111.0 | 133.4 | 22.89 / 22.89 | 28.42 / 28.80 | 49.05 |

[Individual Rust runs](benchmark-runs-rpi5.md#rust)

The Rust service uses the connector's envelope request/reply API. The
gap to the native C result gives a starting point for profiling the Rust
connector. These results leave the source and size of any gain open.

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

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 7,201.2 | 7,158.6–7,216.6 | 3.694 | 127.3 | 26.4 | 602.59 / 604.83 | 25.88 / 25.89 | 46.30 |
| 64 | 7,369.1 | 7,350.2–7,388.8 | 13.731 | 129.3 | 27.4 | 607.70 / 610.39 | 28.56 / 28.56 | 46.30 |

[Individual Electron runs](benchmark-runs-rpi5.md#electron)

The Electron service handles a 32 B typed JSON payload through its
main-process intent API.

## Tauri

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 55,144.5 | 54,630.1–55,856.8 | 0.260 | 131.9 | 139.1 | 198.12 / 198.14 | 25.91 / 25.91 | 49.05 |
| 64 | 47,739.2 | 46,883.8–48,416.9 | 2.247 | 92.1 | 108.6 | 198.11 / 198.20 | 29.84 / 30.36 | 47.95 |

[Individual Tauri runs](benchmark-runs-rpi5.md#tauri)

The Tauri service handles a 32 B typed JSON payload through the one-intent
WebView path. Tauri uses the Rust connector, so improvements there may
also benefit Tauri. Profiling the Rust path and the WebView IPC and JSON
work will show where Tauri has room to improve.

## Coverage

These figures describe one small-message request/reply workload on a Pi 5.
The Android AAR requires an Android process, so this Linux Pi campaign has
no Android row. See the [measurement scope](benchmark-rpi5.md#workload-and-cpu-budgets)
for the connection model and desktop payload details.

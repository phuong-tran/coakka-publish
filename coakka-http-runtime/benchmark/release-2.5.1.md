# CoAkka HTTP Runtime 2.5.1 on Raspberry Pi 5

Release confirmation for native SDK 2.5.0 and connectors 2.5.1.

[Individual runs](benchmark-runs-rpi5.md) · [Evidence](evidence-rpi5.md)

## Contents

[C](#native-c) · [C++](#native-c-host) · [Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python) · [JVM](#jvm) · [C#](#c-on-net) · [Swift](#swift)

## Native C

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Native C | 155,325.3 | 153,991.7–155,785.0 | 0.655 | 194.5 | 132.7 | 18.56 / 18.56 / 18.56 / 18.56 | 41.30 / 50.55 | 45.75 |

## Native C++ host

| Fixture | Req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Native C++ (latest run) | 155,001.0 | — | 0.647 | 194.4 | 132.8 | 20.06 / 20.06 / 20.06 / 20.06 | 41.05 / 50.05 | 41.90 |
| Native C++ (five-run median) | 154,607.7 | 149,217.6–155,332.3 | 0.645 | 194.6 | 132.9 | 20.06 / 20.06 / 20.06 / 20.06 | 41.05 / 50.55 | 45.20 |

[Latest C++ measurement](evidence-rpi5.md#latest-c-measurement) · [Replay one run](reproduction/README.md#replay-one-c-run)

## Go

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Go | 92,079.7 | 92,063.7–92,483.6 | 1.090 | 145.4 | 92.9 | 35.67 / 25.59 / 26.09 / 26.02 | 29.55 / 46.59 | 43.55 |

## Node.js

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 85,841.6 | 85,232.9–87,280.9 | 1.164 | 192.0 | 80.5 | 62.98 / 73.00 / 74.53 / 74.48 | 28.09 / 44.59 | 44.10 |

## Bun

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 82,084.8 | 79,202.3–82,787.4 | 1.949 | 186.5 | 79.4 | 52.50 / 72.09 / 74.27 / 59.27 | 27.34 / 43.09 | 45.20 |

## Python

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Python | 72,023.0 | 71,012.8–72,454.9 | 1.207 | 179.5 | 75.9 | 50.42 / 50.42 / 50.44 / 50.42 | 25.55 / 39.05 | 45.20 |

## JVM

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka JVM | 82,491.3 | 81,702.5–83,271.0 | 0.820 | 117.0 | 80.5 | 90.98 / 242.33 / 245.61 / 244.92 | 27.34 / 43.05 | 45.20 |

## C# on .NET

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka C# | 93,938.9 | 92,677.6–93,982.5 | 0.784 | 133.4 | 94.1 | 52.81 / 61.41 / 61.83 / 61.41 | 29.55 / 47.05 | 44.65 |

## Swift

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Swift | 96,089.0 | 94,677.1–96,721.6 | 0.823 | 158.1 | 92.8 | 30.91 / 30.91 / 30.91 / 30.91 | 30.05 / 48.09 | 44.10 |

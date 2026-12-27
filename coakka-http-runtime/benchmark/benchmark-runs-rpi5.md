# CoAkka HTTP Runtime on Raspberry Pi 5 — individual runs

## Contents

- Release confirmation · [C](#native-c-release-confirmation) · [C++](#native-c-host-release-confirmation) · [Go](#go-release-confirmation) · [Node.js](#nodejs-release-confirmation) · [Bun](#bun-release-confirmation) · [Python](#python-release-confirmation) · [JVM](#jvm-release-confirmation) · [C#](#c-on-net-release-confirmation) · [Swift](#swift-release-confirmation)
- [Native h2load → Rust](#rust)
- Framework comparison · [C#](#c-on-net-framework-comparison) · [Swift](#swift-framework-comparison)
- [JVM](#jvm-framework-comparison) · [Go, Node.js, Bun and Python](#go-nodejs-bun-and-python-framework-comparison) · [Bun.serve](#bunserve-paired-comparison)

## Release confirmation

### Native C release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Native C | 155,325.3 | 153,991.7–155,785.0 | 0.655 | 194.5 | 132.7 | 18.56 / 18.56 / 18.56 / 18.56 | 41.30 / 50.55 | 45.75 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Native C | 01-native-c-1 | 5 | 155,325.3 | 0.655 | 19.64 | 40.25 / 43.55 | Admitted | 194.5 | 132.8 | 18.56 / 18.56 | 41.30 / 50.05 |
| Native C | 02-native-c-1 | 5 | 154,423.9 | 0.644 | 19.63 | 39.70 / 45.20 | Admitted | 194.4 | 132.2 | 18.56 / 18.56 | 40.84 / 50.09 |
| Native C | 03-native-c-1 | 5 | 155,785.0 | 0.640 | 19.66 | 40.80 / 44.65 | Admitted | 194.7 | 133.3 | 18.56 / 18.56 | 41.30 / 50.55 |
| Native C | 04-native-c-1 | 5 | 153,991.7 | 0.648 | 19.64 | 41.35 / 45.20 | Admitted | 194.6 | 132.3 | 18.56 / 18.56 | 40.80 / 50.05 |
| Native C | 05-native-c-1 | 5 | 155,565.0 | 0.641 | 19.62 | 41.90 / 45.75 | Admitted | 194.3 | 132.7 | 18.55 / 18.55 | 41.30 / 50.05 |

### Native C++ host release confirmation

| Fixture | Req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Native C++ (latest run) | 155,001.0 | — | 0.647 | 194.4 | 132.8 | 20.06 / 20.06 / 20.06 / 20.06 | 41.05 / 50.05 | 41.90 |
| Native C++ (five-run median) | 154,607.7 | 149,217.6–155,332.3 | 0.645 | 194.6 | 132.9 | 20.06 / 20.06 / 20.06 / 20.06 | 41.05 / 50.55 | 45.20 |

[Latest C++ measurement](evidence-rpi5.md#latest-c-measurement) · [Replay one run](reproduction/README.md#replay-one-c-run)

#### Individual runs in the five-run series

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Native C++ | 01-native-cpp-1 | 5 | 155,332.3 | 0.645 | 19.64 | 42.45 / 44.65 | Admitted | 194.5 | 133.5 | 20.06 / 20.06 | 41.30 / 50.05 |
| Native C++ | 02-native-cpp-1 | 5 | 154,537.5 | 0.646 | 19.63 | 42.45 / 45.20 | Admitted | 194.4 | 132.9 | 20.06 / 20.06 | 41.05 / 50.05 |
| Native C++ | 03-native-cpp-1 | 5 | 149,217.6 | 0.669 | 19.64 | 41.90 / 44.65 | Admitted | 194.6 | 129.5 | 20.06 / 20.06 | 39.84 / 50.09 |
| Native C++ | 04-native-cpp-1 | 5 | 154,607.7 | 0.645 | 19.65 | 41.35 / 45.20 | Admitted | 194.6 | 132.7 | 20.05 / 20.05 | 40.80 / 50.05 |
| Native C++ | 05-native-cpp-1 | 5 | 154,676.1 | 0.646 | 19.66 | 43.00 / 45.20 | Admitted | 194.7 | 133.0 | 20.06 / 20.06 | 41.05 / 50.55 |

### Go release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Go | 92,079.7 | 92,063.7–92,483.6 | 1.090 | 145.4 | 92.9 | 35.67 / 25.59 / 26.09 / 26.02 | 29.55 / 46.59 | 43.55 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Go | 01-go-coakka-1 | 5 | 92,063.7 | 1.162 | 14.56 | 39.70 / 43.55 | Admitted | 144.3 | 92.1 | 25.59 / 26.09 | 29.30 / 46.55 |
| CoAkka Go | 02-go-coakka-1 | 5 | 92,483.6 | 1.103 | 14.72 | 41.90 / 43.00 | Admitted | 145.9 | 92.9 | 25.53 / 26.03 | 29.59 / 46.59 |
| CoAkka Go | 03-go-coakka-1 | 5 | 92,079.7 | 1.090 | 14.67 | 39.70 / 43.00 | Admitted | 145.4 | 93.1 | 26.02 / 26.06 | 29.55 / 46.55 |

### Node.js release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 85,841.6 | 85,232.9–87,280.9 | 1.164 | 192.0 | 80.5 | 62.98 / 73.00 / 74.53 / 74.48 | 28.09 / 44.59 | 44.10 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Node.js | 01-node-coakka-1 | 5 | 85,841.6 | 1.164 | 19.37 | 39.70 / 43.00 | Admitted | 191.8 | 79.7 | 72.98 / 72.98 | 28.09 / 44.59 |
| CoAkka Node.js | 02-node-coakka-1 | 5 | 86,592.2 | 1.003 | 19.48 | 41.35 / 44.10 | Admitted | 193.0 | 80.1 | 74.53 / 74.53 | 28.09 / 44.59 |
| CoAkka Node.js | 03-node-coakka-1 | 5 | 85,232.9 | 1.080 | 19.28 | 41.35 / 44.10 | Admitted | 191.0 | 82.1 | 73.00 / 73.00 | 28.05 / 44.05 |
| CoAkka Node.js | 04-node-coakka-1 | 5 | 85,532.1 | 1.113 | 19.38 | 42.45 / 44.10 | Admitted | 192.0 | 80.5 | 72.45 / 72.45 | 28.09 / 44.59 |
| CoAkka Node.js | 05-node-coakka-1 | 5 | 87,280.9 | 1.096 | 19.52 | 41.35 / 44.10 | Admitted | 193.4 | 81.8 | 73.48 / 73.48 | 28.55 / 44.55 |

### Bun release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 82,084.8 | 79,202.3–82,787.4 | 1.949 | 186.5 | 79.4 | 52.50 / 72.09 / 74.27 / 59.27 | 27.34 / 43.09 | 45.20 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Bun | 01-bun-coakka-1 | 5 | 82,084.8 | 1.949 | 18.92 | 41.35 / 43.00 | Admitted | 187.4 | 80.6 | 73.19 / 74.27 | 27.59 / 43.09 |
| CoAkka Bun | 02-bun-coakka-1 | 5 | 79,202.3 | 1.956 | 18.31 | 40.25 / 43.00 | Admitted | 181.4 | 78.4 | 72.09 / 72.89 | 26.80 / 41.55 |
| CoAkka Bun | 03-bun-coakka-1 | 5 | 79,357.1 | 1.977 | 18.58 | 40.80 / 42.45 | Admitted | 184.1 | 78.5 | 72.31 / 73.53 | 26.84 / 41.59 |
| CoAkka Bun | 04-bun-coakka-1 | 5 | 82,149.7 | 1.946 | 18.83 | 40.80 / 45.20 | Admitted | 186.5 | 79.6 | 71.81 / 71.81 | 27.34 / 42.59 |
| CoAkka Bun | 05-bun-coakka-1 | 5 | 82,787.4 | 1.934 | 18.94 | 41.90 / 44.10 | Admitted | 187.7 | 79.4 | 71.20 / 72.77 | 27.55 / 43.05 |

### Python release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Python | 72,023.0 | 71,012.8–72,454.9 | 1.207 | 179.5 | 75.9 | 50.42 / 50.42 / 50.44 / 50.42 | 25.55 / 39.05 | 45.20 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Python | 01-python-coakka-1 | 5 | 72,019.0 | 1.257 | 18.09 | 41.35 / 43.55 | Admitted | 179.5 | 75.7 | 50.42 / 50.42 | 25.55 / 39.05 |
| CoAkka Python | 02-python-coakka-1 | 5 | 72,076.6 | 1.212 | 18.16 | 41.90 / 45.20 | Admitted | 180.2 | 75.9 | 50.44 / 50.44 | 25.55 / 39.05 |
| CoAkka Python | 03-python-coakka-1 | 5 | 72,454.9 | 1.198 | 18.16 | 41.90 / 44.10 | Admitted | 180.2 | 76.4 | 50.44 / 50.44 | 25.55 / 39.05 |
| CoAkka Python | 04-python-coakka-1 | 5 | 72,023.0 | 1.207 | 17.98 | 42.45 / 44.10 | Admitted | 178.4 | 75.9 | 50.42 / 50.42 | 25.55 / 39.05 |
| CoAkka Python | 05-python-coakka-1 | 5 | 71,012.8 | 1.222 | 18.07 | 40.25 / 44.10 | Admitted | 179.4 | 74.5 | 50.42 / 50.42 | 25.59 / 38.59 |

### JVM release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka JVM | 82,491.3 | 81,702.5–83,271.0 | 0.820 | 117.0 | 80.5 | 90.98 / 242.33 / 245.61 / 244.92 | 27.34 / 43.05 | 45.20 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka JVM | 01-kotlin-coakka-1 | 30 | 83,271.0 | 0.821 | 11.65 | 41.90 / 43.00 | Admitted | 115.2 | 81.0 | 242.22 / 242.22 | 27.55 / 43.05 |
| CoAkka JVM | 02-kotlin-coakka-1 | 30 | 81,892.1 | 1.097 | 11.83 | 41.35 / 44.10 | Admitted | 117.0 | 80.2 | 245.61 / 245.61 | 27.09 / 42.59 |
| CoAkka JVM | 03-kotlin-coakka-1 | 30 | 82,695.2 | 1.109 | 11.88 | 42.45 / 43.55 | Admitted | 117.5 | 80.9 | 244.98 / 244.98 | 27.30 / 43.05 |
| CoAkka JVM | 04-kotlin-coakka-1 | 30 | 82,491.3 | 0.820 | 11.74 | 43.00 / 45.20 | Admitted | 116.2 | 80.5 | 242.33 / 242.33 | 27.55 / 43.05 |
| CoAkka JVM | 05-kotlin-coakka-1 | 30 | 81,702.5 | 1.168 | 11.88 | 42.45 / 44.10 | Admitted | 117.6 | 80.5 | 242.02 / 243.53 | 27.34 / 42.59 |

### C# on .NET release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka C# | 93,938.9 | 92,677.6–93,982.5 | 0.784 | 133.4 | 94.1 | 52.81 / 61.41 / 61.83 / 61.41 | 29.55 / 47.05 | 44.65 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka C# | 01-csharp-coakka-1 | 30 | 92,677.6 | 0.798 | 13.46 | 40.25 / 44.65 | Admitted | 133.4 | 93.5 | 61.41 / 61.41 | 29.59 / 46.59 |
| CoAkka C# | 02-csharp-coakka-1 | 30 | 93,982.5 | 0.817 | 13.47 | 41.35 / 44.65 | Admitted | 133.5 | 94.1 | 60.91 / 60.91 | 29.55 / 47.05 |
| CoAkka C# | 03-csharp-coakka-1 | 30 | 93,938.9 | 0.784 | 13.44 | 41.35 / 44.65 | Admitted | 133.2 | 94.2 | 61.83 / 61.83 | 29.55 / 47.05 |

### Swift release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Swift | 96,089.0 | 94,677.1–96,721.6 | 0.823 | 158.1 | 92.8 | 30.91 / 30.91 / 30.91 / 30.91 | 30.05 / 48.09 | 44.10 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Swift | 01-swift-coakka-1 | 5 | 94,677.1 | 0.982 | 15.85 | 40.25 / 44.10 | Admitted | 157.3 | 92.4 | 30.91 / 30.91 | 29.55 / 47.55 |
| CoAkka Swift | 02-swift-coakka-1 | 5 | 95,796.2 | 0.847 | 15.97 | 39.70 / 44.10 | Admitted | 158.5 | 93.0 | 30.91 / 30.91 | 30.05 / 47.55 |
| CoAkka Swift | 03-swift-coakka-1 | 5 | 96,188.1 | 0.882 | 15.93 | 42.45 / 44.10 | Admitted | 158.1 | 92.8 | 30.89 / 30.89 | 30.05 / 48.05 |
| CoAkka Swift | 04-swift-coakka-1 | 5 | 96,089.0 | 0.823 | 15.85 | 41.90 / 43.55 | Admitted | 157.3 | 92.9 | 30.91 / 30.91 | 30.05 / 48.05 |
| CoAkka Swift | 05-swift-coakka-1 | 5 | 96,721.6 | 0.911 | 16.52 | 41.35 / 44.10 | Admitted | 164.0 | 91.8 | 30.91 / 30.91 | 30.09 / 48.09 |

## Rust

Native h2load → Rust with the [2.5.1 candidate](evidence-rpi5.md#rust) on Core 2.5.
Each row counts responses in a ten-second window after five seconds of
warm-up on the same 64 connections. Both runs returned HTTP 200 for all
3,200,000 load requests. Including four probes per run, the server recorded
3,200,004 requests and exactly as many terminal events each time.

| Run | Window responses | Req/s | p50 / p95 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 964,853 | 96,485.3 | 0.658 / 0.688 / 0.746 | 126.5 | 94.7 | 15.56 / 15.56 | 48.55 / 50.55 | 39.15 / 41.35 / 41.90 |
| 2 | 960,047 | 96,004.7 | 0.661 / 0.697 / 0.756 | 126.8 | 94.5 | 15.56 / 15.56 | 48.55 / 50.05 | 40.25 / 41.90 / 41.90 |

The two windows contain **1,924,900 responses in 20 seconds**. The combined
latency histogram gives a p99 of **0.752 ms**. Both runs passed the thermal
and generator checks with `throttled=0x0`. [Measurement method](benchmark-rpi5.md#rust)

## C# and Swift framework comparison

### C# on .NET framework comparison

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka C# | 93,600.9 | 93,433.7–93,752.9 | 0.782 | 133.1 | 93.8 | 52.92 / 61.44 / 61.73 / 61.44 | 30.05 / 47.09 | 44.65 |
| ASP.NET Core Minimal APIs + Kestrel | 93,569.3 | 54,713.5–107,797.9 | 1.363 | 193.7 | 106.7 | 77.42 / 87.84 / 89.67 / 87.84 | 29.55 / 50.05 | 46.85 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka C# | 01-csharp-coakka-1 | 30 | 93,752.9 | 0.800 | 13.33 | 42.45 / 43.00 | Admitted | 133.3 | 93.7 | 61.44 / 61.44 | 30.05 / 47.05 |
| CoAkka C# | 02-csharp-coakka-1 | 30 | 93,600.9 | 0.782 | 13.32 | 44.10 / 44.65 | Admitted | 133.1 | 94.4 | 61.73 / 61.73 | 30.05 / 47.05 |
| CoAkka C# | 03-csharp-coakka-1 | 30 | 93,433.7 | 0.760 | 13.22 | 42.45 / 44.65 | Admitted | 132.2 | 93.8 | 61.44 / 61.44 | 30.09 / 47.09 |
| ASP.NET Core Minimal APIs + Kestrel | 01-csharp-kestrel-1 | 30 | 54,713.5 | 2.312 | 19.64 | 43.00 / 44.10 | Admitted | 196.4 | 76.7 | 89.67 / 89.67 | 22.59 / 32.59 |
| ASP.NET Core Minimal APIs + Kestrel | 02-csharp-kestrel-1 | 30 | 93,569.3 | 1.363 | 19.37 | 44.65 / 46.30 | Admitted | 193.7 | 106.7 | 87.28 / 87.28 | 29.55 / 47.05 |
| ASP.NET Core Minimal APIs + Kestrel | 03-csharp-kestrel-1 | 30 | 107,797.9 | 1.276 | 19.36 | 45.75 / 46.85 | Admitted | 193.6 | 117.2 | 87.84 / 87.84 | 32.05 / 50.05 |

### Swift framework comparison

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Swift | 95,887.7 | 94,501.4–96,094.9 | 0.846 | 157.8 | 92.7 | 30.91 / 30.91 / 30.91 / 30.91 | 30.05 / 48.05 | 44.10 |
| Vapor | 20,982.9 | 20,213.9–21,027.1 | 5.594 | 198.8 | 26.3 | 29.50 / 30.50 / 30.50 / 30.50 | 16.05 / 20.05 | 43.00 |
| Hummingbird | 28,147.0 | 27,429.4–35,725.7 | 8.150 | 198.6 | 37.2 | 27.78 / 29.28 / 29.28 / 29.28 | 17.34 / 25.59 | 43.00 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Swift | 01-swift-coakka-1 | 5 | 94,501.4 | 0.946 | 15.78 | 41.90 / 43.55 | Admitted | 157.8 | 92.2 | 30.91 / 30.91 | 30.05 / 47.55 |
| CoAkka Swift | 02-swift-coakka-1 | 5 | 95,755.2 | 0.902 | 15.79 | 41.35 / 43.55 | Admitted | 157.9 | 92.2 | 30.91 / 30.91 | 30.05 / 48.05 |
| CoAkka Swift | 03-swift-coakka-1 | 5 | 95,887.7 | 0.846 | 15.77 | 42.45 / 44.10 | Admitted | 157.7 | 93.1 | 30.91 / 30.91 | 30.05 / 48.05 |
| CoAkka Swift | 04-swift-coakka-1 | 5 | 96,094.9 | 0.882 | 15.62 | 41.90 / 43.55 | Admitted | 156.2 | 92.7 | 30.89 / 30.89 | 30.05 / 48.05 |
| CoAkka Swift | 05-swift-coakka-1 | 5 | 96,038.5 | 0.864 | 15.82 | 42.45 / 43.55 | Admitted | 158.2 | 92.7 | 30.91 / 30.91 | 30.05 / 48.05 |
| Vapor | 01-swift-vapor-1 | 5 | 20,982.9 | 5.594 | 19.89 | 40.25 / 43.00 | Admitted | 198.8 | 26.3 | 30.00 / 30.00 | 16.05 / 20.05 |
| Vapor | 02-swift-vapor-1 | 5 | 20,213.9 | 5.651 | 19.89 | 40.25 / 41.90 | Admitted | 198.8 | 25.6 | 30.50 / 30.50 | 15.80 / 20.05 |
| Vapor | 03-swift-vapor-1 | 5 | 21,027.1 | 5.587 | 19.89 | 39.15 / 41.90 | Admitted | 198.8 | 26.4 | 30.50 / 30.50 | 16.05 / 20.05 |
| Hummingbird | 01-swift-hummingbird-1 | 5 | 35,725.7 | 4.668 | 19.88 | 40.80 / 43.00 | Admitted | 198.7 | 43.7 | 29.28 / 29.28 | 18.84 / 25.59 |
| Hummingbird | 02-swift-hummingbird-1 | 5 | 27,429.4 | 8.144 | 19.86 | 41.90 / 42.45 | Admitted | 198.5 | 36.4 | 29.28 / 29.28 | 17.30 / 22.55 |
| Hummingbird | 03-swift-hummingbird-1 | 5 | 28,147.0 | 8.150 | 19.87 | 40.25 / 41.90 | Admitted | 198.6 | 37.2 | 29.28 / 29.28 | 17.34 / 22.59 |

## JVM framework comparison

[JVM data](jvm-full-runs-rpi5.md)

## Go, Node.js, Bun and Python framework comparison

[Framework data](framework-runs-rpi5.md)

## Bun.serve() paired comparison

[Bun paired data](bun-serve-runs-rpi5.md)

# CoAkka HTTP Runtime on Raspberry Pi 5 — individual runs

## Contents

- Release confirmation · [C](#native-c-release-confirmation) · [C++](#native-c-host-release-confirmation) · [Go](#go-release-confirmation) · [Node.js](#nodejs-release-confirmation) · [Bun](#bun-release-confirmation) · [Python](#python-release-confirmation) · [JVM](#jvm-release-confirmation) · [C#](#c-on-net-release-confirmation) · [Swift](#swift-release-confirmation)
- Framework comparison · [C#](#c-on-net-framework-comparison) · [Swift](#swift-framework-comparison)
- [JVM](#jvm-framework-comparison) · [Go, Node.js, Bun and Python](#go-nodejs-bun-and-python-framework-comparison) · [Bun.serve](#bunserve-paired-comparison)

## Release confirmation

### Native C release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Native C | 157,387.7 | 155,531.9–158,050.6 | 0.637 | 194.8 | 133.2 | 18.56 / 18.56 / 18.56 / 18.56 | 41.55 / 50.59 | 48.50 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Native C | 01-native-c-1 | 5 | — | — | 19.61 | 36.40 / 45.75 | Client limited (98.0% peak generator core) | 193.9 | 129.1 | 18.55 / 18.55 | 41.55 / 50.05 |
| Native C | 01-native-c-2 | 5 | 155,531.9 | 0.641 | 19.66 | 38.05 / 48.50 | Admitted | 194.7 | 132.6 | 18.56 / 18.56 | 41.30 / 50.05 |
| Native C | 02-native-c-1 | 5 | 158,050.6 | 0.632 | 19.69 | 38.60 / 47.95 | Admitted | 195.0 | 133.2 | 18.56 / 18.56 | 41.84 / 50.59 |
| Native C | 03-native-c-1 | 5 | 157,387.7 | 0.637 | 19.66 | 39.70 / 47.95 | Admitted | 194.8 | 133.4 | 18.56 / 18.56 | 41.55 / 50.05 |

### Native C++ host release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Native C++ | 155,019.8 | 154,393.0–157,698.0 | 0.640 | 195.1 | 131.9 | 20.06 / 20.06 / 20.06 / 20.06 | 41.05 / 50.05 | 47.95 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Native C++ | 01-native-cpp-1 | 5 | 155,019.8 | 0.640 | 19.71 | 38.05 / 46.30 | Admitted | 195.3 | 131.9 | 20.06 / 20.06 | 41.05 / 50.05 |
| Native C++ | 02-native-cpp-1 | 5 | 154,393.0 | 0.644 | 19.68 | 38.60 / 46.85 | Admitted | 194.9 | 131.7 | 20.06 / 20.06 | 40.80 / 50.05 |
| Native C++ | 03-native-cpp-1 | 5 | 157,698.0 | 0.633 | 19.71 | 39.15 / 47.95 | Admitted | 195.1 | 133.9 | 20.06 / 20.06 | 41.80 / 50.05 |

### Go release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Go | 92,597.0 | 92,259.5–93,067.6 | 1.217 | 149.2 | 92.2 | 35.64 / 25.59 / 26.41 / 25.55 | 29.30 / 47.09 | 47.40 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Go | 01-go-coakka-1 | 5 | 92,597.0 | 1.217 | 15.05 | 38.05 / 46.30 | Admitted | 149.2 | 92.2 | 25.70 / 26.41 | 29.30 / 46.55 |
| CoAkka Go | 02-go-coakka-1 | 5 | 92,259.5 | 1.202 | 14.93 | 39.70 / 47.40 | Admitted | 148.0 | 91.7 | 25.52 / 26.08 | 29.30 / 46.55 |
| CoAkka Go | 03-go-coakka-1 | 5 | 93,067.6 | 1.211 | 15.09 | 39.70 / 46.85 | Admitted | 149.6 | 92.6 | 25.59 / 26.09 | 29.59 / 47.09 |

### Node.js release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 86,478.1 | 85,553.2–86,884.6 | 0.993 | 192.3 | 80.3 | 62.70 / 72.20 / 72.36 / 72.20 | 28.05 / 44.55 | 48.50 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Node.js | 01-node-coakka-1 | 5 | 86,884.6 | 1.141 | 19.40 | 39.70 / 46.85 | Admitted | 192.3 | 80.7 | 72.20 / 72.20 | 28.30 / 44.55 |
| CoAkka Node.js | 02-node-coakka-1 | 5 | 86,478.1 | 0.993 | 19.54 | 38.60 / 48.50 | Admitted | 193.7 | 79.2 | 71.94 / 71.94 | 28.05 / 44.55 |
| CoAkka Node.js | 03-node-coakka-1 | 5 | 85,553.2 | 1.857 | 19.25 | 39.70 / 46.85 | Admitted | 190.6 | 80.3 | 72.36 / 72.36 | 28.05 / 44.55 |

### Bun release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 80,557.1 | 76,486.8–80,850.9 | 1.949 | 186.5 | 77.0 | 52.53 / 72.81 / 74.84 / 70.30 | 26.80 / 42.55 | 47.95 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Bun | 01-bun-coakka-1 | 5 | 80,557.1 | 1.949 | 18.82 | 39.70 / 46.85 | Admitted | 186.5 | 77.0 | 72.81 / 73.84 | 26.80 / 42.05 |
| CoAkka Bun | 02-bun-coakka-1 | 5 | 76,486.8 | 1.964 | 18.04 | 38.60 / 47.95 | Admitted | 178.8 | 74.6 | 71.39 / 73.58 | 25.84 / 41.09 |
| CoAkka Bun | 03-bun-coakka-1 | 5 | 80,850.9 | 1.703 | 19.31 | 38.60 / 46.30 | Admitted | 191.3 | 79.1 | 73.02 / 74.84 | 27.05 / 42.55 |

### Python release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Python | 73,504.3 | 73,252.0–73,565.8 | 1.177 | 180.1 | 76.4 | 46.56 / 46.56 / 46.58 / 46.56 | 25.80 / 39.55 | 47.95 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Python | 01-python-coakka-1 | 5 | 73,252.0 | 1.177 | 18.14 | 38.60 / 47.40 | Admitted | 180.0 | 76.3 | 46.58 / 46.58 | 25.80 / 39.55 |
| CoAkka Python | 02-python-coakka-1 | 5 | 73,504.3 | 1.177 | 18.17 | 40.80 / 47.95 | Admitted | 180.4 | 76.4 | 46.56 / 46.56 | 25.80 / 39.55 |
| CoAkka Python | 03-python-coakka-1 | 5 | 73,565.8 | 1.173 | 18.14 | 40.25 / 47.40 | Admitted | 180.1 | 76.9 | 46.55 / 46.55 | 25.80 / 39.55 |

### JVM release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka JVM | 79,766.7 | 78,833.4–80,258.0 | 1.125 | 117.4 | 79.1 | 90.88 / 244.20 / 246.39 / 244.20 | 26.80 / 42.05 | 47.95 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka JVM | 01-kotlin-coakka-1 | 30 | 80,258.0 | 1.170 | 11.84 | 39.15 / 46.85 | Admitted | 117.2 | 79.1 | 244.20 / 246.39 | 27.05 / 42.05 |
| CoAkka JVM | 02-kotlin-coakka-1 | 30 | 78,833.4 | 1.109 | 11.86 | 41.35 / 47.95 | Admitted | 117.4 | 78.6 | 241.12 / 243.72 | 26.59 / 41.59 |
| CoAkka JVM | 03-kotlin-coakka-1 | 30 | 79,766.7 | 1.125 | 11.87 | 38.60 / 46.30 | Admitted | 117.4 | 80.7 | 244.70 / 245.50 | 26.80 / 42.05 |

### C# on .NET release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka C# | 93,599.0 | 92,902.6–94,780.5 | 0.857 | 135.9 | 92.9 | 52.95 / 60.03 / 60.41 / 60.03 | 29.59 / 47.59 | 49.05 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka C# | 01-csharp-coakka-1 | 30 | 92,902.6 | 0.847 | 13.70 | 40.25 / 48.50 | Admitted | 135.9 | 92.8 | 59.97 / 59.97 | 29.59 / 47.09 |
| CoAkka C# | 02-csharp-coakka-1 | 30 | 94,780.5 | 0.805 | 13.61 | 39.70 / 49.05 | Admitted | 135.0 | 93.6 | 60.03 / 60.03 | 29.59 / 47.59 |
| CoAkka C# | 03-csharp-coakka-1 | 30 | 93,599.0 | 0.857 | 13.81 | 38.05 / 47.40 | Admitted | 136.9 | 92.9 | 60.41 / 60.41 | 29.55 / 47.05 |

### Swift release confirmation

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Swift | 96,434.1 | 95,566.1–96,456.9 | 0.905 | 158.6 | 92.3 | 30.83 / 30.83 / 30.83 / 30.83 | 30.05 / 48.05 | 47.40 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Swift | 01-swift-coakka-1 | 5 | 96,434.1 | 0.905 | 15.98 | 38.60 / 47.40 | Admitted | 158.6 | 92.7 | 30.83 / 30.83 | 30.05 / 48.05 |
| CoAkka Swift | 02-swift-coakka-1 | 5 | 96,456.9 | 0.893 | 15.99 | 40.25 / 47.40 | Admitted | 158.7 | 92.3 | 30.83 / 30.83 | 30.05 / 48.05 |
| CoAkka Swift | 03-swift-coakka-1 | 5 | 95,566.1 | 0.877 | 15.97 | 40.80 / 47.40 | Admitted | 158.5 | 92.2 | 30.83 / 30.83 | 29.55 / 47.55 |

## C# and Swift framework comparison

### C# on .NET framework comparison

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka C# | 94,099.7 | 92,995.8–94,144.7 | 0.809 | 136.7 | 93.8 | 52.91 / 59.94 / 59.95 / 59.94 | 30.05 / 47.59 | 48.50 |
| ASP.NET Core Minimal APIs + Kestrel | 58,127.7 | 53,976.4–92,201.9 | 1.965 | 196.9 | 80.0 | 80.20 / 90.77 / 90.92 / 90.92 | 23.55 / 46.55 | 48.50 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka C# | 01-csharp-coakka-1 | 30 | 94,099.7 | 0.809 | 13.73 | 39.70 / 48.50 | Admitted | 137.3 | 93.6 | 59.89 / 59.89 | 30.05 / 47.55 |
| CoAkka C# | 02-csharp-coakka-1 | 30 | 92,995.8 | 0.849 | 13.67 | 40.80 / 48.50 | Admitted | 136.7 | 93.8 | 59.95 / 59.95 | 30.05 / 47.05 |
| CoAkka C# | 03-csharp-coakka-1 | 30 | 94,144.7 | 0.801 | 13.54 | 39.70 / 48.50 | Admitted | 135.4 | 94.2 | 59.94 / 59.94 | 29.59 / 47.59 |
| ASP.NET Core Minimal APIs + Kestrel | 01-csharp-kestrel-1 | 30 | 53,976.4 | 2.066 | 19.72 | 40.25 / 48.50 | Admitted | 197.2 | 78.2 | 90.92 / 90.92 | 22.55 / 32.55 |
| ASP.NET Core Minimal APIs + Kestrel | 02-csharp-kestrel-1 | 30 | — | — | — | 40.80 / 49.60 | Thermal cutoff | — | — | — | — |
| ASP.NET Core Minimal APIs + Kestrel | 02-csharp-kestrel-2 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| ASP.NET Core Minimal APIs + Kestrel | 02-csharp-kestrel-3 | 30 | 58,127.7 | 1.965 | 19.69 | 38.60 / 47.40 | Admitted | 196.9 | 80.0 | 90.77 / 90.77 | 23.55 / 33.55 |
| ASP.NET Core Minimal APIs + Kestrel | 03-csharp-kestrel-1 | 30 | — | — | — | 41.35 / 49.60 | Thermal cutoff | — | — | — | — |
| ASP.NET Core Minimal APIs + Kestrel | 03-csharp-kestrel-2 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| ASP.NET Core Minimal APIs + Kestrel | 03-csharp-kestrel-3 | 30 | — | — | — | 38.05 / 49.60 | Thermal cutoff | — | — | — | — |
| ASP.NET Core Minimal APIs + Kestrel | 03-csharp-kestrel-4 | 30 | 92,201.9 | 1.409 | 19.35 | 35.30 / 46.85 | Admitted | 193.5 | 104.2 | 88.89 / 88.89 | 29.55 / 46.55 |

### Swift framework comparison

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Swift | 95,704.1 | 95,563.3–96,741.3 | 0.841 | 158.0 | 92.6 | 30.83 / 30.83 / 30.83 / 30.83 | 30.05 / 48.55 | 47.40 |
| Vapor | 21,322.4 | 20,963.5–21,549.9 | 5.610 | 198.8 | 26.4 | 29.50 / 30.00 / 30.50 / 30.00 | 16.05 / 20.09 | 46.30 |
| Hummingbird | 27,536.7 | 27,345.7–27,905.3 | 8.721 | 198.6 | 35.5 | 27.77 / 29.27 / 29.77 / 29.27 | 17.30 / 22.55 | 46.85 |

#### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Swift | 01-swift-coakka-1 | 5 | 96,741.3 | 0.903 | 15.75 | 40.80 / 47.40 | Admitted | 157.5 | 92.9 | 30.83 / 30.83 | 30.05 / 48.55 |
| CoAkka Swift | 02-swift-coakka-1 | 5 | 95,704.1 | 0.841 | 15.80 | 40.80 / 46.30 | Admitted | 158.0 | 92.6 | 30.83 / 30.83 | 30.05 / 48.05 |
| CoAkka Swift | 03-swift-coakka-1 | 5 | 95,563.3 | 0.898 | 15.80 | 39.70 / 47.40 | Admitted | 158.0 | 91.9 | 30.81 / 30.81 | 30.05 / 48.05 |
| Vapor | 01-swift-vapor-1 | 5 | 21,549.9 | 9.467 | 19.89 | 39.70 / 46.30 | Admitted | 198.8 | 27.2 | 30.00 / 30.00 | 16.05 / 20.05 |
| Vapor | 02-swift-vapor-1 | 5 | 20,963.5 | 5.611 | 19.89 | 39.15 / 45.75 | Admitted | 198.8 | 26.4 | 29.98 / 29.98 | 16.05 / 20.05 |
| Vapor | 03-swift-vapor-1 | 5 | 21,322.4 | 5.610 | 19.89 | 38.05 / 46.30 | Admitted | 198.8 | 26.3 | 30.50 / 30.50 | 16.09 / 20.09 |
| Hummingbird | 01-swift-hummingbird-1 | 5 | 27,536.7 | 8.721 | 19.88 | 40.25 / 46.85 | Admitted | 198.6 | 35.5 | 29.77 / 29.77 | 17.30 / 22.55 |
| Hummingbird | 02-swift-hummingbird-1 | 5 | 27,345.7 | 8.519 | 19.88 | 40.25 / 46.30 | Admitted | 198.6 | 35.3 | 29.27 / 29.27 | 17.30 / 22.55 |
| Hummingbird | 03-swift-hummingbird-1 | 5 | 27,905.3 | 8.454 | 19.84 | 39.70 / 45.75 | Admitted | 198.4 | 35.6 | 29.25 / 29.25 | 17.55 / 22.55 |

## JVM framework comparison

[JVM data](jvm-full-runs-rpi5.md)

## Go, Node.js, Bun and Python framework comparison

[Framework data](framework-runs-rpi5.md)

## Bun.serve() paired comparison

[Bun paired data](bun-serve-runs-rpi5.md)

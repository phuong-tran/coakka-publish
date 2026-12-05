# CoAkka HTTP Runtime on Raspberry Pi 5

[CoAkka Portal](https://coakka.io) · [Methodology](benchmark-rpi5.md) · [Evidence](evidence-rpi5.md) · [Start on a Pi 5](../../docs/pi5-benchmark-quickstart.md) · [Pi 5 source and run commands](reproduction/README.md) · [50°C rechecks](../../docs/pi5-benchmark-reproduction-2026-12-03.md#isolated-temperature-rechecks)

Core and native SDK **2.3.0**. Connector releases **2.3.1**.

The same native load generator drives each app-host over TCP loopback on a
physical Raspberry Pi 5. This holds the request source fixed while measuring
how each server accepts requests and returns responses. The C and C++ hosts
provide native references for this workload.

## Contents

[C](#native-c) · [C++](#native-c-host) · [Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python) · [JVM](#jvm) · [C#](#c-on-net) · [Swift](#swift)

[Additional benchmarks](#additional-benchmarks)

## Native C

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Native C | 157,387.7 | 155,531.9–158,050.6 | 0.637 | 194.8 | 133.2 | 18.56 / 18.56 / 18.56 / 18.56 | 41.55 / 50.59 | 48.50 |

## Native C++ host

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Native C++ | 155,019.8 | 154,393.0–157,698.0 | 0.640 | 195.1 | 131.9 | 20.06 / 20.06 / 20.06 / 20.06 | 41.05 / 50.05 | 47.95 |

## Go

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Go | 92,519.9 | 92,430.2–92,803.6 | 1.212 | 150.1 | 92.6 | 35.66 / 25.61 / 26.14 / 25.53 | 29.55 / 47.05 | 46.30 |
| Chi 5.3.2 | 88,474.1 | 88,461.1–88,719.4 | 2.208 | 195.7 | 96.0 | 5.11 / 11.88 / 12.95 / 11.92 | 29.05 / 45.55 | 47.40 |
| Gin 1.12.0 | 92,350.7 | 92,192.8–92,656.7 | 2.287 | 195.3 | 98.8 | 8.25 / 15.05 / 15.67 / 15.16 | 29.55 / 47.05 | 46.85 |

## Node.js

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 85,979.5 | 85,880.4–86,060.0 | 0.994 | 191.5 | 78.8 | 63.05 / 73.05 / 73.48 / 74.98 | 28.30 / 44.55 | 45.75 |
| Express 5.2.1 | 5,245.8 | 5,217.1–5,364.3 | 19.485 | 108.0 | 7.4 | 62.06 / 127.89 / 135.02 / 127.89 | 13.05 / 14.09 | 43.00 |
| Fastify 5.12.4 | 16,563.5 | 16,358.0–16,784.3 | 4.273 | 99.6 | 21.0 | 70.11 / 87.16 / 87.25 / 87.16 | 15.34 / 18.59 | 42.45 |

## Bun

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 81,170.1 | 80,724.8–82,327.1 | 1.926 | 188.1 | 79.3 | 52.55 / 72.94 / 74.95 / 59.92 | 27.55 / 43.05 | 45.75 |
| Elysia 1.4.30 | 45,135.9 | 44,814.7–45,311.8 | 2.122 | 100.1 | 54.0 | 43.06 / 57.47 / 58.84 / 49.00 | 20.55 / 29.05 | 43.55 |
| Hono 4.13.7 | 45,131.6 | 40,381.3–45,294.5 | 2.260 | 99.9 | 52.7 | 32.19 / 52.95 / 54.06 / 43.31 | 20.59 / 29.09 | 43.00 |

## Python

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Python | 72,880.9 | 72,699.4–72,904.2 | 1.181 | 179.3 | 76.0 | 46.56 / 46.56 / 46.58 / 46.56 | 25.80 / 39.55 | 46.30 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 29,094.5 | 28,787.1–29,303.3 | 4.042 | 198.8 | 29.3 | 126.09 / 127.09 / 127.09 / 127.09 | 17.55 / 23.09 | 46.30 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 48,757.8 | 48,451.4–48,963.0 | 2.269 | 198.9 | 46.8 | 96.98 / 96.98 / 96.98 / 96.98 | 21.30 / 30.55 | 45.75 |

[Framework results and per-run evidence](framework-runs-rpi5.md)

## JVM

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka JVM | 81,490.6 | 81,406.1–81,680.8 | 0.827 | 116.3 | 80.0 | 90.95 / 241.47 / 243.30 / 241.88 | 27.59 / 43.09 | 47.95 |
| Tomcat direct servlet | 70,874.3 | 65,213.1–71,684.3 | 1.716 | 181.6 | 83.4 | 94.33 / 262.73 / 269.23 / 263.23 | 25.55 / 39.05 | 49.05 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 17,581.8 | 15,050.3–17,932.5 | 104.137 | 198.4 | 23.2 | 107.55 / 237.20 / 238.70 / 244.25 | 15.05 / 18.55 | 48.50 |

The notes below describe qualification in the original campaign. Its
runner stopped a timed turn when it reached 49.60°C. For rechecks and
new runs, the CPU starts below 50°C and both the measured peak and the
immediate post-run reading can reach 50°C. The recheck report gives the
outcome and all three temperatures for each turn.
[JVM rechecks](../../docs/pi5-benchmark-reproduction-2026-12-03.md#kotlin-frameworks).

### Excluded from the comparison

- Jetty 12.1.13 — 3/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff.
- Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 — 40 s check was -28.24% from the 30 s median.
- Undertow 2.3.26.Final — 0/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff.
- Vert.x Web 4.5.34 — 0/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff.

[JVM warm-up checks and individual runs](jvm-full-runs-rpi5.md)

## C# on .NET

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka C# | 94,099.7 | 92,995.8–94,144.7 | 0.809 | 136.7 | 93.8 | 52.91 / 59.94 / 59.95 / 59.94 | 30.05 / 47.59 | 48.50 |
| ASP.NET Core Minimal APIs + Kestrel | 58,127.7 | 53,976.4–92,201.9 | 1.965 | 196.9 | 80.0 | 80.20 / 90.77 / 90.92 / 90.92 | 23.55 / 46.55 | 48.50 |

## Swift

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Swift | 95,704.1 | 95,563.3–96,741.3 | 0.841 | 158.0 | 92.6 | 30.83 / 30.83 / 30.83 / 30.83 | 30.05 / 48.55 | 47.40 |
| Vapor | 21,322.4 | 20,963.5–21,549.9 | 5.610 | 198.8 | 26.4 | 29.50 / 30.00 / 30.50 / 30.00 | 16.05 / 20.09 | 46.30 |
| Hummingbird | 27,536.7 | 27,345.7–27,905.3 | 8.721 | 198.6 | 35.5 | 27.77 / 29.27 / 29.77 / 29.27 | 17.30 / 22.55 | 46.85 |

## Additional benchmarks

- [Release 2.3.1 confirmation by language](release-2.3.1.md) and [individual release runs](benchmark-runs-rpi5.md)
- [CoAkka Bun and Bun.serve paired results](bun-serve-runs-rpi5.md)
- [Node.js and Bun requests per CPU-second](node-bun-cpu-runs-rpi5.md)

# CoAkka HTTP Runtime on Raspberry Pi 5

[CoAkka Portal](https://coakka.io) · [Methodology](benchmark-rpi5.md) · [Evidence](evidence-rpi5.md) · [Start on a Pi 5](../../docs/pi5-benchmark-quickstart.md) · [Pi 5 source and run commands](reproduction/README.md) · [Averages](evidence-rpi5.md#averages)

Core **2.5**, native SDK **2.5.0**, ABI **10**. The Rust comparison uses **2.5.2**. The other connectors use **2.5.1**.

The same native load generator drives each app-host over TCP loopback on a
physical Raspberry Pi 5. This holds the request source fixed while measuring
how each server accepts requests and returns responses. The C and C++ hosts
provide native references for this workload.

The native tables show five-run medians. The first C++ row shows the latest
single run separately. The application tables use the framework comparison
runs. The [evidence index](evidence-rpi5.md#averages) lists sample
counts, arithmetic means and pooled p99 for every qualified fixture.

For [rechecked services](evidence-rpi5.md#rechecks), the medians use the whole
series with the higher mean. The CPU comparison uses requests per server
CPU-second. This selection favors higher results.

## Contents

[C](#native-c) · [C++](#native-c-host) · [Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python) · [JVM](#jvm) · [C#](#c-on-net) · [Swift](#swift) · [Rust](#rust)

[Additional benchmarks](#additional-benchmarks)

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
| CoAkka Go | 93,479.8 | 93,394.4–93,811.6 | 1.128 | 147.1 | 93.7 | 35.67 / 25.62 / 26.16 / 26.00 | 29.59 / 47.59 | 42.45 |
| Chi 5.3.2 | 88,976.5 | 88,448.2–89,784.2 | 2.215 | 195.9 | 96.2 | 5.11 / 12.05 / 12.58 / 12.44 | 29.05 / 46.05 | 43.55 |
| Gin 1.12.0 | 91,403.9 | 91,038.2–91,518.1 | 2.336 | 195.0 | 98.3 | 8.25 / 15.20 / 15.83 / 15.16 | 29.30 / 46.59 | 44.10 |

## Node.js

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 86,322.6 | 86,260.1–86,879.7 | 0.989 | 193.2 | 79.4 | 63.02 / 73.52 / 73.56 / 75.02 | 28.34 / 44.59 | 43.55 |
| Express 5.2.1 | 5,268.3 | 5,168.8–5,294.9 | 19.324 | 107.9 | 7.4 | 61.84 / 130.80 / 132.70 / 130.80 | 13.30 / 14.05 | 40.80 |
| Fastify 5.12.4 | 16,684.2 | 16,676.6–17,248.0 | 4.193 | 99.5 | 21.6 | 69.48 / 87.16 / 87.27 / 87.16 | 15.09 / 18.59 | 40.25 |

## Bun

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 81,703.2 | 80,458.2–83,247.0 | 1.941 | 186.7 | 79.6 | 52.53 / 73.00 / 75.20 / 65.52 | 27.55 / 43.59 | 44.10 |
| Elysia 1.4.30 | 45,568.2 | 45,408.3–46,607.7 | 2.137 | 100.1 | 54.4 | 43.67 / 57.94 / 59.03 / 50.34 | 20.80 / 29.55 | 40.25 |
| Hono 4.13.7 | 39,229.8 | 37,154.4–45,676.2 | 2.442 | 99.8 | 48.5 | 32.69 / 52.92 / 54.42 / 43.62 | 19.30 / 29.55 | 39.70 |

## Python

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Python | 71,771.1 | 70,910.6–72,615.4 | 1.218 | 179.5 | 76.3 | 50.42 / 50.42 / 50.42 / 50.42 | 25.80 / 39.55 | 44.10 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 28,769.3 | 28,673.8–28,875.8 | 4.104 | 198.7 | 28.9 | 127.28 / 128.28 / 128.30 / 128.28 | 17.55 / 23.09 | 41.90 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 48,471.4 | 48,348.8–49,114.7 | 2.263 | 198.7 | 46.7 | 97.58 / 98.11 / 98.11 / 98.11 | 21.30 / 30.59 | 42.45 |

[Individual framework runs](framework-runs-rpi5.md)

## JVM

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka JVM | 82,848.0 | 82,726.5–82,959.1 | 0.813 | 115.4 | 81.4 | 90.86 / 241.56 / 241.58 / 241.58 | 27.80 / 43.59 | 44.10 |
| Jetty 12.1.13 | 154,486.5 | 94,948.6–158,757.1 | 0.813 | 198.5 | 152.0 | 82.64 / 246.17 / 247.25 / 246.36 | 42.05 / 50.09 | 49.60 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 49,580.1 | 48,546.5–54,986.9 | 1.571 | 198.5 | 60.4 | 103.09 / 387.00 / 388.06 / 387.00 | 21.84 / 33.05 | 47.40 |

Each JVM fixture needs three admitted measurements after 30 seconds of warm-up and one separate check after 40 seconds with the same artifacts. The check must be within 5% of the original three-run median. If CoAkka has additional measurements, the check must also be within 5% of the five-run mean. The check stays outside the mean. Any thermal rejection excludes the entire JVM receiver, including successful retries. The JSON retains all attempts for audit.

### Excluded from the comparison

- Tomcat direct servlet — 2/3 timed runs and 1/1 warm-up checks passed. The generator reported more completed requests than starts.
- Spring MVC 6.2.19 + Tomcat 10.1.50 — 40 s check was +28.68% from the original three-run median.
- Undertow 2.3.26.Final — Temperature outside the admission limits (maximum 50.70°C). All results for this receiver are excluded.
- Vert.x Web 4.5.34 — Temperature outside the admission limits (maximum 51.25°C). All results for this receiver are excluded.

[JVM runs and warm-up checks](jvm-full-runs-rpi5.md)

## C# on .NET

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka C# | 93,600.9 | 93,433.7–93,752.9 | 0.782 | 133.1 | 93.8 | 52.92 / 61.44 / 61.73 / 61.44 | 30.05 / 47.09 | 44.65 |
| ASP.NET Core Minimal APIs + Kestrel | 93,569.3 | 54,713.5–107,797.9 | 1.363 | 193.7 | 106.7 | 77.42 / 87.84 / 89.67 / 87.84 | 29.55 / 50.05 | 46.85 |

## Swift

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Swift | 95,887.7 | 94,501.4–96,094.9 | 0.846 | 157.8 | 92.7 | 30.91 / 30.91 / 30.91 / 30.91 | 30.05 / 48.05 | 44.10 |
| Vapor | 20,982.9 | 20,213.9–21,027.1 | 5.594 | 198.8 | 26.3 | 29.50 / 30.50 / 30.50 / 30.50 | 16.05 / 20.05 | 43.00 |
| Hummingbird | 28,147.0 | 27,429.4–35,725.7 | 8.150 | 198.6 | 37.2 | 27.78 / 29.28 / 29.28 / 29.28 | 17.34 / 25.59 | 43.00 |

## Rust

Native h2load → Rust on Core 2.5. The CoAkka server explicitly selected
`CpuPolicy::AUTO`. Core reported two active I/O loops on the two server CPUs.

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Rust 2.5.2 (AUTO) | 140,125.9 | 138,901.3–140,160.6 | 0.819 | 192.5 | 124.9 | 19.05 / 19.05 / 19.09 / 19.05 | 38.30 / 50.05 | 49.05 |
| Rocket 0.5.4 | 88,233.1 | 87,790.4–88,655.8 | 1.101 | 198.3 | 98.0 | 3.55 / 5.05 / 5.05 / 5.05 | 28.55 / 45.05 | 49.60 |

Each server needs three valid 10-second measurements after 30 seconds of warm-up.
A separate measurement after 40 seconds of warm-up must be within 5% of the
three-run median. The timed window must start below 50°C and stay at or
below 50°C through the post-run reading. Each generator core must stay
below 90% busy. Any thermal rejection excludes the entire server.

### Excluded from the comparison

- Hyper 1.13.1 — Timed start 50.70°C, measured peak 51.80°C. One generator core reached 100.00%. The server exited with status 1 (IncompleteMessage).
- Actix Web 4.25.0 — Measured peak 51.80°C. One generator core reached 100.00%.
- Axum 0.8.9 — Measured peak 50.70°C. One generator core reached 94.95%.

All three excluded servers completed more requests in their first window than
CoAkka did in its first window. The table compares only servers that passed
the same temperature, generator and stability checks.

[Rust runs and warm-up checks](rust-full-runs-rpi5.md) · [Evidence and hashes](evidence-rpi5.md#rust) · [Rust 2.5.2 quickstart](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/rust/registry-basic)

## Additional benchmarks

- [Release 2.5.1 confirmation by language](release-2.5.1.md) and [individual release runs](benchmark-runs-rpi5.md)
- [CoAkka Bun and Bun.serve paired results](bun-serve-runs-rpi5.md)
- [Node.js and Bun requests per CPU-second](node-bun-cpu-runs-rpi5.md)

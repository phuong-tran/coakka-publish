# Evidence and reproduction on Raspberry Pi 5

[Benchmark overview](README.md) · [Methodology](benchmark-rpi5.md)

| Campaign | Results | Evidence |
| --- | --- | --- |
| Release confirmation | [Runs](benchmark-runs-rpi5.md) | [JSON](release-confirmation-evidence-rpi5.json) |
| Native h2load → Rust | [Runs](benchmark-runs-rpi5.md#rust) | [Inputs and totals](#rust) |
| Framework comparison | [Go, Node.js, Bun and Python](framework-runs-rpi5.md) · [C# and Swift](benchmark-runs-rpi5.md#c-and-swift-framework-comparison) | [JSON](framework-evidence-rpi5.json) |
| Bun.serve() paired comparison | [Runs](bun-serve-runs-rpi5.md) | [JSON](bun-serve-evidence-rpi5.json) |
| CPU efficiency | [Runs](node-bun-cpu-runs-rpi5.md) | [JSON](node-bun-cpu-evidence-rpi5.json) |
| JVM framework comparison | [Runs](jvm-full-runs-rpi5.md) | [JSON](jvm-evidence-rpi5.json) |

All valid runs use an unthrottled Pi. The first native series used five rounds per host. Both native programs used a separate warm-up client. The first three rounds start with C, C++, then C. The final two start with C++, then C. The JVM control series resumed with the next scheduled receiver after the generator reported inconsistent counts in the second Tomcat turn. The rejected turn remains in the evidence. Two additional Bun measurements using a separate warm-up client were set aside before aggregation. Their replacements used the measured connections as required by the paired comparison.

Each original JSON evidence file records release inputs, mapped image hashes, verified module identities, HTTP 200 counts, latency frequencies in microseconds, CPU and memory samples and temperature readings. The Go fixture uses the verified v2.5.1 module and checksum.

From this directory, verify the original JSON campaigns and run their regression tests. The separate [Rust results](#rust) have a two-run record below.

```sh
python3 -B verify-evidence.py
python3 -B test-verify-evidence.py
```

The [replay guide](reproduction/README.md) covers the 2.5.0 native SDK and the 2.5.1 connectors.

## Rust

The December 26, 2026 [native h2load → Rust runs](benchmark-runs-rpi5.md#rust)
used Rust 1.92.0 on Linux ARM64. The 2.5.1 candidate predates the registry
package. Its archive has a distinct checksum. The 2.5.2 recheck loaded the
same Core 2.5 library and used the same Rust handler source and generator.
The [overview](README.md#rust) retains the higher-throughput series in full.

| Measured input | SHA-256 |
| --- | --- |
| Rust 2.5.1 candidate crate | `4708fb760c4c585f65a0a98b32c2b3714c8e25d496076801feff14e8eec1405b` |
| Rust server source | `247099a95030ad067c85a6df708d15ecf6a5d8decb808b2508acd98bf394381a` |
| Rust server executable | `93a1a826a98e41385307cd5ed4dc9ea700cea71b1a4f2f4d32688fffa9175c3e` |
| Loaded Core 2.5 library | `32e3c3b254d239b1d86c8fa461c1bc1c87857db5bd9bb050286d0ebfd1534fda` |
| Native h2load generator | `5090ade148c09fd5b692cefabbfb1b6e219066c5e14b190205ab15f22c507720` |

[Window, admission rules and replay limits](benchmark-rpi5.md#rust)

## Latest C++ measurement

On 26 December 2026 the native C++ host returned 1,550,010 HTTP 200 responses
in ten seconds after a separate five-second warm-up. The client recorded
zero failures, errors or timeouts. The CPU started at 38.05°C, peaked at
41.90°C and ended at 41.35°C with no throttling.

The [C++ table](README.md#native-c-host) shows this single run first.
The `latest_cpp_run` record in the [release evidence](release-confirmation-evidence-rpi5.json)
contains its latency histogram, resource samples and loaded image hashes.
It uses the same C++ executable and Core 2.5.0 library as the two five-run
series. Both series and their statistics remain unchanged.

## Averages

The [Rust candidate](#rust) averaged **96,245.00 req/s** and **76,008.00
requests per server CPU-second** across two windows. Pooled p99 was
**0.752 ms**. The table below covers the original campaigns.

Each row uses every qualified ten-second window in the indicated campaign.
Mean req/s equals the total number of responses divided by the total measured
time. Mean req/CPU-s averages each run's responses per server CPU-second.
Pooled p99 uses the combined response latency frequencies. The multi-run tables
report medians. The 40-second JVM checks are separate.

| Campaign | Fixture | Runs | Mean req/s | Mean req/CPU-s | Pooled p99 (ms) |
| --- | --- | --- | --- | ---: | ---: |
| Release confirmation | Native C | 5 | 155,018.18 | 78,937.85 | 0.645 |
| Release confirmation | Native C++ | 5 | 153,674.24 | 78,229.52 | 0.653 |
| Release confirmation | CoAkka Go | 3 | 92,209.00 | 62,942.15 | 1.115 |
| Release confirmation | CoAkka Node.js | 5 | 86,095.94 | 44,364.87 | 1.064 |
| Release confirmation | CoAkka Bun | 5 | 81,116.26 | 43,337.98 | 1.956 |
| Release confirmation | CoAkka Python | 5 | 71,917.26 | 39,751.07 | 1.217 |
| Release confirmation | CoAkka JVM | 5 | 82,410.42 | 69,869.68 | 1.043 |
| Release confirmation | CoAkka C# | 3 | 93,533.00 | 69,506.94 | 0.799 |
| Release confirmation | CoAkka Swift | 5 | 95,894.40 | 59,854.43 | 0.920 |
| Framework comparison | CoAkka Go | 3 | 93,561.93 | 63,767.65 | 1.082 |
| Framework comparison | Chi 5.3.2 | 3 | 89,069.63 | 45,472.70 | 2.222 |
| Framework comparison | Gin 1.12.0 | 3 | 91,320.07 | 46,808.49 | 2.336 |
| Framework comparison | CoAkka Node.js | 3 | 86,487.47 | 44,890.51 | 0.987 |
| Framework comparison | Express 5.2.1 | 3 | 5,244.00 | 4,851.46 | 19.512 |
| Framework comparison | Fastify 5.12.4 | 3 | 16,869.60 | 16,938.19 | 4.194 |
| Framework comparison | CoAkka Bun | 5 | 81,574.44 | 43,510.87 | 1.931 |
| Framework comparison | Elysia 1.4.30 | 3 | 45,861.40 | 45,807.76 | 2.116 |
| Framework comparison | Hono 4.13.7 | 3 | 40,686.80 | 40,763.95 | 2.458 |
| Framework comparison | CoAkka Python | 5 | 71,783.40 | 39,951.81 | 1.222 |
| Framework comparison | FastAPI 0.141.1 + Uvicorn 0.52.4 | 3 | 28,772.97 | 14,474.91 | 4.046 |
| Framework comparison | Starlette 1.6.0 + Uvicorn 0.52.4 | 3 | 48,644.97 | 24,479.59 | 2.244 |
| Framework comparison | CoAkka C# | 3 | 93,595.83 | 70,444.91 | 0.776 |
| Framework comparison | ASP.NET Core Minimal APIs + Kestrel | 3 | 85,360.23 | 43,946.10 | 1.707 |
| Framework comparison | CoAkka Swift | 5 | 95,655.54 | 60,717.04 | 0.909 |
| Framework comparison | Vapor | 3 | 20,741.30 | 10,429.28 | 5.633 |
| Framework comparison | Hummingbird | 3 | 30,434.03 | 15,318.84 | 7.612 |
| Bun.serve() paired comparison | CoAkka Bun | 5 | 81,653.76 | 43,480.28 | 1.953 |
| Bun.serve() paired comparison | Bun.serve() | 3 | 39,856.80 | 39,925.25 | 2.531 |
| JVM framework comparison | CoAkka JVM | 3 | 82,844.53 | 71,751.88 | 0.816 |
| JVM framework comparison | Jetty 12.1.13 | 3 | 136,064.07 | 68,559.34 | 0.924 |
| JVM framework comparison | Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 3 | 51,037.83 | 25,708.91 | 1.549 |
| CPU efficiency | CoAkka Node.js | 5 | 86,417.14 | 44,643.30 | 0.984 |
| CPU efficiency | Fastify 5.12.4 | 3 | 17,152.50 | 17,131.55 | 4.120 |
| CPU efficiency | CoAkka Bun | 5 | 80,992.68 | 43,424.25 | 1.956 |
| CPU efficiency | Bun.serve() | 3 | 43,410.33 | 43,238.53 | 2.413 |

## Rechecks

The initial measurements prompted one more five-run series for 12 connector
profiles and one for native C++. The connector profiles had lower throughput
or lower CPU efficiency than the earlier release. The extra native series
checked the gap between C++ and C. C ran only in the initial five-run series.

For these profiles we selected the **higher mean of the two complete series**
after measuring them. We used requests per server CPU-second for the CPU
comparison and requests per second elsewhere. This favors higher results.
The summary tables show the median run of the chosen series. A higher mean
can coincide with a lower median. Controls kept their original run counts.

The temperatures below are the maximum start, measured peak and immediate
post-run readings from each series. All selected and alternate series passed
the temperature and throttling checks. These measurements do not establish
that temperature caused a difference.

The Swift test executable changed hash after rebuilding. Its source, locked
package, bridge and Core matched. Each series had a separate executable pin
before load. The two sets of Swift measurements remain separate.

The JSON for each campaign includes the selected observations in `runs`,
the other complete observations in `other_series` and the choices in
`selected_series`. The [replay guide](reproduction/README.md#replay-the-additional-coakka-measurements)
describes the five-run profiles.

| Campaign | Fixture | Unit | First mean (runs) | First start / peak / post °C | Recheck mean (runs) | Recheck start / peak / post °C | Selected |
| --- | --- | --- | --- | --- | ---: | ---: | --- |
| Release confirmation | Native C++ | req/s | 152,868.48 (5) | 41.90 / 45.20 / 43.55 | 153,674.24 (5) | 43.00 / 45.20 / 44.10 | Recheck |
| Release confirmation | CoAkka Go | req/s | 92,209.00 (3) | 41.90 / 43.55 / 41.90 | 91,985.80 (5) | 42.45 / 44.10 / 42.45 | Initial |
| Release confirmation | CoAkka Node.js | req/s | 86,092.62 (5) | 42.45 / 44.10 / 43.55 | 86,095.94 (5) | 42.45 / 44.10 / 43.00 | Recheck |
| Release confirmation | CoAkka Python | req/s | 71,855.18 (5) | 41.90 / 45.20 / 43.00 | 71,917.26 (5) | 42.45 / 45.20 / 44.10 | Recheck |
| Release confirmation | CoAkka C# | req/s | 93,533.00 (3) | 41.35 / 44.65 / 43.55 | 92,529.76 (5) | 42.45 / 45.20 / 43.55 | Initial |
| Release confirmation | CoAkka Swift | req/s | 95,666.23 (3) | 42.45 / 44.10 / 43.00 | 95,894.40 (5) | 42.45 / 44.10 / 44.10 | Recheck |
| Framework comparison | CoAkka Bun | req/s | 81,314.60 (3) | 40.25 / 42.45 / 40.80 | 81,574.44 (5) | 42.45 / 44.10 / 42.45 | Recheck |
| Framework comparison | CoAkka Python | req/s | 71,672.08 (5) | 41.90 / 43.55 / 41.90 | 71,783.40 (5) | 41.90 / 44.10 / 42.45 | Recheck |
| Framework comparison | CoAkka C# | req/s | 93,595.83 (3) | 44.10 / 44.65 / 43.55 | 93,127.26 (5) | 44.10 / 45.20 / 44.65 | Initial |
| Framework comparison | CoAkka Swift | req/s | 95,015.20 (3) | 42.45 / 44.10 / 43.00 | 95,655.54 (5) | 42.45 / 44.10 / 42.45 | Recheck |
| Bun.serve() paired comparison | CoAkka Bun | req/s | 81,653.76 (5) | 41.35 / 43.00 / 41.90 | 79,664.16 (5) | 41.90 / 44.10 / 41.90 | Initial |
| CPU efficiency | CoAkka Node.js | req/CPU-s | 44,463.86 (5) | 41.90 / 44.10 / 43.00 | 44,643.30 (5) | 42.45 / 44.10 / 42.45 | Recheck |
| CPU efficiency | CoAkka Bun | req/CPU-s | 42,890.83 (5) | 41.90 / 43.00 / 42.45 | 43,424.25 (5) | 41.90 / 44.10 / 41.90 | Recheck |

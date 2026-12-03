# Raspberry Pi 5 benchmark reproduction report

This report records the public fixture walkthroughs run on December 3, 2026.
The published benchmark tables retain their original results and evidence.
[Reproduction guide](pi5-benchmark-quickstart.md) ·
[Published CoAkka Runtime results](../coakka-runtime/benchmark/README.md) ·
[Published CoAkka HTTP Runtime results](../coakka-http-runtime/benchmark/README.md)

- [Coverage and thermal admission](#coverage-and-thermal-admission)
- [Native C and C++ walkthrough](#native-c-and-c-walkthrough)
- [Native to Python walkthrough](#native-to-python-walkthrough)
- [Remaining receivers and frameworks](#remaining-receivers-and-frameworks)
- [Isolated temperature rechecks](#isolated-temperature-rechecks)

## Coverage and thermal admission

The physical Raspberry Pi 5 Model B Rev 1.1 ran arm64 Linux kernel
`6.18.50+rpt-rpi-2712`. The service used CPUs 0–1 and the generator used
CPUs 2–3. Traffic used real TCP over isolated loopback. The fixtures used
the public SDKs and connector packages. Each CPU percentage uses 100% for
one fully used core. RSS is in MiB, sampled per process or per owned process
group.

| Campaign | Fixtures exercised | Fixtures with complete timed medians |
| --- | ---: | ---: |
| CoAkka Runtime 3.3 at C8 and C64 | 14 | 13 |
| CoAkka HTTP Runtime 2.3.1 standard comparison | 27 | 23 |

The three walkthroughs retained **187 admitted turns** across the comparison,
release-confirmation and diagnostic profiles. Their highest measured temperature
was **49.05°C** and their throttling state was `throttled=0x0`. The runners
used a **49.60°C** cutoff for these original walkthroughs. The separate
recheck below applies the revised 50°C rule. Median tables require
three admitted turns for each fixture and profile.

| Fixture with missing turns | Admitted / required | Thermal rejects |
| --- | --- | ---: |
| Runtime Tauri | C8 1/3 and C64 2/3 | 2 |
| HTTP Jetty | 1/3 | 8 |
| HTTP Undertow | 0/3 | 9 |
| HTTP Vert.x | 0/3 | 9 |
| HTTP Kestrel | 2/3 | 6 |

Tauri is the CoAkka fixture with an incomplete timed cohort. CoAkka HTTP
native C and C++ had three and one thermal rejects respectively. HTTP
C# had one in release confirmation and two in the standard comparison.
HTTP Swift had one in release confirmation. These HTTP fixtures completed
their cohorts with admitted retries. The tables below keep each admitted
turn, including those from incomplete cohorts.

The original Kestrel campaign recorded three admitted turns and five thermal
rejects. Its published median uses the admitted turns.
[Published HTTP framework evidence](../coakka-http-runtime/benchmark/framework-evidence-rpi5.json)

## Native C and C++ walkthrough

The timed checkout was `315c7c22cb6ce65d67536cb3359c31d73df04470`.
The report commands were verified from clean checkout
`21c20afa5f3013ed3cece6e06eaa01e35fad9f0c`.

### Runtime 3.3

Core `16bdd692faf918d1a959c073ad20318392659f4b` with multiplex enabled by default and cache off. The C generator sends and validates 32-byte request and reply payloads inside Runtime envelopes. Each measured turn uses a five-second warm-up and a ten-second request window followed by drain.

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| c | 8 | 94,098.6 | 119.39 | 118.0 | 125.7 | 9.44 / 9.47 | 25.80 / 25.81 | 47.40 |
| c | 64 | 99,782.0 | 856.95 | 124.2 | 132.5 | 9.45 / 9.47 | 28.91 / 29.09 | 48.50 |
| cpp | 8 | 93,707.0 | 117.41 | 115.8 | 125.0 | 11.11 / 11.12 | 25.81 / 25.81 | 48.50 |
| cpp | 64 | 97,098.7 | 862.32 | 121.5 | 129.7 | 11.11 / 11.12 | 28.97 / 29.16 | 48.50 |

| Receiver | Concurrency | Turn | Round-trips/s | p99 (µs) | Round-trips | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| c | 8 | 1 | 94,098.6 | 123.43 | 941,001 | 45.20 |
| c | 8 | 2 | 93,713.0 | 119.39 | 937,143 | 47.40 |
| c | 8 | 3 | 94,766.3 | 117.78 | 947,675 | 47.40 |
| c | 64 | 1 | 98,656.2 | 865.65 | 986,680 | 46.85 |
| c | 64 | 2 | 99,782.0 | 856.95 | 997,933 | 47.40 |
| c | 64 | 3 | 100,089.4 | 854.26 | 1,001,011 | 48.50 |
| cpp | 8 | 1 | 93,413.8 | 117.41 | 934,154 | 47.95 |
| cpp | 8 | 2 | 94,005.2 | 118.06 | 940,063 | 48.50 |
| cpp | 8 | 3 | 93,707.0 | 116.91 | 937,083 | 48.50 |
| cpp | 64 | 1 | 94,977.1 | 886.50 | 949,891 | 48.50 |
| cpp | 64 | 2 | 97,376.2 | 856.65 | 973,876 | 47.95 |
| cpp | 64 | 3 | 97,098.7 | 862.32 | 971,095 | 48.50 |

### HTTP Runtime 2.3.1

Public SDK 2.3.0 with release seal `af7116c6`. The pinned h2load generator uses 64 persistent HTTP/1.1 connections, one outstanding request per connection, and validates HTTP 200 for `GET /fixed` with a 32-byte body. The measured window is ten seconds after a separate five-second warm-up. Reported p99 is from the median-throughput turn.

| Receiver | Median requests/s | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak | Client RSS steady / peak | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| native-c | 157,050.0 | 0.635 | 194.9 | 133.2 | 18.56 / 18.56 | 41.30 / 50.05 | 49.05 |
| native-cpp | 157,532.4 | 0.634 | 195.0 | 133.4 | 20.06 / 20.06 | 41.55 / 50.55 | 49.05 |

| Attempt | Outcome | Requests/s | p99 (ms) | HTTP 200 | Peak °C |
| --- | --- | ---: | ---: | ---: | ---: |
| 01-native-c-1 | thermal-rejected | — | — | — | 49.60 |
| 01-native-c-2 | thermal-rejected | — | — | — | 49.60 |
| 01-native-c-3 | admitted | 157,050.0 | 0.635 | 1,570,500 | 48.50 |
| 01-native-cpp-1 | admitted | 157,725.8 | 0.635 | 1,577,258 | 48.50 |
| 02-native-c-1 | thermal-rejected | — | — | — | 49.60 |
| 02-native-c-2 | admitted | 155,773.9 | 0.638 | 1,557,739 | 49.05 |
| 02-native-cpp-1 | thermal-rejected | — | — | — | 49.60 |
| 02-native-cpp-2 | admitted | 152,649.6 | 0.651 | 1,526,496 | 49.05 |
| 03-native-c-1 | admitted | 157,543.7 | 0.636 | 1,575,437 | 49.05 |
| 03-native-cpp-1 | admitted | 157,532.4 | 0.634 | 1,575,324 | 49.05 |

## Native to Python walkthrough

The Runtime checkout was `0ef577867d3d70b753fcaf225c2ae701db27d3e2`
and the HTTP checkout was `17f2b9c225a7d0521c63a60273557c82e62723d0`.
Both receivers used CPython 3.13.5.

### Runtime 3.3

Core `16bdd692faf918d1a959c073ad20318392659f4b` and the public Python 3.3.1 connector. The C client uses default multiplex, cache off, 32 B request/reply payloads inside envelopes, 5 s warm-up and 10 s of measured requests.

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| python | 8 | 69,749.8 | 189.97 | 136.9 | 97.0 | 36.14 / 36.14 | 25.81 / 25.81 | 47.95 |
| python | 64 | 62,983.3 | 1259.16 | 114.2 | 87.8 | 36.14 / 36.14 | 29.12 / 29.33 | 47.40 |

| Concurrency | Turn | Round-trips/s | p99 (µs) | Round-trips | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: |
| C8 | 1 | 68,351.4 | 189.97 | 683,524 | 45.20 |
| C8 | 2 | 69,749.8 | 219.45 | 697,507 | 47.40 |
| C8 | 3 | 71,575.0 | 179.15 | 715,760 | 47.95 |
| C64 | 1 | 67,714.3 | 1213.62 | 677,233 | 45.75 |
| C64 | 2 | 62,983.3 | 1259.16 | 629,916 | 46.30 |
| C64 | 3 | 62,073.0 | 1278.09 | 620,809 | 47.40 |

### HTTP Runtime 2.3.1

Public Core SDK 2.3.0 (release seal `af7116c6`) and the public Python wheel 2.3.1. h2load uses 64 HTTP/1.1 connections with one outstanding request per connection. The fixture responds to `GET /fixed` with a 32 B body. Each run uses a separate five-second warm-up and a ten-second measured window. Reported p99 is from the median-throughput turn.

| Median requests/s | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak | Client RSS steady / peak | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 73,228.1 | 1.194 | 179.9 | 75.8 | 46.58 / 46.58 | 25.80 / 39.59 | 47.40 |

| Attempt | Outcome | Requests/s | p99 (ms) | HTTP 200 | Peak °C |
| --- | --- | ---: | ---: | ---: | ---: |
| 01-python-coakka-1 | admitted | 73,367.8 | 1.174 | 733,678 | 46.85 |
| 02-python-coakka-1 | admitted | 73,228.1 | 1.194 | 732,281 | 47.40 |
| 03-python-coakka-1 | admitted | 73,156.4 | 1.181 | 731,564 | 47.40 |

## Remaining receivers and frameworks

The timed checkout was `07da851ad805d3924588cc1ba01d140ae7434f35`.
Zig produced six admitted timed turns. Its summary was regenerated from
the original receipts and the observer correction passed smoke at C8 and C64
from public checkout `ea0122d60ac5de640dc3928a8732fcb6e86c5a27`.

HTTP standard comparisons, release confirmation, JavaScript CPU-efficiency
and the Kotlin 40-second warm-up diagnostic retain separate profiles. The
warm-up diagnostic contains one admitted turn. Both Bun-pair fixtures
also passed the separate smoke.

### Runtime 3.3

The C generator sends 32 B request and reply payloads to the public Runtime 3.3.1 receiver. The measured cohort calls for three turns each at C8 and C64. The Electron and Tauri rows use their documented 32 B intent encodings.

#### Bun

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bun | 8 | 56,056.7 | 389.63 | 138.4 | 83.9 | 70.22 / 71.55 | 25.81 / 25.81 | 47.40 |
| bun | 64 | 54,525.0 | 1735.73 | 136.7 | 82.9 | 70.16 / 70.86 | 28.98 / 29.20 | 48.50 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 55,959.0 | 389.63 | 46.30 |
| 1 | 64 | pass | 54,525.0 | 1735.73 | 47.40 |
| 2 | 8 | pass | 56,056.7 | 389.89 | 47.40 |
| 2 | 64 | pass | 54,181.2 | 1736.76 | 47.95 |
| 3 | 8 | pass | 56,454.7 | 380.07 | 47.40 |
| 3 | 64 | pass | 54,647.4 | 1732.67 | 48.50 |

#### C#

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| csharp | 8 | 82,558.4 | 214.46 | 126.6 | 112.6 | 55.48 / 57.34 | 25.80 / 25.81 | 48.50 |
| csharp | 64 | 83,456.1 | 1082.30 | 120.5 | 112.4 | 55.36 / 55.42 | 28.95 / 29.14 | 48.50 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 81,010.1 | 220.69 | 47.95 |
| 1 | 64 | pass | 84,101.0 | 1072.95 | 48.50 |
| 2 | 8 | pass | 83,824.6 | 210.72 | 48.50 |
| 2 | 64 | pass | 83,456.1 | 1082.30 | 47.95 |
| 3 | 8 | pass | 82,558.4 | 214.46 | 47.95 |
| 3 | 64 | pass | 80,005.9 | 1098.41 | 48.50 |

#### Electron

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| electron | 8 | 7,237.4 | 3690.98 | 127.8 | 28.6 | 608.25 / 610.44 | 25.88 / 25.89 | 46.85 |
| electron | 64 | 7,153.7 | 13836.17 | 128.6 | 26.7 | 608.11 / 610.34 | 28.55 / 28.56 | 46.30 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 7,237.4 | 3690.98 | 46.85 |
| 1 | 64 | pass | 7,153.7 | 14007.06 | 46.30 |
| 2 | 8 | pass | 7,294.3 | 3774.52 | 46.85 |
| 2 | 64 | pass | 7,277.2 | 13732.09 | 46.30 |
| 3 | 8 | pass | 6,861.4 | 3607.76 | 46.30 |
| 3 | 64 | pass | 7,077.1 | 13836.17 | 46.30 |

#### Go

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| go | 8 | 83,566.8 | 148.56 | 120.3 | 112.9 | 21.50 / 23.12 | 25.81 / 25.81 | 47.40 |
| go | 64 | 86,043.7 | 1040.24 | 121.8 | 115.5 | 21.50 / 23.86 | 28.94 / 29.09 | 47.95 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 83,540.1 | 188.83 | 45.20 |
| 1 | 64 | pass | 86,043.7 | 1040.24 | 46.85 |
| 2 | 8 | pass | 86,358.7 | 143.33 | 47.40 |
| 2 | 64 | pass | 84,808.9 | 1040.85 | 47.40 |
| 3 | 8 | pass | 83,566.8 | 148.56 | 47.40 |
| 3 | 64 | pass | 86,336.1 | 1032.43 | 47.95 |

#### JVM

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| jvm | 8 | 81,804.4 | 191.69 | 121.1 | 109.3 | 106.61 / 115.48 | 25.81 / 25.81 | 48.50 |
| jvm | 64 | 82,438.2 | 983.17 | 119.7 | 111.1 | 107.06 / 128.75 | 28.98 / 29.09 | 48.50 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 81,804.4 | 149.20 | 48.50 |
| 1 | 64 | pass | 82,870.0 | 981.52 | 48.50 |
| 2 | 8 | pass | 81,880.7 | 191.69 | 47.95 |
| 2 | 64 | pass | 82,438.2 | 983.17 | 47.95 |
| 3 | 8 | pass | 76,471.1 | 224.69 | 48.50 |
| 3 | 64 | pass | 80,143.6 | 1000.62 | 48.50 |

#### Mojo

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| mojo | 8 | 93,692.3 | 124.00 | 132.3 | 125.9 | 41.36 / 41.38 | 25.81 / 25.81 | 48.50 |
| mojo | 64 | 91,901.0 | 929.80 | 119.9 | 121.6 | 41.33 / 41.36 | 28.91 / 29.08 | 48.50 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 93,548.8 | 125.39 | 47.95 |
| 1 | 64 | pass | 91,901.0 | 925.62 | 47.95 |
| 2 | 8 | pass | 93,692.3 | 124.00 | 48.50 |
| 2 | 64 | pass | 90,823.1 | 944.19 | 47.95 |
| 3 | 8 | pass | 94,694.8 | 120.02 | 48.50 |
| 3 | 64 | pass | 92,456.2 | 929.80 | 48.50 |

#### Node.js

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| node | 8 | 53,958.1 | 279.65 | 138.0 | 81.7 | 67.19 / 68.22 | 25.81 / 25.81 | 47.95 |
| node | 64 | 52,614.9 | 2205.17 | 134.3 | 81.6 | 67.27 / 67.70 | 29.06 / 29.30 | 48.50 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 53,958.1 | 279.02 | 47.40 |
| 1 | 64 | pass | 53,014.0 | 2242.36 | 48.50 |
| 2 | 8 | pass | 53,752.1 | 279.65 | 47.40 |
| 2 | 64 | pass | 52,614.9 | 2178.80 | 47.40 |
| 3 | 8 | pass | 54,461.6 | 280.50 | 47.95 |
| 3 | 64 | pass | 52,514.7 | 2205.17 | 47.95 |

#### Rust

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| rust | 8 | 69,609.3 | 191.37 | 117.5 | 133.9 | 22.83 / 22.84 | 25.89 / 25.89 | 49.05 |
| rust | 64 | 70,042.5 | 1237.30 | 110.9 | 132.2 | 22.81 / 22.84 | 28.34 / 28.84 | 49.05 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 68,129.7 | 195.15 | 48.50 |
| 1 | 64 | pass | 66,391.3 | 1319.17 | 49.05 |
| 2 | 8 | pass | 70,041.4 | 190.09 | 49.05 |
| 2 | 64 | pass | 70,042.5 | 1237.30 | 48.50 |
| 3 | 8 | pass | 69,609.3 | 191.37 | 48.50 |
| 3 | 64 | pass | 70,267.7 | 1234.84 | 48.50 |

#### Swift

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| swift | 8 | 85,854.3 | 195.52 | 126.5 | 115.7 | 27.00 / 27.00 | 25.80 / 25.81 | 48.50 |
| swift | 64 | 87,047.6 | 958.34 | 123.8 | 117.2 | 27.00 / 27.00 | 28.95 / 29.12 | 48.50 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 86,708.0 | 195.52 | 47.95 |
| 1 | 64 | pass | 87,503.7 | 946.08 | 48.50 |
| 2 | 8 | pass | 84,808.3 | 133.15 | 48.50 |
| 2 | 64 | pass | 86,604.1 | 961.41 | 48.50 |
| 3 | 8 | pass | 85,854.3 | 198.32 | 47.95 |
| 3 | 64 | pass | 87,047.6 | 958.34 | 48.50 |

#### Tauri initial attempt

The Tauri fixture serves static HTML. Its JSON intent handler compares the
request payload and clones a fixed reply. During each measured round trip,
the native generator formats the message ID, encodes the envelope, receives
and checks the 32 B reply, and records a latency sample. It sorts the samples
after the measured phase. The colder-start recheck uses this same work.
[Tauri handler](../coakka-runtime/benchmark/reproduction/apps/extended/tauri/app/src/hosts.rs#L43-L54) ·
[Native generator](../coakka-runtime/benchmark/reproduction/native_client.c#L121-L162) ·
[Static test page](../coakka-runtime/benchmark/reproduction/apps/extended/tauri/app/frontend/index.html)

A complete summary is unavailable for this attempt.

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | thermal-rejected | — | — | 48.50 |

#### Tauri cooler-start retry

A complete summary is unavailable for this attempt.

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 55,716.5 | 261.19 | 48.50 |
| 1 | 64 | pass | 48,445.8 | 2249.26 | 47.40 |
| 2 | 8 | thermal-rejected | — | — | 48.50 |
| 2 | 64 | pass | 47,397.1 | 2231.71 | 47.95 |

#### Zig

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| zig | 8 | 92,480.8 | 120.32 | 126.2 | 123.2 | 25.78 / 25.81 | 25.80 / 25.81 | 48.50 |
| zig | 64 | 91,523.9 | 926.30 | 120.5 | 120.3 | 25.80 / 25.81 | 28.94 / 29.12 | 48.50 |

| Turn | Concurrency | Status | Round-trips/s | p99 (µs) | Peak °C |
| ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8 | pass | 93,066.6 | 120.06 | 48.50 |
| 1 | 64 | pass | 90,045.7 | 946.15 | 47.40 |
| 2 | 8 | pass | 90,336.1 | 122.85 | 48.50 |
| 2 | 64 | pass | 91,523.9 | 924.84 | 48.50 |
| 3 | 8 | pass | 92,480.8 | 120.32 | 48.50 |
| 3 | 64 | pass | 92,572.9 | 926.30 | 48.50 |

### HTTP Runtime 2.3.1

All cohorts use the pinned h2load generator, HTTP/1.1, 64 persistent connections and a fixed 32 B response. Profiles are reported separately. Three-turn p99 comes from the median-throughput turn. Diagnostics retain their individual results.

#### Bun comparison

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| bun-coakka | 3 | 80,500.0 | 1.941 | 186.2 / 78.0 | 74.66 / 42.59 | 47.40 |
| bun-elysia | 3 | 43,908.1 | 2.195 | 100.1 / 53.1 | 58.66 / 29.55 | 45.20 |
| bun-hono | 3 | 45,220.2 | 2.249 | 99.9 / 53.6 | 54.19 / 29.55 | 45.20 |
| bun-direct | 3 | 38,080.8 | 2.556 | 99.8 / 46.2 | 46.64 / 28.55 | 45.20 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-bun-coakka-1 | admitted | 80,626.7 | 1.840 | 47.40 |  |
| 01-bun-direct-1 | admitted | 38,080.8 | 2.556 | 44.10 |  |
| 01-bun-elysia-1 | admitted | 46,663.8 | 2.117 | 45.20 |  |
| 01-bun-hono-1 | admitted | 44,609.8 | 2.248 | 45.20 |  |
| 02-bun-coakka-1 | admitted | 79,535.8 | 1.961 | 46.85 |  |
| 02-bun-direct-1 | admitted | 37,115.7 | 2.589 | 44.10 |  |
| 02-bun-elysia-1 | admitted | 43,908.1 | 2.195 | 44.65 |  |
| 02-bun-hono-1 | admitted | 45,220.2 | 2.249 | 45.20 |  |
| 03-bun-coakka-1 | admitted | 80,500.0 | 1.941 | 47.40 |  |
| 03-bun-direct-1 | admitted | 43,349.9 | 2.356 | 45.20 |  |
| 03-bun-elysia-1 | admitted | 42,827.9 | 2.255 | 45.20 |  |
| 03-bun-hono-1 | admitted | 45,499.0 | 2.235 | 45.20 |  |

#### C# comparison

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| csharp-coakka | 3 | 94,359.2 | 0.807 | 135.6 / 93.8 | 60.38 / 47.55 | 49.05 |
| csharp-kestrel | 2 | — | — | — | — | — |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-csharp-coakka-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-csharp-coakka-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-csharp-coakka-3 | admitted | 94,359.2 | 0.807 | 48.50 |  |
| 01-csharp-kestrel-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-csharp-kestrel-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-csharp-kestrel-3 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-csharp-coakka-1 | admitted | 93,311.0 | 0.840 | 48.50 |  |
| 02-csharp-kestrel-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-csharp-kestrel-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-csharp-kestrel-3 | admitted | 88,030.6 | 1.406 | 48.50 |  |
| 03-csharp-coakka-1 | admitted | 94,712.8 | 0.811 | 49.05 |  |
| 03-csharp-kestrel-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-csharp-kestrel-2 | admitted | 50,007.6 | 4.677 | 48.50 |  |

#### Go comparison

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| go-coakka | 3 | 91,984.9 | 1.225 | 149.0 / 91.8 | 26.36 / 46.55 | 48.50 |
| go-chi | 3 | 89,154.4 | 2.216 | 195.7 / 96.7 | 14.23 / 45.59 | 49.05 |
| go-gin | 3 | 89,237.3 | 2.373 | 195.4 / 96.3 | 16.95 / 46.05 | 49.05 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-go-chi-1 | admitted | 89,154.4 | 2.216 | 49.05 |  |
| 01-go-coakka-1 | admitted | 91,984.9 | 1.225 | 48.50 |  |
| 01-go-gin-1 | admitted | 89,029.4 | 2.396 | 49.05 |  |
| 02-go-chi-1 | admitted | 88,964.7 | 2.216 | 48.50 |  |
| 02-go-coakka-1 | admitted | 92,119.8 | 1.201 | 47.95 |  |
| 02-go-gin-1 | admitted | 89,686.6 | 2.349 | 48.50 |  |
| 03-go-chi-1 | admitted | 89,814.0 | 2.167 | 48.50 |  |
| 03-go-coakka-1 | admitted | 90,116.1 | 1.226 | 47.95 |  |
| 03-go-gin-1 | admitted | 89,237.3 | 2.373 | 47.95 |  |

#### JavaScript CPU-efficiency profile

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| node-coakka | 3 | 85,824.2 | 1.018 | 192.1 / 77.8 | 74.52 / 50.09 | 47.95 |
| node-fastify | 3 | 16,551.2 | 4.220 | 100.1 / 21.7 | 87.70 / 21.59 | 45.20 |
| bun-coakka | 3 | 78,663.9 | 1.974 | 186.0 / 78.7 | 73.50 / 50.05 | 47.40 |
| bun-direct | 3 | 38,446.9 | 2.550 | 100.4 / 46.7 | 46.62 / 39.09 | 45.20 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-bun-coakka-1 | admitted | 63,458.2 | 2.056 | 46.85 |  |
| 01-bun-direct-1 | admitted | 38,446.9 | 2.550 | 44.65 |  |
| 01-node-coakka-1 | admitted | 86,232.6 | 0.975 | 47.40 |  |
| 01-node-fastify-1 | admitted | 16,551.2 | 4.220 | 44.65 |  |
| 02-bun-coakka-1 | admitted | 78,663.9 | 1.974 | 47.40 |  |
| 02-bun-direct-1 | admitted | 38,402.2 | 2.565 | 44.10 |  |
| 02-node-coakka-1 | admitted | 85,824.2 | 1.018 | 47.40 |  |
| 02-node-fastify-1 | admitted | 16,732.0 | 4.169 | 45.20 |  |
| 03-bun-coakka-1 | admitted | 79,705.7 | 1.670 | 47.40 |  |
| 03-bun-direct-1 | admitted | 47,285.5 | 2.239 | 45.20 |  |
| 03-node-coakka-1 | admitted | 85,691.8 | 0.988 | 47.95 |  |
| 03-node-fastify-1 | admitted | 16,207.3 | 4.303 | 44.65 |  |

#### JVM comparison

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| kotlin-coakka | 3 | 81,295.3 | 0.829 | 116.5 / 79.6 | 241.56 / 43.05 | 49.05 |
| kotlin-jetty | 1 | — | — | — | — | — |
| kotlin-undertow | 0 | — | — | — | — | — |
| kotlin-vertx | 0 | — | — | — | — | — |
| kotlin-webflux | 3 | 50,702.8 | 1.508 | 198.6 / 61.4 | 385.55 / 31.59 | 49.05 |
| kotlin-mvc-tomcat | 3 | 16,384.4 | 108.165 | 198.7 / 21.6 | 241.77 / 19.05 | 49.05 |
| jvm-tomcat-direct | 3 | 64,520.4 | 1.941 | 173.7 / 78.5 | 266.92 / 37.05 | 49.05 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-jvm-tomcat-direct-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-jvm-tomcat-direct-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-jvm-tomcat-direct-3 | admitted | 64,520.4 | 1.941 | 49.05 |  |
| 01-kotlin-coakka-1 | admitted | 81,613.2 | 0.858 | 48.50 |  |
| 01-kotlin-jetty-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-kotlin-jetty-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-kotlin-jetty-3 | admitted | 93,020.5 | 1.145 | 49.05 |  |
| 01-kotlin-mvc-tomcat-1 | admitted | 18,313.9 | 100.147 | 48.50 |  |
| 01-kotlin-undertow-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-kotlin-undertow-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-kotlin-undertow-3 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-kotlin-vertx-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-kotlin-vertx-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-kotlin-vertx-3 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-kotlin-webflux-1 | admitted | 49,854.4 | 1.583 | 48.50 |  |
| 02-jvm-tomcat-direct-1 | admitted | 67,058.5 | 1.828 | 49.05 |  |
| 02-kotlin-coakka-1 | admitted | 81,061.3 | 0.834 | 48.50 |  |
| 02-kotlin-jetty-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-jetty-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-jetty-3 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-mvc-tomcat-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-mvc-tomcat-2 | admitted | 15,033.3 | 105.288 | 49.05 |  |
| 02-kotlin-undertow-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-undertow-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-undertow-3 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-vertx-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-vertx-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-vertx-3 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-webflux-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-webflux-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 02-kotlin-webflux-3 | admitted | 50,702.8 | 1.508 | 49.05 |  |
| 03-jvm-tomcat-direct-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-jvm-tomcat-direct-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-jvm-tomcat-direct-3 | admitted | 63,903.3 | 1.811 | 48.50 |  |
| 03-kotlin-coakka-1 | admitted | 81,295.3 | 0.829 | 49.05 |  |
| 03-kotlin-jetty-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-jetty-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-jetty-3 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-mvc-tomcat-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-mvc-tomcat-2 | admitted | 16,384.4 | 108.165 | 48.50 |  |
| 03-kotlin-undertow-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-undertow-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-undertow-3 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-vertx-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-vertx-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-vertx-3 | thermal-rejected | — | — | 50.15 | ThermalLimit('timed hit thermal cutoff at 50.15 C') |
| 03-kotlin-webflux-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-webflux-2 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-kotlin-webflux-3 | admitted | 51,319.2 | 1.495 | 49.05 |  |

#### Kotlin CoAkka 40-second warm-up diagnostic

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| kotlin-coakka | 1 | — | — | — | — | — |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-kotlin-coakka-1 | admitted | 81,982.4 | 0.921 | 49.05 |  |

#### Node.js comparison

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| node-coakka | 3 | 86,612.4 | 0.970 | 191.2 / 79.6 | 74.27 / 45.05 | 47.95 |
| node-express | 3 | 5,248.2 | 19.276 | 108.2 / 7.5 | 131.89 / 14.05 | 44.65 |
| node-fastify | 3 | 16,619.0 | 4.188 | 99.5 / 21.7 | 87.22 / 18.05 | 44.65 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-node-coakka-1 | admitted | 85,557.9 | 1.000 | 47.95 |  |
| 01-node-express-1 | admitted | 5,248.2 | 19.276 | 44.65 |  |
| 01-node-fastify-1 | admitted | 16,653.0 | 4.196 | 44.65 |  |
| 02-node-coakka-1 | admitted | 87,171.6 | 1.244 | 47.40 |  |
| 02-node-express-1 | admitted | 5,181.9 | 19.505 | 44.10 |  |
| 02-node-fastify-1 | admitted | 16,619.0 | 4.188 | 44.10 |  |
| 03-node-coakka-1 | admitted | 86,612.4 | 0.970 | 47.40 |  |
| 03-node-express-1 | admitted | 5,267.3 | 19.191 | 44.65 |  |
| 03-node-fastify-1 | admitted | 16,605.3 | 4.194 | 43.55 |  |

#### Python comparison

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| python-coakka | 3 | 72,911.6 | 1.183 | 179.8 / 75.9 | 46.62 / 39.59 | 47.40 |
| python-fastapi | 3 | 28,932.9 | 3.846 | 198.6 / 28.9 | 127.09 / 23.09 | 47.40 |
| python-starlette | 3 | 49,031.5 | 2.209 | 198.7 / 46.7 | 96.97 / 30.59 | 47.40 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-python-coakka-1 | admitted | 72,911.6 | 1.183 | 47.40 |  |
| 01-python-fastapi-1 | admitted | 28,756.7 | 3.898 | 47.40 |  |
| 01-python-starlette-1 | admitted | 49,513.3 | 2.245 | 47.40 |  |
| 02-python-coakka-1 | admitted | 72,362.8 | 1.202 | 47.40 |  |
| 02-python-fastapi-1 | admitted | 28,932.9 | 3.846 | 46.85 |  |
| 02-python-starlette-1 | admitted | 49,031.5 | 2.209 | 47.40 |  |
| 03-python-coakka-1 | admitted | 73,270.2 | 1.200 | 47.40 |  |
| 03-python-fastapi-1 | admitted | 29,051.1 | 3.768 | 47.40 |  |
| 03-python-starlette-1 | admitted | 48,366.2 | 2.319 | 47.40 |  |

#### Swift comparison

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| swift-coakka | 3 | 96,395.3 | 0.897 | 157.9 / 92.5 | 30.83 / 48.55 | 47.95 |
| swift-vapor | 3 | 20,981.2 | 6.809 | 198.8 / 26.2 | 29.98 / 20.59 | 47.40 |
| swift-hummingbird | 3 | 28,452.5 | 7.978 | 198.6 / 36.5 | 29.77 / 25.55 | 47.40 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-swift-coakka-1 | admitted | 96,455.8 | 0.908 | 47.95 |  |
| 01-swift-hummingbird-1 | admitted | 36,083.5 | 4.563 | 47.40 |  |
| 01-swift-vapor-1 | admitted | 20,981.2 | 6.809 | 47.40 |  |
| 02-swift-coakka-1 | admitted | 96,395.3 | 0.897 | 47.40 |  |
| 02-swift-hummingbird-1 | admitted | 28,452.5 | 7.978 | 46.85 |  |
| 02-swift-vapor-1 | admitted | 20,593.4 | 5.622 | 47.40 |  |
| 03-swift-coakka-1 | admitted | 96,128.4 | 0.896 | 47.95 |  |
| 03-swift-hummingbird-1 | admitted | 27,189.4 | 8.556 | 47.40 |  |
| 03-swift-vapor-1 | admitted | 21,928.9 | 5.539 | 46.85 |  |

#### Go, Node.js, Bun and JVM release confirmation

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| go-coakka | 3 | 91,750.4 | 1.203 | 147.8 / 91.4 | 26.11 / 47.05 | 48.50 |
| kotlin-coakka | 3 | 80,773.7 | 1.122 | 117.7 / 78.6 | 245.86 / 42.59 | 48.50 |
| node-coakka | 3 | 85,269.7 | 0.990 | 191.2 / 78.8 | 73.77 / 44.55 | 48.50 |
| bun-coakka | 3 | 79,810.8 | 1.959 | 186.1 / 78.2 | 75.06 / 42.55 | 48.50 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-bun-coakka-1 | admitted | 79,810.8 | 1.959 | 47.95 |  |
| 01-go-coakka-1 | admitted | 92,329.8 | 1.213 | 47.95 |  |
| 01-kotlin-coakka-1 | admitted | 80,773.7 | 1.122 | 48.50 |  |
| 01-node-coakka-1 | admitted | 85,269.7 | 0.990 | 48.50 |  |
| 02-bun-coakka-1 | admitted | 82,352.5 | 1.590 | 48.50 |  |
| 02-go-coakka-1 | admitted | 91,750.4 | 1.203 | 48.50 |  |
| 02-kotlin-coakka-1 | admitted | 79,048.4 | 1.275 | 48.50 |  |
| 02-node-coakka-1 | admitted | 84,913.1 | 1.508 | 47.95 |  |
| 03-bun-coakka-1 | admitted | 78,346.7 | 1.971 | 47.95 |  |
| 03-go-coakka-1 | admitted | 91,620.5 | 1.202 | 47.40 |  |
| 03-kotlin-coakka-1 | admitted | 81,058.4 | 0.878 | 47.40 |  |
| 03-node-coakka-1 | admitted | 85,577.5 | 0.988 | 48.50 |  |

#### C# release confirmation

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| csharp-coakka | 3 | 92,948.5 | 0.812 | 135.1 / 93.1 | 60.36 / 47.11 | 49.05 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-csharp-coakka-1 | admitted | 92,474.7 | 0.875 | 49.05 |  |
| 02-csharp-coakka-1 | admitted | 92,948.5 | 0.812 | 49.05 |  |
| 03-csharp-coakka-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 03-csharp-coakka-2 | admitted | 93,120.0 | 0.828 | 48.50 |  |

#### Swift release confirmation

| Fixture | Admitted turns | Median requests/s | p99 (ms) | Server / client CPU (%) | Server / client peak RSS (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| swift-coakka | 3 | 95,797.3 | 0.873 | 158.2 / 92.1 | 30.83 / 48.05 | 48.50 |

| Attempt | Outcome | Requests/s | p99 (ms) | Peak °C | Detail |
| --- | --- | ---: | ---: | ---: | --- |
| 01-swift-coakka-1 | thermal-rejected | — | — | 49.60 | ThermalLimit('timed hit thermal cutoff at 49.60 C') |
| 01-swift-coakka-2 | admitted | 95,185.5 | 0.921 | 48.50 |  |
| 02-swift-coakka-1 | admitted | 96,558.4 | 0.907 | 47.95 |  |
| 03-swift-coakka-1 | admitted | 95,797.3 | 0.873 | 47.95 |  |

## Isolated temperature rechecks

### Cooler checks under the earlier cutoff

These checks used a 38.50°C cooldown target and the earlier 49.60°C cutoff. The observed peak here is across all recorded phases after cooldown. A turn interrupted by the old cutoff has no replacement measurement.

| Fixture | Attempt | Outcome | Observed peak °C | Post °C | Requests/s | p99 (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| Kestrel | 01-csharp-kestrel-1 | admitted | 48.500 | 46.300 | 93,885.5 | 1.398 |
| Kestrel | 02-csharp-kestrel-1 | admitted | 47.400 | 46.300 | 50,495.7 | 2.503 |
| Kestrel | 03-csharp-kestrel-1 | thermal-rejected | 49.600 | — | — | — |
| Native C and C++ | 01-native-c-1 | admitted | 47.400 | 46.300 | 155,399.8 | 0.644 |
| Native C and C++ | 01-native-cpp-1 | admitted | 47.950 | 45.750 | 157,594.5 | 0.635 |
| Native C and C++ | 02-native-c-1 | admitted | 47.400 | 46.300 | 156,417.0 | 0.638 |
| Native C and C++ | 02-native-cpp-1 | admitted | 47.400 | 46.300 | 155,638.0 | 0.639 |
| Native C and C++ | 03-native-c-1 | admitted | 47.400 | 45.750 | 154,485.2 | 0.643 |
| Native C and C++ | 03-native-cpp-1 | admitted | 46.850 | 46.850 | 152,099.4 | 0.661 |

### Rechecks with the 50°C rule

The public checkout for these turns was `c81ec073d3eb9e92fac09a5c79f60c356ae5e985`. The same Pi and CPU split were used. HTTP used a cooldown target of 40°C or lower. Tauri used the 42°C Runtime default after a timeout at the colder 40°C target. Immediately before measurement the Pi must be below 50°C. A measured sample or the immediate post-run reading above 50°C excludes the turn. Exactly 50°C is eligible during or immediately after the measurement. Throttling must remain `throttled=0x0`. Dashes indicate measurements that are unavailable or excluded.

Pass `--start-at-most-millicelsius 40000` to the HTTP reproduction runner. Run Tauri through Runtime's `run-other-isolated.sh` at its default cooldown. Use `--same-connections` for the HTTP framework comparisons and add `--warmup-seconds 40 --rounds 1` for the separate Jetty and WebFlux check. The native, C# and Swift release-confirmation profiles use the default separate warm-up. See the [Pi reproduction guide](pi5-benchmark-quickstart.md) for SDK verification and fixture setup.

All 84 turns in the published Runtime 3.3 campaign were admitted. The Runtime recheck therefore covers Tauri from the later walkthrough. The earlier HTTP benchmark records temperature-related exclusions in the Kestrel, Tomcat, Jetty, Undertow, Vert.x and WebFlux profiles. When an earlier profile matches the walkthrough in fixture, workload and warm-up, one 50°C recheck cohort covers that profile for both. The 40-second Jetty and WebFlux cohorts preserve the distinct historical warm-up.

### CoAkka HTTP Runtime 2.3.1 rechecks

The native C and C++ checks use the five-second separate warm-up. The C# release confirmation uses a separate 30-second warm-up, and the Swift release confirmation uses a separate five-second warm-up. The comparison profiles keep the same 64 connections through warm-up and measurement. The Jetty and WebFlux 40-second profile appears separately as a one-round diagnostic outside the 30-second cohort medians.

Undertow and Vert.x each exceeded 50°C on at least two completed attempts under the new rule. Their further retries ended during cooldown, and the other 30-second profiles resumed from their verified receipts. The interrupted cooldown has no measured data. A Spring MVC attempt reported one more completion than started requests in h2load's totals. That attempt was excluded and the same round was replayed with the original request-accounting check.

| Profile | Receiver | Admitted | Median req/s | p99 (ms) |
| --- | --- | --- | --- | --- |
| kestrel | csharp-kestrel | 3/3 | 57,856.1 | 1.952 |
| native | native-c | 3/3 | 156,028.8 | 0.640 |
| native | native-cpp | 3/3 | 155,146.6 | 0.641 |
| csharp-release | csharp-coakka | 3/3 | 93,955.9 | 0.799 |
| csharp-comparison | csharp-coakka | 3/3 | 94,358.6 | 0.812 |
| jvm-comparison | kotlin-jetty | 1/3 | — | — |
| jvm-comparison | kotlin-undertow | 0/3 | — | — |
| jvm-comparison | kotlin-vertx | 0/3 | — | — |
| jvm-comparison | kotlin-webflux | 3/3 | 41,013.7 | 1.939 |
| jvm-comparison | kotlin-mvc-tomcat | 3/3 | 17,209.8 | 100.848 |
| jvm-comparison | jvm-tomcat-direct | 3/3 | 67,358.9 | 1.731 |
| historical-jvm-40 | kotlin-jetty | 1/1 | — | — |
| historical-jvm-40 | kotlin-webflux | 1/1 | — | — |
| swift-release | swift-coakka | 3/3 | 95,673.0 | 0.839 |

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kestrel | 01-csharp-kestrel-1 | admitted | 45.750 | 46.850 | 45.200 | 57,856.1 | 1.952 | 578,561 | 197.0 | 78.4 | 89.88 / 89.88 | 23.05 / 33.55 |
| kestrel | 02-csharp-kestrel-1 | admitted | 46.850 | 47.400 | 47.400 | 51,743.6 | 2.121 | 517,436 | 196.9 | 75.3 | 88.47 / 89.00 | 22.05 / 31.55 |
| kestrel | 03-csharp-kestrel-1 | admitted | 47.950 | 49.600 | 47.400 | 91,887.9 | 1.453 | 918,879 | 193.3 | 104.4 | 90.44 / 90.44 | 29.55 / 46.55 |
| native | 01-native-c-1 | admitted | 45.200 | 48.500 | 47.950 | 156,028.8 | 0.640 | 1,560,288 | 194.3 | 132.5 | 18.56 / 18.56 | 41.30 / 50.55 |
| native | 01-native-cpp-1 | admitted | 46.850 | 49.050 | 46.850 | 154,223.8 | 0.648 | 1,542,238 | 194.8 | 131.9 | 20.05 / 20.05 | 40.80 / 50.05 |
| native | 02-native-c-1 | admitted | 45.200 | 49.600 | 47.400 | 155,946.1 | 0.642 | 1,559,461 | 194.5 | 132.9 | 18.55 / 18.55 | 41.34 / 50.09 |
| native | 02-native-cpp-1 | admitted | 45.750 | 49.600 | 46.850 | 155,146.6 | 0.641 | 1,551,466 | 195.5 | 132.4 | 20.05 / 20.05 | 41.05 / 50.05 |
| native | 03-native-c-1 | admitted | 45.750 | 49.050 | 47.400 | 156,152.6 | 0.637 | 1,561,526 | 195.2 | 133.0 | 18.56 / 18.56 | 41.30 / 50.05 |
| native | 03-native-cpp-1 | admitted | 45.750 | 49.050 | 46.850 | 156,151.8 | 0.639 | 1,561,518 | 195.3 | 133.9 | 20.06 / 20.06 | 41.34 / 50.09 |
| csharp-release | 01-csharp-coakka-1 | admitted | 44.650 | 48.500 | 46.300 | 92,370.6 | 0.861 | 923,706 | 136.6 | 93.2 | 59.89 / 59.89 | 29.30 / 46.55 |
| csharp-release | 02-csharp-coakka-1 | admitted | 45.200 | 48.500 | 47.400 | 93,955.9 | 0.799 | 939,559 | 133.9 | 93.3 | 60.38 / 60.38 | 29.55 / 47.05 |
| csharp-release | 03-csharp-coakka-1 | admitted | 46.850 | 48.500 | 47.400 | 94,107.9 | 0.837 | 941,079 | 135.7 | 94.1 | 59.84 / 59.84 | 29.55 / 47.05 |
| csharp-comparison | 01-csharp-coakka-1 | admitted | 44.650 | 48.500 | 46.850 | 94,652.8 | 0.796 | 946,528 | 135.4 | 94.4 | 59.84 / 59.84 | 30.05 / 47.55 |
| csharp-comparison | 02-csharp-coakka-1 | admitted | 47.400 | 48.500 | 46.300 | 94,358.6 | 0.812 | 943,586 | 135.2 | 93.7 | 60.33 / 60.33 | 30.55 / 47.55 |
| csharp-comparison | 03-csharp-coakka-1 | admitted | 45.200 | 47.950 | 45.200 | 93,906.9 | 0.852 | 939,069 | 136.4 | 94.2 | 59.97 / 59.97 | 30.05 / 47.55 |
| jvm-comparison | 01-jvm-tomcat-direct-1 | admitted | 47.950 | 49.050 | 48.500 | 67,358.9 | 1.731 | 673,589 | 173.8 | 82.0 | 263.31 / 263.81 | 25.09 / 37.09 |
| jvm-comparison | 01-kotlin-jetty-1 | thermal-rejected (measured) | 49.050 | 51.800 | 49.600 | — | — | — | — | — | — | — |
| jvm-comparison | 01-kotlin-jetty-2 | admitted | 46.300 | 48.500 | 46.850 | 74,976.5 | 1.128 | 749,765 | 198.7 | 89.9 | 243.41 / 243.41 | 26.09 / 40.09 |
| jvm-comparison | 01-kotlin-mvc-tomcat-1 | admitted | 45.750 | 48.500 | 47.400 | 15,476.3 | 97.109 | 154,763 | 198.1 | 21.4 | 235.78 / 236.28 | 14.55 / 18.05 |
| jvm-comparison | 01-kotlin-undertow-1 | thermal-rejected (measured) | 49.600 | 51.800 | 50.150 | — | — | — | — | — | — | — |
| jvm-comparison | 01-kotlin-undertow-2 | thermal-rejected (start) | 50.150 | 51.800 | 51.250 | — | — | — | — | — | — | — |
| jvm-comparison | 01-kotlin-vertx-1 | thermal-rejected (start) | 51.250 | 52.900 | 49.600 | — | — | — | — | — | — | — |
| jvm-comparison | 01-kotlin-vertx-2 | thermal-rejected (start) | 50.700 | 52.900 | 50.700 | — | — | — | — | — | — | — |
| jvm-comparison | 01-kotlin-webflux-1 | admitted | 48.500 | 49.050 | 46.850 | 48,694.1 | 1.589 | 486,941 | 198.5 | 60.5 | 387.69 / 387.69 | 21.30 / 30.55 |
| jvm-comparison | 02-jvm-tomcat-direct-1 | admitted | 46.300 | 49.050 | 47.400 | 64,916.9 | 1.937 | 649,169 | 174.3 | 78.4 | 267.78 / 267.78 | 24.59 / 36.59 |
| jvm-comparison | 02-kotlin-jetty-1 | thermal-rejected (start) | 50.150 | 51.250 | 49.050 | — | — | — | — | — | — | — |
| jvm-comparison | 02-kotlin-jetty-2 | thermal-rejected (measured) | 48.500 | 50.700 | 47.950 | — | — | — | — | — | — | — |
| jvm-comparison | 02-kotlin-mvc-tomcat-1 | admitted | 45.200 | 47.950 | 46.300 | 17,209.8 | 100.848 | 172,098 | 198.3 | 23.3 | 243.53 / 244.03 | 14.59 / 18.59 |
| jvm-comparison | 02-kotlin-vertx-1 | thermal-rejected (start) | 51.250 | 52.350 | 51.250 | — | — | — | — | — | — | — |
| jvm-comparison | 02-kotlin-vertx-2 | interrupted before load | — | — | — | — | — | — | — | — | — | — |
| jvm-comparison | 02-kotlin-webflux-1 | admitted | 47.400 | 49.050 | 46.300 | 40,111.0 | 2.017 | 401,110 | 199.2 | 52.8 | 383.84 / 383.84 | 19.55 / 27.05 |
| jvm-comparison | 03-jvm-tomcat-direct-1 | admitted | 47.400 | 49.600 | 46.300 | 69,271.9 | 1.693 | 692,719 | 178.0 | 82.3 | 262.14 / 262.14 | 25.55 / 38.05 |
| jvm-comparison | 03-kotlin-jetty-1 | thermal-rejected (measured) | 47.950 | 50.700 | 48.500 | — | — | — | — | — | — | — |
| jvm-comparison | 03-kotlin-jetty-2 | thermal-rejected (measured) | 49.050 | 51.250 | 49.050 | — | — | — | — | — | — | — |
| jvm-comparison | 03-kotlin-mvc-tomcat-1 | rejected (request accounting) | — | — | 45.750 | — | — | — | — | — | — | — |
| jvm-comparison | 03-kotlin-mvc-tomcat-2 | admitted | 46.850 | 48.500 | 46.850 | 17,853.8 | 99.347 | 178,538 | 198.4 | 23.3 | 241.92 / 241.92 | 15.05 / 18.55 |
| jvm-comparison | 03-kotlin-webflux-1 | admitted | 47.950 | 49.600 | 45.750 | 41,013.7 | 1.939 | 410,137 | 199.1 | 52.7 | 384.70 / 384.70 | 19.84 / 27.59 |
| historical-jvm-40 | 01-kotlin-jetty-1 | admitted | 48.500 | 49.600 | 47.400 | 91,052.1 | 1.043 | 910,521 | 199.8 | 103.4 | 245.73 / 245.73 | 29.09 / 45.59 |
| historical-jvm-40 | 01-kotlin-webflux-1 | admitted | 47.950 | 49.600 | 46.850 | 50,587.3 | 1.528 | 505,873 | 198.3 | 61.0 | 377.39 / 377.89 | 21.55 / 31.55 |
| swift-release | 01-swift-coakka-1 | admitted | 44.100 | 46.850 | 46.300 | 95,511.2 | 0.948 | 955,112 | 158.2 | 91.5 | 30.83 / 30.83 | 30.05 / 47.55 |
| swift-release | 02-swift-coakka-1 | admitted | 44.650 | 46.850 | 45.750 | 96,792.1 | 0.904 | 967,921 | 159.1 | 92.7 | 30.81 / 30.81 | 30.09 / 48.09 |
| swift-release | 03-swift-coakka-1 | admitted | 45.200 | 46.850 | 45.200 | 95,673.0 | 0.839 | 956,730 | 158.9 | 92.2 | 30.83 / 30.83 | 30.05 / 47.55 |

### CoAkka Runtime 3.3 Tauri rechecks

The public Tauri connector receives envelopes containing a 32 B request payload and returns a 32 B reply payload. The native generator uses five seconds of warm-up, ten measured seconds plus drain, and alternates C8 and C64. The Core uses default multiplex with the cache off.

The first long-window attempt waited for 40°C and hit the cooldown deadline before starting measured load. The retest uses Runtime's standard 42°C cooldown and the same 50°C measurement rule.

| Receiver | Concurrency | Median round-trips/s | Median p99 (µs) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| tauri | 8 | 54,732.1 | 262.43 | 130.0 | 139.4 | 197.05 / 197.06 | 25.89 / 25.91 | 49.60 |
| tauri | 64 | 45,641.5 | 2269.82 | 81.5 | 101.4 | 197.08 / 197.09 | 30.13 / 30.48 | 47.40 |

| Turn | Concurrency | Outcome | Start °C | Timed peak °C | Post °C | Round-trips/s | p99 (µs) | Replies | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | pass | 43.550 | 48.500 | 46.300 | 51,893.1 | 280.48 | 518,941 | 130.0 | 139.4 | 197.05 / 197.05 | 25.91 / 25.91 |
| 1 | C64 | pass | 43.550 | 47.400 | 46.300 | 44,690.0 | 2,208.73 | 446,967 | 81.8 | 97.5 | 197.09 / 197.09 | 30.05 / 30.45 |
| 2 | C64 | pass | 44.650 | 46.850 | 46.300 | 46,379.4 | 2,309.60 | 463,868 | 79.4 | 101.4 | 197.06 / 197.06 | 30.13 / 30.47 |
| 2 | C8 | pass | 45.750 | 49.050 | 47.950 | 55,774.7 | 258.98 | 557,756 | 131.4 | 137.8 | 197.05 / 197.05 | 25.89 / 25.89 |
| 3 | C8 | pass | 44.100 | 49.600 | 49.050 | 54,732.1 | 262.43 | 547,330 | 129.0 | 140.2 | 197.06 / 197.06 | 25.89 / 25.89 |
| 3 | C64 | pass | 45.200 | 47.400 | 46.850 | 45,641.5 | 2,269.82 | 456,489 | 81.5 | 102.9 | 197.08 / 197.08 | 30.22 / 30.48 |

The 50°C rechecks retained **30 HTTP turns** and **6 Runtime turns**. Their receipts and medians are independent of the published baseline and the original walkthrough above.

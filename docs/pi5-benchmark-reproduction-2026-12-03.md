# Raspberry Pi 5 rechecks for CoAkka Runtime and CoAkka HTTP Runtime

The December 3, 2026 recheck admitted **3/3 HTTP Native C turns**, **3/3
HTTP Native C++ turns**, and **3/3 Kestrel turns** under the 50°C rule.
The original Tauri 3.3.1 recheck completed all six turns at C8 and C64.

[Reproduction guide](https://github.com/phuong-tran/coakka-publish/blob/199bf71c6601f766bf79d8464dbbd3e600701a7a/docs/pi5-benchmark-quickstart.md) ·
[Published CoAkka Runtime results](https://github.com/phuong-tran/coakka-publish/blob/199bf71c6601f766bf79d8464dbbd3e600701a7a/coakka-runtime/benchmark/README.md) ·
[Published CoAkka HTTP Runtime results](../coakka-http-runtime/benchmark/README.md)

- [Runtime npm 3.3.2 replay](#coakka-runtime-33-npm-332-replay)
- [Runtime Tauri 3.3.2 replay](#coakka-runtime-33-tauri-332-replay)
- [Runtime Rust 3.3.2 replay](#coakka-runtime-33-rust-332-replay)
- [50°C rechecks](#isolated-temperature-rechecks)
- [Runtime Tauri 3.3.1 rechecks](#coakka-runtime-33-tauri-rechecks)
- [CoAkka HTTP Runtime 2.3.1](#coakka-http-runtime-231-rechecks)
- [Board and workload setup](#coverage-and-thermal-admission)

## CoAkka Runtime 3.3 npm 3.3.2 replay

On December 4, 2026, the same public Native C generator drove the Node.js,
Bun and Electron services over isolated TCP loopback. Each envelope carried
32 B in each direction. The service used CPUs 0–1 and the generator CPUs
2–3. Core's default multiplex mode and the disabled reply cache applied.
Each lane ran C8/C64, C64/C8, C8/C64 with a five-second warm-up and ten
seconds of new requests plus drain. The cooldown target was 42°C.

The public C generator was rebuilt with Debian clang 19.1.7 (3+b1).
All three receivers used the same generator executable, SHA-256
`1705b914154f7aef86bed17ff4ee898522e2bf7a77e41b336514d96df2f7c3c9`.

The Node.js host used 22.23.3, Bun used 1.3.14, and Electron used 42.0.0.
Electron loaded the exact Node.js 3.3.2 dependency. Both endpoints loaded
Core `16bdd692faf918d1a959c073ad20318392659f4b` with Linux arm64 image SHA-256
`caee625657621a0735f351b80eed993c59b668f330bfc775e1898986111aeb6d`. Module and mapped-image hashes were checked before measurement.

| npm tarball | SHA-256 |
| --- | --- |
| `coakka-runtime-node-3.3.2.tgz` | `cddcd8fc94b210f647b8684dd2a00e83738da7315586081e3f2fa4051ecb0cea` |
| `coakka-runtime-bun-3.3.2.tgz` | `3179c27cd1eca615dd12a4d65e3331ea3cbab52ae2c3e3221af447517edf3b0c` |
| `coakka-runtime-electron-3.3.2.tgz` | `1a0c246770ed53740738beea10d3fa126131485ae84743a1bcda7eb0b91128ca` |

| Receiver | C8 median round-trips/s | C8 p99 (ms) | C64 median round-trips/s | C64 p99 (ms) |
| --- | ---: | ---: | ---: | ---: |
| Node.js | 56,468.4 | 0.274 | 54,171.3 | 2.208 |
| Bun | 58,905.4 | 0.375 | 57,713.9 | 1.692 |
| Electron | 7,251.8 | 3.645 | 7,094.8 | 13.916 |

All 18 measured turns were admitted with 7,237,551 verified replies. The measured peak was 48.50°C and the highest immediate post-run temperature was 47.40°C.
The [individual runs](https://github.com/phuong-tran/coakka-publish/blob/199bf71c6601f766bf79d8464dbbd3e600701a7a/coakka-runtime/benchmark/benchmark-runs-rpi5.md) record latency, CPU, sampled RSS and start, peak and post-run temperatures. [Replay commands](https://github.com/phuong-tran/coakka-publish/blob/199bf71c6601f766bf79d8464dbbd3e600701a7a/coakka-runtime/benchmark/reproduction/README.md).

## CoAkka Runtime 3.3 Rust 3.3.2 replay

A fresh checkout at `35158e228e3822c7940843308c045d53a101d45a` ran the public Runtime Test 3.3 Linux
ARM64 smoke with 128 requests and the pinned Core. For the benchmark, the
Rust fixture used the 3.3.2 input recipe below and built with Rust 1.92.0.
The receiver reported archive SHA-256 `aa0be816a4876887b386c329f4659dbc60e1e8f4e689fa2b19f36e56eeb5f1e0`. Both endpoints
loaded the Core image with SHA-256 `caee625657621a0735f351b80eed993c59b668f330bfc775e1898986111aeb6d`.

The C client and Rust service ran over isolated TCP loopback using CPUs 2–3
and 0–1 respectively. Both carried 32 B per envelope payload in each
direction. The default multiplex connection, disabled reply cache, five
seconds of warm-up and ten measured seconds plus drain matched the published
method. Follow the [Rust prepare and run commands](https://github.com/phuong-tran/coakka-publish/blob/199bf71c6601f766bf79d8464dbbd3e600701a7a/coakka-runtime/benchmark/reproduction/README.md).

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 84,398.8 | 83,897.1–85,320.8 | 0.132 | 123.9 | 113.5 | 22.81 / 22.83 | 25.81 / 25.81 | 49.05 |
| 64 | 85,112.5 | 80,415.1–85,158.2 | 1.040 | 123.3 | 113.3 | 22.81 / 22.83 | 28.91 / 29.05 | 48.50 |

| Pair | C | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / end °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | 116,757 | 844,000 | 10.000 | 84,398.8 | 0.098 / 0.132 | 123.9 | 115.3 | 22.81 / 22.83 | 25.81 / 25.81 | 44.65 / 48.50 / 46.85 |
| 1 | 64 | 114,481 | 804,243 | 10.001 | 80,415.1 | 0.791 / 1.095 | 118.2 | 108.2 | 22.77 / 22.78 | 28.94 / 29.03 | 44.10 / 47.95 / 45.75 |
| 2 | 64 | 119,330 | 851,216 | 10.001 | 85,112.5 | 0.760 / 1.040 | 123.3 | 113.3 | 22.83 / 22.83 | 28.91 / 29.03 | 44.65 / 48.50 / 47.95 |
| 2 | 8 | 119,497 | 838,985 | 10.000 | 83,897.1 | 0.097 / 0.132 | 124.3 | 110.5 | 22.81 / 22.81 | 25.81 / 25.81 | 44.10 / 48.50 / 46.30 |
| 3 | 8 | 119,646 | 853,221 | 10.000 | 85,320.8 | 0.096 / 0.131 | 123.8 | 113.5 | 22.81 / 22.81 | 25.81 / 25.81 | 45.20 / 49.05 / 47.95 |
| 3 | 64 | 118,927 | 851,676 | 10.001 | 85,158.2 | 0.759 / 1.031 | 124.0 | 116.2 | 22.81 / 22.81 | 28.89 / 29.05 | 45.20 / 47.95 / 46.30 |

All six turns passed with 5,043,341 validated measured replies, zero failed terminal outcomes and `throttled=0x0`. CPU percentages use 100% for one fully used CPU. Peak RSS is sampled resident memory. The cooldown target was 42°C.

## CoAkka Runtime 3.3 Tauri 3.3.2 replay

A clean checkout at `cedac82c4346b1a219cb5428474984fb2afaeb88` ran the public Runtime Test 3.3
Linux ARM64 smoke with 128 requests. The Tauri fixture built with Rust 1.92.0
from source archive SHA-256 `ffe3a7621b2f3522b0a175063e4141f9e8369dd26a11d4c562be8fbee472f29d`, which bundles
Rust 3.3.2. Both endpoints loaded Core image SHA-256 `caee625657621a0735f351b80eed993c59b668f330bfc775e1898986111aeb6d`.

The C generator and Tauri dispatcher used isolated TCP loopback, 32 B of
serialized JSON per envelope direction, two CPUs per endpoint and the
default multiplex connection with the reply cache off. Each measured
turn used five seconds of warm-up and ten measured seconds plus drain. The
cooldown target was 42°C. Server CPU and RSS cover the owned process tree.
[Public fixture and commands](https://github.com/phuong-tran/coakka-publish/blob/199bf71c6601f766bf79d8464dbbd3e600701a7a/coakka-runtime/benchmark/reproduction/README.md)

| Concurrency | Median round-trips/s | Range | p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Peak °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 54,944.8 | 53,605.0–56,749.2 | 0.266 | 133.2 | 139.1 | 197.66 / 197.73 | 25.91 / 25.91 | 49.60 |
| 64 | 46,633.3 | 46,071.9–46,986.4 | 2.196 | 87.8 | 105.9 | 197.67 / 197.72 | 29.80 / 30.42 | 47.40 |

| Pair | C | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / end °C |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | 86,936 | 549,458 | 10.000 | 54,944.8 | 0.137 / 0.292 | 133.2 | 137.9 | 197.72 / 197.73 | 25.91 / 25.91 | 44.10 / 47.95 / 48.50 |
| 1 | 64 | 86,850 | 469,932 | 10.001 | 46,986.4 | 1.426 / 2.196 | 87.8 | 106.6 | 197.70 / 197.72 | 29.80 / 30.27 | 43.00 / 47.40 / 44.65 |
| 2 | 64 | 84,454 | 460,788 | 10.001 | 46,071.9 | 1.434 / 2.270 | 81.9 | 101.9 | 197.67 / 197.67 | 30.14 / 30.42 | 45.20 / 47.40 / 45.20 |
| 2 | 8 | 81,651 | 536,058 | 10.000 | 53,605.0 | 0.142 / 0.266 | 128.6 | 139.1 | 197.66 / 197.66 | 25.89 / 25.89 | 44.10 / 48.50 / 47.40 |
| 3 | 8 | 87,396 | 567,501 | 10.000 | 56,749.2 | 0.134 / 0.253 | 134.8 | 141.5 | 197.62 / 197.62 | 25.91 / 25.91 | 44.10 / 49.60 / 48.50 |
| 3 | 64 | 80,930 | 466,413 | 10.002 | 46,633.3 | 1.439 / 2.180 | 89.6 | 105.9 | 197.61 / 197.61 | 29.64 / 30.14 | 44.10 / 47.40 / 46.30 |

All six turns passed with 3,050,150 validated measured replies, zero failed terminal outcomes and clear throttle flags. CPU percentages use 100% for one CPU. Peak RSS is sampled.

## Isolated temperature rechecks

### Rechecks with the 50°C rule

The public checkout for these turns was `c81ec073d3eb9e92fac09a5c79f60c356ae5e985`. The same Pi and CPU split were used. HTTP used a cooldown target of 40°C or lower. Tauri used the 42°C Runtime default after a timeout at the colder 40°C target. Immediately before measurement the Pi must be below 50°C. A measured sample or the immediate post-run reading above 50°C excludes the turn. Exactly 50°C is eligible during or immediately after the measurement. Throttling must remain `throttled=0x0`. The outcome applies to the whole benchmark turn. Dashes indicate missing or excluded measurements.

Pass `--start-at-most-millicelsius 40000` to the HTTP reproduction runner. Run Tauri through Runtime's `run-other-isolated.sh` at its default cooldown. Use `--same-connections` for the HTTP framework comparisons and add `--warmup-seconds 40 --rounds 1` for the separate Jetty and WebFlux check. The native, C# and Swift release-confirmation profiles use the default separate warm-up. See the [Pi reproduction guide](https://github.com/phuong-tran/coakka-publish/blob/199bf71c6601f766bf79d8464dbbd3e600701a7a/docs/pi5-benchmark-quickstart.md) for SDK verification and fixture setup.

### CoAkka Runtime 3.3 Tauri rechecks

This recheck covers the Rust/Tauri receiver at C8 and C64. The published Runtime campaign admitted all 84 measured turns, including Native C and C++.
[Published Runtime receiver results](https://github.com/phuong-tran/coakka-publish/blob/199bf71c6601f766bf79d8464dbbd3e600701a7a/coakka-runtime/benchmark/README.md)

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

### CoAkka HTTP Runtime 2.3.1 rechecks

[Native C and C++](#native-c-and-c) · [C#](#c) ·
[Swift](#swift) · [Java and Tomcat](#java-and-tomcat) · [Kotlin frameworks](#kotlin-frameworks)

#### Native C and C++

Each receiver uses a separate five-second warm-up.

##### Native C

| Profile | Receiver | Admitted | Median req/s | p99 (ms) |
| --- | --- | --- | --- | --- |
| native | native-c | 3/3 | 156,028.8 | 0.640 |

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| native | 01-native-c-1 | admitted | 45.200 | 48.500 | 47.950 | 156,028.8 | 0.640 | 1,560,288 | 194.3 | 132.5 | 18.56 / 18.56 | 41.30 / 50.55 |
| native | 02-native-c-1 | admitted | 45.200 | 49.600 | 47.400 | 155,946.1 | 0.642 | 1,559,461 | 194.5 | 132.9 | 18.55 / 18.55 | 41.34 / 50.09 |
| native | 03-native-c-1 | admitted | 45.750 | 49.050 | 47.400 | 156,152.6 | 0.637 | 1,561,526 | 195.2 | 133.0 | 18.56 / 18.56 | 41.30 / 50.05 |

##### Native C++

| Profile | Receiver | Admitted | Median req/s | p99 (ms) |
| --- | --- | --- | --- | --- |
| native | native-cpp | 3/3 | 155,146.6 | 0.641 |

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| native | 01-native-cpp-1 | admitted | 46.850 | 49.050 | 46.850 | 154,223.8 | 0.648 | 1,542,238 | 194.8 | 131.9 | 20.05 / 20.05 | 40.80 / 50.05 |
| native | 02-native-cpp-1 | admitted | 45.750 | 49.600 | 46.850 | 155,146.6 | 0.641 | 1,551,466 | 195.5 | 132.4 | 20.05 / 20.05 | 41.05 / 50.05 |
| native | 03-native-cpp-1 | admitted | 45.750 | 49.050 | 46.850 | 156,151.8 | 0.639 | 1,561,518 | 195.3 | 133.9 | 20.06 / 20.06 | 41.34 / 50.09 |

#### C#

The CoAkka C# release confirmation uses a separate 30-second warm-up.
The framework comparison uses the same 64 connections through warm-up
and measurement.

##### CoAkka HTTP Runtime C# receiver

| Profile | Receiver | Admitted | Median req/s | p99 (ms) |
| --- | --- | --- | --- | --- |
| csharp-release | csharp-coakka | 3/3 | 93,955.9 | 0.799 |
| csharp-comparison | csharp-coakka | 3/3 | 94,358.6 | 0.812 |

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| csharp-release | 01-csharp-coakka-1 | admitted | 44.650 | 48.500 | 46.300 | 92,370.6 | 0.861 | 923,706 | 136.6 | 93.2 | 59.89 / 59.89 | 29.30 / 46.55 |
| csharp-release | 02-csharp-coakka-1 | admitted | 45.200 | 48.500 | 47.400 | 93,955.9 | 0.799 | 939,559 | 133.9 | 93.3 | 60.38 / 60.38 | 29.55 / 47.05 |
| csharp-release | 03-csharp-coakka-1 | admitted | 46.850 | 48.500 | 47.400 | 94,107.9 | 0.837 | 941,079 | 135.7 | 94.1 | 59.84 / 59.84 | 29.55 / 47.05 |
| csharp-comparison | 01-csharp-coakka-1 | admitted | 44.650 | 48.500 | 46.850 | 94,652.8 | 0.796 | 946,528 | 135.4 | 94.4 | 59.84 / 59.84 | 30.05 / 47.55 |
| csharp-comparison | 02-csharp-coakka-1 | admitted | 47.400 | 48.500 | 46.300 | 94,358.6 | 0.812 | 943,586 | 135.2 | 93.7 | 60.33 / 60.33 | 30.55 / 47.55 |
| csharp-comparison | 03-csharp-coakka-1 | admitted | 45.200 | 47.950 | 45.200 | 93,906.9 | 0.852 | 939,069 | 136.4 | 94.2 | 59.97 / 59.97 | 30.05 / 47.55 |

##### Kestrel

| Profile | Receiver | Admitted | Median req/s | p99 (ms) |
| --- | --- | --- | --- | --- |
| kestrel | csharp-kestrel | 3/3 | 57,856.1 | 1.952 |

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kestrel | 01-csharp-kestrel-1 | admitted | 45.750 | 46.850 | 45.200 | 57,856.1 | 1.952 | 578,561 | 197.0 | 78.4 | 89.88 / 89.88 | 23.05 / 33.55 |
| kestrel | 02-csharp-kestrel-1 | admitted | 46.850 | 47.400 | 47.400 | 51,743.6 | 2.121 | 517,436 | 196.9 | 75.3 | 88.47 / 89.00 | 22.05 / 31.55 |
| kestrel | 03-csharp-kestrel-1 | admitted | 47.950 | 49.600 | 47.400 | 91,887.9 | 1.453 | 918,879 | 193.3 | 104.4 | 90.44 / 90.44 | 29.55 / 46.55 |

#### Swift

The CoAkka Swift receiver uses a separate five-second warm-up.

| Profile | Receiver | Admitted | Median req/s | p99 (ms) |
| --- | --- | --- | --- | --- |
| swift-release | swift-coakka | 3/3 | 95,673.0 | 0.839 |

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| swift-release | 01-swift-coakka-1 | admitted | 44.100 | 46.850 | 46.300 | 95,511.2 | 0.948 | 955,112 | 158.2 | 91.5 | 30.83 / 30.83 | 30.05 / 47.55 |
| swift-release | 02-swift-coakka-1 | admitted | 44.650 | 46.850 | 45.750 | 96,792.1 | 0.904 | 967,921 | 159.1 | 92.7 | 30.81 / 30.81 | 30.09 / 48.09 |
| swift-release | 03-swift-coakka-1 | admitted | 45.200 | 46.850 | 45.200 | 95,673.0 | 0.839 | 956,730 | 158.9 | 92.2 | 30.83 / 30.83 | 30.05 / 47.55 |

#### Java and Tomcat

The direct Tomcat receiver keeps its connections through the 30-second
warm-up and the measured window.

| Profile | Receiver | Admitted | Median req/s | p99 (ms) |
| --- | --- | --- | --- | --- |
| jvm-comparison | jvm-tomcat-direct | 3/3 | 67,358.9 | 1.731 |

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jvm-comparison | 01-jvm-tomcat-direct-1 | admitted | 47.950 | 49.050 | 48.500 | 67,358.9 | 1.731 | 673,589 | 173.8 | 82.0 | 263.31 / 263.81 | 25.09 / 37.09 |
| jvm-comparison | 02-jvm-tomcat-direct-1 | admitted | 46.300 | 49.050 | 47.400 | 64,916.9 | 1.937 | 649,169 | 174.3 | 78.4 | 267.78 / 267.78 | 24.59 / 36.59 |
| jvm-comparison | 03-jvm-tomcat-direct-1 | admitted | 47.400 | 49.600 | 46.300 | 69,271.9 | 1.693 | 692,719 | 178.0 | 82.3 | 262.14 / 262.14 | 25.55 / 38.05 |

#### Kotlin frameworks

The `jvm-comparison` profile uses a 30-second warm-up on the measured
connections. Jetty and WebFlux also have one diagnostic turn each in
the separate `jvm-40s-recheck` profile. Each 30-second median requires
three admitted turns.

| Profile | Receiver | Admitted | Median req/s | p99 (ms) |
| --- | --- | --- | --- | --- |
| jvm-comparison | kotlin-jetty | 1/3 | — | — |
| jvm-comparison | kotlin-undertow | 0/3 | — | — |
| jvm-comparison | kotlin-vertx | 0/3 | — | — |
| jvm-comparison | kotlin-webflux | 3/3 | 41,013.7 | 1.939 |
| jvm-comparison | kotlin-mvc-tomcat | 3/3 | 17,209.8 | 100.848 |
| jvm-40s-recheck | kotlin-jetty | 1/1 | — | — |
| jvm-40s-recheck | kotlin-webflux | 1/1 | — | — |

##### Jetty

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jvm-comparison | 01-kotlin-jetty-1 | excluded for temperature during measurement | 49.050 | 51.800 | 49.600 | — | — | — | — | — | — | — |
| jvm-comparison | 01-kotlin-jetty-2 | admitted | 46.300 | 48.500 | 46.850 | 74,976.5 | 1.128 | 749,765 | 198.7 | 89.9 | 243.41 / 243.41 | 26.09 / 40.09 |
| jvm-comparison | 02-kotlin-jetty-1 | excluded for starting temperature | 50.150 | 51.250 | 49.050 | — | — | — | — | — | — | — |
| jvm-comparison | 02-kotlin-jetty-2 | excluded for temperature during measurement | 48.500 | 50.700 | 47.950 | — | — | — | — | — | — | — |
| jvm-comparison | 03-kotlin-jetty-1 | excluded for temperature during measurement | 47.950 | 50.700 | 48.500 | — | — | — | — | — | — | — |
| jvm-comparison | 03-kotlin-jetty-2 | excluded for temperature during measurement | 49.050 | 51.250 | 49.050 | — | — | — | — | — | — | — |
| jvm-40s-recheck | 01-kotlin-jetty-1 | admitted | 48.500 | 49.600 | 47.400 | 91,052.1 | 1.043 | 910,521 | 199.8 | 103.4 | 245.73 / 245.73 | 29.09 / 45.59 |

##### Undertow

The recheck stopped further retries after two turns exceeded 50°C.

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jvm-comparison | 01-kotlin-undertow-1 | excluded for temperature during measurement | 49.600 | 51.800 | 50.150 | — | — | — | — | — | — | — |
| jvm-comparison | 01-kotlin-undertow-2 | excluded for starting temperature | 50.150 | 51.800 | 51.250 | — | — | — | — | — | — | — |

##### Vert.x

Further retries ended during cooldown after repeated readings above 50°C. The interrupted cooldown contains no measured load.

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jvm-comparison | 01-kotlin-vertx-1 | excluded for starting temperature | 51.250 | 52.900 | 49.600 | — | — | — | — | — | — | — |
| jvm-comparison | 01-kotlin-vertx-2 | excluded for starting temperature | 50.700 | 52.900 | 50.700 | — | — | — | — | — | — | — |
| jvm-comparison | 02-kotlin-vertx-1 | excluded for starting temperature | 51.250 | 52.350 | 51.250 | — | — | — | — | — | — | — |
| jvm-comparison | 02-kotlin-vertx-2 | interrupted before load | — | — | — | — | — | — | — | — | — | — |

##### Spring MVC on Tomcat

On one attempt, h2load reported one more completion than started requests. The same round ran again with the original request-accounting check.

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jvm-comparison | 01-kotlin-mvc-tomcat-1 | admitted | 45.750 | 48.500 | 47.400 | 15,476.3 | 97.109 | 154,763 | 198.1 | 21.4 | 235.78 / 236.28 | 14.55 / 18.05 |
| jvm-comparison | 02-kotlin-mvc-tomcat-1 | admitted | 45.200 | 47.950 | 46.300 | 17,209.8 | 100.848 | 172,098 | 198.3 | 23.3 | 243.53 / 244.03 | 14.59 / 18.59 |
| jvm-comparison | 03-kotlin-mvc-tomcat-1 | excluded for request accounting | — | — | 45.750 | — | — | — | — | — | — | — |
| jvm-comparison | 03-kotlin-mvc-tomcat-2 | admitted | 46.850 | 48.500 | 46.850 | 17,853.8 | 99.347 | 178,538 | 198.4 | 23.3 | 241.92 / 241.92 | 15.05 / 18.55 |

##### Spring WebFlux

| Profile | Attempt | Outcome | Start °C | Timed peak °C | Post °C | Requests/s | p99 (ms) | HTTP 200 | Service CPU % | Load CPU % | Service RSS MiB steady / peak | Load RSS MiB steady / peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jvm-comparison | 01-kotlin-webflux-1 | admitted | 48.500 | 49.050 | 46.850 | 48,694.1 | 1.589 | 486,941 | 198.5 | 60.5 | 387.69 / 387.69 | 21.30 / 30.55 |
| jvm-comparison | 02-kotlin-webflux-1 | admitted | 47.400 | 49.050 | 46.300 | 40,111.0 | 2.017 | 401,110 | 199.2 | 52.8 | 383.84 / 383.84 | 19.55 / 27.05 |
| jvm-comparison | 03-kotlin-webflux-1 | admitted | 47.950 | 49.600 | 45.750 | 41,013.7 | 1.939 | 410,137 | 199.1 | 52.7 | 384.70 / 384.70 | 19.84 / 27.59 |
| jvm-40s-recheck | 01-kotlin-webflux-1 | admitted | 47.950 | 49.600 | 46.850 | 50,587.3 | 1.528 | 505,873 | 198.3 | 61.0 | 377.39 / 377.89 | 21.55 / 31.55 |

The 50°C rechecks retained **30 HTTP turns** and **6 Runtime turns**. These medians summarize the recheck cohort. The release tables report their own original measurements.

## Coverage and thermal admission

The physical Raspberry Pi 5 Model B Rev 1.1 ran arm64 Linux kernel
`6.18.50+rpt-rpi-2712`. The service used CPUs 0–1 and the generator used
CPUs 2–3. Traffic used real TCP over isolated loopback. The fixtures used
the public SDKs and connector packages. Each CPU percentage uses 100% for
one fully used core. RSS is in MiB, sampled per process or per owned process
group.

[Earlier walkthroughs](pi5-benchmark-reproduction-history-2026-12-03.md)

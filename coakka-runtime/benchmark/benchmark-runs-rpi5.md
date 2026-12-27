# CoAkka Runtime on Raspberry Pi 5 — individual runs

[Benchmark overview](README.md) · [Methodology](benchmark-rpi5.md)

The original comparison uses three pairs per receiver. The separate [Rust measurement](#rust) uses two pairs. Each fresh receiver has five seconds of serial warm-up. The generator submits for ten seconds and drains the admitted requests. Each row includes only requests with one validated reply. `io_uring` was off.

## Contents

[Native C](#native-c) · [Native C++ host](#native-c-host) · [Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python) · [JVM](#jvm) · [C# on .NET](#c-on-net) · [Swift](#swift) · [Rust](#rust) · [Zig](#zig) · [Mojo](#mojo) · [Electron](#electron) · [Tauri](#tauri)

## Native C

Native C → Native C. Receiver binary SHA-256 `159cc03902b4da93c592cadb524b6b06d2c109571939c2d2120bd6a798b8129b`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 125,522 | 934,266 | 10.000136 | 93,425.3 | 0.090 / 0.120 | 115.6 | 125.2 | 9.45 / 9.45 | 25.78 / 25.78 | 41.35 / 45.20 / 45.20 |
| 1 | C16 | 125,995 | 957,339 | 10.000259 | 95,731.4 | 0.172 / 0.271 | 117.5 | 128.8 | 9.45 / 9.45 | 26.19 / 26.19 | 41.35 / 46.30 / 44.65 |
| 2 | C16 | 123,849 | 920,247 | 10.000266 | 92,022.2 | 0.178 / 0.282 | 112.1 | 125.1 | 9.47 / 9.47 | 26.19 / 26.19 | 41.90 / 47.40 / 46.85 |
| 2 | C8 | 125,417 | 940,537 | 10.000169 | 94,052.1 | 0.089 / 0.119 | 117.1 | 125.9 | 9.44 / 9.44 | 25.80 / 25.80 | 44.10 / 47.40 / 46.85 |
| 3 | C8 | 126,052 | 938,226 | 10.000124 | 93,821.4 | 0.089 / 0.129 | 114.9 | 125.8 | 9.47 / 9.47 | 25.81 / 25.81 | 45.20 / 47.40 / 47.40 |
| 3 | C16 | 125,571 | 958,414 | 10.000275 | 95,838.8 | 0.171 / 0.272 | 116.6 | 128.1 | 9.44 / 9.44 | 26.17 / 26.17 | 44.65 / 49.05 / 47.40 |

## Native C++ host

Native C → Native C++ host. Receiver binary SHA-256 `a125ff7159d9df2fa1cd24ad4e4a8851e94dca0033f7f0f8b6fbc9fd7c178bc5`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 125,418 | 933,172 | 10.000199 | 93,315.3 | 0.090 / 0.118 | 114.8 | 124.9 | 11.09 / 11.09 | 25.81 / 25.81 | 44.65 / 49.60 / 48.50 |
| 1 | C16 | 125,246 | 941,073 | 10.000274 | 94,104.7 | 0.174 / 0.277 | 115.3 | 126.4 | 11.12 / 11.12 | 26.20 / 26.20 | 45.20 / 49.05 / 47.95 |
| 2 | C16 | 123,012 | 952,120 | 10.000308 | 95,209.1 | 0.172 / 0.284 | 119.0 | 129.3 | 11.12 / 11.12 | 26.19 / 26.19 | 45.75 / 49.60 / 47.95 |
| 2 | C8 | 125,250 | 936,619 | 10.000142 | 93,660.6 | 0.090 / 0.119 | 116.4 | 125.9 | 11.12 / 11.12 | 25.80 / 25.80 | 46.30 / 49.60 / 49.05 |
| 3 | C8 | 124,987 | 946,535 | 10.000138 | 94,652.2 | 0.088 / 0.119 | 118.3 | 126.1 | 11.12 / 11.12 | 25.78 / 25.78 | 46.30 / 49.60 / 49.05 |
| 3 | C16 | 122,887 | 970,835 | 10.000264 | 97,080.9 | 0.168 / 0.281 | 120.6 | 130.1 | 11.11 / 11.11 | 26.20 / 26.20 | 47.40 / 49.60 / 47.95 |

## Go

Native C → Go using `proxy/github.com/phuong-tran/coakka-runtime-go/v3/@v/v3.4.1.zip`. Package or lock SHA-256 `01278283fd75ae8d4ebb691917ab3e62bd4be1c3b729073703a874a40c6ac444`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 118,415 | 865,039 | 10.000138 | 86,502.7 | 0.094 / 0.148 | 127.5 | 117.2 | 21.81 / 23.94 | 25.81 / 25.81 | 46.30 / 49.60 / 49.05 |
| 1 | C16 | 118,880 | 842,231 | 10.000351 | 84,220.1 | 0.189 / 0.307 | 118.7 | 112.8 | 21.56 / 22.00 | 26.19 / 26.19 | 45.20 / 49.60 / 49.05 |
| 2 | C16 | 119,103 | 852,407 | 10.000293 | 85,238.2 | 0.189 / 0.304 | 120.3 | 114.6 | 21.44 / 21.56 | 26.19 / 26.19 | 46.30 / 49.60 / 49.05 |
| 2 | C8 | 116,993 | 824,579 | 10.000154 | 82,456.6 | 0.098 / 0.151 | 123.8 | 110.9 | 23.70 / 24.67 | 25.81 / 25.81 | 46.85 / 49.60 / 48.50 |
| 3 | C8 | 118,859 | 867,732 | 10.000135 | 86,772.0 | 0.094 / 0.148 | 127.3 | 116.5 | 23.45 / 24.72 | 25.80 / 25.80 | 46.30 / 49.60 / 49.05 |
| 3 | C16 | 118,692 | 835,271 | 10.000290 | 83,524.7 | 0.193 / 0.317 | 120.8 | 114.3 | 21.56 / 22.23 | 26.19 / 26.19 | 46.30 / 49.60 / 49.05 |

## Node.js

Native C → Node.js using `coakka-runtime-node-3.4.1.tgz`. Package or lock SHA-256 `71624563c04073413e7aee69ece665e97f4248191ad3cea5a55edb711696a332`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 68,291 | 559,784 | 10.000237 | 55,977.1 | 0.134 / 0.281 | 136.6 | 81.4 | 68.23 / 68.28 | 25.80 / 25.80 | 45.20 / 49.60 / 47.95 |
| 1 | C16 | 70,496 | 551,734 | 10.000322 | 55,171.6 | 0.274 / 0.601 | 133.6 | 79.6 | 66.34 / 66.36 | 26.20 / 26.20 | 46.85 / 48.50 / 47.95 |
| 2 | C16 | 69,205 | 555,455 | 10.000328 | 55,543.7 | 0.275 / 0.532 | 134.7 | 81.3 | 66.06 / 66.09 | 26.19 / 26.19 | 45.20 / 49.05 / 47.40 |
| 2 | C8 | 71,484 | 562,708 | 10.000152 | 56,269.9 | 0.134 / 0.275 | 136.3 | 80.1 | 65.92 / 65.94 | 25.80 / 25.80 | 46.85 / 49.05 / 48.50 |
| 3 | C8 | 71,485 | 562,657 | 10.000192 | 56,264.6 | 0.134 / 0.276 | 135.5 | 80.4 | 66.45 / 66.48 | 25.80 / 25.80 | 45.75 / 49.60 / 47.40 |
| 3 | C16 | 68,776 | 560,712 | 10.000328 | 56,069.4 | 0.272 / 0.511 | 134.0 | 80.5 | 69.44 / 69.47 | 26.20 / 26.20 | 46.85 / 49.60 / 46.85 |

## Bun

Native C → Bun using `coakka-runtime-bun-3.4.1.tgz`. Package or lock SHA-256 `f83c6f790f8c66d627d8f032b5a8c1a610df47af7ef0a85ad08c9706bebb710d`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 72,077 | 580,505 | 10.000177 | 58,049.5 | 0.129 / 0.376 | 136.2 | 83.1 | 70.41 / 70.91 | 25.78 / 25.78 | 45.75 / 48.50 / 46.30 |
| 1 | C16 | 70,778 | 581,611 | 10.000330 | 58,159.2 | 0.262 / 0.756 | 138.1 | 83.4 | 70.33 / 70.86 | 26.20 / 26.20 | 45.75 / 49.05 / 46.85 |
| 2 | C16 | 69,396 | 577,845 | 10.000309 | 57,782.7 | 0.260 / 0.752 | 135.0 | 83.3 | 70.59 / 71.11 | 26.19 / 26.19 | 46.30 / 49.05 / 47.95 |
| 2 | C8 | 73,651 | 585,885 | 10.000522 | 58,585.4 | 0.127 / 0.383 | 135.6 | 84.6 | 70.56 / 71.09 | 25.81 / 25.81 | 46.30 / 49.05 / 48.50 |
| 3 | C8 | 72,148 | 579,347 | 10.000171 | 57,933.7 | 0.129 / 0.393 | 137.2 | 83.0 | 70.39 / 70.84 | 25.80 / 25.80 | 45.75 / 49.60 / 46.85 |
| 3 | C16 | 72,406 | 576,362 | 10.000303 | 57,634.5 | 0.264 / 0.754 | 138.5 | 82.5 | 70.47 / 70.95 | 26.19 / 26.19 | 46.30 / 49.60 / 48.50 |

## Python

Native C → Python using `coakka_v2_connector-3.4.1-cp311-abi3-manylinux_2_36_aarch64.whl`. Package or lock SHA-256 `3a4b82d2e917624699f1964f9d7e0db2ad781d12fdb7dbeb0b2e8ce8b2264667`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 107,396 | 705,226 | 10.000137 | 70,521.6 | 0.109 / 0.208 | 134.8 | 98.9 | 36.03 / 36.03 | 25.80 / 25.80 | 43.55 / 48.50 / 47.40 |
| 1 | C16 | 107,806 | 688,103 | 10.000290 | 68,808.3 | 0.226 / 0.366 | 127.0 | 96.6 | 36.05 / 36.05 | 26.17 / 26.17 | 45.20 / 48.50 / 47.95 |
| 2 | C16 | 108,241 | 689,772 | 10.000278 | 68,975.3 | 0.225 / 0.362 | 127.8 | 96.5 | 36.06 / 36.06 | 26.20 / 26.20 | 45.20 / 48.50 / 47.95 |
| 2 | C8 | 104,605 | 701,488 | 10.000184 | 70,147.5 | 0.110 / 0.200 | 135.2 | 99.6 | 36.06 / 36.06 | 25.80 / 25.80 | 45.75 / 49.05 / 47.95 |
| 3 | C8 | 97,447 | 691,299 | 10.000168 | 69,128.7 | 0.111 / 0.249 | 136.0 | 97.4 | 36.06 / 36.06 | 25.80 / 25.80 | 45.75 / 49.05 / 49.05 |
| 3 | C16 | 107,794 | 703,670 | 10.000265 | 70,365.1 | 0.221 / 0.357 | 130.4 | 99.2 | 36.06 / 36.06 | 26.20 / 26.20 | 45.20 / 49.05 / 48.50 |

## JVM

Native C → JVM using `runtime-3.4.1.jar`. Package or lock SHA-256 `4edfcc0a35ba8d1a97a159475ccf3aff9d5c412831eaa180016b7cb3c0b39c34`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 109,897 | 815,063 | 10.000132 | 81,505.2 | 0.099 / 0.181 | 122.1 | 110.6 | 114.38 / 130.64 | 25.80 / 25.80 | 46.30 / 49.60 / 48.50 |
| 1 | C16 | 109,051 | 819,843 | 10.000269 | 81,982.1 | 0.196 / 0.329 | 119.0 | 112.2 | 106.45 / 115.44 | 26.19 / 26.19 | 45.20 / 49.60 / 48.50 |
| 2 | C16 | 111,367 | 827,770 | 10.000247 | 82,775.0 | 0.196 / 0.324 | 120.4 | 113.5 | 106.88 / 115.30 | 26.20 / 26.20 | 45.20 / 49.60 / 48.50 |
| 2 | C8 | 111,500 | 810,177 | 10.000183 | 81,016.2 | 0.099 / 0.205 | 121.5 | 108.7 | 113.52 / 129.44 | 25.80 / 25.80 | 45.20 / 49.60 / 47.40 |
| 3 | C8 | 110,512 | 811,924 | 10.000153 | 81,191.2 | 0.099 / 0.209 | 123.4 | 110.7 | 106.59 / 115.41 | 25.81 / 25.81 | 46.30 / 49.60 / 49.05 |
| 3 | C16 | 110,834 | 828,620 | 10.000279 | 82,859.7 | 0.194 / 0.325 | 120.8 | 111.7 | 107.08 / 115.38 | 26.20 / 26.20 | 46.30 / 49.60 / 49.60 |

## C# on .NET

Native C → C# on .NET using `coakka.runtime.3.4.1.nupkg`. Package or lock SHA-256 `22f845bfd9eaace4c0d4f7fe7e38bb03486b6ca34d181617336b0ff32ec1483c`.

Cooldown ceiling before each timed turn was 44.5°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 110,714 | 796,989 | 10.000134 | 79,697.8 | 0.100 / 0.230 | 121.0 | 110.1 | 55.33 / 55.33 | 25.80 / 25.80 | 46.30 / 49.05 / 48.50 |
| 1 | C16 | 110,528 | 834,936 | 10.000274 | 83,491.3 | 0.191 / 0.344 | 120.6 | 111.2 | 57.28 / 57.28 | 26.17 / 26.17 | 45.20 / 49.60 / 48.50 |
| 2 | C16 | 112,322 | 827,720 | 10.000286 | 82,769.6 | 0.192 / 0.364 | 121.4 | 110.4 | 55.56 / 55.56 | 26.19 / 26.19 | 44.65 / 49.60 / 47.95 |
| 2 | C8 | 112,012 | 804,777 | 10.000152 | 80,476.5 | 0.100 / 0.215 | 121.6 | 109.7 | 55.41 / 55.41 | 25.80 / 25.80 | 45.75 / 49.60 / 47.95 |
| 3 | C8 | 111,612 | 814,511 | 10.000153 | 81,449.9 | 0.098 / 0.212 | 124.4 | 110.9 | 55.38 / 55.38 | 25.81 / 25.81 | 45.75 / 49.60 / 48.50 |
| 3 | C16 | 113,130 | 831,168 | 10.000283 | 83,114.4 | 0.192 / 0.340 | 120.2 | 111.1 | 55.41 / 55.41 | 26.20 / 26.20 | 46.30 / 49.05 / 48.50 |

## Swift

Native C → Swift using `coakka-runtime-swift v3.4.1 at 90a5d591a959d9d4fcdbff8e4f7887a181d52043, Package.resolved`. Package or lock SHA-256 `f0485c19caed741a74618f0c6f18d7dfbd26c3893c9cc82de52034d0a6975171`.

Cooldown ceiling before each timed turn was 44.5°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 113,328 | 820,997 | 10.000144 | 82,098.5 | 0.099 / 0.146 | 121.5 | 111.1 | 26.53 / 26.53 | 25.81 / 25.81 | 45.20 / 49.05 / 47.40 |
| 1 | C16 | 114,347 | 759,923 | 10.000275 | 75,990.2 | 0.208 / 0.348 | 110.3 | 103.6 | 26.53 / 26.53 | 26.19 / 26.19 | 45.75 / 49.60 / 48.50 |
| 2 | C16 | 115,980 | 820,269 | 10.000322 | 82,024.3 | 0.199 / 0.321 | 115.3 | 111.6 | 26.55 / 26.55 | 26.20 / 26.20 | 46.85 / 49.05 / 48.50 |
| 2 | C8 | 114,939 | 829,807 | 10.000155 | 82,979.4 | 0.097 / 0.199 | 123.5 | 111.2 | 26.53 / 26.53 | 25.81 / 25.81 | 45.20 / 49.60 / 47.95 |
| 3 | C8 | 114,114 | 827,384 | 10.000179 | 82,736.9 | 0.098 / 0.197 | 123.3 | 111.6 | 26.53 / 26.53 | 25.80 / 25.80 | 44.65 / 49.60 / 48.50 |
| 3 | C16 | 114,857 | 825,680 | 10.000289 | 82,565.6 | 0.196 / 0.318 | 116.2 | 110.1 | 26.53 / 26.53 | 26.19 / 26.19 | 45.75 / 49.60 / 47.40 |

## Rust

### Native C → Rust on Core 3.4

The December 26, 2026 run used Rust 1.92.0 and a pre-release 3.4.1 crate.
All 3,373,739 measured requests received a validated reply. There were
zero deadletters and zero connection failures. All four runs passed at
`throttled=0x0`, with a 42°C cooldown ceiling before warm-up.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 118,921 | 836,119 | 10.000174 | 83,610.4 | 0.097 / 0.153 | 125.2 | 112.7 | 22.80 / 22.80 | 25.81 / 25.81 | 40.80 / 43.55 / 42.45 |
| 1 | C16 | 119,341 | 864,154 | 10.000278 | 86,413.0 | 0.192 / 0.293 | 128.1 | 117.7 | 22.80 / 22.80 | 26.20 / 26.20 | 40.25 / 44.65 / 43.55 |
| 2 | C16 | 118,412 | 825,205 | 10.000287 | 82,518.1 | 0.197 / 0.300 | 122.5 | 111.7 | 22.80 / 22.80 | 26.20 / 26.20 | 39.15 / 44.10 / 43.00 |
| 2 | C8 | 119,946 | 848,261 | 10.000172 | 84,824.6 | 0.097 / 0.128 | 125.6 | 113.1 | 22.80 / 22.80 | 25.81 / 25.81 | 40.80 / 44.10 / 41.90 |

| Measured input | SHA-256 |
| --- | --- |
| Rust 3.4.1 candidate crate | `69ffa0b462a7642696c63bdf50ee2c1855d098706891fbafde146360e2238caa` |
| Rust receiver executable | `fa6e14916bd131ec5ed8eaf80374500ec986fc47d5e4c36aa891db85d92222b3` |
| Loaded Core 3.4 library | `4f428b1dcae65c789cd0af46b9c953e405b0073230aa782811b4f9685b70096e` |

[Summary](README.md#rust) · [C generator, measurement rules and replay limits](benchmark-rpi5.md#rust)

### Original three-pair comparison

Native C → Rust using `coakka-runtime-rs-3.4.1.tar.gz` (locked source candidate). Package or lock SHA-256 `3a86b3911d1129cc5ff8d8a0cf36ad4a66b07e7b178397372565927a050ad40d`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 117,929 | 827,364 | 10.000117 | 82,735.4 | 0.099 / 0.141 | 123.4 | 112.6 | 22.81 / 22.81 | 25.81 / 25.81 | 44.65 / 49.05 / 46.85 |
| 1 | C16 | 117,743 | 848,202 | 10.000275 | 84,817.9 | 0.194 / 0.294 | 122.5 | 115.8 | 22.83 / 22.83 | 26.19 / 26.19 | 45.75 / 48.50 / 48.50 |
| 2 | C16 | 113,907 | 806,977 | 10.000319 | 80,695.1 | 0.200 / 0.315 | 119.8 | 110.6 | 22.80 / 22.80 | 26.20 / 26.20 | 46.30 / 49.05 / 48.50 |
| 2 | C8 | 118,372 | 827,233 | 10.000163 | 82,722.0 | 0.098 / 0.131 | 121.8 | 111.2 | 22.83 / 22.83 | 25.81 / 25.81 | 45.75 / 49.05 / 48.50 |
| 3 | C8 | 116,975 | 838,269 | 10.000120 | 83,825.9 | 0.098 / 0.135 | 125.6 | 113.7 | 22.83 / 22.83 | 25.80 / 25.80 | 46.85 / 49.60 / 47.95 |
| 3 | C16 | 119,577 | 835,807 | 10.000257 | 83,578.5 | 0.196 / 0.301 | 121.4 | 114.2 | 22.80 / 22.81 | 26.20 / 26.20 | 46.30 / 49.05 / 47.95 |

## Zig

Native C → Zig using `coakka-runtime-zig-3.4.1-source.tar.gz` (locked source candidate). Package or lock SHA-256 `6f06862768c3ad48cb12f5a9e297bb4d159dac61659aa758d3240e215bc1e4ba`.

Cooldown ceiling before each timed turn was 44°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 122,159 | 924,254 | 10.000161 | 92,423.9 | 0.089 / 0.123 | 126.5 | 124.3 | 25.78 / 25.78 | 25.81 / 25.81 | 45.20 / 49.60 / 48.50 |
| 1 | C16 | 121,645 | 924,869 | 10.000264 | 92,484.5 | 0.179 / 0.283 | 125.1 | 123.6 | 25.77 / 25.77 | 26.20 / 26.20 | 46.30 / 49.60 / 49.05 |
| 2 | C16 | 115,930 | 868,571 | 10.000363 | 86,853.9 | 0.188 / 0.312 | 117.3 | 117.6 | 25.77 / 25.77 | 26.19 / 26.20 | 45.75 / 49.60 / 47.40 |
| 2 | C8 | 121,487 | 924,253 | 10.000141 | 92,424.0 | 0.089 / 0.124 | 126.7 | 125.0 | 25.78 / 25.78 | 25.81 / 25.81 | 45.75 / 49.60 / 47.95 |
| 3 | C8 | 119,173 | 929,726 | 10.000250 | 92,970.3 | 0.085 / 0.127 | 132.8 | 126.3 | 25.78 / 25.78 | 25.81 / 25.81 | 44.65 / 49.60 / 48.50 |
| 3 | C16 | 121,715 | 921,620 | 10.000257 | 92,159.6 | 0.180 / 0.286 | 121.6 | 122.7 | 25.78 / 25.78 | 26.20 / 26.20 | 45.75 / 49.60 / 48.50 |

## Mojo

Native C → Mojo using `coakka-runtime-mojo-3.4.1-source.tar.gz` (locked source candidate). Package or lock SHA-256 `67de4fe220574c40357f007d68d355b0929b217b75747361b303bda0bcb5cb68`.

Cooldown ceiling before each timed turn was 43°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 122,532 | 926,970 | 10.000126 | 92,695.8 | 0.089 / 0.126 | 128.1 | 124.9 | 41.34 / 41.34 | 25.80 / 25.80 | 45.20 / 49.60 / 47.40 |
| 1 | C16 | 121,670 | 891,929 | 10.000274 | 89,190.5 | 0.186 / 0.286 | 116.2 | 119.9 | 41.33 / 41.33 | 26.20 / 26.20 | 45.75 / 49.05 / 46.30 |
| 2 | C16 | 121,819 | 881,012 | 10.000265 | 88,098.9 | 0.187 / 0.294 | 113.6 | 117.9 | 41.33 / 41.33 | 26.19 / 26.19 | 46.30 / 49.60 / 48.50 |
| 2 | C8 | 117,479 | 924,149 | 10.000138 | 92,413.6 | 0.085 / 0.130 | 134.2 | 127.6 | 41.33 / 41.33 | 25.81 / 25.81 | 44.65 / 49.60 / 46.85 |
| 3 | C8 | 121,594 | 937,041 | 10.000134 | 93,702.8 | 0.086 / 0.123 | 130.5 | 126.9 | 41.33 / 41.33 | 25.81 / 25.81 | 44.65 / 49.60 / 49.05 |
| 3 | C16 | 120,583 | 877,034 | 10.000250 | 87,701.2 | 0.187 / 0.299 | 113.2 | 118.7 | 41.33 / 41.33 | 26.20 / 26.20 | 45.75 / 48.50 / 46.85 |

## Electron

Native C → Electron using `coakka-runtime-electron-3.4.1.tgz`. Package or lock SHA-256 `3bbf576e7ad04b1f604b099326b088665edad7414dab5c72bb74348533317325`.

Cooldown ceiling before each timed turn was 46°C.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 18,232 | 73,101 | 10.000756 | 7,309.5 | 0.989 / 3.907 | 127.7 | 29.0 | 608.36 / 609.89 | 25.88 / 25.88 | 46.30 / 47.95 / 45.75 |
| 1 | C16 | 17,861 | 70,365 | 10.005087 | 7,032.9 | 2.072 / 6.496 | 127.2 | 23.9 | 607.75 / 609.09 | 26.30 / 26.30 | 46.30 / 47.40 / 45.75 |
| 2 | C16 | 18,282 | 71,116 | 10.001934 | 7,110.2 | 2.057 / 6.478 | 128.6 | 24.5 | 607.79 / 609.08 | 26.30 / 26.30 | 46.30 / 47.40 / 45.20 |
| 2 | C8 | 18,037 | 68,315 | 10.000479 | 6,831.2 | 1.063 / 3.672 | 127.2 | 24.9 | 603.19 / 604.44 | 25.89 / 25.89 | 46.30 / 47.40 / 46.85 |
| 3 | C8 | 18,123 | 70,104 | 10.005301 | 7,006.7 | 1.044 / 3.439 | 127.6 | 25.2 | 607.81 / 609.27 | 25.89 / 25.89 | 45.75 / 47.40 / 46.30 |
| 3 | C16 | 17,782 | 70,575 | 10.002094 | 7,056.0 | 2.069 / 6.494 | 127.4 | 26.3 | 602.41 / 603.64 | 26.30 / 26.30 | 45.75 / 47.40 / 46.30 |

## Tauri

Native C → Tauri using `coakka-runtime-tauri-intents-3.4.1-source.tar.gz` (locked source candidate). Package or lock SHA-256 `b0907e44bd0eee41ecf1e8d0bd656a932545b5da18167ed3dff1af2020a0851a`.

Cooldown ceiling before each timed turn was 42.5°C. The original governor applied during cooldown.

A thermal rejection interrupted the third pair. The two accepted pairs were retained. The third pair ran in a fresh namespace with the same sealed fixture and settings.

| Pair | Concurrency | Warm-up replies | Measured replies | Elapsed (s) | Round-trips/s | p50 / p99 (ms) | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) | Start / peak / post °C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | C8 | 85,915 | 547,371 | 10.000121 | 54,736.4 | 0.138 / 0.281 | 130.8 | 136.5 | 197.92 / 197.94 | 25.89 / 25.89 | 45.20 / 49.60 / 49.05 |
| 1 | C16 | 86,586 | 451,766 | 10.000398 | 45,174.8 | 0.356 / 0.567 | 72.5 | 93.5 | 197.88 / 197.88 | 26.27 / 26.27 | 43.55 / 47.40 / 45.20 |
| 2 | C16 | 87,071 | 461,160 | 10.000364 | 46,114.3 | 0.352 / 0.559 | 74.9 | 94.0 | 197.83 / 197.83 | 26.25 / 26.25 | 45.20 / 47.40 / 45.20 |
| 2 | C8 | 79,437 | 535,348 | 10.000225 | 53,533.6 | 0.142 / 0.266 | 129.9 | 138.6 | 197.84 / 197.84 | 25.91 / 25.91 | 45.20 / 49.60 / 48.50 |
| 3 | C8 | 85,465 | 553,358 | 10.000129 | 55,335.1 | 0.136 / 0.273 | 131.3 | 138.8 | 197.88 / 197.88 | 25.89 / 25.89 | 43.00 / 46.85 / 45.75 |
| 3 | C16 | 81,037 | 476,891 | 10.000340 | 47,687.5 | 0.351 / 0.572 | 95.5 | 105.6 | 197.80 / 197.80 | 26.28 / 26.28 | 43.55 / 46.30 / 44.65 |

# CoAkka HTTP Runtime 2.3.1 on Raspberry Pi 5

Release confirmation for native SDK 2.3.0 and connectors 2.3.1.

[Individual runs](benchmark-runs-rpi5.md) · [Evidence](evidence-rpi5.md)

## Contents

[C](#native-c) · [C++](#native-c-host) · [Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python) · [JVM](#jvm) · [C#](#c-on-net) · [Swift](#swift)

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
| CoAkka Go | 92,597.0 | 92,259.5–93,067.6 | 1.217 | 149.2 | 92.2 | 35.64 / 25.59 / 26.41 / 25.55 | 29.30 / 47.09 | 47.40 |

## Node.js

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 86,478.1 | 85,553.2–86,884.6 | 0.993 | 192.3 | 80.3 | 62.70 / 72.20 / 72.36 / 72.20 | 28.05 / 44.55 | 48.50 |

## Bun

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 80,557.1 | 76,486.8–80,850.9 | 1.949 | 186.5 | 77.0 | 52.53 / 72.81 / 74.84 / 70.30 | 26.80 / 42.55 | 47.95 |

## Python

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Python | 73,504.3 | 73,252.0–73,565.8 | 1.177 | 180.1 | 76.4 | 46.56 / 46.56 / 46.58 / 46.56 | 25.80 / 39.55 | 47.95 |

## JVM

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka JVM | 79,766.7 | 78,833.4–80,258.0 | 1.125 | 117.4 | 79.1 | 90.88 / 244.20 / 246.39 / 244.20 | 26.80 / 42.05 | 47.95 |

## C# on .NET

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka C# | 93,599.0 | 92,902.6–94,780.5 | 0.857 | 135.9 | 92.9 | 52.95 / 60.03 / 60.41 / 60.03 | 29.59 / 47.59 | 49.05 |

## Swift

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Swift | 96,434.1 | 95,566.1–96,456.9 | 0.905 | 158.6 | 92.3 | 30.83 / 30.83 / 30.83 / 30.83 | 30.05 / 48.05 | 47.40 |

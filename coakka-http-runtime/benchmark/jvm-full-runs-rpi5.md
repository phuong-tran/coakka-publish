# JVM server comparison on Raspberry Pi 5

Ranking requires three 30-second warm-ups and a separate 40-second check
within 5% of the throughput median.

This page records the original JVM campaign and its 49.60°C stop
threshold. See the later replay for turns evaluated with a start below
50°C and a measured peak and post-run temperature of at most 50°C.
[Pi 5 temperature rechecks](../../docs/pi5-benchmark-reproduction-2026-12-03.md#kotlin-frameworks)

## Qualified results

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka JVM | 81,490.6 | 81,406.1–81,680.8 | 0.827 | 116.3 | 80.0 | 90.95 / 241.47 / 243.30 / 241.88 | 27.59 / 43.09 | 47.95 |
| Tomcat direct servlet | 70,874.3 | 65,213.1–71,684.3 | 1.716 | 181.6 | 83.4 | 94.33 / 262.73 / 269.23 / 263.23 | 25.55 / 39.05 | 49.05 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 17,581.8 | 15,050.3–17,932.5 | 104.137 | 198.4 | 23.2 | 107.55 / 237.20 / 238.70 / 244.25 | 15.05 / 18.55 | 48.50 |

## Excluded from the comparison

- Jetty 12.1.13 — 3/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff.
- Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 — 40 s check was -28.24% from the 30 s median.
- Undertow 2.3.26.Final — 0/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff.
- Vert.x Web 4.5.34 — 0/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff.

## Warm-up checks

| Fixture | 30 s observed median req/s | 40 s check req/s | Stability |
| --- | ---: | ---: | --- |
| CoAkka JVM | 81,490.6 | 81,523.9 | 40 s check was +0.04% from the 30 s median |
| Tomcat direct servlet | 70,874.3 | 67,726.8 | 40 s check was -4.44% from the 30 s median |
| Jetty 12.1.13 | 76,791.9 | — | 3/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 55,883.3 | 40,104.5 | 40 s check was -28.24% from the 30 s median |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 17,581.8 | 18,049.4 | 40 s check was +2.66% from the 30 s median |
| Undertow 2.3.26.Final | — | — | 0/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff |
| Vert.x Web 4.5.34 | — | — | 0/3 timed runs and 0/1 warm-up checks passed. A required run reached the 49.60°C cutoff |

## Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka JVM | 01-kotlin-coakka-1 | 40 | 81,523.9 | 0.823 | 11.70 | 40.80 / 47.95 | Admitted | 117.0 | 80.1 | 242.80 / 242.80 | 27.59 / 42.59 |
| CoAkka JVM | 01-kotlin-coakka-1 | 30 | 81,680.8 | 0.824 | 11.63 | 38.60 / 45.75 | Admitted | 116.3 | 80.3 | 241.47 / 241.47 | 27.80 / 43.05 |
| CoAkka JVM | 02-kotlin-coakka-1 | 30 | 81,406.1 | 0.825 | 11.63 | 41.35 / 47.95 | Admitted | 116.3 | 79.7 | 241.36 / 241.36 | 27.34 / 42.59 |
| CoAkka JVM | 03-kotlin-coakka-1 | 30 | 81,490.6 | 0.827 | 11.65 | 40.25 / 47.95 | Admitted | 116.5 | 80.0 | 243.30 / 243.30 | 27.59 / 43.09 |
| Tomcat direct servlet | 01-jvm-tomcat-direct-1 | 40 | — | — | — | — | Rejected | — | — | — | — |
| Tomcat direct servlet | 01-jvm-tomcat-direct-2 | 40 | 67,726.8 | 1.792 | 17.52 | 39.70 / 49.05 | Admitted | 175.1 | 80.5 | 264.47 / 264.72 | 25.09 / 37.59 |
| Tomcat direct servlet | 01-jvm-tomcat-direct-1 | 30 | 71,684.3 | 1.711 | 18.26 | 39.15 / 48.50 | Admitted | 182.5 | 84.2 | 269.23 / 269.23 | 26.55 / 39.05 |
| Tomcat direct servlet | 02-jvm-tomcat-direct-1 | 30 | 70,874.3 | 1.716 | 18.16 | 40.25 / 49.05 | Admitted | 181.6 | 83.4 | 262.73 / 262.73 | 25.55 / 38.55 |
| Tomcat direct servlet | 03-jvm-tomcat-direct-1 | 30 | — | — | — | 40.80 / 49.60 | Thermal cutoff | — | — | — | — |
| Tomcat direct servlet | 03-jvm-tomcat-direct-2 | 30 | 65,213.1 | 1.833 | 17.89 | 39.70 / 49.05 | Admitted | 178.9 | 78.6 | 262.17 / 262.17 | 24.05 / 36.05 |
| Jetty 12.1.13 | 01-kotlin-jetty-1 | 40 | — | — | — | 38.05 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 01-kotlin-jetty-1 | 30 | 75,096.9 | 1.108 | 19.85 | 39.70 / 48.50 | Admitted | 198.5 | 89.0 | 243.11 / 243.11 | 26.55 / 40.05 |
| Jetty 12.1.13 | 02-kotlin-jetty-1 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 02-kotlin-jetty-2 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 02-kotlin-jetty-3 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 02-kotlin-jetty-4 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 02-kotlin-jetty-5 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 02-kotlin-jetty-6 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 02-kotlin-jetty-7 | 30 | 132,528.2 | 0.956 | 19.86 | 37.50 / 49.05 | Admitted | 198.6 | 135.6 | 246.00 / 246.00 | 37.05 / 50.05 |
| Jetty 12.1.13 | 03-kotlin-jetty-1 | 30 | — | — | — | 41.35 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 03-kotlin-jetty-2 | 30 | — | — | — | 40.80 / 49.60 | Thermal cutoff | — | — | — | — |
| Jetty 12.1.13 | 03-kotlin-jetty-3 | 30 | 76,791.9 | 1.069 | 19.89 | 38.60 / 48.50 | Admitted | 198.8 | 91.3 | 246.97 / 246.97 | 27.05 / 41.05 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 01-kotlin-webflux-1 | 40 | — | — | — | 40.80 / 49.60 | Thermal cutoff | — | — | — | — |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 01-kotlin-webflux-2 | 40 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 01-kotlin-webflux-3 | 40 | 40,104.5 | 2.023 | 19.82 | 39.15 / 48.50 | Admitted | 198.2 | 52.2 | 386.34 / 386.34 | 19.59 / 27.09 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 01-kotlin-webflux-1 | 30 | 55,883.3 | 1.402 | 19.85 | 39.70 / 48.50 | Admitted | 198.5 | 66.2 | 380.31 / 380.31 | 22.84 / 33.59 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 02-kotlin-webflux-1 | 30 | — | — | — | 40.80 / 49.60 | Thermal cutoff | — | — | — | — |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 02-kotlin-webflux-2 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 02-kotlin-webflux-3 | 30 | 57,224.7 | 1.370 | 19.85 | 39.15 / 48.50 | Admitted | 198.5 | 68.3 | 461.94 / 461.94 | 23.05 / 33.55 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 03-kotlin-webflux-1 | 30 | 54,432.1 | 1.436 | 19.89 | 39.70 / 49.05 | Admitted | 198.9 | 65.2 | 383.36 / 383.36 | 22.55 / 33.05 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 01-kotlin-mvc-tomcat-1 | 40 | 18,049.4 | 100.344 | 20.83 | 40.80 / 49.05 | Admitted | 198.3 | 24.9 | 244.08 / 246.30 | 15.55 / 19.05 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 01-kotlin-mvc-tomcat-1 | 30 | 17,581.8 | 104.137 | 20.77 | 38.60 / 48.50 | Admitted | 198.2 | 23.2 | 237.20 / 238.70 | 15.05 / 18.55 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 02-kotlin-mvc-tomcat-1 | 30 | 17,932.5 | 102.042 | 20.39 | 40.80 / 48.50 | Admitted | 198.4 | 23.7 | 233.39 / 233.89 | 15.30 / 18.55 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 03-kotlin-mvc-tomcat-1 | 30 | 15,050.3 | 114.063 | 20.56 | 40.80 / 48.50 | Admitted | 198.4 | 21.1 | 237.48 / 237.98 | 14.55 / 17.55 |
| Undertow 2.3.26.Final | 01-kotlin-undertow-1 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 01-kotlin-undertow-2 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 01-kotlin-undertow-3 | 30 | — | — | — | 38.05 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 01-kotlin-undertow-4 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 01-kotlin-undertow-5 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 01-kotlin-undertow-6 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 01-kotlin-undertow-7 | 30 | — | — | — | — | Cooldown timed out | — | — | — | — |
| Undertow 2.3.26.Final | 01-kotlin-undertow-8 | 30 | — | — | — | 38.05 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 02-kotlin-undertow-1 | 30 | — | — | — | 39.70 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 02-kotlin-undertow-2 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 02-kotlin-undertow-3 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 02-kotlin-undertow-4 | 30 | — | — | — | — | Rejected | — | — | — | — |
| Undertow 2.3.26.Final | 03-kotlin-undertow-1 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 03-kotlin-undertow-2 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Undertow 2.3.26.Final | 03-kotlin-undertow-3 | 30 | — | — | — | 39.15 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 01-kotlin-vertx-1 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 01-kotlin-vertx-2 | 30 | — | — | — | 39.70 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 01-kotlin-vertx-3 | 30 | — | — | — | 38.05 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 01-kotlin-vertx-4 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 01-kotlin-vertx-5 | 30 | — | — | — | 39.70 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 01-kotlin-vertx-6 | 30 | — | — | — | 38.60 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 01-kotlin-vertx-7 | 30 | — | — | — | 36.40 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 02-kotlin-vertx-1 | 30 | — | — | — | 40.80 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 02-kotlin-vertx-2 | 30 | — | — | — | 40.25 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 02-kotlin-vertx-3 | 30 | — | — | — | 37.50 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 02-kotlin-vertx-4 | 30 | — | — | — | — | Cooldown timed out | — | — | — | — |
| Vert.x Web 4.5.34 | 03-kotlin-vertx-1 | 30 | — | — | — | 39.70 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 03-kotlin-vertx-2 | 30 | — | — | — | 40.80 / 49.60 | Thermal cutoff | — | — | — | — |
| Vert.x Web 4.5.34 | 03-kotlin-vertx-3 | 30 | — | — | — | 38.05 / 49.60 | Thermal cutoff | — | — | — | — |

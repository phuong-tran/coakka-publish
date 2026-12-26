# JVM server comparison on Raspberry Pi 5

Each server needs three valid measurements after 30 seconds of warm-up.
A separate check after 40 seconds must fall within 5% of the median.
Any thermal rejection excludes that server from the comparison.
The [evidence](evidence-rpi5.md) retains all attempts, including retries.

## Qualified results

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka JVM | 82,848.0 | 82,726.5–82,959.1 | 0.813 | 115.4 | 81.4 | 90.86 / 241.56 / 241.58 / 241.58 | 27.80 / 43.59 | 44.10 |
| Jetty 12.1.13 | 154,486.5 | 94,948.6–158,757.1 | 0.813 | 198.5 | 152.0 | 82.64 / 246.17 / 247.25 / 246.36 | 42.05 / 50.09 | 49.60 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 49,580.1 | 48,546.5–54,986.9 | 1.571 | 198.5 | 60.4 | 103.09 / 387.00 / 388.06 / 387.00 | 21.84 / 33.05 | 47.40 |

## Excluded from the comparison

- Tomcat direct servlet — 2/3 timed runs and 1/1 warm-up checks passed. The generator reported more completed requests than starts.
- Spring MVC 6.2.19 + Tomcat 10.1.50 — 40 s check was +28.68% from the original three-run median.
- Undertow 2.3.26.Final — Temperature outside the admission limits (maximum 50.70°C). All results for this receiver are excluded.
- Vert.x Web 4.5.34 — Temperature outside the admission limits (maximum 51.25°C). All results for this receiver are excluded.

## Warm-up checks

| Fixture | 30 s observed median req/s | 40 s check req/s | Stability |
| --- | ---: | ---: | --- |
| CoAkka JVM | 82,848.0 | 82,786.1 | 40 s check was -0.07% from the 30 s median |
| Tomcat direct servlet | 65,493.1 | 63,393.3 | 2/3 timed runs and 1/1 warm-up checks passed. The generator reported more completed requests than starts |
| Jetty 12.1.13 | 154,486.5 | 149,773.2 | 40 s check was -3.05% from the 30 s median |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 49,580.1 | 50,759.9 | 40 s check was +2.38% from the 30 s median |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 17,763.8 | 22,858.8 | 40 s check was +28.68% from the original three-run median |
| Undertow 2.3.26.Final | — | — | Temperature outside the admission limits (maximum 50.70°C). All results for this receiver are excluded |
| Vert.x Web 4.5.34 | — | — | Temperature outside the admission limits (maximum 51.25°C). All results for this receiver are excluded |

## Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka JVM | 01-kotlin-coakka-1 | 30 | 82,726.5 | 0.827 | 11.55 | 41.90 / 43.00 | Admitted | 115.4 | 81.6 | 241.56 / 241.56 | 27.80 / 43.55 |
| CoAkka JVM | 02-kotlin-coakka-1 | 30 | 82,959.1 | 0.813 | 11.56 | 41.90 / 44.10 | Admitted | 115.6 | 81.4 | 241.09 / 241.09 | 27.84 / 43.59 |
| CoAkka JVM | 03-kotlin-coakka-1 | 30 | 82,848.0 | 0.813 | 11.53 | 41.35 / 44.10 | Admitted | 115.3 | 81.4 | 241.58 / 241.58 | 27.80 / 43.05 |
| CoAkka JVM | 01-kotlin-coakka-1 | 40 | 82,786.1 | 0.821 | 11.60 | 44.10 / 45.20 | Admitted | 116.0 | 81.4 | 242.56 / 242.56 | 28.09 / 43.09 |
| Tomcat direct servlet | 01-jvm-tomcat-direct-1 | 30 | 66,538.3 | 1.763 | 17.38 | 43.55 / 44.65 | Admitted | 173.8 | 80.0 | 264.00 / 264.00 | 24.55 / 37.05 |
| Tomcat direct servlet | 02-jvm-tomcat-direct-1 | 30 | — | — | 73.97 | — | Generator reported 617920 started and 617921 completed requests. | 184.5 | 56.8 | 262.50 / 265.61 | 12.05 / 35.55 |
| Tomcat direct servlet | 03-jvm-tomcat-direct-1 | 30 | 64,447.9 | 1.879 | 17.42 | 43.55 / 45.20 | Admitted | 174.1 | 77.5 | 263.94 / 263.94 | 24.59 / 36.59 |
| Tomcat direct servlet | 01-jvm-tomcat-direct-1 | 40 | 63,393.3 | 1.942 | 17.24 | 45.20 / 46.85 | Admitted | 172.4 | 77.5 | 264.12 / 264.12 | 24.34 / 36.09 |
| Jetty 12.1.13 | 01-kotlin-jetty-1 | 30 | 158,757.1 | 0.785 | 19.83 | 45.20 / 47.40 | Admitted | 198.3 | 153.7 | 246.17 / 246.17 | 42.59 / 50.09 |
| Jetty 12.1.13 | 02-kotlin-jetty-1 | 30 | 154,486.5 | 0.813 | 19.86 | 47.95 / 49.60 | Admitted | 198.6 | 152.0 | 247.25 / 247.25 | 42.05 / 50.05 |
| Jetty 12.1.13 | 03-kotlin-jetty-1 | 30 | 94,948.6 | 1.120 | 19.85 | 45.75 / 47.40 | Admitted | 198.5 | 106.8 | 245.86 / 245.86 | 30.55 / 47.55 |
| Jetty 12.1.13 | 01-kotlin-jetty-1 | 40 | 149,773.2 | 0.842 | 19.95 | 46.85 / 49.05 | Admitted | 199.5 | 148.4 | 241.47 / 241.47 | 40.55 / 50.05 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 01-kotlin-webflux-1 | 30 | 49,580.1 | 1.571 | 19.83 | 45.20 / 46.85 | Admitted | 198.3 | 60.4 | 387.00 / 387.00 | 21.84 / 31.09 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 02-kotlin-webflux-1 | 30 | 48,546.5 | 1.623 | 19.87 | 45.20 / 46.30 | Admitted | 198.7 | 59.9 | 388.06 / 388.06 | 21.59 / 30.59 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 03-kotlin-webflux-1 | 30 | 54,986.9 | 1.404 | 19.86 | 45.75 / 47.40 | Admitted | 198.5 | 64.9 | 383.11 / 383.11 | 22.80 / 33.05 |
| Spring WebFlux 6.2.19 + Reactor Netty 1.2.18 | 01-kotlin-webflux-1 | 40 | 50,759.9 | 1.550 | 19.83 | 45.20 / 48.50 | Admitted | 198.2 | 61.0 | 382.22 / 382.22 | 22.09 / 31.09 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 01-kotlin-mvc-tomcat-1 | 30 | 17,763.8 | 104.168 | 20.53 | 45.20 / 45.75 | Admitted | 198.5 | 23.6 | 238.89 / 246.77 | 15.05 / 18.55 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 02-kotlin-mvc-tomcat-1 | 30 | 17,882.8 | 102.880 | 20.13 | 44.65 / 45.20 | Admitted | 198.0 | 23.8 | 226.12 / 240.20 | 15.30 / 18.55 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 03-kotlin-mvc-tomcat-1 | 30 | 15,323.2 | 105.244 | 20.19 | 44.65 / 45.75 | Admitted | 198.6 | 22.3 | 240.61 / 247.11 | 15.05 / 18.05 |
| Spring MVC 6.2.19 + Tomcat 10.1.50 | 01-kotlin-mvc-tomcat-1 | 40 | 22,858.8 | 56.386 | 20.20 | 45.75 / 47.40 | Admitted | 197.7 | 30.5 | 244.28 / 247.84 | 16.34 / 21.09 |

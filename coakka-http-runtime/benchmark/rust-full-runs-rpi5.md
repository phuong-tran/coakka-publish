# Rust server comparison on Raspberry Pi 5

[Overview](README.md#rust) · [Measurement method](benchmark-rpi5.md#rust) · [Evidence](evidence-rpi5.md#rust) · [JSON](rust-evidence-rpi5.json)

Native h2load → Rust on Core 2.5. The CoAkka server explicitly selected
`CpuPolicy::AUTO`. Core reported two active I/O loops on the two server CPUs.
All five servers handled HTTP/1.1 `GET /fixed` on 64 persistent connections.
The body was 32 bytes. Including response headers, h2load reported 148 bytes
per response for CoAkka and 266 for Rocket.

Each server needs three valid 10-second measurements after 30 seconds of warm-up.
A separate measurement after 40 seconds of warm-up must be within 5% of the
three-run median. Any thermal rejection excludes the entire server.

## Qualified results

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Rust 2.5.2 (AUTO) | 140,125.9 | 138,901.3–140,160.6 | 0.819 | 192.5 | 124.9 | 19.05 / 19.05 / 19.09 / 19.05 | 38.30 / 50.05 | 49.05 |
| Rocket 0.5.4 | 88,233.1 | 87,790.4–88,655.8 | 1.101 | 198.3 | 98.0 | 3.55 / 5.05 / 5.05 / 5.05 | 28.55 / 45.05 | 49.60 |

The p99 comes from the run with median throughput. CPU percentages use 100%
per logical core. The peak temperature in this table covers the three main
runs. The [averages](evidence-rpi5.md#averages) include pooled p99.

## Excluded from the comparison

- Hyper 1.13.1 — Timed start 50.70°C, measured peak 51.80°C. One generator core reached 100.00%. The server exited with status 1 (IncompleteMessage).
- Actix Web 4.25.0 — Measured peak 51.80°C. One generator core reached 100.00%.
- Axum 0.8.9 — Measured peak 50.70°C. One generator core reached 94.95%.

The timed window must start below 50°C and remain at or below 50°C through
the immediate post-run reading. Each generator core must stay below 90%
busy. Each excluded server stopped after its first attempt. The
[JSON](rust-evidence-rpi5.json) retains its readings and HTTP counts.

All three excluded servers completed more requests in their first window than
CoAkka did in its first window. The table compares only servers that passed
the same temperature, generator and stability checks.

## Warm-up checks

| Fixture | 30 s observed median req/s | 40 s check req/s | Stability |
| --- | ---: | ---: | --- |
| CoAkka Rust 2.5.2 (AUTO) | 140,125.9 | 141,003.0 | +0.63% |
| Rocket 0.5.4 | 88,233.1 | 87,885.4 | -0.39% |

The check uses the same binary and a 10-second window after 40 seconds of
warm-up. The last column shows the difference from the original median.
Excluded servers have no stability check.

## Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Rust 2.5.2 (AUTO) | 01-rust-coakka-1 | 30 | 140,125.9 | 0.819 | 19.25 | 46.30 / 49.05 | Admitted | 192.5 | 124.9 | 19.05 / 19.05 | 38.30 / 50.05 |
| CoAkka Rust 2.5.2 (AUTO) | 02-rust-coakka-1 | 30 | 138,901.3 | 0.819 | 19.25 | 47.40 / 49.05 | Admitted | 192.5 | 124.8 | 19.05 / 19.05 | 38.05 / 50.05 |
| CoAkka Rust 2.5.2 (AUTO) | 03-rust-coakka-1 | 30 | 140,160.6 | 0.822 | 19.24 | 46.30 / 48.50 | Admitted | 192.3 | 125.7 | 19.09 / 19.09 | 38.30 / 50.05 |
| CoAkka Rust 2.5.2 (AUTO) | 01-rust-coakka-1 | 40 | 141,003.0 | 0.811 | 19.30 | 47.95 / 49.60 | Admitted | 193.0 | 126.0 | 19.05 / 19.05 | 39.05 / 50.05 |
| Rocket 0.5.4 | 01-rust-rocket-1 | 30 | 87,790.4 | 1.110 | 19.84 | 47.95 / 49.60 | Admitted | 198.4 | 97.1 | 5.05 / 5.05 | 28.55 / 45.05 |
| Rocket 0.5.4 | 02-rust-rocket-1 | 30 | 88,655.8 | 1.098 | 19.83 | 46.85 / 48.50 | Admitted | 198.3 | 98.0 | 5.05 / 5.05 | 29.05 / 45.05 |
| Rocket 0.5.4 | 03-rust-rocket-1 | 30 | 88,233.1 | 1.101 | 19.84 | 45.75 / 48.50 | Admitted | 198.3 | 98.1 | 5.05 / 5.05 | 28.55 / 45.05 |
| Rocket 0.5.4 | 01-rust-rocket-1 | 40 | 87,885.4 | 1.104 | 19.82 | 47.40 / 49.05 | Admitted | 198.2 | 97.1 | 4.55 / 4.55 | 29.09 / 45.59 |

## HTTP and terminal accounting

All timed requests for both qualified servers returned HTTP 200. In the
CoAkka AUTO check after 40 seconds of warm-up, h2load started and completed
**1,410,030 requests** in the 10-second measurement window.

### Why the server counted 23 extra terminal events

The server counts events from startup through shutdown, including probes
and warm-up. The counts matched in all three main runs. In the
[separate check](rust-evidence-rpi5.json), Rust handled **7,032,121 requests**
and Core reported **7,032,144 terminal events**.

**Client shutdown is the most likely explanation.** A terminal event marks
the end of an exchange. If a client disconnects while its request is queued,
Core can end the exchange before Rust receives the request. Rust then sees
the terminal event without a corresponding request.

Five diagnostic traces used the same Pi 5, Rust AUTO binary and Core library.
They were separate from the performance measurements.

- Keeping all 64 connections open produced no extra events. Closing the
  send side of 23 connections after Core accepted all 64 requests but
  before Rust received them produced exactly 23 extra events. The other
  41 clients all received HTTP 200.
- The counts matched when h2load waited for all 64,000 responses and when
  we repeated the 40-second warm-up and 10-second check.
- In a one-second run, all 10 extra events arrived within 17 microseconds
  after h2load shut down the send side of its last connection.

Each of the 6,917,402 requests delivered to Rust across those traces had
exactly one matching terminal event. Within each trace, every extra event
had a distinct exchange ID and none matched a request delivered to Rust.
We found no duplicate terminal events. The original check logged only totals,
so we cannot confirm the cause of each of the original 23 events.

The host check requires at least as many terminal events as handled
requests, zero other events and a clean shutdown.

# Bun.serve() and CoAkka Bun on Raspberry Pi 5

The paired run uses Bun 1.4.2, the measured connections for warm-up, and
explicit `development: false` for the direct fixture.

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 81,893.7 | 80,466.3–82,796.7 | 1.951 | 187.9 | 79.7 | 52.58 / 72.83 / 73.92 / 61.38 | 27.55 / 43.05 | 43.00 |
| Bun.serve() | 38,251.1 | 38,155.1–43,164.2 | 2.543 | 99.8 | 46.5 | 25.19 / 43.73 / 46.97 / 36.50 | 19.30 / 28.05 | 40.80 |

## Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Bun | 01-bun-coakka-1 | 5 | 82,409.9 | 1.950 | 18.90 | 40.25 / 42.45 | Admitted | 189.0 | 81.8 | 72.92 / 73.92 | 27.55 / 43.05 |
| CoAkka Bun | 02-bun-coakka-1 | 5 | 81,893.7 | 1.951 | 18.78 | 39.15 / 42.45 | Admitted | 187.8 | 79.9 | 73.42 / 73.58 | 27.80 / 43.05 |
| CoAkka Bun | 03-bun-coakka-1 | 5 | 80,702.2 | 1.945 | 18.79 | 40.80 / 42.45 | Admitted | 187.9 | 78.5 | 72.83 / 73.33 | 27.34 / 42.59 |
| CoAkka Bun | 04-bun-coakka-1 | 5 | 82,796.7 | 1.868 | 18.95 | 41.35 / 43.00 | Admitted | 189.5 | 79.7 | 71.66 / 73.00 | 27.55 / 43.05 |
| CoAkka Bun | 05-bun-coakka-1 | 5 | 80,466.3 | 1.965 | 18.48 | 41.35 / 43.00 | Admitted | 184.8 | 78.6 | 72.45 / 72.95 | 27.55 / 42.55 |
| Bun.serve() | 01-bun-direct-1 | 5 | 38,155.1 | 2.560 | 9.98 | 38.60 / 40.25 | Admitted | 99.8 | 45.7 | 43.73 / 46.97 | 19.30 / 26.05 |
| Bun.serve() | 02-bun-direct-1 | 5 | 43,164.2 | 2.456 | 9.98 | 38.60 / 40.80 | Admitted | 99.8 | 50.8 | 43.84 / 46.17 | 20.05 / 28.05 |
| Bun.serve() | 03-bun-direct-1 | 5 | 38,251.1 | 2.543 | 9.99 | 38.60 / 39.70 | Admitted | 99.8 | 46.5 | 43.16 / 46.16 | 19.30 / 26.55 |

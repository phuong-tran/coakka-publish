# Bun.serve() and CoAkka Bun on Raspberry Pi 5

The paired run uses Bun 1.4.2, the measured connections for warm-up, and
explicit `development: false` for the direct fixture.

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 82,012.4 | 80,864.3–82,664.5 | 1.937 | 189.7 | 79.8 | 52.55 / 72.72 / 74.53 / 64.34 | 27.59 / 43.59 | 46.30 |
| Bun.serve() | 38,765.7 | 38,707.0–38,776.2 | 2.523 | 99.8 | 46.6 | 25.19 / 43.59 / 46.81 / 36.73 | 19.34 / 26.59 | 44.10 |

## Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Bun | 01-bun-coakka-1 | 5 | 82,664.5 | 1.518 | 19.10 | 35.30 / 44.10 | Admitted | 191.0 | 77.6 | 74.03 / 74.53 | 27.84 / 43.59 |
| CoAkka Bun | 02-bun-coakka-1 | 5 | 80,864.3 | 1.950 | 18.71 | 38.05 / 45.75 | Admitted | 187.1 | 79.8 | 72.52 / 73.02 | 27.59 / 42.59 |
| CoAkka Bun | 03-bun-coakka-1 | 5 | 82,012.4 | 1.937 | 18.97 | 37.50 / 46.30 | Admitted | 189.7 | 80.3 | 72.72 / 73.80 | 27.55 / 43.05 |
| Bun.serve() | 01-bun-direct-1 | 5 | 38,765.7 | 2.523 | 9.98 | 36.95 / 43.00 | Admitted | 99.8 | 46.7 | 43.93 / 46.81 | 19.55 / 26.55 |
| Bun.serve() | 02-bun-direct-1 | 5 | 38,776.2 | 2.546 | 9.98 | 36.95 / 43.00 | Admitted | 99.8 | 46.6 | 43.34 / 46.20 | 19.34 / 26.59 |
| Bun.serve() | 03-bun-direct-1 | 5 | 38,707.0 | 2.521 | 9.98 | 39.15 / 44.10 | Admitted | 99.8 | 46.5 | 43.59 / 46.52 | 19.34 / 26.59 |

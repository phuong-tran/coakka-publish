# Node.js and Bun CPU efficiency on Raspberry Pi 5

## Contents

[Node.js](#nodejs) · [Bun](#bun)

Throughput and p99 are from the median requests-per-CPU-second round.

## Node.js

| Fixture | Req/s | Median req/CPU-s | p99 (ms) | Server CPU % | Client CPU % | Server peak RSS (MiB) | Client peak RSS (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 84,878.3 | 44,635.2 | 1.880 | 190.2 | 79.9 | 74.03 | 50.55 | 47.95 |
| Fastify 5.12.4 | 16,750.7 | 16,749.3 | 4.164 | 100.1 | 21.8 | 87.33 | 21.55 | 44.10 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Node.js | 01-node-coakka-1 | 5 | 86,033.1 | 0.991 | 19.21 | 39.15 / 46.85 | Admitted | 192.1 | 80.1 | 73.48 / 73.48 | 44.05 / 50.05 |
| CoAkka Node.js | 02-node-coakka-1 | 5 | 84,277.4 | 1.935 | 18.92 | 39.15 / 47.95 | Admitted | 189.2 | 79.9 | 74.03 / 74.03 | 43.80 / 50.05 |
| CoAkka Node.js | 03-node-coakka-1 | 5 | 84,878.3 | 1.880 | 19.02 | 39.70 / 47.40 | Admitted | 190.2 | 79.4 | 74.03 / 74.03 | 44.05 / 50.55 |
| Fastify 5.12.4 | 01-node-fastify-1 | 5 | 15,980.6 | 4.423 | 10.01 | 39.70 / 43.55 | Admitted | 100.1 | 20.9 | 86.67 / 86.67 | 17.80 / 21.05 |
| Fastify 5.12.4 | 02-node-fastify-1 | 5 | 17,012.7 | 4.139 | 10.01 | 39.70 / 44.10 | Admitted | 100.1 | 21.8 | 86.38 / 86.38 | 18.05 / 21.55 |
| Fastify 5.12.4 | 03-node-fastify-1 | 5 | 16,750.7 | 4.164 | 10.00 | 39.70 / 44.10 | Admitted | 100.0 | 22.4 | 87.33 / 87.33 | 18.55 / 21.55 |

## Bun

| Fixture | Req/s | Median req/CPU-s | p99 (ms) | Server CPU % | Client CPU % | Server peak RSS (MiB) | Client peak RSS (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 81,377.3 | 42,685.3 | 1.852 | 190.6 | 80.8 | 74.47 | 50.05 | 47.40 |
| Bun.serve() | 38,551.3 | 38,401.3 | 2.566 | 100.4 | 46.2 | 46.39 | 34.09 | 45.20 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Bun | 01-bun-coakka-1 | 5 | 80,320.3 | 1.957 | 18.71 | 38.60 / 46.85 | Admitted | 187.1 | 79.8 | 72.52 / 73.52 | 42.30 / 50.05 |
| CoAkka Bun | 02-bun-coakka-1 | 5 | 81,708.0 | 1.685 | 19.16 | 39.15 / 47.40 | Admitted | 191.6 | 80.8 | 74.47 / 74.47 | 43.05 / 50.05 |
| CoAkka Bun | 03-bun-coakka-1 | 5 | 81,377.3 | 1.852 | 19.06 | 39.70 / 46.85 | Admitted | 190.6 | 80.9 | 73.02 / 73.52 | 42.55 / 50.05 |
| Bun.serve() | 01-bun-direct-1 | 5 | 38,522.0 | 2.514 | 10.03 | 39.70 / 44.10 | Admitted | 100.3 | 47.1 | 43.58 / 46.09 | 26.84 / 34.09 |
| Bun.serve() | 02-bun-direct-1 | 5 | 38,551.3 | 2.566 | 10.04 | 39.15 / 44.10 | Admitted | 100.4 | 46.0 | 43.66 / 46.38 | 26.84 / 34.09 |
| Bun.serve() | 03-bun-direct-1 | 5 | 38,458.2 | 2.559 | 10.04 | 38.60 / 45.20 | Admitted | 100.4 | 46.2 | 43.52 / 46.39 | 26.84 / 34.09 |

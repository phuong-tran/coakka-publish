# Node.js and Bun CPU efficiency on Raspberry Pi 5

## Contents

[Node.js](#nodejs) · [Bun](#bun)

Throughput and p99 are from the median requests-per-CPU-second round.

## Node.js

| Fixture | Req/s | Median req/CPU-s | p99 (ms) | Server CPU % | Client CPU % | Server peak RSS (MiB) | Client peak RSS (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 86,432.3 | 44,651.1 | 0.988 | 193.6 | 81.1 | 74.00 | 50.59 | 44.10 |
| Fastify 5.12.4 | 17,036.8 | 17,007.3 | 4.106 | 100.1 | 22.3 | 86.84 | 21.59 | 40.25 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Node.js | 01-node-coakka-1 | 5 | 87,147.6 | 0.976 | 19.40 | 41.35 / 44.10 | Admitted | 194.0 | 81.7 | 74.00 / 74.00 | 45.09 / 50.59 |
| CoAkka Node.js | 02-node-coakka-1 | 5 | 86,495.7 | 0.981 | 19.43 | 42.45 / 44.10 | Admitted | 194.3 | 83.5 | 73.02 / 73.02 | 44.05 / 50.05 |
| CoAkka Node.js | 03-node-coakka-1 | 5 | 85,688.2 | 0.993 | 19.27 | 41.90 / 43.55 | Admitted | 192.7 | 80.3 | 73.48 / 73.48 | 44.59 / 50.09 |
| CoAkka Node.js | 04-node-coakka-1 | 5 | 86,432.3 | 0.988 | 19.36 | 41.90 / 43.55 | Admitted | 193.6 | 81.1 | 72.98 / 72.98 | 44.55 / 50.05 |
| CoAkka Node.js | 05-node-coakka-1 | 5 | 86,321.9 | 0.982 | 19.33 | 42.45 / 43.55 | Admitted | 193.3 | 80.7 | 72.48 / 72.48 | 44.30 / 50.05 |
| Fastify 5.12.4 | 01-node-fastify-1 | 5 | 17,017.3 | 4.169 | 10.01 | 38.05 / 40.25 | Admitted | 100.1 | 21.3 | 85.94 / 85.94 | 18.55 / 21.05 |
| Fastify 5.12.4 | 02-node-fastify-1 | 5 | 17,403.4 | 4.072 | 10.01 | 38.60 / 39.70 | Admitted | 100.1 | 22.3 | 85.72 / 85.72 | 18.55 / 21.55 |
| Fastify 5.12.4 | 03-node-fastify-1 | 5 | 17,036.8 | 4.106 | 10.02 | 37.50 / 40.25 | Admitted | 100.2 | 22.3 | 86.84 / 86.84 | 18.34 / 21.59 |

## Bun

| Fixture | Req/s | Median req/CPU-s | p99 (ms) | Server CPU % | Client CPU % | Server peak RSS (MiB) | Client peak RSS (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 81,482.3 | 43,422.4 | 1.960 | 187.7 | 79.1 | 74.81 | 50.55 | 44.10 |
| Bun.serve() | 44,711.3 | 44,526.9 | 2.315 | 100.4 | 52.6 | 46.95 | 39.05 | 40.80 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Bun | 01-bun-coakka-1 | 5 | 82,365.8 | 1.942 | 18.89 | 41.35 / 44.10 | Admitted | 188.9 | 79.1 | 73.00 / 74.81 | 43.05 / 50.05 |
| CoAkka Bun | 02-bun-coakka-1 | 5 | 79,871.8 | 1.965 | 18.45 | 40.25 / 43.55 | Admitted | 184.5 | 78.1 | 73.03 / 73.03 | 42.55 / 50.05 |
| CoAkka Bun | 03-bun-coakka-1 | 5 | 81,482.3 | 1.960 | 18.77 | 41.90 / 43.55 | Admitted | 187.7 | 79.7 | 72.97 / 72.97 | 42.80 / 50.05 |
| CoAkka Bun | 04-bun-coakka-1 | 5 | 82,546.3 | 1.941 | 18.98 | 41.35 / 43.55 | Admitted | 189.8 | 81.1 | 73.52 / 74.00 | 43.05 / 50.55 |
| CoAkka Bun | 05-bun-coakka-1 | 5 | 78,697.2 | 1.958 | 18.16 | 39.70 / 43.00 | Admitted | 181.6 | 78.1 | 72.92 / 73.41 | 40.34 / 50.09 |
| Bun.serve() | 01-bun-direct-1 | 5 | 44,711.3 | 2.315 | 10.04 | 38.60 / 40.80 | Admitted | 100.4 | 52.6 | 43.89 / 46.53 | 29.30 / 37.55 |
| Bun.serve() | 02-bun-direct-1 | 5 | 47,082.5 | 2.247 | 10.04 | 37.50 / 40.80 | Admitted | 100.4 | 55.0 | 44.22 / 46.22 | 29.80 / 39.05 |
| Bun.serve() | 03-bun-direct-1 | 5 | 38,437.2 | 2.574 | 10.04 | 38.60 / 40.25 | Admitted | 100.4 | 46.4 | 43.74 / 46.95 | 26.55 / 34.05 |

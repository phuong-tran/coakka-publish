# Pi 5 framework comparison for Go, Node.js, Bun and Python

## Contents

[Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python)

Server and client CPU use the same measured window.

## Go

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Go | 92,519.9 | 92,430.2–92,803.6 | 1.212 | 150.1 | 92.6 | 35.66 / 25.61 / 26.14 / 25.53 | 29.55 / 47.05 | 46.30 |
| Chi 5.3.2 | 88,474.1 | 88,461.1–88,719.4 | 2.208 | 195.7 | 96.0 | 5.11 / 11.88 / 12.95 / 11.92 | 29.05 / 45.55 | 47.40 |
| Gin 1.12.0 | 92,350.7 | 92,192.8–92,656.7 | 2.287 | 195.3 | 98.8 | 8.25 / 15.05 / 15.67 / 15.16 | 29.55 / 47.05 | 46.85 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Go | 01-go-coakka-1 | 5 | 92,803.6 | 1.226 | 15.05 | 39.70 / 46.30 | Admitted | 150.5 | 93.1 | 25.61 / 26.11 | 29.55 / 47.05 |
| CoAkka Go | 02-go-coakka-1 | 5 | 92,430.2 | 1.225 | 15.01 | 39.15 / 45.75 | Admitted | 150.1 | 92.6 | 25.64 / 26.14 | 29.55 / 47.05 |
| CoAkka Go | 03-go-coakka-1 | 5 | 92,519.9 | 1.212 | 14.99 | 38.60 / 45.75 | Admitted | 149.8 | 92.3 | 25.55 / 26.02 | 29.55 / 47.05 |
| Chi 5.3.2 | 01-go-chi-1 | 5 | 88,474.1 | 2.208 | 19.60 | 38.60 / 46.30 | Admitted | 196.0 | 96.0 | 11.88 / 12.39 | 28.80 / 45.55 |
| Chi 5.3.2 | 02-go-chi-1 | 5 | 88,461.1 | 2.250 | 19.57 | 38.60 / 47.40 | Admitted | 195.7 | 95.8 | 11.47 / 12.03 | 29.05 / 45.55 |
| Chi 5.3.2 | 03-go-chi-1 | 5 | 88,719.4 | 2.256 | 19.54 | 36.95 / 46.30 | Admitted | 195.4 | 96.3 | 12.04 / 12.95 | 29.05 / 45.55 |
| Gin 1.12.0 | 01-go-gin-1 | 5 | 92,192.8 | 2.324 | 19.52 | 38.05 / 46.85 | Admitted | 195.2 | 98.9 | 14.72 / 15.67 | 29.55 / 47.05 |
| Gin 1.12.0 | 02-go-gin-1 | 5 | 92,656.7 | 2.305 | 19.53 | 39.15 / 46.30 | Admitted | 195.3 | 98.7 | 15.22 / 15.67 | 29.55 / 47.05 |
| Gin 1.12.0 | 03-go-gin-1 | 5 | 92,350.7 | 2.287 | 19.54 | 37.50 / 46.85 | Admitted | 195.4 | 98.8 | 15.05 / 15.55 | 29.30 / 47.05 |

## Node.js

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 85,979.5 | 85,880.4–86,060.0 | 0.994 | 191.5 | 78.8 | 63.05 / 73.05 / 73.48 / 74.98 | 28.30 / 44.55 | 45.75 |
| Express 5.2.1 | 5,245.8 | 5,217.1–5,364.3 | 19.485 | 108.0 | 7.4 | 62.06 / 127.89 / 135.02 / 127.89 | 13.05 / 14.09 | 43.00 |
| Fastify 5.12.4 | 16,563.5 | 16,358.0–16,784.3 | 4.273 | 99.6 | 21.0 | 70.11 / 87.16 / 87.25 / 87.16 | 15.34 / 18.59 | 42.45 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Node.js | 01-node-coakka-1 | 5 | 85,880.4 | 0.981 | 19.08 | 37.50 / 45.75 | Admitted | 190.8 | 78.8 | 73.48 / 73.48 | 28.05 / 44.55 |
| CoAkka Node.js | 02-node-coakka-1 | 5 | 86,060.0 | 0.984 | 19.15 | 36.40 / 45.20 | Admitted | 191.5 | 78.5 | 73.05 / 73.05 | 28.30 / 44.55 |
| CoAkka Node.js | 03-node-coakka-1 | 5 | 85,979.5 | 0.994 | 19.17 | 37.50 / 45.20 | Admitted | 191.7 | 80.9 | 73.05 / 73.05 | 28.30 / 44.55 |
| Express 5.2.1 | 01-node-express-1 | 5 | 5,364.3 | 19.309 | 10.84 | 38.60 / 41.90 | Admitted | 108.3 | 7.5 | 127.89 / 127.89 | 13.05 / 14.05 |
| Express 5.2.1 | 02-node-express-1 | 5 | 5,217.1 | 19.385 | 10.80 | 36.40 / 41.90 | Admitted | 107.8 | 7.4 | 135.02 / 135.02 | 13.09 / 14.09 |
| Express 5.2.1 | 03-node-express-1 | 5 | 5,245.8 | 19.485 | 10.81 | 38.05 / 43.00 | Admitted | 108.0 | 7.4 | 125.55 / 125.55 | 13.05 / 14.05 |
| Fastify 5.12.4 | 01-node-fastify-1 | 5 | 16,563.5 | 4.273 | 9.96 | 38.05 / 42.45 | Admitted | 99.6 | 20.8 | 87.16 / 87.16 | 15.34 / 18.59 |
| Fastify 5.12.4 | 02-node-fastify-1 | 5 | 16,358.0 | 4.254 | 9.96 | 38.60 / 42.45 | Admitted | 99.5 | 21.5 | 87.25 / 87.25 | 15.05 / 18.55 |
| Fastify 5.12.4 | 03-node-fastify-1 | 5 | 16,784.3 | 4.187 | 9.96 | 36.40 / 41.90 | Admitted | 99.6 | 21.0 | 85.86 / 86.36 | 15.59 / 18.59 |

## Bun

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 81,170.1 | 80,724.8–82,327.1 | 1.926 | 188.1 | 79.3 | 52.55 / 72.94 / 74.95 / 59.92 | 27.55 / 43.05 | 45.75 |
| Elysia 1.4.30 | 45,135.9 | 44,814.7–45,311.8 | 2.122 | 100.1 | 54.0 | 43.06 / 57.47 / 58.84 / 49.00 | 20.55 / 29.05 | 43.55 |
| Hono 4.13.7 | 45,131.6 | 40,381.3–45,294.5 | 2.260 | 99.9 | 52.7 | 32.19 / 52.95 / 54.06 / 43.31 | 20.59 / 29.09 | 43.00 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Bun | 01-bun-coakka-1 | 5 | 82,327.1 | 1.757 | 19.02 | 38.05 / 45.20 | Admitted | 190.2 | 79.2 | 74.45 / 74.95 | 28.05 / 43.05 |
| CoAkka Bun | 02-bun-coakka-1 | 5 | 80,724.8 | 1.945 | 18.81 | 38.60 / 45.20 | Admitted | 188.0 | 79.3 | 72.67 / 74.36 | 27.09 / 42.59 |
| CoAkka Bun | 03-bun-coakka-1 | 5 | 81,170.1 | 1.926 | 18.82 | 38.05 / 45.75 | Admitted | 188.1 | 80.7 | 72.94 / 73.94 | 27.55 / 42.55 |
| Elysia 1.4.30 | 01-bun-elysia-1 | 5 | 44,814.7 | 2.125 | 10.01 | 37.50 / 43.55 | Admitted | 100.1 | 54.0 | 57.47 / 57.98 | 20.30 / 29.05 |
| Elysia 1.4.30 | 02-bun-elysia-1 | 5 | 45,311.8 | 2.099 | 10.02 | 37.50 / 42.45 | Admitted | 100.1 | 53.7 | 58.28 / 58.84 | 20.55 / 29.05 |
| Elysia 1.4.30 | 03-bun-elysia-1 | 5 | 45,135.9 | 2.122 | 10.01 | 37.50 / 43.00 | Admitted | 100.0 | 54.6 | 57.34 / 58.14 | 20.80 / 29.05 |
| Hono 4.13.7 | 01-bun-hono-1 | 5 | 45,131.6 | 2.260 | 9.99 | 38.05 / 43.00 | Admitted | 99.9 | 52.7 | 52.95 / 53.72 | 20.59 / 29.09 |
| Hono 4.13.7 | 02-bun-hono-1 | 5 | 45,294.5 | 2.260 | 9.99 | 36.95 / 43.00 | Admitted | 99.9 | 52.8 | 52.61 / 53.11 | 20.59 / 29.09 |
| Hono 4.13.7 | 03-bun-hono-1 | 5 | 40,381.3 | 2.381 | 9.99 | 36.95 / 43.00 | Admitted | 99.8 | 49.3 | 53.33 / 54.06 | 19.59 / 27.59 |

## Python

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Python | 72,880.9 | 72,699.4–72,904.2 | 1.181 | 179.3 | 76.0 | 46.56 / 46.56 / 46.58 / 46.56 | 25.80 / 39.55 | 46.30 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 29,094.5 | 28,787.1–29,303.3 | 4.042 | 198.8 | 29.3 | 126.09 / 127.09 / 127.09 / 127.09 | 17.55 / 23.09 | 46.30 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 48,757.8 | 48,451.4–48,963.0 | 2.269 | 198.9 | 46.8 | 96.98 / 96.98 / 96.98 / 96.98 | 21.30 / 30.55 | 45.75 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Python | 01-python-coakka-1 | 5 | 72,699.4 | 1.184 | 17.93 | 38.05 / 46.30 | Admitted | 179.3 | 75.9 | 46.56 / 46.56 | 25.80 / 39.55 |
| CoAkka Python | 02-python-coakka-1 | 5 | 72,880.9 | 1.181 | 17.88 | 38.60 / 46.30 | Admitted | 178.8 | 76.0 | 46.56 / 46.56 | 25.80 / 39.55 |
| CoAkka Python | 03-python-coakka-1 | 5 | 72,904.2 | 1.190 | 17.95 | 38.60 / 45.75 | Admitted | 179.5 | 76.0 | 46.58 / 46.58 | 26.05 / 39.55 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 01-python-fastapi-1 | 5 | 29,303.3 | 3.787 | 19.89 | 39.15 / 46.30 | Admitted | 198.8 | 29.3 | 127.09 / 127.09 | 17.55 / 23.05 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 02-python-fastapi-1 | 5 | 29,094.5 | 4.042 | 19.89 | 38.60 / 45.20 | Admitted | 198.8 | 29.6 | 127.09 / 127.09 | 17.59 / 23.09 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 03-python-fastapi-1 | 5 | 28,787.1 | 3.962 | 19.89 | 38.60 / 45.20 | Admitted | 198.8 | 29.2 | 127.09 / 127.09 | 17.55 / 23.05 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 01-python-starlette-1 | 5 | 48,451.4 | 2.251 | 19.89 | 38.60 / 45.75 | Admitted | 198.9 | 46.1 | 96.98 / 96.98 | 21.30 / 30.55 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 02-python-starlette-1 | 5 | 48,963.0 | 2.219 | 19.90 | 38.60 / 45.75 | Admitted | 198.9 | 46.8 | 96.95 / 96.95 | 21.30 / 30.55 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 03-python-starlette-1 | 5 | 48,757.8 | 2.269 | 19.87 | 38.60 / 45.75 | Admitted | 198.7 | 46.8 | 96.98 / 96.98 | 21.30 / 30.55 |

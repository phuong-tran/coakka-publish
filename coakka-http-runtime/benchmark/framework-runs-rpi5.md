# Pi 5 framework comparison for Go, Node.js, Bun and Python

## Contents

[Go](#go) · [Node.js](#nodejs) · [Bun](#bun) · [Python](#python)

Server and client CPU use the same measured window.

## Go

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Go | 93,479.8 | 93,394.4–93,811.6 | 1.128 | 147.1 | 93.7 | 35.67 / 25.62 / 26.16 / 26.00 | 29.59 / 47.59 | 42.45 |
| Chi 5.3.2 | 88,976.5 | 88,448.2–89,784.2 | 2.215 | 195.9 | 96.2 | 5.11 / 12.05 / 12.58 / 12.44 | 29.05 / 46.05 | 43.55 |
| Gin 1.12.0 | 91,403.9 | 91,038.2–91,518.1 | 2.336 | 195.0 | 98.3 | 8.25 / 15.20 / 15.83 / 15.16 | 29.30 / 46.59 | 44.10 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Go | 01-go-coakka-1 | 5 | 93,394.4 | 1.061 | 14.59 | 39.15 / 40.80 | Admitted | 145.9 | 93.4 | 25.61 / 26.11 | 29.80 / 47.55 |
| CoAkka Go | 02-go-coakka-1 | 5 | 93,811.6 | 1.068 | 14.71 | 41.35 / 42.45 | Admitted | 147.1 | 94.0 | 25.62 / 26.12 | 29.55 / 47.05 |
| CoAkka Go | 03-go-coakka-1 | 5 | 93,479.8 | 1.128 | 14.71 | 40.80 / 42.45 | Admitted | 147.1 | 93.7 | 26.00 / 26.16 | 29.59 / 47.59 |
| Chi 5.3.2 | 01-go-chi-1 | 5 | 89,784.2 | 2.209 | 19.59 | 40.80 / 41.90 | Admitted | 195.9 | 96.8 | 11.97 / 12.47 | 29.05 / 46.05 |
| Chi 5.3.2 | 02-go-chi-1 | 5 | 88,976.5 | 2.215 | 19.58 | 40.80 / 43.55 | Admitted | 195.7 | 96.2 | 12.05 / 12.55 | 29.05 / 46.05 |
| Chi 5.3.2 | 03-go-chi-1 | 5 | 88,448.2 | 2.240 | 19.60 | 40.25 / 43.00 | Admitted | 196.0 | 95.6 | 12.44 / 12.58 | 28.84 / 45.59 |
| Gin 1.12.0 | 01-go-gin-1 | 5 | 91,403.9 | 2.336 | 19.49 | 40.80 / 42.45 | Admitted | 194.9 | 98.5 | 15.39 / 15.83 | 29.30 / 46.55 |
| Gin 1.12.0 | 02-go-gin-1 | 5 | 91,518.1 | 2.327 | 19.53 | 40.25 / 42.45 | Admitted | 195.3 | 98.3 | 14.62 / 15.09 | 29.34 / 46.59 |
| Gin 1.12.0 | 03-go-gin-1 | 5 | 91,038.2 | 2.347 | 19.51 | 39.70 / 44.10 | Admitted | 195.0 | 97.7 | 15.20 / 15.70 | 29.09 / 46.59 |

## Node.js

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Node.js | 86,322.6 | 86,260.1–86,879.7 | 0.989 | 193.2 | 79.4 | 63.02 / 73.52 / 73.56 / 75.02 | 28.34 / 44.59 | 43.55 |
| Express 5.2.1 | 5,268.3 | 5,168.8–5,294.9 | 19.324 | 107.9 | 7.4 | 61.84 / 130.80 / 132.70 / 130.80 | 13.30 / 14.05 | 40.80 |
| Fastify 5.12.4 | 16,684.2 | 16,676.6–17,248.0 | 4.193 | 99.5 | 21.6 | 69.48 / 87.16 / 87.27 / 87.16 | 15.09 / 18.59 | 40.25 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Node.js | 01-node-coakka-1 | 5 | 86,260.1 | 1.003 | 19.32 | 41.90 / 43.55 | Admitted | 193.2 | 79.4 | 72.52 / 72.52 | 28.30 / 44.55 |
| CoAkka Node.js | 02-node-coakka-1 | 5 | 86,322.6 | 0.989 | 19.35 | 40.25 / 43.00 | Admitted | 193.5 | 81.8 | 73.52 / 73.52 | 28.34 / 44.59 |
| CoAkka Node.js | 03-node-coakka-1 | 5 | 86,879.7 | 0.980 | 19.13 | 40.80 / 43.00 | Admitted | 191.3 | 78.2 | 73.56 / 73.56 | 28.55 / 44.55 |
| Express 5.2.1 | 01-node-express-1 | 5 | 5,294.9 | 19.370 | 10.82 | 38.05 / 40.25 | Admitted | 108.1 | 7.4 | 130.80 / 130.80 | 13.30 / 14.05 |
| Express 5.2.1 | 02-node-express-1 | 5 | 5,268.3 | 19.324 | 10.80 | 36.95 / 39.15 | Admitted | 107.9 | 7.5 | 132.70 / 132.70 | 13.30 / 14.05 |
| Express 5.2.1 | 03-node-express-1 | 5 | 5,168.8 | 19.690 | 10.80 | 38.05 / 40.25 | Admitted | 107.9 | 7.3 | 128.92 / 128.92 | 13.05 / 14.05 |
| Fastify 5.12.4 | 01-node-fastify-1 | 5 | 16,684.2 | 4.193 | 9.97 | 38.60 / 39.70 | Admitted | 99.6 | 21.8 | 84.97 / 84.97 | 15.09 / 18.59 |
| Fastify 5.12.4 | 02-node-fastify-1 | 5 | 16,676.6 | 4.223 | 9.96 | 36.95 / 39.70 | Admitted | 99.5 | 21.0 | 87.27 / 87.27 | 15.05 / 18.55 |
| Fastify 5.12.4 | 03-node-fastify-1 | 5 | 17,248.0 | 4.089 | 9.96 | 38.05 / 40.25 | Admitted | 99.5 | 21.6 | 87.16 / 87.16 | 15.34 / 18.59 |

## Bun

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Bun | 81,703.2 | 80,458.2–83,247.0 | 1.941 | 186.7 | 79.6 | 52.53 / 73.00 / 75.20 / 65.52 | 27.55 / 43.59 | 44.10 |
| Elysia 1.4.30 | 45,568.2 | 45,408.3–46,607.7 | 2.137 | 100.1 | 54.4 | 43.67 / 57.94 / 59.03 / 50.34 | 20.80 / 29.55 | 40.25 |
| Hono 4.13.7 | 39,229.8 | 37,154.4–45,676.2 | 2.442 | 99.8 | 48.5 | 32.69 / 52.92 / 54.42 / 43.62 | 19.30 / 29.55 | 39.70 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Bun | 01-bun-coakka-1 | 5 | 80,508.8 | 1.779 | 18.95 | 42.45 / 44.10 | Admitted | 189.5 | 77.8 | 73.00 / 74.00 | 27.30 / 42.55 |
| CoAkka Bun | 02-bun-coakka-1 | 5 | 81,955.0 | 1.948 | 18.64 | 41.90 / 43.55 | Admitted | 186.4 | 81.2 | 72.06 / 72.56 | 27.55 / 43.05 |
| CoAkka Bun | 03-bun-coakka-1 | 5 | 81,703.2 | 1.941 | 18.67 | 41.90 / 43.55 | Admitted | 186.7 | 78.4 | 72.48 / 72.98 | 27.80 / 43.05 |
| CoAkka Bun | 04-bun-coakka-1 | 5 | 83,247.0 | 1.929 | 18.88 | 41.90 / 44.10 | Admitted | 188.8 | 82.5 | 74.95 / 75.20 | 27.84 / 43.59 |
| CoAkka Bun | 05-bun-coakka-1 | 5 | 80,458.2 | 1.923 | 18.61 | 40.80 / 43.55 | Admitted | 186.0 | 79.6 | 74.35 / 74.86 | 27.05 / 42.55 |
| Elysia 1.4.30 | 01-bun-elysia-1 | 5 | 45,408.3 | 2.129 | 10.01 | 38.05 / 39.70 | Admitted | 100.1 | 54.1 | 57.92 / 58.42 | 20.84 / 29.09 |
| Elysia 1.4.30 | 02-bun-elysia-1 | 5 | 46,607.7 | 2.090 | 10.02 | 38.60 / 40.25 | Admitted | 100.1 | 55.4 | 58.44 / 59.03 | 20.80 / 29.55 |
| Elysia 1.4.30 | 03-bun-elysia-1 | 5 | 45,568.2 | 2.137 | 10.01 | 39.15 / 40.25 | Admitted | 100.1 | 54.4 | 57.94 / 58.94 | 20.30 / 29.55 |
| Hono 4.13.7 | 01-bun-hono-1 | 5 | 37,154.4 | 2.531 | 9.98 | 36.95 / 39.70 | Admitted | 99.7 | 46.2 | 53.11 / 54.42 | 19.09 / 26.09 |
| Hono 4.13.7 | 02-bun-hono-1 | 5 | 45,676.2 | 2.237 | 9.99 | 38.60 / 39.70 | Admitted | 99.8 | 53.4 | 52.92 / 54.19 | 20.80 / 29.55 |
| Hono 4.13.7 | 03-bun-hono-1 | 5 | 39,229.8 | 2.442 | 9.98 | 38.60 / 39.70 | Admitted | 99.8 | 48.5 | 52.34 / 53.64 | 19.30 / 27.05 |

## Python

| Fixture | Median req/s | Req/s range | p99 (ms) | Server CPU % | Client CPU % | Server RSS idle / steady / peak / recovered (MiB) | Client RSS steady / peak (MiB) | Peak °C / status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoAkka Python | 71,771.1 | 70,910.6–72,615.4 | 1.218 | 179.5 | 76.3 | 50.42 / 50.42 / 50.42 / 50.42 | 25.80 / 39.55 | 44.10 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 28,769.3 | 28,673.8–28,875.8 | 4.104 | 198.7 | 28.9 | 127.28 / 128.28 / 128.30 / 128.28 | 17.55 / 23.09 | 41.90 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 48,471.4 | 48,348.8–49,114.7 | 2.263 | 198.7 | 46.7 | 97.58 / 98.11 / 98.11 / 98.11 | 21.30 / 30.59 | 42.45 |

### Individual runs

| Fixture | Attempt | Warm-up (s) | Req/s | p99 (ms) | Server CPU (s) | Start / peak °C | Status | Server CPU % | Client CPU % | Server RSS steady / peak (MiB) | Client RSS steady / peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| CoAkka Python | 01-python-coakka-1 | 5 | 72,615.4 | 1.183 | 18.00 | 41.90 / 44.10 | Admitted | 180.0 | 77.0 | 50.42 / 50.42 | 25.80 / 39.55 |
| CoAkka Python | 02-python-coakka-1 | 5 | 72,077.7 | 1.237 | 17.92 | 41.35 / 44.10 | Admitted | 179.2 | 76.6 | 50.42 / 50.42 | 25.80 / 39.05 |
| CoAkka Python | 03-python-coakka-1 | 5 | 71,771.1 | 1.218 | 18.06 | 40.80 / 44.10 | Admitted | 180.6 | 76.3 | 50.42 / 50.42 | 25.80 / 39.05 |
| CoAkka Python | 04-python-coakka-1 | 5 | 71,542.2 | 1.232 | 17.95 | 41.90 / 43.55 | Admitted | 179.5 | 75.4 | 50.42 / 50.42 | 25.55 / 39.05 |
| CoAkka Python | 05-python-coakka-1 | 5 | 70,910.6 | 1.229 | 17.90 | 41.35 / 43.55 | Admitted | 179.0 | 75.2 | 50.42 / 50.42 | 25.34 / 38.59 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 01-python-fastapi-1 | 5 | 28,673.8 | 3.968 | 19.88 | 40.25 / 41.90 | Admitted | 198.7 | 29.4 | 128.27 / 128.27 | 17.30 / 23.05 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 02-python-fastapi-1 | 5 | 28,769.3 | 4.104 | 19.88 | 38.60 / 41.90 | Admitted | 198.7 | 28.9 | 128.28 / 128.28 | 17.55 / 23.05 |
| FastAPI 0.141.1 + Uvicorn 0.52.4 | 03-python-fastapi-1 | 5 | 28,875.8 | 4.041 | 19.88 | 40.80 / 41.90 | Admitted | 198.8 | 28.9 | 128.30 / 128.30 | 17.59 / 23.09 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 01-python-starlette-1 | 5 | 48,471.4 | 2.263 | 19.87 | 39.15 / 42.45 | Admitted | 198.6 | 46.7 | 98.11 / 98.11 | 21.30 / 30.55 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 02-python-starlette-1 | 5 | 48,348.8 | 2.225 | 19.88 | 40.80 / 42.45 | Admitted | 198.7 | 46.1 | 98.11 / 98.11 | 21.30 / 30.05 |
| Starlette 1.6.0 + Uvicorn 0.52.4 | 03-python-starlette-1 | 5 | 49,114.7 | 2.235 | 19.87 | 39.15 / 42.45 | Admitted | 198.7 | 47.5 | 98.09 / 98.09 | 21.34 / 30.59 |

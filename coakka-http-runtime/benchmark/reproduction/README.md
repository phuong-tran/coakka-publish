# Replay the CoAkka HTTP Runtime 2.3.1 benchmark on Raspberry Pi 5

[Published results](../README.md) · [Measurement protocol](../benchmark-rpi5.md)

The C and C++ fixed-response servers build against the public Core 2.3.0 SDK.
The application reads events and answers `GET /fixed` with HTTP 200 and a
32-byte body. C and C++ use the same response and terminal event loop,
compiled as distinct executables.

## Read the fixture

1. [The application loop](fixed.c), also compiled by [the C++ entry](fixed.cpp),
   receives a request event and borrows its exchange handle while the event
   lease is held. It submits a fixed response and releases the lease.
2. Runtime owns the send and exchange lifecycle. The fixture counts terminal
   events and drains any already published when the service stops. If the
   time-limited client closes first, the fixture records the stale exchange
   without retrying it.
3. [The runner](run.py) starts each service, checks the mapped release files
   and launches the HTTP/1.1 generator. The successful HTTP response log
   supplies request counts and latency. CPU, RSS and temperature come from
   the runner's samples and are reported separately for each attempt.

## Build and run the native fixtures

Use a physical Pi 5 on Raspberry Pi OS or Debian 13 arm64. Install a
C11/C++20 compiler, CMake, Python 3.11 or later, `curl`, `ip`, `nft`,
`unshare`, `vcgencmd` and `h2load` 1.64.0. This replay was checked with
the Debian arm64 package `nghttp2-client` version `1.64.0-1.1+deb13u1`.
Its `/usr/bin/h2load` has SHA-256
`5090ade148c09fd5b692cefabbfb1b6e219066c5e14b190205ab15f22c507720`.
The runner checks the generator identity before starting. The benchmark
account needs administrator-authorized noninteractive sudo for the
namespace setup, inspection and CPU governor control.

Get just the fixture files from the public repository.

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/phuong-tran/coakka-publish.git
cd coakka-publish
git sparse-checkout set coakka-http-runtime/benchmark/reproduction
cd coakka-http-runtime/benchmark/reproduction
```

Verify the source and run both native receivers.

```sh
sha256sum --check source.sha256
bash prepare.sh
bash run-isolated.sh --check --out "$PWD/native-smoke"
bash run-isolated.sh --out "$PWD/native-results"
python3 -B summarize.py native-results
```

`prepare.sh` downloads the published Linux arm64 SDK, checks the archive
SHA-256, installs it beside the fixtures and builds both hosts in release
mode. Pass a local archive path to use the verified SDK offline.

The runner uses a loopback-only network namespace on the Pi. The two
service CPUs are 0–1 and the two generator CPUs are 2–3. The driver uses
64 persistent HTTP/1.1 connections with one request in flight per
connection. Native release confirmation uses a separate five-second
warm-up client and a ten-second measurement. Each attempt records loaded
images, status and request accounting, latency, CPU, RSS and thermal
admission. Keep the machine idle and the fan at state 4. Runs reaching
49.60°C or the generator admission limit are excluded.

Read `host.json` for the campaign configuration and each `receipt.json`
for the corresponding attempt. Use the summary for three-round medians.
It marks unavailable rows as incomplete and checks the isolated namespace,
thermal evidence, generator headroom and loaded identities before reducing
any timed cohort.

## Build and run the included connector services

The included Go, Node.js, Bun, Python and JVM services use released
connectors at 2.3.1. Preparation fetches the versioned packages and
checks [the input digests](inputs.sha256). Install Go 1.26.3, Node.js
22, Bun 1.4.2, CPython 3.13 with `venv`, JDK 21 and `unzip`.
Give the preparation script the paths to the toolchain that it should
use. Start with the verified native SDK in `sdk` from the previous section.

```sh
BENCHMARK_GO="$(command -v go)" \
BENCHMARK_NODE="$(command -v node)" \
BENCHMARK_BUN="$(command -v bun)" \
BENCHMARK_PYTHON="$(command -v python3.13)" \
BENCHMARK_JAVA="$(command -v java)" \
  bash prepare-release-hosts.sh
bash run-isolated.sh --supplemental-lanes release-hosts/lanes.json \
  --lane go-coakka --lane node-coakka --lane bun-coakka \
  --lane python-coakka --lane kotlin-coakka --check --out "$PWD/connectors-smoke"
bash run-isolated.sh --supplemental-lanes release-hosts/lanes.json \
  --lane go-coakka --lane node-coakka --lane bun-coakka \
  --lane python-coakka --lane kotlin-coakka --out "$PWD/connectors-results"
```

The JVM service uses its recorded 30-second warm-up. For the dedicated
JVM warm-up check, use `--same-connections --rounds 1 --warmup-seconds 40`
and select only `kotlin-coakka`. Keep that check separate from the
three-run median.

## Scope of this source bundle

This bundle covers the native C/C++ and the included connector paths.
The published C#, Swift and framework comparison results have separate
fixture and dependency staging. See the [original evidence and individual
runs](../evidence-rpi5.md) for those measurements and their profiles.
New replays record their own fixture and loaded package identities.

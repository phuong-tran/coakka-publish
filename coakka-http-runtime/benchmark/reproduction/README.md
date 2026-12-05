# Replay the CoAkka HTTP Runtime 2.3.1 benchmark on Raspberry Pi 5

[Published results](../README.md) · [Measurement protocol](../benchmark-rpi5.md) · [First-time Pi guide](../../../docs/pi5-benchmark-quickstart.md)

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
python3 -B summarize.py --lane native-c --lane native-cpp --complete native-results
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
admission. Keep the machine idle and the fan at state 4. The temperature
before measurement must be below 50°C. A sample above 50°C within the
request-log measurement window or at the immediate post-run reading
excludes the turn. Exactly 50°C is admitted at either of those points.
The receipt records warm-up, measured peak and post-run temperatures
separately. The generator admission limit also applies.

Read `host.json` for the campaign configuration and each `receipt.json`
for the corresponding attempt. Use the summary for three-round medians.
Use `--lane` once per fixture to report a selected group. With `--complete`,
the command returns a failure if a selected fixture lacks three admitted
rounds. The reducer checks the isolated namespace,
thermal evidence, generator headroom and loaded identities before reducing
any timed cohort.

## Run Python by itself

From the checkout root, enter `coakka-http-runtime/benchmark/reproduction`.
Check the source manifest and run `bash prepare.sh` once. This installs the
verified public SDK and builds the native fixtures. If you already prepared
the native fixtures in that directory, use the existing build and start at
`prepare-release-hosts.sh`.

On Debian 13, install Python 3.13 and `python3.13-venv`. The Python-only
preparation downloads the pinned ARM64 wheel from PyPI, verifies its SHA-256
and installs it into a local virtual environment in `python-release-host`.

```sh
sha256sum --strict --check source.sha256
bash prepare.sh
BENCHMARK_PYTHON="$(command -v python3.13)" bash prepare-release-hosts.sh --python-only
bash run-isolated.sh --supplemental-lanes python-release-host/lanes.json \
  --lane python-coakka --check --out "$PWD/python-smoke"
bash run-isolated.sh --supplemental-lanes python-release-host/lanes.json \
  --lane python-coakka --same-connections --out "$PWD/python-results"
python3 -B summarize.py --lane python-coakka --complete python-results \
  > python-results/summary.json
cat python-results/summary.json
```

The Python service uses the same `GET /fixed` request, 32-byte response and
64 persistent HTTP/1.1 connections as the native fixture. The overview's
Python row uses the framework profile above. For the separate
release-confirmation campaign, omit `--same-connections` and choose fresh
output directories. Both profiles require three admitted runs for a median.

## Build and run the included connector services

The included Go, Node.js, Bun, Python and JVM services use released
connectors at 2.3.1. Preparation fetches the versioned packages and
checks [the input digests](inputs.sha256). Install Go 1.26.3, Node.js
22, Bun 1.4.2, CPython 3.13 with `venv`, JDK 21 and `unzip`.
Give the preparation script the paths to the toolchain that it should
use. Replace a `command -v` substitution with the tool's absolute path
if it is installed outside `PATH`. Start with the verified native SDK in
`sdk` from the previous section.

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
python3 -B summarize.py --lane go-coakka --lane node-coakka --lane bun-coakka \
  --lane python-coakka --lane kotlin-coakka --complete connectors-results \
  > connectors-results/summary.json
```

The JVM service uses its recorded 30-second warm-up. For the dedicated
JVM warm-up check, use `--same-connections --rounds 1 --warmup-seconds 40`
and select only `kotlin-coakka`. Keep that check separate from the
three-run median.

To confirm the C# or Swift release independently, prepare its comparison
group below and run the connector alone with a separate warm-up.

```sh
group=csharp  # or swift
bash prepare-comparisons.sh "$group"
bash run-isolated.sh --supplemental-lanes "comparison-hosts/$group/lanes.json" \
  --lane "$group-coakka" --check --out "$PWD/$group-release-smoke"
bash run-isolated.sh --supplemental-lanes "comparison-hosts/$group/lanes.json" \
  --lane "$group-coakka" --out "$PWD/$group-release-results"
python3 -B summarize.py --lane "$group-coakka" --complete "$group-release-results" \
  > "$group-release-results/summary.json"
```

## Run a framework comparison

Keep the same 64 connections for the warm-up and the measurement. The
comparison script selects this profile and the recorded warm-up for
each service. Start with the native SDK prepared above. Prepare the
release connectors first for Go, JavaScript, Python and JVM comparisons.

| Compare | Prepare with | Fixture toolchain |
| --- | --- | --- |
| CoAkka Go, Chi and Gin | `bash prepare-comparisons.sh go` | Go 1.26.3 |
| CoAkka Node.js, Express and Fastify | `bash prepare-comparisons.sh js` | Node.js 22.23.3, npm and Bun 1.4.2 |
| CoAkka Bun, Elysia, Hono and Bun.serve | `bash prepare-comparisons.sh js` | Same JavaScript dependency lock |
| CoAkka Python, FastAPI and Starlette | `bash prepare-comparisons.sh python` | CPython 3.13 arm64 with `venv` |
| CoAkka JVM, direct Tomcat, Spring MVC, Jetty, Undertow, Vert.x and WebFlux | `bash prepare-comparisons.sh jvm` | JDK 21 and Gradle 9.2.1 |
| CoAkka C# and Kestrel | `bash prepare-comparisons.sh csharp` | .NET SDK 10.0.300 and ASP.NET Core Runtime 10.0.15 |
| CoAkka Swift, Vapor and Hummingbird | `bash prepare-comparisons.sh swift` | Swift 6.4.3 and LLD on Debian 13 arm64 |

Preparation fetches public dependencies and checks Go and npm lockfiles,
Python wheel hashes, JVM JAR hashes, NuGet package identity and SwiftPM
release pins. Select a tool with `BENCHMARK_GO`, `BENCHMARK_NODE`,
`BENCHMARK_BUN`, `BENCHMARK_PYTHON`, `BENCHMARK_JAVA`,
`BENCHMARK_GRADLE`, `BENCHMARK_DOTNET` or `BENCHMARK_SWIFT`.
For C#, `BENCHMARK_DOTNET_RUN` selects the executable from the installed
ASP.NET Core Runtime 10.0.15. For Swift, dependency compilation can take
several minutes on the first build. [Swift installation](https://www.swift.org/install/linux/tarball/)

For example, after preparing the Go comparison:

```sh
bash run-comparison.sh go "$PWD/go-smoke" --check
bash run-comparison.sh go "$PWD/go-results"
python3 -B summarize.py --lane go-coakka --lane go-chi --lane go-gin go-results \
  > go-results/summary.json
```

Select the fixtures you actually ran. Add `--complete` to require three
admitted runs per selected fixture. A fixture with fewer than three
admitted runs has no three-turn median. Read its attempt receipts to
recover the reason for any rejected runs. Keep the one-round warm-up
diagnostic with its individual receipts.

The other profile names are `node`, `bun`, `python`, `jvm`, `csharp`
and `swift`. Use `bun-pair` for the CoAkka Bun and Bun.serve pair.
Use `js-cpu` for the Node.js and Bun CPU-efficiency profile. It uses
the middle ten seconds of a continuous 17-second load, as in the
published measurement. Use `jvm-warmup` for the separate 40-second check.
Keep its output separate from the 30-second JVM measurements.

Jetty, Undertow, Vert.x and WebFlux are here so their startup and
measurement attempts can be replayed. The published report records
which of their runs were excluded and why. A successful smoke checks
API and workload compatibility. The thermal rules still apply during
every measured run. [Evidence and exclusions](../evidence-rpi5.md)

### How the fixtures relate to the published numbers

| Published table | Runner profile |
| --- | --- |
| Native C and C++ rows in the overview | `run-isolated.sh` with its default separate warm-up client |
| Go, Node.js, Bun, Python, C# and Swift sections in the overview | `run-comparison.sh` with the corresponding receiver group, or the same-connection Python-only command above |
| JVM section in the overview | `run-comparison.sh jvm`, using the recorded 30-second warm-up |
| Bun.serve() paired comparison | `run-comparison.sh bun-pair` |
| Node.js and Bun CPU-efficiency results | `run-comparison.sh js-cpu` |

Use the [evidence index](../evidence-rpi5.md) to identify the campaign before
comparing medians. The 40-second JVM check is a separate diagnostic.

All hosts serve the same bytes at the same loopback route. Each framework
keeps its own routing, connection and response behavior. Read the short
server files under `fixtures/legacy` for that request path. The runner
does the hash checks and records the loaded code before sending load.
Recompilation creates new executable identities. Keep those receipts
with each new campaign and keep the original release numbers attached
to their published evidence.

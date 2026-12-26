# Replay the CoAkka HTTP Runtime 2.5.1 benchmark on Raspberry Pi 5

[Benchmark results](../README.md) · [Measurement protocol](../benchmark-rpi5.md) · [First-time Pi guide](https://github.com/phuong-tran/coakka-publish/blob/main/docs/pi5-benchmark-quickstart.md)

The C and C++ fixed-response servers build against the public Core 2.5.0 SDK.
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

Verify the source and run five rounds per native receiver. The runner
alternates the order within each batch. Starting the second batch with
C++ continues that alternation across all five rounds. Use fresh output
directories for both batches.

```sh
sha256sum --check source.sha256
bash prepare.sh
bash run-isolated.sh --start-at-most-millicelsius 40000 --check --out "$PWD/native-smoke"
bash run-isolated.sh --start-at-most-millicelsius 40000 --rounds 3 \
  --lane native-c --lane native-cpp --out "$PWD/native-first"
bash run-isolated.sh --start-at-most-millicelsius 40000 --rounds 2 \
  --lane native-cpp --lane native-c --out "$PWD/native-last"
python3 -B summarize.py --profile native --lane native-c --lane native-cpp \
  --complete native-first --additional native-last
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
Each generator core must stay below 90% busy in every sampled interval.
The initial cooldown ceiling is 40°C. The original Go comparison used
a protective 49.60°C stop. The replay uses the 50°C rule for all groups.

Read `host.json` for the campaign configuration and each `receipt.json`
for its attempt. The summary reports the following values.

- `requests_per_second` and `p99_ms` come from the median-throughput
  round. In the CPU-efficiency profile both come from the round with
  median requests per server CPU-second. The summary also gives the full
  throughput range and the medians of throughput and CPU efficiency.
- Client and server CPU and steady RSS are medians of their own observations.
  The same applies to idle and recovered server RSS. Each side's peak RSS
  is the highest timed sample across the admitted rounds.
- `peak_temperature_c` is the highest observed temperature, including
  warm-up. The `thermal_windows` list preserves the start, measured peak
  and immediate post-run readings in millidegrees Celsius for each round.
- The [averages](../evidence-rpi5.md#averages) use `mean_requests_per_second`,
  `mean_requests_per_server_cpu_second` and `pooled_p99_ms`. The first two
  average the per-round rates over equal ten-second windows. The last uses
  the combined latency frequencies of all responses in those windows.

Use `--lane` once per fixture. The reducer checks network isolation, the
temperature readings, generator headroom and loaded identities. With
`--complete`, it exits unsuccessfully if any selected fixture lacks its
scheduled rounds or fails a required check.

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
run_coakka_python_fixture() {
  bash run-isolated.sh --start-at-most-millicelsius 40000 \
    --supplemental-lanes python-release-host/lanes.json --lane python-coakka "$@"
}
run_coakka_python_fixture --check --out "$PWD/python-smoke"
run_coakka_python_fixture --same-connections --out "$PWD/python-results"
run_coakka_python_fixture --same-connections --rounds 2 --out "$PWD/python-additional"
python3 -B summarize.py --profile python --lane python-coakka --complete \
  python-results --additional python-additional > python-results/summary.json
cat python-results/summary.json
```

The Python service uses the same `GET /fixed` request, 32-byte response and
64 persistent HTTP/1.1 connections as the native fixture. The overview's
Python row uses the framework profile above. To reproduce the separate
release confirmation, omit `--same-connections` in both batches, choose
fresh output directories and select `--profile release` when summarizing.

## Build and run the included connector services

The included Go, Node.js, Bun, Python and JVM services use released
connectors at 2.5.1. Preparation fetches the versioned packages and
checks [the input digests](inputs.sha256). Install Go 1.26.3, Node.js
22.23.3, Bun 1.4.2, CPython 3.13 with `venv`, JDK 21 and `unzip`.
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
bash run-isolated.sh --start-at-most-millicelsius 40000 --supplemental-lanes release-hosts/lanes.json \
  --lane go-coakka --lane node-coakka --lane bun-coakka \
  --lane python-coakka --lane kotlin-coakka --check --out "$PWD/connectors-smoke"
bash run-isolated.sh --start-at-most-millicelsius 40000 --supplemental-lanes release-hosts/lanes.json \
  --lane go-coakka --lane node-coakka --lane bun-coakka \
  --lane python-coakka --lane kotlin-coakka --out "$PWD/connectors-results"
```

Go has three release measurements. Node.js, Bun, Python and the JVM each
need two more rounds. Keep these results for the [additional measurements](#replay-the-additional-coakka-measurements)
below. The separate JVM framework check uses the same connections for
warm-up and measurement. It only applies to the framework comparison.

To confirm the C# or Swift release independently, prepare its comparison
group below and run the connector alone with a separate warm-up.

```sh
group=csharp  # or swift
bash prepare-comparisons.sh "$group"
bash run-isolated.sh --start-at-most-millicelsius 40000 --supplemental-lanes "comparison-hosts/$group/lanes.json" \
  --lane "$group-coakka" --check --out "$PWD/$group-release-smoke"
bash run-isolated.sh --start-at-most-millicelsius 40000 --supplemental-lanes "comparison-hosts/$group/lanes.json" \
  --lane "$group-coakka" --out "$PWD/$group-release-results"
python3 -B summarize.py --profile release --lane "$group-coakka" --complete "$group-release-results" \
  > "$group-release-results/summary.json"
```

## Run a framework comparison

Keep the same 64 connections for the warm-up and the measurement. The
comparison script selects this profile and the recorded warm-up for
each service. Start with the native SDK prepared above. Prepare the
release connectors first for Go, JavaScript, Python and JVM comparisons.
Prepare each group once. Node.js and Bun share the same JavaScript group.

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

After preparing the Go comparison, run the following commands.

```sh
bash run-comparison.sh go "$PWD/go-smoke" --check
bash run-comparison.sh go "$PWD/go-results"
python3 -B summarize.py --profile go --complete --lane go-coakka --lane go-chi --lane go-gin go-results \
  > go-results/summary.json
```

Read each attempt receipt to see the reason for any rejection. The other
profile names are `node`, `bun`, `python`, `jvm`, `csharp` and `swift`. The
Bun.serve() pair uses `bun-pair`. The CPU-efficiency profile, `js-cpu`, uses
the middle ten seconds of a continuous 17-second load.

The JVM framework comparison uses three 30-second warm-ups and a separate
40-second check per receiver. Run both profiles in separate directories.
Pass both directories to the reducer as positional arguments. For example,
to check the CoAkka JVM result after preparing the JVM group, run these
commands.

```sh
bash run-comparison.sh jvm "$PWD/jvm-results"
bash run-comparison.sh jvm-warmup "$PWD/jvm-check"
python3 -B summarize.py --profile jvm --lane kotlin-coakka --complete \
  jvm-results jvm-check
```

The 40-second check must use the same artifacts and fall within 5% of the
three-run throughput median. Any thermal rejection in either directory
excludes that receiver, including after a successful retry. The check is
reported separately and stays outside the three measurements. See the
[JVM results and exclusions](../jvm-full-runs-rpi5.md).

## Replay the additional CoAkka measurements

The [repeat schedule](repeats.json) lists the receivers with two more
rounds after the initial three. Entries starting with `recheck-` apply
to the separate series below. See [metrics and accounting](../benchmark-rpi5.md#metrics-and-accounting)
for the selection rule. Framework controls keep their three rounds. C and
C++ use the five rounds described above.

For the `python`, `bun-pair` and `js-cpu` comparisons, run the corresponding
profile again with `--additional`. Keep the original build and the same
warm-up mode. This second batch selects only the receivers with five
recorded rounds. For example, after preparing the JavaScript group, run
the CPU comparison with the following commands.

```sh
bash run-comparison.sh js-cpu "$PWD/cpu-results"
bash run-comparison.sh js-cpu "$PWD/cpu-additional" --additional
python3 -B summarize.py --complete --profile js-cpu \
  --lane node-coakka --lane node-fastify --lane bun-coakka --lane bun-direct \
  cpu-results --additional cpu-additional
```

The release confirmation uses a separate client for warm-up. After
running the first connector group above, run the selected receivers
in the following order.

```sh
bash run-isolated.sh --supplemental-lanes release-hosts/lanes.json \
  --start-at-most-millicelsius 40000 --rounds 2 \
  --lane kotlin-coakka --lane python-coakka --lane bun-coakka --lane node-coakka \
  --out "$PWD/connectors-additional"
python3 -B summarize.py --profile release --complete --lane go-coakka \
  --lane node-coakka --lane bun-coakka --lane python-coakka --lane kotlin-coakka \
  connectors-results --additional connectors-additional
```

The reducer treats rounds one and two from the second batch as rounds
four and five. Include the campaign's `--profile` when checking the full
schedule. Omitting it checks only three rounds per application. A complete
selection prints `"complete": true` and exits with status 0. An incomplete
series has no result in the final table.

### Replay the separate five-round rechecks

The [rechecks](../evidence-rpi5.md#rechecks) use fresh output directories
and the same 2.5.0 SDK. Keep the first series intact. Each profile below
runs three rounds followed by two in reverse starting order. The Bun.serve()
comparison rechecks only CoAkka Bun. The C++ recheck runs alone.

Run this example from the reproduction directory after preparing the
native fixtures, release connectors and both the C# and Swift groups.
It uses the same `run-isolated.sh` and `run.py` as the first series.
The release and C++ profiles use the default separate warm-up client.

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
import subprocess

output = Path("rechecks")
output.mkdir()
schedule = json.loads(Path("repeats.json").read_text())
lanes = {}
for directory in ("release-hosts", "comparison-hosts/csharp", "comparison-hosts/swift"):
    group = json.loads((Path(directory) / "lanes.json").read_text())
    if lanes.keys() & group.keys():
        raise ValueError("duplicate receiver in the prepared groups")
    lanes.update(group)
manifest = output / "lanes.json"
manifest.write_text(json.dumps(lanes, indent=2))

modes = {
    "recheck-release-confirmation": [],
    "recheck-framework": ["--same-connections"],
    "recheck-bun-serve": ["--same-connections"],
    "recheck-node-bun-cpu": ["--middle-10-seconds"],
    "recheck-native-cpp": [],
}
for profile, flags in modes.items():
    names = schedule[profile]
    command = ["bash", "run-isolated.sh", "--start-at-most-millicelsius", "40000", *flags]
    if profile != "recheck-native-cpp":
        command.extend(["--supplemental-lanes", manifest])
    first = output / f"{profile}-first"
    last = output / f"{profile}-last"
    batches = (
        (1, names, output / f"{profile}-smoke"),
        (3, names, first),
        (2, reversed(names), last),
    )
    for rounds, order, target in batches:
        args = [*command, "--rounds", str(rounds), "--out", target]
        if rounds == 1:
            args.append("--check")
        for name in order:
            args.extend(["--lane", name])
        subprocess.run(args, check=True)
    with (output / f"{profile}.json").open("x") as summary:
        subprocess.run(
            [
                "python3",
                "-B",
                "summarize.py",
                "--profile",
                profile,
                "--complete",
                first,
                "--additional",
                last,
            ],
            check=True,
            stdout=summary,
        )
PY
```

The recheck summary's `selection_metric` names the field to compare.
For each receiver and profile, compare that field's unrounded value
in the complete first series with its value in the complete recheck.
Use mean requests per server CPU-second for `recheck-node-bun-cpu` and
mean requests per second for every other profile. Select the entire
recheck only if its mean is higher. Keep the first series on a tie.
Use all rounds in the selected series for every metric. Never combine
the series or select individual runs. Keep both sets of receipts.
The Swift recheck used a separately pinned executable with the same
SDK and loaded Core image.

## Replay one C++ run

To reproduce the [latest C++ measurement](../evidence-rpi5.md#latest-c-measurement),
prepare the native fixtures as above. Use a fresh output directory for the
single run and keep it separate from both five-run series.

```sh
bash run-isolated.sh --start-at-most-millicelsius 40000 --lane native-cpp --rounds 1 --out "$PWD/cpp-single"
```

Read the admitted `receipt.json` under `cpp-single/`. Compare `metrics.req_s`
and `metrics.p99_ms` with the first C++ row. Use the five-run median row
when comparing a full series.

## How the fixtures relate to the numbers

| Published table | Runner profile |
| --- | --- |
| Native C and C++ rows in the overview | `run-isolated.sh` with its default separate warm-up client |
| Go, Node.js, Bun, Python, C# and Swift sections in the overview | `run-comparison.sh` with the corresponding receiver group, or the same-connection Python-only command above |
| JVM section in the overview | `run-comparison.sh jvm`, with the separate `jvm-warmup` check |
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

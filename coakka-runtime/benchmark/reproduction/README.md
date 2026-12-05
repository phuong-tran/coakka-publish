# Replay the CoAkka Runtime 3.3 benchmark on Raspberry Pi 5

[Published results](../README.md) · [Measurement protocol](../benchmark-rpi5.md) · [First-time Pi guide](../../../docs/pi5-benchmark-quickstart.md)

The C11 generator and native C and C++ receivers build against the installed
public SDK. Each request and reply carries a 32-byte payload inside a Runtime
envelope. The payload bytes are part of the measured workload.

The published C source and load source retain the measured workload. The
C++ replay contains the measured receiver loop and a public POSIX setup
and control path. Builds report their own executable identities. Compare
new observations with the published table while retaining their own receipts.

The Go and Swift fixtures pin 3.3.1 to reproduce the versions used in the
published Pi 5 measurement. For a first run with the current packages, use the
[Go 3.3.2](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/go/registry-basic)
or [Swift 3.3.2](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/swift/registry-basic)
quickstart.

## Read the fixture

1. [The C generator](native_client.c) creates one outstanding ask per load
   lane. Runtime correlates each reply with its ticket. The fixture checks the
   result kind, payload length and bytes before recording its latency, then
   releases the returned bytes and ticket.
2. [The C receiver](native_server.c) and [the C++ receiver](native_cpp_server.cpp)
   take ownership of each delivered frame through the public request reader.
   They build an independently owned reply, release the request frame, submit
   the reply and release the application-owned reply bytes.
3. [The controller](run.py) admits the mapped SDK, starts the load only after
   the receiver is ready, collects operating-system counters and checks delivery
   totals. It stops the children and restores the CPU governor at the end.

## Build and run C and C++

Use a physical Pi 5 with Raspberry Pi OS or Debian 13 arm64, Python 3.11 or
later, clang 19, OpenSSL development headers, `curl`, Linux `ip`, `nft`,
`unshare`, `flock` and `vcgencmd`. The original compiler was Debian
clang 19.1.7. The runner expects fan state 4 and disabled scheduler
statistics. Use an ordinary benchmark account whose administrator has
authorized noninteractive sudo for namespace creation, inspection and
CPU governor control.

Get just the fixture files from the public repository.

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/phuong-tran/coakka-publish.git
cd coakka-publish
git sparse-checkout set coakka-runtime/benchmark/reproduction
cd coakka-runtime/benchmark/reproduction
```

Verify the source and run both native receivers.

```sh
sha256sum --check inputs.sha256
python3 -B prepare.py
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-isolated.sh --smoke --output "$PWD/native-smoke"
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-isolated.sh --output "$PWD/native-results"
python3 -B summarize.py native-results
```

`prepare.py` downloads the pinned SDK 3.3 archive over HTTPS, verifies its
SHA-256 and extracts the public headers and the matching Linux arm64
library into `build`. Use `--sdk-archive /path/to/archive.tar.gz` to supply
the same archive locally.

Smoke runs both concurrency levels for each receiver with a short window.
The timed cooldown ceiling defaults to 42°C. Immediately before the measured
window the Pi must be below 50°C. A sample above 50°C during measurement
or at the immediate post-run reading excludes the turn. Exactly 50°C is
admitted at either of those points. The receipt reports the start,
measured peak and post-run temperatures separately. Measured runs use
C8/C64, C64/C8, C8/C64 for each receiver, with five seconds
of serial warm-up and ten seconds for new requests plus drain. Run the
native and app-host cases serially under the same benchmark lock. Each
campaign writes `host.json`, per-run `receipt.json`, and `cleanup.json`.
Read `rows.json` for the individual attempts and `summarize.py` output for
median throughput, p99, client and service CPU, and steady and sampled peak
RSS. CPU percentages use 100% for one fully used CPU. A row reaches the
summary only after the required runs finish with successful terminal
accounting and thermal admission. The summary can read older receipts with
one final temperature-only sample. It uses that sample for the temperature
peak and uses paired process samples for RSS.

## Run the included app-hosts

Node.js and Bun use their public npm connectors at 3.3.2. Go and Python
use the 3.3.1 connector releases. The preparation commands verify the
pinned packages. Go uses Go 1.26.3. Node.js uses the upstream Linux arm64
v22.23.3 executable. Runtime uses Bun 1.3.14 from the Linux arm64
`bun-linux-aarch64.zip` release asset. The runner checks the extracted
`bun` executable against the SHA-256 in the input plan. When both runtimes
are installed on the Pi, pass the Runtime executable via `--engine`. The
HTTP Runtime fixture uses Bun 1.4.2.
[Runtime input plan](apps/plan.json) · [Bun 1.3.14 release](https://github.com/oven-sh/bun/releases/tag/bun-v1.3.14)

Python uses the Linux arm64 CPython 3.11+ wheel. On Debian 13, use Python
3.13 with the `python3.13-venv` package.

From the checkout root, enter `coakka-runtime/benchmark/reproduction`.
Run `sha256sum --strict --check inputs.sha256` and `python3 -B prepare.py`
once to build the C generator from the public SDK. If you already prepared
the native fixtures in that directory, use the existing build. Pick a
receiver to smoke-test and measure at both C8 and C64.

The Go replay records the public proxy ZIP digest. It verifies the same
Go module and `go.mod` content checksums and source tag used for the
published measurement.

```sh
lane=python  # go, node and bun are also available
python3 -B prepare_apps.py "$lane"
plan="$PWD/build/apps/$lane/descriptor.json"
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-other-isolated.sh --plan "$plan" --lane "$lane" \
  --smoke --output "$PWD/$lane-smoke"
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-other-isolated.sh --plan "$plan" --lane "$lane" \
  --output "$PWD/$lane-results"
python3 -B summarize.py "$lane-results" > "$lane-results/summary.md"
cat "$lane-results/summary.md"
```

Pass `--engine /path/to/executable` to select the pinned Go, Node.js or Bun
binary explicitly. The controller checks the mapped Core and its exported
identity before and after load, reciprocal TCP loopback socket endpoints,
CPU masks, and client and server delivery counts. Cooling, warm-up,
and receipt collection take place outside the request handlers.

## Run C#, JVM and Swift

Build the native generator first. Pick one service in the following table
and run its preparation command from this directory.

| Service | Preparation | Toolchain |
| --- | --- | --- |
| C# | `python3 -B apps/managed/prepare.py csharp --tool "$(command -v dotnet)"` | .NET SDK 8 |
| JVM | `python3 -B apps/managed/prepare.py jvm --tool "$(command -v java)" --gradle "$(command -v gradle)"` | JDK 21 and Gradle 9.2.1 |
| Swift | `python3 -B apps/managed/prepare.py swift --tool "$(command -v swift)"` | Swift 6.4.3 and LLD on Debian 13 arm64 |

The commands restore the pinned NuGet, Maven or SwiftPM release. They
record the compiled fixture and check that the connector selects Core
3.3. The same C driver sends and checks the request and reply.

```sh
lane=csharp  # or jvm or swift
plan="$PWD/build/managed/$lane/descriptor.json"
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-other-isolated.sh --plan "$plan" --lane "$lane" \
  --smoke --output "$PWD/$lane-smoke"
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-other-isolated.sh --plan "$plan" --lane "$lane" \
  --output "$PWD/$lane-results"
python3 -B summarize.py "$lane-results" > "$lane-results/summary.md"
cat "$lane-results/summary.md"
```

## Run Rust, Zig, Mojo, Electron or Tauri

Prepare each receiver to get its own descriptor. Reuse the same native
generator and the same smoke and measurement commands above. For these
receivers set `plan="$PWD/build/extended/$lane/descriptor.json"`.

For an isolated recheck after a thermal rejection, add
`--start-at-most-millicelsius 38500` to the timed `run-other-isolated.sh`
command. The runner then waits for 38.50°C or below before each timed turn.
The host receipt records this starting ceiling. The measured window,
warm-up, CPU split and measured temperature rule apply as usual.

| Service | Preparation arguments for `python3 -B apps/extended/prepare.py` | Toolchain |
| --- | --- | --- |
| Rust | `rust --rust-bin "$HOME/.rustup/toolchains/1.92.0-aarch64-unknown-linux-gnu/bin"` | Rust and Cargo 1.92.0 |
| Zig | `zig --zig "$(command -v zig)"` | Zig 0.16.0 Linux arm64 |
| Mojo | `mojo --mojo-home "$HOME/mojo-env"` | Mojo 1.0.0b2.dev2026052115, installed in a CPython 3.13 environment |
| Electron | `electron --electron /path/to/electron-linux-arm64/electron` | Electron 42.0.0 and Xvfb |
| Tauri | `tauri --rust-bin "$HOME/.rustup/toolchains/1.92.0-aarch64-unknown-linux-gnu/bin"` | Rust and Cargo 1.92.0, D-Bus, Xvfb, GTK 3 and WebKitGTK 4.1 development files |

Replace example tool paths with the paths on your Pi. Preparation
downloads and verifies the published Runtime connector archives. Tauri
uses the checked-in Cargo lock. It can reuse a dependency cache supplied
with `--tauri-cargo-home`. The first build can take longer than the other
receivers. [Tauri Linux prerequisites](https://tauri.app/distribute/debian/)

Electron uses `coakka-runtime-electron@3.3.2` and its exact
`coakka-runtime-node@3.3.2` dependency. Preparation verifies both npm
tarballs. Use the [historical npm 3.3.1 replay snapshot](https://github.com/phuong-tran/coakka-publish/tree/5b360b21cc02f82415726908b85018e36fabe8f8/coakka-runtime/benchmark/reproduction)
to reproduce the original Node.js, Bun and Electron rows. To reproduce the
Rust and Tauri 3.3.1 rows, use the
[historical Rust and Tauri 3.3.1 replay snapshot](https://github.com/phuong-tran/coakka-publish/tree/35158e228e3822c7940843308c045d53a101d45a/coakka-runtime/benchmark/reproduction).
Use each snapshot's fixture manifests and commands together.

Rust, Zig and Mojo use the released connector's request and reply API.
Electron and Tauri exercise their application-side intent handlers.
Electron receives a 32-byte serialized JSON object in its main process.
Tauri receives a 32-byte serialized JSON string in its Runtime intent
dispatcher. This Native → App Host series measures the receiver process.
The driver checks the corresponding reply bytes. The desktop runner
verifies the loaded Core image and counts resources in the owned process
group.

## Coverage and output

The [published results](../benchmark-runs-rpi5.md) and each replay retain
their own fixture and binary identities. The Android AAR requires an
Android app process. The Linux arm64 Pi campaign has no Android row.

Builds and output belong in a writable checkout. Pick a fresh output
directory for each run. Keep the manifest, `host.json`, individual
receipts, and the summary when sharing measurements.

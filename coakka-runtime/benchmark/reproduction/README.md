# Replay the CoAkka Runtime 3.4 benchmark on Raspberry Pi 5

[Published results](../README.md) · [Measurement protocol](../benchmark-rpi5.md) · [First-time Pi guide](../../../docs/pi5-benchmark-quickstart.md)

The C11 generator and native C and C++ receivers build against the installed
public SDK. Each request and reply carries a 32-byte payload inside a Runtime
envelope. The payload bytes are part of the measured workload.

The C and C++ fixture sources contain the measured loops and their POSIX
setup and control paths. Builds record their own executable identities.
Compare observations with the same receiver and workload.

The fixture pins Core 3.4 and connector 3.4.1. Linux builds support opt-in `io_uring`.
This benchmark runs with Core `io_uring` off.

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
`unshare`, `flock` and `vcgencmd`. The campaign compiler was Debian
clang 19.1.7. The runner expects fan state 4 and disabled scheduler
statistics. Use an ordinary benchmark account whose administrator has
authorized noninteractive sudo for namespace creation, inspection and
CPU governor control.

Clone the fixture and its locked Core 3.4 SDK. The sparse checkout
downloads the exact archive used for the reported measurements.

```sh
git clone --depth 1 --filter=blob:none --sparse --branch "${COAKKA_REPLAY_REF:-main}" \
  https://github.com/phuong-tran/coakka-publish.git
cd coakka-publish
sdk_release=coakka-runtime/native/releases/3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8
git sparse-checkout set coakka-runtime/benchmark/reproduction "$sdk_release"
SDK_ARCHIVE="$PWD/$sdk_release/coakka-runtime-native-v2-3.4.tar.gz"
(cd "$sdk_release" && sha256sum --strict --check SHA256SUMS)
cd coakka-runtime/benchmark/reproduction
```

The optional `COAKKA_REPLAY_REF` selects a branch or tag for review.
Verify the fixture inputs, build both receivers and run the smoke profiles
before collecting measurements.

```sh
sha256sum --check inputs.sha256
python3 -B prepare.py --sdk-archive "$SDK_ARCHIVE"
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-isolated.sh --smoke --output "$PWD/native-smoke"
flock -n "$HOME/.coakka-pi-performance.lock" \
  bash run-isolated.sh --output "$PWD/native-results"
python3 -B summarize.py native-results
```

`prepare.py` verifies the archive SHA-256 and extracts the public headers
and the matching Linux arm64 library into `build`.

Smoke runs both concurrency levels for each receiver with a short window.
The timed cooldown ceiling defaults to 46°C. Immediately before the measured
window the Pi must be below 50°C. A sample above 50°C during measurement
or at the immediate post-run reading excludes the turn. Exactly 50°C is
admitted at either of those points. The receipt reports the start,
measured peak and post-run temperatures separately. Measured runs use
C8/C16, C16/C8, C8/C16 for each receiver, with five seconds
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

Node.js, Bun, Go and Python use the public 3.4.1 connector releases. The
preparation commands verify the pinned packages. Go uses Go 1.26.3. Node.js uses the upstream Linux arm64
v22.23.3 executable. Runtime uses Bun 1.3.14 from the Linux arm64
`bun-linux-aarch64.zip` release asset. The runner checks the extracted
`bun` executable against the SHA-256 in the input plan. When both runtimes
are installed on the Pi, pass the Runtime executable via `--engine`. The
HTTP Runtime fixture uses Bun 1.4.2.
[Runtime input plan](apps/plan.json) · [Bun 1.3.14 release](https://github.com/oven-sh/bun/releases/tag/bun-v1.3.14)

Python uses the Linux arm64 CPython 3.11+ wheel. On Debian 13, use Python
3.13 with the `python3.13-venv` package.

From the checkout root, enter `coakka-runtime/benchmark/reproduction`.
Run `sha256sum --strict --check inputs.sha256` and
`python3 -B prepare.py --sdk-archive "$SDK_ARCHIVE"` once to build the C
generator from the locked SDK. If you already prepared
the native fixtures in that directory, use the existing build. Pick a
receiver to smoke-test and measure at both C8 and C16.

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
| Swift | `python3 -B apps/managed/prepare.py swift --tool "$(command -v swift)"` | Swift 6.0.3 and LLD on Debian 13 arm64 |

The commands restore the pinned NuGet, Maven or SwiftPM release. They
record the compiled fixture and check that the connector selects Core
3.4. The same C driver sends and checks the request and reply.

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
receivers set `plan="$PWD/build/extended/$lane/descriptor.json"`. Set
`ARCHIVE_DIR` to the directory containing the locked source archives for
Rust, Zig, Mojo and Tauri.

For an isolated recheck after a thermal rejection, add
`--start-at-most-millicelsius 44000` to the timed `run-other-isolated.sh`
command. The runner then waits for 44°C or below before each timed turn.
The host receipt records this starting ceiling. Add
`--cool-with-original-governor` to cool at the original governor.
The runner selects `performance` before launching the receiver. The
warm-up duration, measured window, CPU split and thermal admission
rule apply as usual.

| Service | Preparation arguments for `python3 -B apps/extended/prepare.py` | Toolchain |
| --- | --- | --- |
| Rust | `rust --archive-dir "$ARCHIVE_DIR" --rust-bin "$HOME/.rustup/toolchains/1.92.0-aarch64-unknown-linux-gnu/bin"` | Rust and Cargo 1.92.0 |
| Zig | `zig --archive-dir "$ARCHIVE_DIR" --zig "$(command -v zig)"` | Zig 0.16.0 Linux arm64 |
| Mojo | `mojo --archive-dir "$ARCHIVE_DIR" --mojo-home "$HOME/mojo-env"` | Mojo 1.0.0b2.dev2026052115, installed in a CPython 3.13 environment |
| Electron | `electron --electron /path/to/electron-linux-arm64/electron` | Electron 42.0.0 and Xvfb |
| Tauri | `tauri --archive-dir "$ARCHIVE_DIR" --rust-bin "$HOME/.rustup/toolchains/1.92.0-aarch64-unknown-linux-gnu/bin"` | Rust and Cargo 1.92.0, D-Bus, Xvfb, GTK 3 and WebKitGTK 4.1 development files |

Replace example tool paths with the paths on your Pi. Preparation
downloads and verifies Electron's two npm archives at 3.4.1. The input
manifests identify the Rust, Zig, Mojo and Tauri source candidates by
filename and SHA-256. Obtain those four archives separately. Tauri uses the checked-in Cargo lock and can use a shared
dependency cache supplied with `--tauri-cargo-home`.

Rust, Zig and Mojo use the installed connector's request and reply API.
Electron and Tauri exercise their application-side intent handlers.
Electron receives a 32-byte serialized JSON object in its main process.
Tauri receives a 32-byte serialized JSON string in its Runtime intent
dispatcher. This Native → App Host series measures the receiver process.
The driver checks the corresponding reply bytes. The desktop runner
verifies the loaded Core image and counts resources in the owned process
group.

## Coverage and output

The [campaign results](../benchmark-runs-rpi5.md) and each replay retain
their own fixture and binary identities. The Android AAR requires an
Android app process. The Linux arm64 Pi campaign has no Android row.

Builds and output belong in a writable checkout. Pick a fresh output
directory for each run. Keep the manifest, `host.json`, individual
receipts, and the summary when sharing measurements.

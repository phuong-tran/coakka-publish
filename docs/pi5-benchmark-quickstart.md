# Run your first CoAkka benchmark on a Raspberry Pi 5

The published benchmarks run two programs on one Pi. The **generator** sends
requests on CPUs 2–3. The **service** receives them and sends replies on CPUs
0–1. They connect over real TCP at `127.0.0.1`. The scripts set up an isolated
loopback network and check that each program loads the intended release.

Start with **native C and C++**. Prepare each fixture with its matching SDK.
Each connector guide shows how to change the service while keeping the same
generator.

Both benchmark suites use the 50°C rule. The result tables record the
temperature for each admitted run. [Runtime results](../coakka-runtime/benchmark/benchmark-runs-rpi5.md) · [HTTP Runtime results](../coakka-http-runtime/benchmark/benchmark-runs-rpi5.md)

## 1. Check the board

Use a physical Raspberry Pi 5 running a 64-bit Linux installation. The
published runs used Debian 13 arm64 with the Raspberry Pi kernel and fan
at state 4. Stop other CPU-intensive work and let the board cool before
starting.

```sh
tr -d '\000' < /proc/device-tree/model
printf '\n'
uname -m
vcgencmd measure_temp
vcgencmd get_throttled
cat /sys/class/thermal/cooling_device0/cur_state
cat /proc/sys/kernel/sched_schedstats
```

Look for Raspberry Pi 5, `aarch64`, a temperature below 50°C,
`throttled=0x0`, and fan state `4`. The commands below use a cooldown ceiling of
46°C for Runtime and 40°C for HTTP Runtime before warm-up.
These ceilings support repeatable starts. The temperature
immediately before measurement must be **below 50°C**. A sample
**above 50°C** during measurement or immediately after it excludes
the turn. Exactly 50°C is admissible at either of those points. The
report records the starting temperature, measured peak and post-run
temperature separately.

If the fan is below state `4` at the cooled starting temperature, adjust the
firmware's fan temperature thresholds and check the state again.
[Pi 5 fan settings](https://github.com/raspberrypi/firmware/blob/master/boot/overlays/README)
[Raspberry Pi OS command reference](https://www.raspberrypi.com/documentation/computers/os.html)

Runtime also requires the last line, `kernel.sched_schedstats`, to be
`0`. If it is `1`, have the administrator temporarily set
`kernel.sched_schedstats=0` on the benchmark Pi and restore the previous
value when the campaign ends.

Install Git, curl, Python 3, the Linux networking tools and the compiler
listed in the guide for your chosen runtime. Use a regular user account
with administrator-authorized noninteractive sudo for the runner's
network namespace and CPU governor operations. Run the launcher as that
regular user.

On Debian 13 arm64, install the shared tools and any missing tools
for the benchmark you chose. The commands use `--no-upgrade` to
keep installed package versions when preparing an existing Pi.

```sh
sudo apt install --no-upgrade git curl python3 iproute2 nftables util-linux
# Runtime
sudo apt install --no-upgrade clang-19 libssl-dev
# HTTP Runtime
sudo apt install --no-upgrade build-essential cmake nghttp2-client=1.64.0-1.1+deb13u1
```

## 2. Download both fixture directories

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/phuong-tran/coakka-publish.git
cd coakka-publish
sdk_release=coakka-runtime/native/releases/3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8
git sparse-checkout set coakka-runtime/benchmark/reproduction \
  coakka-http-runtime/benchmark/reproduction "$sdk_release"
```

## 3. Pick the benchmark you want

### Runtime 3.4

The generator sends a 32-byte payload inside a Runtime envelope and checks
the matching reply. **C8** and **C16** mean 8 or 16 outstanding requests.
Both use the same two service CPUs and two generator CPUs. The Runtime
supports opt-in `io_uring` on Linux and uses `io_uring` off for this workload.

The checkout includes the locked Core 3.4 SDK archive. Run this block
from the checkout root. It verifies the archive and the fixture inputs
before building. It returns to the checkout root when it finishes.

```sh
(
  set -eu
  SDK_ARCHIVE="$PWD/$sdk_release/coakka-runtime-native-v2-3.4.tar.gz"
  (cd "$sdk_release" && sha256sum --strict --check SHA256SUMS)
  cd coakka-runtime/benchmark/reproduction
  sha256sum --strict --check inputs.sha256
  python3 -B prepare.py --sdk-archive "$SDK_ARCHIVE"
  flock -n "$HOME/.coakka-pi-performance.lock" \
    bash run-isolated.sh --smoke --output "$PWD/first-smoke"
  flock -n "$HOME/.coakka-pi-performance.lock" \
    bash run-isolated.sh --output "$PWD/first-results"
  python3 -B summarize.py first-results > first-results/summary.md
  cat first-results/summary.md
)
```

The smoke run checks a short request/reply exchange at each concurrency.
The benchmark then runs each concurrency three times for C and C++.
[Runtime fixture guide](../coakka-runtime/benchmark/reproduction/README.md)

### HTTP Runtime 2.5.1

The generator sends `GET /fixed` over 64 persistent HTTP/1.1 connections
and counts valid 200 responses with a 32-byte body. Install the pinned
arm64 `nghttp2-client` package from the HTTP fixture guide for `h2load`.

Run this block from the checkout root with fresh output directories.
The runner prepares native SDK 2.5.0 and measures C and C++ five times
each. Start the second batch with C++ to keep alternating the order.

```sh
(
  set -eu
  cd coakka-http-runtime/benchmark/reproduction
  sha256sum --strict --check source.sha256
  bash prepare.sh
  bash run-isolated.sh --start-at-most-millicelsius 40000 --check --out "$PWD/native-smoke"
  bash run-isolated.sh --start-at-most-millicelsius 40000 --rounds 3 \
    --lane native-c --lane native-cpp --out "$PWD/native-first"
  bash run-isolated.sh --start-at-most-millicelsius 40000 --rounds 2 \
    --lane native-cpp --lane native-c --out "$PWD/native-last"
  python3 -B summarize.py --profile native --lane native-c --lane native-cpp \
    --complete native-first --additional native-last > native-last/summary.json
  cat native-last/summary.json
)
```

The smoke run checks startup, the returned body, persistent connections,
and shutdown. Each native run uses a separate five-second warm-up client
before the ten-second measurement. [HTTP Runtime fixture guide](../coakka-http-runtime/benchmark/reproduction/README.md)
[Debian h2load package](https://packages.debian.org/trixie/nghttp2-client)

### Native → Python

To measure Python receivers, use the same Pi preparation and checkout.
On Debian 13 arm64, install the virtual environment support for CPython
3.13 with `sudo apt install --no-upgrade python3.13-venv` if needed. Each
fixture guide walks through SDK preparation, package verification, smoke
and measured runs. Choose one at a time so both measurements have the
Pi to themselves.

- Runtime runs the native C generator against Python at C8 and C16. Open
  `python-results/summary.md` under the reproduction directory.
  [Runtime Python fixture](../coakka-runtime/benchmark/reproduction/README.md#run-the-included-app-hosts)
- HTTP Runtime uses h2load against Python over 64 HTTP/1.1 connections.
  The [Python-only example](../coakka-http-runtime/benchmark/reproduction/README.md#run-python-by-itself)
  uses `--same-connections` for warm-up and measurement. Open
  `python-results/summary.json` for the first three runs. To reproduce the
  five-run overview, follow the [Python comparison and two additional runs](../coakka-http-runtime/benchmark/reproduction/README.md#replay-the-additional-coakka-measurements).
  Keep the separate warm-up client for the release confirmation.

### Other receivers and HTTP frameworks

Keep the SDK and native generator from the preparation step. Run
one receiver or comparison group at a time. Each fixture guide lists the
exact toolchain versions and accepts explicit executable paths for tools
installed outside your shell's `PATH`.

- Runtime runs C8 and C16 for each receiver.
  [Go, Node.js and Bun](../coakka-runtime/benchmark/reproduction/README.md#run-the-included-app-hosts) ·
  [C#, JVM and Swift](../coakka-runtime/benchmark/reproduction/README.md#run-c-jvm-and-swift) ·
  [Rust, Zig, Mojo, Electron and Tauri](../coakka-runtime/benchmark/reproduction/README.md#run-rust-zig-mojo-electron-or-tauri)
- HTTP Runtime offers connector confirmation and framework comparison
  profiles using 64 HTTP/1.1 connections. Use separate output directories.
  Start with three runs per receiver. Add two runs only for the
  [selected CoAkka receivers](../coakka-http-runtime/benchmark/reproduction/repeats.json).
  Frameworks keep three runs. Keep the 40-second JVM warm-up check separate.
  A thermal rejection excludes that JVM receiver even after a successful retry.
  [Connector services](../coakka-http-runtime/benchmark/reproduction/README.md#build-and-run-the-included-connector-services) ·
  [Framework comparisons](../coakka-http-runtime/benchmark/reproduction/README.md#run-a-framework-comparison)

## 4. Read your results

Runtime writes a Markdown table to `first-results/summary.md`. HTTP Runtime
writes `native-last/summary.json` with `complete: true` when both native
fixtures have five accepted runs. Compare `median_requests_per_second`
and `p99_ms` with the five-run medians for C and C++ in the HTTP overview.
The [latest C++ run](../coakka-http-runtime/benchmark/reproduction/README.md#replay-one-c-run)
has its own row and replay command. The [supplementary results](../coakka-http-runtime/benchmark/evidence-rpi5.md#averages)
show `mean_requests_per_second` and `pooled_p99_ms` across the accepted runs.

| Column | What it tells you |
| --- | --- |
| Round-trips/s or requests/s | How many valid exchanges finished per second. Compare results within the same workload, fixture and concurrency. |
| Median throughput | The middle rate after sorting the accepted runs by throughput. Review the individual runs to see how much the rate varied. |
| p99 latency | About 99% of completed exchanges took this much time or less. Runtime reports microseconds, and HTTP Runtime reports milliseconds. |
| CPU % | CPU time consumed per side. 100% is one fully used CPU, and 200% is two. |
| Steady and peak RSS | RAM resident in the measured process or process group during the run. Steady RSS uses a median sample, and peak RSS is the largest sample. |
| Peak temperature | The highest recorded temperature in the accepted cohort. |

Keep `host.json` and each run's `receipt.json` with the summary. These
files identify what was run and why any attempt was rejected. Compare
your results with the published tables using the same receiver and
workload. [Runtime results](../coakka-runtime/benchmark/README.md)
[HTTP Runtime results](../coakka-http-runtime/benchmark/README.md)

If a run is rejected, check its receipt and restore the idle or cooling
conditions. Once preparation has passed, keep the installed fixtures and
rerun the failed command with a fresh output directory. Pass that directory
to the summary command.

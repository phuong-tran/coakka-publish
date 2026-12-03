# Replay the CoAkka Runtime 3.3 benchmark on Raspberry Pi 5

[Published results](../README.md) · [Measurement protocol](../benchmark-rpi5.md)

The C11 generator and native C and C++ receivers build against the installed
public SDK. Each request and reply carries a 32-byte payload inside a Runtime
envelope. The payload bytes are part of the measured workload.

The published C source and load source retain the measured workload. The
C++ replay contains the measured receiver loop and a public POSIX setup
and control path. Builds report their own executable identities. Compare
new observations with the published table while retaining their own receipts.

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
Measured runs use C8/C64, C64/C8, C8/C64 for each receiver, with five seconds
of serial warm-up and ten seconds for new requests plus drain. Run the
native and app-host cases serially under the same benchmark lock. Each
campaign writes `host.json`, per-run `receipt.json`, and `cleanup.json`.
Read `rows.json` for the individual attempts and `summarize.py` output for
median throughput, p99, client and service CPU, and steady and sampled peak
RSS. CPU percentages use 100% for one fully used CPU. A row reaches the
summary only after the required runs finish with successful terminal
accounting and thermal admission.

## Run the included app-hosts

Go, Node.js, Bun and Python services use their public Runtime 3.3.1
connectors. The preparation commands fetch and verify the selected
release packages. Go uses Go 1.26.3, Node.js uses the upstream Linux arm64
v22.23.3 executable, and the Bun executable is identified by the SHA-256
in [the input plan](apps/plan.json). Python uses the Linux arm64 CPython
3.11+ wheel.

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
python3 -B summarize.py "$lane-results"
```

Pass `--engine /path/to/executable` to select the pinned Go, Node.js or Bun
binary explicitly. The controller checks the mapped Core and its exported
identity before and after load, reciprocal TCP loopback socket endpoints,
CPU masks, and client and server delivery counts. Cooling, warm-up,
and receipt collection take place outside the request handlers.

## Scope of this source bundle

The native C/C++ and the four included language-service paths have local
replay commands. The remaining published receiver rows require their own
fixture and toolchain staging. A consumer can still read their reported
parameters and individual runs. The Android AAR needs an Android host.

The complete release measurements live in the [result tables](../benchmark-runs-rpi5.md).
Builds and replay output belong in a writable staging copy of this
directory. Use fresh output names for every campaign.

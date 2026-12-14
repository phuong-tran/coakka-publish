# CoAkka Runtime Test

Read the C source, build the tests and exercise CoAkka Runtime through its
public C ABI. The suite checks request and reply, bounded admission, concurrent
requests, route updates and shutdown. The File and Stream tests check their
own transfer and lifecycle contracts.

## Download and run Core 3.3

Choose the archive for your operating system and CPU. Each unsigned archive
includes the matching Core 3.3 library and runs without a compiler.
Verify the SHA-256 before extracting it.

| Operating system and CPU | Prebuilt runner |
| --- | --- |
| Linux ARM64 | [Download tar.gz](https://raw.githubusercontent.com/phuong-tran/coakka-publish/main/coakka-runtime/coakka-runtime-test/releases/3.3%2B16bdd692faf918d1a959c073ad20318392659f4b/coakka-runtime-native-evidence-v2-3.3-linux-aarch64.tar.gz) |
| Linux x86-64 | [Download tar.gz](https://raw.githubusercontent.com/phuong-tran/coakka-publish/main/coakka-runtime/coakka-runtime-test/releases/3.3%2B16bdd692faf918d1a959c073ad20318392659f4b/coakka-runtime-native-evidence-v2-3.3-linux-x86_64.tar.gz) |
| macOS ARM64 | [Download tar.gz](https://raw.githubusercontent.com/phuong-tran/coakka-publish/main/coakka-runtime/coakka-runtime-test/releases/3.3%2B16bdd692faf918d1a959c073ad20318392659f4b/coakka-runtime-native-evidence-v2-3.3-macos-aarch64.tar.gz) |
| Windows ARM64 | [Download zip](https://raw.githubusercontent.com/phuong-tran/coakka-publish/main/coakka-runtime/coakka-runtime-test/releases/3.3%2B16bdd692faf918d1a959c073ad20318392659f4b/coakka-runtime-native-evidence-v2-3.3-windows-aarch64.zip) |
| Windows x86-64 | [Download zip](https://raw.githubusercontent.com/phuong-tran/coakka-publish/main/coakka-runtime/coakka-runtime-test/releases/3.3%2B16bdd692faf918d1a959c073ad20318392659f4b/coakka-runtime-native-evidence-v2-3.3-windows-x86_64.zip) |

[SHA-256 checksums](https://raw.githubusercontent.com/phuong-tran/coakka-publish/main/coakka-runtime/coakka-runtime-test/releases/3.3%2B16bdd692faf918d1a959c073ad20318392659f4b/SHA256SUMS) ·
[Run the smoke test](releases/3.3+16bdd692faf918d1a959c073ad20318392659f4b/README.md#run-the-smoke-test) ·
[Coverage and hosts](releases/3.3+16bdd692faf918d1a959c073ad20318392659f4b/SYSTEMS-AUDIT.md)

The [repository launcher](#run-the-published-smoke-with-the-launcher) selects
the prebuilt smoke executable when `COAKKA_NATIVE_EVIDENCE_USE_PREBUILT=1`.
For the other checks, use the separate executables in the downloaded archive
or build the C source below.

## Build the current source

Use the [locked Core 3.4 SDK](../native/README.md) to build the suite
through C ABI 1. CMake checks that the public headers and matching library
are available before building.

In addition to request/reply, bounded-admission, and connection-policy checks,
the suite contains configurable C11 race and route-snapshot hot-reload
evidence. `hot-reload` means full route-snapshot replacement; it does not claim
TLS credential or connection-strategy reload. Producer quotas keep traffic
active through the final generation, and every accepted generation must become
observable in runtime stats before the next traffic slice is released.

The source is intentionally small and separated by responsibility:

- `evidence_config.c`: bounded command-line input parsing;
- `evidence_runtime.c`: request/reply, pressure, stress, and soak workload;
- `native_workload.c`, `native_engine_owner.*`, `native_ticket_window.h`: the
  explicit Native profile's public-Core workload and bounded ownership seams;
- `file_lane_main.c`: a 9 MiB multi-quantum direct-profile file transfer through
  only the published File Lane contract, including digest, receipt, final
  progress, monotonic observed update cursors, and counter checks;
- `stream_lane_main.c`: 97 ordered variable-size frames through independent
  publisher/subscriber lanes, including metadata, drops, pressure, nonblocking
  waits, counters, and forget lifecycle;
- `connection_strategy_contract.c`: capability-aware connection policy,
  atomic rejection, lifecycle, and post-start immutability checks;
- `concurrency_runtime.c`: multi-producer request/reply, submit-versus-stop,
  independent runtime lifecycle, and atomic route-snapshot replacement;
- `concurrency_config.c` and `concurrency_report.c`: bounded controls and one
  machine-readable concurrency result;
- `evidence_platform.c`: monotonic time, readiness waiting, and duplicate-safe
  host-channel cleanup for Windows, macOS, and Linux;
- `evidence_report.c` and `connection_strategy_report.c`: machine-readable JSON
  output.

### Configure and build

Install CMake 3.20 or later and a C compiler for your operating system and CPU.
[Download and verify the Core 3.4 SDK](../native/README.md), then extract it.
Clone Publish and enter the C source directory.

```sh
git clone https://github.com/phuong-tran/coakka-publish.git
cd coakka-publish/coakka-runtime/coakka-runtime-test
```

On Linux or macOS, set `sdk` to the extracted SDK directory and run:

```sh
sdk=/absolute/path/to/coakka-runtime-native-v2-3.4
cmake -S . -B build \
  -DCMAKE_PREFIX_PATH="$sdk" \
  -DCOAKKA_NATIVE_EVIDENCE_REQUIRE_CONNECTION_STRATEGY=ON \
  -DCOAKKA_NATIVE_EVIDENCE_REQUIRE_FILE_LANE=ON \
  -DCOAKKA_NATIVE_EVIDENCE_REQUIRE_STREAM_LANE=ON
cmake --build build --config Release
./build/coakka_runtime_v2_native_evidence smoke --requests 128
./build/coakka_runtime_v2_connection_strategy_evidence
./build/coakka_runtime_v2_file_lane_evidence
./build/coakka_runtime_v2_stream_lane_evidence
./build/coakka_runtime_v2_concurrency_evidence race --threads 4 --requests 256
./build/coakka_runtime_v2_concurrency_evidence hot-reload \
  --threads 4 --requests 256 --generations 64
```

For a multi-configuration generator on macOS or Linux, run the executables
from `build/Release/`.

If macOS configuration fails with a linker or SDK version error, select the
compiler and SDK from the same active Xcode installation before configuring
a fresh build directory:

```sh
export SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"
export CC="$(xcrun --sdk macosx --find clang)"
```

On Windows, use the Visual Studio 2022 C toolchain and a CMake version with
the Visual Studio 17 2022 generator. Run the following in PowerShell. Choose
`ARM64` instead of `x64` for a native ARM64 build.

```powershell
$sdk = 'C:\path\to\coakka-runtime-native-v2-3.4'
$architecture = 'x64'
$platform = if ($architecture -eq 'ARM64') { 'windows-aarch64' } else { 'windows-x86_64' }
cmake -S . -B build -G 'Visual Studio 17 2022' -A $architecture `
  "-DCMAKE_PREFIX_PATH=$sdk" `
  -DCOAKKA_NATIVE_EVIDENCE_REQUIRE_CONNECTION_STRATEGY=ON `
  -DCOAKKA_NATIVE_EVIDENCE_REQUIRE_FILE_LANE=ON `
  -DCOAKKA_NATIVE_EVIDENCE_REQUIRE_STREAM_LANE=ON
if ($LASTEXITCODE -ne 0) { throw 'Runtime Test configuration failed' }
cmake --build build --config Release
if ($LASTEXITCODE -ne 0) { throw 'Runtime Test build failed' }

$previousPath = $env:PATH
try {
    $nativeDirectory = Join-Path $sdk "native/$platform"
    $env:PATH = "$nativeDirectory;$previousPath"
    & .\build\Release\coakka_runtime_v2_native_evidence.exe smoke --requests 128
    if ($LASTEXITCODE -ne 0) { throw 'Runtime Test smoke failed' }
} finally {
    $env:PATH = $previousPath
}
```

A successful smoke run exits with status zero and prints a JSON result with
Core version `3.3` and ABI `1`. Build output uses underscores in target names.
The downloaded archive uses hyphenated executable names.

The connection-policy executable covers `PER_EXCHANGE`, `BOUNDED_POOL`,
`PERSISTENT_SINGLE_FLIGHT`, and `MULTIPLEXING`. It evaluates support from the
runtime capability snapshot and requires unsupported modes to fail without
changing active state. It does not load certificates or claim an active
TLS/mTLS handshake.

## Current-Engine Controls — Source Candidate

The installed-candidate CMake path pins every Core-linked consumer to its exact
selected image, not just the startup probe. Reused install/build RPATH settings
cannot make startup pass while traffic loads an unrelated image. Pure fake-API
and ticket units remain Core-free. CMake also records exact target-file paths
for source launchers, including custom/multi-configuration output layouts.
An installed SDK prefix and a Core source build cannot be selected together.

Samples' macOS/Linux source frontend applies explicit candidate intent to all
workload, concurrency, connection and lane modes, without historical/prebuilt
fallback. This published source projection retains its direct CMake interface;
it does not duplicate Samples' repository-specific shell/bootstrap helpers or
claim Windows Bash execution. Native Windows CMake and exact app-local image
execution are independently checked.

Native fixture-owner controls use Core's opaque request reader and ask
tickets. This example takes a source-candidate installation that provides the
`CoAkkaV2` package contract. For the public Core 3.4 archive and its
`CoAkkaRuntimeNativeV2` package contract, use the build above.

```sh
cmake -S . -B /external/owned/native-engine-controls \
  -DCMAKE_BUILD_TYPE=Release \
  -DCOAKKA_NATIVE_EVIDENCE_RUNTIME_PACKAGE=CoAkkaV2 \
  -DCOAKKA_NATIVE_EVIDENCE_RUNTIME_PREFIX=/exact/installed/core-3.3 \
  -DCOAKKA_NATIVE_EVIDENCE_REQUIRE_NATIVE_STARTUP=ON
cmake --build /external/owned/native-engine-controls --config Release \
  --target coakka_runtime_v2_native_engine_owner_tests \
           coakka_runtime_v2_native_engine_owner_consumer \
           coakka_runtime_v2_native_ticket_window_tests \
           coakka_runtime_v2_native_ticket_publication_tests \
           coakka_runtime_v2_native_concurrency_fixture_tests \
           coakka_runtime_v2_connection_strategy_evidence \
           coakka_runtime_v2_concurrency_evidence \
           coakka_runtime_v2_native_evidence
ctest --test-dir /external/owned/native-engine-controls -C Release \
  -R '^native-(engine|ticket|concurrency|connection)' --output-on-failure
```

The white-box control covers exact status/fact projection, partial startup,
stop-refusal retention and cleanup order. The SDK-only consumer verifies16
complete lifecycles, empty/binary roundtrips and Core-issued owned request and
response modes. Release assertions remain active and a disabled-assertion
build is refused. Pre-start snapshots are not live applied-state observations.

This explicit profile selects `native_workload.c` for `smoke`, `pressure`,
`stress` and `soak`; run `coakka_runtime_v2_native_evidence` from the build's
configuration directory. The historical SDK/profile keeps unchanged v1 source,
not a runtime fallback. The same explicit profile now selects Native
`race`/`hot-reload` sources; the historical/default profile retains legacy code.

Native schema `coakka.runtime.native.evidence.v2` separates attempted,
Core-accepted (`submitted`), synchronous `WOULD_BLOCK` without a ticket
(`nativeProfile.synchronouslyRefused`), actual responses (`completed`) and
matched deadletters (`rejected`). It requires:

```text
attempted == submitted + synchronouslyRefused
submitted == completed + rejected
handlerReceived == repliesSubmitted == completed
deadletters == rejected
queueRejected == synchronouslyRefused + rejected + replySubmitBackpressure
```

Pressure is a finite Native admission burst before handler pumping, not the
old pipe-paced scenario; it must prove bounded refusal and complete terminal
conservation. Non-pressure requires no refusal/deadletter/route miss and checks
every reply payload. Original1000ms intent/5000ms final drain remain unchanged.
One FIFO ticket window is allocated once from finite request/max-in-flight
bounds, at most500K slots; unbounded/oversized intent fails before Runtime
construction. Default soak retains at most64 tickets. Core owns reply matching;
the window's4096-round pure test checks ownership/refusal/wrap, not Native state.
Pre-start Core facts are projected only after successful getters, and CLI
refusal never invents a zero-valued runtime fact. No new published artifact or
whole ecosystem release is implied.

The separate pure publication control exercises finite one-producer/controller
ticket ownership,4×4096 release/acquire transfers and no Core load. Native
concurrency uses this handoff plus only Core readers/tickets. Run the selected
`coakka_runtime_v2_concurrency_evidence` with `race` or `hot-reload`; its Native
schema is `coakka.runtime.native.concurrency-evidence.v2`.

Logical attempts, actual synchronous admission backpressure, confirmed Core
admission and matched responses/deadletters remain distinct. The original
5000ms request/default30000ms phase, per-generation quotas, every-generation
Core observation, atomic stale/invalid refusal, final route probes, actual
submit-versus-stop `CLOSED` and lifecycle counts are preserved. No TLS-credential
or connection-policy reload claim is implied.

One finite table defaults to512 pointers/4KiB on64-bit, with an explicit
64×100000-pointer/51.2MB advanced bound excluding Core ticket/result storage.
Controller alone observes/retires tickets; producers join before remaining
owners are freed. Discarded observation never means revoked execution, and an
accepted Core request remains admitted even if fixture handoff fails. Core
RESPONSE remains RESPONSE when the echo payload mismatches; `responseValidation`
keeps that application check separate from the exact Core projection status.
Unknown/unperformed Core counters/states/refusals are null; final state is the
Core stats snapshot before close, not a local lifecycle guess. This is source
candidate proof, not a new published package or complete ecosystem readiness.

The explicit Native profile also selects the connection constructor contract,
emitting `coakka.runtime.native.connection-strategy-evidence.v2`. Run the same
`coakka_runtime_v2_connection_strategy_evidence` executable in that build.
Seven finite cases exercise omitted intent, four explicit modes, explicit pool
tuning and an invalid mode. Core capabilities determine expected availability;
Core validation and construction must agree. Omission passes NULL startup intent
and verifies Core-issued AUTO/MULTIPLEXED defaults, without a connector default
table. Unsupported/invalid construction must refuse with no partial instance.
Only successful getters make accepted startup/delivery/connection facts known;
failed or unperformed facts are null. Snapshots are pre-start accepted config,
not live applied placement.

Native connection intent is immutable from construction: valid old setters
refuse BAD_STATE in both CREATED and STARTED. Invalid setters retain the typed
validation refusal. Atomic apply results and a separate getter must preserve
the actual accepted snapshot, not a guessed default. Legacy retains its old
mutable-before-start contract. Both profiles close exported descriptors through
Core, not the executable's separate CRT on native Windows. This configuration
lane adds no exchange, response pipe parser, certificate or TLS handshake claim.

## Standalone Lane Source Candidate

The current source candidate additionally supports `--owner-aware` on both
File and Stream executables, alongside their no-argument Simple profiles.
Select exact SDK headers with owner-grant APIs; historical prebuilt runners
remain unchanged and are not evidence of this candidate's source execution.
These standalone Core lane APIs do not construct actor Runtime or use its
response engine. Core grants supply the copied exact owner and actual listener
port; File retains bounded resume/idempotency, Stream is single-admission.
Deterministic loopback test tokens are never printed. Both profiles preserve
9MiB+731 File digest/terminal receipts and97 ordered Stream frames, counters,
pressure and stop checks. Unobserved File getter/digest/statistics values are
null on failure, never zero-valued Core facts.

The current Windows import definition is bounded to the harness's public C
call closure; no private export or Core ABI expansion is implied. Both lane
executables receive the exact selected DLL app-local during their actual build.

## Core 3.4 installed regression tests

Use this Runtime Test source, a C++20 compiler and the
[qualified Core 3.4 SDK](../native/releases/3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8/). Verify
`coakka-runtime-native-v2-3.4.tar.gz` against SHA-256
`79e06520d250fb234ee3d8dc6413b65d10649dddf54840b55e13045a15395d0a`
before extracting it. The cases verify the loaded Core source
`2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` and ABI 1.

Run from this Runtime Test source directory.

```sh
cmake -S . -B build-core34 -DCMAKE_BUILD_TYPE=Release \
  -DCoAkkaRuntimeNativeV2_DIR=/absolute/path/to/coakka-runtime-native-v2-3.4/cmake \
  -DCOAKKA_NATIVE_EVIDENCE_CORE34_REGRESSIONS=ON
cmake --build build-core34 --config Release
ctest --test-dir build-core34 -C Release -R '^core34-' --no-tests=error --output-on-failure
```

Expect seven cases covering reader refusal, the original deadline,
ambiguous reply loss, multiplexed stream retirement and joined shutdown.
`--no-tests=error` makes an empty selection fail. The prebuilt runners
above use the SDK named in their release manifests.

## Native startup checks

For an installed source candidate with the `CoAkkaV2` startup contract, set
`COAKKA_NATIVE_EVIDENCE_RUNTIME_PREFIX` to the absolute SDK path and
`COAKKA_NATIVE_EVIDENCE_BUILD_DIR` to an existing, separate build directory.
From the Publish root, run
`bash coakka-runtime/coakka-runtime-test/run.sh native-startup`
or `./coakka-runtime/coakka-runtime-test/run.ps1 native-startup` on Windows.
The launcher checks the SDK before building and returns a nonzero exit status
if admission or a startup assertion fails.

## Analysis And Sanitizers

Run Clang static analysis against the installed include directory:

```sh
./analyze.sh /path/to/coakka-runtime-native-v2-<version>/include
```

Instrument the consumer harness with AddressSanitizer and
UndefinedBehaviorSanitizer:

```sh
cmake -S . -B build-sanitized \
  -DCMAKE_PREFIX_PATH=/path/to/coakka-runtime-native-v2-<version> \
  -DCOAKKA_NATIVE_EVIDENCE_ENABLE_SANITIZERS=ON \
  -DCOAKKA_NATIVE_EVIDENCE_REQUIRE_CONNECTION_STRATEGY=ON
cmake --build build-sanitized
```

That option instruments this public harness. A sanitizer claim about the
closed runtime binary requires a runtime artifact built with the same
sanitizers. Linux is the authority for leak-detection evidence.

ThreadSanitizer is a separate, mutually exclusive configuration:

```sh
cmake -S . -B build-tsan \
  -DCMAKE_PREFIX_PATH=/path/to/coakka-runtime-native-v2-<version> \
  -DCOAKKA_NATIVE_EVIDENCE_ENABLE_TSAN=ON
cmake --build build-tsan
./build-tsan/coakka_runtime_v2_concurrency_evidence race
./build-tsan/coakka_runtime_v2_concurrency_evidence hot-reload
```

This instruments only the public harness when it links an ordinary production
binary. A Core race claim requires the exact runtime source generation and the
harness to be compiled with TSan in one build graph. The JSON records this
boundary and never treats a release binary as implicitly instrumented.

Sanitizer profiles are intentionally local or evaluator-run. Hosted
`public-surface` CI verifies the artifact contract without paying for
instrumented builds. This keeps the controls auditable without treating a slow
or toolchain-sensitive sanitizer run as a per-change gate.

Run `bash coakka-runtime/scripts/verify-native-evidence-source.sh` from the repository root
to verify `SOURCE-MANIFEST.sha256`.

<a id="run-the-historical-published-smoke-test"></a>

## Run the published smoke with the launcher

From the root of a [coakka-publish checkout](https://github.com/phuong-tran/coakka-publish),
run the launcher for your platform. It verifies the archive checksum before
running the bundled executable and matching Runtime library.

Linux or macOS:

```sh
COAKKA_NATIVE_EVIDENCE_USE_PREBUILT=1 bash coakka-runtime/coakka-runtime-test/run.sh smoke --requests 128
```

Windows PowerShell:

```powershell
$env:COAKKA_NATIVE_EVIDENCE_USE_PREBUILT = "1"
./coakka-runtime/coakka-runtime-test/run.ps1 smoke --requests 128
```

A passing run exits with status zero, prints one JSON result and reports
Core 3.3, ABI 1. For the other checks, see the download and source options
above. The [archived 1.3.4 release record](../../runtime/evidence/native/releases/1.3.4+dc6ec284/)
preserves the package and workloads used in that earlier release.

For loader, unsigned-library, Windows, macOS, Linux, and TLS/mTLS diagnosis,
see [Troubleshooting](../../docs/coakka-runtime/operations/troubleshooting.md).

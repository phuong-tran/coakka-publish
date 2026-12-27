# Changelog

This changelog summarizes the public artifact surface. Detailed per-drop notes
are available for [HTTP Runtime](docs/coakka-http-runtime/releases/README.md)
and [Runtime](docs/coakka-runtime/releases/README.md).

## Stock API and Logger across hosts — 2026-12-27

- Added [Swift](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-swift/README.md),
  [Bun](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-bun/README.md),
  [Rust](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-rust/README.md)
  and [C and C++](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-native/README.md)
  to the shared HTTP, worker and Logger examples. The
  [comparison](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-python/README.md#compare-all-eleven-hosts)
  runs eleven hosts with `--compare-eleven`. Use `--compare-six` for the previous set.
- Updated [assistant guidance](docs/common/ai-assistants.md) and
  [archive choices](docs/common/current-packages.md#logger-source-and-native-archives).
  The public launchers distinguish first runs from historical releases.
  Pressure examples separate size refusals and level filtering from a full queue.
  Published connector and Core artifacts are unchanged.

## Go Stock API and deployment — 2026-12-27

The [Go Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-go/README.md)
combines Runtime v3.4.1, HTTP Runtime v2.5.1 with SDK 2.5.0 and Logger
v1.2.6. The [six-language check](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-python/README.md#compare-all-six-languages)
includes Go alongside Java, Kotlin, Python, Node.js and C#. Public Go
launchers use the current modules. The SDK installer verifies the archive
checksum. Logger checks a full queue and an oversized record separately.
[Package the sample](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-go/README.md#package-for-another-machine)
to run it away from the build machine's SDK and Go cache.
[Go assistant guide](docs/common/ai-assistants.md#go-stock-api).

## Java and Kotlin Stock API — 2026-12-27

Run the [Java](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-java/README.md)
or [Kotlin](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-kotlin/README.md)
example using Runtime 3.4.1, HTTP Runtime 2.5.1 and Logger 1.2.2 from
Maven Central. The sample build selects the HTTP native ZIP for the JVM.
The [five-language check](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-python/README.md#compare-all-five-languages)
compares both examples with Python, Node.js and C# for queue pressure,
body rejection, a missing route and recovery. The [AI guide](docs/common/ai-assistants.md#java-stock-api)
covers both shutdown paths. The JVM Logger examples check oversized
records separately from full queues.

## C# Stock API and NuGet first run — 2026-12-27

The [C# Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-csharp/README.md)
uses the three NuGet packages in one process. [Compare all three languages](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-csharp/README.md#compare-all-three-languages)
to check log pressure, body rejection, a missing worker route and recovery.
The [Runtime launcher](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/csharp/registry-basic/README.md)
now starts the public NuGet example with `bash run.sh coakka-runtime csharp`.
The private feed remains a separate, explicit choice.

## Python Stock API and PyPI examples — 2026-12-27

The [Python Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-python/README.md)
matches the [Node.js example](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-node/README.md)
on four replies and three accepted records. An optional comparison checks
the response IDs, event order and counters. The
[Python Runtime examples](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/python/README.md)
use PyPI 3.4.1 by default. The [Logger pressure check](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-logger/python/pressure/README.md)
counts only `QUEUE_FULL` as a queue refusal.

## Node.js Stock API and Checkout shutdown — 2026-12-27

The [Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-node/README.md)
shows four HTTP requests, a local Runtime handler and a full Logger queue
that accepts new records after a read. The
[Checkout API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/order-quote-node-python/README.md#checkout-api-with-all-three-coakka-products)
keeps handling stop signals while it drains and prints its report.
The [integration guide](docs/common/ai-assistants.md#combine-products-when-the-application-needs-both)
explains which records to expect and how to run a continuous reader.

## AI-assisted logging and native Runtime checks — 2026-12-27

The [Logger guide](docs/coakka-logger/guides/ai-assisted-integration.md)
shows how to verify a record, reproduce queue pressure and check shutdown
with Node.js or Python. The [Runtime checklist](docs/coakka-runtime/guides/ai-assisted-integration.md#language-and-host-boundaries)
now points to the installed Core 3.4 regression tests.

## AI assistants and HTTP services — 2026-12-27

The [assistant guide](docs/common/ai-assistants.md) distinguishes HTTP calls,
named Runtime work and logging. The [HTTP walkthrough](docs/coakka-http-runtime/guides/ai-assisted-integration.md)
covers a first request, a failed outbound call and recovery after connection
pressure. Repository instructions now point to the guide for each product.

## Rust benchmarks on Raspberry Pi 5 — 2026-12-27

- [HTTP Runtime](coakka-http-runtime/benchmark/rust-full-runs-rpi5.md)
  compares Rust 2.5.2 in AUTO mode with other Rust servers. The report
  lists exclusions and explains the [23 extra terminal events](coakka-http-runtime/benchmark/rust-full-runs-rpi5.md#http-and-terminal-accounting)
  in the separate warm-up check.
- [Runtime](coakka-runtime/benchmark/README.md#rust) reports native C to
  Rust round trips at 8 and 16 concurrent requests. The pre-release 3.4.1
  crate had higher pooled throughput at both levels than the 3.4.2 recheck
  on the same Core 3.4 library. The [measurement notes](coakka-runtime/benchmark/benchmark-rpi5.md#rust)
  explain which inputs are available for replay.

## Tauri on crates.io — 2026-12-27

[Tauri 3.4.2](docs/coakka-runtime/releases/2026-12-27-crates-io-coakka-runtime-tauri-3.4.2.md)
uses the Rust 3.4.2 connector to install Core 3.4 through Cargo. The
[GitHub Release](https://github.com/phuong-tran/coakka-runtime-tauri/releases/tag/v3.4.2) includes the adapter and checksum.

## Rust packages with native libraries — 2026-12-27

[HTTP Runtime 2.5.2](docs/coakka-http-runtime/releases/2026-12-27-crates-io-coakka-http-runtime-rust-2.5.2.md)
and [Runtime 3.4.2](docs/coakka-runtime/releases/2026-12-27-crates-io-coakka-runtime-rust-3.4.2.md)
bring the matching native library through Cargo. Each GitHub Release carries
the six Cargo archives for that product and their checksums.

## Rust packages on crates.io — 2026-12-27

[HTTP Runtime 2.5.1](docs/coakka-http-runtime/releases/2026-12-27-crates-io-coakka-http-runtime-rust-2.5.1.md)
and [Runtime 3.4.1](docs/coakka-runtime/releases/2026-12-27-crates-io-coakka-runtime-rust-3.4.1.md)
required separate SDKs. Existing lockfiles still work after the yank.
Use the bundled revisions above for new applications.

## HTTP Runtime Inspect and native tests 2.5.0 — 2026-12-22

- [Download Inspect 2.5.0](coakka-http-runtime/inspect/releases/2.5.0/README.md)
  for Linux ARM64 or macOS ARM64. The [walkthrough](coakka-http-runtime/inspect/walkthrough.md)
  uses a Node.js 2.5.1 service.
- [HTTP Runtime Test](coakka-http-runtime/runtime-test/README.md) now selects
  SDK 2.5.0. The Linux and Windows x64 test downloads and the Linux sanitizer
  checks use the [same SDK and checksums](coakka-http-runtime/docs/release-2.5.1.md#download-checksums).
  The installed contract matrix includes consecutive HTTP/2 and HTTP/3 uploads
  after cancellation and independently selectable event orders.

## HTTP Runtime 2.5.1 — 2026-12-22

- [Python, C#, Node.js, Bun, JVM and Go](docs/coakka-http-runtime/releases/2026-12-21-connectors-2.5.1.md)
  and [Swift](docs/coakka-http-runtime/releases/2026-12-22-swift-2.5.1.md)
  use Core 2.5, SDK 2.5.0 and C ABI 10. See the
  [installation and upgrade guide](coakka-http-runtime/docs/release-2.5.1.md)
  and [download checksums](coakka-http-runtime/docs/release-2.5.1.md#download-checksums).
- Core resumes reading a reusable HTTP/1.1 connection after the application
  finishes consuming a streamed upload that paused reads. The next request
  can proceed on the same connection.

## Runtime Core 3.4 — 2026-12-14

- Published the five-target Native SDK with C ABI 1, its SHA-256 checksums
  and the standalone C/C++ build guide. The [Core 3.4 changelog](docs/coakka-runtime/CHANGELOG.md#core-34)
  covers failover, multiplexed replies, Windows mTLS and joined stop.
  [Download the SDK](coakka-runtime/native/README.md).
- Added the Core 3.4 installed regression source and the C8/C16 Pi 5 benchmark
  replay. [Runtime Test](coakka-runtime/coakka-runtime-test/README.md#core-34-installed-regression-tests) ·
  [Benchmark replay](coakka-runtime/benchmark/reproduction/README.md).

## Runtime Go and Swift 3.3.2 — 2026-12-04

- Published Runtime Go `v3.3.2` and Swift `v3.3.2` on GitHub. The Go
  module and the SwiftPM package still use Core 3.3, ABI 1.
  [Release details and first runs](docs/coakka-runtime/releases/2026-12-04-python-csharp-go-swift-runtime-3.3.2.md).

## Runtime Node.js, Bun and Electron 3.3.2 — 2026-12-04

- Recorded the six npm coordinates on Core 3.3, ABI 1. The release record
  includes verified tarball hashes, migration guidance and the Electron
  whole-host sanitizer limits. [npm release record](docs/coakka-runtime/releases/2026-12-04-npm-node-bun-electron-runtime-3.3.2.md).

## HTTP Runtime 2.3.1 — 2026-11-18

- Released C# as `CoAkka.Http.Runtime` on NuGet and Swift as
  `coakka-http-runtime-swift` through GitHub Release and SwiftPM.
  Both have complete first-request and MultiProtocol examples.
  All seven 2.3.1 connectors use
  Core SDK 2.3.0 and ABI 10. The shared TLS listener serves HTTP/1.1, HTTP/2
  and HTTP/3 on one port. See the [2.3.1 release notes](coakka-http-runtime/docs/release-2.3.1.md).
- Added verified registry/package records to the [HTTP release history](docs/coakka-http-runtime/releases/README.md).
  Existing benchmark results retain their original version and workload.

## HTTP Runtime Inspect 2.2.0 — 2026-11-12

Published standalone Inspect with Core 2.2 for macOS ARM64 and Linux ARM64.
[Downloads, SHA-256 checksums and verification](coakka-http-runtime/inspect/releases/2.2.0/)

## HTTP Runtime 2.2.1 — 2026-11-12

- Released Node.js and Bun on npm, Python on PyPI, Go on GitHub and JVM
  on Maven Central. All five use native SDK `2.2.0` (Core generation
  `2.2`, C ABI 10).
- Core serves HTTP/1.1, HTTP/2 and HTTP/3 on one HTTPS port through listener
  V1, and fixes a standalone HTTP/3 response that could wait for a later
  request. Node.js and Bun expose V1 and handler swap.
- Updated the installed SDK tests to report negotiated protocol versions.
  [Release notes, packages and upgrade guide](coakka-http-runtime/docs/release-2.2.1.md)

## Runtime 3.2.1 — 2026-11-05

Cataloged Runtime connector revision 1 on Core generation 3.2. Maven Central,
npm, PyPI, NuGet, Go and Swift packages are listed in
[Current Packages](docs/common/current-packages.md), with the verification
records in the [Runtime changelog](docs/coakka-runtime/CHANGELOG.md#321).

Published Client and Inspect 3.2.1 with Core 3.2. Each tool has five native
archives with verified SHA-256 downloads. [Release record](docs/coakka-runtime/releases/2026-11-05-runtime-tools-3.2.1.md)

Published the standalone Android 3.2.1 preview AAR with Core 3.2 and four
Android ABIs. The [preview record](docs/coakka-runtime/releases/2026-11-05-android-runtime-3.2.1-preview.md)
lists the SHA-256 and the exact emulator coverage.

Published Zig 3.2.1 and Mojo 3.2.1 preview source archives with Core 3.2.
The [release record](docs/coakka-runtime/releases/2026-11-05-zig-mojo-runtime-3.2.1-source.md)
lists verified SHA-256 downloads and the executed hosts.

Published Rust and Tauri Intents 3.2.1 source archives with Core 3.2.
The [release record](docs/coakka-runtime/releases/2026-11-05-rust-tauri-runtime-3.2.1-source.md)
lists verified SHA-256 downloads and the command and WebView scope.

## HTTP Runtime 2.0.1 — 2026-11-04

- Published native SDK `2.0.1` (Core `2.0`, C ABI 10) and the matching
  Node.js, Bun, Python, Go, and JVM connectors. The release fixes outbound
  hostname and IP handling, including direct connections to LAN IP addresses.
  Version `1.1.2` is deprecated for new installs. [Release notes](coakka-http-runtime/docs/release-2.0.1.md)
- Published standalone HTTP Runtime Inspect `2.0.1` for macOS ARM64 and Linux
  ARM64. [Inspect downloads](coakka-http-runtime/inspect/releases/2.0.1/)
- Updated the installed-SDK suite with outbound address and TLS regressions.
  The published Pi 5 numbers were measured on `1.1.2`. [Archived benchmark](https://github.com/phuong-tran/coakka-publish/tree/550a4196ac23237ae6b6375170632a15dca56eca/coakka-http-runtime/benchmark)

## 3.0.0 — 2026-10-30

- Released the CoAkka Runtime 3.0.0 family: C# on NuGet, Python on PyPI,
  Node.js/Bun/Electron on npm, Go and Swift on GitHub, and JVM Runtime plus
  Spring Boot/Quarkus on Maven Central. These packages include or depend on
  Core 3.0.0 for the five supported 64-bit platform pairs.
- This is a new application API baseline. Rebuild/migrate earlier callers;
  Go uses the /v3 module path and Swift host close is throwing. AUTO,
  MULTIPLEXED and monitoring-off remain Core defaults.
- See the [Runtime 3.0.0 changelog](docs/coakka-runtime/CHANGELOG.md) for changes,
  migration, host baselines and links to all six publication receipts.
  HTTP Runtime/Logger keep independent versions; Android/Mojo remain previews.
  Existing versioned artifacts and release receipts are unchanged.

## 2026-08-21

- Published `coakka-client` and `coakka-runtime-inspect` `2.5.1` native
  archives for macOS ARM64, Linux amd64/arm64, and Windows amd64/arm64 over
  exact Runtime generation
  `2.5.1+26f7944de4a4e0598845a54e4775f9463a9e33be`. Published the Client Linux
  Docker bundles and the Client/Inspect Docker Hub images; live image smoke
  passes on Linux amd64 and arm64.

## 2026-08-20

- Published and registry-audited JVM Runtime
  `io.github.phuong-tran.coakka:runtime:2.5.2` to Maven Central from connector
  source `3ae74f4`. All 50 public files match the production-signed candidate,
  all five detached signatures verify, and clean Java 8/current-JVM consumers
  pass over native generation
  `2.5.0+4b65d0b2256037bf7fc180bfa6df8c41efc1dd6a`. Spring Boot and Quarkus
  adapters remain independently published at `2.4.1`.
- Published the connector-first replica-owner Runtime train: npm, PyPI, and
  NuGet Runtime `2.5.2`, Go `v1.8.2`, and SwiftPM `v2.5.2` from connector
  source `3ae74f4`. Exact registry bytes or NuGet repository-signed entries,
  clean consumers, remote tags, owner-grant package surfaces, and replica
  workflow documentation pass. Native generation remains
  `2.5.0+4b65d0b2256037bf7fc180bfa6df8c41efc1dd6a`; its separately signed Maven
  Central publication is recorded above.
- Published npm, PyPI, and NuGet Runtime `2.5.1` from frozen connector source
  `11c1555`, promoted all eleven non-JVM archive mirrors, and retained exact
  native generation `2.5.0+4b65d0b2256037bf7fc180bfa6df8c41efc1dd6a`.
  Registry byte/signature audits and clean consumers pass; Maven Central was
  not part of that intermediate patch publication.
- Published and registry-verified `coakka-v2-connector==2.5.0` to PyPI over
  exact native generation
  `2.5.0+4b65d0b2256037bf7fc180bfa6df8c41efc1dd6a`. The registry wheel is
  byte-identical to candidate `6b56a27`; clean request/reply, five-platform
  payload, File/Stream Lane, and normalized file-scope license gates pass.
- Published and registry-verified Node.js, Bun, and Electron Runtime `2.5.0`
  over exact native generation
  `2.5.0+4b65d0b2256037bf7fc180bfa6df8c41efc1dd6a`. Registry downloads are
  byte-identical to candidate `6b56a27`; clean Node.js and Bun request/reply
  consumers and the Electron main-process intent path pass on macOS ARM64.
- Published and registry-verified `CoAkka.Runtime==2.5.0` over exact native
  generation `2.5.0+4b65d0b2256037bf7fc180bfa6df8c41efc1dd6a`. The repository-signed
  download differs from the candidate only by `.signature.p7s`; request/reply
  and route-miss deadletter consumers pass on .NET 8, 9, and 10.
- Published Runtime Go `v1.8.0` and SwiftPM Runtime `v2.5.0` over exact native
  generation `2.5.0+4b65d0b2256037bf7fc180bfa6df8c41efc1dd6a`. Both annotated
  remote tags, package gates, and clean macOS ARM64 remote-tag consumers pass.
  Maven Central and the promoted native artifact pointer remain on their
  separately listed 2.4.x coordinates.

## 2026-08-18

- Published and registry-verified Node.js, Bun, and Electron Runtime `2.4.1`
  and Logger `1.2.7`, plus Runtime Tauri `2.4.1-source` and Logger Tauri
  `1.2.2-source`, from candidate `7718ce6`. The patch restores macOS deployment
  target 13.0 and declares Node.js 22, Bun 1.2.0, Electron 42, and Rust 1.77.2
  minimum hosts. Exact registry bytes and clean public-coordinate consumers
  pass.

## 2026-08-17

- Published SwiftPM Runtime `v2.4.1` and Logger `v1.2.2`. Both patch releases
  rebuild only their bundled macOS ARM64 dylib with deployment target `13.0`,
  preserve their Swift tools baseline and native generation, and pass public
  CI plus clean consumers cloned from the remote annotated tags.
- Published the Spring Boot starter and Quarkus extension to Maven Central as
  `io.github.phuong-tran.coakka:spring-boot-starter:2.4.1` and
  `io.github.phuong-tran.coakka:quarkus-extension:2.4.1`. Both Java 17 adapter
  bundles use Runtime `2.4.1`, leave framework BOM selection to the
  application, and pass clean public-coordinate request/reply smokes.
- Published and registry-verified `CoAkka.Runtime==2.4.1` and
  `CoAkka.Logger==1.2.3` to NuGet. Both packages target `net8.0`, and their
  exact repository-signed downloads execute on .NET 8, 9, and 10 while
  retaining native generations `2.4.0+c2f53117` and `1.2.1+f50756ebff0d`.
  Every candidate ZIP entry remains byte-identical; NuGet.org adds only
  `.signature.p7s`.
- Published `coakka.logger` to Maven Central as
  `io.github.phuong-tran.coakka:logger:1.2.2`. The signed JVM distribution
  embeds frozen native generation `1.2.1+f50756ebff0d`, supports Java 8 and
  newer JVMs, and links users to the artifact catalog, canonical docs, and
  runnable JVM logger samples.
- Published `coakka.runtime` to Maven Central as
  `io.github.phuong-tran.coakka:runtime:2.4.1`. The signed JVM distribution
  embeds native generation `2.4.0+c2f53117`, supports Java 8 and newer JVMs,
  links its POM to `coakka-publish` and `coakka-samples`, and records the exact
  connector source identity. Runtime and Logger remain independently versioned
  Maven Central components.

## 2026-08-15

- Corrected the newly published native artifact-publisher archives by removing
  local source and object paths retained in macOS debug symbol tables. The
  recorded source snapshots, semantic versions, public C exports, linkage, and
  Linux/Windows payloads are unchanged. Archive manifests and SHA-256 values
  were refreshed; consumers of the earlier checksums must download and verify
  the corrected archives again.

## 2026-08-12

- Reframed the current architecture guidance around CoAkka as a service-mesh
  alternative for runtime traffic. The public docs now connect runtime
  TLS/mTLS, connection strategies, cluster routing, failover, generations, and
  observability directly, while keeping certificate issuance, firewall/CNI,
  public ingress, and observability backends outside the runtime without making
  sidecar proxies a prerequisite.
- Added a startup development guide that begins with an embedded modular
  monolith, supports locally debugged polyglot processes without requiring a
  container build loop, and moves capabilities to independently deployed
  network nodes only when measured ownership, security, isolation, or scaling
  needs justify the operational cost.
- Published the tag-only SwiftPM runtime coordinate
  `github.com/phuong-tran/coakka-runtime-swift@v2.4.0` over native generation
  `2.4.0+c2f53117`. Package readiness and a clean remote-tag request/reply
  consumer pass on macOS ARM64; all five bundled native payloads pass exact
  digest and platform verification.
- Published `coakka-client` and `coakka-runtime-inspect` native archives at
  `2.4.0+c2f53117` for macOS ARM64, Linux ARM64/x86-64, and Windows
  ARM64/x86-64. `coakka-client` command evidence passes on macOS ARM64 and its
  Linux packages pass matching-architecture Docker build/dependency gates.
  Inspect command plus `serve` evidence passes on macOS and Linux. Windows
  packages pass cross-build, PE architecture, dependency, archive, and checksum
  gates without a matching-host execution claim.
- Published and registry-verified `coakka-v2-connector==2.4.0` to PyPI over
  native generation `2.4.0+c2f53117`. The downloaded registry wheel is
  byte-identical to the staged candidate and clean request/reply, matched
  deadletter, hot reload, and local desktop CRUD samples pass.
- Published and registry-verified `CoAkka.Runtime==2.4.0` to NuGet over native
  generation `2.4.0+c2f53117`. NuGet.org adds only `.signature.p7s`; all 16
  staged package entries are byte-identical, the repository signature passes,
  and both a clean registry request/reply/deadletter smoke and live Spring
  Boot-to-C# CRUD exchange succeed.
- Published and registry-verified Node.js, Bun, and Electron runtime packages
  at `2.4.0` over native generation `2.4.0+c2f53117`. Clean registry installs
  pass Node.js and Bun request/reply plus the Electron main-process intent
  smoke.

## 2026-08-11

- Added the independent `runtime-addons/` release family and the unreleased
  SFTP artifact-publisher package contract. The intake gate requires exact
  runtime ABI/feature compatibility, reviewed exports, matching-host platform
  evidence, self-contained native dependencies, safe archive layout, and
  checksums before an addon can enter the public artifact manifest. No SFTP
  addon binary or public install coordinate is claimed by this change.

## 2026-08-10

- Published and registry-verified `coakka-v2-connector==2.3.0` to PyPI over
  native generation `2.3.0+a83ab412`. The registry wheel is byte-identical to
  the staged candidate; clean request/reply, matched deadletter, hot reload,
  local desktop CRUD, and Python File/Stream Lane smokes pass.
- Published and registry-verified `CoAkka.Runtime==2.3.0` to NuGet over native
  generation `2.3.0+a83ab412`. The repository-signed download differs from
  the staged candidate only by `.signature.p7s`; clean request/reply/deadletter
  and C# File/Stream Lane smokes pass.
- Published and registry-verified Node.js, Bun, and Electron runtime packages
  at `2.3.0` over native generation `2.3.0+a83ab412`. The npm lane now exposes
  the official Stream Lane connector surface; its receipt records exact
  tarball digests, registry integrity, platform payloads, and Electron's exact
  Node.js dependency.

## 2026-08-09

- Published Go `v1.5.1` and SwiftPM `v2.1.1` documentation-integrity patches.
  Both keep native generation `2.1.0+60ddf70d`, replace private file-lane links
  with the canonical public contract, and add package regression gates.
- Published and registry-verified `coakka-v2-connector==2.1.0` to PyPI. The
  registry wheel matches the staged SHA-256, contains all five native platform
  payloads, exposes file-lane, and passes readiness plus clean request/reply.
- Published and registry-verified `CoAkka.Runtime==2.1.0` to NuGet with all
  five native RID assets, file-lane, repository-signature verification, and
  packaged request/reply/deadletter execution.
- Published npm runtime patch `2.1.1` for Node.js, Bun, and Electron. The
  package README now links to the canonical public file-lane contract, the
  stale "next runtime" wording is removed, and packaged-doc regression gates
  reject non-public connector repository links.
- Published and registry-verified Node.js, Bun, and Electron runtime packages
  at `2.1.0` over native generation `2.1.0+60ddf70d`. Registry tarballs match
  the staged SHA-256 values byte-for-byte; clean Node.js and Bun installs pass
  package-surface and native request/reply smoke, and Electron resolves its
  exact Node.js `2.1.0` dependency.
- Promoted the complete native/JVM/connector/tool artifact train and public
  file-lane documentation. The public release contains all five native
  libraries and exact Maven, Go, Swift, and connector coordinates.

## 2026-08-08

- Reconciled current package metadata with the registry-verified runtime train:
  npm and PyPI `1.4.6`, NuGet `1.4.7`, Go and Swift `v1.4.1`, and native/JVM/
  source artifacts from `1.4.1+9e02a51d`. SwiftPM current metadata now records
  the five-platform payload and exact `v1.4.1` commit.

## 2026-08-03

- Published and registry-verified the Node.js, Bun, and Electron runtime
  packages at `1.4.6` over native generation `1.4.1+9e02a51d`. The staged
  candidate `37816322` carries the full five-platform native matrix, npm
  serves all three versions under the `latest` dist-tag, and registry checks
  match the staged tarball digests.
- Removed hosted ASan/UBSan execution from `public-surface`. The auditable C11
  harness and sanitizer switches remain available for explicit local or
  evaluator runs; normal artifact CI no longer pays for instrumented builds.
- Added the checksum-manifested public C11 concurrency evidence projection,
  including multi-producer terminal accounting, submit-versus-stop,
  independent runtime lifecycles, quota-gated route-snapshot hot reload, and
  consumer-only TSan controls. Core race claims remain limited to explicit
  exact-source local instrumented runs; published native bytes are unchanged.
  The Windows harness derives an MSVC consumer import library from its public
  export definition without modifying the published runtime DLL.
- Published the native C++ transport configuration contract at a stable public
  URL and made the TLS/mTLS and connection-strategy guides connector-first.
  Both guides now include Kotlin/JVM startup examples and state that full
  runtime connectors expose the same capability-gated contracts without
  direct C use. Root README and Q&A entrypoints now link to those canonical
  guides, and the edge/IoT guide calls out runtime TLS/mTLS for secured device
  and gateway boundaries.
- Published and registry-verified `CoAkka.Runtime==1.4.6` as a gallery-only
  patch over unchanged native runtime generation `1.4.0+2cee86bf`. Its NuGet
  README uses CommonMark for the public logo and an absolute public URL for
  the C# transport guide; runtime behavior and native bytes are unchanged.
- Published and registry-verified `CoAkka.Runtime==1.4.5` on NuGet over
  unchanged native runtime generation `1.4.0+2cee86bf`. A clean registry
  restore loaded the RID native asset and completed request/reply and matched
  deadletter smoke. NuGet repository signing adds only `.signature.p7s`; all
  candidate package entries remain byte-identical.
- Published and registry-verified the Node.js, Bun, and Electron runtime
  packages at `1.4.5` over unchanged native generation
  `1.4.0+2cee86bf`. Clean registry installs completed package-boundary checks
  and request/reply or Electron bridge smokes; the aggregate GitHub release
  now also carries the exact three npm tarballs.
- Published and registry-verified `coakka-v2-connector==1.4.5` on PyPI over
  unchanged native runtime generation `1.4.0+2cee86bf`. The PyPI digest matches
  the locally verified wheel, and a clean registry install completed embedded
  native load and request/reply smoke.
- Replaced CoAkka Public Artifact License 1.0 with version 1.1. The new grant
  explicitly permits royalty-free production, internal business, commercial
  application, customer distribution, and SaaS use when CoAkka is an internal
  component. A separate agreement is reserved for Managed CoAkka Services and
  offerings whose primary or substantial value is CoAkka itself.
- Applied the more permissive grant to all official artifacts currently
  distributed from this repository, including runtime `1.4.0`, without
  changing binary bytes, checksums, signing status, or runtime capabilities.

## 2026-08-02

- Bound Linux sanitizer evidence to the released `linux-aarch64` bytes from
  native generation `1.4.0+2cee86bf`, and execute both the public workload and
  four-mode connection-strategy contracts under ASan/UBSan.
- Published native runtime generation `1.4.0+2cee86bf` for Linux ARM64,
  macOS ARM64, and Windows x86-64 with 101 public exports on every platform.
- Published connector artifact generation `1.4.0+2cee86bf-ec4902c` across
  JVM, Node.js, Bun, Electron, Python, Go, C#, Rust, Swift, Tauri, Mojo, and
  Zig, plus matching Spring Boot and Quarkus Maven adapters.
- Published public Go module and SwiftPM releases at `v1.4.0`; npm, PyPI, and
  NuGet retain their last registry-served versions until authenticated 1.4.0
  uploads complete.
- Published `coakka-client` and `coakka-runtime-inspect` 1.4.0 macOS ARM64
  bundles with connected runtime configuration diagnostics; Linux and Windows
  tool artifacts retain their separately recorded prior generations.
- Moved the exact auditable native C11 source projection to root-level
  `runtime-test/`, retained immutable prebuilt evidence archives at their
  historical paths, and kept a compatibility redirect for existing links.
- Added a Linux ARM64 CI lane that verifies the source manifest, runs Clang
  static analysis, and executes the public consumer harness with ASan/UBSan.
- Added the canonical CoAkka guardian logo and brand guide, with registry-safe
  assets shared across package and documentation surfaces.
- Added canonical ecosystem, connection-strategy, TLS/mTLS, support, signing,
  and troubleshooting documentation.
- Documented exact artifact identity by source commit, platform, and SHA-256,
  with publisher signing status reported separately.
- Clarified that Windows, macOS, and Linux remain distribution targets while
  bundled bytes, source compilation, and end-to-end execution are reported as
  separate evidence.
- Replaced public package sequencing with a concise current package-manager
  availability page.
- Included the auditable native C11 evidence source, a SHA-256 source manifest,
  strict static-analysis and consumer sanitizer controls, plus a capability-
  aware connection-strategy contract covering all four modes without making a
  TLS handshake claim.
- Documented connected `coakka-client runtime-info` snapshots and inspect
  transport diagnostics, including capability truth, connection-policy
  provenance, and non-secret TLS/mTLS state.

## 2026-07-31

- Published native evidence runner `1.3.4+dc6ec284` for Linux ARM64/x64,
  macOS ARM64, and Windows ARM64/x64. Linux is the preferred
  deployment-oriented measurement host; Docker, CI, UTM, and other VM results
  are portability evidence only.
- Published and registry-verified `coakka-v2-connector-node@1.3.11` over
  native runtime `1.3.4+dc6ec284`. The release passed clean tarball install,
  native load, and request/reply smoke. Bun and Electron remain at `1.3.9`
  until their package-manager releases are published independently.
- Published and registry-verified `coakka-v2-connector==1.3.6` on PyPI over
  native runtime `1.3.4+dc6ec284`. The release passed clean virtualenv install,
  embedded native load, and request/reply smoke.
- Published and registry-verified `CoAkka.Runtime==1.3.5` on NuGet over native
  runtime `1.3.4+dc6ec284`. The release passed clean project restore, RID native
  load, request/reply, and matched-deadletter smoke.

## 2026-07-25

- Refreshed native `coakka-client`, `coakka-runtime-inspect`, and
  `coakka-client` Docker Linux bundle artifacts to `1.3.1+0da8c2d9` so the
  runtime stop-backpressure hotfix covers the native tooling surface as well
  as the language connector packages.
- Published and registry-verified the npm public metadata and onboarding patch
  release from connector commit `ae6472b`:
  `coakka-v2-connector-node@1.3.7`,
  `coakka-v2-connector-bun@1.3.7`,
  `coakka-v2-connector-electron@1.3.7`,
  `coakka-logger-node@1.2.5`,
  `coakka-logger-bun@1.2.5`, and
  `coakka-logger-electron@1.2.5`.
  These packages keep native runtime generation `1.3.1+0da8c2d9` and logger
  native generation `1.2.1+f50756ebff0d`.

## 2026-07-24

- Documented the public artifact release train in a root changelog.
- Added public compatibility matrix and release checklist documents for the
  artifact repository.
- Documented the planned npm, Go module, crates.io, and apt/deb distribution
  lanes without changing the current artifact or license surface.
- Added an npm package-manager preflight and fixture coverage for the planned
  Node.js, Bun, and Electron coakka-runtime/logger lanes without making an npm release
  claim.
- Staged npm-ready candidate tarballs for Node.js, Bun, and Electron runtime
  and logger lanes under `package-manager/npm/candidates/55bbeb7/`.
- Published and registry-verified the npm JavaScript coakka-runtime/logger lane:
  `coakka-v2-connector-node@1.3.1`, `coakka-v2-connector-bun@1.3.1`,
  `coakka-v2-connector-electron@1.3.1`, `coakka-logger-node@1.2.1`,
  `coakka-logger-bun@1.2.1`, and `coakka-logger-electron@1.2.1`.
- Added a first-reader `New To CoAkka` entrypoint that explains the runtime,
  logger, npm packages, and the relationship between `coakka-publish` and
  `coakka-samples`.
- Staged npm onboarding patch release candidates from connector commit
  `e5d3342`: runtime packages `1.3.2` and logger packages `1.2.2`, with the
  same native coakka-runtime/logger generations as the previous npm release.
- Published and registry-verified the npm onboarding patch release:
  `coakka-v2-connector-node@1.3.2`, `coakka-v2-connector-bun@1.3.2`,
  `coakka-v2-connector-electron@1.3.2`, `coakka-logger-node@1.2.2`,
  `coakka-logger-bun@1.2.2`, and `coakka-logger-electron@1.2.2`.
- Staged runtime npm metadata patch candidates from connector commit
  `b6a1bf2`: runtime packages `1.3.3`, with the same native runtime
  generation `1.3.1+bda2ef5`.
- Published and registry-verified the runtime npm metadata patch release:
  `coakka-v2-connector-node@1.3.3`,
  `coakka-v2-connector-bun@1.3.3`, and
  `coakka-v2-connector-electron@1.3.3`.
- Staged npm README first-run smoke patch candidates from connector commit
  `f3e25ec`: runtime packages `1.3.4` and logger packages `1.2.3`, with the
  same native coakka-runtime/logger generations as the current npm release.
- Published and registry-verified the npm README first-run smoke patch release:
  `coakka-v2-connector-node@1.3.4`,
  `coakka-v2-connector-bun@1.3.4`,
  `coakka-v2-connector-electron@1.3.4`,
  `coakka-logger-node@1.2.3`,
  `coakka-logger-bun@1.2.3`, and
  `coakka-logger-electron@1.2.3`.
- Staged npm package metadata links patch candidates from connector commit
  `e2c2442`: runtime packages `1.3.5` and logger packages `1.2.4`, with the
  same native coakka-runtime/logger generations as the current npm release.
- Published and registry-verified the npm package metadata links patch release:
  `coakka-v2-connector-node@1.3.5`,
  `coakka-v2-connector-bun@1.3.5`,
  `coakka-v2-connector-electron@1.3.5`,
  `coakka-logger-node@1.2.4`,
  `coakka-logger-bun@1.2.4`, and
  `coakka-logger-electron@1.2.4`.

## 2026-07-23

- Added public Runtime Bun connector packages for the current `1.3.1` train.
- Added public Runtime Tauri intent source packages for the current `1.3.1`
  train.
- Added public Runtime Electron connector packages for the current `1.3.1`
  train.
- Added public Logger Bun connector packages for the current `1.2.1` logger
  train.
- Added public Logger Tauri source and Electron connector packages for the
  current `1.2.1` logger train.
- Tightened the public boundary checks for Bun, Tauri, and Electron packages so
  first-run consumers do not need extra native implementation packages.
- See:
  [Runtime Bun and Tauri](docs/coakka-runtime/releases/2026-07-23-runtime-bun-tauri-1.3.1-247df1b.md),
  [Runtime Electron](docs/coakka-runtime/releases/2026-07-23-runtime-electron-1.3.1-4e0cab0.md),
  [Logger Bun](docs/coakka-logger/releases/2026-07-23-logger-bun-1.2.1-6fdcc69.md),
  and
  [Logger Tauri/Electron](docs/coakka-logger/releases/2026-07-23-logger-tauri-electron-1.2.1-3e8a6ae.md).

## 2026-07-20

- Expanded `coakka-runtime-inspect` public archives across Linux, macOS, and
  Windows lanes.
- Added the public Docker Hub sample image for `coakka-runtime-inspect`.
- Refreshed inspect release metadata and self-contained package checks.
- See:
  [Inspect Linux x86_64](docs/coakka-runtime/releases/2026-07-20-coakka-runtime-inspect-1.3.1-4ce41f19-linux-x86_64.md),
  [Inspect Linux ARM64](docs/coakka-runtime/releases/2026-07-20-coakka-runtime-inspect-1.3.1-4ce41f19-linux-aarch64.md),
  [Inspect Windows](docs/coakka-runtime/releases/2026-07-20-coakka-runtime-inspect-1.3.1-d7ab7fa-windows.md),
  and
  [Inspect Docker Hub](docs/coakka-runtime/releases/2026-07-20-coakka-runtime-inspect-dockerhub-1.3.1-4ce41f19.md).

## 2026-07-18

- Published the public `1.3.1` runtime artifact train.
- Published `coakka-client` `1.3.1` native CLI archives and Docker Linux
  bundles.
- Refreshed JVM, framework adapter, and non-JVM runtime connector packages over
  the current native runtime generation.
- Documented the current public release boundary and GitHub Release asset
  layout.
- See:
  [Runtime native 1.3.1](docs/coakka-runtime/releases/2026-07-18-runtime-native-1.3.1-bda2ef5.md),
  [Runtime JVM 1.3.1](docs/coakka-runtime/releases/2026-07-18-runtime-jvm-1.3.1-0a0aa76.md),
  [Runtime adapters 1.3.1](docs/coakka-runtime/releases/2026-07-18-runtime-jvm-adapters-1.3.1-0a0aa76.md),
  [Runtime non-JVM 1.3.1](docs/coakka-runtime/releases/2026-07-18-runtime-non-jvm-1.3.1-0a0aa76.md),
  [coakka-client 1.3.1](docs/coakka-runtime/releases/2026-07-18-coakka-client-1.3.1-2215b0f.md),
  and
  [Public release boundary 1.3.1](docs/common/releases/2026-07-18-public-release-boundary-1.3.1.md).

## 2026-07-06

- Published the Runtime `1.2.1` family refresh.
- Published Logger `1.2.1` with Windows parity.
- Added community repository templates and contribution/support entrypoints.
- See:
  [Runtime native 1.2.1](docs/coakka-runtime/releases/2026-07-06-runtime-native-1.2.1-abde383.md),
  [Runtime JVM 1.2.1](docs/coakka-runtime/releases/2026-07-06-runtime-jvm-1.2.1-fa29f94.md),
  [Runtime adapters 1.2.1](docs/coakka-runtime/releases/2026-07-06-runtime-jvm-adapters-1.2.1-fa29f94.md),
  [Runtime non-JVM 1.2.1](docs/coakka-runtime/releases/2026-07-06-runtime-non-jvm-1.2.1-fa29f94.md),
  and
  [Logger 1.2.1](docs/coakka-logger/releases/2026-07-06-logger-1.2.1-8264bba.md).

## 2026-07-05

- Published refreshed JVM and non-JVM runtime connector trains.
- Published Logger Mojo and Zig source lanes.
- Hardened native publish verification.
- See:
  [Logger Mojo/Zig source](docs/coakka-logger/releases/2026-07-05-logger-zig-mojo-source-1107154.md),
  [Runtime JVM refresh](docs/coakka-runtime/releases/2026-07-05-runtime-jvm-c124a9e-da30a95.md),
  and
  [Runtime non-JVM refresh](docs/coakka-runtime/releases/2026-07-05-runtime-non-jvm-c124a9e-66ebe58.md).

## 2026-05

- Opened the public artifact channel and standardized the publish surface.
- Added public surface verification, manifest checks, intake checks, checksum
  sidecars, and GitHub Actions validation.
- Published early runtime native, JVM, Python, Node.js, Go, C#, Rust, Mojo, and
  Zig artifact lanes.
- Published early logger JVM, Python, Node.js, Go, C#, Rust, native, Mojo, and
  Zig artifact lanes.
- Added connector UX documentation and framework adapter artifacts.

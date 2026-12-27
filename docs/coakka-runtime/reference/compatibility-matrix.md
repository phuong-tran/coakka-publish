# Public Compatibility Matrix

This page is the quick compatibility view for the current public artifact
surface. The root README remains the canonical current-status summary, and
per-drop details remain in [releases/](../releases/).

## Ecosystem Scope

CoAkka is not Kubernetes-only. Kubernetes receives detailed operational
coverage because topology, rollout, policy, and scale are substantial, while
the runtime contract remains deployment-neutral.

| Dimension | Current public scope | Verification boundary |
| --- | --- | --- |
| Languages and frameworks | Native C/C++, JVM, Spring Boot, Quarkus, Node.js, Bun, Electron, Python, Go, C#, Rust, Swift, Zig, Mojo, and Tauri lanes | A named lane is not automatically available on every OS; use the exact artifact and generation rows below. |
| Native platforms | Linux x86-64 and ARM64, macOS ARM64, and Windows x86-64 and ARM64 appear in the current runtime, tool, or evidence artifact ledger | Each artifact may carry a smaller platform subset; verify its manifest and checksum. |
| Deployment shapes | Standalone hosts, containers, Kubernetes, VMs, bare metal, and architecture-matched edge deployments | Device and industrial Android support requires release-specific ABI, dependency, clock, certificate, lifecycle, and execution evidence. |

Across those surfaces, polyglot connectors preserve one target,
request/reply, bounded-admission, deadletter, capability, and configuration
contract instead of inventing language-specific runtime semantics.

## Current Runtime Artifact Train

[Core 3.4](../../../coakka-runtime/native/README.md) uses ABI 1 and ships
libraries for Linux ARM64 and x86-64, macOS ARM64 and Windows ARM64
and x86-64. [Current Packages](../../common/current-packages.md) lists
the separate versions of tools and archives.

[Rust Runtime 3.4.2](../releases/2026-12-27-crates-io-coakka-runtime-rust-3.4.2.md) requires Rust
1.77.2 or newer and includes the Core 3.4 library. The supported targets
are Linux ARM64 and x86-64 with glibc 2.36 or newer, macOS 13 or newer
on Apple silicon, Windows 10 LTSC 2021 or newer on x64 and Windows 11
on ARM64. Windows ARM64 checks covered correctness and DLL selection
under emulation. Shared Windows behavior was verified on native x64.

[Tauri 3.4.2](../releases/2026-12-27-crates-io-coakka-runtime-tauri-3.4.2.md)
uses the Rust 3.4.2 connector and the same Core 3.4 library through Cargo.
A Tauri application can require a newer compiler than the adapter.

NuGet C# `3.4.1` includes Core `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8`, ABI 1, for five native RIDs.
Use .NET 8 or later. See the [C# release](../releases/2026-12-14-nuget-csharp-runtime-3.4.1.md).

PyPI Python `3.4.1` includes Core `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8`, ABI 1, in five
`cp311-abi3` wheels. Use GIL-enabled CPython 3.11 or later.
See the [release record](../releases/2026-12-14-pypi-python-runtime-3.4.1.md).

Node.js, Bun and Electron Runtime `3.4.1` use Core `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8`, ABI 1, across five native targets.
Electron requires version 42 or later and installs `coakka-runtime-node@3.4.1` exactly.
See the [npm release record](../releases/2026-12-14-npm-node-bun-electron-runtime-3.4.1.md).

The `2.5.3` connectors expose typed File receive and Stream publish owner
grants for replica-pinned lanes. ONE selects one enumerated owner; ALL creates
one independent grant and outcome per owner. Repeating a load-balanced Service
request does not implement ALL semantics.

| Surface | Public artifact or coordinate | Public generation | Native generation |
| --- | --- | --- | --- |
| Native C ABI | [Core 3.4 SDK and checksums](../../../coakka-runtime/native/README.md) | `3.4` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| JVM runtime | `io.github.phuong-tran.coakka:runtime` | `3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| Spring Boot adapter | `io.github.phuong-tran.coakka:spring-boot-starter` | `3.4.1` | Runtime `3.4.1` / Core `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| Quarkus adapter | `io.github.phuong-tran.coakka:quarkus-extension` | `3.4.1` | Runtime `3.4.1` / Core `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| JVM signed public tree | `https://repo1.maven.org/maven2/io/github/phuong-tran/coakka/runtime/3.4.1/` | `3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| Historical connector archives | `runtime/<lane>/releases/2.5.1+26f7944de4a4e0598845a54e4775f9463a9e33be-0ba485e/` | `2.5.3` | `2.5.1+26f7944de4a4e0598845a54e4775f9463a9e33be` |
| npm (Node.js and Bun) | `coakka-runtime-{node,bun}@3.4.1` | `3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| npm (Electron) | `coakka-runtime-electron@3.4.1` | `3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` via Node `3.4.1` |
| PyPI | `coakka-runtime-python==3.4.1` | `3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| NuGet | `CoAkka.Runtime==3.4.1` | `3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| crates.io | [`coakka-runtime-rust`](https://crates.io/crates/coakka-runtime-rust/3.4.2) | `3.4.2` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` through the target-specific Cargo package |
| Go module | `github.com/phuong-tran/coakka-runtime-go/v3` | `v3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| SwiftPM | `github.com/phuong-tran/coakka-runtime-swift` | `v3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |

The artifact mirror is complete independently of npm, PyPI, and NuGet. Exact
registry coordinates and authenticated publication receipts are listed below.

## Runtime 1.4.1 Train

The public artifact mirror aligns the runtime connector lanes below to native
runtime generation `1.4.1+9e02a51d`. Package-manager registries have independent
publication state and remain listed separately below.

Package presence, verification, execution, and known failures are stated
separately in [Runtime Package And Platform Evidence](runtime-package-platform-evidence.md).

| Surface | Public artifact or coordinate | Public generation | Native generation |
| --- | --- | --- | --- |
| Native C ABI | `runtime/native/releases/1.4.1+9e02a51d/coakka-runtime-native-v2-1.4.1.tar.gz` | `1.4.1+9e02a51d` | `1.4.1+9e02a51d` |
| JVM runtime | `coakka.v2:coakka-jvm-native-runtime-v2` | `1.4.1-g9e02a51d-4e7cda4` | `1.4.1+9e02a51d` |
| Spring Boot adapter | `coakka.spring:coakka-spring-boot-starter` | `1.4.1-g9e02a51d-4e7cda4` | via JVM runtime |
| Quarkus adapter | `coakka.quarkus:coakka-quarkus-extension` | `1.4.1-g9e02a51d-4e7cda4` | via JVM runtime |
| Python runtime artifact | `coakka_v2_connector` wheel | PyPI `1.4.6`, source `603a3728`, mirrored in `1.4.1+9e02a51d-603a3728` | `1.4.1+9e02a51d` |
| Node.js runtime artifact | `coakka-v2-connector-node` tarball | npm `1.4.6`, source `37816322`, mirrored in `1.4.1+9e02a51d-37816322` | `1.4.1+9e02a51d` |
| Bun runtime artifact | `coakka-v2-connector-bun` tarball | npm `1.4.6`, source `37816322`, mirrored in `1.4.1+9e02a51d-37816322` | `1.4.1+9e02a51d` |
| Electron runtime artifact | `coakka-v2-connector-electron` tarball | npm `1.4.6`, source `37816322`, mirrored in `1.4.1+9e02a51d-37816322` | via matching Node artifact |
| Tauri runtime artifact | `coakka-runtime-tauri-intents` source package | `1.4.1-source` in `1.4.1+9e02a51d-4e7cda4` | `1.4.1+9e02a51d` |
| Go runtime artifact | `coakka-v2-connector-go` module archive | `1.4.1` in `1.4.1+9e02a51d-4e7cda4` | `1.4.1+9e02a51d` |
| C# runtime artifact | `CoAkka.Runtime` package file | NuGet `1.4.7` from `1.4.1+9e02a51d-af244b1e` | `1.4.1+9e02a51d` |
| Rust runtime artifact | `coakka-runtime-rs` source package | `1.4.1` in `1.4.1+9e02a51d-4e7cda4` | `1.4.1+9e02a51d` |
| Swift runtime artifact | `coakka-runtime-swift` source package | `1.4.1` in `1.4.1+9e02a51d-4e7cda4` | `1.4.1+9e02a51d` |
| Mojo runtime artifact | `coakka-runtime-mojo` source package | `1.4.1-source` in `1.4.1+9e02a51d-4e7cda4` | `1.4.1+9e02a51d` |
| Zig runtime artifact | `coakka-runtime-zig` source package | `1.4.1-source` in `1.4.1+9e02a51d-4e7cda4` | `1.4.1+9e02a51d` |

## Logger 1.2.1 Train

All logger connector lanes below align to logger native generation
`1.2.1+f50756ebff0d` unless a later release note explicitly says otherwise.

| Surface | Public artifact or coordinate | Public generation | Logger native generation |
| --- | --- | --- | --- |
| Native C/C++ logger | `logger/native/releases/1.2.1+f50756ebff0d/coakka-logger-native-1.2.1.tar.gz` | `1.2.1+f50756ebff0d` | `1.2.1+f50756ebff0d` |
| JVM logger | `coakka.logger:coakka-jvm-native-logger` | `1.2.1-gf50756ebff0d` | `1.2.1+f50756ebff0d` |
| Python logger | `coakka_logger` package | PyPI `1.2.2` | `1.2.1+f50756ebff0d` |
| Node.js logger | `coakka-logger-node` package | npm `1.2.7` from connector `7718ce6` | `1.2.1+f50756ebff0d` |
| Bun logger | `coakka-logger-bun` package | npm `1.2.7` from connector `7718ce6` | `1.2.1+f50756ebff0d` |
| Electron logger | `coakka-logger-electron` package | npm `1.2.7` from connector `7718ce6` | via `coakka-logger-node@1.2.7` |
| Tauri logger | `coakka-logger-tauri-intents` source package | `1.2.2-source` in `1.2.1+f50756ebff0d-7718ce6` | `1.2.1+f50756ebff0d` |
| Go logger | `github.com/phuong-tran/coakka-logger-go` Go module | `v1.2.6` | `1.2.1+f50756ebff0d` |
| C# logger | `CoAkka.Logger` NuGet package | `1.2.3` | `1.2.1+f50756ebff0d` |
| Rust logger | `coakka-logger-rs` package | `1.2.1+f50756ebff0d` | `1.2.1+f50756ebff0d` |
| Swift logger | `github.com/phuong-tran/coakka-logger-swift` SwiftPM package | `v1.2.2` | `1.2.1+f50756ebff0d` |
| Mojo logger | `coakka-logger-mojo` source package | `1.2.1+f50756ebff0d-8264bba` | `1.2.1+f50756ebff0d` |
| Zig logger | `coakka-logger-zig` source package | `1.2.1+f50756ebff0d-8264bba` | `1.2.1+f50756ebff0d` |

## Runtime Tools

| Surface | Public generation | Public location |
| --- | --- | --- |
| `coakka-client` native CLI | all five native platforms `2.4.0+c2f53117` | `coakka-tools/coakka-client/releases/2.4.0+c2f53117/` |
| `coakka-client` Docker Linux bundle | `1.3.2+caff6d6d` | `coakka-tools/coakka-client/docker-demo/releases/` |
| `coakka-runtime-inspect` native UI | all five native platforms `2.4.0+c2f53117` | `coakka-tools/coakka-runtime-inspect/releases/2.4.0+c2f53117/` |

## Package-Manager Channels

| Channel | Available surface | Status |
| --- | --- | --- |
| npm | Node.js, Bun, and Electron coakka-runtime/logger packages | Runtime Node.js, Bun and Electron `3.4.1`, Logger `1.2.7` |
| PyPI | Python coakka-runtime/logger wheels | runtime `coakka-runtime-python==3.4.1` and logger `coakka-logger==1.2.2`; registry verified |
| crates.io | Rust Runtime and HTTP Runtime | [Runtime 3.4.2](../releases/2026-12-27-crates-io-coakka-runtime-rust-3.4.2.md) with Core 3.4 ABI 1 and [HTTP Runtime 2.5.2](../../coakka-http-runtime/releases/2026-12-27-crates-io-coakka-http-runtime-rust-2.5.2.md) with SDK 2.5.0 ABI 10. Both use Rust 1.77.2 or newer and install native libraries through Cargo. |
| Go modules | Go coakka-runtime/logger packages | runtime `github.com/phuong-tran/coakka-runtime-go/v3@v3.4.1`, logger `github.com/phuong-tran/coakka-logger-go@v1.2.6` |
| SwiftPM | Swift coakka-runtime/logger source packages | runtime `github.com/phuong-tran/coakka-runtime-swift@3.4.1`, logger `github.com/phuong-tran/coakka-logger-swift@1.2.2` |
| NuGet | C# coakka-runtime/logger packages | runtime `CoAkka.Runtime==3.4.1` (`net8.0` minimum; fresh registry consumer verified on .NET 8), logger `CoAkka.Logger==1.2.3` (verified on .NET 8/9/10) |

PyPI superseded versions are yanked, not deleted:
`coakka-v2-connector==1.3.2`, `coakka-v2-connector==1.3.3`, and
`coakka-logger==1.2.1`. Use the current PyPI versions listed above.

Runtime npm packages are published for the sealed package boundary:

| Surface | npm coordinate | Native generation |
| --- | --- | --- |
| Node.js runtime | `coakka-runtime-node@3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| Bun runtime | `coakka-runtime-bun@3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| Electron runtime | `coakka-runtime-electron@3.4.1` | via `coakka-runtime-node@3.4.1` |
| Node.js logger | `coakka-logger-node@1.2.7` | `1.2.1+f50756ebff0d` |
| Bun logger | `coakka-logger-bun@1.2.7` | `1.2.1+f50756ebff0d` |
| Electron logger | `coakka-logger-electron@1.2.7` | via `coakka-logger-node@1.2.7` |

Runtime PyPI package:

| Surface | PyPI coordinate | Native generation |
| --- | --- | --- |
| Python runtime | `coakka-runtime-python==3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |

Logger PyPI package:

| Surface | PyPI coordinate | Logger native generation |
| --- | --- | --- |
| Python logger | `coakka-logger==1.2.2` | `1.2.1+f50756ebff0d` |

NuGet packages:

| Surface | NuGet coordinate | Native generation |
| --- | --- | --- |
| C# runtime | `CoAkka.Runtime==3.4.1` (`net8.0`; fresh registry verification on .NET 8) | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| C# logger | `CoAkka.Logger==1.2.3` (`net8.0`; verified on .NET 8/9/10) | `1.2.1+f50756ebff0d` |

SwiftPM packages:

| Surface | SwiftPM coordinate | Native generation |
| --- | --- | --- |
| Swift runtime | `https://github.com/phuong-tran/coakka-runtime-swift.git`, exact `3.4.1` | `3.4+2af7d7bbff82400ef7a4193ea74e764c67c8e5e8` |
| Swift logger | `https://github.com/phuong-tran/coakka-logger-swift.git`, exact `1.2.2` | `1.2.1+f50756ebff0d` |

See [package-manager-roadmap.md](../../common/package-manager-roadmap.md) for current
package-manager coordinates.

## Compatibility Rule

Treat the native runtime or logger native generation as the compatibility
anchor. Do not mix language or framework artifacts from another generation
unless a release note explicitly declares that combination compatible.

Consumer-facing downloads are listed in
[`artifacts/public-artifacts.tsv`](../../../artifacts/public-artifacts.tsv) and are
verified by checksum before public sample use.

Go 3.4.1 is [released on GitHub](../releases/2026-12-14-go-swift-runtime-3.4.1-github.md) with Core 3.4. It requires the `/v3` import path and C11 cgo; Go 1.22.12 is the floor on four targets, with Go 1.25.5 for native Windows ARM64. Its five native images are included in the module.

Swift 3.4.1 is [released on GitHub](../releases/2026-12-14-go-swift-runtime-3.4.1-github.md) with Core 3.4. It carries all five native images; only Windows ARM64 has preview scope. Supported compiler profiles remain Apple Swift 6.2/macOS and Swift 6.0.3/Linux/Windows x64, with manifest/language floor 6.0.

Maven Runtime, Spring Boot and Quarkus 3.4.1 are [published together](../releases/2026-12-14-jvm-spring-quarkus-runtime-3.4.1-maven-central.md). Plain JVM remains Java 8; framework apps use Java 17. Native Windows ARM64 requires ARM64 JDK11+.

# CoAkka HTTP Runtime Packages

CoAkka HTTP Runtime runs HTTP services and sends outbound requests from C, C++, Go,
Kotlin, Java, Python, Node.js, Bun, C#, Swift and Rust. Each service runs its own instance.
Application handlers use their language API while the native runtime handles
HTTP delivery, limits and shutdown.

[CoAkka Portal](https://coakka.io) · [HTTP documentation](../docs/coakka-http-runtime/README.md) · [Pi 5 benchmark](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/benchmark/README.md) · [Pi 5 replay guide](https://github.com/phuong-tran/coakka-publish/blob/main/docs/pi5-benchmark-quickstart.md) · [GitHub Sponsors](https://github.com/sponsors/phuong-tran) · [Ko-fi](https://ko-fi.com/phuongnamtran)

**[coakka-http-runtime-test](runtime-test/)** — read and run the public C and C++
tests against the SDK you install. See how the tests check that requests
stay with the right service, resources are released, and failures are handled.

[Run your first HTTP request](../docs/coakka-http-runtime/getting-started.md) ·
[2.5.1 upgrades and checksums](docs/release-2.5.1.md) ·
[C and C++ SDK 2.5.0](native/README.md) ·
[Package licensing guide](../docs/common/package-licensing.md)

<a id="new-c-and-swift-231"></a>

## C# and Swift protocol exercises

| Language | Package and first request | Protocol exercises |
| --- | --- | --- |
| C# (.NET 8 or later) | [CoAkka.Http.Runtime on NuGet](csharp/README.md) | [Standalone and MultiProtocol](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#c) |
| Swift (Swift 6.0 or later) | [SwiftPM package and GitHub Release](swift/README.md) | [Standalone and MultiProtocol](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#swift) |

Both packages include the native libraries for the supported platforms.
Run HTTP/1.1, HTTP/2 or HTTP/3 separately, or serve all 3 on one TLS port.

## Rust 2.5.2 on crates.io

[Run the Rust server](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/rust/registry-basic) using the [bundled native library](../docs/coakka-http-runtime/releases/2026-12-27-crates-io-coakka-http-runtime-rust-2.5.2.md#first-run).
Run `cargo run --locked` in the example project. Cargo selects the platform library.

## Node.js and Bun 2.5.1 on npm

Node.js and Bun 2.5.1 are available with Core SDK 2.5.0 and ABI 10.

```sh
npm install coakka-http-runtime-node@2.5.1
bun add coakka-http-runtime-bun@2.5.1
```

[Node.js and Bun guide](javascript/README.md)

## Python 2.5.1 on PyPI

Python 2.5.1 is available with Core SDK 2.5.0 and ABI 10.
Install `coakka-http-runtime-python==2.5.1`.
[Python guide](python/README.md)

## Go 2.5.1 on GitHub

The Go module and five native SDK 2.5.0 archives are available in
[GitHub Release v2.5.1](https://github.com/phuong-tran/coakka-http-runtime-go/releases/tag/v2.5.1).

```sh
go get github.com/phuong-tran/coakka-http-runtime-go/v2@v2.5.1
```

[Installation and MultiProtocol example](go/README.md) ·
[Changelog](go/CHANGELOG.md)

## Java and Kotlin 2.5.1 on Maven Central

Use `io.github.phuong-tran.coakka:coakka-http-runtime-jvm:2.5.1`
and the matching platform's native ZIP classifier.
[JVM guide](jvm/README.md) · [Changelog](jvm/CHANGELOG.md)

## C# 2.5.1 on NuGet

```sh
dotnet add package CoAkka.Http.Runtime --version 2.5.1
```

The package targets .NET 8 and includes all 5 native targets.
[C# guide and MultiProtocol example](csharp/README.md) · [Changelog](csharp/CHANGELOG.md)

## Swift 2.5.1 on GitHub

```swift
.package(url: "https://github.com/phuong-tran/coakka-http-runtime-swift.git", exact: "2.5.1")
```

[GitHub Release and checksums](https://github.com/phuong-tran/coakka-http-runtime-swift/releases/tag/v2.5.1) ·
[Swift guide and complete examples](swift/README.md)

## Previous coordinated release: connector 2.2.1 and Core SDK 2.2.0

[Release notes](docs/release-2.2.1.md) · [Native SDK downloads and SHA-256 checksums](https://github.com/phuong-tran/coakka-http-runtime-go/releases/tag/v2.2.1) · [Run a 2.2.1 example](https://github.com/phuong-tran/coakka-samples/blob/96f5ebc80cc8cb0f7aecfe36d76aaf1ff76b7d26/coakka-http-runtime/protocol-listeners/README.md)

| Host | Package |
| --- | --- |
| Node.js | [`coakka-http-runtime-node`](https://www.npmjs.com/package/coakka-http-runtime-node/v/2.2.1) |
| Bun | [`coakka-http-runtime-bun`](https://www.npmjs.com/package/coakka-http-runtime-bun/v/2.2.1) |
| Python | [`coakka-http-runtime-python`](https://pypi.org/project/coakka-http-runtime-python/2.2.1/) |
| Java / Kotlin | [`io.github.phuong-tran.coakka:coakka-http-runtime-jvm:2.2.1`](https://central.sonatype.com/artifact/io.github.phuong-tran.coakka/coakka-http-runtime-jvm/2.2.1) |
| Go | [`github.com/phuong-tran/coakka-http-runtime-go/v2@v2.2.1`](https://github.com/phuong-tran/coakka-http-runtime-go/releases/tag/v2.2.1) |

<a id="version-201"></a>

## Previous release: 2.0.1

<a name="version-201"></a>
[2.0.1 registry examples](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/registry-basic/README.md) · [2.0.1 native SDK downloads and checksums](native/releases/2.0.1/)

| Host | HTTP Runtime 2.0.1 |
| --- | --- |
| Node.js | [`coakka-http-runtime-node`](https://www.npmjs.com/package/coakka-http-runtime-node/v/2.0.1) |
| Bun | [`coakka-http-runtime-bun`](https://www.npmjs.com/package/coakka-http-runtime-bun/v/2.0.1) |
| Python | [`coakka-http-runtime-python`](https://pypi.org/project/coakka-http-runtime-python/2.0.1/) |
| JVM | [`io.github.phuong-tran.coakka:coakka-http-runtime-jvm:2.0.1`](https://central.sonatype.com/artifact/io.github.phuong-tran.coakka/coakka-http-runtime-jvm/2.0.1) |
| Go | [`github.com/phuong-tran/coakka-http-runtime-go/v2@v2.0.1`](https://github.com/phuong-tran/coakka-http-runtime-go/releases/tag/v2.0.1) |

Read `2.0.1` as Core generation `2.0` and connector revision `1`. A connector fix advances its own last number and keeps the same native SDK. A Core update changes the first two numbers, and each connector starts again at revision `1` when it adopts that Core. [Versions and SDK compatibility](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/docs/versions.md).

<a id="connector-231"></a>

## Connectors on Core 2.5

Rust 2.5.2 and the Go, Node.js, Bun, Python, Java/Kotlin, C# and Swift 2.5.1
connectors use SDK 2.5.0 and ABI 10. The [Pi 5 benchmark](benchmark/README.md)
covers these connectors and the native C and C++ services. The
[Rust comparison](benchmark/rust-full-runs-rpi5.md) uses explicit `CpuPolicy::AUTO`.
See the [release notes](docs/release-2.5.1.md),
[the protocol examples](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/multi.md) and
[how to read the version](docs/versions.md).

## CoAkka HTTP Runtime Inspect

Inspect can browse a service’s published routes, try requests and export
OpenAPI. Its packages target macOS ARM64 and Linux ARM64. The service must
enable inspection before the companion can connect.
[Inspect 2.5.0 downloads and checksums](inspect/README.md) · [Try the Node.js 2.5.1 service](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/inspect/README.md) · [Integration status](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/inspect/metadata-and-openapi.md#current-package-integration)

## Archived 1.0.0 feature packages

<a name="download-version-100"></a>
These checksum-pinned archives support the corresponding historical samples.
Use the headers and libraries that match the sample you are building.

| Language | Package directory | First example |
| --- | --- | --- |
| C / C++ | [Native archives](native/candidates/2026-10-08-r3/) | [C](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/c) / [C++](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/cpp) |
| Go | [Go archives](go/candidates/2026-10-08-r3/) | [Go service](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/go) |
| Kotlin / Java | [JVM archives](jvm/candidates/2026-10-08-r3/) | [JVM service](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/kotlin) |
| Node.js / Bun / TypeScript | [Shared JavaScript archives](javascript/candidates/2026-10-08-r3/) | [TypeScript service](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/typescript) |
| Python | [Python archives](python/candidates/2026-10-08-r3/) | [Python service](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/python) |

Each language directory contains five platform archives and `SHA256SUMS`.
Check the selected archive against that directory's checksums. The sample's
language guide explains prerequisites and loading; no private checkout is needed.

The [optional Inspect application](inspect/README.md) is distributed separately
for macOS ARM64 and Linux ARM64.

## After the first request

Use the [HTTP documentation](../docs/coakka-http-runtime/README.md) for feature
guides, configuration, deployment and observation. Read the
[product introduction](../docs/coakka-http-runtime/explanation/introduction.md)
for why the shared HTTP contract exists and the language cost tradeoffs.

[Choose another product](../README.md).

[Release 2.2.1 and its changelog](docs/release-2.2.1.md) describe Core SDK 2.2.0 and the matching connectors.

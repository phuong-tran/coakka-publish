# CoAkka Publish

Find released packages, native SDKs, checksums and installation guides for
CoAkka Runtime, HTTP Runtime and Logger.

**Official Rust support** is available on crates.io for
[CoAkka HTTP Runtime 2.5.2](https://crates.io/crates/coakka-http-runtime-rust/2.5.2)
and [CoAkka Runtime 3.4.2](https://crates.io/crates/coakka-runtime-rust/3.4.2).
Cargo installs the matching native library for your target.
The [Tauri 3.4.2 adapter](https://crates.io/crates/coakka-runtime-tauri/3.4.2)
uses the same Runtime connector. See the [HTTP](docs/coakka-http-runtime/releases/2026-12-27-crates-io-coakka-http-runtime-rust-2.5.2.md),
[Runtime](docs/coakka-runtime/releases/2026-12-27-crates-io-coakka-runtime-rust-3.4.2.md)
and [Tauri](docs/coakka-runtime/releases/2026-12-27-crates-io-coakka-runtime-tauri-3.4.2.md)
release records for installation steps and checksums.

[Using an AI assistant?](docs/common/ai-assistants.md) Choose the right package,
start from a runnable example and check the result. Try the Stock API in
[Swift](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-swift/README.md),
[Bun](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-bun/README.md),
[Rust](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-rust/README.md),
[C and C++](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-native/README.md),
[Go](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-go/README.md),
[Java](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-java/README.md),
[Kotlin](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-kotlin/README.md),
[C#](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-csharp/README.md),
[Python](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-python/README.md) or
[Node.js](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-node/README.md)
to use HTTP Runtime, Runtime and Logger in one process.
[Compare all eleven hosts](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-python/README.md#compare-all-eleven-hosts)
or [choose a desktop, Android or framework integration](docs/common/host-integrations.md).

**Raspberry Pi 5 benchmarks** · **[CoAkka Runtime](coakka-runtime/benchmark/README.md)** · **[CoAkka HTTP Runtime](coakka-http-runtime/benchmark/README.md)** · **[Run your first benchmark](docs/pi5-benchmark-quickstart.md)**

## Choose your product

| I need… | First steps | Package catalog |
| --- | --- | --- |
| Send requests and replies between processes or languages | [Runtime in my language](docs/coakka-runtime/getting-started.md) | [Runtime packages](coakka-runtime/README.md) |
| An HTTP API, web frontend or streaming endpoint | [Run a first HTTP request](docs/coakka-http-runtime/getting-started.md) | [HTTP packages and native downloads](coakka-http-runtime/README.md) |
| Application logging and visible pressure | [Logger in my language](docs/coakka-logger/README.md#start-with-one-consumer) | [Logger packages](coakka-logger/README.md) |

To see a request and reply before choosing an integration, run the
[Samples quickstart](https://github.com/phuong-tran/coakka-samples#try-one-runtime-request).

<p align="center"><img src="docs/common/assets/brand/coakka-logo.png" alt="CoAkka" width="480"></p>

[CoAkka Portal](https://coakka.io) · [Documentation](docs/README.md) · [Current packages](docs/common/current-packages.md) · [Product layout and legacy locations](docs/common/product-layout.md)

**Contents**

[Choose a product](#choose-your-product) · [CoAkka Runtime](#coakka-runtime-languages-frameworks-and-app-hosts) · **[CoAkka HTTP Runtime](#coakka-http-runtime-shared-http-familiar-languages)** · [HTTP Inspect](#coakka-http-runtime-inspect) · [Runtime addons](#coakka-runtime-addons) · [Runtime Client / Inspect](#coakka-runtime-client-and-inspect) · [Node–Python demo](#try-the-nodepython-web-demo)

**Shared native cores. Familiar APIs across languages.**

CoAkka is a **polyglot, cross-platform ecosystem** built on shared native cores.
**CoAkka Runtime** is a **native-backed distributed runtime for
application-owned work**: for example, a Node.js checkout asking Python to
calculate a price. Your application keeps its handlers, business rules and data;
Runtime carries the request and reply across languages, processes and hosts.

Use **HTTP Runtime** to serve browser frontends and APIs, stream data or make
outbound HTTP requests. Use **Logger** for logging with bounded storage. Each
product can be adopted independently and has its own packages and versions.

**[Find a package by product and language](docs/common/current-packages.md)** ·
[Run a first example in Samples](https://github.com/phuong-tran/coakka-samples#choose-what-you-want-to-build)

<a id="new-in-coakka-http-runtime-c-and-swift"></a>

## CoAkka HTTP Runtime protocol examples for C# and Swift

**C# 2.5.1** uses .NET 8 or later. **Swift 2.5.1** uses Swift 6.0 or later.
Both packages can serve HTTP/1.1, HTTP/2 and HTTP/3 on a shared TLS port.

| Language | Install and send a first request | Run the protocol examples |
| --- | --- | --- |
| C# | [CoAkka.Http.Runtime on NuGet](coakka-http-runtime/csharp/README.md) | [C# standalone and MultiProtocol](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#c) |
| Swift | [coakka-http-runtime-swift with SwiftPM](coakka-http-runtime/swift/README.md) | [Swift standalone and MultiProtocol](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#swift) |

[All HTTP Runtime packages](coakka-http-runtime/README.md) ·
[What changed in 2.5.1](coakka-http-runtime/docs/release-2.5.1.md)

## Native SDK downloads

- [CoAkka Runtime Core 3.4](coakka-runtime/native/README.md) and
  [Runtime Test](coakka-runtime/coakka-runtime-test/README.md)
- [Standalone HTTP examples on SDK 2.3.0](coakka-http-runtime/native/README.md) and [HTTP Runtime Test on SDK 2.5.0](coakka-http-runtime/runtime-test/README.md)
- [Product layout and legacy locations](docs/common/product-layout.md)

## Try the Node–Python web demo

Build a basket in your browser. Node.js sends it to a separate Python process,
which returns item prices, shipping and the total through CoAkka Runtime.

**[Run the demo and read the walkthrough](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/order-quote-node-python/README.md)** · Runtime connectors for Node.js and Python **3.4.1** · Two terminals, no Docker required.

[![Node–Python demo: change the basket and receive an updated quote from Python.](docs/coakka-runtime/assets/node-python-order-quote-demo.gif)](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/order-quote-node-python/README.md)

Change the quantities, request a quote and see Python return the updated total.
[View a still screenshot](docs/coakka-runtime/assets/node-python-order-quote-web.png).

## CoAkka Runtime: languages, frameworks and app hosts

CoAkka Runtime brings application-owned work to backend, desktop and device
applications through three complementary lanes:

### Message-Lane, File-Lane and Stream-Lane

| What your application needs | Runtime lane | Learn more |
| --- | --- | --- |
| Send commands, ask for results or publish events | **Message-Lane** | [Requests, replies and routing](docs/coakka-runtime/explanation/runtime-message-and-routing-model.md) |
| Move a stable file that already exists on the sending host | **File-Lane** | [File transfer](docs/coakka-runtime/guides/runtime-file-transfer.md) |
| Send live frames as they are produced, such as camera, audio or telemetry | **Stream-Lane** | [Streaming](docs/coakka-runtime/guides/runtime-streaming.md) |

Choose the integration that matches your code:

| Application language or host | Start here |
| --- | --- |
| JavaScript / TypeScript on Node.js and Bun; Python; Java and Kotlin; C#; Go; Swift | [Language-first Runtime examples](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/README.md#first-run-choose-your-language) |
| Spring Boot and Quarkus | [Framework customer applications](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/customer-crud/framework-registry/README.md) |
| Electron desktop app and Tauri command | [Electron](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/electron/registry-basic/README.md) · [Tauri](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/tauri/registry-basic/README.md) |
| Rust | [Runtime 3.4.2 on crates.io](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/rust/registry-basic) |
| C / C++, Zig, Android and Mojo | [Source/archive guides and previews](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/README.md#other-languages-and-evaluations) |

Cargo installs the matching Core 3.4 library for Rust and Tauri.
C/C++ and Zig have versioned source or SDK guides. Android and Mojo are previews.

### Core and connector versions

Read a connector version such as `3.1.1` as Core generation `3.1`
and connector revision `1`, the connector's first release on that Core.
A connector fix can advance its own revision to `3.1.2` while using the
same Core SDK and native checksums. When the connector adopts Core `3.2`,
its first release on that generation is `3.2.1`.

On npm, Node.js, Bun and Electron `3.4.1` use Core 3.4. Electron installs
`coakka-runtime-node@3.4.1` as its exact dependency. See the [npm release record](docs/coakka-runtime/releases/2026-12-14-npm-node-bun-electron-runtime-3.4.1.md)
and [current package versions](docs/common/current-packages.md).

Go and Swift use Core 3.4 at connector revision 3.4.1. Use the
[`github.com/phuong-tran/coakka-runtime-go/v3@v3.4.1`](https://github.com/phuong-tran/coakka-runtime-go/releases/tag/v3.4.1)
module or select [SwiftPM exact version 3.4.1](package-manager/swiftpm/README.md#coakka-runtime).
See the [release and first-run links](docs/coakka-runtime/releases/2026-12-14-go-swift-runtime-3.4.1-github.md).

## CoAkka Runtime addons

**Artifact Source Addons** acquire and verify an exact model file from
**S3/MinIO**, **Hugging Face Hub**
or another provider, then deliver it through **File-Lane**. Already have a stable
local file? Use File-Lane directly.

**Native C is the maintained addon interface.** Use the catalog for package
requirements and the provider example for the Runtime version it actually
runs. The [Runtime 3.0.0 compatibility results](docs/coakka-runtime/guides/native-addons-runtime3.md)
document a separate verification on that release.

[Understand the workflow](docs/coakka-runtime/guides/runtime-addons.md) ·
[Choose a provider example](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/addons/README.md) ·
[Package and compatibility catalog](coakka-runtime/addons/README.md).

## CoAkka Runtime Client and Inspect

Try requests before writing another application, or inspect a request during
integration. Product names and released commands are listed separately:

| Product | Released command | Use it for |
| --- | --- | --- |
| [CoAkka Runtime Client](docs/coakka-runtime/operations/coakka-runtime-client.md) | `coakka-client` | Send requests from a terminal or script and inspect the result. |
| [CoAkka Runtime Inspect](docs/coakka-runtime/operations/coakka-runtime-inspect.md) | `coakka-runtime-inspect` | Explore Runtime facts and try request/reply in a browser. |

Each guide records the tool's version, connection setup and inspection scope.

## CoAkka HTTP Runtime: shared HTTP, familiar languages

**CoAkka HTTP Runtime** (`coakka-http-runtime`) provides a shared native HTTP
server and client. One service can deliver a browser frontend, run API handlers
in your chosen language and call other HTTP services.

- **Web frontends.** Serve built React, Vue, Svelte or other frontend assets
  alongside your API. Static mounts support index files, cache headers and
  single-page app (SPA) fallback. Explicit API routes take precedence over the
  fallback. [Serve frontend and backend](docs/coakka-http-runtime/explanation/frontend-and-backend.md)
- **APIs and file transfers.** Route by method and path, accept buffered or
  streamed bodies, handle bounded uploads, and serve files with cache validators
  and byte ranges. [File delivery examples](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/file-delivery.md)
- **Streaming and realtime.** Stream response bodies, push browser updates
  with Server-Sent Events (SSE), or exchange messages over WebSocket.
  [Feature and example index](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md)
- **Protocols and security.** Run standalone HTTP/1.1, HTTP/2 or HTTP/3
  listeners, or use MultiProtocol on one TLS port for buffered requests and
  responses. Use a standalone listener for streaming, SSE and WebSocket.
  TLS and mTLS options depend on the listener and package.
  [Listener examples](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md)
- **Outbound HTTP.** Call other HTTP services with bounded capacity,
  deadlines, cancellation and TLS/mTLS where supported.
  [Client scope and roadmap](docs/coakka-http-runtime/explanation/introduction.md#outbound-http)
- **Operations.** Inspect health and liveness, enable bounded monitoring,
  replace handlers or publish route updates, and drain work on shutdown.
  [Capability matrix](docs/coakka-http-runtime/reference/capabilities.md)

Language packages share HTTP behavior and fixes while handlers stay in your
language. An HTTP handler can ask CoAkka Runtime to perform named work; each
product can also be used independently.

**HTTP Runtime 2.5.1** is available for Node.js and Bun on npm, Python
on PyPI, Go through the `/v2` module, Java and Kotlin through Maven Central,
C# on NuGet and Swift through SwiftPM. Cargo installs [Rust 2.5.2 on crates.io](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/rust/registry-basic).

The first two numbers identify the Core generation. The last number
identifies the connector revision. Version 2.5.1 is revision 1 on Core 2.5.
See [how to read HTTP Runtime versions](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/docs/versions.md)
and [run your first HTTP request](docs/coakka-http-runtime/getting-started.md).

### CoAkka HTTP Runtime Inspect

**Swagger-like exploration: browse routes, try HTTP requests and export
OpenAPI 3.0.3.** Inspect has its own browser UI and works with a service that
explicitly enables inspection.

Current Inspect archives cover **macOS ARM64** and **Linux ARM64**.
The Node.js example below declares route metadata and exports it as OpenAPI.

[Try Inspect with a local service](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/inspect/README.md) · [Inspect packages](coakka-http-runtime/inspect/README.md) · [Explore route metadata and OpenAPI](docs/coakka-http-runtime/inspect/metadata-and-openapi.md).

## Trying CoAkka for the first time?

Use [Samples](https://github.com/phuong-tran/coakka-samples) to run a small
application in your language. Follow its complete prerequisites, command and
expected result. The normal Runtime connector package supplies its required
Runtime components.

The [package ledger](docs/common/current-packages.md) records exact released
coordinates. [New to CoAkka](docs/common/new-to-coakka.md) explains which product
fits your application.

## Downloading an archive or checking a release?

Choose the version and platform in the product catalog, then follow its
manifest, checksum and platform-evidence instructions. [Product layout](docs/common/product-layout.md)
explains the stable download paths and rolling docs. Each product has its own
version and release; local evaluations are labeled separately.

[All documentation](docs/README.md) ·
[Runtime platform requirements](docs/coakka-runtime/reference/runtime-package-platform-evidence.md) ·
[Artifact contract](docs/common/public-artifact-contract.md) ·
[Support](SUPPORT.md) · [Changelog](CHANGELOG.md)

## Support and contact

For packages, downloads and installation help, email [support@coakka.io](mailto:support@coakka.io).
For general inquiries or partnerships, email [contact@coakka.io](mailto:contact@coakka.io).
See [Contact and support](docs/common/contact-and-support.md) for issue trackers
and private reporting.

# coakka-http-runtime-swift

![CoAkka](https://raw.githubusercontent.com/phuong-tran/coakka-samples/a539dfcd7dc8d93c5b1c61b1324899af13d47ca6/docs/common/assets/brand/coakka-logo.png)

**Your work. Your language. Connected.**

CoAkka HTTP Runtime is a native-backed HTTP server and client for Swift in the polyglot CoAkka ecosystem. Its cross-platform Core uses bounded admission to limit how much work it accepts under load.

[CoAkka Portal](https://coakka.io) · [Benchmarks](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/benchmark/README.md) · [Pi 5 replay guide](https://github.com/phuong-tran/coakka-publish/blob/main/docs/pi5-benchmark-quickstart.md)

[CoAkka Runtime](https://github.com/phuong-tran/coakka-publish/tree/main/coakka-runtime) connects named application handlers across languages and processes for requests, replies and events.
[CoAkka Logger](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-logger/README.md) provides bounded application logging with explicit acceptance and delivery outcomes.

## Contents

- [Overview](#overview)
- [Install and quickstart](#install-and-quickstart)
- [Compatibility and versions](#compatibility-and-versions)
- [Upgrade or migrate](#upgrade-or-migrate)
- [Features and guides](#features-and-guides)
  - [Listener and protocol selection](#listener-and-protocol-selection)
  - [Handler swap and route updates](#handler-swap-and-route-updates)
- [Deployment](#deployment)
- [Samples, benchmarks and support](#samples-benchmarks-and-support)
- [Sponsorship](#sponsorship)
- [License](#license)

## Overview

CoAkka HTTP Runtime is an embeddable HTTP server and client. Serve a frontend
and an HTTP API, deliver files, stream requests or responses, push updates
using Server-Sent Events or WebSocket, and call upstream HTTP services. Your
application defines the handlers. The shared native Core owns HTTP I/O,
route matching, bounded admission and connection lifecycle.

CoAkka is a polyglot ecosystem. For example, HTTP Runtime can deliver an
order page and expose `POST /orders`. The handler can ask a pricing worker
through CoAkka Runtime and record the outcome with CoAkka Logger. Each
product can run on its own. [Ecosystem overview](https://github.com/phuong-tran/coakka-publish/blob/main/docs/common/ecosystem-overview.md) ·
[Serve a frontend and backend](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/explanation/frontend-and-backend.md)

## Install and quickstart

### Install 2.5.1

Use [Swift 6.0 or a compatible newer toolchain](https://www.swift.org/install/).
The package can be consumed with Swift Package Manager (SwiftPM) on the
following hosts. Install the platform tools listed by Swift before building
a native application, including the Windows C/C++ build tools when applicable.

| Platform | Architecture | Notes |
| --- | --- | --- |
| macOS | ARM64 | macOS 14 or newer |
| Linux | x86-64 and ARM64 | glibc 2.28 or newer |
| Windows | x64 and ARM64 | Use a toolchain for the application architecture |

Use the exact `2.5.1` package version. The
[GitHub Releases page](https://github.com/phuong-tran/coakka-http-runtime-swift/releases)
provides release notes, package archives and `SHA256SUMS`.
SwiftPM resolves the versioned Git tag; it does not need a separate Core
SDK download. The package includes the native libraries for all 5 targets.
WSL2 uses the Linux files for the application architecture.

The Linux requirement above describes the native Core libraries. Use an OS
supported by the selected Swift toolchain and runtime; this package does
not bundle the Swift runtime.

Create a directory for the example. In it, save this as `Package.swift`.

```swift
// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "HelloServer",
    platforms: [.macOS(.v14)],
    dependencies: [
        .package(
            url: "https://github.com/phuong-tran/coakka-http-runtime-swift.git",
            exact: "2.5.1"
        ),
    ],
    targets: [
        .executableTarget(
            name: "HelloServer",
            dependencies: [
                .product(name: "CoAkkaHttp", package: "coakka-http-runtime-swift"),
            ]
        ),
    ]
)
```

The SwiftPM package is `coakka-http-runtime-swift`. Import `CoAkkaHttp` in
the target that uses it.

### First request

Save this as `Sources/HelloServer/main.swift`. It serves one `GET /hello`
request, then drains and stops. It exits if no request arrives within 30
seconds.

```swift
import CoAkkaHttp

enum ServerError: Error {
    case requestTimedOut
    case responseRefused(CoreStatus)
    case drainIncomplete(DrainState, CoreStatus)
}

func serve() throws {
    let helloBinding: UInt64 = 1
    let listener = HttpListener.standalone(protocol: .http11, address: "127.0.0.1", port: 8080)
    let route = HttpRoute(routeID: 1, bindingID: helloBinding, method: "GET", pattern: "/hello")
    let service = try HttpService(listener: listener, routes: [route])
    defer { try? service.close() }

    try service.start()
    print("Listening on http://127.0.0.1:\(try service.port)/hello")

    let body = Array("hello".utf8)
    let headers = [HttpField("content-type", "text/plain; charset=utf-8")]
    let deadline = ContinuousClock.now + .seconds(30)
    while ContinuousClock.now < deadline {
        guard let request = try service.take(timeoutMilliseconds: 250),
              request.kind == .request, request.bindingID == helloBinding else {
            continue
        }

        let status = try service.respond(to: request.exchange, status: 200, body: body, headers: headers)
        if status == .staleExchange {
            continue
        }
        guard status == .ok else {
            throw ServerError.responseRefused(status)
        }

        try service.beginDrain()
        let drain = try service.waitDrained(timeoutMilliseconds: 5000)
        try service.stop()
        guard drain.state == .complete else {
            throw ServerError.drainIncomplete(drain.state, drain.status)
        }
        try service.close()
        return
    }

    throw ServerError.requestTimedOut
}

try serve()
```

On macOS run `swift run HelloServer`. On Linux or Windows, follow
[Build and run on Linux and Windows](#build-and-run-on-linux-and-windows).
When the server prints the listening address, run the following from a
second terminal.

```sh
curl --include --max-time 10 http://127.0.0.1:8080/hello
```

Expect `HTTP/1.1 200` and the body `hello`. Use `curl.exe` in Windows
PowerShell.

Use one `take(timeoutMilliseconds:)` reader per service. Respond with the
exchange from its request event. On the successful path `close()` reports
cleanup failures. The `defer` block covers early exits.

#### Build and run on Linux and Windows

On Debian or Ubuntu, install the linker with `sudo apt-get install lld`.
From the directory containing `Package.swift`, build with
`swift build -Xswiftc -use-ld=lld` on Linux. On Windows,
run `swift build` from a shell configured for the Swift toolchain. Locate
the executable directory with `swift build --show-bin-path`.

Copy the two libraries from the matching directory in the resolved package
checkout (`.build/checkouts/coakka-http-runtime-swift` by default) into the
executable directory.

| Host | Directory in the checkout | Files |
| --- | --- | --- |
| Linux x86-64 | `Native/linux-x64/` | `libcoakka_http_host.so.1` and `libcoakka_http_managed_host.so` |
| Linux ARM64 | `Native/linux-arm64/` | `libcoakka_http_host.so.1` and `libcoakka_http_managed_host.so` |
| Windows x64 | `Native/win-x64/` | `coakka_http_host.dll` and `coakka_http_managed_host.dll` |
| Windows ARM64 | `Native/win-arm64/` | `coakka_http_host.dll` and `coakka_http_managed_host.dll` |

On Linux run `HelloServer` from the output directory with
`LD_LIBRARY_PATH="$PWD${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" ./HelloServer`.
On Windows keep the built `CoAkkaHttp.dll` beside `HelloServer.exe` with
the Swift runtime on `PATH`, then run `.\HelloServer.exe`. Use the Linux
instructions when building inside WSL2.

## Compatibility and versions

### Read the version

In `2.5.1`, `2.5` identifies the Core generation and the final `1`
identifies the first Swift revision for that generation. This release
bundles SDK `2.5.0` with C ABI 10.
[Version and SDK compatibility](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/docs/versions.md)

Use Swift 6.0 or a compatible later toolchain. See the [install table](#install-251) for the five supported native targets.

## Upgrade or migrate

Update the exact SwiftPM version to `2.5.1` and run `swift package resolve`.
Keep the `CoAkkaHttp` product and import. Rebuild the application and run
its protocol smoke tests. [Swift changelog](https://github.com/phuong-tran/coakka-http-runtime-swift/blob/HEAD/CHANGELOG.md)

## Features and guides

| Goal | Start here |
| --- | --- |
| Serve APIs, static assets, SPA fallback and confined downloads | [Frontend and backend](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/explanation/frontend-and-backend.md) · [File delivery](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/file-delivery.md) |
| Send upstream HTTP requests with deadlines and cancellation | [Feature samples and coverage](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md#what-you-can-use-in-231) |
| Use bounded admission, streaming and trailers, SSE or WebSocket | [Feature samples](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md#feature-matrix) · [Operations](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/operations.md) |
| Configure TLS/mTLS and handle credential changes | [TLS and mTLS](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/tls-and-mtls.md) |
| Observe health, accepted settings and bounded monitor data | [Monitoring](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/observability-and-monitoring.md) |

### Listener and protocol selection

Use Standalone for one HTTP version. Use MultiProtocol for buffered
HTTP/1.1, HTTP/2 and HTTP/3 request/reply on one TLS port. MultiProtocol uses
TCP and UDP. Select a compatible standalone profile for streaming, SSE,
WebSocket, mTLS or live credential reload.
[Protocol selection and wire checks](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md)

### Handler swap and route updates

Use `BufferedHandler.swapHandler` for application dispatch and `rebindHandler` for a supported standalone route. A request finishes with the handler
selected for its dispatch. Later dispatch follows the accepted replacement.
The listener, app host and selected profile determine the available controls.
[Handler swap and hot reload](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/guides/handler-swap-and-hot-reload.md)

### Configure a service and inspect its state

Use `HttpService.inspectRuntime()` before creating a service to check
runtime support. A running service reports its actual selection through
`readServiceInfo()`. Pass startup limits to the initializer and use
`readLimits()` to read the values accepted by Core.

```swift
import CoAkkaHttp

var limits = HttpLimits()
limits.maxRequestBodyBytes = 1_048_576
limits.maxResponseBodyBytes = 2_097_152
let service = try HttpService(
    listener: .standalone(address: "127.0.0.1"),
    routes: [HttpRoute(routeID: 1, bindingID: 1, method: "GET", pattern: "/hello")],
    limits: limits,
    options: ServiceOptions(compression: CompressionOptions())
)
let accepted = try service.readLimits()
print(accepted.maxResponseBodyBytes)
try service.close()
```

This standalone example prints `2097152`. Omit compression to leave
gzip off. `connectionTimeoutBatchSize` counts connections checked in one
timeout batch. Leave it at zero for Core to select a value. Changing
limits, compression or inspection settings requires a new service.

Monitoring is off by default. Use `MonitorOptions` at startup to reserve
event capacity and optional signal support. Read `readMonitorConfig()`
and pass its generation to `applyMonitorPolicy(expectedGeneration:policy:)`.
Check the effective policy in the outcome. Read bounded pages with
`readMonitorEvents(afterSequence:maximumEvents:)` and check the oldest
sequence for overwritten events. A signal wakes one waiter per service.
`readHealth()` returns a snapshot. `probeLiveness(timeoutMilliseconds:)`
asks Core to acknowledge a probe.

For standalone route updates, use `readRoutes()` and pass the returned
identity to `publishRoutes(activationID:expected:routes:)`. Check the
publication result and request retirement separately. Application
callbacks and sessions have independent lifetimes. Use one reader per
request, monitor and outbound stream. `close()` interrupts waiting readers
and waits for them to release their borrowed data before releasing Core.

### Choose an HTTP version

| Version | When to use it | Transport |
| --- | --- | --- |
| [HTTP/1.1](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http1.md) | A simple first request or a TCP client using HTTP/1.1 | TCP, with optional TLS |
| [HTTP/2](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http2.md) | Concurrent streams on one HTTPS connection | TCP with TLS |
| [HTTP/3](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http3.md) | Concurrent streams over QUIC when clients can reach the UDP port | UDP with TLS |

For one HTTPS protocol, use `HttpListener.standalone` with `.http2`
or `.http3` and pass a `TlsOptions` value. The complete sample project
runs `http1`, `http2`, `http3` and `multi` modes. [Swift protocol samples](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/protocol-listeners/swift)

#### Serve all 3 protocols on one port

[Generate the local TLS files](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md#prepare-local-tls-files) next to your project. The certificate and
private key configure the listener. The client uses `ca.pem` to verify it.
Replace `Sources/HelloServer/main.swift` with this complete example. The
same program can run a standalone listener by changing its command-line
mode.

```swift
import CoAkkaHttp
import Foundation

enum SampleError: Error {
    case usage(String)
    case responseRefused(CoreStatus)
    case drainFailed(DrainState, CoreStatus)
}

let args = Array(CommandLine.arguments.dropFirst())
guard let mode = args.first, ["http1", "http2", "http3", "multi"].contains(mode),
      args.count == (mode == "http1" ? 1 : 2) else {
    throw SampleError.usage("Usage: Server http1 | Server <http2|http3|multi> <certificate-directory>")
}

let address = "127.0.0.1"
let port: UInt16 = mode == "http1" ? 8080 : 8443
let listener: HttpListener
if mode == "http1" {
    listener = .standalone(protocol: .http11, address: address, port: port)
} else {
    let certificates = URL(fileURLWithPath: args[1], isDirectory: true)
    let tls = TlsOptions(
        credentialID: "sample", generation: 1,
        certificateChainFile: certificates.appendingPathComponent("server.pem").path,
        privateKeyFile: certificates.appendingPathComponent("server.key").path)
    switch mode {
    case "multi": listener = .multiProtocolListener(tls: tls, address: address, port: port)
    case "http2": listener = .standalone(protocol: .http2, address: address, port: port, tls: tls)
    default: listener = .standalone(protocol: .http3, address: address, port: port, tls: tls)
    }
}

let helloBinding: UInt64 = 1
let route = HttpRoute(routeID: 1, bindingID: helloBinding, method: "GET", pattern: "/hello")
let service = try HttpService(listener: listener, routes: [route])
defer { try? service.close() }
try service.start()
let scheme = mode == "http1" ? "http" : "https"
print("Listening on \(scheme)://\(address):\(try service.port)/hello")

var remaining = mode == "multi" ? 3 : 1
let body = Array("hello".utf8)
let headers = [HttpField("content-type", "text/plain; charset=utf-8")]
while remaining > 0 {
    guard let request = try service.take(timeoutMilliseconds: 250),
          request.kind == .request, request.bindingID == helloBinding else { continue }

    let status = try service.respond(to: request.exchange, status: 200, body: body, headers: headers)
    if status == .staleExchange { continue }
    guard status == .ok else { throw SampleError.responseRefused(status) }
    remaining -= 1
}

try service.beginDrain()
let drain = try service.waitDrained(timeoutMilliseconds: 5000)
try service.stop()
print("Drain: \(drain.state) (\(drain.status))")
guard drain.state == .complete else { throw SampleError.drainFailed(drain.state, drain.status) }
try service.close()
```

From the project directory on macOS, run
`swift run HelloServer multi ./http-test-tls`. On Linux or Windows, use
the executable built above with the same arguments.
[Verify all 3 versions with curl](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/multi.md) from another terminal. The application serves `hello` at
`https://127.0.0.1:8443/hello`. The three requests should report
`200 1.1`, `200 2` and `200 3`. After the third response, the example begins
drain and reports whether it completed.

Run one listener mode at a time. For remote clients, allow both TCP and
UDP on port 8443. Use a supported standalone listener for streaming, SSE,
WebSockets, mTLS or TLS rotation.

### Build on the example

| Task | Swift API |
| --- | --- |
| Read path and query parameters, headers and a buffered body | `RequestEvent.pathParameters`, `queryParameters`, `headers` and `body` |
| Receive a streaming upload | Set `HttpRoute.bodyMode` to `.streaming` and handle the DATA, trailers and end events from `take` |
| Stream a response | `startResponseStream`, `writeResponseStream` and `finishResponseStream` |
| Push server events | Start with `startServerSentEvents` |
| Serve a WebSocket | Enable `HttpRoute.webSocket` and read connection events with `takeWebSocket` |
| Serve files | Configure `StaticMount` for assets or use `respondFile` with a `FileAuthority` for a file chosen by a handler |
| Read counters | Configure `MonitorOptions` and call `readMonitor` |
| Call an upstream HTTP service | Configure `OutboundOptions`, then use `submitOutbound`, `takeOutbound` and `cancelOutbound` |
| Reload a TLS/mTLS identity | Use `readTlsCredentials` and `reloadTls` on a supported standalone listener |
| Replace a handler | Use `BufferedHandler.swapHandler` for application dispatch or `rebindHandler` for a supported standalone route |

Use the standalone profile for streaming uploads, response streaming,
SSE, WebSockets and file responses. Uploads carry data from the client
into the application. File responses send server-side files back to a
client. [Feature and profile guide](https://github.com/phuong-tran/coakka-samples/tree/main/docs/coakka-http-runtime/reference/FEATURES.md#what-you-can-use-in-231)

### Call an upstream HTTP service

Outbound requests use the same Core-owned HTTP client as the other language
connectors. The outbound client calls **HTTP/1.1** upstreams,
with plaintext, TLS or mTLS. This is independent of the inbound listener
serving HTTP/1.1, HTTP/2 or HTTP/3. A logical target names a service; an
endpoint describes where Core connects. Start with a local HTTP/1.1 peer so the result is repeatable.
Create `upstream/hello.txt` containing `hello upstream`, then run this in a
separate terminal with Python 3.11 or newer (`python` or `py` can replace
`python3` on Windows). Set the peer protocol explicitly; Python's default
HTTP/1.0 mode does not match this outbound profile:

```sh
python3 -m http.server 9080 --bind 127.0.0.1 --protocol HTTP/1.1 --directory upstream
```

Replace `Sources/HelloServer/main.swift` with this complete client example:

```swift
import CoAkkaHttp

enum ClientError: Error {
    case missingResult
    case upstreamFailed(OutboundReason, UInt16)
}

let endpoint = OutboundEndpoint(
    nodeID: "local", connectHost: "127.0.0.1", connectPort: 9080,
    httpAuthority: "127.0.0.1:9080", security: .plaintext)
let outbound = OutboundOptions(targets: [
    OutboundTarget(name: "example", generation: 1, endpoints: [endpoint]),
])
let service = try HttpService(
    listener: .standalone(protocol: .http11, address: "127.0.0.1"),
    routes: [], outbound: outbound)
defer { try? service.close() }
try service.start()

let call = try service.submitOutbound(OutboundRequest(
    logicalTarget: "example", method: "GET", target: "/hello.txt",
    timeoutMilliseconds: 3000))
guard let result = try service.takeOutbound(timeoutMilliseconds: 5000),
      result.call == call else {
    throw ClientError.missingResult
}
guard result.reason == .response, result.responseStatus == 200 else {
    throw ClientError.upstreamFailed(result.reason, result.responseStatus)
}
print("HTTP \(result.responseStatus)")
print(String(decoding: result.body, as: UTF8.self))
try service.stop()
try service.close()
```

Run it using the same build/launch instructions as the server example.
Expect `HTTP 200` followed by `hello upstream`. The request has a 3-second
Core deadline; the 5-second result read is a separate wait. A read returning
`nil` does not cancel the request. Use `cancelOutbound(call)` to request
cancellation, then read the Core-issued terminal result. Use 1 outbound
result reader per service.

For HTTPS, configure `.tls` with the target's trust and peer identity.
Use `.mutualTLS` with a client identity when the upstream requires it.
Inspect `reason`, `phase`, `retry` and `certainty` to decide what the
application should do after a failure. A timeout can leave delivery uncertain;
retry only when the operation is safe. Keep operator diagnostics out of
HTTP responses sent to clients.

### Diagnose a failed request

- On startup, inspect `ServiceError.status` and `startupIssue`. If a library
  fails to load, check that the executable and the package libraries use
  the same architecture.
- If `respond` returns `.staleExchange`, the exchange is already retired.
  Drop its reply. Then keep reading events for other requests.
- If a streamed write is paused by capacity, wait for `.responseWritable`
  for that exchange. Stop producing when you receive cancellation or a
  terminal event.
- During shutdown keep serving in-flight exchanges while draining. Inspect
  `waitDrained` before calling `stop`. An `.expired` drain reports that the
  deadline elapsed with work outstanding.

## Deployment

Run the app host with its matching SDK image on a supported OS and
architecture. Use a process supervisor for LAN, bare metal, VMs and
supported edge hosts. In containers or Kubernetes, configure ingress,
readiness and graceful drain for each instance.

For multiple replicas, the ingress or application owns discovery and
inbound balancing. Use configured outbound targets for explicit HTTP
upstream calls. Apply route and credential changes at each instance through
the supported control path.
[Multi-instance deployment and drain](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/deployment-without-kubernetes.md)

## Samples, benchmarks and support

- [CoAkka Samples](https://github.com/phuong-tran/coakka-samples) and the [HTTP listener examples](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md).
- [CoAkka Publish](https://github.com/phuong-tran/coakka-publish) for native SDKs, package manifests and checksums.
- [HTTP Runtime benchmarks](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/benchmark/README.md) and the [Pi 5 replay guide](https://github.com/phuong-tran/coakka-publish/blob/main/docs/pi5-benchmark-quickstart.md). The 2.5.1 Native → app-host benchmark sends `GET /fixed` over 64 persistent HTTP/1.1 connections. Each response has a 32 B body.
- [HTTP Runtime documentation](https://github.com/phuong-tran/coakka-samples/tree/main/docs/coakka-http-runtime).

Email [support@coakka.io](mailto:support@coakka.io) for technical help and
[contact@coakka.io](mailto:contact@coakka.io) for general inquiries.
[Contact and support](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/contact-and-support.md)

## Sponsorship

Sponsorship supports connector testing, documentation and releases.
[Sponsor CoAkka on GitHub](https://github.com/sponsors/phuong-tran) ·
[CoAkka on Ko-fi](https://ko-fi.com/phuongnamtran).
For sponsorship or licensing, email [contact@coakka.io](mailto:contact@coakka.io).

### Support and funding

[Sponsorship options](#sponsorship)

## License

Connector code, bindings, samples and documentation use the
[Apache License 2.0](https://github.com/phuong-tran/coakka-samples/blob/main/LICENSE).
Native SDK artifacts use the
[CoAkka Native Artifact License 1.2](https://github.com/phuong-tran/coakka-samples/blob/main/NATIVE-LICENSE.md).
See the package's file-scope license and notice files.
[Package licensing](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/package-licensing.md)

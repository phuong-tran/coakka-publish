# CoAkka.Http.Runtime

![CoAkka](https://raw.githubusercontent.com/phuong-tran/coakka-samples/a539dfcd7dc8d93c5b1c61b1324899af13d47ca6/docs/common/assets/brand/coakka-logo.png)

**Your work. Your language. Connected.**

CoAkka HTTP Runtime is a native-backed HTTP server and client for .NET in the polyglot CoAkka ecosystem. Its cross-platform Core uses bounded admission to limit how much work it accepts under load.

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

Use .NET 8 or a compatible newer .NET version. The NuGet package targets
`net8.0` and includes the native libraries for the application architecture.

| Platform | Architecture | Notes |
| --- | --- | --- |
| macOS 14 or newer | ARM64 | Use .NET 8 or newer |
| Linux | x86-64 and ARM64 | glibc 2.28 or newer |
| Windows | x64 and ARM64 | Use a toolchain for the application architecture |

Create a console project, then add the package from NuGet.

```sh
dotnet new console --name HelloServer --framework net8.0
cd HelloServer
dotnet add package CoAkka.Http.Runtime --version 2.5.1
```

The NuGet package ID is `CoAkka.Http.Runtime`; the managed assembly is
`CoAkka.Http.dll` and C# imports use `CoAkka.Http`. NuGet selects
native assets for the application runtime. On WSL2, run the Linux .NET SDK;
Windows applications use Windows assets. No separate native SDK download
is required for this package.

### First request

Replace `Program.cs` with this example. It serves one `GET /hello` request,
then drains and stops. It exits if no request arrives within 30 seconds.

```csharp
using System.Diagnostics;
using System.Text;
using CoAkka.Http;

const ulong helloBinding = 1;
var listener = HttpListenerOptions.Standalone(
    HttpProtocol.Http11, bindAddress: "127.0.0.1", port: 8080);
var route = new HttpRoute(RouteId: 1, BindingId: helloBinding, Method: "GET", Pattern: "/hello");

using var service = new HttpService(listener, [route]);
service.Start();
Console.WriteLine($"Listening on http://127.0.0.1:{service.Port}/hello");

byte[] body = Encoding.UTF8.GetBytes("hello");
HttpField[] headers = [new("content-type", "text/plain; charset=utf-8")];
var elapsed = Stopwatch.StartNew();
while (elapsed.Elapsed < TimeSpan.FromSeconds(30))
{
    var request = service.Take(timeoutMilliseconds: 250);
    if (request is not { Kind: EventKind.Request, BindingId: helloBinding })
        continue;

    var status = service.Respond(request.Exchange, 200, body, headers);
    if (status == CoreStatus.StaleExchange)
        continue;
    if (status != CoreStatus.Ok)
        throw new InvalidOperationException($"Response refused: {status}");

    service.BeginDrain();
    var drain = service.WaitDrained(timeoutMilliseconds: 5000);
    service.Stop();
    if (drain.State != DrainState.Complete)
        throw new InvalidOperationException($"Drain ended: {drain.State} ({drain.Status})");

    return;
}

throw new TimeoutException("No completed GET /hello request within 30 seconds.");
```

Run `dotnet run`. When the server prints the listening address, run the
following from a second terminal.

```sh
curl --include --max-time 10 http://127.0.0.1:8080/hello
```

Expect `HTTP/1.1 200` and the body `hello`. Use `curl.exe` in Windows
PowerShell.

`Take` returns a request event with an exchange, which identifies the
request when you call `Respond`. Use one event reader per service. The
`using` declaration disposes the service even if startup or a response fails.

## Compatibility and versions

### Read the version

In `2.5.1`, `2.5` identifies the Core generation and the final `1` is the
first C# connector revision on that generation. The package includes
Core SDK `2.5.0` with C ABI 10. [Version and SDK compatibility](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/docs/versions.md)

The NuGet package targets `net8.0` and includes the five native targets in the [install table](#install-251).

## Upgrade or migrate

When upgrading from 2.3.x, update `CoAkka.Http.Runtime` to `2.5.1`,
restore the project and rebuild the application. Keep the `CoAkka.Http`
namespace and `CoAkka.Http.dll` assembly. Deploy the native files selected
by the new package together and run the quickstart on the target host.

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
TCP and UDP. Use `ReadListenerV1Info()` to check the bound address, port,
transports and the protocols currently accepting requests.
Select a compatible standalone profile for streaming, SSE,
WebSocket, mTLS or live credential reload.
[Protocol selection and wire checks](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md)

To set a service limit, pass a configured listener to the existing
`HttpService` constructor. For example,
`listener.WithLimits(new HttpLimits { MaxResponseBodyBytes = 8UL * 1024 * 1024 })`
returns a new listener that requests an 8 MiB limit per buffered response.
`BufferedBodyPolicy.MaxBodyBytes` applies to incoming requests on a route.

Omitted or zero fields use Core defaults. After creation, use
`service.ReadLimits()` to inspect the values Core accepted, including
`MaxActiveRequests` and `DrainTimeoutMilliseconds`. Invalid combinations
can fail at creation. Changing these limits requires a new service.

For gzip on a standalone listener, use
`listener.WithOptions(new ServiceOptions { Compression = new CompressionOptions() })`.
Core checks the response and the client's accepted encodings. Call
`ReadServiceInfo()` to inspect the selected event loops and I/O support.
Use `ReadHealth()` for the latest snapshot or `ProbeLiveness(1000)` to wait
up to 1,000 milliseconds for Core to acknowledge a probe.

### Handler swap and route updates

Use `BufferedHandler.SwapHandler` for application dispatch and `RebindHandler` for a supported standalone route. A request finishes with the handler
selected for its dispatch. Later dispatch follows the accepted replacement.
The listener, app host and selected profile determine the available controls.
[Handler swap and hot reload](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/guides/handler-swap-and-hot-reload.md)

For structural changes, take the identity from `ReadRoutes()` and call
`PublishRoutes` with a new activation ID and the complete route list.
Retry an unresolved publication with the same ID and declarations.
Check the retirement result before releasing an old handler.

Monitoring is off by default. Pass `MonitorOptions` at startup to reserve
events and notification capacity. Inspect the accepted configuration with
`ReadMonitorConfig()`. On a standalone listener, use `ApplyMonitorPolicy`
with the current generation to change collection within the reservation.
`ReadMonitorEvents` returns a page after a sequence number. Check the oldest
sequence for gaps. `WaitMonitor` supports one waiter per service. Dispose
interrupts the wait before releasing the native service.

### Choose an HTTP version

| Version | When to use it | Transport |
| --- | --- | --- |
| [HTTP/1.1](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http1.md) | A simple first request or a TCP client using HTTP/1.1 | TCP, with optional TLS |
| [HTTP/2](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http2.md) | Concurrent streams on one HTTPS connection | TCP with TLS |
| [HTTP/3](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http3.md) | Concurrent streams over QUIC when clients can reach the UDP port | UDP with TLS |

For one HTTPS protocol, use `HttpListenerOptions.Standalone` with
`HttpProtocol.Http2` or `HttpProtocol.Http3` and supply a `TlsOptions`
value. The complete sample project runs `http1`, `http2`, `http3` and
`multi` modes. [C# protocol samples](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/protocol-listeners/csharp)

#### Serve all 3 protocols on one port

[Generate the local TLS files](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md#prepare-local-tls-files) next to your project. The certificate and
private key configure the listener. The client uses `ca.pem` to verify it.
Replace `Program.cs` with this complete example. The same program can
run a standalone listener by changing its command-line mode.

```csharp
using System.Diagnostics;
using System.Text;
using CoAkka.Http;

if (args.Length == 0 || args[0] is not ("http1" or "http2" or "http3" or "multi") ||
    (args[0] == "http1" ? args.Length != 1 : args.Length != 2))
{
    Console.Error.WriteLine("Usage: Server http1 | Server <http2|http3|multi> <certificate-directory>");
    return 2;
}

const string address = "127.0.0.1";
const ulong helloBinding = 1;
string mode = args[0];
ushort port = mode == "http1" ? (ushort)8080 : (ushort)8443;
TlsOptions? tls = mode == "http1" ? null : new TlsOptions(
    "sample", 1, Path.Combine(args[1], "server.pem"), Path.Combine(args[1], "server.key"));
var listener = mode switch
{
    "multi" => HttpListenerOptions.MultiProtocolListener(tls!, bindAddress: address, port: port),
    "http2" => HttpListenerOptions.Standalone(HttpProtocol.Http2, bindAddress: address, port: port, tls: tls),
    "http3" => HttpListenerOptions.Standalone(HttpProtocol.Http3, bindAddress: address, port: port, tls: tls),
    _ => HttpListenerOptions.Standalone(HttpProtocol.Http11, bindAddress: address, port: port),
};

using var service = new HttpService(listener, [new HttpRoute(1, helloBinding, "GET", "/hello")]);
service.Start();
Console.WriteLine($"Listening on {(tls is null ? "http" : "https")}://{address}:{service.Port}/hello");

int remaining = mode == "multi" ? 3 : 1;
byte[] body = Encoding.UTF8.GetBytes("hello");
HttpField[] headers = [new("content-type", "text/plain; charset=utf-8")];
const int requestTimeoutMs = 15_000;
var wait = Stopwatch.StartNew();
while (remaining > 0)
{
    // Terminal events and stale exchanges do not extend the wait for the next request.
    long waitMs = requestTimeoutMs - wait.ElapsedMilliseconds;
    if (waitMs <= 0)
    {
        Console.Error.WriteLine($"Timed out after {requestTimeoutMs / 1000} seconds waiting for GET /hello.");
        break;
    }

    var request = service.Take((ulong)Math.Min(250, waitMs));
    if (request is not { Kind: EventKind.Request, BindingId: helloBinding })
        continue;

    var status = service.Respond(request.Exchange, 200, body, headers);
    if (status == CoreStatus.StaleExchange)
        continue;
    if (status != CoreStatus.Ok)
        throw new InvalidOperationException($"Response refused: {status}");

    remaining--;
    wait.Restart();
}

service.BeginDrain();
var drain = service.WaitDrained(5000);
service.Stop();
Console.WriteLine($"Drain: {drain.State} ({drain.Status})");
return remaining == 0 && drain is (CoreStatus.Ok, DrainState.Complete) ? 0 : 1;
```

From the project directory, run `dotnet run -- multi ./http-test-tls`.
Send each request within 15 seconds. The example drains and exits with
an error if the next request does not arrive in time.
[Verify all 3 versions with curl](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/multi.md) from another terminal. The application serves `hello` at
`https://127.0.0.1:8443/hello`. The three requests should report
`200 1.1`, `200 2` and `200 3`. After the third response, the example begins
drain and reports whether it completed.

Run one listener mode at a time. For remote clients, allow both TCP and
UDP on port 8443. Use a supported standalone listener for streaming, SSE,
WebSockets, mTLS or TLS rotation.

### Build on the example

| Task | C# API |
| --- | --- |
| Read path and query parameters, headers and a buffered body | `RequestEvent.PathParameters`, `QueryParameters`, `Headers` and `Body` |
| Receive a streaming upload | Set `HttpRoute.BodyMode` to `RequestBodyMode.Streaming` and handle the DATA, trailers and end events from `Take` |
| Stream a response | `StartResponseStream`, `WriteResponseStream` and `FinishResponseStream` |
| Push server events | Start with `StartServerSentEvents` |
| Serve a WebSocket | Enable `HttpRoute.WebSocket` and read connection events with `TakeWebSocket` |
| Serve files | Configure `StaticMount` for assets or use `RespondFile` with a `FileAuthority` for a file chosen by a handler |
| Read counters | Use `ReadMonitor` for a summary and `ReadMonitorDetails` for failures and latency buckets |
| Replace a handler | Use `BufferedHandler.SwapHandler` for application dispatch or `RebindHandler` for a supported standalone route |
| Call an upstream service | Configure `OutboundOptions`; submit with `SubmitOutbound`, read the terminal result with `TakeOutbound`, and request cancellation with `CancelOutbound` |

Use the standalone profile for streaming uploads, response streaming,
SSE, WebSockets and file responses. Uploads carry data from the client
into the application. File responses send server-side files back to a
client. [Feature and profile guide](https://github.com/phuong-tran/coakka-samples/tree/main/docs/coakka-http-runtime/reference/FEATURES.md#what-you-can-use-in-231)

### Diagnose a failed request

- On startup, inspect `CoreException.Status` and `Startup`. Verify the port,
  certificate files and runtime architecture when the service cannot start.
- If `Respond` returns `StaleExchange`, the exchange is already retired.
  Drop its reply. Then keep reading events for other requests.
- If a streamed write is paused by capacity, wait for `ResponseWritable`
  for that exchange. Stop producing when you receive cancellation or a
  terminal event.
- During shutdown keep serving in-flight exchanges while draining. Inspect
  `WaitDrained` before calling `Stop`. An `Expired` drain reports that the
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

### Documentation, feedback and support

- [CoAkka HTTP Runtime documentation](https://github.com/phuong-tran/coakka-samples/tree/main/docs/coakka-http-runtime): concepts, configuration, failure modes and feature recipes.
- [Runnable C# examples](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/protocol-listeners/csharp): standalone and MultiProtocol applications.
- [Release packages and checksums](https://github.com/phuong-tran/coakka-publish/tree/main/coakka-http-runtime): published artifacts and compatibility information.
- [Contact and support](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/contact-and-support.md): questions and support requests.

## Sponsorship

Sponsorship supports connector testing, documentation and releases.
[Sponsor CoAkka on GitHub](https://github.com/sponsors/phuong-tran) ·
[CoAkka on Ko-fi](https://ko-fi.com/phuongnamtran).
For sponsorship or licensing, email [contact@coakka.io](mailto:contact@coakka.io).

### Support CoAkka

[Sponsorship options](#sponsorship)

## License

Connector code, bindings, samples and documentation use the
[Apache License 2.0](https://github.com/phuong-tran/coakka-samples/blob/main/LICENSE).
Native SDK artifacts use the
[CoAkka Native Artifact License 1.2](https://github.com/phuong-tran/coakka-samples/blob/main/NATIVE-LICENSE.md).
See the package's file-scope license and notice files.
[Package licensing](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/package-licensing.md)

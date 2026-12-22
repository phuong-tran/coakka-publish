# CoAkka HTTP Runtime for C# changelog

## 2.5.1

First C# connector revision on Core generation **2.5** with native SDK
**2.5.0** and C ABI **10**. The package keeps the same NuGet name,
assembly, namespace and .NET target.

- Configure startup limits with `WithLimits` and inspect the accepted
  values with `HttpService.ReadLimits()`.
- Configure gzip and inspection on standalone services. Read runtime
  capabilities, service health, liveness and monitor event pages.
- Publish complete route sets with metadata and inspect retirement receipts.
  Closing a service wakes and joins pending readers before releasing Core.
- Preserve request metadata and trailers while reducing temporary
  allocations in request handling and buffered responses.
- Include Core fixes for empty HTTP/1.1 bodies, HTTP/2 stream isolation,
  shutdown and Windows notifications.
- Resume reads on a reusable HTTP/1.1 connection after a streamed upload
  ends while the reader is paused. The next request can use the same socket.

## 2.3.2

Connector revision 2 on Core generation **2.3** with native SDK **2.3.0**
and C ABI **10**. The NuGet ID, `net8.0` target, `CoAkka.Http.dll` assembly,
`CoAkka.Http` namespace, and all native libraries carry forward from 2.3.1.

- Lead the README with the native-backed HTTP server and client, platform
  support and bounded admission.
- Link to the CoAkka Portal, benchmark and replay guide. Keep the embedded
  package icon and include deployment, support and sponsorship information.

## 2.3.1

First public C# connector revision on Core generation **2.3**, native SDK
**2.3.0**, C ABI **10**. The package targets **net8.0** and runs on .NET 8
or compatible newer .NET versions.

- Provide standalone HTTP/1.1, HTTP/2 and HTTP/3 listeners and a
  `MultiProtocolListener` for buffered requests on one TLS port.
- Support buffered and streamed uploads, request and response trailers,
  response streaming, SSE, standalone WebSockets and file delivery.
- Expose outbound request, cancellation and terminal results, monitoring,
  health, route control and supported TLS/mTLS credential reload.
- Include native libraries for macOS ARM64, Linux x64/ARM64 and Windows
  x64/ARM64. WSL2 uses the Linux x64 assets.
- Include complete NuGet installation and standalone/MultiProtocol examples,
  version guidance, ecosystem and benchmark links, GitHub Sponsors and Ko-fi.

In 2.3.1, 2.3 identifies the Core generation and 1 is this connector's
revision. A connector-only update increments the final number while
keeping the qualified native SDK and its checksums unchanged.

[GitHub Sponsors](https://github.com/sponsors/phuong-tran) ·
[Ko-fi](https://ko-fi.com/phuongnamtran)

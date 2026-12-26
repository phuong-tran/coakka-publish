# CoAkka HTTP Runtime for Node.js and Bun

![CoAkka](https://raw.githubusercontent.com/phuong-tran/coakka-samples/a539dfcd7dc8d93c5b1c61b1324899af13d47ca6/docs/common/assets/brand/coakka-logo.png)

**Your work. Your language. Connected.**

CoAkka HTTP Runtime is a native-backed HTTP server and client for JavaScript and TypeScript on Node.js and Bun in the polyglot CoAkka ecosystem. Its cross-platform Core uses bounded admission to limit how much work it accepts under load.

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
  - [Outbound requests](#outbound-requests)
  - [Monitoring and lifecycle](#monitoring-and-lifecycle)
  - [Handler swap and route updates](#route-updates)
- [Deployment](#deployment)
- [Samples, benchmarks and support](#samples-benchmarks-and-support)
- [Sponsorship](#sponsorship)
- [License](#license)

## Overview

CoAkka HTTP Runtime is an embeddable HTTP server and client. Serve an API and
its frontend from one process, accept streaming uploads, push live updates
through Server-Sent Events (SSE) or WebSocket, and call upstream services.
Your handlers run in JavaScript or TypeScript. The shared native Core owns
HTTP I/O, route matching, bounded admission and connection lifecycle.

CoAkka is a polyglot ecosystem. **CoAkka Runtime** connects application work
across processes and languages using named targets, request/reply, deadletters,
File Lane and Stream Lane. **CoAkka Logger** provides bounded logging. For
example, HTTP Runtime can serve a checkout frontend and handle
`POST /orders`. The handler can use CoAkka Runtime to ask a Python worker to
price the order and CoAkka Logger to record the outcome. Each product can
also be used on its own.

[CoAkka ecosystem](https://github.com/phuong-tran/coakka-publish/blob/main/docs/common/ecosystem-overview.md) · [Serve a frontend and backend](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/explanation/frontend-and-backend.md)

## Install and quickstart

### Install 2.5.1

Use the command for your app host in a new or existing project directory.

**Node.js**

```sh
npm install --save-exact coakka-http-runtime-node@2.5.1
```

**Bun**

```sh
bun add --exact coakka-http-runtime-bun@2.5.1
```

### Basic server

Save this as `server.mjs`.

```js
import { Builder, Response } from "coakka-http-runtime-node";

const stopped = new Promise((stop) => {
  process.once("SIGINT", stop);
  process.once("SIGTERM", stop);
});
const service = new Builder()
  .listen("127.0.0.1", 8080)
  .get("/hello", () => Response.text("Hello from CoAkka!"))
  .start();

try {
  console.log(`Listening on http://127.0.0.1:${service.port}`);
  await stopped;
} finally {
  await service.close();
}
```

For Node.js, run `node server.mjs`. For Bun, change the import to
`coakka-http-runtime-bun` and run `bun server.mjs`.

From another terminal, send a request.

```sh
curl --noproxy '*' --fail --silent --show-error http://127.0.0.1:8080/hello
```

Expect HTTP 200 and `Hello from CoAkka!`. Press Ctrl+C in the server terminal
to let it drain and close.

## Compatibility and versions

| App host | Minimum runtime |
| --- | --- |
| Node.js | 22.0.0 |
| Bun | 1.2.22 |

On macOS ARM64, the bundled Core and native adapter target **macOS 11**
or later. Your Mac must also meet the requirements of your chosen runtime.
**Bun 1.2.22 requires macOS 13 or later** on ARM64. For Node.js, check
the macOS requirements of the Node.js version you install.

Both packages also include native libraries for Linux with glibc 2.28 or
newer on x64 and ARM64, and Windows on x64 and ARM64. The package selects
the library for the running process. WSL2 uses the Linux library.

In `2.5.1`, **2.5** identifies the Core generation and **1** is the first
revision of each connector on that Core. Both packages use **native SDK
2.5.0** and **C ABI 10**. The JavaScript API and TypeScript declarations
are unchanged from 2.3.2. Update the whole package so the JavaScript
module and the native adapter stay together.
[Version and SDK compatibility](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/docs/versions.md) · [2.3.1 publication and qualification](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/releases/2026-11-17-node-bun-2.3.1-npm.md)

## Upgrade or migrate

To upgrade from 2.3.2, run the install command above for your app host,
commit the updated lockfile and restart the process to load Core 2.5.
Keep the same import name. When moving an app between Node.js and Bun,
replace the dependency and import specifier together. Review the listener
settings and run the matching protocol smoke before rolling out.
[Upgrade notes](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/docs/release-2.5.1-node-bun.md) · [Protocol samples](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md)

## Features and guides

| Goal | Start here |
| --- | --- |
| HTTP APIs, static assets, SPA fallback and confined downloads | [Frontend and backend](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/explanation/frontend-and-backend.md) · [File examples](#static-and-application-selected-files) |
| HTTP/1.1, HTTP/2 and HTTP/3 | [Listener and protocol selection](#listener-and-protocol-selection) |
| Streaming uploads and responses, trailers, SSE and WebSocket | [Request bodies](#request-bodies) · [Streaming and SSE](#streaming-responses-and-sse) · [WebSocket](#websocket) |
| TLS, mTLS and credential rotation | [TLS and mTLS](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/tls-and-mtls.md) |
| Outbound HTTP, deadlines and cancellation | [Outbound requests](#outbound-requests) |
| Bounded admission, backpressure and shutdown | [Operations](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/operations.md) |
| Read effective configuration and enable bounded monitoring | [Runtime observations](#configuration-and-runtime-observations) · [Monitoring](#monitoring-and-lifecycle) |
| Replace a handler while serving traffic, or publish a new route table | [Handler swap and route updates](#route-updates) |

[Feature and protocol coverage](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md)

### Listener and protocol selection

To bound how many connections Core checks for timeouts in one batch,
pass `new Limits({ connectionTimeoutBatchSize: 8 })` to `builder.limits()`
before starting the service. Import `Limits` from the same package as
`Builder`. Omission, `null` and zero let Core select the bound. Read
`service.runtimeInfo().limits.connectionTimeoutBatchSize` for the accepted
count. Core rejects a batch above the MultiProtocol listener's connection
quota at startup.

Use a standalone listener for one HTTP version. Start with plain HTTP/1.1
on loopback. Configure TLS for the HTTP/2 and HTTP/3 samples. MultiProtocol
serves buffered HTTP/1.1, HTTP/2 and HTTP/3 routes on one TLS port. It uses
TCP for HTTP/1.1 and HTTP/2 and UDP for HTTP/3. Use a supported standalone
profile for streaming, SSE, WebSocket, mTLS or live credential reload.
Check the selected protocol's capabilities before choosing the listener.

### Choose an HTTP version

The first example uses plain HTTP/1.1. For HTTP/2 or HTTP/3 on its own,
replace `.listen(...)` with `.listener(options)`: set `protocol` to
`ListenerProtocol.HTTP_2` (TLS over TCP) or `ListenerProtocol.HTTP_3`
(QUIC over UDP), set `security: TransportSecurity.TLS`, and provide the
certificate and key. Import both enums from the package you installed.
The [complete sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/protocol-listeners/server.mjs) runs either mode.

To serve all 3 versions on the same port, generate the
[local TLS files](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md#prepare-local-tls-files) and save this
as `multi.mjs` next to the `http-test-tls` directory. Use the Bun package
name and `bun multi.mjs` on Bun; use `node multi.mjs` on Node.js.

```js
import { resolve } from "node:path";
import { Builder, Response } from "coakka-http-runtime-node";

const service = new Builder()
  .multiProtocolListener({
    host: "127.0.0.1",
    port: 8443,
    credentialId: "local-example",
    credentialGeneration: 1n,
    certificateChainFile: resolve("http-test-tls/server.pem"),
    privateKeyFile: resolve("http-test-tls/server.key"),
  })
  .get("/hello", () => Response.text("hello"))
  .start();

try {
  console.log(service.listenerInfo());
  await new Promise((stop) => {
    process.once("SIGINT", stop);
    process.once("SIGTERM", stop);
  });
} finally {
  await service.close();
}
```

`credentialId` names the TLS identity; `credentialGeneration` identifies
its initial revision. Both file paths must be readable by the server.
The shared listener enables all 3 versions together with this configuration.
Run the [3 curl probes](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/multi.md) against the same URL and check
for `200 1.1`, `200 2` and `200 3`. For remote clients, open TCP **and**
UDP on that port. Use a standalone listener when the application needs
streaming, WebSockets, mTLS or certificate reload.

[HTTP/1.1](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http1.md) · [HTTP/2](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http2.md) · [HTTP/3](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http3.md) · [All 3 on one port](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/multi.md)

### API reference

Handlers can return a response or a promise. Header lookup is case-insensitive.
Iteration follows declaration order, and `Headers.getAll()` returns duplicate
values.

- [Node.js and Bun integration guide](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/typescript/integration.md)
- [Feature recipes and coverage](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md)
- [URL grammar and glossary](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/glossary.md)
- [Request bodies](#request-bodies)
- [Streaming responses and SSE](#streaming-responses-and-sse)
- [WebSocket](#websocket)
- [Static and application-selected files](#static-and-application-selected-files)
- [Outbound requests](#outbound-requests)
- [Route updates](#route-updates)
- [Configuration and runtime observations](#configuration-and-runtime-observations)
- [Monitoring and lifecycle](#monitoring-and-lifecycle)
- [Advanced runtime surface](#advanced-runtime-surface)
- [io_uring selection](#io_uring-selection)

### io_uring selection

`io_uring` is opt-in and disabled by default:

```js
const service = new Builder()
  .ioUring(true)
  .get("/ready", () => Response.empty())
  .start();

console.log(service.runtimeInfo());
```

The native runtime checks whether the listener and platform support this
option. It uses the platform default when the option is unavailable.
`runtimeInfo()` reports `ioUringRequested`, `ioUringProbed`, `ioUringEffective`,
and `fallbackReason`.

### Request bodies

For small bodies, use a buffered route:

```js
const service = new Builder()
  .post("/echo", (request) => Response.bytes(request.bytes()))
  .start();
```

Large or incremental bodies use a stream route. Events for concurrent requests
carry distinct generation-checked IDs.

Every admitted stream receives one `dispose` notification when its handler scope
retires, including cancellation before `end`. Release application-owned state
there synchronously and return `undefined`. This notification has no body
sequence and does not assert HTTP success; do not infer transport outcomes from
cleanup or add timers that guess whether a request still exists.

```js
const receivedBytes = new Map();
const key = (event) => `${event.id.slot}:${event.id.generation}`;

const service = new Builder()
  .postStream("/upload", (event) => {
    const id = key(event);
    if (event.kind === "dispose") {
      receivedBytes.delete(id);
    } else if (event.kind === "start") {
      receivedBytes.set(id, 0);
    } else if (event.kind === "data") {
      receivedBytes.set(id, receivedBytes.get(id) + event.data.length);
    } else if (event.kind === "end") {
      return Response.text(String(receivedBytes.get(id)));
    }
    return undefined;
  })
  .start();
```

Only the `end` event returns a response. This example keeps a byte count
per admitted upload, so it never accumulates the body in memory. One handler admission remains reserved for the whole
stream scope, including asynchronous response work. `dispose` runs after that
work settles; a throwing cleanup is reported as a handler diagnostic, never a
second response. Its typed cause distinguishes `end`, `cancelled`, `terminal`,
`handler-failed`, and `service-stopped`. A successful runtime stop reports
`service-stopped`. A refused stop retains the live scope for retry.

### Streaming responses and SSE

```js
import { Builder, StreamingResponse, sse } from "coakka-http-runtime-node";

const service = new Builder()
  .get("/download", () => new StreamingResponse(async (writer) => {
    await writer.write("first\n");
    await writer.write("second\n");
  }), { response: "stream" })
  .get("/events", () => sse([
    { event: "state", id: "1", retry: 1000n, data: "ready" },
  ]), { response: "sse" })
  .start();
```

The stream writer copies each submitted chunk. When the bounded native queue is
full, it waits for a writable event up to the configured response-write timeout.

### WebSocket

```js
import { Builder, websocket } from "coakka-http-runtime-node";

const service = new Builder()
  .get("/socket", () => websocket({
    open(session) {
      session.send("ready");
    },
    message(session, message) {
      if (message.type === "text") session.send(message.data);
    },
  }), { response: "websocket" })
  .start();
```

Callbacks for each session execute in order. Callback errors are retained in the
service's bounded diagnostic queue and can be pulled with `pollError()`.

### Static and application-selected files

Static trees are immutable construction-time declarations:

```js
const service = new Builder()
  .staticMount({ urlPrefix: "/assets", rootPath: "/srv/app/assets" })
  .start();
```

Application-selected files use an explicit authority and remain confined below
its root:

```js
import { Builder, FileResponse } from "coakka-http-runtime-node";

const service = new Builder()
  .fileAuthority({
    id: 1,
    rootPath: "/srv/downloads",
    maxActiveFiles: 16,
    maxFileBytes: 8 * 1024 * 1024,
  })
  .get("/download", () => new FileResponse(1, "/manual.pdf"), {
    response: "file",
  })
  .start();
```

Filesystem traversal and file reads do not run on the JavaScript or HTTP event
loop.

### Outbound requests

Configure logical targets when you build the service, then select them by
name when submitting requests. This example sends `GET /hello` to the basic server above. Keep it
running on port 8080 and save the following as `client.mjs`.

```js
import { Builder, OutboundReason, TransportSecurity } from "coakka-http-runtime-node";

const service = new Builder()
  .outboundTarget({
    name: "hello",
    generation: 1,
    endpoints: [{
      nodeId: "local",
      connectHost: "127.0.0.1",
      connectPort: 8080,
      httpAuthority: "127.0.0.1:8080",
      security: TransportSecurity.PLAINTEXT,
    }],
  })
  .start();

try {
  const call = service.outboundSubmit({
    logicalTarget: "hello",
    method: "GET",
    target: "/hello",
  });
  const completion = await service.takeOutbound(3000);
  if (!completion) throw new Error("No outbound result within three seconds");
  if (completion.call.slot !== call.slot || completion.call.generation !== call.generation ||
      completion.reason !== OutboundReason.RESPONSE) {
    throw new Error(`Unexpected outbound result: ${completion.reason}`);
  }
  console.log(completion.responseStatus, Buffer.from(completion.body).toString());
} finally {
  await service.close();
}
```

Run the client with the same runtime as the server. It prints
`200 Hello from CoAkka!`. `takeOutbound()` polls without blocking the JavaScript event loop and returns a
copied terminal value or `null` on timeout.

### Route updates

#### Swap a handler on a running listener

On the MultiProtocol listener above, use `swapHandler()` to replace the
callback for an existing route.

```js
service.swapHandler("GET", "/hello", () => Response.text("new"));
```

A callback already handling a request finishes that request. Later
dispatches use the new callback across all three protocols on the same
listener and port. [Handler swap and hot reload](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/guides/handler-swap-and-hot-reload.md)

For a standalone listener, use the generation-checked rebind API.
In this fragment, route ID `1` and activation ID `1` refer to the first
route in the basic server above; use the captured IDs and revisions for
the route you actually want to change. Prepare a handler before publishing
its binding ID. Dispatch uses the binding
captured by the request, so an in-flight request never jumps to a newer handler:

```js
service.prepareHandler(2, () => Response.text("new"));
const snapshot = service.routeSnapshot();
const outcome = service.rebindHandler({
  activationId: 1,
  expectedRouteGeneration: snapshot.routeGeneration,
  routeId: 1,
  expectedBindingRevision: snapshot.routes[0].bindingRevision,
  newHandlerBindingId: 2,
});
```

Use `publishRoutes()` only for structural changes such as adding or removing a
route or changing its method, path, or body policy. Both operations use expected
generation values and return the complete effective outcome.

### Configuration and runtime observations

`Builder.compression({ mode: CompressionMode.GZIP })` enables bounded buffered
compression; import `CompressionMode` from `coakka-http-runtime-node`. Omission or
`CompressionMode.DISABLED` leaves it disabled. Identity response streams remain
usable with buffered compression enabled; this does not promise streaming GZIP.
Optional byte/workspace bounds and encoding effort are documented in the
installed `CompressionOptions` fields and validated by the runtime.

`service.routes` and `service.routeSnapshot()` both pull the runtime's coherent route
generation and route/binding revisions. Neither reports a local declaration
cache or invents state when native inspection fails. Use captured route IDs
and expected revisions for control operations.

`OutboundReason`, `OutboundPhase`, `OutboundRetry` and `OutboundCertainty` name
runtime-issued outcome fields. Unknown numeric observations remain unchanged;
application retry safety and budgets are not inferred from status or text.
The [TypeScript sample repository](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/typescript)
has runnable recipes for monitoring, cancellation, deadlines, compression,
and outbound TLS/mTLS. The sample runner uses the SDK and package versions
listed in its own guide.

### Monitoring and lifecycle

Monitoring is disabled unless storage and an initial policy are declared with
`Builder.monitor()`. Health and route snapshots remain pullable independently.
Monitor signals are hints; callers always pull immutable truth with
`monitorConfig()`, `monitorSnapshot()`, or `monitorRead()`.

`close()` is idempotent from the application perspective. It stops admission
and keeps the sole event reader alive until every admitted request has reached
a terminal state. It then interrupts the reader, runs bounded native shutdown,
and releases native state. A failed bounded
drain retains the service so a later `close()` can retry safely. Stop starting new work before closing the service.

### Advanced runtime surface

`createRuntime()` exposes the complete low-level pull API for integrations that
need to own event dispatch themselves. Each successful take operation already
returns JavaScript-owned copies, and each lane permits one reader. Do not overlap
blocking reads on the same lane.

[HTTP Runtime documentation](https://github.com/phuong-tran/coakka-samples/tree/main/docs/coakka-http-runtime)

## Deployment

Each app-host process runs its own HTTP Runtime instance. On a LAN, a VM,
bare metal or a supported edge gateway such as a Linux ARM64 Pi, run the
application with a process supervisor. In containers or Kubernetes, use
the same listener and drain contract with your platform's ingress and
rollout controls.

For several HTTP replicas, the ingress or load balancer selects healthy
instances. Applications can also send outbound HTTP to explicitly configured
peer endpoints through logical targets. Service discovery and coordination
between instances belong to the deployment or application. Deploy route
and credential changes to each instance through the appropriate control path.
For an HTTP/3 listener reached directly, allow UDP as well as TCP for
MultiProtocol.

[Deploy and drain replicas](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/deployment-without-kubernetes.md) · [HTTP Runtime at the edge](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/explanation/http-edge-runtime-boundary.md)

## Samples, benchmarks and support

- [CoAkka Samples](https://github.com/phuong-tran/coakka-samples) for runnable examples across the ecosystem.
- [CoAkka Publish](https://github.com/phuong-tran/coakka-publish) for releases, checksums and the [native SDK archive](https://github.com/phuong-tran/coakka-publish/tree/main/coakka-http-runtime/native/releases).
- [HTTP Runtime benchmarks](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/benchmark/README.md) and the [Pi 5 replay guide](https://github.com/phuong-tran/coakka-publish/blob/main/docs/pi5-benchmark-quickstart.md). The 2.5.1 Native → app-host benchmark sends `GET /fixed` over 64 persistent HTTP/1.1 connections. Each response has a 32 B body.
- [HTTP Runtime documentation](https://github.com/phuong-tran/coakka-samples/tree/main/docs/coakka-http-runtime) and the [JavaScript and TypeScript samples](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/typescript).

Email [support@coakka.io](mailto:support@coakka.io) for technical help and
[contact@coakka.io](mailto:contact@coakka.io) for general inquiries.
[Contact and support](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/contact-and-support.md)

## Sponsorship

Sponsorship helps maintain CoAkka's connector testing, documentation and
releases. [Sponsor CoAkka on GitHub](https://github.com/sponsors/phuong-tran) ·
[CoAkka on Ko-fi](https://ko-fi.com/phuongnamtran). For sponsorship and
licensing inquiries, email [contact@coakka.io](mailto:contact@coakka.io).

## License

Connector code, types, samples and documentation use the
[Apache License 2.0](https://github.com/phuong-tran/coakka-samples/blob/main/LICENSE).
Bundled native files use the
[CoAkka Native Artifact License 1.2](https://github.com/phuong-tran/coakka-samples/blob/main/NATIVE-LICENSE.md).
The package includes the license and notice files.
[Package licensing](https://github.com/phuong-tran/coakka-publish/blob/main/docs/common/package-licensing.md)

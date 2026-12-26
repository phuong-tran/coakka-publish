# coakka-http-runtime-python

![CoAkka](https://raw.githubusercontent.com/phuong-tran/coakka-samples/a539dfcd7dc8d93c5b1c61b1324899af13d47ca6/docs/common/assets/brand/coakka-logo.png)

**Your work. Your language. Connected.**

Use CoAkka HTTP Runtime for Python 2.5.1 to serve an API, stream data and call
other HTTP services. Write handlers in Python. The wheel includes the
native Core that runs HTTP/1.1, HTTP/2 and HTTP/3 and limits how much
work the service accepts at once.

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
  - [Monitoring and live configuration](#monitoring-and-live-configuration)
  - [Choose an HTTP version](#choose-an-http-version)
  - [Outbound requests](#outbound-requests)
  - [API reference](#api-reference)
- [Deployment](#deployment)
- [Samples, benchmarks and support](#samples-benchmarks-and-support)
- [Sponsorship](#sponsorship)
- [License](#license)

## Overview

A Python service can [serve a frontend and its API](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/explanation/frontend-and-backend.md),
send files and make outbound requests. For example, a checkout page can
submit `POST /orders` to a Python handler. The handler can ask a pricing
worker written in another language for a quote through CoAkka Runtime and
record the order with CoAkka Logger. Each product works independently.

Choose a **standalone** listener for one HTTP version, including profiles
that support streaming, Server-Sent Events (SSE), WebSocket or mutual TLS.
Choose **MultiProtocol** for buffered HTTP/1.1, HTTP/2 and HTTP/3 requests
on one TLS port. The [feature guide](#features-and-guides) covers file
delivery, outbound calls, TLS, monitoring and live updates.

Python owns the handlers. Core matches routes, manages connections and
enforces the configured limits. When the service reaches a limit, Core
can refuse more work. Check [effective settings](#monitoring-and-live-configuration)
to see what the service accepted at startup.

## Install and quickstart

### Install 2.5.1

Run these commands from your application directory with CPython 3.11 or newer.

Use a virtual environment on macOS or Linux.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install coakka-http-runtime-python==2.5.1
```

On Windows, run these commands in PowerShell.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install coakka-http-runtime-python==2.5.1
```

Import `coakka_http` in your application. The wheel includes the native
library for the selected platform. You do not need a separate SDK install.

### First request

Save this example as `server.py`.

```python
from coakka_http import Builder, Request, Response


def echo(request: Request) -> Response:
    return Response(status=201, body=request.body)


def main() -> None:
    service = Builder().listen("127.0.0.1", 8080).post("/echo", echo).start()
    with service:
        print(f"Listening on http://127.0.0.1:{service.port}")
        input("Press Enter to stop. ")


if __name__ == "__main__":
    main()
```

Run `.venv/bin/python server.py` on macOS or Linux, or
`.\.venv\Scripts\python.exe server.py` on Windows. From a second terminal,
send a request with the following command.

```sh
curl --noproxy "*" --max-time 10 -i --data "hello" http://127.0.0.1:8080/echo
```

In Windows PowerShell, use `curl.exe`. The server returns HTTP 201 with
`hello` in the response body. Press Enter in the server terminal to shut
it down. The service context manager closes the runtime when the block exits.

## Compatibility and versions

### Read the version

In `2.5.1`, `2.5` identifies the Core generation and the final `1` is the
first Python revision on that generation. Each wheel includes the native
library from SDK `2.5.0` (Core revision `20ea61af`, C ABI 10). See
[Version and SDK compatibility](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/docs/versions.md).

### Requirements

| Platform | Architecture | Requirement |
| --- | --- | --- |
| macOS | ARM64 | macOS 11 or newer |
| Linux | x86-64 and ARM64 | glibc 2.28 or newer |
| Windows | x64 and ARM64 | CPython matching the wheel architecture |

If pip cannot find a matching wheel, run `python -VV` and
`python -c "import platform; print(platform.machine())"` with the interpreter
you plan to use. Install and run the package with that interpreter.

## Upgrade or migrate

To upgrade from `2.3.2`, update the dependency pin to
`coakka-http-runtime-python==2.5.1` and regenerate your lockfile.
Keep the `coakka_http` import and the existing Python API.

```sh
python -m pip install --upgrade coakka-http-runtime-python==2.5.1
```

Run the command with the interpreter you use to start the service. Restart
each process so it loads the new native library. Check the installed
version in that same environment.

```sh
python -c "from importlib.metadata import version; print(version('coakka-http-runtime-python'))"
```

Expect `2.5.1`. This command checks the Python distribution version. Repeat the
quickstart and check shutdown with the protocols your application uses.
For HTTP/2 and HTTP/3 uploads, include a request that ends with a final
data chunk and then send another request on the same connection.

Core 2.5 handles HTTP/2 uploads that end in a final data frame even when the
client sends no further frames. On HTTP/3, a cancelled upload can free its
stream slot for the next request on the same connection.

## Features and guides

| Goal | Start here |
| --- | --- |
| Serve APIs, static assets, SPA fallback and confined downloads | [Frontend and backend](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/explanation/frontend-and-backend.md) · [File delivery](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/file-delivery.md) |
| Send upstream HTTP requests with deadlines and cancellation | [Feature samples and coverage](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md) |
| Use bounded admission, streaming and trailers, SSE or WebSocket | [Feature samples](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md#feature-matrix) · [Operations](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/operations.md) |
| Configure TLS/mTLS and handle credential changes | [TLS and mTLS](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/tls-and-mtls.md) |
| Observe health, accepted settings and bounded monitor data | [Monitoring](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/observability-and-monitoring.md) |

### Listener and protocol selection

Use Standalone for one HTTP version. Use MultiProtocol for buffered
HTTP/1.1, HTTP/2 and HTTP/3 request/reply on one TLS port. MultiProtocol uses
TCP and UDP. Select a compatible standalone profile for streaming, SSE,
WebSocket, mTLS or live credential reload.

With MultiProtocol, Core sizes the HTTP/2 stream limit per connection at
startup. With default admission and an 8 MiB response limit, a connection
advertises seven concurrent HTTP/2 streams. Each response can still use
the full 8 MiB. The shared request limit across protocols stays unchanged.

[Protocol selection and wire checks](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md)

### Handler swap and route updates

For a standalone service, read the generation and binding revisions from
`service.routes`. Use `service.rebind_handler()` with a `RouteRebind` for an
existing route or `service.publish_routes()` with a `RoutePublication` to
change the route set. Check the returned outcome before assuming an update
took effect. An in-flight request keeps the handler selected at dispatch.
[Handler swap and hot reload](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/guides/handler-swap-and-hot-reload.md)

### Monitoring and live configuration

Monitoring starts **off** by default. To enable it, pass `MonitorOptions`
to `Builder.monitor()` before starting the service. Inspect the accepted
policy with `service.monitor_config()` and read counters with
`service.monitor_snapshot()`. Use `service.runtime_info()` and
`service.effective_limits()` to check the running configuration and
resource limits.

On a supported standalone TLS listener, inspect the active credentials
with `service.tls_credentials()`. Use `service.tls_reload()` to replace
credentials within the same security mode and check the returned outcome.
Create a new service to switch between plaintext, TLS and mutual TLS.
See [TLS and mTLS](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/operations/tls-and-mtls.md)
for the supported profiles.

### Choose an HTTP version

`Builder.listen()` in the first example starts a plain HTTP/1.1 listener.
For HTTP/2 or HTTP/3, generate the [local TLS files](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md#prepare-local-tls-files)
and pass a `Listener` to the builder. This configuration selects HTTP/2.

```python
from coakka_http import Builder, Listener, ListenerProtocol, TransportSecurity

builder = Builder().listener(
    Listener(
        port=8443,
        protocol=ListenerProtocol.HTTP_2,
        security=TransportSecurity.TLS,
        credential_id="local-example",
        credential_generation=1,
        certificate_chain_file="http-test-tls/server.pem",
        private_key_file="http-test-tls/server.key",
    )
)
```

Register your routes on `builder`, then call `start()`. Use
`ListenerProtocol.HTTP_3` to serve HTTP/3 over UDP. The
[complete Python sample](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/server.py) runs all 3 modes separately.

#### Run HTTP/1.1, HTTP/2 and HTTP/3 on one port

Use `MultiProtocolListener` with `Builder.multi_protocol_listener()` to
serve one buffered route over all 3 HTTP versions on the same TLS port.
TCP carries HTTP/1.1 and HTTP/2. UDP carries HTTP/3 on that port.

Generate the local TLS files linked above and place `http-test-tls` in
your application directory. Save this example as `multi_server.py`.

```python
from coakka_http import Builder, MultiProtocolListener, Request, Response


def hello(_request: Request) -> Response:
    return Response.text("hello")


def main() -> None:
    listener = MultiProtocolListener(
        certificate_chain_file="http-test-tls/server.pem",
        private_key_file="http-test-tls/server.key",
        credential_id="local-example",
        bind_address="127.0.0.1",
        port=8443,
    )
    builder = Builder().multi_protocol_listener(listener).get("/hello", hello)
    with builder.start() as service:
        info = service.multi_protocol_listener_info()
        print(f"Listening on https://127.0.0.1:{info.port}", flush=True)
        input("Press Enter to stop. ")


if __name__ == "__main__":
    main()
```

Run `.venv/bin/python multi_server.py` on macOS or Linux, or
`.\.venv\Scripts\python.exe multi_server.py` in PowerShell. Leave the
server running and run these commands in another terminal. On Windows,
use `curl.exe`.

```sh
curl --http1.1 --noproxy '*' --cacert http-test-tls/ca.pem --fail --max-time 10 -sS -w "\n%{http_code} %{http_version}\n" https://127.0.0.1:8443/hello
curl --http2 --noproxy '*' --cacert http-test-tls/ca.pem --fail --max-time 10 -sS -w "\n%{http_code} %{http_version}\n" https://127.0.0.1:8443/hello
curl --http3-only --noproxy '*' --cacert http-test-tls/ca.pem --fail --max-time 10 -sS -w "\n%{http_code} %{http_version}\n" https://127.0.0.1:8443/hello
```

The 3 requests return the same body and show the HTTP version used.

```text
hello
200 1.1
hello
200 2
hello
200 3
```

`curl --version` should list `HTTP2` and `HTTP3` under features.
`--http3-only` requires HTTP/3 and reports an error if the connection cannot
use it. Press Enter in the server terminal to close the listener.

[HTTP/1.1](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http1.md) · [HTTP/2](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http2.md) · [HTTP/3](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http3.md)

### Outbound requests

Keep the first server running. Save this example as `client.py` and run
it with the same virtual environment's Python. It sends a request to the
configured loopback endpoint and prints `201 hello`.

```python
from coakka_http import (
    Builder,
    OutboundEndpoint,
    OutboundReason,
    OutboundRequest,
    OutboundTarget,
)


def main() -> None:
    endpoint = OutboundEndpoint(
        node_id="local",
        connect_host="127.0.0.1",
        connect_port=8080,
        http_authority="127.0.0.1:8080",
    )
    target = OutboundTarget(name="echo", generation=1, endpoints=(endpoint,))

    with Builder().outbound_target(target).start() as service:
        call = service.outbound_submit(
            OutboundRequest("echo", "POST", "/echo", body=b"hello", timeout_ms=3000)
        )
        result = service.take_outbound(5000)
        if result is None:
            raise TimeoutError("No outbound result within five seconds")
        if result.call != call or result.reason is not OutboundReason.RESPONSE:
            raise RuntimeError(f"Outbound request ended with {result.reason.name}")
        print(result.response_status, result.response_body.decode("utf-8"))


if __name__ == "__main__":
    main()
```

`connect_host` selects the connection destination and `http_authority`
sets the HTTP authority. For TLS, configure the peer identity and trust
for the endpoint. A received HTTP error still arrives as a response with
its HTTP status. Use the terminal reason to distinguish transport and
lifecycle outcomes.

### API reference

- [Python integration guide](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/python/integration.md)
- [Runnable Python samples](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/python)
- [Feature recipes and coverage](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md)
- [URL grammar and glossary](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/glossary.md)
- [I/O backend](#io-backend)
- [Lower-level API](#lower-level-api)
- [Ownership and bounds](#ownership-and-bounds)

`Builder` creates one service. The service supports buffered and streamed
requests, streaming responses and trailers, SSE, WebSockets, static files,
outbound targets, generation-checked route updates, TLS and mTLS, and
bounded monitoring.

`service.routes` returns the runtime's route generation and binding
revisions. Use `effective_limits()` and `runtime_info()` to inspect the
configuration accepted by the runtime. Use
`Builder.compression(Compression(CompressionMode.GZIP))` to enable buffered
response compression.

### I/O backend

The service uses the platform's default I/O backend. On Linux, applications
can request io_uring explicitly.

```python
from coakka_http import Builder, IoBackend, Response

service = (
    Builder()
    .io_backend(IoBackend.IO_URING)
    .get("/health", lambda _request: Response())
    .start()
)
try:
    info = service.runtime_info()
    print(info.io_uring_requested, info.io_uring_effective, info.fallback_reason)
finally:
    service.close()
```

The native runtime checks availability and uses the platform default when
the request cannot be applied. Read `io_uring_effective` to see the backend
in use and `fallback_reason` for the outcome of the request.

### Lower-level API

`Runtime` accepts one immutable `RuntimeConfig` and returns copied events.

```python
from coakka_http import EventKind, Response, Route, Runtime, RuntimeConfig

configuration = RuntimeConfig(routes=(Route(41, "POST", "/items/{id}", 101),))
with Runtime(configuration) as runtime:
    runtime.start()
    event = runtime.take_event(5_000)
    if event is not None and event.kind is EventKind.REQUEST:
        runtime.respond(event.exchange, Response(status=202, body=b"accepted"))
```

Each blocking inbound, WebSocket, outbound, and monitor lane allows one reader.
All native views are copied during the call; no borrowed pointer escapes into
Python. Failures are `NativeError` values with a stable numeric status and a
bounded diagnostic.

### Ownership and bounds

Worker count, queued request count, retained bytes, stream items, handler
bindings, active exchanges, monitor pages, and shutdown time are finite.
Returning a streaming response gives one callback-scoped writer to its
producer. Pressure waits for native recovery credit and retries only the exact
rejected item.

`Service.close()` stops admission, wakes readers, joins connector workers, and
destroys native ownership only when no Python code can still reach it. If a
handler exceeds the deadline, close raises and retains the owner for a safe
retry. The operation is serialized and idempotent.

Enabling monitoring reserves fixed storage during construction. A signal tells the caller to read a snapshot. Monitoring
pressure cannot block request handling or change an exchange result.

[HTTP Runtime documentation](https://github.com/phuong-tran/coakka-samples/tree/main/docs/coakka-http-runtime)

## Deployment

Run the app host with its matching SDK image on a supported OS and
architecture. Use a process supervisor for LAN, bare metal, VMs and
supported edge hosts. In containers or Kubernetes, configure ingress,
readiness and graceful drain for each instance.

For a graceful shutdown, call `runtime.drain()` and check the state returned
by `runtime.wait_drained(timeout_ms)` before calling `runtime.stop()`.
For HTTP/1.1, Core now waits for buffered response bytes to leave its
output queue before reporting `DrainState.COMPLETE`. A timeout leaves
the outcome unresolved. Stopping at that point can truncate a response.
Completion does not acknowledge that the peer has read the data.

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
Report security concerns privately through the repository's reporting
channel or email support and mark the message as a security report.
[Contact and support](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/contact-and-support.md)

## Sponsorship

Sponsorship supports connector testing, documentation and releases.
[Sponsor CoAkka on GitHub](https://github.com/sponsors/phuong-tran) ·
[CoAkka on Ko-fi](https://ko-fi.com/phuongnamtran).
For sponsorship or licensing, email [contact@coakka.io](mailto:contact@coakka.io).

## License

Connector code, bindings, samples and documentation use the
[Apache License 2.0](https://github.com/phuong-tran/coakka-samples/blob/main/LICENSE).
Native SDK artifacts use the
[CoAkka Native Artifact License 1.2](https://github.com/phuong-tran/coakka-samples/blob/main/NATIVE-LICENSE.md).
See the package's file-scope license and notice files.
[Package licensing](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/package-licensing.md)

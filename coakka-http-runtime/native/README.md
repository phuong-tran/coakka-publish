# CoAkka HTTP Runtime native SDK

SDK 2.5.0 exposes the public C interface through
`<coakka/http/host.h>`, CMake package `CoAkkaHttpHost`, and link target
`CoAkkaHttp::host`. C11, C++20 and language adapters consume the same closed
shared library. Native application business dispatch stays application-owned;
HTTP I/O, route matching, admission, deadlines and authoritative state stay
inside CoAkka HTTP Runtime.

The [C and C++ listener samples](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#c-and-c)
require SDK 2.5.0, Core 2.5 and C ABI 10. Download the archive for your
platform and `SHA256SUMS` from the [Go v2.5.1 release](https://github.com/phuong-tran/coakka-http-runtime-go/releases/tag/v2.5.1).
C, C++ and Go use the same SDK. Rust 2.5.2 selects its library through Cargo.

For projects pinned to Core 2.3, keep the [SDK 2.3.0 archive and checksums](releases/2.3.0/README.md)
with the [original target evidence](../../docs/coakka-http-runtime/releases/2026-11-17-go-2.3.1-github.md#verified-publication).

[CoAkka ecosystem](https://github.com/phuong-tran/coakka-publish#choose-your-product) · [Raspberry Pi 5 benchmarks](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/benchmark/README.md)

## Install one matching SDK

Verify and extract the complete archive for the host, then use:

```cmake
find_package(CoAkkaHttpHost 2.5.0 EXACT REQUIRED CONFIG)
add_executable(example main.c)
target_link_libraries(example PRIVATE CoAkkaHttp::host)
```

```sh
cmake -S . -B build -DCMAKE_PREFIX_PATH=/absolute/path/to/extracted-sdk
cmake --build build --config Release
```

The SDK includes the library, focused public headers, relocatable package
metadata and required license/notice text. Windows includes its import library.
An implementation source tree, diagnostic symbol companion or dependency
inventory is not part of the consumer SDK. Language applications normally
install the corresponding language package instead of selecting native images
independently.

[Package license map](../PACKAGE-LICENSE.md) · [Package licensing guide](../../docs/common/package-licensing.md)

### Choose a matching macOS compiler and SDK

If CMake's compiler check fails with `tapi error` or `unknown architecture`
while reading a macOS SDK `.tbd` file, select the compilers and SDK from the
same active Xcode installation before configuring.

```sh
export SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"
export CC="$(xcrun --sdk macosx --find clang)"
export CXX="$(xcrun --sdk macosx --find clang++)"
```

After changing the toolchain, configure in a fresh build directory. Use the
same directory for the build and when running the executable.

## Choose an HTTP version

The [C and C++ samples](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/protocol-listeners#c-and-c) build against the installed SDK.
Run `http1` for plain HTTP over TCP, `http2` for HTTP/2 over TLS/TCP, or
`http3` for HTTP/3 over QUIC/UDP. Start with the same buffered `/hello`
route and change the listener.

For HTTPS on all 3 protocols at one port, obtain the additive
`coakka_http_host_multi_listener_get_api_v1` table declared in
`<coakka/http/host.h>`. The profile accepts a server TLS identity and
buffered request/reply routes. The existing ABI 10 entry points continue
to serve standalone listeners and advanced features such as streams,
WebSockets, mTLS and TLS credential reload.

[HTTP/1.1](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http1.md) · [HTTP/2](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http2.md) · [HTTP/3](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http3.md) · [All 3 on one port](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/multi.md)

[Feature recipes and coverage](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md)

## Lifecycle and borrowing

1. Initialize configuration and routes with their public initializer functions.
   Zero/absent settings select Core defaults. Choose application routes and
   declared bounds; read accepted limits from `service_limits`.
2. On the application dispatcher, enter a Core CPU scope if placement is wanted,
   before creating the service and its children. AUTO is the normal policy.
   It is affinity intent, not a worker count or CPU-time reservation.
3. Create and start the service, checking each result. Query its actual bound
   port, service information, execution observations and CPU facts.
4. Exactly one reader consumes request events. Dispatch using the captured
   handler binding. Copy any data that must outlive a borrowed event, and
   release every successfully taken event exactly once.
5. For an orderly drain, keep readers and handlers progressing until Core's
   drain barrier completes. Stop/join owners, release borrowed results, then
   destroy. Serialize destruction against every other service operation.
6. Restore the dispatcher CPU scope on the entering thread only after all child
   owners retire. Check Core's restoration result.

Destroy is fallible and preserves its owner pointer on refusal. Drain completion
and zero active loops do not prove borrowed memory has been released. Queued
observations and caller-borrowed leases have different disposal laws. Opaque
exchange tokens belong to one service; never construct them from addresses,
slots or a locally guessed generation.

Buffered `respond` and outbound submission copy their supplied bytes within the
synchronous call. A response stream first waits for Core's writable event;
producers do not assume that starting a stream immediately permits a write.
Request-stream events preserve REQUEST before DATA/TRAILERS/END/CANCELLED.
Each installed declaration defines the precise borrowing and refusal law.

Core supplies typed status, issue, effective configuration, route generation,
binding revision and terminal outcome. Never infer them from diagnostic text,
input preferences, elapsed time or application bookkeeping. Operator issue
details are not automatically safe HTTP response bodies.

## Contract migration

The focused host SDK replaces the provisional native application SDK based on
`http.h`, `CoAkkaHttp` and `CoAkkaHttp::runtime`. It does not install that header,
retain aliases, or expose the full internal runtime ABI. Update native callers
together; do not mix the earlier callback SDK with the focused host SDK.
The current focused host contract is ABI10; a product version and an ABI
revision are separate identifiers.

The [coakka-http-runtime-test suite](../runtime-test/README.md) defaults to
[SDK 2.5.0](https://github.com/phuong-tran/coakka-http-runtime-go/releases/tag/v2.5.1). It exercises the installed
contract with real loopback I/O, borrowing, pressure, correlation, routing,
streams, concurrency and execution facts. You can review the consumer source
and build it against the installed SDK. Product qualification separately covers
TLS/mTLS, HTTP/2, HTTP/3, static files, monitoring and runtime instrumentation.

## Targets and evidence policy

| Native image | Qualification lane |
| --- | --- |
| Linux x86_64 `.so` | Linux host plus a separate Windows WSL2 package-execution lane |
| Linux ARM64 `.so` | Physical Raspberry Pi5 |
| Windows x86_64 `.dll` | Physical Intel/AMD Windows |
| Windows ARM64 `.dll` | UTM correctness/compatibility |
| macOS ARM64 `.dylib` | Physical Apple Silicon Mac |

There are five native artifacts. WSL does not introduce a sixth artifact.
Correctness, installation, lifecycle and stability evidence remain distinct
from comparative throughput/latency, which is measured only on physical Pi5.
A cross-build or emulated execution does not replace matching-host evidence.
See the versioned release for the exact archive hashes and qualification scope.

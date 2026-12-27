# coakka-http-runtime-jvm

![CoAkka](https://raw.githubusercontent.com/phuong-tran/coakka-samples/a539dfcd7dc8d93c5b1c61b1324899af13d47ca6/docs/common/assets/brand/coakka-logo.png)

**Your work. Your language. Connected.**

CoAkka HTTP Runtime is a native-backed HTTP server and client for Java and Kotlin in the polyglot CoAkka ecosystem. Its cross-platform Core uses bounded admission to limit how much work it accepts under load.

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

Check the supported tools and native target in [Compatibility and versions](#compatibility-and-versions).

### Install 2.5.1

For a new Maven app, save this as `pom.xml`. In an existing Maven app, add
the dependency to your `dependencies` block.

```xml
<project xmlns="http://maven.apache.org/POM/4.0.0">
    <modelVersion>4.0.0</modelVersion>
    <groupId>example</groupId>
    <artifactId>coakka-echo</artifactId>
    <version>1.0.0</version>
    <dependencies>
        <dependency>
            <groupId>io.github.phuong-tran.coakka</groupId>
            <artifactId>coakka-http-runtime-jvm</artifactId>
            <version>2.5.1</version>
        </dependency>
    </dependencies>
</project>
```

For an existing Gradle app, use Maven Central and add the same dependency
in `build.gradle.kts`. Maven and Gradle resolve the Kotlin standard library
as a transitive dependency, including for Java applications.

```kotlin
repositories {
    mavenCentral()
}

dependencies {
    implementation("io.github.phuong-tran.coakka:coakka-http-runtime-jvm:2.5.1")
}
```

**Maven:** Download and unpack the matching native ZIP. Run the following as a single
command from the directory containing your Maven project. Replace
`macos-aarch64` with the classifier for your JVM.

```sh
mvn org.apache.maven.plugins:maven-dependency-plugin:3.8.1:unpack "-Dartifact=io.github.phuong-tran.coakka:coakka-http-runtime-jvm:2.5.1:zip:macos-aarch64" "-DoutputDirectory=vendor/coakka-http"
```

The ZIP creates `vendor/coakka-http/native`. Pass that directory with
`-Djava.library.path` at JVM startup. In Windows PowerShell, add it to the
process `PATH` before starting the application.

```powershell
$env:PATH = "$(Resolve-Path vendor/coakka-http/native);$env:PATH"
```

Use the same version for the JAR and the native ZIP. If the JVM reports
`UnsatisfiedLinkError`, check the classifier, the extracted `native` directory,
and the value of `java.library.path` in the application process.

**Gradle:** Resolve the ZIP from Maven Central as a separate dependency.
Replace `macos-aarch64` with the classifier for your JVM:

```kotlin
val coakkaNative by configurations.creating
val coakkaNativeRoot = layout.buildDirectory.dir("coakka-http")

dependencies {
    add(coakkaNative.name, "io.github.phuong-tran.coakka:coakka-http-runtime-jvm:2.5.1:macos-aarch64@zip")
}

val unpackCoakkaNative by tasks.registering(Sync::class) {
    from(coakkaNative.elements.map { files -> zipTree(files.single().asFile) })
    into(coakkaNativeRoot)
}

tasks.named<JavaExec>("run") {
    dependsOn(unpackCoakkaNative)
    standardInput = System.`in`
    val nativeDir = coakkaNativeRoot.get().dir("native").asFile.absolutePath
    jvmArgs("-Djava.library.path=$nativeDir")
    if (System.getProperty("os.name").startsWith("Windows")) {
        environment("PATH", "$nativeDir;${System.getenv("PATH").orEmpty()}")
    }
}
```

The `run` task requires Gradle's `application` plugin. Run
`./gradlew run` for that app, or `./gradlew unpackCoakkaNative` when
launching from an IDE; point the IDE's JVM at `build/coakka-http/native`
and add it to the process PATH on Windows. In PowerShell, use
`.\gradlew.bat`. The standalone commands below use the Maven example's
directory layout.

### First request in Java

From the example Maven project, copy the runtime JARs into `vendor/lib`.

```sh
mvn org.apache.maven.plugins:maven-dependency-plugin:3.8.1:copy-dependencies "-DincludeScope=runtime" "-DoutputDirectory=vendor/lib"
```

Save this as `EchoServer.java` in the project directory.

```java
import coakka.http.Responses;
import coakka.http.Service;
import coakka.http.ServiceBuilder;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeoutException;

public final class EchoServer {
    private EchoServer() {}

    public static void main(String[] args)
            throws IOException, InterruptedException, TimeoutException {
        try (Service service = new ServiceBuilder()
                .listen("127.0.0.1", 0)
                .post("/echo", request -> Responses.bytes(request.bytes(), 201))
                .start()) {
            System.out.printf("Listening on http://127.0.0.1:%d%n", service.getPort());
            System.out.println("Press Enter to stop.");
            BufferedReader input = new BufferedReader(
                    new InputStreamReader(System.in, StandardCharsets.UTF_8));
            input.readLine();
        }
    }
}
```

Compile and run on macOS or Linux.

```sh
javac -cp "vendor/lib/*" EchoServer.java
java "-Djava.library.path=vendor/coakka-http/native" -cp ".:vendor/lib/*" EchoServer
```

In Windows PowerShell, use `".;vendor/lib/*"` as the classpath in the `java`
command. Send a request from another terminal using the port printed by the
server. For example, if it prints port 49321, use the following command.

```sh
curl -i --data "hello" http://127.0.0.1:49321/echo
```

Use `curl.exe` in Windows PowerShell. Expect HTTP 201 with the body `hello`.
Press Enter in the server terminal to close the service.

### First request in Kotlin

Use the same Maven project, downloaded JARs, and extracted ZIP. Put the
[Kotlin 2.3.10 command-line compiler](https://github.com/JetBrains/kotlin/releases/tag/v2.3.10)
on your `PATH`. Save this as `EchoServer.kt` in the project directory.

```kotlin
import coakka.http.Responses
import coakka.http.ServiceBuilder

fun main() {
    ServiceBuilder()
        .listen(host = "127.0.0.1", port = 0)
        .post(pattern = "/echo") { request ->
            Responses.bytes(request.bytes(), status = 201)
        }
        .start()
        .use { service ->
            println("Listening on http://127.0.0.1:${service.port}")
            println("Press Enter to stop.")
            readlnOrNull()
        }
}
```

Compile with `kotlinc` and run on macOS or Linux.

```sh
kotlinc -jvm-target 17 EchoServer.kt -classpath vendor/lib/coakka-http-runtime-jvm-2.5.1.jar -d echo-kotlin.jar
java "-Djava.library.path=vendor/coakka-http/native" -cp "echo-kotlin.jar:vendor/lib/*" EchoServerKt
```

In Windows PowerShell, use `"echo-kotlin.jar;vendor/lib/*"` as the classpath
in the `java` command. Send the same `/echo` request using the port printed
by the Kotlin server. It returns HTTP 201 with the body `hello`. Press Enter
to close the service.

## Compatibility and versions

### Read the version

In `2.5.1`, the first two numbers identify Core generation `2.5`. The final
`1` identifies the first JVM connector revision for that generation. Each
native ZIP includes Core SDK `2.5.0` with C ABI 10. [Version and SDK compatibility](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/docs/versions.md)

### Requirements

The library supports Java 8 or newer and targets Java 8 bytecode. Use JDK 17
for the examples below. Install the package with Maven or Gradle. Pick the native ZIP for the operating system and architecture of
the JVM that will run your app. Check the architecture with
`java -XshowSettings:properties -version` and look for `os.arch`.

| Platform | JVM architecture | Native ZIP classifier |
| --- | --- | --- |
| macOS 11 or newer | ARM64 | `macos-aarch64` |
| Linux, glibc 2.28 or newer | ARM64 | `linux-aarch64` |
| Linux, glibc 2.28 or newer | x86-64 | `linux-x86_64` |
| Windows | ARM64 | `windows-aarch64` |
| Windows | x64 | `windows-x86_64` |

On WSL2, use the Linux classifier for the JVM running inside WSL2.

## Upgrade or migrate

Update the Maven or Gradle dependency and its matching native ZIP classifier together.
Replace the previous native directory before restarting the JVM. Rebuild
the application and run the protocol examples with the new version. [Release notes](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/jvm/RELEASE_NOTES.md)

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

Prepare a handler binding, then use generation-checked rebind for a standalone route. Use route publication for a structural update. A request finishes with the handler
selected for its dispatch. Later dispatch follows the accepted replacement.
The listener, app host and selected profile determine the available controls.
[Handler swap and hot reload](https://github.com/phuong-tran/coakka-publish/blob/main/docs/coakka-http-runtime/guides/handler-swap-and-hot-reload.md)

Optional monitoring is off by default. Reserve its bounds at startup and
read the effective configuration through the connector's inspection API.

### Choose an HTTP version

`listen(host, port)` in the Java and Kotlin examples starts plain HTTP/1.1.
For HTTP/2 or HTTP/3, generate the
[local TLS files](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md#prepare-local-tls-files) and call
`listener(...)` with a `Listener`. Kotlin example:

```kotlin
import coakka.http.Listener
import coakka.http.ListenerProtocol
import coakka.http.ServiceBuilder
import coakka.http.TransportSecurity

val builder = ServiceBuilder().listener(
    Listener(
        bindAddress = "127.0.0.1",
        port = 8443,
        protocol = ListenerProtocol.HTTP_2,
        security = TransportSecurity.TLS,
        credentialGeneration = 1,
        credentialId = "local-example",
        certificateChainFile = "http-test-tls/server.pem",
        privateKeyFile = "http-test-tls/server.key",
    )
)
```

Register routes on `builder`, then start the service. Use
`ListenerProtocol.HTTP_3` to serve HTTP/3 over UDP. The complete
[Java](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/protocol-listeners/Server.java) and [Kotlin](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-http-runtime/protocol-listeners/Server.kt) examples show
both standalone choices.

[HTTP/1.1](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http1.md) · [HTTP/2](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http2.md) · [HTTP/3](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/http3.md) · [All 3 on one port](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/multi.md)

### Serve all 3 HTTP versions on one port

[Generate the local TLS files](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/README.md#prepare-local-tls-files) in your application directory. Use the same
JVM JAR, Kotlin standard library and native classifier setup as above.
On macOS or Linux, set these paths from the Maven project directory:

```sh
native_dir="$PWD/vendor/coakka-http/native"
connector_jar="$PWD/vendor/lib/coakka-http-runtime-jvm-2.5.1.jar"
kotlin_stdlib="$PWD/vendor/lib/kotlin-stdlib-2.3.10.jar"
```

For Gradle, use its resolved runtime classpath and the native directory created
by `unpackCoakkaNative`.

#### Java

Save as `MultiServer.java` in the application directory.

```java
import coakka.http.MultiProtocolListener;
import coakka.http.Responses;
import coakka.http.ServiceBuilder;

public class MultiServer {
    public static void main(String[] args) throws Exception {
        var listener = new MultiProtocolListener(
            "http-test-tls/server.pem", "http-test-tls/server.key",
            "local-example", 1, "127.0.0.1", 8443
        );
        try (var service = new ServiceBuilder()
                .multiProtocolListener(listener)
                .get("/hello", request -> Responses.text("hello"))
                .start()) {
            System.out.println("Listening on https://127.0.0.1:" + service.getPort() + "/hello");
            System.out.println("Press Enter to stop.");
            System.in.read();
        }
    }
}
```

```sh
java -Djava.library.path="$native_dir" \
  -cp "$connector_jar:$kotlin_stdlib" MultiServer.java
```

#### Kotlin

Save as `MultiServer.kt`. The named parameters identify the TLS files,
credential revision and shared address.

```kotlin
import coakka.http.Handler
import coakka.http.MultiProtocolListener
import coakka.http.Responses
import coakka.http.ServiceBuilder

fun main() {
    val listener = MultiProtocolListener(
        bindAddress = "127.0.0.1",
        port = 8443,
        credentialId = "local-example",
        credentialGeneration = 1,
        certificateChainFile = "http-test-tls/server.pem",
        privateKeyFile = "http-test-tls/server.key",
    )
    ServiceBuilder()
        .multiProtocolListener(listener)
        .get("/hello", Handler { Responses.text("hello") })
        .start()
        .use { service ->
            println("Listening on https://127.0.0.1:${service.port}/hello")
            println("Press Enter to stop.")
            readlnOrNull()
        }
}
```

```sh
kotlinc -jvm-target 17 -cp "$connector_jar:$kotlin_stdlib" MultiServer.kt -d classes
java -Djava.library.path="$native_dir" \
  -cp "classes:$connector_jar:$kotlin_stdlib" MultiServerKt
```

On Windows use `;` between classpath entries. [Verify all 3 versions with curl](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/guides/http-versions/multi.md) in a second
terminal. Each request returns `hello` with status 200 and its negotiated
version. Press Enter in the server terminal to close. Use a standalone
profile for features such as streaming, SSE and WebSocket.

### API reference

- [HTTP Runtime documentation](https://github.com/phuong-tran/coakka-samples/tree/main/docs/coakka-http-runtime)
- [Feature recipes and coverage](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md)
- [URL grammar and glossary](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/glossary.md)
- [Archived 1.0.0 feature recipes](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/kotlin/integration.md#4-try-the-http-features)

`ServiceBuilder` creates one service. Use Java's try-with-resources or
Kotlin's `use` to close it. `close()` stops admission and waits for in-flight
work within the configured deadline. If an admitted handler has yet to stop
and cleanup reports retained ownership, allow that handler to finish and
retry close.

### I/O backend

Before creating a service, Java and Kotlin can call
`RuntimeSupport.inspectRuntime()` to ask Core whether this system supports
io_uring. The returned `RuntimeInspection` includes the loaded ABI and
capabilities. Check `ioUringCompiled`, `ioUringProbed`, `ioUringSupported`
and `ioUringProbeError` separately. A skipped probe leaves support unverified.
If Core rejects the query, the call throws `HttpRuntimeException`.

Use `RuntimeSupport.capabilities()` to read only the loaded feature mask
without running a probe. Neither call starts a listener or selects a backend.

The runtime uses the default backend for your platform. On Linux you can
request io_uring explicitly.

```kotlin
ServiceBuilder()
    .ioBackend(IoBackend.IO_URING)
    .get("/health", Handler { Responses.empty() })
    .start()
    .use { service ->
        val info = service.runtimeInfo()
        println("requested=${info.ioUringRequested}")
        println("effective=${info.ioUringEffective}")
        println("fallback=${info.fallbackReason}")
    }
```

The runtime checks whether it can apply the request and uses the platform
default otherwise. Read `ioUringEffective` and `fallbackReason` to see the
backend in use and the outcome of your request.

### Supported service features

The service builder accepts nullable `Compression` intent for eligible buffered
responses; `Limits.transportTimeouts` groups header/body/keep-alive/protocol-idle
deadlines. The runtime resolves omitted/zero values and validates bounds. Streaming
remains unbuffered even when buffered GZIP is enabled. Read `effectiveLimits()`
for accepted deadlines, not the input values.

`service.routes` (Java: `service.getRoutes()`) returns a coherent immutable runtime
`RouteSnapshot`, independently of monitoring, not local registration declarations.
Outbound terminals provide named reason/phase/retry/certainty enums with raw values
preserved separately. Unknown values are `UNRECOGNIZED`; an HTTP error response
is still `OutboundReason.RESPONSE`, not a transport failure.

The same `Service` surface supports:

- HTTP/1.1, HTTP/2, and HTTP/3 listeners with plaintext, TLS, or mutual TLS as
  allowed by the selected protocol;
- buffered and incremental request bodies, including request trailers;
- buffered responses, response streams, response trailers, and SSE;
- WebSocket upgrade, ordered frame callbacks, ping/pong, and bounded close;
- static mounts, SPA fallback, and confined application-selected files;
- logical outbound targets with bounded DNS, pooling, TLS trust, mutual-TLS
  identity, cancellation, and terminal events;
- generation-checked handler rebinding and structural route publication;
- health, active liveness probes, route snapshots, and bounded monitoring.

Unsupported features fail explicitly. The connector does not emulate native
transport behavior.

### Lower-level Kotlin API

Use `httpRuntime {}` when the application needs direct event-lane control:

```kotlin
val runtime = httpRuntime {
    limits(RuntimeLimits(eventLoopThreads = 1))
    listener(Listener(port = 0))
    route(RuntimeRoute(id = 41, method = "POST", path = "/items/{id}"))
}

runtime.start()
try {
    when (val event = runtime.takeEvent(5_000)) {
        is RuntimeEvent.RequestReady ->
            runtime.respond(event.exchange, Responses.text("accepted", 202))
        else -> Unit
    }
} finally {
    runtime.close()
}
```

Java callers use `RuntimeConfiguration` and `createRuntime()` directly. Every
native lease is copied before the adapter call returns. No borrowed pointer crosses
the JVM boundary. Each blocking event lane permits one reader.

### Resource and failure behavior

Construction-time limits are finite. A zero field in `RuntimeLimits` selects a
bounded native default; it does not mean unbounded. The connector additionally
bounds projected headers, event items, byte values, worker queues, retained
stream items, monitor pages, and wait durations.

Native operation failures are reported as `HttpRuntimeException` with a typed
`ResultCode`. Asynchronous handler and stream failures enter the bounded service
error queue and remain available through `pollError()`.

Monitoring is disabled by default. Enabling it reserves fixed storage before
startup. Live policy changes are generation-checked and a rejected change
leaves the effective policy unchanged.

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

From a Samples checkout with JDK 17 and Maven, start one HTTP/1.1 server
with `bash run.sh coakka-http-runtime java` or `bash run.sh coakka-http-runtime kotlin`.
Request `http://127.0.0.1:8080/hello`, check for `hello` and press Ctrl+C.
The [listener guide](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#java-and-kotlin)
includes the Windows PowerShell commands and HTTPS modes.

- [Java Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-java/README.md) and [Kotlin Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-kotlin/README.md) trace an HTTP request through a local Runtime worker and a bounded Logger queue.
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

## License

Connector code, bindings, samples and documentation use the
[Apache License 2.0](https://github.com/phuong-tran/coakka-samples/blob/main/LICENSE).
Native SDK artifacts use the
[CoAkka Native Artifact License 1.2](https://github.com/phuong-tran/coakka-samples/blob/main/NATIVE-LICENSE.md).
See the package's file-scope license and notice files.
[Package licensing](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/package-licensing.md)

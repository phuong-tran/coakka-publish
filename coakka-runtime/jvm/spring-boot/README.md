# CoAkka Runtime Spring Boot Starter

![CoAkka](https://raw.githubusercontent.com/phuong-tran/coakka-samples/main/docs/common/assets/brand/coakka-logo.png)

**Your work. Your language. Connected.**

CoAkka Runtime connects named application handlers across languages and
processes for requests, replies and events. Register handlers as Spring beans and use the runtime managed by the application context.

[CoAkka Portal](https://coakka.io) · [Benchmarks](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-runtime/benchmark/README.md) · [Pi 5 replay guide](https://github.com/phuong-tran/coakka-publish/blob/main/docs/pi5-benchmark-quickstart.md) ·

[Technical support](mailto:support@coakka.io) ·
[General inquiries](mailto:contact@coakka.io)

[CoAkka HTTP Runtime](https://github.com/phuong-tran/coakka-publish/tree/main/coakka-http-runtime) serves frontends and HTTP APIs and makes outbound HTTP calls.
[CoAkka Logger](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-logger/README.md) provides bounded application logging with explicit acceptance and delivery outcomes.

## Contents

- [Overview](#overview)
- [Install and quickstart](#install-and-quickstart)
- [Compatibility and versions](#compatibility-and-versions)
- [Upgrade or migrate](#upgrade-or-migrate)
- [Features and guides](#features-and-guides)
  - [Connection strategy](#connection-strategy)
- [Deployment](#deployment)
- [Samples, benchmarks and support](#samples-benchmarks-and-support)
- [Sponsorship](#sponsorship)
- [License](#license)

## Overview

Annotate Spring beans with `@CoAkkaHandler` and call them through `CoAkkaRuntimeClient`.
Keep one context-owned runtime. The context closes it on shutdown.

| Choose | Maven artifact | Minimum Java |
| --- | --- | --- |
| [Java or Kotlin without a framework](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-runtime/jvm/README.md) | `runtime` | Java 8 |
| [Spring Boot](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-runtime/jvm/spring-boot/README.md) | `spring-boot-starter` | Java 17 |
| [Quarkus](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-runtime/jvm/quarkus/README.md) | `quarkus-extension` | Java 17 |

CoAkka is a polyglot ecosystem. **CoAkka Runtime** routes messages by target and
matches replies across languages. Envelopes carry payload and delivery
metadata. Bounded admission, deadlines and deadletters give callers explicit
outcomes. File Lane transfers bulk data and Stream Lane carries framed streams.
[Runtime guides](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/README.md)

**CoAkka HTTP Runtime** serves browser frontends and static assets, HTTP APIs,
and outbound HTTP calls. Standalone listeners cover HTTP/1.1, HTTP/2 and HTTP/3,
with streaming and profile-specific TLS/mTLS support. SSE and WebSocket use
HTTP/1.1. MultiProtocol serves buffered HTTP/1.1, HTTP/2 and HTTP/3 exchanges on
one HTTPS port. The HTTP Runtime includes bounded admission, optional monitoring
and live configuration on supported profiles.
[HTTP Runtime features and profile limits](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-http-runtime/reference/FEATURES.md)

**CoAkka Logger** provides bounded application logging with explicit admission
and delivery outcomes. For example, a browser-facing checkout service can use
HTTP Runtime for its API, call a Java pricing handler through CoAkka Runtime, and
record results with CoAkka Logger. Each product also works independently.
[Logger guide](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-logger/README.md) ·
[CoAkka Samples](https://github.com/phuong-tran/coakka-samples) ·
[CoAkka Publish](https://github.com/phuong-tran/coakka-publish)

## Install and quickstart

Use Maven Central. Add the dependency with Gradle Kotlin DSL or Maven.

~~~kotlin
implementation("io.github.phuong-tran.coakka:spring-boot-starter:3.3.2")
~~~

~~~xml
<dependency>
  <groupId>io.github.phuong-tran.coakka</groupId>
  <artifactId>spring-boot-starter</artifactId>
  <version>3.3.2</version>
</dependency>
~~~

Run the customer app from a CoAkka Samples checkout with JDK 17.

~~~sh
./gradlew -p coakka-runtime/scenarios/customer-crud/framework-registry :runtime:scenarios:customer-crud:spring-boot-starter-local:customer-app:bootRun
~~~

Open `http://localhost:8082`, create a customer and confirm it appears in the
list. Stop the foreground application with Ctrl-C.
[Framework sample](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/customer-crud/framework-registry/README.md#spring-boot)

On Windows, run the same task with the Gradle wrapper `gradlew.bat` in PowerShell.

## Compatibility and versions

Read connector versions as `MAJOR.MINOR.REVISION`. In `3.3.2`, `3.3` identifies
the Core generation and `2` identifies the second connector or adapter revision
on that Core. The published release uses Core build
`16bdd692faf918d1a959c073ad20318392659f4b`, ABI 1.

The starter runs on Java 17 or later and uses the JVM Runtime dependency in the same Maven
release. The application selects Spring Boot. Version 3.3.2 was qualified on Spring Boot
3.2.7, 3.4.13 and 3.5.16 in JVM mode.

The Runtime JAR bundles Core and JNI pairs for macOS ARM64, Linux ARM64 and
x86-64, and Windows ARM64 and x86-64. Linux requires glibc 2.36 or newer,
and macOS ARM64 requires macOS 13 or newer. The framework samples run on
a JVM. For native Windows ARM64, use an ARM64 JDK.
[Published packages and checksums](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/releases/2026-12-04-jvm-spring-quarkus-runtime-3.3.2-maven-central.md) ·
[Maven Central](https://central.sonatype.com/artifact/io.github.phuong-tran.coakka/spring-boot-starter/3.3.2)

## Upgrade or migrate

Keep the Maven group and artifact shown above. Update the version to the
release you intend to use, then rerun request/reply and shutdown with the
resolved dependency set. If the application declares both an adapter and
`runtime`, use the same published revision for both.
[Runtime changelog](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/CHANGELOG.md)

## Features and guides

### Connection strategy

Omit the strategy to use Core's persistent multiplexed TCP default.
Core 3.3 batches up to **8 remote calls per batch** and allows up to
**16 in-flight exchanges per multiplexed connection**. Read the accepted
strategy with `runtimeClient.startupConfig()`. Supply startup intent with
`coakka.runtime.tcp-connection-strategy` as described in the Spring Boot guide. Use the
normal Spring context lifecycle to recreate the runtime when changing the strategy.
[Connection strategy configuration](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/reference/connection-strategies.md)

### TCP and credentials

Core supports plaintext, TLS and mTLS. Runtime starts in plaintext when
security is omitted. Choose a security mode at startup and provide credentials
according to the owning guide. Same-mode credential reload follows the configured
reload policy. Changing security mode or connection strategy requires a new
runtime. Framework integrations should apply startup settings through their
application lifecycle.
[TLS and mTLS](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/reference/tls-and-mtls.md) · [CoAkka Runtime Spring Boot Starter integration guide](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/guides/coakka-spring-boot.md)

### Monitoring and hot reload

Optional monitoring collection is off by default. Set `coakka.runtime.monitor-enabled=true`
for a new Spring context. Check `runtimeClient.startupConfig()` for the accepted setting.
The JVM API can apply versioned route snapshots to a running runtime. Keep
framework-discovered handlers within the context that registered them.
[Runtime monitoring](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/operations/runtime-monitoring.md) ·
[Route snapshots](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/guides/runtime-cluster-routing.md#route-generation-discipline)

### File Lane

Use the JVM Runtime file-transfer APIs for bulk files. Follow the ownership,
cancellation and completion rules in the
[File Lane guide](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/guides/runtime-file-transfer.md).

### Stream Lane

Use the JVM Runtime streaming APIs for framed streams and follow the
[Stream Lane guide](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/guides/runtime-streaming.md).

## Deployment

Use the application on a LAN, in containers or Kubernetes, on bare metal or VMs,
or on an edge host with a supported OS, architecture and JDK. Check framework
and platform floors before deploying. Give the application writable storage
for its native loader and configure reachable endpoints for peer connections.
When overriding the loader cache with `-Dcoakka.runtime.nativeDir=<path>`,
use a trusted directory writable only by the application owner. On POSIX
systems use mode `0700` for an existing cache directory. Use an ASCII-only
absolute cache path for native Windows x64 on Java 8.
[Platform and deployment evidence](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/reference/runtime-package-platform-evidence.md) ·
[Cluster routing](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/guides/runtime-cluster-routing.md)

## Samples, benchmarks and support

- [CoAkka Runtime Spring Boot Starter integration guide](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/guides/coakka-spring-boot.md)
- [CoAkka Samples](https://github.com/phuong-tran/coakka-samples)
- [Runtime benchmark](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-runtime/benchmark/README.md) · [Reproduce the benchmark](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-runtime/benchmark/reproduction/README.md)
- [AI-assisted integration](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/guides/ai-assisted-integration.md)
- Ask for technical help at [support@coakka.io](mailto:support@coakka.io) or use [CoAkka support](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/contact-and-support.md).
- For general inquiries, write to [contact@coakka.io](mailto:contact@coakka.io).

## Sponsorship

[Support CoAkka on GitHub Sponsors](https://github.com/sponsors/phuong-tran).
Send sponsorship or licensing inquiries to [contact@coakka.io](mailto:contact@coakka.io).

## License

The JVM connector and adapters use Apache License 2.0 for their language-level
code. Bundled native artifacts use the CoAkka Native Artifact License.
Free for application use, including commercial and production use.
[Sample and connector license](https://github.com/phuong-tran/coakka-samples/blob/main/LICENSE) · [Native artifact license](https://github.com/phuong-tran/coakka-samples/blob/main/NATIVE-LICENSE.md) ·
[Package licensing map](https://github.com/phuong-tran/coakka-samples/blob/main/docs/common/package-licensing.md)

# CoAkka Logger for Java and Kotlin

CoAkka Logger gives JVM applications a bounded queue for log records.
The application can check whether each write was accepted, read the
records and decide how to handle a full queue.

## Maven Central

Use [`io.github.phuong-tran.coakka:logger:1.2.2`](https://central.sonatype.com/artifact/io.github.phuong-tran.coakka/logger/1.2.2)
with Java 8 or later. The JAR includes native Logger `1.2.1+f50756ebff0d`
for Linux and Windows on x86-64 and ARM64, and macOS on ARM64.
`JvmLogger.readLoggerInfo()` reports the native version `1.2.1` and
ABI 10. See the [JVM release record](../../docs/coakka-logger/releases/2026-08-17-logger-jvm-maven-central-1.2.2.md)
for the JAR checksum, supported JDKs and Maven and Gradle declarations.

## Run the samples

Use JDK 17 for the [Java and Kotlin samples](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-logger/jvm).
Run these commands from the root of a full Samples checkout.

```sh
bash run.sh coakka-logger java basic
bash run.sh coakka-logger kotlin basic
bash run.sh coakka-logger java pressure
bash run.sh coakka-logger kotlin pressure
```

The basic run reads one record and prints `emitted=1 delivered=1 dropped=0`.
The pressure run checks `RECORD_TOO_LARGE` separately, then fills two slots
and counts six `QUEUE_FULL` refusals. Both programs read the accepted
records before closing Logger. [Read the counters](../README.md#read-the-counters-precisely)
to distinguish queue reads from successful output and durable storage.

The [Java Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-java/README.md)
and [Kotlin Stock API](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-runtime/scenarios/stock-api-kotlin/README.md)
show how an application handles a full queue while answering HTTP requests.

## Archived packages

The [release directories](../../logger/jvm/releases/) use the native build in their names.
The [older static distribution](../../logger/jvm/releases/1.2.1+f50756ebff0d/README.md)
used `coakka.logger:coakka-jvm-native-logger:1.2.1-gf50756ebff0d`.
To move an application to Maven Central, replace that dependency with
`io.github.phuong-tran.coakka:logger:1.2.2`, refresh dependency locks and
rerun the one-record check. Keep the archived JARs with their own
`manifest.json`, `SHA256SUMS` and `CONSUMING.md`.

[Logger guide](../../docs/coakka-logger/README.md) ·
[Package licensing](../../docs/common/package-licensing.md) ·
[Technical support](mailto:support@coakka.io) ·
[CoAkka GitHub Sponsors](https://github.com/sponsors/phuong-tran)

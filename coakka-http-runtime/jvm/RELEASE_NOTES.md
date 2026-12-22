# CoAkka HTTP Runtime for Java and Kotlin 2.5.1

Version 2.5.1 is the first JVM connector revision on Core generation **2.5**.
It uses native SDK **2.5.0**, C ABI **10** and supports Java **8** or newer.
The Java/Kotlin examples use JDK 17 and Kotlin 2.3.10.

Use `io.github.phuong-tran.coakka:coakka-http-runtime-jvm:2.5.1` for the
managed JAR. Use the same version for the native ZIP classifier matching
your JVM architecture and operating system. The [JVM guide](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/jvm/README.md)
covers Maven, Gradle, native setup and the first request.

Java and Kotlin callers can now use `RuntimeSupport.inspectRuntime()` to
check backend support before starting a service. To see which backend a
running service uses, call `service.runtimeInfo()`.

Replace the previous native directory before restarting the JVM. Core 2.5
resumes reading the next HTTP/1.1 request when a streamed upload finishes
after a pause at the request buffer limit. The Java and Kotlin APIs share
the updated handling of single headers and buffered responses.

The benchmark page identifies the connector version used in each published run.

[CoAkka Portal](https://coakka.io) ·
[Samples](https://github.com/phuong-tran/coakka-samples) ·
[HTTP Runtime benchmarks](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/benchmark/README.md) ·
[GitHub Sponsors](https://github.com/sponsors/phuong-tran)

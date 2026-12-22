# CoAkka HTTP Runtime 2.5.1

## Install a connector

| Host | Version and distribution | Guide |
| --- | --- | --- |
| Python | [2.5.1 on PyPI](https://pypi.org/project/coakka-http-runtime-python/2.5.1/) | [Python](../python/README.md) |
| C# | [CoAkka.Http.Runtime 2.5.1 on NuGet](https://www.nuget.org/packages/CoAkka.Http.Runtime/2.5.1) | [C#](../csharp/README.md) |
| Node.js | [2.5.1 on npm](https://www.npmjs.com/package/coakka-http-runtime-node/v/2.5.1) | [Node.js and Bun](release-2.5.1-node-bun.md) |
| Bun | [2.5.1 on npm](https://www.npmjs.com/package/coakka-http-runtime-bun/v/2.5.1) | [Bun](../javascript/README.md) |
| Java and Kotlin | [2.5.1 on Maven Central](https://repo.maven.apache.org/maven2/io/github/phuong-tran/coakka/coakka-http-runtime-jvm/2.5.1/) | [JVM](../jvm/README.md) |
| Go | [v2.5.1 on GitHub](https://github.com/phuong-tran/coakka-http-runtime-go/releases/tag/v2.5.1) | [Go and cgo](../go/README.md) |
| Swift | [v2.5.1 on GitHub](https://github.com/phuong-tran/coakka-http-runtime-swift/releases/tag/v2.5.1) | [SwiftPM](../swift/README.md) |

These seven packages use SDK 2.5.0 and C ABI 10.

## Reusing HTTP/1.1 connections

When a streamed upload fills the request queue, Core can pause socket
reads. Core 2.5 resumes reads after the application consumes the upload
and the connection is reusable. A client can receive the complete reply
and send its next request on that same connection.

## Upgrading an application

- **Python**. Install `coakka-http-runtime-python==2.5.1`. The wheels
  bundle SDK 2.5.0. Keep your existing imports and Python API calls.
- **C#**. Upgrade `CoAkka.Http.Runtime` without changing the namespace.
  Use `WithLimits` to configure startup limits and `HttpService.ReadLimits()`
  to see which limits Core accepted. The [C# changelog](../csharp/CHANGELOG.md)
  covers gzip, monitoring and route updates.
- **Node.js and Bun**. Upgrade the package for your runtime. Omit
  `Limits.connectionTimeoutBatchSize` to let Core choose how many connections
  it checks in a timeout batch. See the [npm release notes](release-2.5.1-node-bun.md).
- **Java and Kotlin**. Match the version of the JAR and the native ZIP
  for the JVM platform. Call `RuntimeSupport.inspectRuntime()` to check
  support before creating a service. See the [JVM release notes](../jvm/RELEASE_NOTES.md).
- **Go**. Keep the `/v2` module path. Download the SDK for your platform
  from the same GitHub release, verify its checksum, update the headers
  and shared library together, then rebuild with cgo. See the
  [Go changelog](../go/CHANGELOG.md).
- **Swift**. Pin the package to `2.5.1` and run `swift package resolve`.
  Keep the `CoAkkaHttp` import. See the [Swift examples](../swift/README.md).

## Download checksums

Compare the SHA-256 of the downloaded file with the entry for your package
and platform before extracting it. For Python, use the five wheel filenames
and SHA-256 values in the [PyPI package record](../../package-manager/pypi/current.json).
For NuGet, the digest below covers the package served by the registry.
The Go release supplies the native SDK separately from the Go module.

| Distribution | File | SHA-256 |
| --- | --- | --- |
| NuGet | `coakka.http.runtime.2.5.1.nupkg` | `ed0083e46af88ac18d0810829051c483f6461f5c671ee18a88ac1e3354541de1` |
| npm | `coakka-http-runtime-node-2.5.1.tgz` | `831fa3fcb73ab35fe80f86fff0144897fdf8477c520dc691ad3bd43de7bace0c` |
| npm | `coakka-http-runtime-bun-2.5.1.tgz` | `a4f5dc3d4a10c9f7e9c08f5f475a96ebb635dad48b5f844192fe33400c7b8eff` |
| Maven Central | `coakka-http-runtime-jvm-2.5.1-linux-aarch64.zip` | `361af8c49d57e0b5e43f84e9c8370aa056f6d3f9a0926fafde04e7c04815ab45` |
| Maven Central | `coakka-http-runtime-jvm-2.5.1-linux-x86_64.zip` | `e1ddc4b9cee0faecc26ebe8db9239dbc5afe950b9ec039263cac708e0a839bea` |
| Maven Central | `coakka-http-runtime-jvm-2.5.1-macos-aarch64.zip` | `3ac8d2141cd43fc3879f78640d3b8ad051ee4bdd2a87a8ae3e3f36b5b90f621b` |
| Maven Central | `coakka-http-runtime-jvm-2.5.1-windows-aarch64.zip` | `4e2127fab253e646672485c09e2aaf12b473fe4fab8ec8d3c87cb673a4295cb1` |
| Maven Central | `coakka-http-runtime-jvm-2.5.1-windows-x86_64.zip` | `242957f21b41817ea26d1385fa37439e0fb2782e9357a110ce2ae5bc8d19d6cd` |
| Maven Central | `coakka-http-runtime-jvm-2.5.1.jar` | `2d198490ef579cb25ed291227d494e73e5a7fe4e2392183cefb12529efe2ba14` |
| Go release | `coakka-http-runtime-native-2.5.0-linux-aarch64.tar.gz` | `e2b992714a187404498126fc42d0d6d0132925a28deb07c8b76c5b43045d7f48` |
| Go release | `coakka-http-runtime-native-2.5.0-linux-x86_64.tar.gz` | `5ec2ae9c9dfd8e9950cb453294342ebd1d1a2ab59b680fd50747435365f42cb1` |
| Go release | `coakka-http-runtime-native-2.5.0-macos-aarch64.tar.gz` | `321efe7f5930785ffbfb41dd33c8df3b1c8d8a42b21d486b09a34e12eb92f1b2` |
| Go release | `coakka-http-runtime-native-2.5.0-windows-aarch64.tar.gz` | `27dfea80e6b7a3f7ec82b3a3ee901e7080f9bd8a56202b586ced2d8530df14af` |
| Go release | `coakka-http-runtime-native-2.5.0-windows-x86_64.tar.gz` | `e1afcda061702d27338f588dc927738b9ffc8bbdd1d51290f7fe62f93b79c09f` |
| Swift release | `coakka-http-runtime-swift-2.5.1.zip` | `247a66a7075f36b56662760cdf292a3eb8a00d705ef9652a819fc237df3d575d` |

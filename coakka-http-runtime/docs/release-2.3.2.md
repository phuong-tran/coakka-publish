# CoAkka HTTP Runtime connector release 2.3.2

Node.js, Bun, Python, C#, Go, Swift and Java/Kotlin are available at
connector revision 2 on Core generation 2.3. They use native SDK 2.3.0
and C ABI 10. See the [coordinated changelog and checksums](../../docs/coakka-http-runtime/releases/2026-12-05-connectors-2.3.2.md)
and [package catalog](../README.md) for all seven connectors.

## Node.js and Bun

- The README starts with what the native-backed HTTP server and client can
  do in Node.js and Bun. It links to the portal, published benchmark,
  replay guide and the other CoAkka products.
- The package homepage now points to the CoAkka Portal. The README includes
  deployment, support and sponsorship information.
- JavaScript, TypeScript declarations and all five platform binaries match
  2.3.1. Node.js 22 and Bun 1.2.22 remain the minimum versions.

Upgrade with the package for your app host and commit the resulting lockfile.

```sh
npm install coakka-http-runtime-node@2.3.2
bun add coakka-http-runtime-bun@2.3.2
```

[CoAkka Portal](https://coakka.io) ·
[Node.js and Bun guide](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/javascript/README.md) ·
[Current Pi 5 benchmarks](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/benchmark/README.md) ·
[Pi 5 replay guide](https://github.com/phuong-tran/coakka-publish/blob/main/docs/pi5-benchmark-quickstart.md)

# CoAkka HTTP Runtime Inspect 2.5.0

Inspect is a standalone browser tool for exploring a local HTTP service.
It includes HTTP Runtime Core 2.5. Select your platform and verify the
archive against [SHA256SUMS](SHA256SUMS) before extracting it.

| Platform | Download |
| --- | --- |
| Linux ARM64 | [coakka-http-runtime-inspect-2.5.0-linux-aarch64.tar.gz](coakka-http-runtime-inspect-2.5.0-linux-aarch64.tar.gz) |
| macOS ARM64 | [coakka-http-runtime-inspect-2.5.0-macos-aarch64.tar.gz](coakka-http-runtime-inspect-2.5.0-macos-aarch64.tar.gz) |

The [manifest](manifest.json) records the source revision, the two archive
hashes and the SDK 2.5.0 libraries loaded by the separate test service.
The installed checks covered startup, browser assets, authenticated
connection, refusal, refresh, OpenAPI export, route requests, reconnect
and shutdown on a Raspberry Pi 5 and an ARM64 Mac. The Linux archive
also passed the installed checks under glibc 2.28 on the Pi.

With the [Node.js 2.5.1 service](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/inspect/README.md),
both hosts returned `200 hello` for `GET /hello` and exported OpenAPI 3.0.3.
See the [installation guide](../../README.md#install) and [walkthrough](../../walkthrough.md).

# CoAkka on npm

For new Runtime applications, use the `coakka-runtime-*` package for your host.
Existing applications can update their `coakka-v2-connector-*` dependency to
3.4.1 and keep their imports. Electron gets Core from its exact dependency
on `coakka-runtime-node@3.4.1`. The three linked Runtime samples pin 3.4.1.

<!-- package-catalog -->

### CoAkka Runtime

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| Node.js | [`npm install coakka-runtime-node@3.4.1`](https://www.npmjs.com/package/coakka-runtime-node/v/3.4.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/node/registry-basic) |
| Bun | [`bun add coakka-runtime-bun@3.4.1`](https://www.npmjs.com/package/coakka-runtime-bun/v/3.4.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/bun/registry-basic) |
| Electron | [`npm install coakka-runtime-electron@3.4.1`](https://www.npmjs.com/package/coakka-runtime-electron/v/3.4.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/electron/registry-basic) |
| Node.js (existing install name) | [`npm install coakka-v2-connector-node@3.4.1`](https://www.npmjs.com/package/coakka-v2-connector-node/v/3.4.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/releases/2026-12-14-npm-node-bun-electron-runtime-3.4.1.md#install-or-upgrade) |
| Bun (existing install name) | [`npm install coakka-v2-connector-bun@3.4.1`](https://www.npmjs.com/package/coakka-v2-connector-bun/v/3.4.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/releases/2026-12-14-npm-node-bun-electron-runtime-3.4.1.md#install-or-upgrade) |
| Electron (existing install name) | [`npm install coakka-v2-connector-electron@3.4.1`](https://www.npmjs.com/package/coakka-v2-connector-electron/v/3.4.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/blob/main/docs/coakka-runtime/releases/2026-12-14-npm-node-bun-electron-runtime-3.4.1.md#install-or-upgrade) |

### CoAkka HTTP Runtime

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| Node.js | [`npm install coakka-http-runtime-node@2.5.1`](https://www.npmjs.com/package/coakka-http-runtime-node/v/2.5.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#nodejs-or-bun) |
| Bun | [`bun add coakka-http-runtime-bun@2.5.1`](https://www.npmjs.com/package/coakka-http-runtime-bun/v/2.5.1) | [Run the sample](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#nodejs-or-bun) |

### CoAkka Logger

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| Node.js | [`npm install coakka-logger-node@1.2.7`](https://www.npmjs.com/package/coakka-logger-node/v/1.2.7) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-logger/node/basic) |
| Bun | [`bun add coakka-logger-bun@1.2.7`](https://www.npmjs.com/package/coakka-logger-bun/v/1.2.7) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-logger/bun/basic) |
| Electron | [`npm install coakka-logger-electron@1.2.7`](https://www.npmjs.com/package/coakka-logger-electron/v/1.2.7) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-logger/electron/basic) |

<!-- /package-catalog -->

[Current packages across all channels](../../docs/common/current-packages.md)
 · [HTTP Runtime 2.5.1 and checksums](../../coakka-http-runtime/docs/release-2.5.1.md#download-checksums)
 · [Runtime release and platform evidence](../../docs/coakka-runtime/releases/2026-12-14-npm-node-bun-electron-runtime-3.4.1.md)

For earlier versions and migration instructions, use the
[Runtime changelog](../../docs/coakka-runtime/CHANGELOG.md).

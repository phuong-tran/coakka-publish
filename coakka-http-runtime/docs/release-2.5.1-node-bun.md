# CoAkka HTTP Runtime 2.5.1 for Node.js and Bun

Use `coakka-http-runtime-node@2.5.1` for Node.js and
`coakka-http-runtime-bun@2.5.1` for Bun. Each package bundles the native
libraries from SDK 2.5.0 with C ABI 10. Existing applications keep their
imports. The optional `Limits.connectionTimeoutBatchSize` setting controls
how many connections Core checks per timeout batch. Omit it to keep the
automatic selection. JavaScript and TypeScript use the same option.

Services now use a smaller internal request representation. An outbound-only
client can wait without polling for inbound requests when it starts with
an empty route table. It remains alive until you close it and starts
reading before it submits the first live route publication.

Core 2.5 resumes reading an HTTP/1.1 connection after a streamed upload
fills the request buffer and the application consumes the body. A client
can send the next request on that connection after it receives the full
response.

Core also completes explicit zero-length HTTP/1.1 bodies across multiple
reads and observes a close decision before processing the next request.
An HTTP/2 upload can time out independently of other active streams.
Shutdown releases cancelled work held by Core while preserving outstanding
application leases. Windows no longer reports a wake for an empty channel.

Update the dependency and lockfile, restart the application and verify
request handling and shutdown on the protocols you use. The
[Node.js and Bun guide](https://github.com/phuong-tran/coakka-publish/blob/main/coakka-http-runtime/javascript/README.md)
includes the install commands and a complete example.

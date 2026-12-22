# HTTP Runtime Inspect walkthrough

Inspect is a standalone, Swagger-like browser for local development. Connect
it to an inspection-enabled service to browse declared routes, send a real
request and export an OpenAPI 3.0.3 document.

Use Inspect **2.5.0** for macOS ARM64 and the **2.5.1** Node.js connector.
The [SDK tests](#build-and-test-against-the-native-sdk) use **2.5.0**.
Run the commands from a checkout of
[coakka-publish](https://github.com/phuong-tran/coakka-publish).

![Inspect connected to the local demo service with a documented GET /hello route](assets/macos-inspect-routes.png)

## Start a documented service

Use the [Node.js 2.5.1 sample](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/inspect/README.md#start-the-sample-service)
to start a loopback service with `GET /hello`. Set `WORK` to the absolute
path of the sample directory containing `inspect.token`. Keep the
service running while you use Inspect.

## Connect, send a request and export OpenAPI

In a second terminal, set `PUBLISH` to the absolute checkout path and `WORK`
to the sample directory. Verify the macOS archive, then start
Inspect with the same bearer file.

```sh
ARCHIVE=coakka-http-runtime-inspect-2.5.0-macos-aarch64.tar.gz
ARCHIVES="$PUBLISH/coakka-http-runtime/inspect/releases/2.5.0"
(cd "$ARCHIVES" && grep "  $ARCHIVE\$" SHA256SUMS | shasum -a 256 -c)
mkdir "$WORK/inspect"
tar -xzf "$ARCHIVES/$ARCHIVE" -C "$WORK/inspect"
"$WORK/inspect/bin/coakka-http-runtime-inspect" serve \
  --bearer-file "$WORK/inspect.token" \
  --listen-host 127.0.0.1 --listen-port 8080 --timeout-ms 3000
```

1. Open `http://127.0.0.1:8080`. Enter `127.0.0.1` and port `9000`, then click **Connect**.
2. Select **GET /hello** in the route table. Inspect shows the response schema declared by the app.
3. Keep **Origin target** set to `/hello` and click **Send request**. Expect **Target HTTP 200** and body bytes `68656c6c6f` (UTF-8 `hello`).
4. Click **OpenAPI JSON** in the page header to view or save the document. The exported `paths` contains `/hello`. You can import the JSON into a local Swagger UI instance.

![Animated capture of connecting, selecting GET /hello and receiving Target HTTP 200](assets/macos-inspect-walkthrough.gif)

If connection fails, check that the target is running on port 9000 and that
both processes read the same bearer file. Stop both processes with Ctrl-C
and delete the generated `inspect.token` file when finished.

## Build and test against the native SDK

Follow the [installed C and C++ test guide](../runtime-test/README.md#build-and-run)
with SDK 2.5.0. These tests run a separate native application and do not
require the browser service. The default suite passed 16/16 cases on
macOS ARM64 and on a Raspberry Pi 5.

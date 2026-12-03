/** Direct Bun.serve comparator carried forward from the paired benchmark. */
import { createHash } from "node:crypto";
import { readFileSync, realpathSync } from "node:fs";
import { fileURLToPath } from "node:url";

const port = Number(process.argv[2]);
if (!Number.isInteger(port) || port < 1 || port > 65_535) {
  throw new RangeError("usage: bun-direct.mjs <port>");
}
const body = Buffer.from("0123456789abcdef0123456789abcdef", "ascii");
const stopped = new Promise((resolve) => {
  process.once("SIGINT", resolve);
  process.once("SIGTERM", resolve);
});

const path = realpathSync(fileURLToPath(import.meta.url));
const digest = createHash("sha256").update(readFileSync(path)).digest("hex");
console.log(`identity-fixture=${path}\t${digest}`);

const server = Bun.serve({
  hostname: "127.0.0.1",
  port,
  development: false,
  fetch(request) {
    if (request.method === "GET" && new URL(request.url).pathname === "/fixed") {
      // Each exchange creates its own Response with the shared payload bytes.
      return new Response(body, { headers: { "content-type": "application/octet-stream" } });
    }
    return new Response("not found", { status: 404 });
  },
});
await stopped;
await server.stop(false);
console.log("benchmark-shutdown=pass");

/** Fixed-response framework and CoAkka applications for Node.js and Bun. */

import fs from "node:fs";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

function identify(kind, url) {
  const file = fs.realpathSync(fileURLToPath(url));
  const digest = crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
  console.log(`identity-${kind}=${file}\t${digest}`);
}

const BODY = Buffer.from("0123456789abcdef0123456789abcdef", "ascii");
const mode = process.argv[2];
const port = Number(process.argv[3]);
if (!Number.isInteger(port) || port < 1 || port > 65_535) {
  throw new RangeError("usage: server.mjs <mode> <port>");
}

/** Register before startup; shutdown completion is checked by the driver. */
function stopSignal() {
  return new Promise((resolve) => {
    process.once("SIGINT", resolve);
    process.once("SIGTERM", resolve);
  });
}
const stopped = stopSignal();

/** The same public host-inlined path and installed native pair as the samples. */
/** Real Express routing; no logging or optional identification header. */
async function expressServer() {
  const { default: express } = await import("express");
  identify("module", import.meta.resolve("express"));
  const app = express();
  app.disable("x-powered-by");
  app.get("/fixed", (_request, response) => {
    response.type("application/octet-stream").send(BODY);
  });
  const server = app.listen(port, "127.0.0.1");
  await stopped;
  await new Promise((resolve, reject) =>
    server.close((error) => (error ? reject(error) : resolve())),
  );
}

/** Real Fastify routing with logging disabled for the fixed workload. */
async function fastifyServer() {
  const { default: Fastify } = await import("fastify");
  identify("module", import.meta.resolve("fastify"));
  const app = Fastify({ logger: false });
  app.get("/fixed", (_request, reply) => reply.type("application/octet-stream").send(BODY));
  await app.listen({ host: "127.0.0.1", port });
  await stopped;
  await app.close();
}

/** Elysia owns dispatch; the payload matches all other lanes byte for byte. */
async function elysiaServer() {
  const { Elysia } = await import("elysia");
  identify("module", import.meta.resolve("elysia"));
  const app = new Elysia()
    .get(
      "/fixed",
      () =>
        new globalThis.Response(BODY, {
          headers: { "content-type": "application/octet-stream" },
        }),
    )
    .listen({ hostname: "127.0.0.1", port });
  await stopped;
  await app.stop();
}

/** Hono routing on its documented Bun host, not a Bun.serve-only comparison. */
async function honoServer() {
  const { Hono } = await import("hono");
  identify("module", import.meta.resolve("hono"));
  const app = new Hono();
  app.get("/fixed", (context) =>
    context.body(BODY, 200, { "content-type": "application/octet-stream" }),
  );
  const server = Bun.serve({ hostname: "127.0.0.1", port, fetch: app.fetch });
  await stopped;
  await server.stop(false);
}
identify("fixture", import.meta.url);
switch (mode) {
  case "express":
    await expressServer();
    break;
  case "fastify":
    await fastifyServer();
    break;
  case "elysia":
    await elysiaServer();
    break;
  case "hono":
    await honoServer();
    break;
  default:
    throw new Error(`unsupported JavaScript lane: ${mode}`);
}
console.log("benchmark-shutdown=pass");

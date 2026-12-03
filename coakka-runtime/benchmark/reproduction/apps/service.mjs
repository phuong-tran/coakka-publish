// Service fixture for the installed Node.js and Bun connectors. The controller
// owns load generation, CPU affinity and timing.
import assert from 'node:assert/strict';
import { closeSync, openSync, readFileSync, readSync, realpathSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';

const [kind, portText, replyText] = process.argv.slice(2);
assert.equal(process.argv.length, 5);
assert.ok(kind === 'node' || kind === 'bun');
assert.ok(Object.keys(process.env).every(key => !key.toUpperCase().startsWith('COAKKA_')));
assert.equal(process.env.UV_THREADPOOL_SIZE, undefined);
const port = Number(portText);
const replySize = Number(replyText);
assert.ok(Number.isSafeInteger(port) && port > 0 && port < 65536);
assert.ok(Number.isSafeInteger(replySize) && replySize > 0 && replySize <= 1048576);

const api = await import(`coakka-runtime-${kind}`);
const Client = kind === 'node' ? api.NodeRuntimeClient : api.BunRuntimeClient;
const response = Buffer.alloc(replySize, 0x78);
const server = new Client(api.RuntimeLibraryResolver.resolve(), {
  systemName: 'benchmark-service',
  nodeId: 'benchmark-service',
  queueCapacity: 256,
  routes: [{
    target: 'svc.echo',
    endpoints: [{ host: '127.0.0.1', port, flags: api.EndpointFlag.LOCAL }],
  }],
  network: api.networkNode('127.0.0.1', port, '127.0.0.1'),
});

const scratch = Buffer.allocUnsafe(65536);
function hashFile(path) {
  const descriptor = openSync(path, 'r');
  const hash = createHash('sha256');
  try {
    for (;;) {
      const count = readSync(descriptor, scratch, 0, scratch.length, null);
      if (count === 0) break;
      hash.update(scratch.subarray(0, count));
    }
    return hash.digest('hex');
  } finally {
    closeSync(descriptor);
  }
}

function identity() {
  const modulePath = realpathSync(fileURLToPath(import.meta.resolve(`coakka-runtime-${kind}`)));
  const root = dirname(dirname(modulePath));
  const work = dirname(fileURLToPath(import.meta.url));
  const expected = JSON.parse(readFileSync(join(work, 'inputs.json'), 'utf8'));
  for (const [name, sha256] of Object.entries(expected.packages[kind].files)) {
    assert.equal(hashFile(join(root, name)), sha256, name);
  }
  const manifest = JSON.parse(readFileSync(join(root, 'native-manifest.json'), 'utf8'));
  const mapped = new Set(readFileSync('/proc/self/maps', 'utf8').split('\n')
    .map(line => line.match(/^\S+\s+\S+\s+\S+\s+\S+\s+\d+\s+(.*)$/)?.[1])
    .filter(path => path?.startsWith('/'))
    .map(path => path.replace(/\\([0-7]{3})/g, (_, octal) => String.fromCharCode(parseInt(octal, 8)))));
  const loaded = {};
  for (const role of ['runtime', 'bridge', 'values']) {
    const entry = manifest.targets['linux-aarch64'][role];
    const path = realpathSync(join(root, 'native/linux-aarch64', entry.file));
    assert.ok(mapped.has(path), `image not mapped: ${role}`);
    assert.equal([...mapped].filter(value => value.endsWith('/' + entry.file)).length, 1);
    assert.equal(hashFile(path), entry.sha256);
    loaded[role] = { path, sha256: entry.sha256 };
  }
  const executable = realpathSync('/proc/self/exe');
  return {
    modulePath,
    moduleSha256: hashFile(modulePath),
    executable,
    executableSha256: hashFile(executable),
    fixtureSha256: hashFile(fileURLToPath(import.meta.url)),
    loaded,
  };
}

const input = createInterface({ input: process.stdin, crlfDelay: Infinity });
try {
  // Business bytes are fixture-owned and immutable for the service lifetime.
  // The ordinary connector path retains its required ownership copies. No
  // request counter, payload comparison or profiling work enters this handler.
  server.registerPayloadHandler('svc.echo', () => response);
  const startup = server.runtimeStartupConfigSnapshot();
  const info = server.runtimeInfoSnapshot();
  assert.equal(info.gitCommit, '16bdd692faf918d1a959c073ad20318392659f4b');
  assert.equal(startup.requestedCpuPolicy, 0);
  assert.deepEqual(startup.selectedCpuIds, [0, 1]);
  assert.equal(startup.connection.mode, 3);
  assert.equal(startup.connection.explicitlyConfiguredFields, 0);
  assert.equal(startup.delivery.requestMode, 2);
  assert.equal(startup.delivery.responseMode, 2);
  assert.equal(startup.delivery.remoteBatchMaxCalls, 8);
  const admitted = identity();
  console.log(JSON.stringify({ control_schema: 1, phase: 'ready', port, startup, info, identity: admitted }));
  const command = await input[Symbol.asyncIterator]().next();
  assert.equal(command.done, false);
  assert.equal(command.value, 'stop');
  const stats = server.snapshotStats();
  const start = performance.now();
  await server.close();
  assert.deepEqual(identity(), admitted);
  console.log(JSON.stringify({
    control_schema: 1,
    phase: 'stopped',
    delivered: stats.deliveredRequests,
    closeMs: performance.now() - start,
  }));
} finally {
  input.close();
  await server.close();
}

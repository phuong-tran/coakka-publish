import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, realpathSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';
import { app } from 'electron';
import {
  ElectronRuntimeIntentBridge, EndpointFlag, networkNode,
} from 'coakka-runtime-electron';

const root = dirname(fileURLToPath(import.meta.url));
const [portArg, sizeArg, data] = process.argv.slice(2);
const [port, size] = [portArg, sizeArg].map(Number);
assert.ok([32, 1048576].includes(size));
assert.ok(port > 0 && port <= 65535 && Number.isInteger(port));
const payload = { data: 'x'.repeat(size - 11) };
assert.equal(Buffer.byteLength(JSON.stringify(payload)), size);

// Xvfb supplies the display required by the Electron main process.
app.disableHardwareAcceleration();
app.setPath('userData', data);
app.setPath('sessionData', data);
app.on('window-all-closed', () => {});
const control = createInterface({ input: process.stdin, terminal: false });
const commands = control[Symbol.asyncIterator]();
const target = 'svc.echo';
const type = 'benchmark.echo.json.v1';
let bridge;

function phase(name, fields = {}) {
  console.log(JSON.stringify({ control_schema: 1, phase: name, ...fields }));
}

async function expect(command) {
  const next = await commands.next();
  assert.equal(next.done, false);
  assert.equal(next.value, command);
}

function hash(path) {
  return createHash('sha256').update(readFileSync(path)).digest('hex');
}

function identity() {
  const executable = realpathSync('/proc/self/exe');
  const modulePath = realpathSync(fileURLToPath(import.meta.resolve('coakka-runtime-electron')));
  const nodeModule = realpathSync(fileURLToPath(import.meta.resolve('coakka-runtime-node')));
  const loaded = [...new Set(readFileSync('/proc/self/maps', 'utf8').split('\n')
    .map(line => line.split(/\s+/, 6)[5])
    .filter(path => path && /\/libcoakka_runtime_(?:v2\.so|node_v2\.node|values\.node)$/.test(path)))]
    .map(path => ({ path: realpathSync(path), sha256: hash(path) }));
  assert.equal(loaded.length, 3);
  return {
    executable, executableSha256: hash(executable), versions: process.versions,
    modulePath, moduleSha256: hash(modulePath), nodeModule, nodeModuleSha256: hash(nodeModule),
    entry: join(root, 'bench-main.mjs'), entrySha256: hash(join(root, 'bench-main.mjs')), loaded,
  };
}

function facts() {
  const startup = bridge.runtimeStartupConfig();
  const info = bridge.runtimeInfo();
  const capabilities = bridge.runtimeCapabilities();
  const security = bridge.tcpSecurityInfo();
  assert.equal(info.gitCommit, '16bdd692faf918d1a959c073ad20318392659f4b');
  assert.equal(info.abiVersion, 1);
  assert.equal(info.featureFlags, 67108799);
  assert.equal(capabilities.effectiveCapabilities, 223);
  assert.equal(security.mode, 0);
  assert.equal(startup.requestedCpuPolicy, 0);
  assert.deepEqual(startup.selectedCpuIds, role === 'server' ? [0, 1] : [2, 3]);
  assert.equal(startup.connection.mode, 3);
  assert.equal(startup.connection.explicitlyConfiguredFields, 0);
  assert.equal(startup.monitorEnabled, false);
  assert.equal(startup.delivery.requestMode, 2);
  assert.equal(startup.delivery.responseMode, 2);
  assert.equal(startup.delivery.remoteBatchMaxCalls, 8);
  return { startup, info, capabilities, security };
}

async function run() {
  assert.equal(process.versions.electron, '42.0.0');
  assert.equal(process.env.UV_THREADPOOL_SIZE, undefined);
  assert.equal(app.commandLine.hasSwitch('no-sandbox'), false);
  await app.whenReady();

  bridge = ElectronRuntimeIntentBridge.start({
    systemName: 'electron-bench-server', nodeId: 'server', queueCapacity: 256,
    routes: [{ target, endpoints: [{ host: '127.0.0.1', port,
      flags: EndpointFlag.LOCAL }] }],
    network: networkNode('127.0.0.1', port, '127.0.0.1'),
  });

  let delivered = 0;
  bridge.registerJsonIntentHandler(target, intent => {
    assert.equal(intent.operation, 'echo');
    assert.equal(intent.headers.method, 'POST');
    assert.equal(intent.payloadIdentity.messageType, type);
    assert.equal(intent.payloadIdentity.payloadSchemaVersion, 1);
    assert.equal(intent.payload.data, payload.data);
    delivered++;
    return payload;
  });
  phase('ready', { identity: identity(), facts: facts(), port });
  await expect('stop');
  // Snapshot accepted deliveries while the bridge and its counters still exist.
  const stats = bridge.connectorStats();
  await bridge.close();
  phase('stopped', { delivered, stats });
}

void run().then(() => 0).catch(error => {
  console.error(error.stack ?? error);
  return 1;
}).then(async code => {
  control.close();
  try {
    await bridge?.close();
  } catch (error) {
    console.error(error.stack ?? error);
    code = 1;
  }
  app.exit(code);
});

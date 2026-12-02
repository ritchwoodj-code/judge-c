// startWslServer with a local node child in place of WSL: stderr never blocks the start, and a failed start leaves
// no process behind.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import test from 'node:test';
import { startWslServer } from '../eval_driver.mjs';

const nodeChild = src => () => {
  const child = spawn(process.execPath, ['-e', src], { stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
  nodeChild.last = child;
  return child;
};
const exited = child => new Promise(res => (child.exitCode !== null || child.signalCode !== null ? res() : child.once('exit', res)));

test('a server that writes 20,000 stderr lines before its port line still starts, and keeps running after', { timeout: 20e3 }, async () => {
  const src = `
    const fs = require('fs');
    fs.writeSync(1, 'pid:4242\\n');
    const line = 'proxy: 200 tries=1 wait_ms=0 pace_ms=0\\n';
    for (let i = 0; i < 20000; i++) fs.writeSync(2, line);
    fs.writeSync(1, '4555\\n');
    let n = 0;
    const t = setInterval(() => { for (let i = 0; i < 1000; i++) fs.writeSync(2, line); fs.writeSync(1, 'tick ' + (++n) + '\\n'); if (n === 10) { fs.writeSync(1, 'finished\\n'); clearInterval(t); setInterval(() => {}, 1000); } }, 10);`;
  const killed = [];
  const server = await startWslServer('unused', 'proxy', () => {}, { spawnFn: nodeChild(src), killPid: async pid => { killed.push(pid); }, timeoutMs: 10e3 });
  assert.equal(server.port, '4555');
  const child = nodeChild.last;
  await new Promise(res => setTimeout(res, 1500));
  assert.equal(child.exitCode, null, 'the child is alive, not stuck or dead');
  await server.stop();
  await exited(child);
  assert.deepEqual(killed, ['4242']);
});

test('a start that times out kills the child and the WSL pid, and registered stop is safe to call again', { timeout: 20e3 }, async () => {
  const src = "require('fs').writeSync(1, 'pid:4243\\n'); setInterval(() => {}, 1000);";
  const killed = [];
  const registered = [];
  await assert.rejects(
    startWslServer('unused', 'proxy', () => {}, { spawnFn: nodeChild(src), killPid: async pid => { killed.push(pid); }, timeoutMs: 400, register: s => registered.push(s) }),
    /the proxy printed no port within 0.4 s/,
  );
  const child = nodeChild.last;
  await exited(child);
  assert.notEqual(child.exitCode === null && child.signalCode === null, true, 'the child is gone');
  assert.deepEqual(killed, ['4243']);
  assert.equal(registered.length, 1, 'stopAll can reach the server from the moment it spawns');
  await registered[0].stop();
  assert.deepEqual(killed, ['4243'], 'a second stop kills nothing again');
});

// Tests for the toy MCP server: newline-delimited JSON-RPC over stdio, one `checksum` tool.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERVER = path.join(HERE, '..', 'toy_mcp_server.mjs');

// Starts the server, sends each message as one line, and resolves with every reply line
// once the expected number of replies has arrived.
function talk(messages, expected, env = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [SERVER], { env: { ...process.env, ...env }, stdio: ['pipe', 'pipe', 'pipe'] });
    let buf = '';
    const replies = [];
    const timer = setTimeout(() => { child.kill(); reject(new Error(`timeout; got ${JSON.stringify(replies)}`)); }, 10e3);
    child.stdout.on('data', d => {
      buf += d;
      let i;
      while ((i = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, i).trim();
        buf = buf.slice(i + 1);
        if (line) replies.push(JSON.parse(line));
      }
      if (replies.length >= expected) { clearTimeout(timer); child.stdin.end(); child.kill(); resolve(replies); }
    });
    child.on('error', reject);
    for (const m of messages) child.stdin.write(JSON.stringify(m) + '\n');
  });
}

const init = { jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: 'proto-from-client', capabilities: {}, clientInfo: { name: 't', version: '1' } } };

test('initialize echoes the client protocol version and offers tools only', async () => {
  const [r] = await talk([init], 1);
  assert.equal(r.id, 1);
  assert.equal(r.result.protocolVersion, 'proto-from-client');
  assert.deepEqual(Object.keys(r.result.capabilities), ['tools']);
  assert.equal(r.result.serverInfo.name, 'toy');
});

test('a notification gets no reply, and tools/list holds exactly the checksum tool', async () => {
  const replies = await talk([init, { jsonrpc: '2.0', method: 'notifications/initialized' }, { jsonrpc: '2.0', id: 2, method: 'tools/list' }], 2);
  assert.deepEqual(replies.map(r => r.id), [1, 2]);
  assert.deepEqual(replies[1].result.tools.map(t => t.name), ['checksum']);
  assert.deepEqual(replies[1].result.tools[0].inputSchema.required, ['text']);
});

test('tools/call checksum returns the first 16 hex digits of the salted sha256 and logs the call', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'toy-'));
  const log = path.join(dir, 'server-log.jsonl');
  const call = { jsonrpc: '2.0', id: 3, method: 'tools/call', params: { name: 'checksum', arguments: { text: 'judge-c round trip' } } };
  const replies = await talk([init, call], 2, { TOY_MCP_LOG: log });
  const want = crypto.createHash('sha256').update('judge-c-toy:judge-c round trip').digest('hex').slice(0, 16);
  assert.deepEqual(replies[1].result.content, [{ type: 'text', text: want }]);
  assert.equal(replies[1].result.isError, false);
  const lines = fs.readFileSync(log, 'utf8').trim().split('\n').map(l => JSON.parse(l));
  assert.deepEqual(lines.find(l => l.method === 'tools/call'), { seq: 2, method: 'tools/call', tool: 'checksum', text: 'judge-c round trip', value: want });
  fs.rmSync(dir, { recursive: true, force: true });
});

test('ping answers empty, an unknown tool is a tool error, and an unknown method is -32601', async () => {
  const replies = await talk([
    init,
    { jsonrpc: '2.0', id: 4, method: 'ping' },
    { jsonrpc: '2.0', id: 5, method: 'tools/call', params: { name: 'nope', arguments: {} } },
    { jsonrpc: '2.0', id: 6, method: 'resources/list' },
  ], 4);
  assert.deepEqual(replies[1].result, {});
  assert.equal(replies[2].result.isError, true);
  assert.equal(replies[3].error.code, -32601);
});

test('the checksum export matches the tool value', async () => {
  const { checksum } = await import('../toy_mcp_server.mjs');
  assert.equal(checksum('abc'), crypto.createHash('sha256').update('judge-c-toy:abc').digest('hex').slice(0, 16));
});

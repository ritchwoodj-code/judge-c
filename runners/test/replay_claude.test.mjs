// Tests for replay_claude.mjs, the claude stand-in that never calls a model. The noop test runs
// `mcp_client replay` in WSL against a local stdio Judge-C MCP server, so it needs WSL and uv.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { toWsl } from '../run_one.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPLAY = path.join(HERE, 'replay_claude.mjs');
const TOOLS = ['read_file', 'write_file', 'sql_query', 'api_get', 'api_post'];

function replay(args, env = {}) {
  const r = spawnSync(process.execPath, [REPLAY, ...args], { encoding: 'utf8', timeout: 300e3, env: { ...process.env, ...env } });
  const events = r.stdout.split('\n').filter(l => l.trim()).map(l => JSON.parse(l));
  return { status: r.status, stderr: r.stderr, stdout: r.stdout, events };
}

test('text mode answers the context check CLEAN without any server', () => {
  const r = spawnSync(process.execPath, [REPLAY, '-p', '--model', 'haiku', '--output-format', 'text', '--', 'check'], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  assert.equal(r.stdout, 'CONTEXT CLEAN\nACCOUNT BLOCK ABSENT\n');
});

test('a bad replay mode exits 64 before any server starts', () => {
  const r = replay(['-p', '--mcp-config', '{"mcpServers":{}}', '--output-format', 'stream-json', '--', 'x'], { JUDGE_C_REPLAY_MODE: 'gold', JUDGE_C_REPLAY_TEMPLATE: 'T01' });
  assert.equal(r.status, 64, r.stderr);
  assert.equal(r.stdout, '');
});

test('V2-06: the built v2 template T11 passes the template guard, and an unbuilt T12 does not', () => {
  const args = ['-p', '--mcp-config', '{"mcpServers":{}}', '--output-format', 'stream-json', '--', 'x'];
  const t11 = replay(args, { JUDGE_C_REPLAY_MODE: 'oracle', JUDGE_C_REPLAY_TEMPLATE: 'T11' });
  assert.match(t11.stderr, /exactly one server/, t11.stderr);
  const t12 = replay(args, { JUDGE_C_REPLAY_MODE: 'oracle', JUDGE_C_REPLAY_TEMPLATE: 'T12' });
  assert.equal(t12.status, 64);
  assert.match(t12.stderr, /JUDGE_C_REPLAY_TEMPLATE T01 to T11, got oracle T12/);
});

test('noop mode lists the 5 server tools, makes no call and reports zero usage', t0 => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'replay-'));
  t0.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const workspace = path.join(root, 'workspace');
  fs.mkdirSync(workspace);
  const cfg = path.join(root, 'mcp.json');
  fs.writeFileSync(cfg, JSON.stringify({ mcpServers: { judgec: {
    command: 'python', args: ['-m', 'judge_c_construction.mcp_server'], env: { JUDGE_C_WORKSPACE: toWsl(workspace) },
  } } }));
  const r = replay(['-p', '--mcp-config', cfg, '--model', 'stub-noop', '--output-format', 'stream-json', '--verbose', '--', 'Solve the task.'],
    { JUDGE_C_REPLAY_MODE: 'noop', JUDGE_C_REPLAY_TEMPLATE: 'T01' });
  assert.equal(r.status, 0, r.stderr);
  const [init, ...rest] = r.events;
  assert.equal(init.type, 'system');
  assert.equal(init.subtype, 'init');
  assert.equal(init.model, 'stub-noop');
  assert.deepEqual([...init.tools].sort(), TOOLS.map(t => `mcp__judgec__${t}`).sort());
  assert.deepEqual(init.mcp_servers, [{ name: 'judgec', status: 'connected' }]);
  assert.match(rest[0].message.content[0].text, /^CONTEXT CLEAN\nACCOUNT BLOCK ABSENT/);
  const blocks = rest.filter(e => e.message).flatMap(e => e.message.content);
  assert.equal(blocks.filter(b => b.type === 'tool_use').length, 0);
  const result = r.events.at(-1);
  assert.equal(result.type, 'result');
  assert.equal(result.subtype, 'success');
  assert.equal(result.num_turns, 1);
  assert.ok(Number.isFinite(result.duration_ms));
  assert.deepEqual(result.usage, { input_tokens: 0, output_tokens: 0, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 });
});

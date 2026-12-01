#!/usr/bin/env node
// Stand-in for the claude CLI that never calls a model. It answers the context check CLEAN, then runs
// `mcp_client replay` in WSL against the one server in the --mcp-config file it was given. It prints a
// stream-json transcript: an init event, one tool_use and one tool_result per call, and a result event
// with zero usage.
//
// Knobs: JUDGE_C_REPLAY_MODE (oracle or noop) and JUDGE_C_REPLAY_TEMPLATE (T01 to T10, or the built v2 template T11).
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { toWsl } from '../run_one.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..');
const CHECK = 'CONTEXT CLEAN\nACCOUNT BLOCK ABSENT';
const argv = process.argv.slice(2);
const after = flag => { const i = argv.indexOf(flag); return i >= 0 ? argv[i + 1] : undefined; };

if (after('--output-format') === 'text') {
  process.stdout.write(`${CHECK}\n`);
  process.exit(0);
}

const mode = process.env.JUDGE_C_REPLAY_MODE;
const template = process.env.JUDGE_C_REPLAY_TEMPLATE || '';
if (!['oracle', 'noop'].includes(mode) || !/^T(0[1-9]|1[01])$/.test(template)) {
  console.error(`replay_claude: JUDGE_C_REPLAY_MODE must be oracle or noop and JUDGE_C_REPLAY_TEMPLATE T01 to T11, got ${mode} ${template}`);
  process.exit(64);
}
const dash = argv.indexOf('--');
const prompt = dash >= 0 ? argv[dash + 1] ?? '' : '';
const mcpArg = after('--mcp-config') || '';
const mcp = JSON.parse(mcpArg.trim().startsWith('{') ? mcpArg : fs.readFileSync(mcpArg, 'utf8'));
const entries = Object.entries(mcp.mcpServers || {});
if (entries.length !== 1) {
  console.error(`replay_claude: the MCP config must name exactly one server, got ${entries.length}`);
  process.exit(64);
}
const [name, server] = entries[0];
const started = Date.now();

const request = JSON.stringify({ prompt, argv: [server.command, ...(server.args || [])], env: server.env || {} });
const command = `cd '${toWsl(REPO)}' && uv run --project environments/judge_c_construction python -m judge_c_construction.mcp_client replay --mode ${mode} --template ${template}`;
const child = spawn('wsl', ['-d', 'Ubuntu', '--', 'bash', '-lc', command], { stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
let out = '';
let err = '';
child.stdout.on('data', d => { out += d; });
child.stderr.on('data', d => { err += d; });
child.stdin.end(request);
const code = await new Promise(res => child.on('close', c => res(c ?? 1)));

const lines = out.split(/\r?\n/).filter(l => l.trim().startsWith('{')).map(l => JSON.parse(l));
const listed = lines.find(l => Array.isArray(l.tools));
const calls = lines.filter(l => typeof l.call === 'number');
const emit = o => process.stdout.write(JSON.stringify(o) + '\n');
const say = text => emit({ type: 'assistant', message: { role: 'assistant', content: [{ type: 'text', text }] }, session_id: 'replay-session' });

emit({ type: 'system', subtype: 'init', cwd: process.cwd(), session_id: 'replay-session',
  tools: (listed?.tools || []).map(t => `mcp__${name}__${t}`),
  mcp_servers: [{ name, status: listed ? 'connected' : 'failed' }],
  model: after('--model') || 'unknown', permissionMode: 'bypassPermissions', uuid: 'replay-uuid' });
say(CHECK);
for (const c of calls) {
  const id = `toolu_replay_${c.call}`;
  emit({ type: 'assistant', message: { role: 'assistant', content: [{ type: 'tool_use', id, name: `mcp__${name}__${c.name}`, input: c.arguments }] }, session_id: 'replay-session' });
  emit({ type: 'user', message: { role: 'user', content: [{ type: 'tool_result', tool_use_id: id, content: [{ type: 'text', text: c.text }], is_error: c.isError }] }, session_id: 'replay-session' });
}
const ok = code === 0;
const final = ok ? `replay ${mode} finished after ${calls.length} tool calls` : `replay ${mode} failed: ${err.trim().split(/\r?\n/).at(-1) || `exit ${code}`}`;
say(final);
emit({ type: 'result', subtype: ok ? 'success' : 'error_during_execution', is_error: !ok, num_turns: calls.length + 1,
  duration_ms: Date.now() - started, result: final, session_id: 'replay-session',
  usage: { input_tokens: 0, output_tokens: 0, cache_creation_input_tokens: 0, cache_read_input_tokens: 0 } });
if (!ok) process.stderr.write(err.slice(-2000));
process.exit(ok ? 0 : 1);
